"""Every action Reminders (mods/reminders/) watches, read by tools/gen/reminders.py.

One row per action:

  key       short name, used in every flag, event and text key
  cat       settings group (CATS)
  name      what the player calls it: the game's own name for the decision where there is one
  relevant  who could take it at all: DLC, religion, focus, rank (script, scope: the player)
  waiting   what holds it back for a time: its cooldown, its own unfinished run, its season
  ready     everything else it needs right now: peace, gold, a free moment
  text      the notice
  first     False: the notice only ever follows a wait, so an action that was never used stays
            quiet. True: it is also sent the first time the action becomes possible, for actions
            tied to a season, a condition or one use in a lifetime
  timers    what the in-game tests put on a ruler to start the wait: "m:<character modifier>" or
            "f:<character flag>"
  source    the vanilla decision (or file) the conditions are read from

Conditions are written from vanilla/decisions/*.txt (3.3.5.1), the file named in `source`. They
follow the game's own requirements, with the parts that depend on whom you pick left out, and
flags that vanilla checks but never sets (epic_tournament, holding_sadah_feast and the like).
tools/gen/reminders_vanilla.py compares the two: run it after a change here. What differs on purpose
is listed in reminders_differences.py, with the reason.
"""
from dataclasses import dataclass, field


@dataclass
class Action:
    key: str
    cat: str
    name: str
    relevant: str
    waiting: str
    ready: str
    text: str
    source: str
    first: bool = False
    timers: list = field(default_factory=list)
    id: int = 0


CATS = [
    ("fst", "Feasts and Festivals", "GFX_evt_feast"),
    ("prs", "Focus, Person and Court", "GFX_evt_council"),
    ("rlm", "Realm and Faith", "GFX_evt_throne_room"),
    ("chn", "China", "GFX_evt_chinese_bureaucrat"),
    ("soc", "Societies", "GFX_evt_gathering_of_minds"),
]

ACTIONS: list[Action] = []


def add(key, cat, name, source, relevant, waiting, ready, text, first=False, timers=()):
    ACTIONS.append(Action(key, cat, name, relevant, waiting, ready, text, source, first, list(timers)))


def mod(*names):
    return " ".join(f"has_character_modifier = {n}" for n in names)


def closed(first, last):
    """The season is over: months count from 0 and `month = N` means N or later."""
    parts = []
    if first > 0:
        parts.append(f"NOT = {{ month = {first} }}")
    if last < 11:
        parts.append(f"month = {last + 1}")
    return " ".join(parts)


def under(flag, days):
    """A flag set less than `days` ago."""
    return f"AND = {{ has_character_flag = {flag} NOT = {{ had_character_flag = {{ flag = {flag} days = {days} }} }} }}"


NAMED = "NOT = { has_alternate_start_parameter = { key = religion_names value = random } }"
RANDOM = "has_alternate_start_parameter = { key = religion_names value = random }"
LIEGE = "liege = { NOT = { character = ROOT } }"
HEALTHY = "rmd_can_travel_trigger = yes"   # and not pregnant, except for the Hajj


def dlc(name):
    return f'has_dlc = "{name}"'


def bloodline(flag):
    return (f'{dlc("Holy Fury")} is_adult = yes '
            f"any_owned_bloodline = {{ has_bloodline_flag = {flag} bloodline_is_active_for = PREV }}")


def lodge(religion=None):
    return "is_member_of_any_warrior_lodge_trigger = yes" if religion is None else f"society_member_of = warrior_lodge_{religion}"


IN_WAR = ("any_war = { OR = { any_defender = { character = ROOT is_primary_war_defender = yes } "
          "any_attacker = { character = ROOT is_primary_war_attacker = yes } } }")

# --- Feasts and festivals (vanilla/decisions/minor_decisions.txt unless noted) ------------------

add("feast", "fst", "Hold a Feast", "minor_decisions.txt feast_0",
    f"OR = {{ is_feudal = yes is_tribal = yes is_nomadic = yes }} "
    f"OR = {{ religion_group = christian religion_group = zoroastrian_group religion_group = jewish_group {RANDOM} }}",
    f"{closed(10, 11)} {mod('holding_large_feast', 'large_feast_timer', 'fabulous_feast')} "
    "has_character_flag = guest_feast_started liege = { has_character_modifier = holding_large_feast }",
    "rmd_can_host_trigger = yes num_of_vassals = 1 wealth = 25 prestige = 100",
    "The feasting season has come and you can hold a great feast: November and December, for 25 gold, with at least 100 prestige.",
    first=True, timers=["m:large_feast_timer"])

add("fair", "fst", "Hold a Summer Fair", "minor_decisions.txt summer_fair",
    f"OR = {{ religion_group = christian religion = mazdaki religion = manichean {RANDOM} }}",
    f"{closed(4, 6)} {mod('holding_summer_fair', 'summer_fair_timer')} {under('recent_summer_fair', 60)}",
    "rmd_can_host_trigger = yes num_of_vassals = 1 wealth = 25",
    "You can hold a summer fair: May to July, for 25 gold. A second one in the same summer is possible 60 days after the first.",
    first=True, timers=["m:holding_summer_fair"])

add("hunt", "fst", "Go on a Grand Hunt", "minor_decisions.txt hold_grand_hunt",
    f'is_female = no age = 16 OR = {{ religion_group = christian religion_group = pagan_group religion_group = zoroastrian_group {RANDOM} }} '
    f'NOR = {{ has_landed_title = e_mongol_empire has_landed_title = e_golden_horde has_landed_title = e_il-khanate }} '
    f'OR = {{ NOT = {{ {dlc("Way of Life")} }} has_focus = focus_hunting }}',
    f"{closed(8, 9)} {mod('holding_grand_hunt')}",
    "rmd_can_host_trigger = yes wealth = 25 NOT = { health_traits = 1 }",
    "The hunting season is open and you can go on a grand hunt: September and October, for 25 gold, in good health.",
    first=True, timers=["m:holding_grand_hunt"])

add("tiger", "fst", "Hold a Tiger Hunt", "minor_decisions.txt hold_tiger_hunt",
    f'{dlc("Rajas of India")} age = 16 capital_scope = {{ region = world_india }} NOT = {{ religion = jain }}',
    f"month = 10 {mod('hunt_timer')} has_character_flag = holding_tiger_hunt",
    "rmd_can_host_trigger = yes num_of_vassals = 1 wealth = 25",
    "You can hold a tiger hunt with your vassals: January to October, for 25 gold.",
    first=True, timers=["m:hunt_timer"])

add("nerge", "fst", "Hold the Nerge", "minor_decisions.txt hold_nerge",
    f'{dlc("The Old Gods")} age = 16 is_female = no culture = mongol '
    "OR = { has_landed_title = e_il-khanate has_landed_title = e_golden_horde has_landed_title = e_mongol_empire } "
    "NOT = { has_alternate_start_parameter = { key = culture_names value = random } }",
    f"{closed(8, 9)} {mod('morale_from_nerge')} has_character_flag = holding_nerge",
    "rmd_can_host_trigger = yes wealth = 50",
    "You can call the Nerge, the great hunt of the whole army: September and October, for 50 gold.",
    first=True, timers=["m:morale_from_nerge"])

add("blot", "fst", "Hold a Great Blot", "minor_decisions.txt hold_blot",
    f'{dlc("The Old Gods")} age = 16 OR = {{ religion = norse_pagan religion = norse_pagan_reformed }} {NAMED}',
    f"AND = {{ month = 2 NOT = {{ month = 10 }} }} {mod('held_blot_timer')} has_character_flag = holding_blot",
    "rmd_can_host_trigger = yes wealth = 50",
    "Nine years have passed and the season is right: you can hold a great blot, November to February, for 50 gold.",
    first=True, timers=["m:held_blot_timer"])

add("ancest", "fst", "Worship the Ancestors", "minor_decisions.txt ancestor_worship",
    f'{dlc("The Old Gods")} is_adult = yes is_landed = yes '
    "OR = { religion = finnish_pagan religion = finnish_pagan_reformed religion = west_african_pagan "
    "religion = west_african_pagan_reformed religion = baltic_pagan religion = baltic_pagan_reformed "
    "religion = slavic_pagan religion = slavic_pagan_reformed religion = tengri_pagan "
    "religion = tengri_pagan_reformed has_religion_feature = religion_beatification }",
    mod("worshipped_ancestors_timer"),
    "rmd_can_host_trigger = yes",
    "You can worship your ancestors and ask for their aid. It can be done every tenth year.",
    first=True, timers=["m:worshipped_ancestors_timer"])

for key, name, decision, religion, what in (
        ("ukon", "Hold Ukon Juhla Festival", "ukon_juhla", "finnish", "the Ukon Juhla festival"),
        ("uzgav", "Hold Uzgavenes Festival", "uzgavenes", "baltic", "the Uzgavenes festival"),
        ("jarilo", "Hold Jarilo Festival", "jarilo", "slavic", "the Jarilo festival")):
    add(key, "fst", name, f"minor_decisions.txt hold_{decision}",
        f'{dlc("The Old Gods")} is_adult = yes OR = {{ religion = {religion}_pagan religion = {religion}_pagan_reformed }} {NAMED}',
        f"{closed(4, 6)} {mod(f'held_{decision}_timer')} has_character_flag = holding_{decision}",
        "rmd_can_host_trigger = yes wealth = 50",
        f"You can hold {what} again: May to July, for 50 gold, every five years.",
        first=True, timers=[f"m:held_{decision}_timer"])

add("deity", "fst", "Pick Patron Deity", "minor_decisions.txt pick_main_deity",
    f'{dlc("The Old Gods")} is_adult = yes '
    "OR = { religion = slavic_pagan religion = slavic_pagan_reformed religion = west_african_pagan "
    "religion = west_african_pagan_reformed religion = baltic_pagan religion = baltic_pagan_reformed "
    f"religion = finnish_pagan religion = finnish_pagan_reformed }} {NAMED}",
    mod("picked_main_deity_timer"),
    "prisoner = no piety = 25",
    "You can pick a patron deity, for 25 piety. The choice can be made every ten years.",
    first=True, timers=["m:picked_main_deity_timer"])

add("passov", "fst", "Celebrate Passover", "minor_decisions.txt celebrate_passover",
    f'{dlc("Sons of Abraham")} is_adult = yes religion_group = jewish_group {NAMED}',
    f"{closed(3, 5)} {mod('held_passover_timer')} has_character_flag = holding_passover",
    "rmd_can_host_trigger = yes wealth = 50",
    "You can celebrate Passover with your vassals: April to June, for 50 gold, every five years.",
    first=True, timers=["m:held_passover_timer"])

DIWALI_WAIT = (f"{closed(9, 11)} {mod('holding_diwali_feast', 'holding_kali_puja_feast', 'large_feast_timer', 'fabulous_feast')} "
               "liege = { has_character_modifier = holding_diwali_feast has_character_modifier = holding_kali_puja_feast }")
