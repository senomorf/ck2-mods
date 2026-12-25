#!/usr/bin/env python3
"""Writes tests/game/_joint/fleet_loan/, the joint test of Allied Fleets + Gold Loans. Usage: python3 tools/gen/joint_fleet_loan.py [ROOT]

Edit the cases here, not the files it writes. ROOT is this repository unless given; tests/test_gen_tests.py
checks that the committed files are what this script writes."""
import os, sys
from pathlib import Path
D = os.path.join(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parents[2], "tests/game/_joint/fleet_loan")
GB, GL, AB, AL = ("event_target:"+x for x in ("gln_borrower", "gln_lender", "afl_borrower", "afl_lender"))
WHO = "[gln_lender.GetBestName] ([gln_lender.GetID]) and [gln_borrower.GetBestName] ([gln_borrower.GetID])"
def ind(t, n=1): return "\n".join("\t"*n+l if l else l for l in t.split("\n"))
def chk(name, cond, detail=WHO):
    return 'if = { limit = { %s } log = "CK2TEST pass %s" }\nelse = { log = "CK2TEST fail %s: %s" }' % (cond, name, name, detail)
def ev(i, doc, body):
    return "# "+doc.replace("\n", "\n# ")+"\ncharacter_event = {\n\tid = fleet_loan.%d\n\thide_window = yes\n\tis_triggered_only = yes\n\n\timmediate = {\n%s\n\t}\n}\n" % (i, ind(body, 2))
def nxt(i, d=0): return "character_event = { id = fleet_loan.%d%s }" % (i, " days = %d" % d if d else "")
def on(who, body): return who+" = {\n"+ind(body)+"\n}"
AT_WAR = "any_current_enemy = { character = %s }" % GB
FLEET = AB+" = { has_character_flag = afl_borrowing has_earmarked_regiments = afl_charter } "+AL+" = { has_character_flag = afl_lending fleet_loan_ships_away = yes }"
NO_FLEET = AB+" = { NOT = { has_character_flag = afl_borrowing } NOT = { has_earmarked_regiments = afl_charter } } "+AL+" = { NOT = { has_character_flag = afl_lending } NOT = { fleet_loan_ships_away = yes } }"
DEBT = GB+" = { has_character_flag = gln_in_debt has_character_modifier = gln_debtor } "+GL+" = { has_character_modifier = gln_lending }"
NO_DEBT = GB+" = { NOT = { has_character_flag = gln_in_debt } NOT = { has_character_modifier = gln_debtor } NOT = { has_character_modifier = gln_defaulter } } "+GL+" = { NOT = { has_character_modifier = gln_lending } }"
REFUSED = GB+" = { gln_defaulted_on_root = yes }"

def setup(start, found):
    """The rulers, picked one inside the other, so that a case that starts again never runs on with its old
    ones. ROOT = the starter."""
    return "\n".join([on("any_independent_ruler", "limit = { fleet_loan_free = yes afl_can_lend_trigger = yes }\nafl_count_base_effect = yes"),
        "clr_character_flag = fleet_loan_found", on("while", "count = 5\nlimit = { NOT = { has_character_flag = fleet_loan_found } }\n"+on("random_independent_ruler", """limit = {
	fleet_loan_free = yes
	afl_can_lend_trigger = yes
	check_variable = { which = afl_base value = 6 }
	NOT = { check_variable = { which = afl_base value = 50 } }
}
save_event_target_as = afl_lender
"""+on("random_independent_ruler", """limit = {
	NOT = { character = event_target:afl_lender }
	fleet_loan_free = yes
	afl_can_charter_trigger = yes
	is_within_diplo_range = event_target:afl_lender
	NOT = { is_allied_with = event_target:afl_lender }
	NOT = { has_non_aggression_pact_with = event_target:afl_lender }
	NOT = { has_truce = event_target:afl_lender }
	NOT = { reverse_has_truce = event_target:afl_lender }
}
save_event_target_as = afl_borrower
"""+on(AL, "set_character_flag = ck2test_ruler\nadd_trait = immortal\nprimary_title = { save_event_target_as = fleet_loan_lender_title }")+"\n"
        +on(AB, "set_character_flag = ck2test_ruler\nadd_trait = immortal\nprimary_title = { save_event_target_as = fleet_loan_borrower_title }")+"\n"
        +on("ROOT", "set_character_flag = fleet_loan_found")+"\n"+start))),
        chk(found, "has_character_flag = fleet_loan_found", "five tries; the last lender was [afl_lender.GetBestName] ([afl_lender.GetID])")])

