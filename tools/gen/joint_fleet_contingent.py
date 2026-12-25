#!/usr/bin/env python3
"""Generate the joint test of Allied Contingents and Allied Fleets, tests/game/_joint/fleet_contingent/.

Usage: python3 tools/gen/joint_fleet_contingent.py [ROOT]   (rewrites the files; ROOT: this repository)

The three cases share the search for rulers and most of their steps (JointCase in contingent_tests.py).
"""

from contingent_tests import JointCase, result, write

N = "fleet_contingent"
t = JointCase(N, leader="afl_can_borrow_trigger = yes", count="afl_count_base_effect = yes")

# What a ruler must have to lend ships, once afl_count_base_effect has run.
SHIPS = """		afl_can_lend_trigger = yes
		check_variable = { which = afl_base value = 6 }
		NOT = { check_variable = { which = afl_base value = 50 } }"""
LENDS = f"has_character_flag = afl_lending {N}_ships_away = yes"
LENDS_NOT = f"NOT = {{ has_character_flag = afl_lending }} NOT = {{ {N}_ships_away = yes }}"
BORROWS = "has_character_flag = afl_borrowing has_earmarked_regiments = afl_war_loan"
BORROWS_NOT = "NOT = { has_character_flag = afl_borrowing } NOT = { has_earmarked_regiments = afl_war_loan }"
HOSTS_NOT = "NOT = { has_character_flag = alc_hosting } NOT = { has_earmarked_regiments = alc_lent }"

t.comment(f"""Joint test of Allied Contingents and Allied Fleets (#97; docs/test-pipeline.md, "All mods together"):
men and ships lent in the same war, which then ends. L leads a war, S sends men, H gets them.
{N}.10 to .14: S sends H half its levy and lends it 50 galleys; the war ends. (H = L)
{N}.20 to .24: S sends H men under its own banner and borrows H's galleys, which go home
  first; then the war ends.
{N}.30 to .34: as the first, but S calls its men home while the ships stay. (H = L)
The mods' own effects run, on the event targets they use in play: alc_sender, alc_host, afl_lender,
afl_borrower. The men arrive by a monthly check run by hand (alc_month_effect), so that each case is over
within days; if its war ends by itself even so, it starts again, twice at most, with other rulers.
When the other tests have taken every ruler at war, two at peace go to war for the case
(common/cb_types/{N}_cb_types.txt).
The ships come from rulers with fewer than 50 galleys, which leaves the few great fleets to Allied
Fleets' own tests. ck2test_ruler marks the rulers taken.
Constructs: tests/game/allied_contingents/events/alctest_events.txt, tests/game/allied_fleets/events/,
tests/game/_joint/fleet_loan/events/; is_primary_war_defender (vanilla/common/cb_types/00_cb_types.txt).""")
t.start(((10, 3), (20, 3), (30, 4)), done=300)


def lend_ships(lender: str, borrower: str) -> None:
    t.w(f"""{t.target(borrower)} = {{
	save_event_target_as = afl_borrower
	set_character_flag = afl_request_pending
	set_variable = {{ which = afl_ask value = 50 }}
}}
{t.target(lender)} = {{
	save_event_target_as = afl_lender
	set_character_flag = afl_request_incoming
}}
event_target:afl_borrower = {{ afl_set_terms_effect = yes }}
event_target:afl_lender = {{ afl_start_war_loan_effect = yes }}""")


def join_ally(case: int) -> None:
    """S, who has both men and ships, joins the war of H, who leads it."""
    t.w(f"{t.target('l')} = {{ save_event_target_as = {N}_h }}")
    t.join("s", t.MEN + "\n" + SHIPS)
    t.begin(case)


def ships_home(case: int, lender: str, borrower: str, name: str, days: int) -> None:
    """Event <case>4: the check that the ships are back."""

    @t.event(
        case * 10 + 4,
        f"Are the ships of case {case} home? A loan stays open while the borrower has an army at "
        "sea (afl.25), and\none that nobody recalled while the borrower is at war with anyone; "
        f"then it looks again {days} days later.",
    )
    def _():
        t.w(f"""if = {{
	limit = {{ {t.at(borrower, 'has_character_flag = afl_borrowing OR = { war = yes has_character_flag = afl_ending }')} }}
	log = "{N}: [{N}_{borrower}.GetBestName] ([{N}_{borrower}.GetID]) is at war again or has an army at sea, so the ships stay"
	character_event = {{ id = {N}.{case}4 days = {days} }}
}}
else_if = {{
	limit = {{ {t.at(borrower, BORROWS_NOT)} {t.at(lender, LENDS_NOT)} }}
	log = "CK2TEST pass {name}"
}}
else = {{ log = "CK2TEST fail {name}: {t.names}" }}""")


# --- Case 1 --------------------------------------------------------------------------------------


@t.event(10, "Case 1. Finds its war, which H leads. S, at peace, has men and ships, and joins it.")
def _():
    t.find(1)


@t.event(19, "ROOT = L, who leads the war of case 1. S, at peace, has what the case needs, and joins the war.")
def _():
    join_ally(1)


