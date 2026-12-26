#!/usr/bin/env python3
"""Generate the in-game tests of Allied Contingents, tests/game/allied_contingents/ (all but on_actions, modifiers,
save and log checks and UI tests, which are written by hand).

Usage: python3 tools/gen/allied_contingents_tests.py [ROOT]   (rewrites the files; ROOT: this repository)

Fifteen cases need the same search for rulers, wars and answers, each in its own chain of events, so the script
is written by the functions below. The comment that heads the events file (HEAD) describes the cases.

An event is a function under @event(number, comment); its lines go in the event's immediate block. With
while_on=n it runs only while the war of case n is on (still).
"""

from contingent_tests import WAR_CB, Script, men_away_trigger, result, write

t = Script("alctest")


# --- Checks --------------------------------------------------------------------------------------


def check(name: str, condition: str) -> None:
    t.w(f"""if = {{ limit = {{ {condition} }} log = "CK2TEST pass {name}" }}
if = {{ limit = {{ NAND = {{ {condition} }} }} log = "CK2TEST fail {name}: [Root.GetBestName] ([Root.GetID])" }}""")


def check_any(name: str, condition: str) -> None:
    """For a check that several rulers take: no fail line, since the harness reports one that nobody passed."""
    t.w(f"""if = {{ limit = {{ {condition} }} log = "CK2TEST pass {name}" }}
else = {{ log = "alctest: [Root.GetBestName] ([Root.GetID]), not so: {name}" }}""")


def not_checked(names, why: str) -> None:
    for name in names:
        t.w(f'log = "CK2TEST pass {name}: not checked, {why}"')


def guard(condition: str, body, why: str) -> None:
    """body, if condition holds; otherwise the log says that its checks were left out."""
    t.nested(f"if = {{\n\tlimit = {{ {condition} }}", body)
    t.w(f'else = {{ log = "alctest: {why}, not checked" }}')


def needs(dlc: str, body, names) -> None:
    """body with the DLC on; without it each of its checks says so (docs/dlc-testing.md)."""
    t.nested(f'if = {{\n\tlimit = {{ has_dlc = "{dlc}" }}', body)
    t.nested("else = {", lambda: not_checked(names, f"{dlc} is not active"))


# --- Rulers and wars -----------------------------------------------------------------------------


def target(who) -> str:
    return f"event_target:alctest_{who}"


def host(case: int, condition: str) -> str:
    """H of the case meets the condition."""
    return f"{target(f'h{case}')} = {{ {condition} }}"


def free(levies, extra: str = "") -> str:
    """An AI ruler at peace, its levies at home, whom no test has taken."""
    return f"""		is_landed = yes
		ai = yes
		war = no
		is_tributary = no
		is_nomadic = no
		realm_levies = {levies}
		alc_levies_home_trigger = yes
		NOT = {{ has_character_flag = ck2test_ruler }}""" + extra


def unbound(who: str) -> str:
    """Nothing keeps this ruler from a war with `who`."""
    return "".join(
        f"\n\t\tNOT = {{ {bond} = {target(who)} }}"
        for bond in ("is_allied_with", "has_non_aggression_pact_with", "has_truce", "reverse_has_truce")
    )


def war_for(case: int, leader: str, side: str, levies, then, own=False, near="", foe="", leader_is=None) -> None:
    """Finds the leader of a war on `side`, and its enemy E; if there is none, or own, two rulers at peace go
    to war (alctest_war). then(days) gives the script that fires the next event. near: further conditions on the
    leader, foe: on E; leader_is replaces every condition on a leader at peace."""
    enemy, who = f"e{case}", target(leader)
    other = "defender" if side == "attacker" else "attacker"
    first, second = (leader, enemy) if side == "attacker" else (enemy, leader)
    if not own:
        t.w(f"""
clr_global_flag = alctest_war_{case}
random_independent_ruler = {{
	limit = {{
		is_landed = yes
		ai = yes
		is_primary_war_{side} = yes
		realm_levies = {levies}
		NOT = {{ has_character_flag = ck2test_ruler }}{near}
		any_war = {{
			{side} = {{ character = PREVPREV }}
			{other} = {{ realm_levies = {levies} NOT = {{ has_character_flag = ck2test_ruler }} }}
		}}
	}}
	set_global_flag = alctest_war_{case}
	set_character_flag = ck2test_ruler
	save_event_target_as = alctest_{leader}
	wealth = 500
	any_war = {{
		limit = {{
			{side} = {{ character = {who} }}
			{other} = {{ realm_levies = {levies} NOT = {{ has_character_flag = ck2test_ruler }} }}
		}}
		{other} = {{
			set_character_flag = ck2test_ruler
			save_event_target_as = alctest_{enemy}
		}}
	}}
	{then(0)}
}}""")
    foe_is = free(levies, f"\n\t\tis_within_diplo_range = {who}{unbound(leader)}{foe}").replace("\n", "\n\t")
    script = f"""random_independent_ruler = {{
	limit = {{
{leader_is or free(levies, near)}
	}}
	set_character_flag = ck2test_ruler
	save_event_target_as = alctest_{leader}
	wealth = 500
	random_independent_ruler = {{
		limit = {{
	{foe_is}
		}}
		set_character_flag = ck2test_ruler
		save_event_target_as = alctest_{enemy}
		{target(first)} = {{ war = {{ target = {target(second)} casus_belli = alctest_war }} }}
		log = "alctest: case {case}: [alctest_{first}.GetBestName] ([alctest_{first}.GetID]) goes to war with [alctest_{second}.GetBestName] ([alctest_{second}.GetID]) for the test"
		{then(2)}
	}}
}}"""
    if own:
        t.w(script)
    else:
        t.nested(f"if = {{\n\tlimit = {{ NOT = {{ has_global_flag = alctest_war_{case} }} }}", lambda: t.w(script))


def find(case: int, side="attacker", strong=False, sender_leads=False, own=False, near="", dies=False) -> None:
    """Event <case>9: the war, led by H, or by S with sender_leads. Event <case>8 follows. dies: the leader will, and
    some wars end with it (Harald Hardrada's for England, run 51814311939); then the case starts again with two rulers
    at peace."""
    leader = f"{'s' if sender_leads else 'h'}{case}"

    def then(days):
        return (
            f"{target(leader)} = {{ character_event = {{ id = alctest.{case}8{f' days = {days}' if days else ''} }} }}"
        )

    levies = 1500 if strong else 500
    if not dies:
        war_for(case, leader, side, levies, then, own, near)
        return
    t.nested(
        f"if = {{\n\tlimit = {{ NOT = {{ has_global_flag = alctest_again_{case}_1 }} }}",
        lambda: war_for(case, leader, side, levies, then, own, near),
    )
    t.nested("else = {", lambda: war_for(case, leader, side, levies, then, True, near))


def restart(case: int, kind: str, times: int, why: str) -> None:
    """An else_if: the case starts again with another war, `times` at most; kind names the global flags that count."""
    flag = f"alctest_{kind}_{case}_"
    steps = "".join(
        f"\n\tif = {{\n\t\tlimit = {{ has_global_flag = {flag}{i} }}\n\t\tset_global_flag = {flag}{i + 1}\n\t}}"
        for i in range(times - 1, 0, -1)
    )
    t.w(f"""else_if = {{
	limit = {{ NOT = {{ has_global_flag = {flag}{times} }} }}
	log = "alctest: case {case}: {why}, so the case looks for another"{steps}
	set_global_flag = {flag}1
	character_event = {{ id = alctest.{case}9 days = 1 }}
}}""")


def allied(case: int, side="attacker", s=None, h=None) -> str:
    """S and H fight on one side; s and h: other names for the two."""
    s, h = target(s or f"s{case}"), target(h or f"h{case}")
    return f"{h} = {{ any_war = {{ any_{side} = {{ character = {h} }} any_{side} = {{ character = {s} }} }} }}"


def join(case: int, side="attacker", sender_leads=False, levies=1200) -> None:
    """Event <case>8: the third ruler, at peace, joins the leader; event <case>0 follows, in the scope of S.
    If nobody can, the case looks for another war, three times at most."""
    leader, joiner = ("s", "h") if sender_leads else ("h", "s")
    s, h, e = f"s{case}", f"h{case}", f"e{case}"
    pick = f"""random_independent_ruler = {{
	limit = {{
{free(levies)}
		is_within_diplo_range = {target(f'{leader}{case}')}
		NOT = {{ is_allied_with = {target(e)} }}
		NOT = {{ has_truce = {target(e)} }}
		NOT = {{ reverse_has_truce = {target(e)} }}
	}}
	set_character_flag = ck2test_ruler
	set_global_flag = alctest_joiner_{case}
	save_event_target_as = alctest_{joiner}{case}
	wealth = 500
	join_{side}_wars = {target(f'{leader}{case}')}
}}"""
    t.w(f"clr_global_flag = alctest_joiner_{case}")
    t.w(pick)
    for _ in range(2):  # some can't join, for a reason no trigger tells
        t.nested(f"if = {{\n\tlimit = {{ NOT = {{ {allied(case, side)} }} }}", lambda: t.w(pick))
    t.w(
        f"""log = "alctest: case {case}, [alctest_{s}.GetBestName] ([alctest_{s}.GetID]) with [alctest_{h}.GetBestName] ([alctest_{h}.GetID]) against [alctest_{e}.GetBestName] ([alctest_{e}.GetID])"
if = {{
	limit = {{ {allied(case, side)} }}
	{target(s)} = {{ character_event = {{ id = alctest.{case}0 }} }}
}}
else_if = {{
	limit = {{ has_global_flag = alctest_joiner_{case} }}
	log = "alctest: case {case}: the war is not joined at once"
	{target(s)} = {{ character_event = {{ id = alctest.{case}0 days = 2 }} }}
}}"""
    )
    restart(case, "retry", 3, "nobody can join this war")