def unless_spoiled(first, body):
    """body, or the case from its start with other rulers."""
    return ("if = {\n\tlimit = { fleet_loan_spoiled = yes }\n\tfleet_loan_again_effect = yes\n\tevent_target:fleet_loan_starter = { "+nxt(first, 1)
            +" }\n}\nelse = {\n"+ind(body)+"\n}")

def sign():
    return "\n".join([
    on(GL, "fleet_loan_zero_effect = yes\nwealth = 1000"),
    on(GB, """fleet_loan_zero_effect = yes
set_variable = { which = gln_d_lent value = 100 }
set_variable = { which = gln_d_years value = 5 }
set_variable = { which = gln_d_rate value = 5 }
gln_total_effect = yes
gln_sign_effect = yes"""),
    on(AB, """set_character_flag = afl_request_pending
set_character_flag = afl_charter
set_variable = { which = afl_ask value = 50 }"""),
    on(AL, "set_character_flag = afl_request_incoming"),
    on(AB, "afl_set_charter_terms_effect = yes"),
    on(AL, "afl_start_charter_effect = yes")])

E = []
E.append("""namespace = fleet_loan

# Joint test of Allied Fleets and Gold Loans (#97; docs/test-pipeline.md, "All mods together"): a loan of
# gold and a charter of 50 galleys between the same two rulers, then war over the unpaid loan.
# fleet_loan.10 to .15: one ruler lends both the gold and the ships, and wins the war.
# fleet_loan.20 to .25: the ruler who owes gold hires its ships out to the one it owes; it pays in the war.
# In both, ROOT is the ruler who lent the gold, and the war must end the charter and leave the debt.
# A contract stays with the title it was signed for, so a case whose lender or borrower loses its main title
# before the war has ended the charter starts again with other rulers (fleet_loan_spoiled; run 51812582457).
# A charter's monthly check (afl.20) and a loan's month (gln.20) come every 30 days, so the war starts on
# day 52 and is checked on day 61. The mods' own effects run on the event targets they use in play:
# gln_lender, gln_borrower, afl_lender, afl_borrower.
# The ships come from rulers with fewer than 50 galleys, which leaves the few great fleets to Allied
# Fleets' own tests. ck2test_ruler marks the rulers taken, until their case is over (fleet_loan_release_effect).
# Constructs: tests/game/gold_loans/events/glntest_events.txt, tests/game/allied_fleets/events/.

# The first ruler on_startup reaches starts both cases, once.
character_event = {
	id = fleet_loan.1
	hide_window = yes
	is_triggered_only = yes

	trigger = {
		is_ruler = yes
		age = 16
		NOT = { age = 45 }
		NOT = { has_character_flag = ck2test_ruler }
		NOT = { has_global_flag = fleet_loan_started }
	}

	immediate = {
		set_global_flag = fleet_loan_started
		set_character_flag = ck2test_ruler # no other test may end this ruler, whose events start the cases
		add_trait = immortal # nor illness (vanilla/events/rip_eternal_life_events.txt)
		save_event_target_as = fleet_loan_starter
		character_event = { id = fleet_loan.10 days = 2 }
		character_event = { id = fleet_loan.20 days = 3 }
	}
}
""")