DIWALI_RULER = "OR = { is_feudal = yes is_tribal = yes is_nomadic = yes is_republic = yes }"
DIWALI_READY = "rmd_can_host_trigger = yes num_of_vassals = 1 scaled_wealth = 0.2 prestige = 100"

add("diwali", "fst", "Hold Diwali Feast", "minor_decisions.txt hold_diwali_feast_hindu, hold_diwali_feast_buddhist, hold_diwali_feast_jain",
    f'{dlc("Rajas of India")} is_adult = yes {DIWALI_RULER} '
    f"OR = {{ religion = buddhist religion = jain AND = {{ religion = hindu NOT = {{ {mod('patron_kali')} }} }} }} {NAMED}",
    DIWALI_WAIT, DIWALI_READY,
    "You can hold a Diwali feast: October to December, with at least 100 prestige. Its price in gold grows with your income.",
    first=True, timers=["m:large_feast_timer"])

add("kali", "fst", "Hold Kali Puja Feast", "minor_decisions.txt hold_diwali_feast_kali_puja",
    f'{dlc("Rajas of India")} is_adult = yes {DIWALI_RULER} religion = hindu '
    f"OR = {{ {mod('patron_kali')} capital_scope = {{ region = world_india_bengal }} }} {NAMED}",
    DIWALI_WAIT, DIWALI_READY,
    "You can hold a Kali Puja feast: October to December, with at least 100 prestige. Its price in gold grows with your income.",
    first=True, timers=["m:large_feast_timer"])

add("zun", "fst", "Hold Festival of the Sun", "minor_decisions.txt hold_zun_feast",
    f'{dlc("Charlemagne")} is_adult = yes OR = {{ is_feudal = yes is_tribal = yes is_nomadic = yes }} OR = {{ religion = zun_pagan religion = zun_pagan_reformed }} {NAMED}',
    f"{closed(3, 8)} {mod('holding_zun_feast', 'holding_diwali_feast', 'holding_kali_puja_feast', 'large_feast_timer', 'fabulous_feast')} "
    "liege = { has_character_modifier = holding_zun_feast }",
    "rmd_can_host_trigger = yes num_of_vassals = 1 scaled_wealth = 0.2 prestige = 100",
    "You can hold a Festival of the Sun: April to September, with at least 100 prestige. Its price in gold grows with your income.",
    first=True, timers=["m:large_feast_timer"])

add("bema", "fst", "Celebrate Bema", "minor_decisions.txt celebrate_bema",
    f"is_adult = yes religion = manichean {NAMED}",
    f"{closed(1, 2)} {mod('held_bema_timer')} has_character_flag = holding_bema",
    "rmd_can_host_trigger = yes wealth = 50",
    "You can celebrate Bema: February and March, for 50 gold, every five years.",
    first=True, timers=["m:held_bema_timer"])

add("sadeh", "fst", "Hold Jashn-e Sadeh Festival", "minor_decisions.txt celebrate_jashan_e_sadah",
    f"OR = {{ religion = zoroastrian religion = khurmazta }} {NAMED}",
    f"{closed(8, 9)} {mod('held_sadah_feast_timer', 'jd_held_sadah_timer')}",
    "rmd_can_host_trigger = yes has_regent = no wealth = 50 prestige = 100",
    "You can hold the Sadeh festival: September and October, for 50 gold, with at least 100 prestige, every five years.",
    first=True, timers=["m:jd_held_sadah_timer"])

add("ramad", "fst", "Observe Ramadan", "minor_decisions.txt observe_ramadan",
    f"is_adult = yes religion_group = muslim {NAMED}",
    f"{mod('observed_ramadan')} has_character_flag = ramadan trait = on_hajj",
    "rmd_is_free_trigger = yes war = no wealth = 100 is_ill = no has_symptom_trigger = no",
    "You can keep a solemn Ramadan again, for 100 gold, in peace and good health. It can be done about every five years.",
    first=True, timers=["m:observed_ramadan"])

add("tribal", "fst", "Hold Great Tribal Festival", "HF_realm_decisions.txt hold_great_tribal_festival",
    f'{dlc("Holy Fury")} age = 12 is_tribal = yes',
    f"{mod('held_great_tribal_festival_cooldown')} has_character_flag = flag_holding_great_tribal_festival",
    "rmd_is_free_trigger = yes war = no independent = yes higher_real_tier_than = COUNT wealth = 50",
    "You can hold a great tribal festival, for 50 gold, while at peace. It can be done every fifteen years.",
    first=True, timers=["m:held_great_tribal_festival_cooldown"])

add("wargam", "fst", "Hold Wargames", "realm_decisions.txt hold_nomad_wargames",
    "is_nomadic = yes is_adult = yes",
    mod("holding_nomad_wargames", "held_nomad_wargames"),
    "rmd_can_host_trigger = yes wealth = 30 prestige = 100",
    "You can hold wargames for the warriors of your realm again, for 30 gold, with at least 100 prestige. It can be done every five years.",
    first=True, timers=["m:held_nomad_wargames"])

add("tourn", "fst", "Hold a Grand Tournament", "realm_decisions.txt hold_a_epic_tournament",
    "OR = { religion_group = christian religion_group = jewish_group religion_group = zoroastrian_group } "
    "is_nomadic = no OR = { gender_equality_trigger = yes is_female = no } OR = { tier = KING tier = EMPEROR } "
    f"NOT = {{ {mod('epic_tournament')} }}",
    "",
    "rmd_is_free_trigger = yes war = no in_command = no independent = yes age = 16 prestige = 500 wealth = 200 "
    "location = { owner = { character = ROOT } }",
    "You can hold a Grand Tournament, for 200 gold, with at least 500 prestige. A ruler holds only one in a lifetime.",
    first=True)

add("furus", "fst", "Hold a Furusiyya Tournament", "realm_decisions.txt hold_a_furusiyya",
    "religion_group = muslim OR = { gender_equality_trigger = yes is_female = no } OR = { tier = KING tier = EMPEROR } "
    f"NOT = {{ {mod('epic_tournament_furusiyya')} }}",
    "",
    "rmd_is_free_trigger = yes war = no in_command = no independent = yes age = 16 prestige = 500 wealth = 200 "
    "location = { owner = { character = ROOT } }",
    "You can hold a Furusiyya tournament, for 200 gold, with at least 500 prestige. A ruler holds only one in a lifetime.",
    first=True)

BLOOD = (f'{dlc("Holy Fury")} is_adult = yes is_landed = yes NOT = {{ has_religion_feature = religion_peaceful }} '
         "OR = { religion = aztec religion = aztec_reformed has_religion_feature = religion_ritual_sacrifice }")

add("blood", "fst", "Organize Blood Games", "HF_religious_decisions.txt bloodthirsty_games_decision",
    BLOOD,
    f"{mod('bloodthirsty_games_cooldown')} has_any_opinion_modifier = opinion_blood_games_guest",
    "rmd_is_free_trigger = yes independent = yes higher_real_tier_than = COUNT piety = 100 "
    "OR = { trait = bloodthirsty_gods_1 trait = bloodthirsty_gods_2 trait = bloodthirsty_gods_3 }",
    "You can organize blood games again, for 100 piety. They can be held every five years.",
    first=True, timers=["m:bloodthirsty_games_cooldown"])

add("masssac", "fst", "Perform a Mass Sacrifice", "HF_religious_decisions.txt bloodthirsty_mass_sacrifice_decision",
    BLOOD,
    mod("bloodthirsty_mass_sacrifice_cooldown"),
    "rmd_is_free_trigger = yes war = yes independent = yes higher_real_tier_than = COUNT piety = 200 "
    "NOT = { trait = cynical } OR = { trait = bloodthirsty_gods_2 trait = bloodthirsty_gods_3 }",
    "You are at war and can perform a mass sacrifice, for 200 piety. It can be done once in a hundred years.",
    first=True, timers=["m:bloodthirsty_mass_sacrifice_cooldown"])

add("temple", "fst", "Dedicate Temple", "HF_religious_decisions.txt hellenic_dedicate_temple",
    f'{dlc("Holy Fury")} higher_tier_than = BARON OR = {{ religion = hellenic_pagan religion = hellenic_pagan_reformed }} '
    f"is_tribal = no is_nomadic = no {NAMED}",
    f"{mod('recently_dedicated_temple_cooldown')} has_character_flag = flag_dedicating_temple",
    "wealth = 250 piety = 200",
    "You can dedicate another temple to one of the gods, for 250 gold and 200 piety: use the temple's own holding decisions.",
    timers=["m:recently_dedicated_temple_cooldown"])

# --- Focus, person and court ---------------------------------------------------------------------

add("focus", "prs", "Change Focus", "vanilla/common/defines.lua CHANGE_FOCUS_YEARS",
    f'{dlc("Way of Life")} is_adult = yes',
    under("rmd_focus_chosen", 1825),
    "prisoner = no",
    "Five years have passed since you chose your focus: you can choose another one.",
    timers=["f:rmd_focus_chosen"])

add("carous", "prs", "Carousing", "way_of_life_decisions.txt invite_to_party",
    "is_adult = yes has_focus = focus_carousing",
    "has_character_flag = inviting_guests_to_party_timer has_character_flag = party_host "
    + mod("organizing_party", "party_carousing", "party_timer"),
    "rmd_is_free_trigger = yes war = no "
    "OR = { NOT = { religion_group = muslim } trait = decadent trait = hedonist trait = drunkard }",
    "Your last party is well behind you: you can invite guests to carouse again.",
    timers=["m:party_timer"])

add("seduce", "prs", "Seduce", "way_of_life_decisions.txt seduce_decision",
    "is_marriage_adult = yes has_focus = focus_seduction",
    "has_any_opinion_modifier = opinion_seducing",
    "prisoner = no NOR = { trait = incapable trait = celibate }",
    "Your last seduction has run its course: you can turn your charm on someone new.")

add("spy", "prs", "Spy On", "way_of_life_decisions.txt decision_spy_on",
    "has_focus = focus_intrigue",
    "has_any_opinion_modifier = opinion_spying_on has_any_opinion_modifier = opinion_breaking_out",
    "prisoner = no NOT = { trait = incapable }",
    "Your spying has come to an end: you can choose someone new to spy on.")

FIT = (f"has_regent = no NOR = {{ {mod('bedridden_illness', 'severe_illness')} trait = incapable }}")

add("duel", "prs", "Duel", "hf_warrior_lodge_decisions.txt duel_decision",
    f'is_adult = yes OR = {{ AND = {{ {dlc("Way of Life")} has_focus = focus_war }} '
    f'AND = {{ {dlc("Holy Fury")} OR = {{ is_member_of_any_warrior_lodge_trigger = yes any_bloodline = {{ has_bloodline_flag = duelist_bloodline }} }} }} }}',
    mod("recent_duel_timer"),
    f"rmd_is_free_trigger = yes war = no is_pregnant = no {FIT}",
    "You have recovered from your last duel and can challenge someone again.",
    timers=["m:recent_duel_timer"])