def still(case: int, body, **who) -> None:
    """body, if the war of the case is still on; if it ended by itself, the case starts again with another pair, three
    times at most. who: as for allied."""
    t.nested(f"if = {{\n\tlimit = {{ {allied(case, **who)} }}", body)
    restart(case, "again", 3, "the war ended by itself")


def event(number: int, comment: str, while_on: int = 0, trigger: str = "", **who):
    """Decorator: the function's lines are event alctest.<number>. while_on, a case, and who: as for still."""

    def add(body):
        head = f"alctest.{number}" + (" " if comment.startswith("(") else ": ") + comment
        t.event(number, head, trigger)((lambda: still(while_on, body, **who)) if while_on else body)
        return body

    return add


# --- Steps of a contingent -----------------------------------------------------------------------


def offer(case: int, sender: str, ally: str) -> None:
    """S makes H the offer, as the decision does; a to d: the options they pick (test hooks, alc_effects.txt)."""
    t.w(f"""
save_event_target_as = alc_sender
{target(f'h{case}')} = {{ save_event_target_as = alc_host alc_test_pick_{ally}_effect = yes }}
alc_test_pick_{sender}_effect = yes
alc_open_effect = yes""")


def month() -> None:
    t.w("alc_month_effect = yes")


def arrive() -> None:
    t.w("set_character_flag = alc_mustered\nset_variable = { which = alc_left value = 30 }")
    month()


def served(case: int) -> None:
    """Half a year of service that cost 20 gold, for an ally with 1,000 men and gold: set by hand, so that the
    reward does not hang on how large and rich a ruler H is. An ally pays no more than it has."""
    t.w(f"""set_variable = {{ which = alc_months value = 6 }}
set_variable = {{ which = alc_spent value = 20 }}
set_variable = {{ which = alc_host_men value = 1000 }}
{host(case, "wealth = 500")}""")


def end_war(case: int, how: str, side="attacker") -> None:
    h = target(f"h{case}")
    t.w(f"""{h} = {{
	any_war = {{
		limit = {{
			{side} = {{ character = {h} }}
			any_{side} = {{ character = {target(f's{case}')} }}
		}}
		end_war = {how}
	}}
}}""")


def let_go(case: int, who="she") -> None:
    """The case is over, and other tests may take its rulers."""
    t.w("\n".join(f"{target(f'{x}{case}')} = {{ clr_character_flag = ck2test_ruler }}" for x in who))


def send_400(ally: str, option: str) -> None:
    """S sends `ally` 400 men by the steps of alc_open_effect, without its question; a: under its own banner, b:
    under the ally's command."""
    t.w(f"""save_event_target_as = alc_sender
{target(ally)} = {{ save_event_target_as = alc_host alc_test_pick_b_effect = yes }}
alc_test_pick_{option}_effect = yes
set_character_flag = alc_sending
alc_find_war_effect = yes
alc_find_place_effect = yes
alc_find_way_effect = yes
set_variable = {{ which = alc_m25 value = 400 }}
set_variable = {{ which = alc_share value = 25 }}
alc_choose_share_effect = yes""")


# The ruler has a county to give away, for `landed`.
SPARE = "\n\t\tany_demesne_title = { can_be_given_away = yes tier = count location = { is_capital = no } }"


def landed(who: str) -> None:
    """The heir of `who` rules land of its own before the death: a landed heir loses the dead ruler's event army."""
    t.w(f"""{target(who)} = {{
	current_heir = {{ save_event_target_as = alctest_heir_{who} }}
	if = {{
		limit = {{ event_target:alctest_heir_{who} = {{ is_landed = no }} }}
		random_demesne_title = {{
			limit = {{
				can_be_given_away = yes
				tier = count
				location = {{ is_capital = no }}
			}}
			grant_title = event_target:alctest_heir_{who}
		}}
	}}
}}
if = {{
	limit = {{ event_target:alctest_heir_{who} = {{ is_landed = yes }} }}
	log = "alctest: the heir of [alctest_{who}.GetBestName] ([alctest_{who}.GetID]) holds land: [alctest_heir_{who}.GetBestName] ([alctest_heir_{who}.GetID])"
}}
else = {{ log = "alctest: the heir of [alctest_{who}.GetBestName] ([alctest_{who}.GetID]) holds no land" }}""")


# --- What the tests do ---------------------------------------------------------------------------

HEAD = """In-game tests for allied_contingents, run by tools/campaign.sh through tools/harness.py
(docs/test-pipeline.md, "Writing testable mods"). The run loads a 1067 save in observe mode, so
every ruler is AI; the tests open the offer as the decision does (alc_open_effect) and steer each
answer with the mod's test hooks (alc_test_pick_a_effect to _d and _none).

alctest.n9 finds, for case n, a ruler who leads a war (H, alctest_hn) and its enemy (E); when the other
tests have taken them all, two rulers at peace go to war for it (common/cb_types/alctest_cb_types.txt).
alctest.n8 finds a ruler at peace (S, alctest_sn), who joins the war on H's side. Case 1 runs at the game's own pace;
the others call the monthly check (alc_month_effect) themselves, so that each is over within days.
Should the war of one end by itself even so, the case starts again, once, with another pair; when nobody can
join it, the case looks for another war, up to three times.
- 1: half the levy under H's command, march, a month's pay, victory.
- 2: a quarter under S's own banner, handed to a courtier and back to who holds the title (alc_take_over_effect), H pays from the third month, no victor.
- 3: under a defender's command, and the defender loses.
- 4: the command goes back to who holds the ally's title (alc_new_host_effect); called home; then men who did not disband at once.
- 5: every way to say no, then a contingent whose war ends while it marches.
- 6: S leads the war and dies, and the heir, who has land already (landed), takes over; then nothing is left of the men. (The heir
  of a ruler who only joined a war is not in it any more, docs/ck2-notes.md.)
- 7: H dies, its heir, who has land already, takes over; then the two no longer share a war. S sends the heir men again, and goes
  to war with it.
- 8: a quarter of the levy under S's own banner, in the field when the year ends, so that the save the run
  leaves holds a contingent (save_checks.txt).
- 9: 2,000 men under S's own banner, the only army of S (two rulers try), whose realm has lost all its levies before:
  their deeds count as S's part in the war (war_participation, vanilla/ChangeLog.txt).
- 10: at peace, without an ally: the levy shrinks by the men sent, or fewer go (alc_muster_effect), and the
  survivors come back (six rulers try).
- 11: a ruler whose retinue is in the field joins a war and sends men (needs Legacy of Rome).
- 12: a nomad ally receives men, under either command, and no nomad ruler can send any (needs Horse Lords).
- 13: a doge or patrician at peace: the family palace's levy counts, and shrinks with the rest.
- 14: a doge joins a war and sends men (whether a player could, needs The Republic).
- 15: a retinue at peace keeps its men when a contingent stands beside it and goes home, and while the levy is
  cut (every ruler tries whose retinue has grown enough by October; needs Legacy of Rome).
The checks of a case whose DLC is off pass as "not checked" (docs/dlc-testing.md).
Every ruler a case takes gets ck2test_ruler, which the tests of all mods share, and no case takes one
who has it (docs/test-pipeline.md).
Constructs: end_war (vanilla/events/rip_flavor_events.txt; reverse_demand, the defender's victory:
reference/emf/EMF/events/emf_debug.txt), join_attacker_wars and
join_defender_wars (vanilla/events/HF_sainthood_events.txt), death
(vanilla/events), set_global_flag (tests/game/_template)."""
t.comment(HEAD)

# The checks of the cases that need a DLC.
RETINUE = (
    "a retinue in the field is no raised levy",
    "a ruler whose retinue is in the field can send men",
    "a retinue keeps its men while a contingent comes and goes",
    "the count notices a retinue cut down on purpose",
)
NOMAD = (
    "no nomad ruler can send men",
    "a nomad ally receives men under their own banner",
    "a nomad ally commands the men it is lent",
    "a nomad ally rewards the men it commanded",
)
DOGE = (
    "a family palace's levy counts with that of the other holdings",
    "the men sent leave the family palace too",
)
DOGE_WAR = ("a doge can send men", "the men of a doge arrive")
IN_FIELD = "any_army = { location = { is_land = yes } }"
NONE_YET = "if = {\n\tlimit = { NOT = { has_global_flag = alctest_found } }"
# The men of a ruler's realm but for its own holdings' levies: its retinue and what its vassals owe. No trigger or value
# gives a retinue's men, but realm_levies counts them (run 51766379038: both grew by ten men a month).
REST = """save_event_target_as = alc_sender
alc_count_levy_effect = yes
export_to_variable = {{ which = {var} value = realm_levies }}
subtract_variable = {{ which = {var} which = alc_total }}"""


def lines(tabs: int, text: str) -> str:
    return "\n".join("\t" * (tabs - 1) + line for line in text.split("\n"))


# --- The start -----------------------------------------------------------------------------------


