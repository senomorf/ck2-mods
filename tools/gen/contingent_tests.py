"""What the generators of Allied Contingents' in-game tests share: allied_contingents_tests.py,
joint_fleet_contingent.py and joint_gold_contingent.py. Not run by itself.

A test is a chain of hidden events (tools/harness.py, docs/test-pipeline.md, "Writing testable mods"). Script
collects them. The body of an event is a function that adds lines, put under its number and comment:

    @t.event(10, "What happens here.")
    def _():
        t.w("wealth = 500")

JointCase adds what the two joint tests need: rulers L, S, H and E, a war, men sent from S to H.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STEPS = range(1, 19)  # alc_men_away_1 to _18, mods/allied_contingents/common/event_modifiers/alc_modifiers.txt

# The reason for war of a test. %(what)s: a comment; %(cb)s: its key.
WAR_CB = """# %(what)s
# Only an event starts it: like vanilla's wars of adventurers (duchy_adventure,
# vanilla/common/cb_types/00_cb_types.txt) it isn't permanent, so no ruler can choose it. It settles nothing.
# Names: vanilla's Rivalry.
%(cb)s = {
	name = CB_NAME_RIVALRY
	war_name = WAR_NAME_RIVALRY
	sprite = 7
	truce_days = 3650

	can_use = {
		ROOT = { has_character_flag = ck2test_ruler }
	}

	is_valid = {
		always = yes
	}

	on_success = {
		ROOT = { prestige = 10 }
	}

	on_fail = {
		ROOT = { prestige = -10 }
	}

	on_reverse_demand = {
		FROM = { prestige = 10 }
	}

	attacker_ai_victory_worth = {
		factor = -1 # always accept
	}

	attacker_ai_defeat_worth = {
		factor = 100
	}

	defender_ai_victory_worth = {
		factor = -1 # always accept
	}

	defender_ai_defeat_worth = {
		factor = 100
	}
}
"""


def men_away_trigger(name: str) -> str:
    """A trigger true while any step of Allied Contingents' levy cut is on."""
    steps = "".join(f"\t\thas_character_modifier = alc_men_away_{i}\n" for i in STEPS)
    return f"{name} = {{\n\tOR = {{\n{steps}\t}}\n}}\n"


def result(code: int) -> str:
    """How the contingent ended (alc_result, common/scripted_effects/alc_effects.txt)."""
    return f"is_variable_equal = {{ which = alc_result value = {code} }}"


def write(files: dict[str, str], folder: str, generator: str) -> None:
    """Writes the files into <root>/tests/game/<folder>; the root is the first argument, or this repository."""
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT
    head = f"# Written by tools/gen/{Path(generator).name}: change it there, then run it.\n"
    for rel, text in files.items():
        path = root / "tests" / "game" / folder / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(head + text, encoding="cp1252", newline="\n")


class Script:
    """The events file of one test."""

    def __init__(self, namespace: str) -> None:
        self.namespace = namespace
        self.lines = [f"namespace = {namespace}", ""]

    def w(self, text: str) -> None:
        """Adds script to the event being written, inside its immediate block."""
        self.lines += ["\t\t" + ln if ln else ln for ln in text.strip("\n").split("\n")]

    def comment(self, text: str) -> None:
        self.lines += ["# " + ln if ln else "#" for ln in text.strip("\n").split("\n")]

    def nested(self, opening: str, body) -> None:
        """opening (an if with its limit, say), what body adds, one tab further in, and the closing brace."""
        self.w(opening)
        start = len(self.lines)
        body()
        self.lines[start:] = ["\t" + ln if ln else ln for ln in self.lines[start:]]
        self.w("}")

    def event(self, number: int, comment: str, trigger: str = ""):
        """Decorator: the function's lines are the immediate block of event <namespace>.<number>."""

        def add(body):
            self.lines.append("")
            self.comment(comment)
            self.lines += [
                "character_event = {",
                f"\tid = {self.namespace}.{number}",
                "\thide_window = yes",
                "\tis_triggered_only = yes",
                "",
            ]
            if trigger:
                self.lines.append("\ttrigger = {")
                self.w(trigger)
                self.lines += ["\t}", ""]
            self.lines.append("\timmediate = {")
            body()
            self.lines += ["\t}", "}"]
            return body

        return add

    def next(self, number: int, days: int) -> None:
        self.w(f"character_event = {{ id = {self.namespace}.{number} days = {days} }}")

    def text(self) -> str:
        text = "\n".join(self.lines) + "\n"
        assert text.count("{") == text.count("}")
        return text


