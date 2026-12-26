#!/usr/bin/env python3
"""Writes Gold Loans' in-game tests: the .txt files in events/ and common/ of tests/game/gold_loans/, but
for the on_actions and the menu tests (ui/). Usage: python3 tools/gen/gold_loans_tests.py [ROOT]

Edit the cases here, not the files it writes. ROOT is this repository unless given; tests/test_gen_tests.py
checks that the committed files are what this script writes."""
import sys
from pathlib import Path
R = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parents[2]) / "tests/game/gold_loans"
B = "event_target:gln_borrower"; L = "event_target:gln_lender"
names = []

def ind(s, n):
    return "\n".join(("\t" * n + l) if l.strip() else l for l in s.strip("\n").split("\n"))

def chk(name, cond, vals="[gln_borrower.GetBestName] ([gln_borrower.GetID]) and [gln_lender.GetBestName] ([gln_lender.GetID])"):
    assert name not in names, name
    names.append(name)
    return ('if = { limit = { %s } log = "CK2TEST pass %s" }\nelse = { log = "CK2TEST fail %s: %s" }'
            % (" ".join(cond.split()), name, name, vals))

def ev(i, doc, body, trigger=""):
    d = "\n".join("# " + l for l in doc.strip().split("\n"))
    t = ("\n\ttrigger = {\n%s\n\t}\n" % ind(trigger, 2)) if trigger else ""
    return "%s\ncharacter_event = {\n\tid = glntest.%d\n\thide_window = yes\n\tis_triggered_only = yes\n%s\n\timmediate = {\n%s\n\t}\n}\n" % (d, i, t, ind(body, 2))

def on_b(s): return "%s = {\n%s\n}" % (B, ind(s, 1))
def on_l(s): return "%s = {\n%s\n}" % (L, ind(s, 1))
def nxt(i, days, who=None):
    e = "character_event = { id = glntest.%d%s }" % (i, " days = %d" % days if days else "")
    return e if who is None else "%s = { %s }" % (who, e)
def flag(who, f): return "%s = { gln_test_pick_%s_effect = yes }" % (who, f)
def sign(pledge=0, months=None):
    s = "glntest_draft_effect = yes\n"
    if pledge: s += "set_variable = { which = gln_d_pledge value = %d }\n" % pledge
    s += "gln_sign_effect = yes"
    if months: s += "\nset_variable = { which = gln_months value = %d }" % months
    return s
PICK_COUNTY = "random_demesne_province = { limit = { gln_pledgeable_province = yes } save_event_target_as = gln_county }"
HELD_BY_LENDER = "event_target:gln_county = { county = { holder_scope = { OR = { character = %s is_liege_or_above = ROOT } } } }"
NODEBT = "NOT = { has_character_flag = gln_in_debt } NOT = { has_character_modifier = gln_debtor } NOT = { check_variable = { which = gln_due value = 1 } }"
# around an offer or a request: AI rulers answer it before the next line of the event runs
NOTE = "glntest_note_gold_effect = yes"
MOVED = "glntest_compare_gold_effect = yes"
STILL = "%s = { NOT = { has_character_flag = glntest_gold_moved } } %s = { NOT = { has_character_flag = glntest_gold_moved } }" % (B, L)
AT_WAR = "any_current_enemy = { character = event_target:gln_borrower }"
def endwar(how):
    return "any_war = {\n\tlimit = { attacker = { character = event_target:gln_lender } defender = { character = event_target:gln_borrower } }\n\tend_war = %s\n}" % how

E = []
cases = []  # (day, event)
OVER = "glntest_over_effect = yes"  # last line of a case's last event: frees its rulers

E.append("""namespace = glntest

# In-game tests for gold_loans, run by tools/campaign.sh through tools/harness.py
# (docs/test-pipeline.md, "Writing testable mods"). The run loads a 1067 save in observe mode, so every
# ruler is AI. glntest.1 starts one case after another over five weeks. Each case picks rulers no other
# case has (common/scripted_effects/glntest_effects.txt), saved as gln_lender and gln_borrower like the
# mod's own events do, so the mod's effects run on them as in play. The tests steer the answers with the
# mod's hooks (gln_test_pick_a_effect to _d: the first to fourth option).
#   glntest.10 to .29    each step of a loan, called and checked at once
#   glntest.30 to .49    the day the debt is due: every answer, through the mod's own events
#   glntest.50 to .69    war for the debt, and every way it ends
#   glntest.70 to .89    deaths (and .155 to .160, in church realms)
#   glntest.100 to .129  settling the terms, page by page, and an AI ruler's request
#   glntest.130 to .139  how the AI scores an offer or a request; the lender's ledger; a loan left for the save
# Constructs: export_to_variable value = wealth, piety and prestige (vanilla/events/jd_chinese_diplomacy_events.txt),
# war and unsafe_war with casus_belli
# (vanilla/events/religious_events.txt, vanilla/events/adventures_the_old_gods.txt), any_war with end_war
# (vanilla/events/rip_flavor_events.txt), death with death_reason (vanilla/events), add_artifact
# (vanilla/events/oldgods_various_events.txt), grant_title (vanilla/events/ze_ambition_events.txt).
""")

# ---- 10-29 unit
cases.append((1, 10))
E.append(ev(10, "One loan after another between a Christian lender and a borrower.", """
random_playable_ruler = {
	limit = { glntest_free_ruler = yes religion_group = christian }
	set_character_flag = ck2test_ruler
	save_event_target_as = gln_lender
}
glntest_borrower_effect = yes
random_playable_ruler = {
	limit = { glntest_free_ruler = yes }
	set_character_flag = ck2test_ruler
	save_event_target_as = glntest_second
}
""" + nxt(11, 0, L)))
E.append(ev(11, "The steps, checked at once. ROOT = the lender.", "\n".join([
"glntest_zero_effect = yes\nwealth = 1000\nexport_to_variable = { which = glntest_p value = piety }",
on_b("glntest_zero_effect = yes"),
chk("a count with land and no loan can borrow", B+" = { gln_can_borrow = yes }"),
chk("a ruler with 1000 gold can lend", "gln_can_lend = yes"),
on_b(sign()),
chk("the borrower gets the gold", B+" = { wealth = 100 NOT = { wealth = 101 } }"),
chk("the lender pays it", "wealth = 900 NOT = { wealth = 901 }"),
"export_to_variable = { which = glntest_q value = piety }\nsubtract_variable = { which = glntest_p which = glntest_q }",
chk("25 gold of interest costs a Christian lender 5 piety", "check_variable = { which = glntest_p value = 4.9 } NOT = { check_variable = { which = glntest_p value = 5.1 } }", "[This.glntest_p.GetValue] lost"),
chk("100 gold for five years at 5 a year is 125 to repay in 60 months", B+" = { is_variable_equal = { which = gln_due value = 125 } is_variable_equal = { which = gln_months value = 60 } is_variable_equal = { which = gln_lent value = 100 } }", "[gln_borrower.gln_due.GetValue] in [gln_borrower.gln_months.GetValue]"),
chk("both rulers show the loan", "has_character_modifier = gln_lending "+B+" = { has_character_modifier = gln_debtor }"),
chk("the borrower owes the lender", B+" = { gln_owes_root = yes }"),
chk("the borrower thinks better of the lender", B+" = { has_opinion_modifier = { who = ROOT modifier = gln_opinion_lent_gold } }"),
chk("a borrower can't take a second loan", B+" = { NOT = { gln_can_borrow = yes } }"),
chk("a debt that isn't refused is no reason for war", B+" = { NOT = { gln_defaulted_on_root = yes } }"),
chk("a borrower with 100 gold can't repay 125", B+" = { NOT = { gln_can_repay = yes } }"),
on_b("gln_grant_time_effect = yes"),
chk("more time adds a tenth, rounded down, and two years", B+" = { is_variable_equal = { which = gln_due value = 137 } is_variable_equal = { which = gln_months value = 24 } }", "[gln_borrower.gln_due.GetValue] in [gln_borrower.gln_months.GetValue]"),
"# a second borrower of the same lender\nevent_target:gln_borrower = { save_event_target_as = glntest_first }\nevent_target:glntest_second = {\n\tsave_event_target_as = gln_borrower\n\tglntest_zero_effect = yes\n"+ind(sign(),1)+"\n}\nevent_target:glntest_first = { save_event_target_as = gln_borrower }",
on_b("wealth = 200\ngln_repay_effect = yes"),
chk("repaying moves the whole sum", "wealth = 937 NOT = { wealth = 938 } "+B+" = { wealth = 163 NOT = { wealth = 164 } }"),
chk("repaying ends the loan", B+" = { "+NODEBT+" NOT = { gln_owes_root = yes } }"),
chk("the lender thinks better of a borrower who repaid", "has_opinion_modifier = { who = event_target:gln_borrower modifier = gln_opinion_kept_word }"),
chk("a lender with another loan out still shows it", "has_character_modifier = gln_lending"),
"event_target:glntest_second = {\n\twealth = 100\n\tgln_repay_effect = yes\n}\nevent_target:glntest_first = { save_event_target_as = gln_borrower }",
chk("the last loan repaid clears the lender", "NOT = { has_character_modifier = gln_lending }"),
"# without interest, then forgiven\nglntest_zero_effect = yes\nwealth = 1000\nexport_to_variable = { which = glntest_p value = piety }",
on_b("glntest_zero_effect = yes\nglntest_draft_effect = yes\nset_variable = { which = gln_d_rate value = 0 }\nset_variable = { which = gln_d_interest value = 0 }\nset_variable = { which = gln_d_due value = 100 }\ngln_sign_effect = yes"),
"export_to_variable = { which = glntest_q value = piety }\nsubtract_variable = { which = glntest_p which = glntest_q }",
chk("a loan without interest costs no piety", "NOT = { check_variable = { which = glntest_p value = 0.1 } } check_variable = { which = glntest_p value = -0.1 }", "[This.glntest_p.GetValue] lost"),
on_b("gln_forgive_effect = yes"),
chk("a debt forgiven is over and no gold moves", "wealth = 900 NOT = { wealth = 901 } "+B+" = { "+NODEBT+" }"),
chk("the borrower remembers a debt forgiven", B+" = { has_opinion_modifier = { who = ROOT modifier = gln_opinion_forgave_debt } }"),
"# refused, then a war won without a pledge",
on_b("glntest_zero_effect = yes\nexport_to_variable = { which = glntest_p value = prestige }\n"+sign()+"\ngln_default_effect = yes\nexport_to_variable = { which = glntest_q value = prestige }\nsubtract_variable = { which = glntest_p which = glntest_q }"),
chk("refusing to repay costs 100 prestige", B+" = { check_variable = { which = glntest_p value = 99 } NOT = { check_variable = { which = glntest_p value = 101 } } }", "[gln_borrower.glntest_p.GetValue] lost"),
chk("refusing to repay breaks a promise", B+" = { has_character_modifier = gln_defaulter } has_opinion_modifier = { who = event_target:gln_borrower modifier = gln_opinion_unpaid_debt }"),
chk("a refused debt is a reason for war", B+" = { gln_defaulted_on_root = yes }"),
"glntest_zero_effect = yes",
on_b("glntest_zero_effect = yes\ngln_war_won_effect = yes"),
chk("a war won without a pledge brings the debt and a quarter", "wealth = 156 NOT = { wealth = 157 } "+B+" = { NOT = { wealth = -156 } wealth = -157 }"),
chk("a war won ends the debt and mends the promise", B+" = { "+NODEBT+" NOT = { has_character_modifier = gln_defaulter } }"),
"# refused, then a war lost\nglntest_zero_effect = yes\nwealth = 1000",
flag(L, "a")+"\n# a probe, not a check: does clear_wealth lift a debt?\n"+on_b("wealth = -50\nclear_wealth = yes\nif = { limit = { wealth = 0 } log = \"glntest: probe: clear_wealth lifts a debt: yes\" }\nelse = { log = \"glntest: probe: clear_wealth lifts a debt: no\" }"),
on_b("glntest_zero_effect = yes\n"+sign()+"\ngln_default_effect = yes\ngln_war_lost_effect = yes"),
chk("a war lost strikes the debt out and moves no gold", "wealth = 900 NOT = { wealth = 901 } "+B+" = { wealth = 100 "+NODEBT+" NOT = { gln_defaulted_on_root = yes } }"),
"event_target:glntest_second = { glntest_release_effect = yes }", OVER,
])))

