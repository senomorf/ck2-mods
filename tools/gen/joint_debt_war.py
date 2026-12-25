#!/usr/bin/env python3
"""Writes tests/game/_joint/debt_war/, the joint test of Allied Contingents + Gold Loans. Usage: python3 tools/gen/joint_debt_war.py [ROOT]

Edit the cases here, not the files it writes. ROOT is this repository unless given; tests/test_gen_tests.py
checks that the committed files are what this script writes."""
import os, sys
from pathlib import Path
D = os.path.join(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parents[2], "tests/game/_joint/debt_war")
H, E_, S, H2, S2 = ("event_target:debt_war_"+x for x in ("h", "e", "s", "h2", "s2"))
NAMES = "[debt_war_h.GetBestName] ([debt_war_h.GetID]) against [debt_war_e.GetBestName] ([debt_war_e.GetID]), with [debt_war_s.GetBestName] ([debt_war_s.GetID])"
def ind(t, n=1): return "\n".join("\t"*n+l if l else l for l in t.split("\n"))
def chk(name, cond, detail=NAMES):
    return 'if = {\n\tlimit = {\n%s\n\t}\n\tlog = "CK2TEST pass %s"\n}\nelse = { log = "CK2TEST fail %s: %s" }' % (ind(cond, 2), name, name, detail)
def ev(i, doc, body):
    return "# debt_war.%d: " % i+doc.replace("\n", "\n# ")+"\ncharacter_event = {\n\tid = debt_war.%d\n\thide_window = yes\n\tis_triggered_only = yes\n\n\timmediate = {\n%s\n\t}\n}\n" % (i, ind(body, 2))
def nxt(i, d=0): return "character_event = { id = debt_war.%d%s }" % (i, " days = %d" % d if d else "")
def on(who, body): return who+" = {\n"+ind(body)+"\n}"
def owes(who, lender): return who+" = {\n\thas_character_flag = gln_in_debt\n\thas_character_modifier = gln_debtor\n\tis_variable_equal = { which = gln_due value = 125 }\n\tpersistent_event_target:gln_creditor = { character = %s }\n}\n%s = { has_character_modifier = gln_lending }" % (lender, lender)
def at_war(a): return a+" = { any_current_enemy = { character = %s } }" % E_
def beside(a): return a+" = {\n\tany_war = {\n\t\tany_attacker = { character = %s }\n\t\tany_attacker = { character = %s }\n\t}\n}" % (a, S)
def lend(lender, borrower): return "\n".join([
    on(lender, "save_event_target_as = gln_lender\ndebt_war_zero_effect = yes\nwealth = 1000"),
    on(borrower, "save_event_target_as = gln_borrower\ndebt_war_zero_effect = yes\ndebt_war_borrow_effect = yes")])

EV = ["""namespace = debt_war

# Joint test of Allied Contingents and Gold Loans (#97; docs/test-pipeline.md, "All mods together"): men
# sent to an ally whose war is over a refused debt, while the two allies owe each other gold as well.
# In both cases E refuses to repay H, H goes to war for it (gln_debt_collection), and S, at peace, joins H.
#   debt_war.10 to .18  S lends H gold and sends men under H's command. E pays, which ends the war without a
#                       victor: the men must go home, and H still owes S.
#   debt_war.20 to .30  S owes H gold and sends men under its own banner. H dies: its heir must take over both
#                       claims, the war and the ally's men. S dies: its heir must owe the debt, and the men go
#                       home, since the heir of a ruler who only joined a war is not in it (docs/ck2-notes.md).
#                       Then H's heir wins.
# The mods' own effects run as in play, on the event targets they use there. The tests call the monthly check
# (alc_month_effect) themselves, so that the men arrive within days. ck2test_ruler marks the rulers taken,
# until their case is over (debt_war_release_effect).
# Constructs: tests/game/gold_loans/events/glntest_events.txt and
# tests/game/allied_contingents/events/alctest_events.txt.

# debt_war.1: the first ruler on_startup reaches starts both cases, once.
character_event = {
	id = debt_war.1
	hide_window = yes
	is_triggered_only = yes

	trigger = {
		is_ruler = yes
		age = 16
		NOT = { age = 45 }
		NOT = { has_character_flag = ck2test_ruler }
		NOT = { has_global_flag = debt_war_started }
	}

	immediate = {
		set_global_flag = debt_war_started
		set_character_flag = ck2test_ruler # no other test may end this ruler, whose events start the cases
		add_trait = immortal # nor illness (vanilla/events/rip_eternal_life_events.txt)
		character_event = { id = debt_war.10 days = 4 }
		character_event = { id = debt_war.20 days = 5 }
	}
}
"""]

