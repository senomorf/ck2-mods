"""Where Reminders' conditions differ from vanilla's on purpose, read by tools/gen/reminders_vanilla.py.

Each difference is a line as that script prints it, "+" for a condition only the mod has and "-" for
one only vanilla has, with the reason. A difference that is not listed fails the test, and so does a
listed one that is no longer there.
"""

from reminders_table import PILLARS

FREE = "a notice waits until you are free to act: rmd_is_free_trigger, also where vanilla leaves a part of it out"
BUSY = "+ NOT has_character_flag = do_not_disturb"
INCAPABLE = "+ NOT trait = incapable"
PRISONER = "+ NOT prisoner = yes"
AWAY = "+ NOT is_inaccessible_trigger = yes"

NEVER_SET = "vanilla asks for this flag and never sets it"
PARTNER = "depends on whom you pick"
LIEGE = "a decision taken on your liege; an independent ruler is their own"
OWN_LIEGE = "+ liege { NOT character = player }"
DLC = "the thing it needs comes with this DLC; without it the check can stop at once"
ONE_TARGET = "what vanilla asks of the target, and there is only this one to pick"
CHINA_ONLY = "the same, written for the player's scope: only China has tributaries of the type offmap"

# Compared only in part: what all the named decisions ask, since any one of them will do.
SHARED_ONLY = {
    "order": "twenty-one orders, each with its own faiths",
    "cboon": "nine boons, each with its own price and conditions",
    "craid": "five ways to seek grace, each with its own cooldown",
}

NOT_COMPARED = {
    "focus": "no decision: the game's own interface changes a focus, after the years in defines.lua",
    "faction": "no decision: factions press their demands through vanilla/common/objectives",
    "joinlod": "no decision: the game's own interface joins a society",
}