cases.append((1, 24))
def seen(who, whom, mod, text): return who+" = {\n\tif = {\n\t\tlimit = { has_opinion_modifier = { who = "+whom+" modifier = "+mod+" } }\n\t\tlog = \"glntest: probe: "+text+": still there\"\n\t}\n\telse = { log = \"glntest: probe: "+text+": gone\" }\n}"
LT="event_target:gln_lender"
E.append(ev(24, "Probes, not checks: when does remove_opinion take an opinion away?", "\n".join(["glntest_pair_effect = yes",
 on_b("opinion = { who = "+LT+" modifier = glntest_friendly years = 1 }\nremove_opinion = { who = "+LT+" modifier = glntest_friendly }\nopinion = { who = "+LT+" modifier = glntest_hostile years = 1 }"),
 on_l("opinion = { who = "+B+" modifier = glntest_friendly years = 1 }\nopinion = { who = "+B+" modifier = glntest_friendly years = 1 }"),
 nxt(25, 1, L)])))
E.append(ev(25, "A day later. ROOT = the lender.", "\n".join([seen(B, "ROOT", "glntest_friendly", "opinion given and taken in one event, a day later"),
 on_b("remove_opinion = { who = "+LT+" modifier = glntest_hostile }"), "remove_opinion = { who = "+B+" modifier = glntest_friendly }",
 seen(B, "ROOT", "glntest_hostile", "opinion of yesterday, taken in this event"), nxt(26, 1)])))
E.append(ev(26, "Another day later.", "\n".join([seen(B, "ROOT", "glntest_hostile", "opinion of the day before yesterday, taken yesterday"),
 seen(LT, B, "glntest_friendly", "opinion given twice, taken once"), OVER])))

cases.append((2, 12))
E.append(ev(12, "A county pledged, then given up.", "glntest_land_pair_effect = yes\n"+nxt(13, 0, L)))
E.append(ev(13, "ROOT = the lender.", "\n".join([
"wealth = 500",
chk("an independent ruler with three counties can pledge one", B+" = { gln_can_pledge_county = yes }"),
on_b(PICK_COUNTY+"\n"+sign(1)),
chk("a pledged county is marked", "event_target:gln_county = { has_province_modifier = gln_pledged_land NOT = { gln_pledgeable_province = yes } }"),
chk("a borrower who still holds the county can give it up", B+" = { gln_pledge_in_hand = yes gln_pledge_in_reach = yes }"),
on_b("gln_hand_over_effect = yes"),
nxt(14, 1)])))
E.append(ev(14, "A day later.", "\n".join([
chk("a county given up belongs to the lender", HELD_BY_LENDER % "ROOT", "[gln_county.GetName] of [gln_borrower.GetBestName], lent by [gln_lender.GetBestName]"),
chk("the baronies come with the county", "event_target:gln_county = { county = { NOT = { any_de_jure_vassal_title = { has_holder = yes holder_scope = { OR = { character = event_target:gln_borrower is_liege_or_above = event_target:gln_borrower } } } } } }", "[gln_county.GetName] of [gln_borrower.GetBestName]"),
chk("a county given up settles the debt", B+" = { "+NODEBT+" } event_target:gln_county = { NOT = { has_province_modifier = gln_pledged_land } }"),
OVER])))

cases.append((3, 15))
E.append(ev(15, "A pledged county given to a vassal: out of hand, still in reach of a war.", """
random_independent_ruler = {
	limit = { glntest_free_ruler = yes num_of_count_titles = 3 gln_test_has_count_vassal = yes }
	set_character_flag = ck2test_ruler
	save_event_target_as = gln_borrower
	random_vassal = {
		limit = { tier = COUNT is_theocracy = no is_merchant_republic = no prisoner = no }
		save_event_target_as = glntest_vassal
	}
}
glntest_lender_effect = yes
""".replace("gln_test_has_count_vassal = yes", "any_vassal = { tier = COUNT is_theocracy = no is_merchant_republic = no prisoner = no }") + nxt(16, 0, L)))
E.append(ev(16, "ROOT = the lender.", "\n".join([
"wealth = 500",
on_b(PICK_COUNTY+"\n"+sign(1)),
"event_target:gln_county = { county = { grant_title = event_target:glntest_vassal } }",
nxt(17, 1)])))
E.append(ev(17, "A day later.", "\n".join([
chk("a county given to a vassal can't be given up any more", B+" = { NOT = { gln_pledge_in_hand = yes } }", "[gln_county.GetName] of [gln_borrower.GetBestName], given to [glntest_vassal.GetBestName]"),
chk("a war can still take it", B+" = { gln_pledge_in_reach = yes }", "[gln_county.GetName] of [gln_borrower.GetBestName], given to [glntest_vassal.GetBestName]"),
on_b("gln_default_effect = yes\ngln_war_won_effect = yes"),
nxt(18, 1)])))
E.append(ev(18, "A day later.", "# An AI lender may have granted it to a vassal of its own by now, here and in the other checks that a\n# county went to the lender [Inference: it did in runs 51727879477 and 51735952841].\nevent_target:gln_county = { county = { holder_scope = { save_event_target_as = glntest_holder } } }\n"+chk("a war won takes the pledged county from the vassal", "event_target:glntest_holder = { OR = { character = ROOT is_liege_or_above = ROOT } }", "[gln_county.GetName] of [gln_borrower.GetBestName], given to [glntest_vassal.GetBestName], is held by [glntest_holder.GetBestName] ([glntest_holder.GetID])")+"\n"+OVER))