def start(n, case):
    """Events n to n+3: the rulers, the refused debt and the war, S joins, and the joint check that it did."""
    EV.append(ev(n, case+" Finds H and E.", on("random_independent_ruler", """limit = {
	debt_war_free = yes
	realm_levies = 800
}
set_character_flag = ck2test_ruler
current_heir = { set_character_flag = ck2test_ruler save_event_target_as = debt_war_h2 }
save_event_target_as = debt_war_h""")+"\n"+on("random_independent_ruler", """limit = {
	debt_war_free = yes
	is_within_diplo_range = %s
	NOT = { is_allied_with = %s }
	NOT = { has_non_aggression_pact_with = %s }
	NOT = { has_truce = %s }
	NOT = { reverse_has_truce = %s }
}
set_character_flag = ck2test_ruler
save_event_target_as = debt_war_e""".replace("%s", H))+"\n"+on(H, nxt(n+1))))
    EV.append(ev(n+1, "E refuses to repay H, who goes to war for it. ROOT = H.", "\n".join([
        lend("event_target:debt_war_h", E_),
        "gln_test_pick_a_effect = yes # gln.36: collect",
        on(E_, "gln_default_effect = yes"),
        "war = { target = %s casus_belli = gln_debt_collection }" % E_, nxt(n+2, 1)])))
    EV.append(ev(n+2, "A day later, S joins the war. Not every ruler asked does, so it asks up to five. ROOT = H.", on("while", """count = 5
limit = { NOT = { has_character_flag = debt_war_joined } }
random_independent_ruler = {
	limit = {
		debt_war_free = yes
		NOT = { has_character_flag = debt_war_asked }
		realm_levies = 800
		is_nomadic = no
		alc_levies_home_trigger = yes
		is_within_diplo_range = %h
		NOT = { is_allied_with = %e }
		NOT = { has_non_aggression_pact_with = %e }
		NOT = { has_truce = %e }
		NOT = { reverse_has_truce = %e }
	}
	set_character_flag = debt_war_asked
	save_event_target_as = debt_war_s
	join_attacker_wars = %h
	if = {
		limit = {
%b
		}
		set_character_flag = ck2test_ruler
		%h = { set_character_flag = debt_war_joined }
	}
}""".replace("%b", ind(beside(H), 3)).replace("%h", H).replace("%e", E_))+'\nlog = "debt_war: %s"\n' % NAMES+on(S, nxt(n+3))))

def contingent(n, doc, loan, pick, checks, days_later, more=""):
    EV.append(ev(n, doc, "\n".join(checks[0]+[loan, "current_heir = { set_character_flag = ck2test_ruler save_event_target_as = debt_war_s2 }",
        on(H, "save_event_target_as = alc_host\nalc_test_pick_b_effect = yes # alc.20: welcome, at their own lord's cost"),
        "save_event_target_as = alc_sender", "alc_test_pick_%s_effect = yes # alc.11: %s" % (pick, {"a": "our own banner", "b": "the ally's command"}[pick]),
        """set_character_flag = alc_sending
alc_find_war_effect = yes
alc_find_place_effect = yes
alc_find_way_effect = yes
set_variable = { which = alc_m25 value = 400 }
set_variable = { which = alc_share value = 25 }
alc_choose_share_effect = yes"""]+checks[1]+[nxt(n+1, days_later)])))
OVER = "\n".join(on(x, "debt_war_release_effect = yes") for x in (H, E_, S, H2, S2))
ARRIVE = "set_character_flag = alc_mustered\nset_variable = { which = alc_left value = 30 }\nalc_month_effect = yes"
JOINED = [chk("%s: a refused debt brings the war", at_war(H)), chk("%s: a third ruler joins it", beside(H))]
SENT = "has_character_flag = alc_month\ndebt_war_men_away = yes\npersistent_event_target:alc_host_ruler = { character = %s }\npersistent_event_target:alc_foe = { character = %s }\n" % (H, E_)

A, B = "S lends gold and men", "S owes gold and sends men"
start(10, A+".")
contingent(13, "S lends H 100 gold and sends 400 men under H's command. ROOT = S.", lend(S, H), "b",
    ([c.replace("%s", A) for c in JOINED], [chk(A+": one ally can lend another both", SENT+"is_variable_equal = { which = alc_kind value = 2 }\n"+owes(H, S))]), 2)
EV.append(ev(14, "Two days later: the men arrive. ROOT = S.", "\n".join([ARRIVE,
    chk(A+": the men serve the ruler who owes their lord", "has_character_flag = alc_month\nNOT = { has_character_flag = alc_marching }\n"+H+" = { has_character_flag = alc_hosting has_earmarked_regiments = alc_lent }\n"+owes(H, S)),
    "set_variable = { which = alc_spent value = 40 } # as if S had paid for them some months", nxt(15, 1)])))