add("claimd", "prs", "Strong Claim Duel", "hf_warrior_lodge_decisions.txt claim_duel_decision",
    f'{dlc("Holy Fury")} is_adult = yes is_tribal = yes',
    mod("recently_challenged_rule_timer"),
    f"rmd_is_free_trigger = yes war = no any_claim = {{ always = yes }} NOT = {{ {mod('recent_duel_timer')} }} {FIT}",
    "You can challenge another tribal ruler to a duel over a strong claim again.",
    timers=["m:recently_challenged_rule_timer"])

add("seclud", "prs", "Private Conversation", "wonder_decisions.txt use_secluded_upgrade",
    "is_adult = yes any_realm_wonder_upgrade = { is_active = yes has_wonder_upgrade_flag = secluded }",
    mod("used_secluded_upgrade_cd"),
    "rmd_is_free_trigger = yes",
    "You can invite someone to a private conversation in your wonder's secluded place. It can be done every six months.",
    first=True, timers=["m:used_secluded_upgrade_cd"])

add("scary", "prs", "Try to Intimidate", "wonder_decisions.txt use_scary_upgrade",
    "is_adult = yes any_realm_wonder_upgrade = { is_active = yes has_wonder_upgrade_flag = scary }",
    mod("used_scary_upgrade_cd"),
    "rmd_is_free_trigger = yes",
    "You can use your wonder to intimidate someone. It can be done every two years.",
    first=True, timers=["m:used_scary_upgrade_cd"])

add("drink", "prs", "Send Alcohol Gift", "wonder_decisions.txt alcohol_gift_decision",
    "any_realm_wonder_upgrade = { has_wonder_upgrade_flag = produces_alcohol }",
    mod("recently_sent_alcohol_gift"),
    "is_ruler = yes",
    "You can send someone a gift from your wonder's brewery. It can be done every year.",
    first=True, timers=["m:recently_sent_alcohol_gift"])

add("hero", "prs", "Recruit Academy Hero", "wonder_decisions.txt recruit_academy_hero",
    "any_realm_wonder_upgrade = { has_wonder_upgrade = upgrade_training_academy is_active = yes }",
    under("recruited_academy_hero", 1825),
    "independent = yes is_inaccessible_trigger = no",
    "You can recruit a hero from your training academy. It can be done every five years.",
    first=True, timers=["f:recruited_academy_hero"])

add("fount", "prs", "Drink from the Fountain of Youth", "wonder_decisions.txt drink_from_fountain_of_youth",
    "age = 18 any_realm_wonder_upgrade = { has_wonder_upgrade = upgrade_fountain_of_youth is_active = yes } "
    "NOT = { has_game_rule = { name = supernatural_events value = off } }",
    mod("drank_from_fountain_cooldown"),
    "independent = yes is_inaccessible_trigger = no",
    "You can drink from the Fountain of Youth. It can be done every ten years.",
    first=True, timers=["m:drank_from_fountain_cooldown"])

add("book", "prs", "Compose a Book", "jd_decisions.txt write_a_book",
    f'{dlc("Jade Dragon")} age = 10 is_landed = yes is_lowborn = no NOT = {{ has_character_flag = has_explored_all_topics }}',
    f"has_character_flag = currently_working_on_a_book {mod('uninspired')}",
    "learning = 8 scaled_wealth = { value = 1 min = 50 max = 1002 } rmd_has_book_topic_trigger = yes",
    "You can compose a book. It takes at least 50 gold, more for a rich ruler. Once it is done, twenty years pass before the next.",
    first=True, timers=["m:uninspired"])

add("smith", "prs", "Search for a Smith", "mnm_society_decisions.txt employ_a_smith",
    f'OR = {{ {dlc("Mystics")} {dlc("Jade Dragon")} }} age = 16 is_landed = yes is_lowborn = no NOT = {{ government = order_government }} '
    "NAND = { have_all_armorsmith_artifacts_all_flags_trigger = yes have_all_weaponsmith_artifacts_all_flags_trigger = yes "
    + " ".join(f"have_duplicate_goldsmith_artifacts_flag_{n}_trigger = yes" for n in ("okay", "good", "expensive", "amazing")) + " }",
    mod("employ_a_smith_cd"),
    "is_inaccessible_trigger = no is_incapable = no",
    "You can send out word for a smith again, to have something forged. It can be done every two years.",
    timers=["m:employ_a_smith_cd"])

add("physic", "prs", "Recruit Court Physician", "rip_various_decisions.txt employ_court_physician",
    f'{dlc("Reapers")} is_ruler = yes is_tribal = no is_nomadic = no NOT = {{ has_assigned_minor_title = title_court_physician }}',
    under("3_year_physician_cooldown", 1095),
    f"NOT = {{ {mod('in_seclusion')} }}",
    "You have no court physician and can send for one. The search can be made every three years, and the candidate will want to be paid.",
    first=True, timers=["f:3_year_physician_cooldown"])

add("observ", "prs", "Build Observatory", "way_of_life_decisions.txt build_observatory",
    "has_focus = focus_scholarship "
    f"NOR = {{ trait = scholar trait = mystic has_character_flag = building_observatory has_character_flag = built_observatory "
    f"{mod('studying_the_stars', 'heliocentrist_scholar', 'weird_scholar')} }}",
    "",
    "rmd_is_free_trigger = yes is_adult = yes wealth = 25",
    "You can build an observatory and study the stars, for 25 gold. It is built only once.",
    first=True)

add("pilgr", "prs", "Go on a Pilgrimage", "minor_decisions.txt catholic_pilgrimage",
    f'{dlc("Sons of Abraham")} religion_group = christian NOT = {{ trait = pilgrim }} '
    f'OR = {{ NOT = {{ {dlc("Way of Life")} }} has_focus = focus_theology has_quest = quest_monastic_order_pilgrimage_christian }} {NAMED}',
    "",
    f"rmd_can_host_trigger = yes in_command = no age = 16 scaled_wealth = 0.2 {HEALTHY} NOT = {{ trait = pregnant }} NOT = {{ {mod('coronation_request_cooldown')} }}",
    "You can go on a pilgrimage, in peace and good health. Its price in gold grows with your income. It is done once in a lifetime.",
    first=True)

add("ipilgr", "prs", "Go on Pilgrimage (India)", "minor_decisions.txt indian_pilgrimage",
    f'{dlc("Mystics")} has_dharmic_religion_trigger = yes NOT = {{ trait = indian_pilgrim }} '
    f'OR = {{ NOT = {{ {dlc("Way of Life")} }} has_focus = focus_theology has_quest = quest_indian_monastic_order_pilgrimage }} {NAMED}',
    "",
    f"rmd_can_host_trigger = yes in_command = no age = 16 scaled_wealth = 0.2 {HEALTHY} NOT = {{ trait = pregnant }}",
    "You can go on a pilgrimage to one of India's holy places, in peace and good health. Its price in gold grows with your income. It is done once in a lifetime.",
    first=True)

add("hajj", "prs", "Go on Hajj to Mecca", "minor_decisions.txt go_on_hajj",
    f"religion_group = muslim NOR = {{ religion = qarmatian trait = hajjaj trait = on_hajj has_character_flag = preparing_hajj has_character_flag = activated_hajj }} {NAMED}",
    "",
    f"rmd_can_host_trigger = yes in_command = no age = 16 scaled_wealth = 0.2 NOT = {{ has_character_flag = ramadan }} {HEALTHY}",
    "You can go on the Hajj to Mecca, in peace and good health. Its price in gold grows with your income. It is done once in a lifetime.",
    first=True)

add("rune", "prs", "Commission a Runestone", "minor_decisions.txt commission_runestone",
    f'{dlc("The Old Gods")} age = 16 culture_group = north_germanic NOT = {{ has_character_flag = commissioned_runestone }} NOT = {{ year = 1150 }} {NAMED}',
    "",
    "prisoner = no wealth = 100",
    "You can commission a runestone, for 100 gold. It is done once in a lifetime, and only before 1150.",
    first=True)

add("story", "prs", "Tell Campfire Story", "HFP_minor_decisions.txt tell_a_story_decision",
    f'{dlc("Holy Fury")} age = 10 is_landed = yes is_lowborn = no capital_scope = {{ region = world_africa }} '
    "OR = { religion = west_african_pagan religion = west_african_pagan_reformed culture = maghreb_arabic "
    "culture_group = east_african culture_group = central_african culture_group = west_african }",
    f"{mod(*[f'told_story_nr_{n}' for n in range(1, 7)])} has_character_flag = choosing_a_story_flag",
    "OR = { NOR = { is_tribal = yes is_nomadic = yes } scaled_wealth = { value = 0.1 min = 1 max = 450 } } "
    "OR = { is_tribal = yes is_nomadic = yes scaled_wealth = { value = 1 min = 15 max = 450 } }",
    "You can gather your people around the fire for a story again. It costs some gold, more for a rich ruler, and can be done every five years.",
    first=True, timers=["m:told_story_nr_1"])

add("gates", "prs", "Shut the Gates", "rip_various_decisions.txt shut_the_gates",
    f'{dlc("Reapers")} OR = {{ is_landed = yes is_patrician = yes }} is_tribal = no is_nomadic = no',
    mod("recently_opened_gates"),
    "rmd_is_free_trigger = yes OR = { trait = paranoid capital_scope = { OR = { has_epidemic = yes any_neighbor_province = { has_epidemic = yes } } } "
    "top_liege = { any_realm_province = { has_epidemic = yes } } }",
    "There is an epidemic in the realm and enough time has passed since you last opened your gates: you can shut them again.",
    timers=["m:recently_opened_gates"])

add("hiding", "prs", "Go into Hiding", "dynasty_decisions.txt go_into_hiding",
    "is_ruler = yes",
    mod("went_out_of_hiding_timer"),
    "rmd_is_free_trigger = yes in_command = no has_job_title = no "
    f"OR = {{ {mod('suspected_murder_plot')} any_known_plotter = {{ target = ROOT OR = {{ has_plot = plot_kill_character has_plot = plot_kill_spouse }} }} }}",
    "Someone still plots against your life, and enough time has passed since you last came out of hiding: you can go into hiding again.",
    timers=["m:went_out_of_hiding_timer"])

# --- Realm and faith -----------------------------------------------------------------------------

add("extort", "rlm", "Extort Subjects", "ze_war_chest.txt extort_subjects",
    "has_ambition = obj_build_a_war_chest is_tribal = no is_merchant_republic = no",
    mod("extort_timer"),
    "rmd_is_free_trigger = yes",
    "You can extort your subjects for your war chest again.",
    timers=["m:extort_timer"])

add("donate", "rlm", "Offer a Donation to your Liege", "ze_war_chest.txt donate_to_liege",
    f"higher_tier_than = BARON {LIEGE} liege = {{ has_ambition = obj_build_a_war_chest }} NOT = {{ has_ambition = obj_build_a_war_chest }}",
    mod("donation_offer_timer"),
    "rmd_is_free_trigger = yes war = no wealth = 200 NOT = { liege = { owes_favor_to = ROOT } }",
    "Your liege is filling a war chest and you can offer a donation of 200 gold, to be owed a favor. It can be done every five years.",
    first=True, timers=["m:donation_offer_timer"])