cases.append((4, 19))
E.append(ev(19, "An artifact pledged, then given up.", "glntest_pair_effect = yes\n"+nxt(20, 0, L)))
E.append(ev(20, "ROOT = the lender.", "\n".join([
"wealth = 500",
on_b("add_artifact = loot_axe\nrandom_artifact = {\n\tlimit = { gln_pledgeable_treasure = yes }\n\tset_artifact_flag = glntest_axe\n\tsave_event_target_as = gln_treasure\n}"),
chk("a borrower can pledge a fine artifact", B+" = { any_artifact = { gln_pledgeable_treasure = yes } }"),
on_b(sign(2)),
chk("a pledged artifact is marked, and in hand", B+" = { any_artifact = { has_artifact_flag = gln_pledged } gln_pledge_in_hand = yes }"),
on_b("gln_hand_over_effect = yes"),
nxt(21, 1)])))
E.append(ev(21, "A day later.", chk("an artifact given up belongs to the lender and settles the debt", "any_artifact = { has_artifact_flag = glntest_axe NOT = { has_artifact_flag = gln_pledged } } "+B+" = { "+NODEBT+" }")+"\n"+OVER))

cases.append((5, 22))
E.append(ev(22, "The monthly count: an early repayment, a reminder, a borrower without land.", "glntest_pair_effect = yes\n"+nxt(23, 0, L)))
E.append(ev(23, "ROOT = the lender.", "\n".join([
"wealth = 500",
on_b(sign()+"\nglntest_zero_effect = yes\nwealth = 200\ngln_tick_effect = yes"),
chk("a month passes and a rich borrower keeps its loan", B+" = { has_character_flag = gln_in_debt is_variable_equal = { which = gln_months value = 59 } }", "[gln_borrower.gln_months.GetValue] months left"),
on_b("set_variable = { which = gln_months value = 13 }\ngln_tick_effect = yes"),
chk("an AI borrower with gold to spare repays in the last year", B+" = { "+NODEBT+" }", "[gln_borrower.gln_months.GetValue] months left"),
on_b(sign(0, 4)+"\nglntest_zero_effect = yes\ngln_tick_effect = yes"),
chk("three months before the day the loan runs on", B+" = { has_character_flag = gln_in_debt NOT = { has_character_flag = gln_called } is_variable_equal = { which = gln_months value = 3 } }", "[gln_borrower.gln_months.GetValue] months left"),
on_b("wealth = 200\ngln_repay_effect = yes\nglntest_release_effect = yes"),
"random_courtier = {\n\tlimit = { is_landed = no is_adult = yes }\n\tsave_event_target_as = gln_borrower\n}",
on_b(sign()+"\ngln_tick_effect = yes"),
chk("the debt of a ruler without land lapses", B+" = { "+NODEBT+" } NOT = { has_character_modifier = gln_lending }"),
OVER])))

# ---- 30-49 due
def due(i, day, doc, bflag, lflag, wealth, checks, pledge=0, days=10, over=True):
    cases.append((day, i))
    pair = "glntest_land_pair_effect" if pledge == 1 else "glntest_pair_effect"
    pre = PICK_COUNTY+"\n" if pledge == 1 else ""
    E.append(ev(i, doc, "\n".join([pair+" = yes", flag(B, bflag), flag(L, lflag),
        on_l("wealth = 500"),
        on_b(pre+sign(pledge, 1)+"\nglntest_zero_effect = yes"+("\nwealth = %d" % wealth if wealth else "")+"\ngln_tick_effect = yes"),
        nxt(i+1, days, L)])))
    E.append(ev(i+1, "%d days later. ROOT = the lender." % days, "\n".join(checks+([OVER] if over else []))))
due(30, 6, "The day comes: the borrower pays.", "a", "a", 150, [
 chk("on the day a borrower can pay", B+" = { "+NODEBT+" } has_opinion_modifier = { who = event_target:gln_borrower modifier = gln_opinion_kept_word }")])
due(32, 7, "The day comes: the borrower gives up its county.", "b", "a", 0, [
 chk("on the day a borrower can give up the pledge", B+" = { "+NODEBT+" } "+HELD_BY_LENDER % "ROOT", "[gln_county.GetName] of [gln_borrower.GetBestName]")], pledge=1)
due(34, 8, "The day comes: more time is asked for and given.", "c", "a", 0, [
 chk("on the day a lender can give two more years", B+" = { has_character_flag = gln_in_debt is_variable_equal = { which = gln_due value = 137 } check_variable = { which = gln_months value = 23 } NOT = { has_character_flag = gln_called } }", "[gln_borrower.gln_due.GetValue] in [gln_borrower.gln_months.GetValue]"),
 on_b("gln_forgive_effect = yes")])
due(36, 9, "The day comes: more time is refused; the borrower breaks its word, and then gets more time after all.", "c", "b", 0, [
 chk("a lender who is refused can still give two more years", B+" = { has_character_flag = gln_in_debt NOT = { has_character_flag = gln_defaulted } is_variable_equal = { which = gln_due value = 137 } }", "[gln_borrower.gln_due.GetValue] in [gln_borrower.gln_months.GetValue]"),
 chk("the broken promise stays until the debt is paid", B+" = { has_character_modifier = gln_defaulter }"),
 on_b("wealth = 200\ngln_repay_effect = yes"),
 chk("paying mends the broken promise", B+" = { NOT = { has_character_modifier = gln_defaulter } }")], days=14)
due(38, 10, "The day comes: more time is asked for, and the debt forgiven.", "c", "c", 0, [
 chk("on the day a lender can forgive the debt", B+" = { "+NODEBT+" has_opinion_modifier = { who = ROOT modifier = gln_opinion_forgave_debt } }")])
due(40, 11, "The day comes: the borrower refuses, and the lender forgives.", "d", "c", 0, [
 chk("a lender who is refused can forgive", B+" = { "+NODEBT+" NOT = { gln_defaulted_on_root = yes } }"),
 chk("a lender who forgives a refused debt is no longer angry", "NOT = { has_opinion_modifier = { who = event_target:gln_borrower modifier = gln_opinion_unpaid_debt } }")])
due(42, 12, "The day comes: the borrower refuses, and the lender means to collect.", "d", "a", 0, [
 chk("a refused debt stands until it is collected", B+" = { gln_defaulted_on_root = yes }"),
 on_b("gln_forgive_effect = yes"), nxt(44, 1)], over=False)
E.append(ev(44, "A day later: what the loan did to their opinions ended with it.", "\n".join([
 chk("the borrower's good opinion of the lender ends with the loan", B+" = { NOT = { has_opinion_modifier = { who = ROOT modifier = gln_opinion_lent_gold } } }"),
 chk("the lender's anger ends with the debt", "NOT = { has_opinion_modifier = { who = event_target:gln_borrower modifier = gln_opinion_unpaid_debt } }"), OVER])))

# ---- 50-69 war
def war(i, day, doc, steps, pledge=0, default=True, effect="war"):
    cases.append((day, i))
    E.append(ev(i, doc, "\n".join(["glntest_war_pair_effect = yes", nxt(i+1, 0, L)])))
    body = ["wealth = 500", "gln_test_pick_a_effect = yes",
            on_b((PICK_COUNTY+"\n" if pledge else "")+sign(pledge)+("\ngln_default_effect = yes" if default else "")),
            (effect+" = { target = event_target:gln_borrower casus_belli = gln_debt_collection }") if effect else "# no war yet",
            'log = "glntest: war case: [gln_lender.GetBestName] ([gln_lender.GetID]) on [gln_borrower.GetBestName] ([gln_borrower.GetID])"',
            nxt(i+2, 2)]
    E.append(ev(i+1, "ROOT = the lender.", "\n".join(body)))
    for k, (d, s) in enumerate(steps):
        t = "\n".join(s)
        t += "\n" + (nxt(i+3+k, d) if k + 1 < len(steps) else OVER)
        E.append(ev(i+2+k, "Later. ROOT = the lender.", t))
war(50, 13, "No war while the debt isn't refused.", [(0, [
  chk("no war can be declared before the borrower refuses", "NOT = { can_use_cb = { target = event_target:gln_borrower casus_belli = gln_debt_collection } }"),
  on_b("gln_default_effect = yes"),
  chk("a war can be declared once the borrower refuses", "can_use_cb = { target = event_target:gln_borrower casus_belli = gln_debt_collection }"),
  on_b("gln_forgive_effect = yes")])], default=False, effect=None)
war(53, 14, "A war won, without a pledge.", [
  (3, [chk("a lender can go to war for a refused debt", AT_WAR), "glntest_zero_effect = yes", endwar("success"),
       "export_to_variable = { which = glntest_p value = wealth }", chk("the war won brings the debt and a quarter at once", "wealth = 156", "[This.glntest_p.GetValue]")]),
  (0, [chk("a war won is over, and so is the debt", "NOT = { %s } %s = { %s }" % (AT_WAR, B, NODEBT))])])