@event(
    1,
    "the first ruler on_startup reaches starts the tests, once. The game has counted no levies on\n"
    "the day a save is loaded (docs/ck2-notes.md), so the cases begin two days later.",
    trigger="""is_ruler = yes
age = 16 # young enough to live through the year of the tests
NOT = { age = 35 }
NOT = { has_character_flag = ck2test_ruler }
NOT = { has_global_flag = alc_test_started }""",
)
def _():
    t.w("""set_global_flag = alc_test_started
add_trait = immortal # it runs the cases (pattern: vanilla/events/rip_eternal_life_events.txt)
set_character_flag = ck2test_ruler # no other mod's test may end this ruler, whose events run the cases
character_event = { id = alctest.3 days = 2 }
character_event = { id = alctest.5 days = 3 }
character_event = { id = alctest.6 days = 3 }
character_event = { id = alctest.19 days = 3 } # a second pair for case 1, whose war can end by itself first
character_event = { id = alctest.89 days = 346 }
character_event = { id = alctest.89 days = 347 } # likewise for case 8
character_event = { id = alctest.2 days = 360 }""")


@event(2, "(day 361): every case has reported.")
def _():
    t.w('log = "CK2TEST done"')


def pick_doges() -> None:
    """A doge each for cases 13 and 14. For case 13, at peace, a patrician will do, who has a family palace too: other
    mods' tests want the three doges for their ships."""

    def pick(scope: str, first: int, kind: str) -> None:
        t.w(f"""{scope} = {{
	limit = {{
{free(500, chr(10) + chr(9) * 2 + kind)}
	}}
	set_global_flag = alctest_found
	set_character_flag = ck2test_ruler
	character_event = {{ id = alctest.{first} }}
}}""")

    for first, names in ((130, DOGE), (149, DOGE_WAR)):
        t.w("clr_global_flag = alctest_found")
        pick("random_independent_ruler", first, "is_merchant_republic = yes")
        if first == 130:
            t.nested(
                NONE_YET, lambda: pick("random_playable_ruler", first, f"is_patrician = yes NOT = {{ {IN_FIELD} }}")
            )
        t.nested(NONE_YET, lambda: not_checked(names, "no doge is free"))


def pick_retinues() -> None:
    """The rulers who have a retinue in the field: one at peace for case 11; for case 15 event 159 comes back late in
    the year, since the retinues the AI has in January 1067 are a man or twenty strong."""
    t.w(f"""set_global_flag = alctest_no_retinue
any_playable_ruler = {{
	limit = {{ is_landed = yes is_nomadic = no }}
{lines(2, REST.format(var="alctest_rest0"))}
	set_character_flag = alctest_rest_known
	export_to_variable = {{ which = alctest_points value = retinue_points_used }}
	if = {{
		limit = {{ war = no {IN_FIELD} check_variable = {{ which = alctest_points value = 1 }} }}
		if = {{
			limit = {{ alc_levies_home_trigger = yes }}
			clr_global_flag = alctest_no_retinue
			log = "alctest: [This.GetBestName] ([This.GetID]) at peace has a retinue of [This.alctest_points.GetValue] points in the field, and no levy raised"
		}}
		else = {{ log = "alctest: [This.GetBestName] ([This.GetID]) at peace has a retinue of [This.alctest_points.GetValue] points, and the game says its levies are raised" }}
	}}
}}""")
    check(RETINUE[0], "NOT = { has_global_flag = alctest_no_retinue }")
    t.w(f"""random_independent_ruler = {{
	limit = {{
{free(1200)}
		{IN_FIELD}
		check_variable = {{ which = alctest_points value = 1 }}
	}}
	set_character_flag = ck2test_ruler
	character_event = {{ id = alctest.119 }}
}}
character_event = {{ id = alctest.159 days = 270 }}""")


@event(3, "(day 3, called day 1 below): the cases that end within days, and case 1.")
def _():
    pick_doges()
    needs("Legacy of Rome", pick_retinues, RETINUE)
    needs("Horse Lords", lambda: t.w("character_event = { id = alctest.129 }"), NOMAD)
    for case in (1, 2, 4, 5, 7, 6, 3):
        t.w(f"character_event = {{ id = alctest.{case}9 }}")


def open_case(case: int, find_as: dict, join_as: dict) -> None:
    """Events <case>9 and <case>8: the rulers of the case."""
    event(case * 10 + 9, f"finds the war for case {case}.")(lambda: find(case, **find_as))
    event(case * 10 + 8, "(ROOT = the ruler who leads it): finds the ruler who joins it.")(
        lambda: join(case, **join_as)
    )


open_case(1, {"strong": True}, {})
open_case(2, {}, {})
open_case(3, {"side": "defender"}, {"side": "defender"})
open_case(4, {}, {})
open_case(5, {}, {})
# A nomad has no levy to raise, and can't send men in play (a Khagan led the war found in run 51844791921).
NO_NOMAD = "\n\t\tis_nomadic = no"
open_case(6, {"sender_leads": True, "near": SPARE + NO_NOMAD, "dies": True}, {"sender_leads": True})
open_case(7, {"near": SPARE, "dies": True}, {})
open_case(8, {"own": True}, {"levies": 100})

# --- Case 1 ------------------------------------------------------------------------------------------


@event(10, "(day 1, ROOT = S of case 1): half the levy, under H's command, at S's cost.", while_on=1)
def _():
    offer(1, "b", "b")
    t.next(11, 3)


@event(
    11,
    "(day 4): the men are on their way; the march is cut to a month.\nalc_mustered: an AI ruler at war may have raised its levies, which would call the men back (case 6).",
)
def _():
    check(
        "an accepted contingent leaves",
        "has_character_flag = alc_month has_character_flag = alc_marching is_variable_equal = { which = alc_kind value = 2 } is_variable_equal = { which = alc_share value = 50 }",
    )
    check("the levy is cut while the men are away", "alctest_men_away_trigger = yes")
    check(
        "the ally knows it hosts a contingent", host(1, "has_character_flag = alc_hosting alc_host_free_trigger = no")
    )
    check("no second contingent while one is out", "NOT = { alc_free_to_send_trigger = yes }")
    t.w("set_character_flag = alc_mustered\nset_variable = { which = alc_left value = 30 }")
    t.next(12, 33)


@event(12, "(day 37): arrived.")
def _():
    def body():
        check(
            "the men arrive under the ally's command",
            host(1, "has_earmarked_regiments = alc_lent")
            + " NOT = { has_character_flag = alc_marching } NOT = { has_earmarked_regiments = alc_own }",
        )
        t.next(13, 32)

    guard("has_character_flag = alc_month", body, "case 1, its war ended by itself")


@event(
    13,
    "(day 69): S paid H for a month; then H wins the war. Six months, an ally of 1,000 men\nand its gold are set by hand (served).",
)
def _():
    def body():
        check(
            "a month of service is counted and paid",
            "check_variable = { which = alc_months value = 1 } check_variable = { which = alc_spent value = 0.1 }",
        )
        t.w('log = "alctest: [This.alc_months.GetValue] months, [This.alc_spent.GetValue] gold spent"')
        served(1)
        end_war(1, "success")
        t.next(14, 2)

    guard("has_character_flag = alc_month", body, "case 1, its war ended by itself")


@event(14, "(day 71): the reward and the way home.")
def _():
    check(
        "a victory ends the contingent as won",
        result(1) + " NOT = { has_character_flag = alc_month } NOT = { has_character_flag = alc_sending }",
    )
    check(
        "the ally gives prestige and gold after a victory",
        "check_variable = { which = alc_prize value = 1 } check_variable = { which = alc_gold value = 1 }",
    )
    check(
        "the men leave the ally at peace",
        host(1, "NOT = { has_earmarked_regiments = alc_lent } NOT = { has_character_flag = alc_hosting }"),
    )
    check(
        "the survivors come home to the levy",
        "has_character_modifier = alc_men_return NOT = { alctest_men_away_trigger = yes }",
    )
    check(
        "the ally is grateful for men it commanded",
        host(1, "has_opinion_modifier = { who = event_target:alctest_s1 modifier = alc_opinion_sent_men }"),
    )
    let_go(1)


# --- Case 2 ------------------------------------------------------------------------------------------


@event(20, "(day 1, ROOT = S of case 2): a quarter, under S's own banner; H agrees to pay.", while_on=2)
def _():
    offer(2, "a", "a")
    t.next(21, 2)


@event(21, "(day 3): the men arrive (a monthly check by hand).", while_on=2)
def _():
    check(
        "an ally who started the war can agree to pay",
        "has_character_flag = alc_month has_character_flag = alc_offensive has_character_flag = alc_host_pays",
    )
    arrive()
    check("the men arrive under their own banner", "has_earmarked_regiments = alc_own")
    check(
        "the ally hosts nothing when the sender commands",
        host(2, "NOT = { has_character_flag = alc_hosting } NOT = { has_earmarked_regiments = alc_lent }"),
    )
    t.w("""# The contract goes to a courtier, as to an heir who never gets the title: it comes back to who holds it.
primary_title = { save_event_target_as = alc_own_title }
current_heir = { save_event_target_as = alc_heir save_event_target_as = alctest_c2 }
random_courtier = {
	limit = { is_landed = no }
	save_event_target_as = alc_heir
	save_event_target_as = alctest_c2
}
alc_find_host_effect = yes
alc_hand_over_effect = yes
alc_men_home_effect = yes
alc_forget_effect = yes""")
    check(
        "a contingent can pass to another ruler's name",
        "NOT = { has_character_flag = alc_sending } event_target:alctest_c2 = { has_character_flag = alc_sending is_variable_equal = { which = alc_kind value = 1 } }",
    )
    t.w("event_target:alctest_c2 = { alc_take_over_effect = yes }")
    check(
        "a contingent follows the title, not the heir who missed it",
        "has_character_flag = alc_month has_character_flag = alc_host_pays has_earmarked_regiments = alc_own is_variable_equal = { which = alc_kind value = 1 } alctest_men_away_trigger = yes persistent_event_target:alc_host_ruler = { character = event_target:alctest_h2 } event_target:alctest_c2 = { NOT = { has_character_flag = alc_sending } NOT = { has_character_flag = alc_men_due } }",
    )
    t.next(22, 1)