EV.append(ev(15, "A day later: E pays H, which ends the war. ROOT = S.", "\n".join([on(H, "wealth = 500"), on(E_, "debt_war_zero_effect = yes\nwealth = 500\ngln_repay_effect = yes"), nxt(16, 3)])))
EV.append(ev(16, "Three days later. ROOT = S.", "\n".join([
    chk(A+": the debt paid ends the war over it", "NOT = { "+at_war(H)+" }\n"+E_+" = { NOT = { has_character_flag = gln_in_debt } NOT = { has_character_modifier = gln_defaulter } }"),
    'if = {\n\tlimit = { has_character_flag = alc_month }\n\tlog = "debt_war: the war is over, and the men wait for the monthly check"\n}\nelse = { log = "debt_war: the men went home with the war" }',
    nxt(17, 32)])))
EV.append(ev(17, "A month later, after the contingent's own monthly check at the latest. ROOT = S.", "\n".join([
    chk(A+": the men go home when the debt is paid", "NOT = { has_character_flag = alc_month }\nNOT = { debt_war_men_away = yes }\nis_variable_equal = { which = alc_result value = 2 }\n"+H+" = { NOT = { has_character_flag = alc_hosting } NOT = { has_earmarked_regiments = alc_lent } }", "result [This.alc_result.GetValue], "+NAMES),
    chk(A+": the ally gives back half of what the men cost", "check_variable = { which = alc_gold value = 20 }\nNOT = { check_variable = { which = alc_gold value = 24 } }", "[This.alc_gold.GetValue] gold, "+NAMES),
    chk(A+": that is no payment on the loan", owes(H, S), "[debt_war_h.gln_due.GetValue] owed, "+NAMES),
    on(H, "gln_forgive_effect = yes"), OVER])))

start(20, B+".")
contingent(23, "S borrows 100 gold from H and sends 400 men under its own banner. ROOT = S.", lend(H, S), "a",
    ([c.replace("%s", B) for c in JOINED], [chk(B+": a lender can have two borrowers, one of them its ally", SENT+"is_variable_equal = { which = alc_kind value = 1 }\n"+owes(S, H)+"\n"+owes(E_, H))]), 2)
EV.append(ev(24, "Two days later: the men arrive, and H has a day to live. ROOT = S.", "\n".join([ARRIVE,
    chk(B+": the men serve under their own banner", "has_character_flag = alc_month\nhas_earmarked_regiments = alc_own\n"+owes(S, H)),
    on(H, nxt(25, 1)), nxt(26, 4)])))
EV.append(ev(25, "H dies. ROOT = H.", "current_heir = { save_event_target_as = debt_war_h2 }\nlog = \"debt_war: [Root.GetBestName] ([Root.GetID]) dies; the heir is [debt_war_h2.GetBestName] ([debt_war_h2.GetID])\"\ndeath = { death_reason = death_natural }"))
HEIR = "heir [debt_war_h2.GetBestName] ([debt_war_h2.GetID]), "+NAMES
EV.append(ev(26, "Three days after H's death. ROOT = S.", "\n".join([
    on("persistent_event_target:gln_creditor", "save_event_target_as = debt_war_h2"),
    chk(B+": the lender's heir takes over both claims", "NOT = { character = %s }\n" % H2+owes(S, H2)+"\n"+owes(E_, H2), HEIR),
    chk(B+": the war over the debt goes on under the heir", at_war(H2), HEIR),
    "alc_month_effect = yes",
    chk(B+": the men stay with the heir", "has_character_flag = alc_month\nhas_earmarked_regiments = alc_own\npersistent_event_target:alc_host_ruler = { character = %s }" % H2, HEIR),
    on(H2, nxt(28, 4)), nxt(27, 1)])))
EV.append(ev(27, "S dies. ROOT = S.", "current_heir = {\n\tsave_event_target_as = debt_war_s2\n\tset_character_flag = debt_war_heir\n}\nlog = \"debt_war: [Root.GetBestName] ([Root.GetID]) dies; the heir is [debt_war_s2.GetBestName] ([debt_war_s2.GetID])\"\ndeath = { death_reason = death_natural }"))
HEIR2 = "heir [debt_war_s2.GetBestName] ([debt_war_s2.GetID]) of [debt_war_s.GetBestName] ([debt_war_s.GetID])"
EV.append(ev(28, "Three days after S's death. ROOT = H's heir, who then wins the war.", "\n".join([
    on("random_playable_ruler", "limit = { has_character_flag = debt_war_heir }\nsave_event_target_as = debt_war_s2"),
    chk(B+": the heir of borrower and sender owes the debt", owes(S2, "ROOT"), HEIR2),
    chk(B+": and the men go home", S2+" = {\n\tNOT = { has_character_flag = alc_month }\n\tNOT = { has_character_flag = alc_sending }\n\tNOT = { has_earmarked_regiments = alc_own }\n\tNOT = { debt_war_men_away = yes }\n}", HEIR2),
    on("any_war", "limit = {\n\tattacker = { character = ROOT }\n\tdefender = { character = %s }\n}\nend_war = success" % E_), nxt(29, 1)])))