war(57, 15, "A war won, for a pledged county.", [
  (3, [chk("a lender can go to war for a pledge", AT_WAR), endwar("success")]),
  (0, [chk("a war won takes the pledged county", HELD_BY_LENDER % "ROOT", "[gln_county.GetName] of [gln_borrower.GetBestName]")])], pledge=1)
war(61, 16, "A white peace.", [
  (3, [endwar("whitepeace")]),
  (0, [chk("a white peace leaves the debt standing", "NOT = { %s } %s = { gln_defaulted_on_root = yes }" % (AT_WAR, B)), on_b("gln_forgive_effect = yes")])])
war(65, 17, "A war lost.", [
  (3, [endwar("reverse_demand")]),
  (0, [chk("a war lost strikes the debt out", "NOT = { %s } %s = { %s }" % (AT_WAR, B, NODEBT))])])
war(140, 18, "The borrower pays during the war.", [
  (10, [chk("the war over a debt runs until it is paid", AT_WAR), on_b("wealth = 300\ngln_repay_effect = yes")]),
  (0, [chk("paying during the war ends it", "NOT = { %s }" % AT_WAR)])])
war(145, 19, "The borrower dies during the war; its heir owes the debt, and the war can still be won.", [
  (10, [on_b("current_heir = { save_event_target_as = glntest_heir }\ndeath = { death_reason = death_accident_drowning }")]),
  (3, ["event_target:glntest_heir = { save_event_target_as = gln_borrower }",
       chk("the heir of a borrower who refused owes the refused debt", B+" = { gln_defaulted_on_root = yes }"),
       chk("the war over a debt goes on against the heir", AT_WAR), endwar("success")]),
  (0, [chk("the war against the heir can be won", "NOT = { %s } %s = { %s }" % (AT_WAR, B, NODEBT))])])

# ---- 70-89 deaths
cases.append((20, 70))
E.append(ev(70, "A borrower with a pledged county dies.", "glntest_land_pair_effect = yes\n"+nxt(71, 0, L)))
E.append(ev(71, "ROOT = the lender.", "\n".join(["wealth = 500", on_b(PICK_COUNTY+"\n"+sign(1)+"\ncurrent_heir = { save_event_target_as = glntest_heir glntest_zero_effect = yes }\ndeath = { death_reason = death_accident_drowning }"), nxt(72, 3)])))
E.append(ev(72, "Three days later.", "\n".join([
 "event_target:glntest_heir = { save_event_target_as = gln_borrower }",
 chk("the borrower's heir takes over the debt", B+" = { gln_owes_root = yes is_variable_equal = { which = gln_due value = 125 } has_character_modifier = gln_debtor }", "heir [gln_borrower.GetBestName] ([gln_borrower.GetID]) owes [gln_borrower.gln_due.GetValue]"),
 chk("the borrower's heir takes over the pledge", B+" = { has_character_flag = gln_county_pledge persistent_event_target:gln_pledged_county = { has_province_modifier = gln_pledged_land } }", "[gln_county.GetName], heir [gln_borrower.GetBestName]"),
 nxt(73, 32)])))
E.append(ev(73, "A month later.", "\n".join([
 chk("the months run on for the heir", B+" = { is_variable_equal = { which = gln_months value = 59 } }", "[gln_borrower.gln_months.GetValue] months left for [gln_borrower.GetBestName] ([gln_borrower.GetID])"),
 on_b("if = {\n\tlimit = { has_character_flag = gln_in_debt }\n\tgln_forgive_effect = yes\n}"), OVER])))
cases.append((21, 74))
E.append(ev(74, "A lender dies.", "glntest_pair_effect = yes\n"+nxt(75, 0, B)))
E.append(ev(75, "ROOT = the borrower.", "\n".join([on_l("wealth = 500"), sign(), on_l("current_heir = { save_event_target_as = glntest_heir }\ndeath = { death_reason = death_accident_drowning }"), nxt(76, 3)])))
E.append(ev(76, "Three days later.", "\n".join([
 "event_target:glntest_heir = { save_event_target_as = gln_lender }",
 chk("the lender's heir takes over the claim", "persistent_event_target:gln_creditor = { character = event_target:gln_lender } event_target:gln_lender = { has_character_modifier = gln_lending }"),
 chk("the borrower thinks better of the lender's heir", "has_opinion_modifier = { who = event_target:gln_lender modifier = gln_opinion_lent_gold }"),
 on_l("glntest_zero_effect = yes"), "wealth = 200\ngln_repay_effect = yes",
 chk("the lender's heir is repaid", "event_target:gln_lender = { wealth = 125 NOT = { wealth = 126 } } "+NODEBT), OVER])))
cases.append((22, 77))
E.append(ev(77, "A borrower dies whose heir has a loan already: the dead ruler's treasury pays.", "glntest_pair_effect = yes\n"+nxt(78, 0, L)))
E.append(ev(78, "ROOT = the lender.", "\n".join(["wealth = 500",
 on_b("current_heir = { save_event_target_as = glntest_heir }"),
 "event_target:gln_borrower = { save_event_target_as = glntest_first }\nevent_target:glntest_heir = {\n\tsave_event_target_as = gln_borrower\n\tglntest_draft_effect = yes\n\tset_variable = { which = gln_d_due value = 111 }\n\tgln_sign_effect = yes\n}\nevent_target:glntest_first = { save_event_target_as = gln_borrower }",
 on_b(sign()), "glntest_zero_effect = yes",
 on_b("glntest_zero_effect = yes\nwealth = 200\ndeath = { death_reason = death_accident_drowning }"), nxt(79, 1)])))
E.append(ev(79, "A day later.", "\n".join([
 "event_target:glntest_heir = { save_event_target_as = gln_borrower }",
 chk("an heir with a loan keeps only its own", B+" = { is_variable_equal = { which = gln_due value = 111 } gln_owes_root = yes }", "heir [gln_borrower.GetBestName] ([gln_borrower.GetID]) owes [gln_borrower.gln_due.GetValue]"),
 chk("the dead ruler's treasury paid the lender", "wealth = 100"),
 on_b("gln_forgive_effect = yes"), OVER])))
cases.append((23, 80))
E.append(ev(80, "A borrower dies whose heir is the lender: the debt ends.", "glntest_borrower_effect = yes\n"+on_b("current_heir = { save_event_target_as = gln_lender }")+"\n"+on_b(sign()+"\ndeath = { death_reason = death_accident_drowning }")+"\n"+nxt(81, 3, L)))
E.append(ev(81, "Three days later. ROOT = the heir and lender.", chk("a debt to one's own heir ends with the borrower", NODEBT+" NOT = { has_character_modifier = gln_lending }")+"\n"+OVER))
cases.append((24, 82))
E.append(ev(82, "A lender dies whose heir is the borrower: the debt ends. The heir gets a county first, since only\nrulers with land are looked for.", """
random_independent_ruler = {
	limit = { glntest_free_ruler = yes num_of_count_titles = 3 current_heir = { is_alive = yes is_landed = no NOT = { has_character_flag = ck2test_ruler } } }
	set_character_flag = ck2test_ruler
	save_event_target_as = gln_lender
	current_heir = { set_character_flag = ck2test_ruler save_event_target_as = gln_borrower }
	random_demesne_province = {
		limit = { is_capital = no }
		county = { grant_title = event_target:gln_borrower }
	}
}
""" + nxt(83, 2, B)))
E.append(ev(83, "ROOT = the borrower and heir. Another may be the heir by now (run 51820509372): then the case starts again.",
 "if = {\n\tlimit = { %s = { current_heir = { character = ROOT } } }\n" % L
 + ind("\n".join([on_l("wealth = 500"), sign(), on_l("death = { death_reason = death_accident_drowning }"), nxt(84, 3)]), 1)
 + '\n}\nelse = {\n\tlog = "glntest: [Root.GetBestName] ([Root.GetID]) is no longer the heir of [gln_lender.GetBestName] ([gln_lender.GetID]): again with others"\n\t'
 + OVER + "\n\t" + nxt(82, 1) + "\n}"))
E.append(ev(84, "Three days later.", chk("a borrower who inherits from the lender owes nothing", NODEBT+" NOT = { has_character_modifier = gln_lending }", "[Root.GetBestName] ([Root.GetID])")+"\n"+OVER))

# ---- 100-129 terms
def offer(i, day, doc, f, pair, prep, checks):
    cases.append((day, i))
    E.append(ev(i, doc, "\n".join([pair+" = yes", flag(L, f), flag(B, "a"), on_l("glntest_zero_effect = yes\nwealth = 1000"), prep, on_l("gln_start_offer_effect = yes"), nxt(i+1, 14, L)]).replace("\n\n", "\n")))
    E.append(ev(i+1, "Two weeks later. ROOT = the lender.", "\n".join(checks+[OVER])))
VAL = "[gln_borrower.gln_due.GetValue] in [gln_borrower.gln_months.GetValue] months, owed by [gln_borrower.GetBestName] ([gln_borrower.GetID]) to [gln_lender.GetBestName] ([gln_lender.GetID])"
def signed(lent, due_, months, extra=""):
    return "%s = { gln_owes_root = yes is_variable_equal = { which = gln_lent value = %d } is_variable_equal = { which = gln_due value = %d } check_variable = { which = gln_months value = %d } NOT = { check_variable = { which = gln_months value = %d } } %s }" % (B, lent, due_, months-1, months+1, extra)