add("order", "rlm", "Donate to a Holy Order", "holy_order_decisions.txt donate_money_to_*",
    f'OR = {{ {dlc("Sons of Abraham")} {dlc("Charlemagne")} }} NOT = {{ government = order_government }}',
    mod("donate_to_holy_order_cooldown"),
    "wealth = 300",
    "You can donate to a holy order again, for 300 gold. It can be done once a year.",
    timers=["m:donate_to_holy_order_cooldown"])

ASK_OK = "rmd_is_free_trigger = yes in_revolt = no"


def grown_child(ambition, daughter):
    """A son or daughter at court the liege could give land to (ze_ambition_decisions.txt, ask_for_land)."""
    unfit = "trait = incapable is_ascetic_trigger = yes" + ("" if daughter else " trait = eunuch")
    return (f"AND = {{ has_ambition = {ambition} any_child = {{ is_heir = no is_female = {'yes' if daughter else 'no'} is_landed = no "
            f"is_adult = yes prisoner = no NOR = {{ {unfit} }} liege = {{ character = ROOT }} }} }}")


add("askland", "rlm", "Ask Liege for Land", "ze_ambition_decisions.txt ask_for_land",
    f"higher_tier_than = BARON {LIEGE} OR = {{ has_ambition = obj_land_for_son has_ambition = obj_land_for_daughter }}",
    "liege = { has_opinion_modifier = { who = ROOT modifier = requested_land } }",
    f"{ASK_OK} OR = {{ {grown_child('obj_land_for_son', False)} {grown_child('obj_land_for_daughter', True)} }} "
    f"liege = {{ has_regent = no in_revolt = no any_demesne_title = {{ tier = COUNT can_be_given_away = yes NOT = {{ location = {{ is_capital = yes }} }} }} }}",
    "You can ask your liege to grant land to your grown child again. It can be asked every two years.")

add("asktitl", "rlm", "Ask Liege for Title", "realm_decisions.txt demand_liege_title",
    f"is_adult = yes {LIEGE} has_ambition = obj_gain_any_title",
    "liege = { has_opinion_modifier = { who = ROOT modifier = requested_land } }",
    f"rmd_is_free_trigger = yes prestige = 60 liege = {{ has_regent = no demesne_size = 3 any_demesne_title = {{ tier = COUNT can_be_given_away = yes NOT = {{ location = {{ is_capital = yes }} }} }} }}",
    "You can ask your liege for a title again, with at least 60 prestige. It can be asked every two years.")

add("askseat", "rlm", "Request Council Position", "ze_ambition_decisions.txt request_council_position",
    f"{LIEGE} has_ambition = obj_become_council_member",
    "liege = { has_opinion_modifier = { who = ROOT modifier = requested_council_position } }",
    f"{ASK_OK} prestige = 100 liege = {{ in_revolt = no }}",
    "You can ask your liege for a seat on the council again, with at least 100 prestige. It can be asked every two years.")

add("repent", "rlm", "Issue Declaration of Repentance", "realm_decisions.txt issue_declaration_of_repentance",
    "age = 16 is_landed = yes higher_tier_than = BARON rightful_religious_head_scope = { ROOT = { excommunicated_for = PREV } }",
    mod("asked_repentance_from_sins_cooldown"),
    "is_heretic = no",
    "You are excommunicated and can issue a declaration of repentance to the head of your church. It can be done every four years.",
    first=True, timers=["m:asked_repentance_from_sins_cooldown"])

add("jews", "rlm", "Welcome the Jews", "realm_decisions.txt welcome_jews",
    f"{mod('expelled_jewish')} NOT = {{ religion_group = jewish_group }} NOT = {{ government = order_government }}",
    mod("expelled_jews_timer"),
    "prisoner = no",
    "Twenty years have passed since the Jews were expelled from your realm: you can welcome them back.",
    timers=["m:expelled_jews_timer"])

HELP_FLAGS = (f"{under('refused_any_help_with_titles', 712)} {under('getting_help_with_titles', 800)} "
              f"{under('has_been_proposed_about_titles', 14)}")

add("helpl", "rlm", "Offer to Help with Liege Titles", "councillor_decision.txt help_liege_manage_titles",
    f"is_councillor = yes {LIEGE} liege = {{ is_nomadic = no }} NOT = {{ trait = slothful }} "
    "OR = { has_job_title = job_chancellor has_job_title = job_treasurer has_job_title = job_spiritual }",
    f"liege = {{ OR = {{ NOT = {{ over_max_demesne_size = 4 }} {HELP_FLAGS} }} }}",
    "NOT = { had_character_flag = { flag = proposed_to_help_liege_with_titles days = 730 } }",
    "Your liege holds far more titles than they can manage: as a councillor you can offer to help hand them out.",
    first=True)

add("helpme", "rlm", "Ask for Help with Managing your Titles", "councillor_decision.txt ask_help_to_manage_titles",
    "is_ruler = yes is_nomadic = no",
    f"NOT = {{ over_max_demesne_size = 4 }} {HELP_FLAGS}",
    "job_chancellor = { is_alive = yes }",
    "You hold far more titles than you can manage: you can ask your chancellor to help hand them out.",
    first=True, timers=["f:getting_help_with_titles"])

add("crown", "rlm", "Organize a Coronation Ceremony", "HF_coronation_decisions.txt prepare_coronation_ceremony",
    f'{dlc("Holy Fury")} age = 11 is_feudal = yes is_landed = yes higher_real_tier_than = DUKE is_vice_royalty = no '
    "OR = { religion = catholic religion = fraticelli } "
    "NOR = { trait = crowned_by_priest trait = crowned_by_bishop trait = crowned_by_pope trait = crowned_by_myself "
    "trait = crowned_by_priest_rd trait = crowned_by_bishop_rd trait = crowned_by_pope_rd government = order_government }",
    f"{mod('coronation_request_cooldown')} has_character_flag = flag_preparing_coronation "
    "has_character_flag = flag_antipope_for_coronation has_character_flag = flag_excommunicated_for_coronation has_character_flag = flag_pepin_for_coronation",
    "rmd_is_free_trigger = yes OR = { war = no check_variable = { which = uncrowned_count value = 30 } } "
    "OR = { age = 16 is_adult = yes trait = ambitious trait = quick trait = genius trait = willful } "
    "OR = { age = 16 is_adult = yes has_regent = no any_vassal = { has_minor_title = title_regent opinion = { who = liege value = 0 } } "
    "any_courtier = { has_minor_title = title_regent opinion = { who = liege value = 0 } } } "
    "OR = { NOT = { real_tier = EMPEROR } lower_real_tier_than = EMPEROR NOT = { trait = excommunicated } NOT = { has_law = investiture_law_0 } "
    "has_law = investiture_law_1 } "
    "OR = { religion_head = { religion = ROOT OR = { has_landed_title = k_papal_state has_landed_title = d_fraticelli } "
    "NOT = { block_general_event_trigger = yes } } "
    "AND = { OR = { NOT = { tier = EMPEROR } primary_title = { has_law = investiture_law_1 } } "
    "any_realm_character = { NOT = { block_general_event_trigger = yes } is_theocracy = yes religion = ROOT any_liege = { character = ROOT } } } }",
    "You are not yet crowned and can look for a priest to crown you. After a refusal you can ask again in five months.",
    first=True, timers=["m:coronation_request_cooldown"])

add("baptism", "rlm", "Request Mass Conversion", "HF_baptism_decisions.txt request_sponsored_baptism",
    f'{dlc("Holy Fury")} is_tribal = yes religion_group = pagan_group NOT = {{ is_reformed_religion = yes }}',
    f"{mod('baptism_request_cooldown')} has_character_flag = flag_converting_baptism",
    "independent = yes prisoner = no war = no has_regent = no prestige = 500 NOT = { trait = incapable } "
    "NOT = { has_character_flag = ai_flag_refuse_conversion } "
    "primary_title = { OR = { has_law = tribal_organization_2 has_law = tribal_organization_3 has_law = tribal_organization_4 } }",
    "You can ask another ruler to sponsor your baptism again, with at least 500 prestige, while at peace.",
    timers=["m:baptism_request_cooldown"])

add("teuton", "rlm", "Ask Teutons for Help", "HFP_holy_order_decisions.txt ask_teutonic_for_help_teutonic",
    "has_global_flag = northern_crusades_active is_heretic = no "
    "OR = { religion = catholic religion = cathar religion = fraticelli religion = waldensian religion = lollard } "
    "NOR = { has_global_flag = northern_crusade_failure has_character_flag = northern_crusade_asked_for_help }",
    mod("northern_crusade_targeted_decision_cooldown"),
    "independent = yes piety = 200 any_demesne_title = { higher_tier_than = DUKE "
    "OR = { region = world_europe_north region = custom_eastern_baltic region = custom_russia } } "
    "any_independent_ruler = { OR = { has_landed_title = d_teutonic_order has_landed_title = k_teutonic_state } religion = ROOT "
    "NOT = { any_war = { using_cb = northern_crusade_war } } }",
    "You can ask the Teutonic Order to turn on a pagan ruler of the north again, for 200 piety.",
    timers=["m:northern_crusade_targeted_decision_cooldown"])

add("advent", "rlm", "Negotiate with an Adventurer", "jd_decisions.txt negotiate_with_adventurer",
    "independent = yes",
    mod("adventurer_negotiate_cd"),
    "higher_tier_than = DUKE any_independent_ruler = { has_character_flag = raiding_adventurer "
    "OR = { location = { county = { holder_scope = { top_liege = { character = ROOT } } } } "
    "any_unit = { location = { county = { holder_scope = { top_liege = { character = ROOT } } } } } } }",
    "An adventurer is raiding your realm and you can negotiate with them again. It can be done once a year.",
    timers=["m:adventurer_negotiate_cd"])

add("adopt", "rlm", "Adopt Religion", "HL_clan_decisions.txt adopt_faith",
    f'{dlc("Horse Lords")} is_adult = yes is_nomadic = yes',
    mod("adopted_faith_timer"),
    "prisoner = no piety = 50 NOT = { trait = incapable }",
    "You can adopt the religion of another clan again, for 50 piety. It can be done every ten years.",
    timers=["m:adopted_faith_timer"])

add("branch", "rlm", "Change Pagan Branch", "HF_religious_decisions.txt change_pagan_branch_decision",
    "is_adult = yes has_religion_feature = religion_no_leader "
    "OR = { trait = pagan_branch_1 trait = pagan_branch_2 trait = pagan_branch_3 trait = pagan_branch_4 } "
    "NOR = { has_character_flag = flag_picking_branch has_character_flag = flag_changed_branch }",
    mod("picked_pagan_branch_cooldown"),
    "prisoner = no NOT = { trait = incapable }",
    "Five years have passed since you chose the branch of your faith: you can change it, once in your life.",
    timers=["m:picked_pagan_branch_cooldown"])

PILLARS = {f if f in ("aztec", "bon") else f"{f}_pagan": f for f in (
    "norse", "tengri", "slavic", "baltic", "finnish", "west_african", "aztec", "bon", "zun", "hellenic")}