EV.append(ev(29, "A day later. ROOT = H's heir.", "\n".join([
    chk(B+": the heir wins the war over the debt", "NOT = { any_current_enemy = { character = %s } }\n" % E_+E_+" = { NOT = { has_character_flag = gln_in_debt } NOT = { has_character_modifier = gln_defaulter } }", HEIR),
    chk(B+": which settles nothing else", owes(S2, "ROOT"), HEIR2),
    on(S2, "if = {\n\tlimit = { has_character_flag = gln_in_debt }\n\tgln_forgive_effect = yes\n}"), OVER])))
EV.append(ev(40, "Day 60: both cases have reported. ROOT = the starter.", 'debt_war_release_effect = yes\nlog = "CK2TEST done"'))
EV[0] = EV[0].replace("\t\tcharacter_event = { id = debt_war.20 days = 5 }\n", "\t\tcharacter_event = { id = debt_war.20 days = 5 }\n\t\tcharacter_event = { id = debt_war.40 days = 60 }\n")
EV[0] = EV[0].replace(".10 to .18", ".10 to .17").replace(".20 to .30", ".20 to .29")

def w(p, t):
    p = os.path.join(D, p); os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "w", encoding="cp1252", newline="\n").write(t)
w("events/debt_war_events.txt", "\n".join(EV))
w("mods.txt", "allied_contingents\ngold_loans\n")
w("common/on_actions/debt_war_on_actions.txt", """# Starts the joint test of Allied Contingents and Gold Loans (events/debt_war_events.txt).
on_startup = {
	events = {
		debt_war.1
	}
}
""")
w("common/scripted_effects/debt_war_effects.txt", """# debt_war_zero_effect: no gold and no debt (clear_wealth leaves a debt; docs/ck2-notes.md). Scope: a character.
debt_war_zero_effect = {
	export_to_variable = { which = debt_war_w value = wealth }
	multiply_variable = { which = debt_war_w value = -1 }
	wealth = debt_war_w
}

# debt_war_borrow_effect: signs for 100 gold, 125 back in five years, no pledge. Scope: the borrower;
# event_target:gln_lender and gln_borrower saved.
debt_war_borrow_effect = {
	set_variable = { which = gln_d_lent value = 100 }
	set_variable = { which = gln_d_years value = 5 }
	set_variable = { which = gln_d_rate value = 5 }
	gln_total_effect = yes
	gln_sign_effect = yes
}

# debt_war_release_effect: this ruler's case is over, so other tests may take it. Scope: a character.
debt_war_release_effect = {
	if = {
		limit = { is_alive = yes }
		clr_character_flag = ck2test_ruler
		gln_test_pick_none_effect = yes
		alc_test_pick_none_effect = yes
	}
}
""")
w("common/scripted_triggers/debt_war_triggers.txt", """# debt_war_free: an AI ruler at peace that no test has taken and no contract of either mod binds, with an
# heir of whom the same is true. In a church realm or a republic somebody else may get the title.
# Scope: a character.
debt_war_free = {
	ai = yes
	is_landed = yes
	war = no
	age = 16
	NOT = { age = 50 }
	is_theocracy = no
	is_republic = no
	is_tributary = no
	NOT = { controls_religion = yes }
	NOT = { has_character_flag = ck2test_ruler }
	gln_can_borrow = yes
	NOT = { has_character_modifier = gln_lending }
	NOT = { has_character_flag = alc_sending }
	NOT = { has_character_flag = alc_hosting }
	current_heir = {
		is_alive = yes
		NOT = { has_character_flag = ck2test_ruler }
		NOT = { has_character_flag = gln_in_debt }
		NOT = { has_character_flag = alc_sending }
	}
}

# debt_war_men_away: the ruler's levy is smaller for the men it sent
# (mods/allied_contingents/common/event_modifiers/alc_modifiers.txt). Scope: a character.
debt_war_men_away = {
	OR = {
%s
	}
}
""" % "\n".join("\t\thas_character_modifier = alc_men_away_%d" % i for i in range(1, 19)))
w("log_checks.txt", """# Checks on the all-mods run's game.log for the joint test debt_war (tools/harness.py report; format there).
count line dies; the heir is >= 2                     # the second case reached both deaths
count line gln: claim on >= 2                         # both claims passed to the lender's heir
""")
print(sum(e.count("CK2TEST pass") for e in EV), "checks")