def case(n, doc, roles, gold, gold_name, after, last, last_name):
    lenders = {"both": (AL, AB), "cross": (AB, AL)}[roles]
    E.append(ev(n, doc, setup(on(lenders[0], "save_event_target_as = gln_lender")+"\n"+on(lenders[1], "save_event_target_as = gln_borrower")+"\n"+on(GL, nxt(n+1)),
        "%s, once the rulers are found" % after)))
    E.append(ev(n+1, "Both contracts are signed. ROOT = the lender of the gold.", "\n".join([
        'log = "fleet_loan: gold lender [gln_lender.GetBestName] ([gln_lender.GetID]), gold borrower [gln_borrower.GetBestName] ([gln_borrower.GetID]), ships from [afl_lender.GetBestName] ([afl_lender.GetID])"',
        sign(),
        chk({"both": "one ruler can lend another gold and ships", "cross": "a ruler who owes gold can hire out ships to its lender"}[roles], DEBT+" "+FLEET),
        chk(gold_name, gold),
        on(AB, "wealth = 300 # for the ships' monthly pay"), nxt(n+2, 35)])))
    E.append(ev(n+2, "Day 35: a month has passed for both.", unless_spoiled(n, "\n".join([
        chk("%s, both contracts count their months" % after, DEBT+" "+FLEET+" "+GB+" = { is_variable_equal = { which = gln_months value = 59 } } "+AB+" = { is_variable_equal = { which = afl_months value = 1 } }",
            "[gln_borrower.gln_months.GetValue] months left of the loan, [afl_borrower.afl_months.GetValue] of the charter gone, "+WHO), nxt(n+3, 17)]))))
    E.append(ev(n+3, "Day 52: the debt is refused, and the lender goes to war for it. afl_ai_served keeps Allied Fleets' AI\nfrom hiring other ships for this war.", unless_spoiled(n, "\n".join([
        "gln_test_pick_a_effect = yes", on(AB, "set_character_flag = afl_ai_served"), on(GB, "gln_default_effect = yes"),
        chk("%s, a refused debt alone leaves the charter" % after, REFUSED+" "+FLEET),
        "war = { target = event_target:gln_borrower casus_belli = gln_debt_collection }", nxt(n+4, 9)]))))
    E.append(ev(n+4, "Day 61: the charter's check has seen the war.", unless_spoiled(n, "\n".join([
        chk("%s, the war over the debt is on" % after, AT_WAR),
        chk("%s, the war ends the charter and sends the ships home" % after, NO_FLEET),
        chk("%s, the debt outlives the charter" % after, REFUSED+" "+DEBT),
        last, nxt(n+5, 1)]))))
    E.append(ev(n+5, "A day later.", "\n".join([chk(last_name, "NOT = { %s } %s %s" % (AT_WAR, NO_DEBT, NO_FLEET)),
        GL+" = { fleet_loan_release_effect = yes }\n"+GB+" = { fleet_loan_release_effect = yes }", "fleet_loan_over_effect = yes"])))
case(10, "One ruler lends both. The rulers: a lender with some ships, a borrower near enough, both free.", "both",
    "wealth = 930 NOT = { wealth = 931 } "+GB+" = { wealth = 70 NOT = { wealth = 71 } }", "one ruler lends both, 100 gold comes, 30 goes for the ships", "one ruler lends both",
    "fleet_loan_zero_effect = yes\n"+on(GB, "fleet_loan_zero_effect = yes")+"\n"+on("any_war", "limit = { attacker = { character = event_target:gln_lender } defender = { character = event_target:gln_borrower } }\nend_war = success")
    +"\n"+chk("one ruler lends both, the war won brings the debt and a quarter", "wealth = 156 "+GB+" = { NOT = { wealth = -156 } }"),
    "one ruler lends both, the war won leaves nothing of either contract")
case(20, "The gold and the ships go opposite ways. The rulers as in fleet_loan.10.", "cross",
    "wealth = 870 NOT = { wealth = 871 } "+GB+" = { wealth = 130 NOT = { wealth = 131 } }", "gold and ships cross, the borrower gets the loan and the ships' price", "gold and ships cross",
    on(GB, "wealth = 500\ngln_repay_effect = yes"),
    "gold and ships cross, paying in the war ends it and leaves nothing of either contract")

def w(p, t):
    p = os.path.join(D, p); os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "w", encoding="cp1252", newline="\n").write(t)
