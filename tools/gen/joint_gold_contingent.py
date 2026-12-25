#!/usr/bin/env python3
"""Generate the joint test of Allied Contingents and Gold Loans, tests/game/_joint/gold_contingent/.

Usage: python3 tools/gen/joint_gold_contingent.py [ROOT]   (rewrites the files; ROOT: this repository)

The search for rulers and the steps of a contingent are JointCase's, in contingent_tests.py.
"""

from contingent_tests import JointCase, result, write

N = "gold_contingent"
t = JointCase(N)

OWES = "has_character_flag = gln_in_debt has_character_modifier = gln_debtor is_variable_equal = { which = gln_due value = 125 }"
OWES_NOT = (
    "NOT = { has_character_flag = gln_in_debt } NOT = { has_character_modifier = gln_debtor } "
    "NOT = { has_character_modifier = gln_defaulter }"
)
IS_OWED = "has_character_modifier = gln_lending"
IS_OWED_NOT = "NOT = { has_character_modifier = gln_lending }"
HOSTS_NOT = "NOT = { has_character_flag = alc_hosting } NOT = { has_earmarked_regiments = alc_lent }"

t.comment(f"""Joint test of Allied Contingents and Gold Loans (#97; docs/test-pipeline.md, "All mods together"): men
and gold lent between two rulers who fight in one war. S sends the men, H gets them, L leads the war.
{N}.10 to .14: S lends H gold as well. The debt and the claim are handed to courtiers and come back
  to who holds the title (gln_debt_follows_title_effect, gln_claims_follow_title_effect). Then H refuses
  to repay: S goes to war for the debt, and its men must not go on serving H. (H = L)
{N}.20 to .25: S, a theocracy if one is free, leads the war, owes H gold and dies: whoever gets
  its main title has both the debt and the men, though the game may name another as heir at the death.
The loan is 100 gold for five years at 5%: 125 to repay. The mods' own effects run, on the event targets they
use in play: alc_sender, alc_host, gln_lender, gln_borrower. The men arrive by a monthly check run by hand
(alc_month_effect), so that each case is over within days; if its war ends by itself even so, it starts
again, once, with other rulers. When the other tests have taken every ruler at war, two at peace go to war
for the case (common/cb_types/{N}_cb_types.txt). ck2test_ruler marks the rulers taken.
tests/game/_joint/debt_war/ (Gold Loans) has the other half: men sent into a war over a debt, which the
payment or the deaths of lender and borrower then change.
Constructs: tests/game/allied_contingents/events/alctest_events.txt,
tests/game/_joint/fleet_loan/events/ and tests/game/gold_loans/events/ (the loan and the war for it).""")
t.start(((10, 5), (20, 6)), done=100)


def lend_gold(lender: str, borrower: str) -> None:
    t.w(f"""{t.at(lender, 'save_event_target_as = gln_lender')}
{t.target(borrower)} = {{
	save_event_target_as = gln_borrower
	set_variable = {{ which = gln_d_lent value = 100 }}
	set_variable = {{ which = gln_d_years value = 5 }}
	set_variable = {{ which = gln_d_rate value = 5 }}
	set_variable = {{ which = gln_d_pledge value = 0 }}
	gln_total_effect = yes
	gln_sign_effect = yes
}}""")


# --- Case 1 --------------------------------------------------------------------------------------


@t.event(10, "Case 1. Finds its war, which H leads. S, at peace, has men, and joins it.")
def _():
    t.find(1)


@t.event(
    19,
    "ROOT = L, who leads the war of case 1. S, at peace, has what the case needs, and joins the war. When nobody\n"
    "in L's diplomatic range can (a war in Yugra), the case starts again with other rulers, twice at most.",
)
def _():
    t.w(f"{t.target('l')} = {{ save_event_target_as = {N}_h }}")
    t.join("s", t.MEN + "\n\t\twealth = 100")
    t.w(f"""if = {{
	limit = {{
		NOT = {{ has_global_flag = {N}_no_sender_2 }}
		NOT = {{ {t.at('s', t.side('s', 'l'))} }}
	}}
	log = "{N}: case 1: nobody in reach of [{N}_l.GetBestName] ([{N}_l.GetID]) can send men, so the case starts again"
	if = {{
		limit = {{ has_global_flag = {N}_no_sender }}
		set_global_flag = {N}_no_sender_2
	}}
	set_global_flag = {N}_no_sender
	character_event = {{ id = {N}.10 days = 1 }}
}}""")
    t.nested("else = {", lambda: t.begin(1))