@event(22, "(day 4): three months of service by hand; then peace without a victor.", while_on=2)
def _():
    t.w("export_to_variable = { which = alctest_w0 value = wealth }")
    month()
    t.w("""export_to_variable = { which = alctest_w1 value = wealth }
subtract_variable = { which = alctest_w1 which = alctest_w0 }""")
    check(
        "the ally pays nothing in the first month",
        "is_variable_equal = { which = alctest_w1 value = 0 } is_variable_equal = { which = alc_months value = 1 }",
    )
    month()
    t.w("export_to_variable = { which = alctest_w0 value = wealth }")
    month()
    t.w('''export_to_variable = { which = alctest_w1 value = wealth }
subtract_variable = { which = alctest_w1 which = alctest_w0 }
log = "alctest: the ally paid [This.alctest_w1.GetValue] of [This.alc_cost.GetValue] gold in the third month"''')
    check(
        "the ally pays from the third month",
        "check_variable = { which = alctest_w1 value = 0.05 } is_variable_equal = { which = alc_months value = 3 }",
    )
    end_war(2, "whitepeace")
    t.next(23, 1)


@event(23, "(day 5): home again.")
def _():
    check(
        "peace without a victor ends the contingent as drawn", result(2) + " NOT = { has_character_flag = alc_month }"
    )
    check(
        "no reward for men under their own banner",
        "is_variable_equal = { which = alc_prize value = 0 } is_variable_equal = { which = alc_gold value = 0 }",
    )
    check("the sender's contingent is disbanded at peace", "NOT = { has_earmarked_regiments = alc_own }")
    let_go(2)


# --- Case 3 ------------------------------------------------------------------------------------------


@event(30, "(day 1, ROOT = S of case 3): men for a defender.", while_on=3, side="defender")
def _():
    offer(3, "b", "b")
    t.next(31, 2)


@event(31, "(day 3): arrived; half a year of service (served); then the attacker wins.", while_on=3, side="defender")
def _():
    check(
        "a contingent can serve a defender",
        "has_character_flag = alc_month has_character_flag = alc_defending NOT = { has_character_flag = alc_offensive }",
    )
    arrive()
    month()
    served(3)
    t.w("""persistent_event_target:alc_foe = { save_event_target_as = alctest_e3 }
event_target:alctest_e3 = {
	any_war = {
		limit = {
			attacker = { character = event_target:alctest_e3 }
			any_defender = { character = event_target:alctest_s3 }
		}
		end_war = success
	}
}""")
    t.next(32, 1)


@event(32, "(day 4): the defeat.")
def _():
    check("a defender's defeat ends the contingent as beaten", result(3) + " NOT = { has_character_flag = alc_month }")
    check(
        "a defeat brings no gold",
        "is_variable_equal = { which = alc_gold value = 0 } check_variable = { which = alc_prize value = 1 }",
    )
    let_go(3)


# --- Case 4 ------------------------------------------------------------------------------------------


def late():
    t.w("""# As if a hundred men had been at sea and had not disbanded (alc_dismiss_own_effect).
capital_scope = { save_event_target_as = alctest_home }
spawn_unit = {
	owner = THIS
	province = event_target:alctest_home
	home = event_target:alctest_home
	troops = { light_infantry = { 100 100 } }
	earmark = alc_own
}
set_character_flag = alc_own_late
character_event = { id = alc.44 days = 5 }""")
    check(
        "no new contingent while old men are still under arms",
        "has_earmarked_regiments = alc_own NOT = { alc_free_to_send_trigger = yes }",
    )
    t.next(43, 6)


@event(40, "(day 1, ROOT = S of case 4): men to be called home.", while_on=4)
def _():
    offer(4, "b", "b")
    t.next(41, 2)


@event(41, "(day 3): arrived; called home after half a year of service (served).", while_on=4)
def _():
    arrive()
    check("the men are there before they are called home", host(4, "has_earmarked_regiments = alc_lent"))
    t.w("""# As if H were the ruler who got the title at an ally's death, and a courtier the heir who missed it.
event_target:alctest_h4 = {
	clr_character_flag = alc_hosting
	primary_title = { save_event_target_as = alc_host_title }
	current_heir = { save_event_target_as = alc_host_heir save_event_target_as = alctest_c4 }
	random_courtier = {
		limit = { is_landed = no }
		save_event_target_as = alc_host_heir
		save_event_target_as = alctest_c4
	}
}
event_target:alctest_c4 = { set_character_flag = alc_hosting }
save_persistent_event_target = { name = alc_host_title scope = event_target:alc_host_title }
save_persistent_event_target = { name = alc_host_ruler scope = event_target:alctest_c4 }
alc_new_host_effect = yes""")
    check(
        "the command follows the title, not the heir who missed it",
        "persistent_event_target:alc_host_ruler = { character = event_target:alctest_h4 } "
        + host(4, "has_character_flag = alc_hosting has_earmarked_regiments = alc_lent")
        + " event_target:alctest_c4 = { NOT = { has_character_flag = alc_hosting } }",
    )
    served(4)
    t.w(
        """export_to_variable = { which = alctest_gold value = wealth }
export_to_variable = { which = alctest_fame value = prestige }
alc_recall_effect = yes
export_to_variable = { which = alctest_gold1 value = wealth }
export_to_variable = { which = alctest_fame1 value = prestige }
subtract_variable = { which = alctest_gold1 which = alctest_gold }
subtract_variable = { which = alctest_fame1 which = alctest_fame }
log = "alctest: called home, [This.GetBestName] ([This.GetID]) got [This.alctest_gold1.GetValue] gold and [This.alctest_fame1.GetValue] prestige\""""
    )
    check(
        "men called home bring no reward",
        "NOT = { check_variable = { which = alctest_gold1 value = 0.5 } } NOT = { check_variable = { which = alctest_fame1 value = 0.5 } }",
    )
    t.next(42, 1)


@event(42, "(day 4): what it cost.")
def _():
    check(
        "men called home leave the ally",
        result(5)
        + " NOT = { has_character_flag = alc_month } "
        + host(4, "NOT = { has_earmarked_regiments = alc_lent } NOT = { has_character_flag = alc_hosting }"),
    )
    check(
        "the ally minds that they left",
        host(4, "has_opinion_modifier = { who = event_target:alctest_s4 modifier = alc_opinion_called_men_home }"),
    )
    late()


@event(43, "(day 10): alc.44 has tried again.")
def _():
    check(
        "men who did not disband are sent home later",
        "NOT = { has_earmarked_regiments = alc_own } NOT = { has_character_flag = alc_own_late } alc_free_to_send_trigger = yes",
    )
    let_go(4)


# --- Case 5 ------------------------------------------------------------------------------------------


@event(
    50,
    "(day 1, ROOT = S of case 5): never mind at the first question, then at the second (three\nquarters of the levy), then H declines, then it accepts. All on one day: an AI ruler raises its\nlevies soon after it joins a war, and then it has nobody to offer.",
    while_on=5,
)
def _():
    offer(5, "d", "b")
    check(
        "an offer dropped at once leaves nothing",
        "NOT = { has_character_flag = alc_sending } alc_free_to_send_trigger = yes",
    )
    offer(5, "c", "b")
    check(
        "an offer dropped at the second question leaves nothing",
        "NOT = { has_character_flag = alc_sending } is_variable_equal = { which = alc_share value = 75 }",
    )
    offer(5, "a", "c")
    check(
        "a declined offer leaves nothing",
        "NOT = { has_character_flag = alc_sending } NOT = { alctest_men_away_trigger = yes }",
    )
    offer(5, "a", "b")
    t.next(51, 1)


@event(51, "(day 2): the defender wins while the men march (alc.51).", while_on=5)
def _():
    check("a second offer is taken after a refusal", "has_character_flag = alc_marching")
    t.w("set_character_flag = alc_mustered")
    end_war(5, "reverse_demand")
    t.next(52, 1)


@event(52, "(day 3): home.")
def _():
    check("men whose war ends turn back", result(6) + " NOT = { has_character_flag = alc_month }")
    check(
        "men who turn back are in the levy again",
        "has_character_modifier = alc_men_return NOT = { alctest_men_away_trigger = yes }",
    )
    let_go(5)


# --- Case 6 ------------------------------------------------------------------------------------------