offer(100, 25, "An offer, first option on every page: 40 gold, two years, no interest, no pledge.", "a", "glntest_pair_effect", "", [
 chk("an offer without interest or pledge is signed as chosen", signed(40, 40, 24), VAL), on_b("gln_forgive_effect = yes")])
offer(102, 26, "An offer, second option on every page: 100 gold, five years, 5 a year, a county.", "b", "glntest_land_pair_effect", "", [
 chk("an offer against a county is signed as chosen", signed(100, 125, 60, "has_character_flag = gln_county_pledge gln_pledge_in_hand = yes"), VAL), on_b("gln_forgive_effect = yes")])
offer(104, 27, "An offer, third option on every page: 200 gold, ten years, 10 a year, an artifact.", "c", "glntest_pair_effect", on_b("add_artifact = loot_axe"), [
 chk("an offer against an artifact is signed as chosen", signed(200, 400, 120, "has_character_flag = gln_treasure_pledge gln_pledge_in_hand = yes"), VAL), on_b("gln_forgive_effect = yes")])
# the remaining pages
cases.append((28, 106))
steps = [("a", 2), ("b", 2), ("c", 2), ("d", 2), ("d", 3), ("d", 4), ("d", 5), ("a", 6), ("c", 6), ("d", 6), ("d", 1), ("e", 1)]
LAST = "add_trait = immortal"  # pattern: vanilla/events/rip_eternal_life_events.txt
E.append(ev(106, "The pages the offers above skip, on one pair, whose borrower refuses every offer. Each step opens a page\nwith the option it takes. If no ruler with counties enough is free, as in campaign run 51771453274, the case tries\nagain ten days later. The pair can't die for its three months: in the same run the lender's numbers were gone\nhalfway [Inference: he had died].", "\n".join([
 "glntest_big_land_pair_effect = yes",
 "if = {\n\tlimit = { %s = { is_alive = yes } %s = { is_alive = yes } }\n%s\n}" % (B, L, ind("\n".join([on_b(LAST), on_l(LAST), flag(B, "b"), nxt(107, 0, L)]), 1)),
 "else = {\n\tlog = \"glntest: nobody with four counties is free; another try in ten days\"\n\t"+nxt(106, 10)+"\n}"])))
draft = "set_variable = { which = gln_d_lent value = 100 }\nset_variable = { which = gln_d_years value = 5 }\nset_variable = { which = gln_d_rate value = 5 }\ngln_price_effect = yes\ngln_weigh_terms_effect = yes"
for k, (f, page) in enumerate(steps):
    body = ["event_target:gln_borrower = { save_event_target_as = gln_other }", "glntest_zero_effect = yes\nwealth = %d" % (100 if f == "e" else 5000), "gln_test_pick_%s_effect = yes" % ("d" if f == "e" else f), draft]
    if page == 6: body.append("gln_list_counties_effect = yes")
    body += [NOTE, "character_event = { id = gln.%d }" % page, MOVED]
    body.append(nxt(108+k, 8))
    E.append(ev(107+k, "gln.%d, option %s. ROOT = the lender." % (page, f), "\n".join(body)))
last = 107+len(steps)
E.append(ev(last, "Every offer was refused.", chk("an offer the borrower refuses changes nothing", B+" = { "+NODEBT+" NOT = { has_character_flag = gln_answering } } NOT = { has_character_modifier = gln_lending } "+STILL)+"\n"+on_b("remove_trait = immortal")+"\n"+on_l("remove_trait = immortal")+"\n"+OVER))
assert last == 119, last

def ask(i, day, doc, bf, lf, pair, checks, before="", after=""):
    cases.append((day, i))
    E.append(ev(i, doc, "\n".join([pair+" = yes", flag(B, bf), flag(L, lf), on_l("glntest_zero_effect = yes\nwealth = 1000"), before, on_b("gln_start_request_effect = yes"), after, nxt(i+1, 16, L)]).replace("\n\n", "\n")))
    E.append(ev(i+1, "Two weeks later. ROOT = the lender.", "\n".join(checks+[OVER])))
ask(120, 29, "A request, granted.", "a", "a", "glntest_pair_effect", [
 chk("a request the lender grants is signed as asked", signed(40, 40, 24), VAL), on_b("gln_forgive_effect = yes")])
ask(122, 30, "A request, answered with the lender's own terms: five years, 5 a year, a county.", "a", "b", "glntest_land_pair_effect", [
 chk("a lender can answer a request with its own terms", signed(40, 50, 60, "has_character_flag = gln_county_pledge"), VAL), on_b("gln_forgive_effect = yes")])
ask(124, 31, "A request, refused.", "a", "c", "glntest_pair_effect", [
 chk("a request the lender refuses changes nothing", B+" = { "+NODEBT+" } NOT = { has_character_flag = gln_answering } "+STILL)], before=NOTE, after=MOVED)
ask(126, 32, "A request, refused for good.", "a", "d", "glntest_pair_effect", [
 chk("a lender can stop hearing requests", "has_character_flag = gln_no_requests "+B+" = { "+NODEBT+" }"), "clr_character_flag = gln_no_requests"])
cases.append((33, 128))
E.append(ev(128, "An AI ruler short of gold asks a player for a loan (gln.50; gln_test_player stands in for a player).", """
random_playable_ruler = {
	limit = { glntest_free_ruler = yes yearly_income = 25 }
	set_character_flag = ck2test_ruler
	save_event_target_as = gln_borrower
}
random_playable_ruler = {
	limit = { glntest_free_ruler = yes is_within_diplo_range = event_target:gln_borrower }
	set_character_flag = ck2test_ruler
	save_event_target_as = glntest_player
}
event_target:gln_borrower = {
	glntest_zero_effect = yes
	wealth = -50
	opinion = { who = event_target:glntest_player modifier = glntest_friendly years = 1 }
}
event_target:glntest_player = {
	glntest_zero_effect = yes
	wealth = 1000
	set_variable = { which = gln_d_lent value = 0 }
	gln_test_player_effect = yes
	gln_test_pick_c_effect = yes
	character_event = { id = gln.50 }
	character_event = { id = glntest.129 days = 5 }
}
"""))
E.append(ev(129, "ROOT = the stand-in for a player.", "\n".join([
 chk("an AI ruler short of gold asks a player for a loan", "check_variable = { which = gln_d_lent value = 40 } is_variable_equal = { which = gln_d_years value = 5 } is_variable_equal = { which = gln_d_rate value = 5 } NOT = { has_character_flag = gln_answering }", "[Root.GetBestName] ([Root.GetID]) was asked for [Root.gln_d_lent.GetValue]"),
 "clr_character_flag = gln_test_player\nevent_target:glntest_player = { glntest_release_effect = yes }", OVER])))

# ---- 130-139 scores, ledger, save
cases.append((34, 130))
EARNER = "glntest_free_ruler = yes glntest_earner = yes"
E.append(ev(2, "Sets two rulers aside for glntest.130 while many are still free: few earn enough (one joint game had none left\nafter a month, run 51812582457).", """
while = {
	count = 2
	random_playable_ruler = {
		limit = { %s }
		set_character_flag = ck2test_ruler
		set_character_flag = glntest_set_aside
		log = "glntest: [This.GetBestName] ([This.GetID]) is set aside for glntest.130"
	}
}
""" % EARNER))
cases.insert(0, (1, 2))
E.append(ev(130, "How AI rulers score terms. Each check changes one thing and compares the two scores. The borrower earns enough\n(glntest_earner) for its income to weigh the same in each.", """
any_playable_ruler = {
	limit = { has_character_flag = glntest_set_aside }
	clr_character_flag = glntest_set_aside
	clr_character_flag = ck2test_ruler
}
random_playable_ruler = {
	limit = { %s }
	set_character_flag = ck2test_ruler
	save_event_target_as = gln_borrower
}
""" % EARNER + """event_target:gln_borrower = {
	export_to_variable = { which = glntest_year value = monthly_income }
	multiply_variable = { which = glntest_year value = 12 }
}
log = "glntest: [gln_borrower.GetBestName] ([gln_borrower.GetID]) weighs offers and requests; last month's income makes [gln_borrower.glntest_year.GetValue] gold a year"
glntest_lender_effect = yes
""" + nxt(131, 0, L) + "\n" + nxt(132, 5, L)))
def score(var, sets):
    return "\n".join(["set_variable = { which = gln_d_lent value = 40 }\nset_variable = { which = gln_d_years value = 5 }\nset_variable = { which = gln_d_rate value = 5 }", sets, "gln_weigh_terms_effect = yes",
        "event_target:gln_other = {\n\tset_variable = { which = %s which = gln_score }\n}" % var]).replace("\n\n", "\n")