DIFFERENCES: dict[str, dict[str, str]] = {
    "diwali": {"- NOT has_character_flag = guest_diwali_feast_started": NEVER_SET},
    "kali": {"- NOT has_character_flag = guest_diwali_feast_started": NEVER_SET},
    "zun": {"- NOT has_character_flag = guest_zun_feast_started": NEVER_SET},
    "sadeh": {
        "- NOT has_character_flag = holding_sadah_feast": NEVER_SET,
        "- NOT has_character_flag = planning_sadah_feast": NEVER_SET,
        "- liege { NOT has_character_flag = holding_sadah_feast }": NEVER_SET,
    },
    "wargam": {
        "- wealth = 20": "the wargames cost 30",
        "+ wealth = 30": "the wargames cost 30",
    },
    "tourn": {"- NOT has_character_flag = epic_tournament": NEVER_SET},
    "furus": {"- NOT has_character_flag = epic_tournament_furusiyya": NEVER_SET},
    "carous": {
        "- NOT had_character_flag = { days = 90 flag = inviting_guests_to_party_timer }":
            "vanilla lets you invite more guests to the same party for 90 days; the notice is about the next party",
        "+ NOT has_character_flag = inviting_guests_to_party_timer": "the same",
        "+ NOT has_character_modifier = organizing_party": "the same",
        "+ NOT has_character_modifier = party_carousing": "the same",
    },
    "seduce": {
        "- OR { NOT is_child_of = target | religion = messalian | religion_group = zoroastrian_group }": PARTNER,
        "- OR { NOT father_even_if_dead { is_child_of = target } | religion = messalian | religion_group = zoroastrian_group }": PARTNER,
        "- OR { NOT mother_even_if_dead { is_child_of = target } | religion = messalian | religion_group = zoroastrian_group }": PARTNER,
    },
    "claimd": {
        "- NOT has_character_flag = claim_duel@PREV": PARTNER,
        "- has_strong_claim = target": PARTNER,
    },
    "gates": {"- NOT has_character_modifier = out_traveling": "part of is_inaccessible_trigger, which both ask"},
    "donate": {OWN_LIEGE: LIEGE},
    "askland": {OWN_LIEGE: LIEGE},
    "askseat": {OWN_LIEGE: LIEGE},
    "order": {"+ OR { has_dlc = Charlemagne | has_dlc = Sons of Abraham }": "every order asks for one of the two"},
    "advent": {
        "- OR { any_demesne_province { NOT has_province_modifier = nomad_agitation NOT is_capital = yes OR { NOT any_demesne_province "
        "{ port = yes } | port = yes | target { NOT is_seafarer = yes } } num_of_settlements = 1 } | any_vassal { any_demesne_province "
        "{ NOT has_province_modifier = nomad_agitation NOT is_capital = yes OR { NOT any_demesne_province { port = yes } | port = yes | "
        "target { NOT is_seafarer = yes } } num_of_settlements = 1 } } }":
            "a county to offer them, on the coast for a seafarer: depends on the adventurer",
        "+ any_independent_ruler { OR { any_unit { location { county { holder_scope { top_liege { character = player } } } } } | "
        "location { county { holder_scope { top_liege { character = player } } } } } has_character_flag = raiding_adventurer }":
            "what vanilla asks of the adventurer you pick: there has to be one",
    },
    "teuton": {
        "+ any_independent_ruler { NOT any_war { using_cb = northern_crusade_war } OR { has_landed_title = d_teutonic_order | "
        "has_landed_title = k_teutonic_state } religion = player }": ONE_TARGET,
    },
    "pillar": {
        "+ capital_scope { religion = player }": ONE_TARGET,
        **{f"+ capital_scope {{ NOT has_province_flag = flag_great_pillar_{f} }}": ONE_TARGET for f in PILLARS.values()},
    },
    "prosper": {"+ NOT has_ambition = obj_see_the_realm_prosper": "you have it already"},
    "meddle": {"- is_within_diplo_range = target": PARTNER},
    "melior": {
        "- OR { attribute_diff = { attribute = diplomacy character = target value = 1 } | attribute_diff = { attribute = intrigue "
        "character = target value = 1 } | attribute_diff = { attribute = learning character = target value = 1 } | attribute_diff = "
        "{ attribute = martial character = target value = 1 } | attribute_diff = { attribute = stewardship character = target value = 1 } "
        "| combat_rating_diff = { value = 1 who = target } }": PARTNER,
    },
    "cboon": {"+ has_offmap_currency = { offmap = offmap_china value = 500 }":
              "the price of an artifact, open to all; the two boons for 250 ask for more (no court physician, or independence)"},
    "cpeace": {
        "- NOT pays_tribute_to = offmap_china": CHINA_ONLY,
        "+ NOT is_tributary = { type = offmap }": CHINA_ONLY,
    },
    "cforce": {
        "- NOT is_tributary = { suzerain = offmap_china type = offmap }": CHINA_ONLY,
        "+ NOT is_tributary = { type = offmap }": CHINA_ONLY,
    },
    "cguard": {"+ has_dlc = Jade Dragon": DLC},
    "cregim": {"+ has_dlc = Jade Dragon": DLC},
    "divorce": {"+ has_dlc = Mystics": DLC},
    "ingred": {"+ has_dlc = Mystics": DLC},
    "theorem": {"+ has_dlc = Mystics": DLC},
    "charity": {"+ has_dlc = Mystics": DLC},
    "recruit": {
        "+ has_dlc = Mystics": DLC,
        "- OR { NOT is_inaccessible_trigger = yes | society_member_of = the_assassins }": FREE,
        "- OR { society_member_of = the_assassins | society_member_of = the_bacchants | society_member_of = the_cold_ones | "
        "society_member_of = the_cult_of_kali | society_member_of = the_plaguebringers | society_member_of = the_satanists | "
        "society_member_of = the_trollcrafters | society_member_of = the_vodouns }":
            "the same: is_devil_worshiper_trigger stands for the seven besides the Assassins",
        "+ OR { is_devil_worshiper_trigger = yes | society_member_of = the_assassins }": "the same",
    },
}

for line, keys in (
        (BUSY, "sadeh blood masssac carous duel claimd seclud scary extort donate askland asktitl askseat cgift ceunuch "
               "cconcub ccommdr crelief ctribut cboon ctrade cpeace craid cforce stars ingred theorem recruit ceremon blend "
               "warsac"),
        (INCAPABLE, "feast fair hunt nerge blot ancest ukon uzgav jarilo passov bema sadeh tourn furus gates hiding"),
        (PRISONER, "seclud scary jews cguard warsac"),
        (AWAY, "observ asktitl penance meditat recruit")):
    for key in keys.split():
        DIFFERENCES.setdefault(key, {})[line] = FREE