def tell(who, when):
    """Logs which parts of the contingent the ruler `who` has, for a check that failed."""
    say = lambda x: f'log = "alctest: case 6, {when}: [This.GetBestName] ([This.GetID]) {x}"'
    t.w(f"event_target:alctest_{who} = {{")
    for c, yes, no in (
        ("has_earmarked_regiments = alc_own", "has the men", "has none of the men"),
        ("has_character_flag = alc_month", "has the contract", "has no contract"),
        ("alctest_men_away_trigger = yes", "has its levy cut", "has its whole levy"),
    ):
        t.w(f"\tif = {{ limit = {{ {c} }} {say(yes)} }}\n\telse = {{ {say(no)} }}")
    t.w("}")


@event(
    60,
    "(day 1, ROOT = S of case 6): 400 men of a ruler who dies. The steps of alc_open_effect\nwithout its question, since a war leader has its levies raised.",
    while_on=6,
)
def _():
    t.w("current_heir = { set_character_flag = ck2test_ruler }")
    send_400("h6", "a")
    t.next(61, 2)


@event(61, "(day 3): the men stay at home, since their lord has raised its levies. A second try.", while_on=6)
def _():
    check("the leader of a war has its levies raised", "alc_levies_home_trigger = no")
    month()
    check(
        "nobody leaves once the sender has raised its levies",
        result(7) + " NOT = { has_character_flag = alc_month } NOT = { alctest_men_away_trigger = yes }",
    )
    t.w("""event_target:alctest_h6 = { alc_test_pick_b_effect = yes }
alc_test_pick_a_effect = yes
set_character_flag = alc_sending
alc_find_war_effect = yes
alc_find_place_effect = yes
alc_find_way_effect = yes
alc_choose_share_effect = yes""")
    t.next(65, 2)


@event(65, "(day 5): arrived.", while_on=6)
def _():
    arrive()
    tell("s6", "the men arrived")
    landed("s6")
    t.w("""primary_title = { save_event_target_as = alctest_t6 }
character_event = { id = alctest.62 days = 1 }""")


@event(62, "(day 6): S dies.", while_on=6)
def _():
    tell("s6", "before the death")
    t.w(
        """event_target:alctest_h6 = { character_event = { id = alctest.66 days = 1 } character_event = { id = alctest.63 days = 3 } }
death = { death_reason = death_natural }"""
    )


# After the death: S's title leads to its heir.
HEIR = """event_target:alctest_t6 = {
	holder_scope = { save_event_target_as = alctest_s6b }
}"""


@event(66, "(day 7, ROOT = H of case 6): in the log only, what the heir has.")
def _():
    t.w(HEIR)
    tell("s6b", "a day after the death")


def heir_has_men():
    tell("s6b", "three days after the death")
    check(
        "the heir takes the contingent over",
        "event_target:alctest_s6b = { has_character_flag = alc_month has_earmarked_regiments = alc_own is_variable_equal = { which = alc_kind value = 1 } alctest_men_away_trigger = yes }",
    )
    t.w("""event_target:alctest_s6b = {
	disband_event_forces = alc_own
	character_event = { id = alctest.64 days = 1 }
}""")


@event(63, "(day 9, ROOT = H of case 6): the heir has the men; then nothing is left of them.")
def _():
    t.w(HEIR)
    still(6, heir_has_men, s="s6b")


@event(64, "(day 10, ROOT = the heir): the monthly check finds nobody.")
def _():
    t.w("set_character_flag = alc_men_due # as on the day after an ally's death, before alc.38 has run")
    month()
    check(
        "men due back after a succession are not taken for lost",
        "has_character_flag = alc_month NOT = { has_earmarked_regiments = alc_own }",
    )
    t.w("clr_character_flag = alc_men_due")
    month()
    check(
        "a contingent with nobody left is lost",
        result(4) + " NOT = { has_character_flag = alc_month } NOT = { has_character_modifier = alc_men_return }",
    )
    let_go(6, "he")
    t.w("clr_character_flag = ck2test_ruler")


# --- Case 7 ------------------------------------------------------------------------------------------


@event(
    70,
    "(day 1, ROOT = S of case 7): three quarters of the levy for a ruler who dies. The\nsteps of alc_open_effect without its question, to choose 75 and H's command.",
    while_on=7,
)
def _():
    t.w("""event_target:alctest_h7 = { current_heir = { set_character_flag = ck2test_ruler } }
save_event_target_as = alc_sender
event_target:alctest_h7 = { save_event_target_as = alc_host alc_test_pick_b_effect = yes }
alc_test_pick_b_effect = yes
set_character_flag = alc_sending
alc_find_war_effect = yes
alc_count_effect = yes
alc_find_place_effect = yes
alc_find_way_effect = yes
set_variable = { which = alc_share value = 75 }
alc_choose_share_effect = yes""")
    t.next(71, 2)


@event(71, "(day 3): arrived.", while_on=7)
def _():
    arrive()
    check(
        "three quarters of the levy can go",
        "is_variable_equal = { which = alc_share value = 75 } alctest_men_away_trigger = yes "
        + host(7, "has_earmarked_regiments = alc_lent"),
    )
    landed("h7")
    t.w("""event_target:alctest_h7 = {
	primary_title = { save_event_target_as = alctest_t7 }
	character_event = { id = alctest.72 days = 1 }
}""")
    t.next(73, 4)


@event(72, "(day 4, ROOT = H of case 7): H dies.")
def _():
    t.w("death = { death_reason = death_natural }")


def heir_commands():
    check(
        "a dead ally's heir is the ally at once",
        "persistent_event_target:alc_host_ruler = { character = event_target:alctest_h7b }",
    )
    month()
    check(
        "the ally's heir takes the contingent over",
        "has_character_flag = alc_month event_target:alctest_h7b = { has_character_flag = alc_hosting has_earmarked_regiments = alc_lent }",
    )
    t.w(
        """random_independent_ruler = {
	limit = {
"""
        + free(1)
        + """
	}
	set_character_flag = ck2test_ruler
	save_event_target_as = alctest_n7
}
save_persistent_event_target = { name = alc_host_ruler scope = event_target:alctest_n7 }"""
    )
    month()
    t.w("""# The contract was moved to another ruler, so the mod sent no men of H's heir home.
event_target:alctest_h7b = {
	disband_event_forces = alc_lent
	clr_character_flag = alc_hosting
}""")
    t.next(74, 1)


@event(
    73,
    "(day 7, ROOT = S of case 7): the heir commands the men. Then the contract is put on a\nruler at peace, so the monthly check finds no war in common.",
)
def _():
    t.w("event_target:alctest_t7 = { holder_scope = { save_event_target_as = alctest_h7b } }")
    still(7, heir_commands, h="h7b")


@event(74, "(day 8). Then S sends 400 men to the heir, under its own banner.")
def _():
    check(
        "no war in common ends the contingent",
        result(2) + " NOT = { has_character_flag = alc_month } NOT = { alctest_men_away_trigger = yes }",
    )
    send_400("h7b", "a")
    t.next(75, 2)


@event(75, "(day 10): they arrive, and S goes to war with the heir.")
def _():
    arrive()
    t.w("""if = {
	limit = { has_earmarked_regiments = alc_own }
	log = "alctest: case 7, the men are there when their lord goes to war with [alctest_h7b.GetBestName] ([alctest_h7b.GetID])"
}
war = { target = event_target:alctest_h7b casus_belli = alctest_war }""")
    t.next(76, 1)


@event(76, "(day 11).")
def _():
    t.w("""if = {
	limit = { NOT = { any_current_enemy = { character = event_target:alctest_h7b } } }
	log = "alctest: case 7, the game allowed no war between [alctest_s7.GetBestName] ([alctest_s7.GetID]) and [alctest_h7b.GetBestName] ([alctest_h7b.GetID]), who fight side by side; the contract is put on their enemy"
	save_persistent_event_target = { name = alc_host_ruler scope = event_target:alctest_e7 }
	alc_month_effect = yes
}""")
    check(
        "no men serve a ruler their lord is at war with",
        result(5)
        + " NOT = { has_character_flag = alc_month } NOT = { alctest_men_away_trigger = yes } NOT = { has_earmarked_regiments = alc_own }",
    )
    let_go(7, "se")
    t.w("event_target:alctest_h7b = { clr_character_flag = ck2test_ruler }")


# --- Case 8 ------------------------------------------------------------------------------------------


@event(
    80,
    "(days 348 to 356, ROOT = S of case 8): a contingent still out when the year ends. The steps of\nalc_open_effect without its question: so late in the year, few rulers with a large levy are free.",
    while_on=8,
)
def _():
    send_400("h8", "a")
    t.next(81, 2)


@event(81, "(two days later): 1,300 men arrive: one thousand and three hundreds.", while_on=8)
def _():
    t.w("set_variable = { which = alc_men value = 1300 }")
    arrive()
    check(
        "a contingent stands in the field when the year ends",
        "has_earmarked_regiments = alc_own is_variable_equal = { which = alc_rest value = 0 }",
    )


# --- Case 10 -----------------------------------------------------------------------------------------


@event(
    5,
    "(day 4): finds six rulers for case 10. One of them may raise its levies for a war or gain a\ncounty meanwhile, so the case asks that the count is right for some of them.",
)
def _():
    for _ in range(6):
        t.w("""random_independent_ruler = {
	limit = {
		is_landed = yes
		ai = yes
		war = no
		is_nomadic = no
		realm_levies = 1200
		alc_levies_home_trigger = yes
		NOT = { has_character_flag = ck2test_ruler }
	}
	set_character_flag = ck2test_ruler
	character_event = { id = alctest.100 }
}""")