@t.event(11, "ROOT = S. Half its levy, under H's command, and 100 gold.")
def _():
    t.send("b")
    lend_gold("s", "h")
    t.check(
        "a ruler can lend an ally both men and gold",
        t.at("s", f"{t.sent} {IS_OWED}") + " " + t.at("h", f"has_character_flag = alc_hosting {OWES}"),
    )
    t.w(f"""# H's debt goes to a courtier, as to an heir who never got the title, and comes back to who holds it.
{t.target('h')} = {{
	primary_title = {{ save_event_target_as = gln_own_title }}
	current_heir = {{ save_event_target_as = gln_heir save_event_target_as = {N}_c }}
	random_courtier = {{
		limit = {{ is_landed = no }}
		save_event_target_as = gln_heir
		save_event_target_as = {N}_c
	}}
	clear_delayed_event = {{ id = gln.20 }}
	gln_targets_effect = yes
	gln_pass_debt_effect = yes
	remove_character_modifier = gln_debtor
}}
{t.at('c', 'gln_debt_follows_title_effect = yes')}""")
    t.check(
        "a debt follows the title, not the heir who missed it",
        f"{t.at('h', OWES)} {IS_OWED} "
        + t.at("c", "NOT = { has_character_flag = gln_in_debt } NOT = { has_character_modifier = gln_debtor }"),
    )
    t.w(f"""# So does S's claim.
primary_title = {{ save_event_target_as = gln_own_title }}
current_heir = {{ save_event_target_as = {N}_d }}
random_courtier = {{
	limit = {{ is_landed = no }}
	save_event_target_as = {N}_d
}}
{t.target('h')} = {{
	save_persistent_event_target = {{ name = gln_creditor scope = {t.target('d')} }}
	set_character_flag = gln_claim_passed
}}
remove_character_modifier = gln_lending
{t.target('d')} = {{
	add_character_modifier = {{ name = gln_lending duration = -1 }}
	gln_claims_follow_title_effect = yes
}}""")
    creditor = f"persistent_event_target:gln_creditor = {{ character = {t.target('s')} }}"
    t.check(
        "a claim follows the title, not the heir who missed it",
        t.at("h", f"{OWES} NOT = {{ has_character_flag = gln_claim_passed }} {creditor}")
        + f" {IS_OWED} {t.at('d', IS_OWED_NOT)}",
    )
    t.next(12, 2)


@t.event(12, "Two days later the men arrive and serve a month; then H refuses to repay, and S goes to war for it.")
def _():
    def body():
        t.arrive()
        t.w("alc_month_effect = yes # a month of service, which S pays")
        t.check(
            "gold and men lent: the men's pay is not counted against the debt",
            t.at("h", f"has_earmarked_regiments = alc_lent {OWES}")
            + " check_variable = { which = alc_spent value = 0.1 }",
        )
        t.w(f"""gln_test_pick_a_effect = yes # the lender means to collect
{t.at('h', 'gln_default_effect = yes')}""")
        t.check(
            "gold and men lent: a refused debt alone leaves the men with the ally",
            t.at("h", "has_character_flag = gln_defaulted has_earmarked_regiments = alc_lent") + f" {t.sent}",
        )
        t.w(f"war = {{ target = {t.target('h')} casus_belli = gln_debt_collection }}")
        t.next(13, 1)

    t.still(1, body)