def diff(name, a, b, want, extra=""):
    return "\n".join(["event_target:gln_other = {\n\tset_variable = { which = glntest_d which = %s }\n\tsubtract_variable = { which = glntest_d which = %s }\n}" % (a, b),
        chk(name, "event_target:gln_other = { is_variable_equal = { which = glntest_d value = %d } %s }" % (want, extra), "[gln_other.%s.GetValue] and [gln_other.%s.GetValue] for [gln_other.GetBestName] ([gln_other.GetID])" % (a, b))])
E.append(ev(131, "A borrower weighs an offer. ROOT = the lender.", "\n".join([
 "wealth = 5000\nevent_target:gln_borrower = {\n\tsave_event_target_as = gln_other\n\tglntest_zero_effect = yes\n\twealth = -10\n\topinion = { who = event_target:gln_lender modifier = glntest_friendly years = 1 }\n}",
 score("glntest_s5", ""), score("glntest_s0", "set_variable = { which = gln_d_rate value = 0 }"), score("glntest_s10", "set_variable = { which = gln_d_rate value = 10 }"),
 diff("a borrower likes a loan without interest 25 better", "glntest_s0", "glntest_s5", 25),
 diff("a borrower likes 10 a year 20 less", "glntest_s5", "glntest_s10", 20),
 score("glntest_y10", "set_variable = { which = gln_d_years value = 10 }"),
 diff("a borrower likes ten years 5 better", "glntest_y10", "glntest_s5", 5),
 score("glntest_s5", ""),
 "event_target:gln_other = { set_variable = { which = glntest_c which = gln_s_county } set_variable = { which = glntest_t which = gln_s_treasure } }",
 diff("a borrower pledges an artifact for 10 points", "glntest_s5", "glntest_t", 10),
 diff("a borrower won't pledge a county for 40 gold", "glntest_s5", "glntest_c", 225),
 chk("a borrower in debt takes a friend's fair loan", "event_target:gln_other = { check_variable = { which = glntest_s5 value = 0 } }", "[gln_other.glntest_s5.GetValue]"),
 "event_target:gln_other = { glntest_zero_effect = yes wealth = 9000 }",
 score("glntest_rich", ""),
 diff("a borrower with plenty of gold wants a loan 70 less than one in debt", "glntest_s5", "glntest_rich", 70, "has_character_flag = gln_why_no_need"),
 "event_target:gln_other = {\n\tglntest_zero_effect = yes\n\twealth = -10\n}",
 score("glntest_huge", "set_variable = { which = gln_d_lent value = 2000 }\nset_variable = { which = gln_d_years value = 10 }\nset_variable = { which = gln_d_rate value = 10 }"),
 diff("a borrower refuses a debt beyond four years' income", "glntest_y10", "glntest_huge", 130, "has_character_flag = gln_why_burden"),
 "gln_tell_reasons_effect = yes\ngln_test_pick_none_effect = yes",
 score("glntest_s5", ""),
 "gln_send_effect = yes"])))
E.append(ev(132, "A lender weighs a request. ROOT = the lender. The borrower proposes.", "\n".join([
 chk("an AI borrower takes a loan it scores 0 or more", B+" = { gln_owes_root = yes is_variable_equal = { which = gln_due value = 50 } }", VAL),
 "event_target:gln_borrower = { if = { limit = { has_character_flag = gln_in_debt } gln_forgive_effect = yes } }",
 "event_target:gln_borrower = {\n\tsave_event_target_as = gln_other\n\tglntest_zero_effect = yes\n\twealth = -10\n\topinion = { who = event_target:gln_lender modifier = glntest_hostile years = 1 }\n}",
 score("glntest_foe", ""),
 diff("a borrower who hates the lender wants its gold 75 less", "glntest_s5", "glntest_foe", 75, "has_character_flag = gln_why_opinion"),
 "save_event_target_as = gln_other\nglntest_zero_effect = yes\nwealth = 9000\nopinion = { who = event_target:gln_borrower modifier = glntest_friendly years = 1 }",
 on_b("\n".join([score("glntest_s5", ""), score("glntest_s0", "set_variable = { which = gln_d_rate value = 0 }"), score("glntest_s10", "set_variable = { which = gln_d_rate value = 10 }")])),
 diff("a lender likes 5 a year 30 better than nothing", "glntest_s5", "glntest_s0", 30),
 diff("a lender likes 10 a year 10 better than 5", "glntest_s10", "glntest_s5", 10),
 on_b(score("glntest_s5", "")),
 "set_variable = { which = glntest_c which = gln_s_county }\nset_variable = { which = glntest_t which = gln_s_treasure }",
 diff("a lender counts a pledged county 30", "glntest_c", "glntest_s5", 30),
 diff("a lender counts a pledged artifact 15", "glntest_t", "glntest_s5", 15),
 "glntest_zero_effect = yes\nwealth = 50",
 on_b(score("glntest_poor", "")),
 diff("a lender won't lend more than half its gold", "glntest_s5", "glntest_poor", 210, "has_character_flag = gln_why_poor"),
 "glntest_zero_effect = yes\nwealth = 9000",
 on_b("add_character_modifier = { name = gln_defaulter years = 1 }\n"+score("glntest_word", "")+"\nremove_character_modifier = gln_defaulter"),
 diff("a lender counts a broken promise 100", "glntest_s5", "glntest_word", 100, "has_character_flag = gln_why_broke_word"),
 "glntest_zero_effect = yes\nwealth = 50\ngln_test_pick_none_effect = yes",
 on_b(score("glntest_poor", "")+"\ngln_tell_reasons_effect = yes\ngln_send_effect = yes"),
 nxt(133, 5)])))
E.append(ev(133, "Five days later.", "\n".join([
 chk("an AI lender refuses a loan it scores below 0", B+" = { "+NODEBT+" }", VAL),
 "remove_opinion = { who = event_target:gln_borrower modifier = glntest_friendly }", OVER])))
cases.append((35, 134))
E.append(ev(134, "The lender's ledger: one page for each borrower, left standing, then forgiven.", "glntest_pair_effect = yes\n"+nxt(135, 0, L)))
E.append(ev(135, "ROOT = the lender.", "\n".join(["wealth = 500\ngln_test_pick_a_effect = yes", on_b(sign()+"\ncharacter_event = { id = gln.61 }"), nxt(136, 4)])))
E.append(ev(136, "Four days later.", "\n".join([chk("a debt left standing in the ledger stands", B+" = { gln_owes_root = yes }"), "gln_test_pick_b_effect = yes", on_b("character_event = { id = gln.61 }"), nxt(137, 4)])))
E.append(ev(137, "Four days later.", chk("a debt can be forgiven in the ledger", B+" = { "+NODEBT+" }")+"\n"+OVER))
cases.append((140, 138))
LATE = lambda pledge: "if = {\n\tlimit = { %s = { gln_can_borrow = yes } %s = { is_alive = yes } }\n%s\n}" % (B, L, ind(on_l("wealth = 500")+"\n"+on_b((PICK_COUNTY+"\n" if pledge else "")+sign(pledge, 120)), 1))
E.append(ev(138, "Three loans left running for the year's last save (save_checks.txt), one of them against a county. Their\nrulers keep ck2test_ruler. Every other case is over, so the starter, ROOT, is free again.", "\n".join([
 "glntest_late_land_pair_effect = yes", LATE(1),
 chk("a loan against a county is left for the year's last save", B+" = { has_character_flag = gln_county_pledge }", "no ruler with a county to pledge is free, or no lender; borrower [gln_borrower.GetBestName] ([gln_borrower.GetID]), lender [gln_lender.GetBestName] ([gln_lender.GetID])"),
 "glntest_pair_effect = yes", LATE(0),
 "glntest_pair_effect = yes", LATE(0),
 "clr_character_flag = ck2test_ruler",
 'log = "CK2TEST done"'])))

cases.append((19, 150))
E.append(ev(150, "An AI lender, clearly the stronger, goes to war for a refused debt by itself (gln_ai_war_effect; the hook\nfor the first option makes its monthly chance certain).", "glntest_strong_pair_effect = yes\n"+nxt(151, 0, L)))
E.append(ev(151, "ROOT = the lender.", "\n".join(["wealth = 1000\ngln_test_pick_a_effect = yes", on_b(sign()+"\nglntest_zero_effect = yes"),
 chk("an AI lender doesn't press a debt that isn't refused", "NOT = { gln_ai_presses_debt = yes }"),
 on_b("gln_default_effect = yes"),
 chk("a strong AI lender presses a refused debt", "gln_ai_presses_debt = yes"),
 on_b("gln_tick_effect = yes"), nxt(152, 2)])))
E.append(ev(152, "Two days later.", "\n".join([chk("a strong AI lender goes to war for a refused debt", AT_WAR), endwar("whitepeace"), on_b("gln_forgive_effect = yes"), OVER])))
cases.append((20, 153))
E.append(ev(153, "One loan paid on the day, another signed at once: only the second one's months count.", "\n".join(["glntest_pair_effect = yes", flag(B, "a"), on_l("wealth = 1000"),
 on_b(sign(0, 1)+"\nglntest_zero_effect = yes\nwealth = 150\ngln_tick_effect = yes"),
 chk("an AI borrower answers on the day at once", B+" = { "+NODEBT+" }"),
 on_b(sign()+"\nglntest_zero_effect = yes"), nxt(154, 65, L)])))