add("pillar", "rlm", "Build Great Pillar", "HF_religious_decisions.txt tribal_build_great_pillar",
    f'{dlc("Holy Fury")} is_tribal = yes is_reformed_religion = no higher_tier_than = COUNT '
    f"OR = {{ {' '.join(f'religion = {r}' for r in PILLARS)} }}",
    mod("recently_destroyed_great_pillar_cooldown"),
    "independent = yes wealth = 350 piety = 150 NOR = { " + " ".join(
        f"AND = {{ religion = {r} any_realm_province = {{ has_province_flag = flag_great_pillar_{f} }} }}" for r, f in PILLARS.items()) + " } "
    f"capital_scope = {{ religion = ROOT NOR = {{ {' '.join(f'has_province_flag = flag_great_pillar_{f}' for f in PILLARS.values())} }} }}",
    "Thirty years have passed since your great pillar was torn down: you can build a new one in your capital, for 350 gold and 150 piety.",
    timers=["m:recently_destroyed_great_pillar_cooldown"])

add("prosper", "rlm", "See the Realm Prosper", "00_ambitions.txt obj_see_the_realm_prosper",
    f'{dlc("Reapers")} is_landed = yes higher_tier_than = BARON is_nomadic = no liege = {{ is_nomadic = no }}',
    mod("prosper_ambition_timer"),
    "any_realm_province = { any_province_holding = { OR = { holding_type = city holding_type = castle holding_type = tribal } } "
    "NOR = { has_province_modifier = depopulated_1 has_province_modifier = depopulated_2 has_province_modifier = depopulated_3 } } "
    "independent = yes war = no is_adult = yes is_inaccessible_trigger = no NOT = { trait = incapable } NOT = { has_ambition = obj_see_the_realm_prosper }",
    "You can take the ambition to see your realm prosper again, while at peace.",
    timers=["m:prosper_ambition_timer"])

FACTIONS = ("antiking", "council_power", "independence", "lower_CA", "lower_TO", "powerful_vassal_takeover",
            "succ_feudal_elective", "succ_gavelkind", "succ_primogeniture", "succ_seniority")

add("faction", "rlm", "Faction Demands", "vanilla/common/objectives/00_factions.txt",
    LIEGE,
    mod(*[f"faction_{f}_ultimatum_timer" for f in FACTIONS]),
    "rmd_is_free_trigger = yes",
    "Ten years have passed since your last failed revolt: you can press that faction's demand again.",
    timers=["m:faction_independence_ultimatum_timer"])

add("loanjew", "rlm", "Repay the Jewish Merchants", "minor_decisions.txt repay_money_jews",
    f'{dlc("Sons of Abraham")} {mod("borrowed_from_jews")} NOT = {{ {mod("expelled_jewish")} }}',
    "",
    "OR = { NOT = { any_owned_bloodline = { has_bloodline_flag = jewish_saintly_bloodline } } wealth = 300 } "
    "OR = { any_owned_bloodline = { has_bloodline_flag = jewish_saintly_bloodline } wealth = 350 }",
    "You have enough gold to repay the loan you took from the Jewish merchants.",
    first=True)

add("loanisr", "rlm", "Repay the Banks of Israel", "HFP_minor_decisions.txt repay_money_jewish_special",
    mod("borrowed_from_jews_special"),
    "",
    "wealth = 600",
    "You have enough gold to repay the 600 gold you owe the Banks of Israel.",
    first=True)

add("loanrad", "rlm", "Repay the Radhanites", "jd_jewish_decisions.txt repay_money_radhanites",
    mod("borrowed_from_radhanites"),
    "",
    "wealth = 200",
    "You have enough gold to repay the 200 gold you owe the Radhanites.",
    first=True)

add("loanass", "rlm", "Repay the Assassins", "mnm_society_decisions.txt assassins_pay_debt",
    f'{dlc("Mystics")} {mod("assassins_debt")} NOT = {{ has_character_flag = block_payback }}',
    "",
    "any_society_member = { is_society_grandmaster = yes society_member_of = the_assassins } "
    "OR = { " + " ".join(f"AND = {{ is_variable_equal = {{ which = assassins_debt value = {n} }} wealth = {n} }}" for n in (50, 250, 500)) + " }",
    "You have enough gold to pay back your debt to the Assassins.",
    first=True)

add("meddle", "rlm", "Dynastic Meddling", "HF_bloodline_decisions.txt dynastic_meddling",
    bloodline("bloodline_dynastic_meddling"),
    mod("dynastic_meddling_cooldown"),
    "prisoner = no NOT = { trait = incapable } age = 40 piety = 0",
    "Your bloodline lets you meddle in a relative's life. It can be done every five years.",
    first=True, timers=["m:dynastic_meddling_cooldown"])

add("obfus", "rlm", "Obfuscate", "HF_bloodline_decisions.txt murder_deflection_decision",
    bloodline("bloodline_murder_deflection"),
    mod("deflection_decision_cooldown"),
    "prisoner = no NOT = { trait = incapable } intrigue = 8 OR = { trait = kinslayer trait = familial_kinslayer trait = dynastic_kinslayer "
    f"trait = tribal_kinslayer {mod('known_murderer', 'vicious_rumors', 'vicious_rumors_2')} }}",
    "Your bloodline lets you cast doubt on the crimes you are known for. It can be done every ten years.",
    first=True, timers=["m:deflection_decision_cooldown"])

add("drill", "rlm", "Drill Troops", "HF_bloodline_decisions.txt drill_troops_decision",
    bloodline("bloodline_drill") + " is_landed = yes higher_tier_than = BARON",
    mod("drill_troops_cooldown"),
    "prestige = 50",
    "Your bloodline lets you drill your troops, for 50 prestige. It can be done every ten years.",
    first=True, timers=["m:drill_troops_cooldown"])

add("endear", "rlm", "Endear Realm", "HF_bloodline_decisions.txt endearing_noblemen_decision",
    bloodline("bloodline_endearing") + " is_landed = yes higher_tier_than = BARON",
    mod("endearing_noblemen_cooldown"),
    "prisoner = no prestige = 50",
    "Your bloodline lets you endear yourself to the realm, for 50 prestige. It can be done every ten years.",
    first=True, timers=["m:endearing_noblemen_cooldown"])

add("dissolv", "rlm", "Dissolve Factions", "HF_bloodline_decisions.txt dissolve_factions_decision",
    bloodline("bloodline_dismantle_factions") + " is_landed = yes higher_tier_than = BARON",
    mod("dismantle_factions_cooldown"),
    "prestige = 500 piety = 250 any_vassal = { in_faction = yes }",
    "Your vassals plot in factions, and your bloodline lets you dissolve them, for 500 prestige and 250 piety. It can be done every ten years.",
    first=True, timers=["m:dismantle_factions_cooldown"])

add("melior", "rlm", "Inspire Meliorism", "HF_religious_decisions.txt stable_attribute_improvement_decision",
    f'{dlc("Holy Fury")} is_adult = yes OR = {{ has_religion_feature = religion_stable has_religion_feature = religion_feature_slavic has_religion_feature = religion_feature_finnish }}',
    mod("stable_attribute_improvement_cooldown"),
    "prisoner = no is_incapable = no piety = 150",
    "Your faith lets you inspire someone at court, or yourself, to better their skills, for 150 piety. It can be done every five years.",
    first=True, timers=["m:stable_attribute_improvement_cooldown"])

# --- China (vanilla/decisions/jd_grace_decisions.txt unless noted; its FROM is the player) --------

CHINA = f'{dlc("Jade Dragon")} is_landed = yes mercenary = no holy_order = no'
CHINA_OPEN = "rmd_can_deal_with_china_trigger = yes"
TURMOIL = "OR = { has_status = china_unrest has_status = china_civil_war has_status = china_mongol_invasion has_status = china_jurchen_invasion }"

add("cgift", "chn", "Send Gift to the Emperor", "jd_grace_decisions.txt chinese_grace_send_gift",
    CHINA, mod("chinese_grace_send_gift_timer"),
    f"{CHINA_OPEN} scaled_wealth = {{ value = 4 min = 500 }}",
    "You can send a gift of gold to the Emperor of China again: 500 gold or more, growing with your income. It can be done every fifteen years.",
    timers=["m:chinese_grace_send_gift_timer"])

for key, name, who, decision in (("ceunuch", "Send a Eunuch to China", "a eunuch", "eunuch"),
                                 ("cconcub", "Send a Concubine to China", "a concubine", "concubine")):
    add(key, "chn", name, f"jd_grace_decisions.txt chinese_grace_offer_{decision}",
        CHINA, mod(f"chinese_grace_send_{decision}_timer"), CHINA_OPEN,
        f"You can offer the Emperor of China {who} from your court again. It can be done every twenty years.",
        timers=[f"m:chinese_grace_send_{decision}_timer"])

add("ccommdr", "chn", "Send a Commander to China", "jd_grace_decisions.txt chinese_grace_offer_commander",
    CHINA,
    f"{mod('chinese_grace_send_commander_timer')} NOT = {{ offmap_china = {{ {TURMOIL} }} }}",
    CHINA_OPEN,
    "China is in turmoil and the Emperor would welcome a gifted commander from your court. One can be sent every twenty years.",
    first=True, timers=["m:chinese_grace_send_commander_timer"])

add("crelief", "chn", "Launch a Relief Expedition", "jd_grace_decisions.txt chinese_grace_send_relief",
    f"{CHINA} is_nomadic = no is_tribal = no",
    f"{mod('china_send_relief')} NOT = {{ offmap_china = {{ has_status = china_famine }} }}",
    CHINA_OPEN,
    "China suffers a famine and you can send a relief expedition. One can be sent every ten years.",
    first=True, timers=["m:china_send_relief"])

NEAR_CHINA = ("OR = { any_neighbor_independent_ruler = { has_landed_title = e_china_west_governor } "
              "any_neighbor_independent_ruler = { suzerain = { has_landed_title = e_china_west_governor } } "
              "any_realm_province = { region = custom_chinese_invasion_target_region } "
              "any_realm_province = { port = yes region = world_india } }")

add("ctribut", "chn", "Become Tributary of China", "jd_grace_decisions.txt chinese_grace_become_tributary",
    CHINA,
    f"{mod('chinese_grace_tributary_timer')} has_character_flag = asked_to_become_tributary",
    f"{CHINA_OPEN} independent = yes war = no is_tributary = no NOT = {{ tier = EMPEROR }} {NEAR_CHINA}",
    "Thirty years have passed: you can ask to become a tributary of China again.",
    timers=["m:chinese_grace_tributary_timer"])

add("cboon", "chn", "Request a Boon from China", "jd_grace_decisions.txt chinese_grace_doctor, chinese_artifact, chinese_siege_engineers, chinese_strategist, chinese_administrator, chinese_master_engineer, chinese_imperial_marriage, chinese_request_invasion, chinese_grace_peace_deal",
    CHINA, mod("jd_china_boon_cd"),
    f"{CHINA_OPEN} has_offmap_currency = {{ offmap = offmap_china value = 500 }}",
    "A year has passed since the Emperor's last favor: you can spend grace on another boon.",
    timers=["m:jd_china_boon_cd"])