@t.event(13, "A day later. Then the war over the debt ends, and H repays.")
def _():
    enemy = f"any_current_enemy = {{ character = {t.target('h')} }}"
    t.w(
        f"""if = {{
	limit = {{ {enemy} }}
	log = "{N}: [{N}_s.GetBestName] ([{N}_s.GetID]) is at war with [{N}_h.GetBestName] ([{N}_h.GetID]), beside whom it fought"
}}
else = {{ log = "{N}: the game allowed no war between [{N}_s.GetBestName] ([{N}_s.GetID]) and [{N}_h.GetBestName] ([{N}_h.GetID]), who fight side by side" }}"""
    )
    t.check(
        "gold and men lent: no men serve an ally their lord is at war with",
        f"OR = {{ NOT = {{ {enemy} }} AND = {{ {result(5)} {t.home} {t.at('h', HOSTS_NOT)} }} }}",
    )
    t.check(
        "gold and men lent: the debt outlives the war's first day",
        t.at("h", f"{OWES} has_character_flag = gln_defaulted") + f" {IS_OWED}",
    )
    t.w(f"""if = {{
	limit = {{ has_character_flag = alc_month }}
	alc_recall_effect = yes
}}
any_war = {{
	limit = {{ attacker = {{ character = {t.target('s')} }} defender = {{ character = {t.target('h')} }} }}
	end_war = whitepeace
}}
{t.target('h')} = {{
	wealth = 500
	gln_repay_effect = yes
}}""")
    t.next(14, 1)


@t.event(14, "A day later.")
def _():
    t.check(
        "gold and men lent: nothing is left of either contract",
        f"{t.home} {IS_OWED_NOT} {t.at('h', f'{HOSTS_NOT} {OWES_NOT}')}",
    )


# --- Case 2 --------------------------------------------------------------------------------------


@t.event(20, "Case 2. Finds its war, which S leads. H, at peace, joins it.")
def _():
    # A theocracy goes to war first, if one is free: its title goes to another than current_heir.
    leader = t.target("l")
    t.w(f"""clr_global_flag = {N}_abbot
random_independent_ruler = {{
	limit = {{
		{N}_free = yes
		{N}_at_peace = yes
		is_theocracy = yes
	}}
	{N}_take_effect = yes
	save_event_target_as = {N}_l
	random_independent_ruler = {{
		limit = {{
			{N}_free = yes
			{N}_at_peace = yes
			is_within_diplo_range = {leader}
			NOT = {{ is_allied_with = {leader} }}
			NOT = {{ has_non_aggression_pact_with = {leader} }}
			NOT = {{ has_truce = {leader} }}
			NOT = {{ reverse_has_truce = {leader} }}
		}}
		set_character_flag = ck2test_ruler
		save_event_target_as = {N}_e
		{leader} = {{
			war = {{ target = {t.target('e')} casus_belli = {N}_war }}
			character_event = {{ id = {N}.29 days = 1 }}
		}}
		set_global_flag = {N}_abbot
		log = "{N}: case 2: [{N}_l.GetBestName] ([{N}_l.GetID]), a theocracy, goes to war with [{N}_e.GetBestName] ([{N}_e.GetID]) for the test"
	}}
}}""")
    t.nested(f"if = {{\n\tlimit = {{ NOT = {{ has_global_flag = {N}_abbot }} }}", lambda: t.find_leader(2))


@t.event(29, "ROOT = L, who leads the war of case 2. The rulers at peace join the war.")
def _():
    t.w(f"{t.target('l')} = {{ save_event_target_as = {N}_s }}")
    t.join("h", "\t\trealm_levies = 500")
    t.w(
        f"""log = "{N}: case 2: [{N}_s.GetBestName] ([{N}_s.GetID]) sends men to [{N}_h.GetBestName] ([{N}_h.GetID]) in its own war on [{N}_e.GetBestName] ([{N}_e.GetID])"
{t.at('s', f'character_event = {{ id = {N}.21 }}')}"""
    )