@event(100, "(day 4, ROOT = a ruler at peace): half its levy leaves.")
def _():
    t.w(
        """save_event_target_as = alc_sender
set_variable = { which = alc_share value = 50 }
alc_count_effect = yes
alc_count_levy_effect = yes
set_variable = { which = alc_levy which = alc_total }
set_variable = { which = alc_most which = alc_max }
set_variable = { which = alc_men which = alc_m50 }
alc_first_step_effect = yes
alc_men_away_effect = yes
log = "alctest: case 10, [This.GetBestName] ([This.GetID]): own levy [This.alc_total.GetValue] of [This.alc_max.GetValue], half [This.alc_m50.GetValue], step [This.alc_step.GetValue]\""""
    )
    check_any(
        "the men of the own lands are counted",
        "check_variable = { which = alc_total value = 200 } check_variable = { which = alc_m50 value = 100 } check_variable = { which = alc_max which = alc_total }",
    )
    t.w("""# A vassal, whose full levy event 102 counts again.
random_vassal = {
	limit = { is_landed = yes war = no alc_levies_home_trigger = yes }
	save_event_target_as = alctest_v
	save_event_target_as = alc_sender
	alc_count_levy_effect = yes
	set_variable = { which = alctest_levy0 which = alc_max }
}""")
    t.next(101, 33)


RAISED = "case 10, its ruler has raised levies"


@event(101, "(day 37): how many men the levy has lost, and how many go (to the nearest hundred).")
def _():
    def body():
        t.w("""save_event_target_as = alc_sender
save_event_target_as = alc_host
alc_muster_effect = yes
alc_men_away_effect = yes
set_variable = { which = alctest_gone which = alc_levy }
subtract_variable = { which = alctest_gone which = alc_total }
change_variable = { which = alctest_gone value = 50 }""")
        check_any("the levy is smaller after a month", "check_variable = { which = alctest_gone value = 150 }")
        check(
            "no more men go than the levy lost",
            "OR = { check_variable = { which = alctest_gone which = alc_men } is_variable_equal = { which = alc_men value = 100 } }",
        )
        t.next(102, 33)

    guard("alc_levies_home_trigger = yes", body, RAISED)


@event(
    102,
    "(day 70): the corrected reduction takes the men who went from the full levy, give or take 30\npercent, since it comes in tenths. A vassal's levy is as large as it was. Then the men come home, less a\nthird.",
)
def _():
    def body():
        def vassal():
            t.w("""event_target:alctest_v = {
	save_event_target_as = alc_sender
	alc_count_levy_effect = yes
	set_variable = { which = alctest_low which = alctest_levy0 }
	multiply_variable = { which = alctest_low value = 0.9 }
	log = "alctest: case 10, [This.GetBestName] ([This.GetID]), a vassal of [Root.GetBestName] ([Root.GetID]), had a full levy of [This.alctest_levy0.GetValue], and has [This.alc_max.GetValue]"
}""")
            check_any(
                "a vassal's levy is not cut for the men its lord sent",
                f"{target('v')} = {{ check_variable = {{ which = alctest_levy0 value = 100 }} check_variable = {{ which = alc_max which = alctest_low }} }}",
            )

        # A vassal who died in the two months has no variables, and the game logs errors for them (#137).
        guard(f"{target('v')} = {{ is_alive = yes }}", vassal, "case 10, no vassal was fit or the vassal died")
        t.w("""save_event_target_as = alc_sender
alc_count_levy_effect = yes
set_variable = { which = alctest_gone which = alc_most }
subtract_variable = { which = alctest_gone which = alc_max }
log = "alctest: case 10, the full levy is [This.alctest_gone.GetValue] men smaller, for [This.alc_men.GetValue] sent"
set_variable = { which = alctest_low which = alc_men }
multiply_variable = { which = alctest_low value = 0.7 }
set_variable = { which = alctest_high which = alc_men }
multiply_variable = { which = alctest_high value = 1.3 }""")
        check_any(
            "the levy misses about the men who went",
            "check_variable = { which = alctest_gone which = alctest_low } check_variable = { which = alctest_high which = alctest_gone }",
        )
        t.w("""alc_men_home_effect = yes
clr_character_flag = alc_mustered
set_variable = { which = alctest_low which = alc_total }
set_variable = { which = alc_back which = alc_men }
multiply_variable = { which = alc_back value = 0.67 }
alc_refill_effect = yes""")
        t.next(103, 95)

    guard("alc_levies_home_trigger = yes", body, RAISED)


@event(103, "(day 165): at least half of them are back; the pace differs from ruler to ruler.")
def _():
    def body():
        t.w("""save_event_target_as = alc_sender
alc_count_levy_effect = yes
set_variable = { which = alctest_gone which = alc_total }
subtract_variable = { which = alctest_gone which = alctest_low }
log = "alctest: case 10, [This.alctest_gone.GetValue] men are back after three months, of [This.alc_back.GetValue]"
set_variable = { which = alctest_low which = alc_back }
multiply_variable = { which = alctest_low value = 0.5 }""")
        check_any(
            "the survivors are back within three months",
            "check_variable = { which = alctest_gone which = alctest_low }",
        )

    guard("alc_levies_home_trigger = yes", body, RAISED)
    t.w("clr_character_flag = ck2test_ruler")


# --- Case 9 ------------------------------------------------------------------------------------------


@event(
    6,
    "(day 4): finds S of case 9, and takes every levy from it and from its vassals. Two of them, in\ncase one's war ends too soon.",
)
def _():
    for _ in range(2):
        t.w("""random_independent_ruler = {
	limit = {
		is_landed = yes
		ai = yes
		war = no
		is_tributary = no
		is_nomadic = no
		realm_levies = 1200
		alc_levies_home_trigger = yes
		NOT = { has_character_flag = ck2test_ruler }
	}
	set_character_flag = ck2test_ruler
	add_character_modifier = { name = alctest_no_levy duration = -1 }
	any_vassal = {
		add_character_modifier = { name = alctest_no_levy duration = -1 }
		any_vassal = {
			add_character_modifier = { name = alctest_no_levy duration = -1 }
			any_vassal = { add_character_modifier = { name = alctest_no_levy duration = -1 } }
		}
	}
	character_event = { id = alctest.90 days = 33 }
}""")


def find_for(n, levies="500", to=8):
    """S of case n is there already (ROOT): two rulers at peace go to war, and event <n><to> follows a day later,
    where S joins the attacker."""
    t.w(f"save_event_target_as = alctest_s{n}\nclr_global_flag = alctest_pair_{n}")

    def then(days):
        return (
            f"set_global_flag = alctest_pair_{n}\n\t\t"
            f"event_target:alctest_s{n} = {{ character_event = {{ id = alctest.{n}{to} days = 2 }} }}"
        )

    def search():
        near = f"\n\t\tis_within_diplo_range = event_target:alctest_s{n}"
        war_for(n, f"h{n}", "attacker", levies, then, own=True, near=near, foe=unbound(f"s{n}"))

    search()
    for _ in range(2):
        t.nested(NONE_YET.replace("alctest_found", f"alctest_pair_{n}"), search)


def with_war(condition, body):
    """body, if S of case 9 has what it needs; if it could not join the war, or the war ended by itself, S looks for
    another, four wars at most."""
    t.nested(f"if = {{\n\tlimit = {{ {condition} }}", body)
    t.w(AGAIN)


# In runs 51785990349 and 51782062801 one of the two rulers of the case could not join its war.
AGAIN = """else_if = {
	limit = { NOT = { check_variable = { which = alctest_wars value = 4 } } }
	log = "alctest: case 9, [Root.GetBestName] ([Root.GetID]) is in no war with its ally, and looks for another"
	character_event = { id = alctest.90 days = 35 }
}
else = { log = "alctest: case 9, [Root.GetBestName] ([Root.GetID]) has no war left to try" }"""


@event(90, "(day 37, ROOT = S of case 9): with its realm's levies gone, S needs a war to join.")
def _():
    t.w("""change_variable = { which = alctest_wars value = 1 }
export_to_variable = { which = alctest_low value = realm_levies }""")
    find_for(9, levies="1000", to=3)


@event(93, "(day 38): S joins it.")
def _():
    t.w(
        """wealth = 500
join_attacker_wars = event_target:alctest_h9
log = "alctest: case 9, [alctest_s9.GetBestName] ([alctest_s9.GetID]) with [alctest_h9.GetBestName] ([alctest_h9.GetID]), other levies [This.alctest_low.GetValue]\""""
    )
    t.next(94, 1)


@event(
    94,
    "(day 39): S sends men under its own banner. The steps of alc_open_effect without its\nquestion: it has nobody to count.",
)
def _():
    def body():
        send_400("h9", "a")
        t.next(91, 2)

    with_war(allied(9), body)


@event(
    91,
    "(day 41): 2,000 men arrive, S's only army, and 300 of the enemy stand in the same place, so that there is\na fight: in one run of eight neither war of the case saw one in ten months (51763281691).",
)
def _():
    def body():
        t.w("set_variable = { which = alc_men value = 2000 }")
        arrive()
        t.w("""event_target:alctest_e9 = {
	spawn_unit = {
		owner = THIS
		province = event_target:alc_place
		home = event_target:alc_place
		troops = { light_infantry = { 300 300 } }
		attrition = 1
		maintenance_multiplier = 0
		disband_on_peace = yes
	}
}
log = "alctest: case 9, the men of [This.GetBestName] ([This.GetID]) meet 300 of [alctest_e9.GetBestName] ([alctest_e9.GetID]) in [alc_place.GetName]"
set_variable = { which = alctest_tries value = 0 }
character_event = { id = alctest.92 days = 30 }""")

    with_war("has_character_flag = alc_month " + allied(9), body)