add("ctrade", "chn", "Request Trade Contract", "jd_grace_decisions.txt chinese_silk_road_favored_status",
    CHINA, mod("chinese_imperial_trade_contract", "chinese_favored_in_trade"),
    f"{CHINA_OPEN} NOT = {{ {mod('jd_china_boon_cd')} }} has_offmap_currency = {{ offmap = offmap_china value = 2000 }} any_realm_province = {{ trade_route = silk_road }}",
    "Your imperial trade contract has run out: you can ask for a new one, for 2000 grace.",
    timers=["m:chinese_imperial_trade_contract"])

add("cpeace", "chn", "Request a Peace Deal", "jd_grace_decisions.txt chinese_grace_peace_deal",
    CHINA, mod("peace_deal_with_china"),
    f"{CHINA_OPEN} NOT = {{ {mod('jd_china_boon_cd')} }} independent = yes in_revolt = no NOT = {{ is_tributary = {{ type = offmap }} }} "
    "has_offmap_currency = { offmap = offmap_china value = 250 } NOT = { offmap_china = { has_policy = china_expansionist } }",
    "Your peace deal with China has run out: you can ask for a new one, for 250 grace.",
    timers=["m:peace_deal_with_china"])

add("craid", "chn", "Deal with China after Raiding", "jd_grace_decisions.txt chinese_grace_send_gift, chinese_grace_offer_eunuch, chinese_grace_offer_concubine, chinese_grace_offer_commander, chinese_grace_send_relief",
    CHINA, mod("china_raid_active", "china_raid_grace_cd"),
    CHINA_OPEN,
    "China has got over your last raid: you can seek the Emperor's grace, or raid again.",
    timers=["m:china_raid_grace_cd"])

add("cforce", "chn", "Force Open China", "jd_grace_decisions.txt china_force_to_open",
    CHINA, mod("china_force_open_cooldown"),
    f"rmd_is_free_trigger = yes independent = yes NOT = {{ is_tributary = {{ type = offmap }} }} {NEAR_CHINA} "
    "offmap_china = { has_policy = china_isolationist governor = { NOT = { character = ROOT } NOT = { war_with = ROOT } "
    "is_within_diplo_range = ROOT NOT = { any_war = { using_cb = force_open_china_cb } } } offmap_ruler = { NOT = { dynasty = ROOT } } }",
    "China has shut itself off, and enough time has passed since your last war to force it open: you can try again.",
    timers=["m:china_force_open_cooldown"])

add("cguard", "chn", "Raise Chinese Honor Guard", "jd_decisions.txt raise_chinese_honor_guard",
    f'{dlc("Jade Dragon")} is_landed = yes OR = {{ any_spouse = {{ has_character_flag = chinese_honor_guard }} any_consort = {{ has_character_flag = chinese_honor_guard }} '
    "any_courtier = { is_landed = no dynasty = ROOT liege = { character = ROOT } OR = { any_spouse = { has_character_flag = chinese_honor_guard } any_consort = { has_character_flag = chinese_honor_guard } } } }",
    f"{mod('jd_chinese_honor_guard_timer')} has_earmarked_regiments = honor_guard NOT = {{ {IN_WAR} }}",
    "prisoner = no",
    "You are at war and can raise the Chinese honor guard.",
    first=True, timers=["m:jd_chinese_honor_guard_timer"])

add("cregim", "chn", "Raise Chinese Regiment", "jd_decisions.txt raise_chinese_regiment",
    f'{dlc("Jade Dragon")} is_landed = yes is_tributary = {{ type = offmap }}',
    f"{mod('jd_chinese_regiment_timer')} has_earmarked_regiments = chinese_regiment "
    "war = no NOT = { any_war = { any_defender = { character = ROOT is_primary_war_defender = yes } } } "
    "NOT = { any_war = { any_attacker = { is_primary_war_attacker = yes NOT = { is_tributary = { type = offmap } } } } }",
    "offmap_china = { NOR = { has_status = china_unrest has_status = china_plague has_status = china_famine has_status = china_civil_war "
    "has_status = china_mongol_invasion has_status = china_jurchen_invasion } }",
    "You are defending your realm as a tributary of China and can raise a Chinese regiment.",
    first=True, timers=["m:jd_chinese_regiment_timer"])

# --- Societies (vanilla/decisions/mnm_*.txt and hf_warrior_lodge_decisions.txt) --------------------

MINOR, MEDIUM, MAJOR = (f"has_society_currency_{n}_trigger = yes" for n in ("minor", "medium", "major"))
DEVIL = f'{dlc("Mystics")} is_devil_worshiper_trigger = yes'
HERMETIC = f'{dlc("Mystics")} society_member_of = hermetics'
LODGE = f'{dlc("Holy Fury")} is_adult = yes'

add("rankup", "soc", "Request to Rank Up", "mnm_society_decisions.txt request_to_rank_up_within_society",
    "is_in_society = yes NOT = { society_rank >= 4 } "
    "NOT = { AND = { society_rank >= 3 OR = { society_member_of = the_assassins is_devil_worshiper_trigger = yes } } }",
    f"has_character_flag = has_sent_request_to_rank_up has_character_flag = rank_up_blocked {mod('lost_rank_up_duel_cooldown')} "
    "NOT = { days_at_current_society_rank >= 1095 }",
    "any_society_member = { is_society_grandmaster = yes same_society_as = ROOT } "
    "OR = { NOT = { any_society_member = { count = 4 society_rank >= 4 } } any_society_member = { ai = yes prisoner = no society_rank >= 4 "
    "NOR = { trait = incapable has_character_flag = call_to_legend_active } } } "
    "days_in_society >= 366 rmd_has_society_virtues_trigger = yes OR = { AND = { NOT = { society_rank >= 2 } society_currency >= 750 } "
    "AND = { society_rank >= 2 NOT = { society_rank >= 3 } society_currency >= 1000 } society_currency >= 2000 }",
    "You have served your society for three years at this rank and earned enough standing: you can ask to be raised to the next one.",
    first=True, timers=["m:lost_rank_up_duel_cooldown"])

add("famil", "soc", "Summon Familiar", "mnm_devil_worshipers_decisions.txt devil_worshipers_summon_familiar",
    f"{DEVIL} society_rank >= 2", mod("summon_familiar_cooldown"),
    f"prisoner = no NOT = {{ trait = incapable }} {MAJOR}",
    "You can summon a familiar, for 500 dark power. It can be done every five years.",
    first=True, timers=["m:summon_familiar_cooldown"])

add("divorce", "soc", "Dark Divorce", "mnm_devil_worshipers_decisions.txt devil_worshipers_dark_divorce",
    f"{DEVIL} society_rank >= 3 is_married = yes", mod("recently_did_dark_divorce"),
    f"prisoner = no NOT = {{ trait = incapable }} {MINOR}",
    "You can end a marriage by dark means again, for 150 dark power. It can be done every two years.",
    timers=["m:recently_did_dark_divorce"])

add("heal", "soc", "Dark Healing", "mnm_society_decisions.txt devil_worshipers_dark_healing",
    f"{DEVIL} society_rank >= 3", f"{mod('dark_healing_recent')} has_character_flag = dark_healing_in_effect",
    f"{MEDIUM} OR = {{ has_disease_trigger = yes has_symptom_trigger = yes has_injury_trigger = yes is_maimed_trigger = yes "
    "trait = infirm trait = mangled trait = eunuch trait = blinded trait = incapable }",
    "You are in poor health and can heal yourself by dark means again, for 300 dark power. It can be done every year.",
    timers=["m:dark_healing_recent"])

add("scry", "soc", "Perform Scrying", "mnm_hermetics_decisions.txt hermetics_perform_scrying",
    f"{HERMETIC} society_rank >= 2", f"{mod('scrying_cooldown')} has_an_omen_modifier_trigger = yes", MINOR,
    "You can look into the future again, for 150 society influence. It can be done every year.",
    first=True, timers=["m:scrying_cooldown"])

add("stars", "soc", "Invite to Stargazing", "mnm_hermetics_decisions.txt invite_hermetic_to_stargazing",
    f"{HERMETIC} is_adult = yes", mod("stargazing_timer", "inviting_to_stargazing"),
    "rmd_is_free_trigger = yes war = no NOT = { trait = blinded }",
    "You can invite a fellow Hermetic to a night of stargazing again. It can be done every three years.",
    timers=["m:stargazing_timer"])

add("ingred", "soc", "Acquire Ingredients", "mnm_hermetics_decisions.txt hermetics_acquire_ingredients_decision",
    HERMETIC, mod("acquire_ingredients_decision_cooldown_timer"),
    "rmd_is_free_trigger = yes is_adult = yes any_courtier_or_vassal = { liege = { character = ROOT } has_minor_title = title_hermetics_apprentice } "
    "NOT = { any_artifact = { count = 5 has_artifact_flag = ingredient } }",
    "You can take your apprentice on a trip to gather rare ingredients. It can be done every five years.",
    first=True, timers=["m:acquire_ingredients_decision_cooldown_timer"])

add("theorem", "soc", "Write a Theorem Paper", "mnm_hermetics_decisions.txt hermetics_write_theory_paper",
    HERMETIC, mod("write_theory_paper_decision_cooldown_timer"),
    "rmd_is_free_trigger = yes",
    "You can write a theorem paper for your peers to review. It can be done every five years.",
    first=True, timers=["m:write_theory_paper_decision_cooldown_timer"])

add("debate", "soc", "Hold a Grand Debate", "mnm_hermetics_decisions.txt hermetic_grand_debate",
    f"{HERMETIC} is_adult = yes society_rank >= 4",
    "AND = { has_global_flag = holding_grand_debate NOT = { had_global_flag = { flag = holding_grand_debate days = 150 } } } "
    "AND = { has_global_flag = held_grand_debate NOT = { had_global_flag = { flag = held_grand_debate days = 3650 } } }",
    "rmd_is_free_trigger = yes wealth = 100 prestige = 400",
    "Ten years have passed since the last one: you can hold a grand debate for the whole Hermetic Society, for 100 gold and 400 prestige.",
    first=True)

add("penance", "soc", "Do Penance", "mnm_society_decisions.txt monastic_order_penance",
    f'{dlc("Mystics")} is_christian_monastic_member_trigger = yes has_quest = quest_monastic_order_penance',
    f"{mod('doing_penance')} {under('holy_seclusion_timer', 1000)}",
    "is_inaccessible_trigger = no",
    "Your order asks you to do penance, and enough time has passed since you were last in seclusion.",
    first=True, timers=["f:holy_seclusion_timer"])

add("meditat", "soc", "Begin Secluded Meditation", "mnm_society_decisions.txt monastic_order_meditation",
    f'{dlc("Mystics")} OR = {{ society_member_of = monastic_order_stoics is_dharmic_monastic_member_trigger = yes }} has_quest = quest_monastic_order_meditation',
    f"{mod('in_meditation')} {under('holy_seclusion_timer', 1000)}",
    "is_inaccessible_trigger = no",
    "Your order asks you to meditate, and enough time has passed since you were last in seclusion.",
    first=True, timers=["f:holy_seclusion_timer"])

