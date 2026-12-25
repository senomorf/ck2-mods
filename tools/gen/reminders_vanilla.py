#!/usr/bin/env python3
"""Compare the conditions Reminders copied by hand with vanilla's own decisions.

Usage: python3 tools/gen/reminders_vanilla.py [key ...]   (needs vanilla/)

The in-game tests ask the mod's own triggers whether an action is possible, so a wrong copy would
stay green in the game (#119). Here both sides are brought into one form, a set of clauses that must
all hold, and compared. Every difference is either a mistake in reminders_table.py or made on
purpose; reminders_differences.py lists the second kind with their reasons, and this script prints
the rest.

CI has no vanilla/, so the script also writes a digest of vanilla's clauses for each action to
reminders_digests.txt. The mod's clauses with the listed differences taken back must give the same
digest, and a condition lost from the table changes it (tests/test_reminders_vanilla.py). The
digests come from vanilla/ alone: running this again after a mistake in the table does not hide it.

Only what a decision asks of the player is compared. What it asks of the target (a guest, a rival, a
courtier) is not in the mod either: a notice says that you can act, not on whom. Where there is only
one to pick (your capital, the Teutonic Order), the mod asks that too, and it is a listed difference.
"""
import hashlib
import re
import sys
from functools import lru_cache
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import reminders  # noqa: E402
from reminders_differences import DIFFERENCES, NOT_COMPARED, SHARED_ONLY  # noqa: E402

VANILLA = reminders.REPO / "vanilla"
DIGESTS = Path(__file__).with_name("reminders_digests.txt")
TOKEN = re.compile(r'"[^"]*"|[{}]|[<>]=?|==?|[^\s{}=<>"]+')

# An expression is ("leaf", text), ("least", name, number) for "wealth = 200" and the like,
# ("not", expression), ("and" or "or", frozenset of expressions) or ("scope", name, expression).
TRUE, FALSE = ("and", frozenset()), ("or", frozenset())
EVERYWHERE = ("has_dlc", "has_global_flag", "year", "month")   # the same in every scope
# Scopes that lead to one character, title or place: "X and Y there" and "X there, Y there" mean the same.
# In those that always lead somewhere, so do "not X there" and "there, not X".
ALWAYS = {"player", "target", "liege", "top_liege", "capital_scope", "offmap_china", "governor", "offmap_ruler", "location",
          "owner", "primary_title", "county", "holder_scope"}
ONE = ALWAYS | {"religion_head", "rightful_religious_head_scope", "society", "job_chancellor", "suzerain",
                "father_even_if_dead", "mother_even_if_dead"}
WRAPPERS = {"custom_tooltip", "hidden_tooltip", "hidden_trigger"}
WHEN = {"conditional_tooltip": "trigger", "trigger_if": "limit"}
# Blocks of parameters rather than conditions.
CALLS = {"attribute_diff", "check_variable", "combat_rating_diff", "had_character_flag", "had_flag",
         "had_global_flag", "has_alternate_start_parameter", "has_game_rule", "has_offmap_currency", "has_opinion_modifier",
         "is_tributary", "is_variable_equal", "opinion", "opinion_diff", "reverse_has_opinion_modifier", "reverse_opinion",
         "scaled_wealth", "society_rank"}
SCOPES = ONE | {"current_heir", "dejure_liege_title", "host", "kingdom", "offmap_prev_ruler"}
TIERS = {"BARON", "COUNT", "DUKE", "KING", "EMPEROR"}


def parse(text):
    """Script as (key, operator, value) triples; value is a string or a list of triples."""
    toks, i = TOKEN.findall(re.sub(r"#[^\n]*", "", text)), 0

    def block():
        nonlocal i
        out = []
        while i < len(toks) and toks[i] != "}":
            key, i = toks[i], i + 1
            if i < len(toks) and toks[i][0] in "=<>":
                op, i = toks[i], i + 1
                if toks[i] == "{":
                    i += 1
                    out.append((key, op, block()))
                else:
                    out.append((key, op, toks[i]))
                i += 1
            else:
                out.append((key, "", ""))
        return out

    return block()


def negate(e):
    if e[0] == "not":
        return e[1]
    if e[0] in ("and", "or"):
        return join("or" if e[0] == "and" else "and", map(negate, e[1]))
    if e[0] == "scope" and e[1] in ALWAYS:
        return scope(e[1], negate(e[2]))
    return ("not", e)