# S has a part in the war.
PART = "any_war = { any_attacker = { character = ROOT } war_participation = { who = ROOT score = 0.001 } }"


@event(92, "(every 30 days, ROOT = S of case 9): has S a part in the war by now?")
def _():
    t.w("change_variable = { which = alctest_tries value = 1 }")

    def body():
        t.w("""export_to_variable = { which = alctest_low value = realm_levies }
log = "alctest: case 9, S had [This.alctest_low.GetValue] men, event armies counted, and has a part in the war after [This.alctest_tries.GetValue] months"
if = { limit = { has_raised_levies = THIS } log = "alctest: case 9, it has raised levies of its own too" }
log = "CK2TEST pass men under our own banner earn a part in the war\"""")
        end_war(9, "whitepeace")
        let_go(9, "he")  # S has no levies left

    t.nested(f"if = {{\n\tlimit = {{ {PART} }}", body)
    t.w("""else_if = {
	limit = {
		has_character_flag = alc_month
		NOT = { check_variable = { which = alctest_tries value = 10 } }
	}
	character_event = { id = alctest.92 days = 30 }
}
else_if = {
	limit = { has_character_flag = alc_month }
	log = "alctest: case 9, [Root.GetBestName] ([Root.GetID]) has no part in the war after [This.alctest_tries.GetValue] months"
}""")
    t.w(AGAIN)


# --- Case 11: a ruler with a retinue in the field, at war --------------------------------------------


def joined(n, names, body):
    """S joins the war of H; then body. Some can't, for a reason no trigger tells: then event n9 finds another war,
    twice at most."""
    t.w(f"wealth = 500\njoin_attacker_wars = event_target:alctest_h{n}")
    t.nested(f"if = {{\n\tlimit = {{ {allied(n)} }}", body)
    restart(
        n,
        "retry",
        2,
        f"[alctest_s{n}.GetBestName] ([alctest_s{n}.GetID]) can't join the war of [alctest_h{n}.GetBestName] ([alctest_h{n}.GetID])",
    )
    t.nested("else = {", lambda: not_checked(names, "its ruler could join no war"))


def release(n):
    """The case is over: its war ends, and other tests may take its rulers."""
    end_war(n, "whitepeace")
    let_go(n)


@event(
    159,
    "(day 273): the rulers at peace whose retinue has grown by 40 men or more since January, for case 15.\nTheir vassals' levies, which the difference holds too, are small. One of them, if there are two, loses nine\ntenths of its retinue on purpose, to see that the count would show it.",
)
def _():
    t.w(f"""clr_global_flag = alctest_found
any_playable_ruler = {{
	limit = {{
{free(200)}
		has_character_flag = alctest_rest_known
		{IN_FIELD}
	}}
{lines(2, REST.format(var="alctest_rest"))}
	set_variable = {{ which = alctest_gain which = alctest_rest }}
	subtract_variable = {{ which = alctest_gain which = alctest_rest0 }}
	export_to_variable = {{ which = alctest_points value = retinue_points_used }}
	if = {{
		limit = {{
			check_variable = {{ which = alctest_points value = 1 }}
			check_variable = {{ which = alctest_gain value = 40 }}
			NOT = {{ check_variable = {{ which = alctest_rest value = 500 }} }}
		}}
		if = {{ # the second of them loses its retinue
			limit = {{ has_global_flag = alctest_found NOT = {{ has_global_flag = alctest_cut }} }}
			set_global_flag = alctest_cut
			set_character_flag = alctest_cut
		}}
		set_global_flag = alctest_found
		set_character_flag = ck2test_ruler
		character_event = {{ id = alctest.150 }}
	}}
}}
character_event = {{ id = alctest.154 days = 68 }}""")


def points(var):
    t.w(f"export_to_variable = {{ which = {var} value = retinue_points_used }}")


@event(119, "(day 3, ROOT = S of case 11, at peace, its retinue in the field): finds a war for S to join.")
def _():
    find_for(11)


@event(118, "(day 4, ROOT = S of case 11): S joins, and sends a quarter under its own banner at once.")
def _():
    def body():
        points("alctest_points")
        check(
            RETINUE[1],
            IN_FIELD + " alc_may_send_trigger = yes alc_free_to_send_trigger = yes alc_levies_home_trigger = yes",
        )
        offer(11, "a", "b")
        t.next(111, 1)

    joined(11, RETINUE[1:2], body)


@event(111, "(day 5): the contingent arrives, and is called home.", while_on=11)
def _():
    arrive()
    t.w("alc_recall_effect = yes")
    t.next(112, 1)


@event(
    112, "(day 6): for the log only. An AI ruler at war raises its levies within days, so case 15 counts men, at peace."
)
def _():
    points("alctest_points1")
    t.w(
        'log = "alctest: case 11, retinue points [This.alctest_points.GetValue] before, [This.alctest_points1.GetValue] once the contingent is home"'
    )
    release(11)


# --- Case 15: the same at peace, and its men ---------------------------------------------------------


@event(
    150,
    "(day 273, ROOT = a ruler at peace with a retinue): 200 men muster where the retinue stands, so the\ngame makes one army of them (merge), and the levy is cut.",
)
def _():
    t.w(
        """log = "alctest: case 15, [This.GetBestName] ([This.GetID]): retinue and vassals [This.alctest_rest.GetValue] men, [This.alctest_gain.GetValue] more than in January; own levy [This.alc_total.GetValue]"
save_event_target_as = alc_sender
save_event_target_as = alc_host
if = {
	limit = { has_character_flag = alctest_cut }
	any_army = { troops = -0.9 } # pattern: vanilla/events/siege_events.txt
	log = "alctest: case 15, [This.GetBestName] ([This.GetID]) loses nine tenths of its retinue on purpose"
}
random_army = { limit = { location = { is_land = yes } } location = { save_event_target_as = alc_place } }
set_variable = { which = alc_kind value = 1 }
set_variable = { which = alc_men value = 200 }
alc_count_levy_effect = yes
set_variable = { which = alc_levy which = alc_total }
set_variable = { which = alc_most which = alc_max }
alc_first_step_effect = yes
alc_men_away_effect = yes
alc_spawn_effect = yes"""
    )
    t.next(151, 1)
    for days in (10, 20, 31, 42, 54):
        t.next(153, days)
    t.next(152, 66)


@event(151, "(day 274): the contingent goes home.")
def _():
    t.w(
        'if = { limit = { has_earmarked_regiments = alc_own } log = "alctest: case 15, [This.GetBestName] ([This.GetID]): the contingent stands beside the retinue" }\nalc_dismiss_own_effect = yes'
    )


def reading():
    t.w(REST.format(var="alctest_rest1"))
    points("alctest_points1")
    t.w(
        'log = "alctest: case 15, [This.GetBestName] ([This.GetID]): retinue and vassals [This.alctest_rest1.GetValue] men, before [This.alctest_rest.GetValue]; own levy [This.alc_total.GetValue]; retinue points [This.alctest_points1.GetValue], before [This.alctest_points.GetValue]"'
    )


@event(153, "(five times until then): the same count, in the log only. The levy stays cut, as by the monthly check.")
def _():
    reading()
    t.w("alc_men_away_effect = yes")


@event(
    152,
    "(day 339): the retinue is all there, with the levy still cut, and nobody of the contingent is left in it.\nMore than two months on, since a change shows in the realm's levies that late\n(docs/ck2-notes/war-and-levies.md): in run 51814851929 they held the contingent's men 29, 40 and 52 days after these\nhad left, and no longer after 64. 15 men may be missing (event 159 took only retinues that had gained 40), and it may\nhave gained half of the 200: 1,000 points of retinue gain ten men a month.",
)
def _():
    def body():
        reading()
        t.w("""set_variable = { which = alctest_low which = alctest_rest }
subtract_variable = { which = alctest_low value = 15 }
set_variable = { which = alctest_high which = alctest_rest }
change_variable = { which = alctest_high value = 100 }""")
        t.w("""if = {
	limit = {
		check_variable = { which = alctest_rest1 which = alctest_low }
		check_variable = { which = alctest_high which = alctest_rest1 }
		check_variable = { which = alctest_points1 which = alctest_points }
	}
	if = { limit = { has_character_flag = alctest_cut } set_global_flag = alctest_cut_hidden }
	else = { set_global_flag = alctest_kept }
}
else_if = { limit = { has_character_flag = alctest_cut } set_global_flag = alctest_cut_seen }
else = { set_global_flag = alctest_lost }""")

    guard(
        "war = no alc_levies_home_trigger = yes alctest_men_away_trigger = yes NOT = { has_earmarked_regiments = alc_own }",
        body,
        "case 15, its ruler has raised levies",
    )
    t.w("alc_men_home_effect = yes\nclr_character_flag = ck2test_ruler")