w("events/fleet_loan_events.txt", "\n".join(E))
w("mods.txt", "allied_fleets\ngold_loans\n")
w("common/on_actions/fleet_loan_on_actions.txt", """# Starts the joint test of Allied Fleets and Gold Loans (events/fleet_loan_events.txt).
on_startup = {
	events = {
		fleet_loan.1
	}
}
""")
w("common/scripted_effects/fleet_loan_effects.txt", """# fleet_loan_zero_effect: no gold and no debt (clear_wealth leaves a debt; docs/ck2-notes.md). Scope: a character.
fleet_loan_zero_effect = {
	export_to_variable = { which = fleet_loan_w value = wealth }
	multiply_variable = { which = fleet_loan_w value = -1 }
	wealth = fleet_loan_w
}

# fleet_loan_release_effect: this ruler's case is over, so other tests may take it. Scope: a character.
fleet_loan_release_effect = {
	clr_character_flag = ck2test_ruler
	clr_character_flag = afl_ai_served
	remove_trait = immortal
	gln_test_pick_none_effect = yes
}

# fleet_loan_over_effect: a case is over. After the second one the starter is free too, and the test is done.
# Scope: any; fleet_loan_starter saved.
fleet_loan_over_effect = {
	if = {
		limit = { has_global_flag = fleet_loan_one_over }
		event_target:fleet_loan_starter = { fleet_loan_release_effect = yes }
		log = "CK2TEST done"
	}
	else = { set_global_flag = fleet_loan_one_over }
}

# fleet_loan_again_effect: gives up a spoiled case: no war, no debt, both rulers free. The charter runs on with
# the title's new holder. Scope: any; the four rulers saved.
fleet_loan_again_effect = {
	log = "fleet_loan: [gln_lender.GetBestName] ([gln_lender.GetID]) or [gln_borrower.GetBestName] ([gln_borrower.GetID]) lost a main title: again with others"
	any_war = {
		limit = { attacker = { character = event_target:gln_lender } defender = { character = event_target:gln_borrower } }
		end_war = invalid
	}
	event_target:gln_borrower = {
		if = {
			limit = { has_character_flag = gln_in_debt }
			gln_forgive_effect = yes
		}
		remove_character_modifier = gln_defaulter
	}
	event_target:afl_lender = { fleet_loan_release_effect = yes }
	event_target:afl_borrower = { fleet_loan_release_effect = yes }
}
""")
w("common/scripted_triggers/fleet_loan_triggers.txt", """# fleet_loan_free: an AI ruler at peace that no test has taken and no contract of either mod binds.
# Scope: a character.
fleet_loan_free = {
	ai = yes
	is_landed = yes
	war = no
	age = 16
	NOT = { age = 50 }
	is_theocracy = no
	is_tributary = no
	NOT = { controls_religion = yes }
	NOT = { has_character_flag = ck2test_ruler }
	NOT = { has_character_flag = afl_test_requester }
	gln_can_borrow = yes
	NOT = { has_character_modifier = gln_lending }
	NOT = { afl_in_contract_trigger = yes }
}

# fleet_loan_spoiled: the lender or the borrower no longer holds the main title its contracts were signed for.
# Scope: any; both titles saved.
fleet_loan_spoiled = {
	OR = {
		event_target:fleet_loan_lender_title = { NOT = { holder_scope = { character = event_target:afl_lender } } }
		event_target:fleet_loan_borrower_title = { NOT = { holder_scope = { character = event_target:afl_borrower } } }
	}
}

# fleet_loan_ships_away: a holding of this ruler carries Allied Fleets' "Ships away". Scope: a character.
fleet_loan_ships_away = {
	any_demesne_title = {
		OR = {
			has_holding_modifier = afl_ships_away_10
			has_holding_modifier = afl_ships_away_1
		}
	}
}
""")
w("log_checks.txt", """# Checks on the all-mods run's game.log for the joint test fleet_loan (tools/harness.py report; format there).
count line and the lender are at war >= 2             # Allied Fleets ended both charters because of the war
count line fleet_loan: gold lender >= 2               # both cases found their rulers
""")
print(sum(e.count("CK2TEST pass") for e in E), "checks")