def join(kind, items):
    """The "and" or "or" of several expressions, without nesting, repeats and foregone conclusions."""
    parts = set()
    for x in items:
        parts |= set(x[1]) if x[0] == kind else {x}
    settled = FALSE if kind == "and" else TRUE
    if settled in parts or any(x[0] == "not" and x[1] in parts for x in parts):
        return settled
    return parts.pop() if len(parts) == 1 else (kind, frozenset(parts))


def everywhere(e):
    core = e[1] if e[0] == "not" else e
    return core[0] in ("leaf", "least") and core[1].split(" ")[0] in EVERYWHERE


def scope(name, e):
    if e == FALSE or (e == TRUE and name in ONE):
        return e
    if everywhere(e) and name in ONE:
        return e
    if e[0] == "or" or (e[0] == "and" and e[1] and name in ONE):
        return join(e[0], [scope(name, x) for x in e[1]])
    return ("scope", name, e)


def clauses(e):
    """The expression as clauses that must all hold, each a set of alternatives."""
    if e[0] == "and":
        return shortest(c for x in e[1] for c in clauses(x))
    if e[0] == "or":
        found = {plain(frozenset().union(*c)) for c in product(*[clauses(x) for x in e[1]])}
        return shortest(found - {None})
    return {frozenset([e])}


def implies(a, b):
    """Whether one literal holds whenever another does: 200 gold is also 100 gold."""
    if a == b:
        return True
    if a[0] == "not" and b[0] == "not":
        return implies(b[1], a[1])
    return a[0] == b[0] == "least" and a[1] == b[1] and a[2] >= b[2]


def plain(clause):
    """A clause without the alternatives that another one covers; None if one of them always holds."""
    if any(implies(negate(x), y) for x in clause for y in clause):
        return None
    return frozenset(x for x in clause if not any(x != y and implies(x, y) for y in clause))


def shortest(found):
    """The clauses that no other one makes superfluous."""
    found = set(found)
    return {c for c in found if not any(c != d and all(any(implies(x, y) for y in c) for x in d) for d in found)}


def number(key, op, n):
    """`wealth = 200` is at least 200, `society_rank > 1` at least 2 (vanilla/events/battle_events.txt says so)."""
    least = ("least", key, n + (op in (">", "<="))) if (key, n) != ("society_rank", 1) or op == ">" else TRUE
    if op == "==" and (key, n) != ("society_rank", 4):   # four is the highest
        return join("and", [least, ("not", ("least", key, n + 1))])
    return negate(least) if op[0] == "<" else least