@t.event(
    21,
    "ROOT = S. H lends it 100 gold, and it sends 400 men under its own banner: the steps of alc_open_effect\n"
    "without its question, since a war leader has its levies raised (alctest.60).",
)
def _():
    lend_gold("h", "s")
    t.w(f"""current_heir = {{ set_character_flag = ck2test_ruler }}
save_event_target_as = alc_sender
{t.at('h', 'save_event_target_as = alc_host alc_test_pick_b_effect = yes')}
alc_test_pick_a_effect = yes
set_character_flag = alc_sending
alc_find_war_effect = yes
alc_find_place_effect = yes
alc_find_way_effect = yes
set_variable = {{ which = alc_m25 value = 400 }}
set_variable = {{ which = alc_share value = 25 }}
alc_choose_share_effect = yes""")
    t.next(22, 2)


@t.event(22, "Two days later the men arrive.")
def _():
    def body():
        t.arrive()
        t.w(f"""primary_title = {{ save_event_target_as = {N}_t }}
if = {{
	limit = {{ current_heir = {{ is_landed = yes }} }}
	log = "{N}: case 2: the heir of [{N}_s.GetBestName] ([{N}_s.GetID]) holds land"
}}
else = {{ log = "{N}: case 2: the heir of [{N}_s.GetBestName] ([{N}_s.GetID]) holds no land" }}""")
        t.next(23, 1)

    t.still(2, body)


@t.event(23, "S dies.")
def _():
    t.w(f"""{t.at('h', f'character_event = {{ id = {N}.24 days = 3 }}')}
death = {{ death_reason = death_natural }}""")


@t.event(24, "Three days later, ROOT = H. The heir then repays and calls the men home.")
def _():
    def body():
        # Which parts of the two contracts are there, in the log, for a check that failed.
        for who, condition, yes, no in (
            (
                "s",
                "has_character_flag = gln_in_debt has_character_modifier = gln_debtor",
                "owes the gold",
                "owes no gold",
            ),
            ("h", IS_OWED, "is owed the gold", "is owed no gold"),
            ("s", "has_character_flag = alc_month", "has the men's contract", "has no contract for men"),
            ("s", "has_earmarked_regiments = alc_own", "has the men", "has none of the men"),
        ):
            log = f'log = "{N}: case 2, after the death: [{N}_{who}.GetBestName] ([{N}_{who}.GetID])'
            t.w(f"""if = {{ limit = {{ {t.at(who, condition)} }} {log} {yes}" }}
else = {{ {log} {no}" }}""")
        t.check(
            "an heir takes over both the debt and the men sent",
            t.at("s", f"{OWES} has_character_flag = alc_month has_earmarked_regiments = alc_own") + f" {IS_OWED}",
        )
        t.w(f"""{t.target('s')} = {{
	wealth = 500
	gln_repay_effect = yes
	alc_recall_effect = yes
	character_event = {{ id = {N}.25 days = 1 }}
}}""")

    t.w(f"{t.target('t')} = {{ holder_scope = {{ save_event_target_as = {N}_s }} }}")
    t.still(2, body)


@t.event(25, "A day later, ROOT = the heir.")
def _():
    t.check("an heir can end both", f"{t.home} {OWES_NOT} {t.at('h', IS_OWED_NOT)}")


FREE = f"""# {N}_free: an AI ruler that no test has taken and no contract of either mod binds. It has an
# heir: both mods end the contracts of a ruler who dies without one. A pope in January 1067 may have none.
# Scope: a character.
{N}_free = {{
	ai = yes
	is_landed = yes
	wealth = 0
	current_heir = {{ is_alive = yes }}
	NOT = {{ has_character_flag = ck2test_ruler }}
	gln_can_borrow = yes
	NOT = {{ has_character_modifier = gln_lending }}
	NOT = {{ has_character_flag = alc_sending }}
	NOT = {{ has_character_flag = alc_hosting }}
}}
"""

if __name__ == "__main__":
    files = t.files(("gold_loans", "Gold Loans"), cases=2, free=FREE, wealth="the loan, the men and their passage")
    write(files, f"_joint/{N}", __file__)