@t.event(11, "ROOT = S. Half its levy, under H's command, and 50 galleys.")
def _():
    t.send("b")
    lend_ships("s", "h")
    t.check(
        "one ally can send men and lend ships in the same war",
        t.at("s", f"{t.sent} {LENDS}") + " " + t.at("h", f"has_character_flag = alc_hosting {BORROWS}"),
    )
    t.next(12, 2)


@t.event(12, "Two days later the men arrive, and the war ends without a victor.")
def _():
    def body():
        t.arrive()
        t.check(
            "one ally sends both: the men arrive beside the ships",
            t.at("s", f"{t.sent} {LENDS}") + " " + t.at("h", f"has_earmarked_regiments = alc_lent {BORROWS}"),
        )
        t.end_war()
        t.next(13, 1)

    t.still(1, body)


@t.event(13, "A day later.")
def _():
    t.check(
        "one ally sends both: peace sends the men home",
        t.at("s", f"{result(2)} {t.home} has_character_modifier = alc_men_return") + " " + t.at("h", HOSTS_NOT),
    )
    t.next(14, 30)  # by then the loan's monthly check (afl.20) has run


ships_home(1, "s", "h", "one ally sends both: the ships are home too", 15)


# --- Case 2 --------------------------------------------------------------------------------------


@t.event(20, "Case 2. Finds its war, which L leads. S, with men, and H, with ships, both at peace, join it.")
def _():
    t.find(2)


@t.event(29, "ROOT = L, who leads the war of case 2. The rulers at peace join the war.")
def _():
    t.join("s", t.MEN)
    t.join("h", SHIPS)
    t.begin(2, "s", "h")


@t.event(21, "ROOT = S. A quarter of its levy, under its own banner, and H's 50 galleys.")
def _():
    t.send("a")
    lend_ships("h", "s")
    t.check(
        "two allies can send each other men and ships",
        t.at("s", f"{t.sent} {BORROWS}") + " " + t.at("h", f"{LENDS} NOT = {{ has_character_flag = alc_hosting }}"),
    )
    t.next(22, 2)


@t.event(22, "Two days later the men arrive, H calls its ships home (a monthly check by hand), and the war ends.")
def _():
    def body():
        t.arrive()
        t.check(
            "men and ships cross: the sender has both its own men and the ships",
            f"has_earmarked_regiments = alc_own {t.sent} {BORROWS} {t.at('h', LENDS)}",
        )
        t.w(f"""{t.at('h', 'set_character_flag = afl_recalling')}
afl_monthly_check_effect = yes""")
        t.check(
            "men and ships cross: ships called home leave the men",
            "OR = { has_character_flag = afl_ending NOT = { has_character_flag = afl_borrowing } } "
            f"has_earmarked_regiments = alc_own {t.sent}",
        )
        t.end_war()
        t.next(23, 1)
        t.next(24, 1)

    t.still(2, body)


@t.event(23, "A day later.")
def _():
    t.check(
        "men and ships cross: peace sends the men home",
        f"{result(2)} {t.home} NOT = {{ has_earmarked_regiments = alc_own }}",
    )


ships_home(2, "h", "s", "men and ships cross: the ships are home too", 5)


# --- Case 3 --------------------------------------------------------------------------------------


@t.event(30, "Case 3. Finds its war, as case 1.")
def _():
    t.find(3)


@t.event(39, "ROOT = L, who leads the war of case 3. S, at peace, has what the case needs, and joins the war.")
def _():
    join_ally(3)


@t.event(31, "ROOT = S. Half its levy, under H's command, and 50 galleys.")
def _():
    t.send("b")
    lend_ships("s", "h")
    t.next(32, 2)


@t.event(32, "Two days later the men arrive, S calls them home, and then the ships (a monthly check by hand).")
def _():
    def body():
        t.arrive()
        t.w("alc_recall_effect = yes")
        t.check(
            "men called home leave the ships with the ally",
            t.at("s", f"{result(5)} {t.home} {LENDS}") + " " + t.at("h", f"{HOSTS_NOT} {BORROWS}"),
        )
        t.w(f"""set_character_flag = afl_recalling
{t.at('h', 'afl_monthly_check_effect = yes')}""")
        t.next(34, 1)

    t.still(3, body)


ships_home(3, "s", "h", "men called home first: the ships can follow", 5)

FREE = f"""# {N}_free: an AI ruler that no test has taken and no contract of either mod binds.
# Scope: a character.
{N}_free = {{
	ai = yes
	is_landed = yes
	NOT = {{ has_character_flag = ck2test_ruler }}
	NOT = {{ has_character_flag = afl_test_requester }}
	NOT = {{ afl_in_contract_trigger = yes }}
	NOT = {{ has_character_flag = alc_sending }}
	NOT = {{ has_character_flag = alc_hosting }}
}}
"""
SHIPS_AWAY = f"""
# {N}_ships_away: a holding of this ruler carries Allied Fleets' "Ships away". Scope: a character.
{N}_ships_away = {{
	any_demesne_title = {{
		OR = {{
			has_holding_modifier = afl_ships_away_10
			has_holding_modifier = afl_ships_away_1
		}}
	}}
}}
"""

if __name__ == "__main__":
    files = t.files(
        ("allied_fleets", "Allied Fleets"),
        cases=3,
        free=FREE,
        wealth="the crews, the men and their passage",
        triggers=SHIPS_AWAY,
    )
    write(files, f"_joint/{N}", __file__)