@event(154, "(day 341, ROOT = the ruler who runs the cases): what the rulers of case 15 found.")
def _():
    for name, good, bad in ((RETINUE[2], "kept", "lost"), (RETINUE[3], "cut_seen", "cut_hidden")):
        t.w(f"""if = {{ limit = {{ has_global_flag = alctest_{good} }} log = "CK2TEST pass {name}" }}
else_if = {{ limit = {{ has_global_flag = alctest_{bad} }} log = "CK2TEST fail {name}: see the lines of case 15" }}""")
        t.nested(
            "else = {",
            lambda: not_checked([name], "no such ruler was still at peace with a retinue that had grown enough"),
        )


# --- Case 12: a nomad ally ---------------------------------------------------------------------------


@event(129, "(day 3): finds a nomad ruler (H of case 12) and somebody to go to war with.")
def _():
    # Every nomad ruler, for the log: what the game counts as its strength.
    t.w("""any_independent_ruler = {
	limit = { is_landed = yes is_nomadic = yes }
	export_to_variable = { which = alctest_low value = realm_levies }
	export_to_variable = { which = alctest_high value = max_realm_levies }
	export_to_variable = { which = alctest_w0 value = population }
	export_to_variable = { which = alctest_w1 value = unused_manpower }
	export_to_variable = { which = alctest_gone value = population_and_manpower }
	log = "alctest: nomad [This.GetBestName] ([This.GetID]): realm_levies [This.alctest_low.GetValue], max [This.alctest_high.GetValue], population [This.alctest_w0.GetValue], unused manpower [This.alctest_w1.GetValue], both [This.alctest_gone.GetValue]"
}
clr_global_flag = alctest_found""")
    nomad = """		is_landed = yes
		ai = yes
		war = no
		is_tributary = no
		is_nomadic = yes
		NOT = { has_character_flag = ck2test_ruler }"""

    def then(days):
        return (
            "set_global_flag = alctest_found\n\t\t"
            "event_target:alctest_h12 = { character_event = { id = alctest.128 days = 1 } }"
        )

    def search():
        war_for(12, "h12", "attacker", 500, then, own=True, leader_is=nomad)

    search()
    t.nested(NONE_YET, search)
    t.nested(NONE_YET, search)
    t.nested(NONE_YET, lambda: not_checked(NOMAD, "no nomad ruler is free"))


@event(128, "(ROOT = H of case 12): finds the ruler who joins it.")
def _():
    join(12)


@event(120, "(day 4, ROOT = S of case 12): a quarter of the levy for a nomad ally, under S's own banner.")
def _():
    check(
        NOMAD[0],
        host(12, "is_nomadic = yes is_playable = yes war = yes NOT = { alc_may_send_trigger = yes }")
        + " alc_may_send_trigger = yes",
    )
    offer(12, "a", "b")
    t.next(121, 2)


@event(121, "(day 6): they arrive, and are called home.", while_on=12)
def _():
    arrive()
    check(
        NOMAD[1],
        "has_character_flag = alc_month has_earmarked_regiments = alc_own is_variable_equal = { which = alc_kind value = 1 } "
        + host(12, "is_nomadic = yes"),
    )
    t.w("alc_recall_effect = yes")
    t.next(122, 1)


@event(
    122,
    "(day 7): then 400 men under the nomad's command. The steps of alc_open_effect without its\nquestion, since S has just sent and recalled men.",
    while_on=12,
)
def _():
    send_400("h12", "b")
    t.next(123, 2)


@event(123, "(day 9): they arrive; six months are set by hand, and the nomad wins.", while_on=12)
def _():
    arrive()
    check(
        NOMAD[2],
        host(12, "is_nomadic = yes has_character_flag = alc_hosting has_earmarked_regiments = alc_lent")
        + " is_variable_equal = { which = alc_kind value = 2 }",
    )
    t.w("""log = "alctest: case 12, the nomad ally counts [This.alc_host_men.GetValue] men of its own"
set_variable = { which = alc_months value = 6 }""")
    end_war(12, "success")
    t.next(124, 2)


@event(124, "(day 11): the reward.")
def _():
    check(
        NOMAD[3],
        result(1)
        + " check_variable = { which = alc_prize value = 1 } check_variable = { which = alc_gold value = 1 } "
        + host(12, "NOT = { has_earmarked_regiments = alc_lent } NOT = { has_character_flag = alc_hosting }"),
    )
    release(12)


# --- Case 13: a doge's palace ------------------------------------------------------------------------


def palace(var):
    """What the doge's palace can raise today (alctest_add), and when full (var)."""
    t.w(f"""family_palace = {{
	export_to_variable = {{ which = alctest_add value = holding_raisable_levy }}
	export_to_variable = {{ which = alctest_pct value = holding_raisable_levy_percent }}
	set_variable = {{ which = alctest_full which = alctest_add }}
	if = {{
		limit = {{ check_variable = {{ which = alctest_pct value = 0.01 }} }}
		divide_variable = {{ which = alctest_full which = alctest_pct }}
	}}
	event_target:alc_sender = {{
		set_variable = {{ which = alctest_add which = PREV }}
		set_variable = {{ which = alctest_full which = PREV }}
	}}
}}
set_variable = {{ which = {var} which = alctest_full }}""")


@event(
    130,
    "(day 3, ROOT = a doge or patrician at peace): what its family palace can raise is among the men the mod\ncounts. Then half the levy leaves, as in case 10 (alctest.100 to 103).",
)
def _():
    t.w("save_event_target_as = alc_sender\nset_variable = { which = alctest_add value = 0 }")
    palace("alctest_pal0")
    t.w(
        """# The levy of the other holdings, counted without the mod.
set_variable = { which = alctest_rest value = 0 }
any_demesne_title = {
	limit = { tier = BARON NOT = { holding_type = family_palace } }
	export_to_variable = { which = alctest_one value = holding_raisable_levy }
	event_target:alc_sender = {
		set_variable = { which = alctest_one which = PREV }
		change_variable = { which = alctest_rest which = alctest_one }
	}
}
alc_count_levy_effect = yes
# What the mod counted beyond them is the palace's levy, to a man.
set_variable = { which = alctest_gone which = alc_total }
subtract_variable = { which = alctest_gone which = alctest_rest }
subtract_variable = { which = alctest_gone which = alctest_add }
log = "alctest: case 13, [This.GetBestName] ([This.GetID]): palace [This.alctest_add.GetValue], full [This.alctest_pal0.GetValue], other holdings [This.alctest_rest.GetValue], the mod counts [This.alc_total.GetValue]\""""
    )
    check(
        DOGE[0],
        "check_variable = { which = alctest_add value = 100 } check_variable = { which = alctest_gone value = -1 } NOT = { check_variable = { which = alctest_gone value = 1 } }",
    )
    t.w("character_event = { id = alctest.100 }")
    t.next(131, 33)


@event(131, "(day 36): the palace's levy is a hundred men smaller at least.")
def _():
    def body():
        t.w("save_event_target_as = alc_sender")
        palace("alctest_pal1")
        t.w(
            """log = "alctest: case 13, the palace's full levy was [This.alctest_pal0.GetValue], and is [This.alctest_pal1.GetValue] with [This.alc_men.GetValue] men away, step [This.alc_step.GetValue]"
set_variable = { which = alctest_low which = alctest_pal1 }
change_variable = { which = alctest_low value = 100 }"""
        )
        check(DOGE[1], "check_variable = { which = alctest_pal0 which = alctest_low }")

    guard("alc_levies_home_trigger = yes", body, RAISED)
    t.nested(
        "if = {\n\tlimit = { NOT = { alc_levies_home_trigger = yes } }",
        lambda: not_checked(DOGE[1:], "its ruler has raised levies"),
    )


# --- Case 14: a doge at war --------------------------------------------------------------------------


@event(149, "(day 3, ROOT = S of case 14, a doge at peace): finds a war for S to join.")
def _():
    find_for(14)


@event(148, "(day 4, ROOT = S of case 14): S joins, and offers half its levy under H's command.")
def _():
    can = "alc_may_send_trigger = yes alc_free_to_send_trigger = yes alc_levies_home_trigger = yes"

    def body():
        needs("The Republic", lambda: check(DOGE_WAR[0], f"is_merchant_republic = yes {can}"), DOGE_WAR[:1])
        offer(14, "b", "b")
        t.next(141, 2)

    joined(14, DOGE_WAR, body)


@event(141, "(day 6): they arrive, and are called home.", while_on=14)
def _():
    arrive()
    check(
        DOGE_WAR[1],
        "has_character_flag = alc_month is_variable_equal = { which = alc_kind value = 2 } "
        + host(14, "has_earmarked_regiments = alc_lent"),
    )
    t.w('log = "alctest: case 14, [This.alc_men.GetValue] men of a doge arrive"\nalc_recall_effect = yes')
    t.next(142, 2)


@event(142, "(day 8): the end of case 14.")
def _():
    release(14)


# --- The files -----------------------------------------------------------------------------------

FILES = {
    "events/alctest_events.txt": t.text(),
    "common/cb_types/alctest_cb_types.txt": WAR_CB
    % {"what": "The war of a test case that found none to use (events/alctest_events.txt).", "cb": "alctest_war"},
    "common/scripted_triggers/alctest_triggers.txt": f"""# Triggers for the tests of allied_contingents.

# alctest_men_away_trigger: the ruler's levy is smaller for the men it sent, by any step
# (common/event_modifiers/alc_modifiers.txt).
{men_away_trigger("alctest_men_away_trigger")}""",
}

if __name__ == "__main__":
    write(FILES, "allied_contingents", __file__)