E.append(ev(154, "Two months later.", "\n".join([chk("a new loan's months run at the usual pace", B+" = { is_variable_equal = { which = gln_months value = 58 } }", "[gln_borrower.gln_months.GetValue] months left for [gln_borrower.GetBestName] ([gln_borrower.GetID])"),
 on_b("if = {\n\tlimit = { has_character_flag = gln_in_debt }\n\tgln_forgive_effect = yes\n}"), OVER])))

CLERK = "event_target:glntest_clerk = { save_event_target_as = %s }"
TITLE = "event_target:glntest_title = { holder_scope = { save_event_target_as = %s } }"
cases.append((25, 155))
E.append(ev(155, "A borrower dies who rules a church realm: the debt goes to whoever gets the title, not always the heir\nnamed at the death (campaign run 51700068141).", "glntest_church_effect = yes\nglntest_lender_effect = yes\n"+CLERK % "gln_borrower"+"\n"+nxt(156, 0, L)))
E.append(ev(156, "ROOT = the lender.", "\n".join(["wealth = 500", on_b(sign()+"\ndeath = { death_reason = death_accident_drowning }"), nxt(157, 3)])))
GOT = 'log = "glntest: the title of [glntest_clerk.GetBestName] ([glntest_clerk.GetID]) went to [%s.GetBestName] ([%s.GetID]); the named heir was [glntest_church_heir.GetBestName] ([glntest_church_heir.GetID])"'
E.append(ev(157, "Three days later. ROOT = the lender.", "\n".join([TITLE % "gln_borrower", GOT % ("gln_borrower", "gln_borrower"),
 chk("a churchman's debt goes to whoever gets his title", B+" = { is_alive = yes gln_owes_root = yes is_variable_equal = { which = gln_due value = 125 } has_character_modifier = gln_debtor }"),
 on_b("if = {\n\tlimit = { has_character_flag = gln_in_debt }\n\tgln_forgive_effect = yes\n}"), OVER])))
cases.append((26, 158))
E.append(ev(158, "A lender dies who rules a church realm: the claim goes to whoever gets the title.", "glntest_church_effect = yes\nglntest_borrower_effect = yes\n"+CLERK % "gln_lender"+"\n"+nxt(159, 0, B)))
E.append(ev(159, "ROOT = the borrower.", "\n".join([on_l("wealth = 500"), sign(), on_l("death = { death_reason = death_accident_drowning }"), nxt(160, 3)])))
E.append(ev(160, "Three days later. ROOT = the borrower.", "\n".join([TITLE % "gln_lender", GOT % ("gln_lender", "gln_lender"),
 chk("a churchman's claim goes to whoever gets his title", "has_character_flag = gln_in_debt persistent_event_target:gln_creditor = { character = event_target:gln_lender } event_target:gln_lender = { is_alive = yes has_character_modifier = gln_lending }"),
 "# as if the borrower itself had got the dead lender's title",
 "primary_title = { save_event_target_as = gln_own_title }\nset_character_flag = gln_claim_passed",
 on_l("gln_claims_follow_title_effect = yes"),
 chk("a borrower who gets the dead lender's title owes nothing", NODEBT+" event_target:gln_lender = { NOT = { has_character_modifier = gln_lending } }"),
 "if = {\n\tlimit = { has_character_flag = gln_in_debt }\n\tgln_forgive_effect = yes\n}", OVER])))

start = "set_global_flag = gln_test_started\nset_character_flag = ck2test_ruler\n" + "\n".join("character_event = { id = glntest.%d days = %d }" % (i, d) for d, i in cases)
E.insert(1, ev(1, "The first ruler on_startup reaches starts every case, once.", start, "is_ruler = yes\nage = 16\nNOT = { age = 45 }\nNOT = { has_global_flag = gln_test_started }"))

(R / "events").mkdir(parents=True, exist_ok=True)
(R / "events/glntest_events.txt").write_text("\n".join(E), encoding="cp1252", newline="\n")