class Reader:
    """Reads conditions into expressions. `names` says who ROOT and FROM are, `triggers` are the
    scripted triggers to look into; any other is compared by its name."""

    def __init__(self, names, triggers=None):
        self.names, self.triggers = names, triggers or {}

    def who(self, value, before):
        """Who a name stands for. `before` are the scopes left so far, the last one at the end: PREV,
        PREVPREV and so on count back in it."""
        value = value.strip('"')
        if value in TIERS:
            return value.lower()
        if re.fullmatch("(PREV)+", value.upper()):
            back = len(value) // 4
            return before[-back] if back <= len(before) else value.upper()
        return self.names.get(value.upper(), value)

    def call(self, node, before):
        key, op, val = node
        if isinstance(val, str):
            return f"{key} {op} {self.who(val, before)}"
        return f"{key} = {{ {' '.join(sorted(self.call(n, before) for n in val))} }}"

    def leaf(self, key, op, val, here, before):
        if key in ("text", "tooltip", "show_scope_change", "show_only_failed_conditions", "is_offmap_tag"):
            return TRUE
        if val in ("yes", "no") and key in self.triggers and here in ("player", "offmap_china"):
            e = self.read(self.triggers[key], here, before)
        elif val not in ("yes", "no"):
            who = self.who(val, before)
            if re.fullmatch(r"-?\d+(\.\d+)?", who):
                return number(key, op, float(who))
            return TRUE if key == "character" and who == here else ("leaf", f"{key} {op} {who}")
        elif key == "always" or (here == "player" and key in ("is_playable", "is_ruler", "is_alive")):
            e = TRUE
        elif key == "ai" and here in ("player", "offmap_china"):
            e = FALSE   # the reminders are for people; chinese_grace_offer_eunuch comes to the same either way
        else:
            e = ("leaf", f"{key} = yes")
        return e if val == "yes" else negate(e)

    def read(self, nodes, here="player", before=()):
        def each():
            return [self.read([n], here, before) for n in val if n[0] != "text"]

        out = []
        for key, op, val in nodes:
            if isinstance(val, str):
                out.append(self.leaf(key, op, val, here, before))
            elif key == "tooltip":   # shown, not asked
                continue
            elif key.upper() == "AND" or key in WRAPPERS:
                out.append(join("and", each()))
            elif key.upper() == "OR":
                out.append(join("or", each()))
            elif key.upper() in ("NOT", "NOR"):
                out.append(negate(join("or", each())))
            elif key.upper() == "NAND":
                out.append(negate(join("and", each())))
            elif key in WHEN:   # one block says when the rest is asked at all
                when = [n for k, _, v in val if k == WHEN[key] for n in v]
                rest = [n for n in val if n[0] != WHEN[key]]
                out.append(join("or", [negate(self.read(when, here, before)), self.read(rest, here, before)]))
            elif key == "calc_true_if":   # so many of these
                n = next(v for k, _, v in val if k == "amount")
                rest = [x for x in val if x[0] != "amount"]
                out.append(join("or", [self.read([x], here, before) for x in rest]) if n == "1" else
                           ("least", self.call((key, op, rest), before), float(n)))
            elif key in CALLS:
                out.append(("leaf", self.call((key, op, val), before)))
            else:
                name = self.who(key, before)
                assert name in SCOPES or re.match("any_|[bcdke]_", name), f"{key}: neither a known scope nor a known call"
                inner = self.read(val, name if name in ONE else "someone", (*before, here))
                # ROOT inside ROOT is no step, and there is one China; but a liege's liege is someone else.
                same = name == here and (key.upper() in self.names or name == "offmap_china")
                out.append(inner if same else scope(name, inner))
        return join("and", out)


def text(e):
    if e[0] == "leaf":
        return e[1]
    if e[0] == "least":
        return f"{e[1]} = {e[2]:g}"
    if e[0] == "not":
        return "NOT " + text(e[1])
    if e[0] == "scope":
        return f"{e[1]} {{ {' '.join(sorted(map(line, clauses(e[2]))))} }}"
    return f"{e[0].upper()} {{ {' '.join(sorted(map(text, e[1])))} }}"


def line(clause):
    parts = sorted(map(text, clause))
    return parts[0] if len(parts) == 1 else "OR { " + " | ".join(parts) + " }"


def mod_clauses(a):
    """What the mod asks before it reminds of an action."""
    triggers = {k: v for k, _, v in parse(reminders.triggers())}
    r = Reader({"ROOT": "player"}, triggers)
    part = {k: r.read(triggers.get(f"rmd_{a.key}_{k}_trigger", [])) for k in ("relevant", "waiting", "ready")}
    if f"rmd_{a.key}_waiting_trigger" in triggers:
        part["waiting"] = negate(part["waiting"])
    return set(map(line, clauses(join("and", part.values()))))


@lru_cache
def vanilla_decisions():
    """name -> (kind of decision, its block)"""
    found = {}
    for p in sorted((VANILLA / "decisions").glob("*.txt")) + [VANILLA / "common/objectives/00_ambitions.txt"]:
        for kind, _, block in parse(p.read_text("cp1252", errors="replace")):
            if p.parent.name == "objectives":
                kind, block = "decisions", [(kind, "=", block)]
            for name, _, body in block if isinstance(block, list) else []:
                if isinstance(body, list):
                    found[f"{p.name} {name}"] = (kind, body)
    return found