add("charity", "soc", "Donate to Charity", "mnm_society_decisions.txt monastic_orders_donate_to_charity",
    f'{dlc("Mystics")} is_monastic_member_trigger = yes NOT = {{ society_member_of = monastic_order_stoics }}',
    f"AND = {{ {mod('recently_donated_to_charity')} NOT = {{ has_quest = quest_monastic_order_donate_to_charity }} }} has_character_flag = donate_to_charity_cooldown",
    "wealth = 100",
    "You can donate to charity in the name of your order again, for 100 gold.",
    first=True, timers=["m:recently_donated_to_charity"])

add("ascetic", "soc", "Invite Holy Ascetic", "mnm_monastic_order_decisions.txt monastic_orders_invite_ascetic",
    f'{dlc("Mystics")} is_monastic_member_trigger = yes society_rank >= 3',
    f"{mod('recently_invited_ascetic')} has_character_flag = ascetic_arriving",
    f"is_inaccessible_trigger = no {MEDIUM}",
    "You can invite a holy ascetic of your order to court, for 300 society influence. It can be done every year.",
    first=True, timers=["m:recently_invited_ascetic"])

add("recruit", "soc", "Recruit to your Society", "mnm_society_decisions.txt assassins_recruit, satanists_recruit, trollcrafters_recruit, cult_of_kali_recruit, cold_ones_recruit, plaguebringers_recruit, vodouns_recruit, bacchants_recruit",
    f'{dlc("Mystics")} is_adult = yes OR = {{ society_member_of = the_assassins is_devil_worshiper_trigger = yes }}',
    mod("recruitment_delay_timer", "recruitment_timer"),
    "rmd_is_free_trigger = yes",
    "You can try to win someone over to your secret society again.",
    timers=["m:recruitment_delay_timer"])

add("ceremon", "soc", "Prepare Secret Ceremony", "mnm_secret_religious_societies_decisions.txt secret_religions_conduct_secret_ceremony",
    "society_member_of = secret_religious_cult has_quest = quest_secret_religions_conduct_secret_ceremony",
    under("conduct_secret_ceremony_timer", 1000),
    "rmd_is_free_trigger = yes",
    "Your secret community asks for a ceremony, and enough time has passed since the last one.",
    first=True, timers=["f:conduct_secret_ceremony_timer"])

add("blend", "soc", "Blend In", "mnm_secret_religious_societies_decisions.txt secret_religions_blend_in",
    "society_member_of = secret_religious_cult has_quest = quest_secret_religions_societies_blend_in",
    f"{mod('attempting_to_blend_in')} {under('blending_in_timer', 1000)}",
    "rmd_is_free_trigger = yes",
    "Your secret community asks you to blend in, and enough time has passed since you last did.",
    first=True, timers=["f:blending_in_timer"])

add("joinlod", "soc", "Join a Warrior Lodge", "vanilla/common/societies/00_societies.txt",
    f'{dlc("Holy Fury")} is_adult = yes is_in_society = no',
    mod("warrior_lodge_failed_joining_cd"),
    "rmd_is_free_trigger = yes",
    "Ten years have passed since a warrior lodge turned you down: you can try to join one again.",
    timers=["m:warrior_lodge_failed_joining_cd"])

add("legend", "soc", "Legendary Gathering", "hf_warrior_lodge_decisions.txt warrior_lodge_legendary_gathering",
    f"{LODGE} {lodge()} society_rank >= 4",
    "NOT = { society = { OR = { NOT = { has_flag = used_legendary_gathering } had_flag = { flag = used_legendary_gathering years = 100 } } } } "
    "AND = { society_has_active_progress = yes NOT = { society = { had_flag = { flag = used_legendary_gathering years = 100 } } } }",
    f"is_inaccessible_trigger = no {MAJOR}",
    "You can call a legendary gathering of your lodge, for 500 society influence. A lodge holds one in a hundred years.",
    first=True)

add("warsac", "soc", "War Sacrifice", "hf_warrior_lodge_decisions.txt warrior_lodge_war_sacrifice",
    f"{LODGE} {lodge()} society_rank >= 3",
    f"{mod('lodge_war_sacrifice_cooldown')} has_character_flag = flag_picking_war_sacrifice",
    f"rmd_is_free_trigger = yes {MEDIUM}",
    "You can make a war sacrifice to your lodge's gods, for 300 society influence. It can be done every ten years.",
    first=True, timers=["m:lodge_war_sacrifice_cooldown"])

add("steppe", "soc", "Call of the Steppes", "hf_warrior_lodge_decisions.txt warrior_lodge_tengri_call_of_the_steppe",
    f"{LODGE} {lodge('tengri')} society_rank >= 2 OR = {{ religion = tengri_pagan religion = tengri_pagan_reformed }}",
    f"AND = {{ is_nomadic = yes OR = {{ {mod('lodge_call_of_the_steppe_boost')} has_character_flag = flag_using_call_of_the_steppes }} }}",
    f"is_inaccessible_trigger = no {MINOR}",
    "You can send out the call of the steppes, for 150 society influence. A nomad can do it every ten years.",
    first=True, timers=["m:lodge_call_of_the_steppe_boost"])

add("trance", "soc", "Enter Battle Trance", "hf_warrior_lodge_decisions.txt warrior_lodge_zun_battle_trance",
    f"{LODGE} {lodge('zun')} society_rank >= 2 OR = {{ religion = zun_pagan religion = zun_pagan_reformed }}",
    f"{mod('lodge_zun_battle_trance_1', 'lodge_zun_battle_trance_2', 'lodge_zun_battle_trance_3')} has_character_flag = flag_picking_battle_trance",
    f"is_inaccessible_trigger = no NOT = {{ trait = incapable }} {MINOR}",
    "Your last battle trance has worn off: you can enter another, for 150 society influence.",
    first=True, timers=["m:lodge_zun_battle_trance_1"])

add("ukko", "soc", "Summon Warriors of Ukko", "hf_warrior_lodge_decisions.txt warrior_lodge_suomenusko_summon_warriors",
    f"{LODGE} {lodge('finnish')} society_rank >= 3 OR = {{ religion = finnish_pagan religion = finnish_pagan_reformed }}",
    f"{mod('lodge_summon_warriors_cooldown')} war = no",
    f"is_inaccessible_trigger = no {MEDIUM}",
    "You are at war and can summon the warriors of Ukko, for 300 society influence. It can be done once a war.",
    first=True, timers=["m:lodge_summon_warriors_cooldown"])

add("stand", "soc", "Stand Together", "hf_warrior_lodge_decisions.txt warrior_lodge_slavic_stand_together",
    f"{LODGE} {lodge('slavic')} society_rank >= 2 OR = {{ religion = slavic_pagan religion = slavic_pagan_reformed }}",
    f"{mod('lodge_slavic_stand_together_cooldown')} war = no",
    f"is_inaccessible_trigger = no {MEDIUM} any_society_member = {{ is_ruler = no religion = ROOT "
    "NOR = { host = { character = ROOT } host = { ai = no } is_heir = ROOT trait = incapable is_inaccessible_trigger = yes in_command = yes "
    "has_minor_title = title_commander has_job_title = job_marshal } }",
    "You are at war and can ask your lodge to stand together with you, for 300 society influence. It can be done once a war.",
    first=True, timers=["m:lodge_slavic_stand_together_cooldown"])

add("fetish", "soc", "Create Fetish", "hf_warrior_lodge_decisions.txt warrior_lodge_west_african_create_fetish",
    f"{LODGE} {lodge('west_african')} society_rank >= 4 OR = {{ religion = west_african_pagan religion = west_african_pagan_reformed }} "
    "OR = { NOT = { any_artifact = { has_artifact_flag = mask } } NOT = { any_artifact = { has_artifact_flag = totem } } }",
    "has_character_flag = flag_ordered_fetish_creation",
    f"is_inaccessible_trigger = no NOT = {{ trait = incapable }} {MAJOR}",
    "You can have your lodge's shamans make a fetish, for 500 society influence.",
    first=True)

for n, a in enumerate(ACTIONS):
    a.id = 100 + n


# How the in-game tests make a ruler fit an action nobody fits at the test's date: key -> (who may
# be changed, effects on them, effects that undo what the whole world would notice). Each is tried
# on up to four rulers, vassals unless the action needs independence, and a festival again in its season;
# without the DLC an action needs, it still fits nobody and is reported as not checked. Rulers at peace,
# unless the row asks for a war. The generator also takes back a faith, a society, a
# focus, an ambition and the modifiers given here (with_undo).
# Effects are written as in vanilla/events: set_focus and make_tributary (jd_chinese_diplomacy_events,
# jd_grace_decision_events), add_ambition (HFP_crusade_flavour), join_society and create_bloodline
# (HF_saintly_bloodlines_events, HF_sainthood_events), society_rank_up (mnm_assassins_events), set_quest
# (mnm_monastic_orders_events, mnm_secret_religious_societies_events), religion
# (soa_misc_religious_events), set_secret_religion, remove_tributary (jd_chinese_status_and_policy_events),
# cancel_ambition (family_events), clear_focus (ze_education_trait_events), set_policy, set_status and
# set_offmap_flag (jd_chinese_status_and_policy_events, mongol_events), give_minor_title
# (mnm_hermetics_events), remove_title (muslim_honorary_titles_events); the bloodlines' types are in
# vanilla/common/bloodlines/02_earned_bloodlines.txt.
INDEPENDENT = "independent = yes"
FREE = "is_in_society = no"
VASSAL = "independent = no higher_tier_than = BARON is_nomadic = no liege = { is_nomadic = no }"


def modifier(name):
    return f"add_character_modifier = {{ name = {name} duration = -1 }}"


def member(society, rank=1, quest=""):
    up = f" society_rank_up = {rank - 1}" if rank > 1 else ""
    return f"join_society = {society}{up}" + (f" set_quest = {quest}" if quest else "")


def of_faith(religion, then):
    return f"religion = {religion} {then}"


def china(kind, now, usual):
    """China's status or policy changed for the moment of a test: (effects, undo)."""
    keep = " ".join(f"if = {{ limit = {{ has_{kind} = {v} }} set_offmap_flag = rmdtest_was_{v} }}" for v in usual)
    back = " ".join(f"if = {{ limit = {{ has_offmap_flag = rmdtest_was_{v} }} set_{kind} = {v} clr_offmap_flag = rmdtest_was_{v} }}"
                    for v in usual)
    return tuple(f'if = {{ limit = {{ has_dlc = "Jade Dragon" }} offmap_china = {{ {e} }} }}'
                 for e in (f"set_offmap_flag = no_{kind}_news {keep} set_{kind} = {now}", f"{back} clr_offmap_flag = no_{kind}_news"))


def without(*traits):
    """Traits taken away for the moment of a test: (effects, undo)."""
    return (" ".join(f"if = {{ limit = {{ trait = {t} }} set_character_flag = rmdtest_{t} remove_trait = {t} }}" for t in traits),
            " ".join(f"if = {{ limit = {{ has_character_flag = rmdtest_{t} }} add_trait = {t} clr_character_flag = rmdtest_{t} }}" for t in traits))