eff = """# Gold Loans tests: picking rulers and drafting a loan (tests/game/gold_loans/events/glntest_events.txt).
# ck2test_ruler marks every ruler a case has taken; other mods' tests share it (docs/test-pipeline.md), so
# a case that is over takes the flag off again (glntest_over_effect).

# glntest_lender_effect and glntest_borrower_effect: any free ruler, a count or higher.
glntest_lender_effect = {
	random_playable_ruler = {
		limit = { glntest_free_ruler = yes }
		set_character_flag = ck2test_ruler
		save_event_target_as = gln_lender
	}
}
glntest_borrower_effect = {
	random_playable_ruler = {
		limit = { glntest_free_ruler = yes current_heir = { is_alive = yes NOT = { has_character_flag = gln_in_debt } NOT = { has_character_flag = ck2test_ruler } } }
		set_character_flag = ck2test_ruler
		current_heir = { set_character_flag = ck2test_ruler save_event_target_as = glntest_borrower_heir }
		save_event_target_as = gln_borrower
	}
}

# glntest_pair_effect: a lender and a borrower, each with an heir.
glntest_pair_effect = {
	random_playable_ruler = {
		limit = { glntest_free_ruler = yes current_heir = { is_alive = yes NOT = { has_character_flag = gln_in_debt } NOT = { has_character_flag = ck2test_ruler } } }
		set_character_flag = ck2test_ruler
		current_heir = { set_character_flag = ck2test_ruler save_event_target_as = glntest_lender_heir }
		save_event_target_as = gln_lender
	}
	glntest_borrower_effect = yes
	log = "glntest: [gln_lender.GetBestName] ([gln_lender.GetID]) and [gln_borrower.GetBestName] ([gln_borrower.GetID])"
}

# glntest_church_effect: a ruler of a church realm, saved as glntest_clerk, with its main title and named heir.
glntest_church_effect = {
	random_playable_ruler = {
		limit = { glntest_churchman = yes }
		set_character_flag = ck2test_ruler
		save_event_target_as = glntest_clerk
		primary_title = { save_event_target_as = glntest_title }
		current_heir = { set_character_flag = ck2test_ruler save_event_target_as = glntest_church_heir }
	}
	log = "glntest: churchman [glntest_clerk.GetBestName] ([glntest_clerk.GetID]), named heir [glntest_church_heir.GetBestName] ([glntest_church_heir.GetID])"
}

# glntest_land_pair_effect: the borrower is independent and has a county to pledge and one to spare.
glntest_land_pair_effect = {
	random_independent_ruler = {
		limit = { glntest_free_ruler = yes num_of_count_titles = 3 any_demesne_province = { gln_pledgeable_province = yes } current_heir = { is_alive = yes NOT = { has_character_flag = gln_in_debt } NOT = { has_character_flag = ck2test_ruler } } }
		set_character_flag = ck2test_ruler
		current_heir = { set_character_flag = ck2test_ruler save_event_target_as = glntest_borrower_heir }
		save_event_target_as = gln_borrower
	}
	glntest_lender_effect = yes
	log = "glntest: [gln_lender.GetBestName] ([gln_lender.GetID]) and [gln_borrower.GetBestName] ([gln_borrower.GetID]), with counties to pledge"
}

# glntest_late_land_pair_effect: a borrower with a county to pledge, for a loan that only has to last. Free
# rulers with counties are few with every mod's tests in one game (campaign run 51695789742 found none on
# 1067.5.21), so this one takes a ruler at war, an old one, or one whose own case is over, when nobody
# better is free.
glntest_late_land_pair_effect = {
	random_independent_ruler = {
		limit = { glntest_free_ruler = yes num_of_count_titles = 2 any_demesne_province = { gln_pledgeable_province = yes } }
		set_character_flag = ck2test_ruler
		set_global_flag = glntest_late_borrower
		save_event_target_as = gln_borrower
	}
	if = {
		limit = { NOT = { has_global_flag = glntest_late_borrower } }
		random_independent_ruler = {
			limit = { glntest_late_ruler = yes war = no num_of_count_titles = 2 any_demesne_province = { gln_pledgeable_province = yes } }
			set_character_flag = ck2test_ruler
			set_global_flag = glntest_late_borrower
			save_event_target_as = gln_borrower
		}
	}
	if = {
		limit = { NOT = { has_global_flag = glntest_late_borrower } }
		random_independent_ruler = {
			limit = { glntest_late_ruler = yes num_of_count_titles = 2 any_demesne_province = { gln_pledgeable_province = yes } }
			set_character_flag = ck2test_ruler
			set_global_flag = glntest_late_borrower
			save_event_target_as = gln_borrower
		}
	}
	random_playable_ruler = {
		limit = { glntest_late_ruler = yes }
		set_character_flag = ck2test_ruler
		save_event_target_as = gln_lender
	}
	log = "glntest: [gln_lender.GetBestName] ([gln_lender.GetID]) and [gln_borrower.GetBestName] ([gln_borrower.GetID]), with a county to pledge, for the last save"
}

# glntest_big_land_pair_effect: as glntest_land_pair_effect, with three counties to pledge.
glntest_big_land_pair_effect = {
	random_independent_ruler = {
		limit = { glntest_free_ruler = yes num_of_count_titles = 4 }
		set_character_flag = ck2test_ruler
		save_event_target_as = gln_borrower
		glntest_lender_effect = yes
	}
	log = "glntest: [gln_lender.GetBestName] ([gln_lender.GetID]) and [gln_borrower.GetBestName] ([gln_borrower.GetID]), with three counties to pledge"
}

# glntest_war_pair_effect: two independent rulers at peace, within reach of each other, who may fight.
glntest_war_pair_effect = {
	random_independent_ruler = {
		limit = { glntest_free_ruler = yes is_tributary = no num_of_count_titles = 2 any_demesne_province = { gln_pledgeable_province = yes } current_heir = { is_alive = yes NOT = { has_character_flag = gln_in_debt } NOT = { has_character_flag = ck2test_ruler } } }
		set_character_flag = ck2test_ruler
		current_heir = { set_character_flag = ck2test_ruler save_event_target_as = glntest_borrower_heir }
		save_event_target_as = gln_borrower
	}
	random_independent_ruler = {
		limit = {
			glntest_free_ruler = yes
			is_tributary = no
			is_within_diplo_range = event_target:gln_borrower
			NOT = { is_allied_with = event_target:gln_borrower }
			NOT = { has_non_aggression_pact_with = event_target:gln_borrower }
			NOT = { has_truce = event_target:gln_borrower }
			NOT = { reverse_has_truce = event_target:gln_borrower }
		}
		set_character_flag = ck2test_ruler
		save_event_target_as = gln_lender
	}
}

# glntest_strong_pair_effect: as glntest_war_pair_effect, with a lender at least twice as strong. Not every
# borrower has one near enough, so it tries up to 60.
glntest_strong_pair_effect = {
	while = {
		count = 60
		limit = { NOT = { has_global_flag = glntest_strong_pair } }
		random_independent_ruler = {
			limit = {
				glntest_free_ruler = yes
				is_tributary = no
				NOT = { higher_tier_than = DUKE }
				NOT = { has_character_flag = glntest_no_strong_neighbour }
			}
			set_character_flag = glntest_no_strong_neighbour
			save_event_target_as = gln_borrower
			random_independent_ruler = {
				limit = {
					glntest_free_ruler = yes
					is_tributary = no
					NOT = { trait = craven }
					relative_power = { who = event_target:gln_borrower power = 2 }
					is_within_diplo_range = event_target:gln_borrower
					NOT = { is_allied_with = event_target:gln_borrower }
					NOT = { has_non_aggression_pact_with = event_target:gln_borrower }
					NOT = { has_truce = event_target:gln_borrower }
					NOT = { reverse_has_truce = event_target:gln_borrower }
				}
				set_character_flag = ck2test_ruler
				save_event_target_as = gln_lender
				set_global_flag = glntest_strong_pair
				event_target:gln_borrower = { set_character_flag = ck2test_ruler }
			}
		}
	}
}

# glntest_release_effect: this ruler's case is over: other tests may take it, and so may the last case here
# (glntest_late_ruler), but no other of this mod's, since what the case left (opinions, a truce) could
# change its result. Scope: a character.
glntest_release_effect = {
	if = {
		limit = { is_alive = yes }
		clr_character_flag = ck2test_ruler
		set_character_flag = glntest_used
		gln_test_pick_none_effect = yes
	}
}

# glntest_over_effect: a case is over, so its rulers and the heirs it marked are free again. A case without
# one of them skips it: an event target nobody saved does nothing.
glntest_over_effect = {
	event_target:gln_lender = { glntest_release_effect = yes }
	event_target:gln_borrower = { glntest_release_effect = yes }
	event_target:glntest_lender_heir = { glntest_release_effect = yes }
	event_target:glntest_borrower_heir = { glntest_release_effect = yes }
	event_target:glntest_church_heir = { glntest_release_effect = yes }
}

# glntest_zero_effect: no gold and no debt (clear_wealth seemed to leave a debt standing). Scope: a character.
glntest_zero_effect = {
	export_to_variable = { which = glntest_w value = wealth }
	multiply_variable = { which = glntest_w value = -1 }
	wealth = glntest_w
}

# glntest_note_gold_effect and glntest_compare_gold_effect: the gold of lender and borrower before and after an
# offer or a request; glntest_gold_moved marks one who has more or less than before. Scope: any.
glntest_note_gold_effect = {
	event_target:gln_lender = { export_to_variable = { which = glntest_g value = wealth } }
	event_target:gln_borrower = { export_to_variable = { which = glntest_g value = wealth } }
}
glntest_compare_gold_effect = {
	event_target:gln_lender = { glntest_gold_moved_effect = yes }
	event_target:gln_borrower = { glntest_gold_moved_effect = yes }
	log = "glntest: gold moved: [gln_lender.glntest_h.GetValue] to [gln_lender.GetBestName] ([gln_lender.GetID]), [gln_borrower.glntest_h.GetValue] to [gln_borrower.GetBestName] ([gln_borrower.GetID])"
}
# Scope: one of the two.
glntest_gold_moved_effect = {
	export_to_variable = { which = glntest_h value = wealth }
	subtract_variable = { which = glntest_h which = glntest_g }
	if = {
		limit = {
			OR = {
				check_variable = { which = glntest_h value = 0.5 }
				NOT = { check_variable = { which = glntest_h value = -0.5 } }
			}
		}
		set_character_flag = glntest_gold_moved
	}
}

# glntest_draft_effect: 100 gold for five years at 5 a year, no pledge. Scope: the borrower.
glntest_draft_effect = {
	set_variable = { which = gln_d_lent value = 100 }
	set_variable = { which = gln_d_years value = 5 }
	set_variable = { which = gln_d_rate value = 5 }
	gln_total_effect = yes
}
"""
trig = """# Gold Loans tests: glntest_free_ruler: a count or higher no other case has, at peace, grown up, not old,
# and no head of a religion (ending a caliph's wars crashed the game in Allied Fleets' tests, 2026-11-15).
# No church realm and no republic: there somebody else than the heir may get the title (glntest.155 to .160).
# No levies raised: just after a war they still are, and then the game lets nobody start another
# (docs/ck2-notes/war-and-levies.md; run 51892708983).
glntest_free_ruler = {
	ai = yes
	gln_can_borrow = yes
	NOT = { has_character_flag = ck2test_ruler }
	NOT = { has_character_flag = glntest_used }
	NOT = { has_character_modifier = gln_lending }
	war = no
	NOT = { has_raised_levies = THIS }
	age = 16
	NOT = { age = 50 }
	is_theocracy = no
	is_republic = no
	NOT = { controls_religion = yes }
}

# glntest_earner: for this ruler's income a debt of 60 gold is less than a year of it, and one of 4,000 more than
# four (gln_burden_effect, which counts at least 100 gold a year for a king).
glntest_earner = {
	OR = {
		yearly_income = 75
		higher_tier_than = DUKE
	}
	NOT = { yearly_income = 900 }
}

# glntest_churchman: a ruler of a church realm no other case has.
glntest_churchman = {
	ai = yes
	is_theocracy = yes
	gln_can_borrow = yes
	NOT = { has_character_flag = ck2test_ruler }
	NOT = { has_character_flag = glntest_used }
	NOT = { has_character_modifier = gln_lending }
	war = no
	age = 16
	NOT = { controls_religion = yes }
	current_heir = {
		is_alive = yes
		NOT = { has_character_flag = ck2test_ruler }
		NOT = { has_character_flag = gln_in_debt }
	}
}

# glntest_late_ruler: enough for a loan that only has to last to the end of the year: no test has this ruler
# now, but one may have had it.
glntest_late_ruler = {
	ai = yes
	gln_can_borrow = yes
	NOT = { has_character_flag = ck2test_ruler }
	NOT = { has_character_modifier = gln_lending }
	age = 16
	is_theocracy = no
	NOT = { controls_religion = yes }
}
"""
ops = """# Gold Loans tests: opinions the score checks give (pattern: vanilla/common/opinion_modifiers/00_opinion_modifiers.txt).
glntest_friendly = {
	opinion = 200
}
# enough to outweigh the 200 above, the thanks for a loan forgiven and whatever the two thought before: with
# -300 one borrower was still above -50 (run 51826872439)
glntest_hostile = {
	opinion = -500
}
"""
for rel, txt in (("common/scripted_effects/glntest_effects.txt", eff), ("common/scripted_triggers/glntest_triggers.txt", trig), ("common/opinion_modifiers/glntest_opinion_modifiers.txt", ops)):
    p = R / rel; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(txt, encoding="cp1252", newline="\n")
print(len(names), "checks,", len(cases), "cases")