def wants(kind, body):
    """What one decision asks of the player, as clauses."""
    def part(*names):
        return [n for k, _, v in body if k in names and isinstance(v, list) for n in v]

    target = next((v for k, _, v in body if k == "filter"), "")
    if kind in ("decisions", "society_decisions") or target == "self":
        r = Reader({"ROOT": "player", "FROM": "player"}, vanilla_triggers())
        alone = [("independent", "=", "yes")] if ("only_independent", "=", "yes") in body else []
        return clauses(r.read(alone + part("from_potential", "potential", "allow")))
    if kind == "offmap_decisions" or target == "liege":
        where = "liege" if target == "liege" else "offmap_china"
        r = Reader({"ROOT": where, "FROM": "player"}, vanilla_triggers())
        theirs = r.read(part("potential", "allow"), where, ("player",))
        found = clauses(join("and", [r.read(part("from_potential")), scope(where, theirs)]))
        return shortest(frozenset(own(x, where) for x in c) for c in found)
    r = Reader({"ROOT": "target", "FROM": "player"}, vanilla_triggers())
    found = clauses(r.read(part("potential", "allow"), "target", ("player",)))
    about_you = {frozenset(own(x, "target") for x in c) for c in found
                 if all(everywhere(x) or (x[0] == "scope" and x[1] == "player") for x in c)}
    return shortest(clauses(r.read(part("from_potential"))) | about_you)


def own(e, where):
    """`where = { FROM = { x } }` is x."""
    inner = e[2] if e[0] == "scope" and e[1] == where else e
    return inner[2] if inner[0] == "scope" and inner[1] == "player" else e


@lru_cache
def vanilla_triggers():
    """The scripted triggers of vanilla that the mod writes out instead of calling."""
    names = [f"china_offmap_{x}decisions_enabled_trigger" for x in ("", "boon_", "tribute_", "hostile_")]
    names += ["block_general_event_trigger", "pagan_baptism_trigger"]
    path = VANILLA / "common/scripted_triggers/00_scripted_triggers.txt"
    return {k: v for k, _, v in parse(path.read_text("cp1252", errors="replace")) if k in names}


def vanilla_clauses(a, decisions):
    """What vanilla asks: the action's decision, or any one of several (`source` names them, a `*`
    stands for the rest of a name). For those in SHARED_ONLY, what all of them ask."""
    file, names = a.source.split(" ", 1)
    each = []
    for name in names.split(", "):
        hits = [v for k, v in decisions.items() if re.fullmatch(re.escape(f"{file} {name}").replace(r"\*", r"\w+"), k)]
        assert hits, f"{a.key}: vanilla has no {name} in {file}"
        each += [wants(*v) for v in hits]
    asked = set.intersection(*map(set, each))
    if len(each) > 1 and a.key not in SHARED_ONLY:
        asked = shortest(asked | clauses(join("or", [join("and", [join("or", c) for c in e - asked]) for e in each])))
    return set(map(line, asked))


def digest(found):
    return hashlib.sha256("\n".join(sorted(found)).encode()).hexdigest()[:12]


def compared():
    return [a for a in reminders.ACTIONS if a.key not in NOT_COMPARED]


def taken_back(a):
    """The mod's clauses with its listed differences taken back, and the listed ones that aren't there."""
    mine, listed = mod_clauses(a), DIFFERENCES.get(a.key, {})
    more = {d[2:] for d in listed if d.startswith("+ ")}
    less = {d[2:] for d in listed if d.startswith("- ")}
    return (mine - more) | less, sorted({f"+ {x}" for x in more - mine} | {f"- {x}" for x in less & mine})


def digests():
    return dict(row.split(" ") for row in DIGESTS.read_text().splitlines() if not row.startswith("#"))


def main():
    wrong = 0
    vanilla = {a.key: vanilla_clauses(a, vanilla_decisions()) for a in compared()}
    for a in compared():
        if sys.argv[1:] and a.key not in sys.argv[1:]:
            continue
        mine, gone = taken_back(a)
        rows = [f"+ {x}" for x in sorted(mine - vanilla[a.key])] + [f"- {x}" for x in sorted(vanilla[a.key] - mine)]
        rows += [f"listed, but not there: {x}" for x in gone]
        if rows:
            print("\n  ".join([f"{a.key} ({a.source})", *rows]))
            wrong += 1
    DIGESTS.write_text("# Written by tools/gen/reminders_vanilla.py: a digest of what vanilla asks for each action, for CI, which has no vanilla/.\n"
                       + "".join(f"{k} {digest(v)}\n" for k, v in vanilla.items()))
    print(f"{len(vanilla)} actions, {wrong} with a difference that reminders_differences.py does not explain")
    return bool(wrong)


if __name__ == "__main__":
    sys.exit(main())