# Someone at another court who can help a lodge member out (warrior_lodge_slavic_stand_together).
IDLE = ("religion = slavic_pagan is_ruler = no is_adult = yes is_in_society = no prisoner = no in_command = no is_inaccessible_trigger = no is_married = no "
        "NOR = { trait = incapable has_minor_title = title_commander has_job_title = job_marshal }")
AT_WAR = "war = yes"   # and leading a side in it: the generator tries those one by one

NEAR_CHINA = "has_dlc = \"Jade Dragon\" is_feudal = yes capital_scope = { OR = { region = world_india region = world_steppe } }"
STATUSES = ("china_stable", "china_unrest", "china_civil_war", "china_golden_age", "china_famine", "china_plague")


SETUP = {
    "carous": ("", "set_focus = focus_carousing", ""),
    "seduce": ("", "set_focus = focus_seduction", ""),
    "spy": ("", "set_focus = focus_intrigue", ""),
    "observ": ("NOR = { trait = scholar trait = mystic }", "set_focus = focus_scholarship", ""),
    "duel": ("", "set_focus = focus_war", ""),
    "extort": ("is_feudal = yes higher_tier_than = BARON", "add_ambition = obj_build_a_war_chest", ""),
    "donate": (f"{VASSAL} liege = {{ NOT = {{ has_character_flag = ck2test_ruler }} }}",
               "liege = { add_ambition = obj_build_a_war_chest }", "liege = { cancel_ambition = yes }"),
    "askland": (f"{VASSAL} any_child = {{ is_heir = no is_female = no is_landed = no is_adult = yes prisoner = no "
                "NOR = { trait = incapable trait = eunuch is_ascetic_trigger = yes } liege = { character = PREVPREV } }", "add_ambition = obj_land_for_son", ""),
    "asktitl": (VASSAL, "add_ambition = obj_gain_any_title", ""),
    "askseat": (VASSAL, "add_ambition = obj_become_council_member", ""),
    "jews": ("religion_group = christian is_feudal = yes", modifier("expelled_jewish"), ""),
    "loanjew": ("religion_group = christian", modifier("borrowed_from_jews"), ""),
    "loanisr": ("religion_group = christian", modifier("borrowed_from_jews_special"), ""),
    "loanrad": ("religion_group = christian", modifier("borrowed_from_radhanites"), ""),
    "loanass": (f"{FREE} religion_group = muslim", modifier("assassins_debt") + " set_variable = { which = assassins_debt value = 50 } "
                + member("the_assassins") + " if = { limit = { NOT = { any_society_member = { is_society_grandmaster = yes society_member_of = the_assassins } } } "
                "set_society_grandmaster = yes }",
                "set_variable = { which = assassins_debt value = 0 }"),
    "baptism": (f"{INDEPENDENT} is_tribal = yes religion_group = pagan_group is_reformed_religion = no "
                "primary_title = { OR = { has_law = tribal_organization_0 has_law = tribal_organization_1 } }",
                " ".join(f"if = {{ limit = {{ primary_title = {{ has_law = tribal_organization_{n} }} }} set_character_flag = rmdtest_law_{n} }}"
                         for n in (0, 1)) + " primary_title = { add_law = tribal_organization_2 }",
                # one step at a time: each law takes back what the one above it gave the council
                "primary_title = { add_law = tribal_organization_1 } if = { limit = { has_character_flag = rmdtest_law_0 } "
                "primary_title = { add_law = tribal_organization_0 } } clr_character_flag = rmdtest_law_0 clr_character_flag = rmdtest_law_1"),
    "passov": ("is_feudal = yes", "religion = jewish", ""),
    "zun": ("is_feudal = yes", "religion = zun_pagan", ""),
    "temple": ("is_feudal = yes higher_tier_than = BARON", "religion = hellenic_pagan", ""),
    "uzgav": ("is_feudal = yes", "religion = baltic_pagan", ""),
    "sadeh": ("is_feudal = yes", "religion = zoroastrian", ""),
    "blood": (f"{INDEPENDENT} is_feudal = yes higher_tier_than = COUNT NOT = {{ trait = bloodthirsty_gods_1 }}",
              "religion = aztec add_trait = bloodthirsty_gods_1", "remove_trait = bloodthirsty_gods_1"),
    "masssac": (f"{INDEPENDENT} is_feudal = yes higher_tier_than = COUNT {AT_WAR} NOR = {{ trait = cynical trait = bloodthirsty_gods_2 }}",
                "religion = aztec add_trait = bloodthirsty_gods_2", "remove_trait = bloodthirsty_gods_2"),
    "crown": ("religion = catholic is_feudal = yes higher_tier_than = DUKE",
              *without("crowned_by_priest", "crowned_by_bishop", "crowned_by_pope", "crowned_by_myself")),
    "meddle": ("", "create_bloodline = { type = event_family_bloodline_01 }", ""),
    "obfus": ("intrigue = 8", "create_bloodline = { type = pure_murder_bloodline_03 } " + modifier("known_murderer"),
              "remove_character_modifier = known_murderer"),
    "drill": ("higher_tier_than = BARON", "create_bloodline = { type = pure_war_bloodline_04 }", ""),
    "endear": ("higher_tier_than = BARON", "create_bloodline = { type = pure_peace_bloodline_03 }", ""),
    "dissolv": ("higher_tier_than = BARON", "create_bloodline = { type = hybrid_murder_peace_bloodline_01 }", ""),
    "ccommdr": (NEAR_CHINA, *china("status", "china_unrest", STATUSES)),
    "crelief": (NEAR_CHINA, *china("status", "china_famine", STATUSES)),
    "cforce": (f"{INDEPENDENT} is_tributary = no {NEAR_CHINA} any_realm_province = {{ port = yes region = world_india }}",
               *china("policy", "china_isolationist", ("china_open", "china_isolationist", "china_expansionist"))),
    "cguard": (f"is_married = yes {AT_WAR}", "random_spouse = { set_character_flag = chinese_honor_guard }",
               "any_spouse = { clr_character_flag = chinese_honor_guard }"),
    "cregim": (f"{INDEPENDENT} is_tributary = no {AT_WAR}", "if = { limit = { has_dlc = \"Jade Dragon\" } "
               "offmap_china = { governor = { make_tributary = { who = ROOT tributary_type = offmap } } } }",
               "if = { limit = { is_tributary = { type = offmap } } "
               "offmap_china = { governor = { ROOT = { remove_tributary = PREV } } } }"),
    "rankup": (f"{FREE} religion = catholic", member("hermetics"), ""),
    "scry": (f"{FREE} religion = catholic", member("hermetics", 2), ""),
    "stars": (f"{FREE} religion = catholic", member("hermetics"), ""),
    "ingred": (f"{FREE} religion = catholic any_courtier = {{ is_adult = yes prisoner = no }}", member("hermetics")
               + " random_courtier = { limit = { is_adult = yes prisoner = no } give_minor_title = title_hermetics_apprentice }",
               "any_courtier = { limit = { has_minor_title = title_hermetics_apprentice } remove_title = title_hermetics_apprentice }"),
    "theorem": (f"{FREE} religion = catholic", member("hermetics"), ""),
    "debate": (f"{FREE} religion = catholic", member("hermetics", 4), ""),
    "famil": (f"{FREE} religion = catholic", member("the_satanists", 2), ""),
    "divorce": (f"{FREE} religion = catholic is_married = yes", member("the_satanists", 3), ""),
    "heal": (f"{FREE} religion = catholic NOT = {{ trait = wounded }}", member("the_satanists", 3) + " add_trait = wounded",
             "remove_trait = wounded"),
    "recruit": (f"{FREE} religion = catholic", member("the_satanists"), ""),
    "penance": (f"{FREE} religion = catholic", member("monastic_order_benedictine", 1, "quest_monastic_order_penance"), ""),
    "charity": (f"{FREE} religion = catholic", member("monastic_order_benedictine"), ""),
    "ascetic": (f"{FREE} religion = catholic", member("monastic_order_benedictine", 3), ""),
    "meditat": (f"{FREE} religion = hindu", member("monastic_order_hindu", 1, "quest_monastic_order_meditation"), ""),
    "ceremon": (f"{FREE} religion = sunni", "set_secret_religion = shiite "
                + member("secret_religious_cult", 1, "quest_secret_religions_conduct_secret_ceremony"), ""),
    "blend": (f"{FREE} religion = sunni", "set_secret_religion = shiite "
              + member("secret_religious_cult", 1, "quest_secret_religions_societies_blend_in"), ""),
    "legend": (FREE, of_faith("norse_pagan", member("warrior_lodge_norse", 4)), ""),
    "warsac": (FREE, of_faith("norse_pagan", member("warrior_lodge_norse", 3)), ""),
    "steppe": (f"{FREE} is_nomadic = yes", of_faith("tengri_pagan", member("warrior_lodge_tengri", 2)), ""),
    "trance": (FREE, of_faith("zun_pagan", member("warrior_lodge_zun", 2)), ""),
    "ukko": (f"{FREE} {AT_WAR}", of_faith("finnish_pagan", member("warrior_lodge_finnish", 3)), ""),
    "stand": (f"{FREE} {AT_WAR}", of_faith("slavic_pagan", member("warrior_lodge_slavic", 2))
              + f" random_playable_ruler = {{ limit = {{ NOT = {{ character = ROOT }} any_courtier = {{ {IDLE} }} }} "
              f"random_courtier = {{ limit = {{ {IDLE} }} join_society = warrior_lodge_slavic "
              "set_character_flag = rmdtest_lodge } }",
              "any_society_member = { limit = { has_character_flag = rmdtest_lodge } "
              "leave_society = yes clr_character_flag = rmdtest_lodge }"),
    "fetish": (FREE, of_faith("west_african_pagan", member("warrior_lodge_west_african", 4)), ""),
}

# Whom a cooldown binds, where vanilla lets others act through it: key -> condition.
BOUND = {
    "steppe": "is_nomadic = yes",
    "charity": "NOT = { has_quest = quest_monastic_order_donate_to_charity }",
}

# With every DLC each action in SETUP has to find its ruler within the year (rmdtest.12), except these.
BY_CHANCE = {"dissolv": "needs a vassal in a faction"}

# Actions the in-game tests cannot make anyone ready for, and why; their conditions are checked by reading.
WONDER = "no effect builds a wonder's upgrade"
REFORMED = "needs a reformed pagan faith, which no effect makes"
UNTESTED = {
    "nerge": "needs the Ilkhanate, the Golden Horde or the Mongol Empire",
    "seclud": WONDER, "scary": WONDER, "drink": WONDER, "hero": WONDER, "fount": WONDER,
    "branch": REFORMED, "melior": REFORMED,
    "teuton": "needs the Teutonic Order, which is founded later",
    "advent": "needs an adventurer's army in a king's realm",
    "rankup": "needs a year in a society and three years at a rank",
}