class JointCase(Script):
    """A joint test (tests/game/_joint/<name>/) with cases 1, 2, ...: event <case>0 finds the war, <case>9 the
    rulers who join it, <case>1 and on are the case. The rulers are the event targets <name>_l (who leads the
    war), _e (its enemy), _s (who sends men) and _h (who gets them)."""

    # What a ruler must have to send men, once alc_count_effect has run.
    MEN = "\t\talc_levies_home_trigger = yes\n\t\tcheck_variable = { which = alc_m50 value = 200 }"

    def __init__(self, name: str, leader: str = "", count: str = "") -> None:
        """leader: a further condition on L; count: an effect that find runs on every free ruler."""
        super().__init__(name)
        self.name, self.leader, self.count = name, leader, count
        self.sent = f"has_character_flag = alc_month {name}_men_away = yes"
        self.home = (
            "NOT = { has_character_flag = alc_month } NOT = { has_character_flag = alc_sending } "
            f"NOT = {{ {name}_men_away = yes }}"
        )
        self.names = " and ".join(f"[{name}_{x}.GetBestName] ([{name}_{x}.GetID])" for x in "sh")

    def target(self, who: str) -> str:
        return f"event_target:{self.name}_{who}"

    def at(self, who: str, condition: str) -> str:
        return f"{self.target(who)} = {{ {condition} }}"

    def side(self, *who: str) -> str:
        """These rulers fight on one side."""
        return "any_war = { " + " ".join(f"any_attacker = {{ character = {self.target(x)} }}" for x in who) + " }"

    def check(self, name: str, condition: str) -> None:
        self.w(f"""if = {{ limit = {{ {condition} }} log = "CK2TEST pass {name}" }}
else = {{ log = "CK2TEST fail {name}: {self.names}" }}""")

    def start(self, cases, done: int) -> None:
        """Events 1 and 2: cases, pairs of event and day, start; done days later every one has reported."""
        n = self.name

        @self.event(
            1,
            "The first ruler on_startup reaches starts the cases, once. The game has counted no levies on "
            "the day a\nsave is loaded (docs/ck2-notes.md), so they begin days later.",
            f"""is_ruler = yes
age = 16
NOT = {{ age = 35 }}
NOT = {{ has_character_flag = ck2test_ruler }}
NOT = {{ has_global_flag = {n}_started }}""",
        )
        def _():
            self.w(f"""set_global_flag = {n}_started
add_trait = immortal # it runs the cases (pattern: vanilla/events/rip_eternal_life_events.txt)
set_character_flag = ck2test_ruler # no other test may end this ruler, whose events run the cases""")
            for number, days in (*cases, (2, done)):
                self.next(number, days)

        @self.event(2, "Every case has reported.")
        def _():
            self.w('log = "CK2TEST done"')

    def find(self, case: int) -> None:
        """Counts what each free ruler could lend, then finds L."""
        self.w(f"""any_independent_ruler = {{
	limit = {{ {self.name}_free = yes war = no }}
	save_event_target_as = alc_sender
	alc_count_effect = yes{self.count and chr(10) + chr(9) + self.count}
}}""")
        self.find_leader(case)

    def find_leader(self, case: int) -> None:
        """L leads a war as attacker, against E; if there is none, two rulers at peace go to war."""
        n, leader = self.name, self.target("l")
        self.w(f"""
clr_global_flag = {n}_war_{case}
random_independent_ruler = {{
	limit = {{
		{n}_free = yes
		is_primary_war_attacker = yes
		is_primary_war_defender = no
		realm_levies = 500{self.leader and chr(10) + chr(9) * 2 + self.leader}
		NOT = {{ any_war = {{ NOT = {{ attacker = {{ character = PREVPREV }} }} }} }}
		any_war = {{
			attacker = {{ character = PREVPREV }}
			defender = {{ realm_levies = 500 NOT = {{ has_character_flag = ck2test_ruler }} }}
		}}
	}}
	{n}_take_effect = yes
	save_event_target_as = {n}_l
	any_war = {{
		limit = {{ defender = {{ realm_levies = 500 NOT = {{ has_character_flag = ck2test_ruler }} }} }}
		defender = {{
			set_character_flag = ck2test_ruler
			save_event_target_as = {n}_e
		}}
	}}
	set_global_flag = {n}_war_{case}
	character_event = {{ id = {n}.{case}9 }}
}}
if = {{
	limit = {{ NOT = {{ has_global_flag = {n}_war_{case} }} }}
	random_independent_ruler = {{
		limit = {{
			{n}_free = yes
			{n}_at_peace = yes
		}}
		{n}_take_effect = yes
		save_event_target_as = {n}_l
		random_independent_ruler = {{
			limit = {{
				{n}_free = yes
				{n}_at_peace = yes
				is_within_diplo_range = {leader}
				NOT = {{ is_allied_with = {leader} }}
				NOT = {{ has_non_aggression_pact_with = {leader} }}
				NOT = {{ has_truce = {leader} }}
				NOT = {{ reverse_has_truce = {leader} }}
			}}
			set_character_flag = ck2test_ruler
			save_event_target_as = {n}_e
			{leader} = {{
				war = {{ target = {self.target('e')} casus_belli = {n}_war }}
				character_event = {{ id = {n}.{case}9 days = 1 }}
			}}
			log = "{n}: case {case}: [{n}_l.GetBestName] ([{n}_l.GetID]) goes to war with [{n}_e.GetBestName] ([{n}_e.GetID]) for the test"
		}}
	}}
}}""")

    def join(self, who: str, needs: str) -> None:
        """A ruler at peace who meets `needs` joins L's war as `who`; three tries, since some can't."""
        n = self.name
        pick = f"""random_independent_ruler = {{
	limit = {{
		{n}_free = yes
		war = no
		is_tributary = no
		is_nomadic = no
{needs}
		is_within_diplo_range = {self.target('l')}
		NOT = {{ is_allied_with = {self.target('e')} }}
		NOT = {{ has_truce = {self.target('e')} }}
		NOT = {{ reverse_has_truce = {self.target('e')} }}
	}}
	{n}_take_effect = yes
	save_event_target_as = {n}_{who}
	join_attacker_wars = {self.target('l')}
}}"""
        self.w(pick)
        for _ in range(2):
            self.nested(
                f"if = {{\n\tlimit = {{ NOT = {{ {self.at(who, self.side(who, 'l'))} }} }}", lambda: self.w(pick)
            )

    def begin(self, case: int, *joined: str) -> None:
        """Event <case>1 follows, in the scope of S, once the rulers who had to join (S, unless named) fight on L's
        side. When nobody in L's diplomatic range could (a war in Yugra), the case starts again with other rulers,
        twice at most; after that its checks report nothing, and the harness says so."""
        n = self.name
        self.w(f"""if = {{
	limit = {{
		{(chr(10) + chr(9) * 2).join(self.at(who, self.side(who, 'l')) for who in joined or ('s',))}
	}}
	log = "{n}: case {case}: [{n}_s.GetBestName] ([{n}_s.GetID]) sends men to [{n}_h.GetBestName] ([{n}_h.GetID]) in the war of [{n}_l.GetBestName] ([{n}_l.GetID]) on [{n}_e.GetBestName] ([{n}_e.GetID])"
	{self.target('s')} = {{ character_event = {{ id = {n}.{case}1 }} }}
}}
else_if = {{
	limit = {{ NOT = {{ has_global_flag = {n}_nobody_{case}_2 }} }}
	log = "{n}: case {case}: nobody else in reach of [{n}_l.GetBestName] ([{n}_l.GetID]) can take part, so the case starts again"
	if = {{
		limit = {{ has_global_flag = {n}_nobody_{case} }}
		set_global_flag = {n}_nobody_{case}_2
	}}
	set_global_flag = {n}_nobody_{case}
	character_event = {{ id = {n}.{case}0 days = 1 }}
}}
else = {{ log = "{n}: case {case}: given up, nobody in reach three times" }}""")

    def send(self, answer: str) -> None:
        """S offers H men as the decision does. answer: a, a quarter of the levy under S's banner; b, half of it
        under H's command (the test hooks at the end of alc_effects.txt). H accepts."""
        self.w(f"""save_event_target_as = alc_sender
{self.target('h')} = {{ save_event_target_as = alc_host alc_test_pick_b_effect = yes }}
alc_test_pick_{answer}_effect = yes
alc_open_effect = yes""")

    def arrive(self) -> None:
        self.w(
            """set_character_flag = alc_mustered # an AI ruler at war raises its levies, which would call the men back
set_variable = { which = alc_left value = 30 }
alc_month_effect = yes"""
        )

    def end_war(self) -> None:
        self.w(f"""{self.target('l')} = {{
	any_war = {{
		limit = {{ attacker = {{ character = {self.target('l')} }} }}
		end_war = whitepeace
	}}
}}""")

    def still(self, case: int, body) -> None:
        """body, if S and H still fight side by side; if the war ended by itself, the case starts again, twice at
        most."""
        n = self.name
        self.nested(f"if = {{\n\tlimit = {{ {self.at('s', self.side('s', 'h'))} }}", body)
        self.w(f"""else_if = {{
	limit = {{ NOT = {{ has_global_flag = {n}_again_{case}_2 }} }}
	log = "{n}: case {case}: the war ended by itself, so the case starts again"
	if = {{
		limit = {{ has_global_flag = {n}_again_{case} }}
		set_global_flag = {n}_again_{case}_2
	}}
	set_global_flag = {n}_again_{case}
	character_event = {{ id = {n}.{case}0 days = 1 }}
}}
else = {{ log = "{n}: case {case}: given up, its war ended by itself three times" }}""")

    def files(self, mods: tuple[str, str], cases: int, free: str, wealth: str, triggers: str = "") -> dict[str, str]:
        """Every file of the test. mods: folder and name of the other mod; free: the _free trigger; wealth: what the
        500 gold of _take_effect are for; triggers: further ones."""
        n = self.name
        return {
            "mods.txt": f"allied_contingents\n{mods[0]}\n",
            "log_checks.txt": f"""# Checks on the all-mods run's game.log for the joint test {n} (tools/harness.py report; format there).
count line {n}: case >= {cases}               # {'all three' if cases == 3 else 'both'} cases found their rulers
""",
            f"events/{n}_events.txt": self.text(),
            f"common/cb_types/{n}_cb_types.txt": WAR_CB
            % {"what": f"The war of a case that found none to use (events/{n}_events.txt).", "cb": f"{n}_war"},
            f"common/on_actions/{n}_on_actions.txt": f"""# Starts the joint test of Allied Contingents and {mods[1]} (events/{n}_events.txt).
on_startup = {{
	events = {{
		{n}.1
	}}
}}
""",
            f"common/scripted_effects/{n}_effects.txt": f"""# {n}_take_effect: marks a ruler the test takes, and gives it gold, and health, so that it seldom
# dies of itself before its checks (as tests/game/allied_fleets/common/scripted_effects/). Scope: the ruler.
{n}_take_effect = {{
	set_character_flag = ck2test_ruler
	health = 5
	wealth = 500 # for {wealth}
}}
""",
            f"common/scripted_triggers/{n}_triggers.txt": f"""{free}
# {n}_at_peace: this ruler has 500 men or more, at home, and nobody to answer to. Scope: a character.
{n}_at_peace = {{
	war = no
	is_tributary = no
	is_nomadic = no
	realm_levies = 500
	alc_levies_home_trigger = yes
}}
{triggers}
# {n}_men_away: this ruler's levy is cut for the men it sent. Scope: a character.
{men_away_trigger(n + '_men_away')}""",
        }
