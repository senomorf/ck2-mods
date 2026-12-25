# CK2 notes: court and money

Gold, artifacts, decisions, focuses and opinions. What belongs here and how to add a line: [the index](../ck2-notes.md).

## Money

| Fact | Source | Confirmed |
| --- | --- | --- |
| A ruler's `monthly_income` does not all arrive on one day: King Svend got 6.3 between the 18th and 27th of September and 7.1 more in several payments by 10 October (0.6 by the 7th, 4.9 by the 9th, 1.6 by the 10th). So a gain of a few gold on some day of the month is no sign of a payment by a script or a company | `uitest: pay:` lines of runs 51700218896 and 51710002933 | checked 2026-12-25 |
| `scaled_wealth = { value = -0.1 min = -5 max = -100 }` took exactly a tenth of `export_to_variable`'s `yearly_income`: 9.882 gold of 98.825 and 21.972 of 219.725. `transfer_scaled_wealth` with the same share moved 9.8 and 21.9: whole tenths, rounded down, and the receiver got all of it. A share under the floor took the floor (2% of 43.283, floor 1: 1 gold) | CI runs 51628520878 and 51641903597 (`tests/game/rival_corsairs/events/crstest_events.txt`, crstest.14) | checked 2026-12-24, CK2 3.3.5.1 Linux |
| `scaled_wealth`'s yearly income is not steady in a new game's first weeks: a tenth of King Svend II's was 15.4 gold on 1066.9.15 and 7.2 on 1066.9.25 (15.2 and 6.8 in another run), while the save of 1067.1.1 gives him 160.5 a year (`eyi`). From January to April 1067 nine other rulers' incomes moved by 11% at most. [Inference: early on the game has only part of a month's income to go by.] | UI test corsair_windows in campaign runs 51741517420 and 51700068141; `crstest: prices` lines of five joint runs against a 1067.1.1 save | checked 2026-12-25 |
| `transfer_scaled_wealth = { to = X value = N min = A max = B }` moves a share of the payer's yearly income, not the receiver's: a courtier with no income got 65.1 gold for `value = 0.7`, while the payer's own `scaled_wealth = { value = -0.4 }` in the same block took 37.47 (a year's income of about 93) | commissioned_books campaign run 51613622800, `cbktest_prices_effect` | checked 2026-12-24 |
| `clear_wealth = yes` does not lift a debt: a count at -50 still had less than 0 gold after it | probe in Gold Loans campaign run 51641861469 (`game.log`) | checked 2026-12-24, CK2 3.3.5.1 Linux, no DLC |
| Yearly incomes at the 1067 start: the middling independent king 87 gold, the middling lesser independent ruler 23, the highest 297. In a new game's first weeks the game reads about half of a ruler's real income | Rival Corsairs campaign runs of PR #90 (its README, "Prices follow income") | noted 2026-12-24 |

## Artifacts

| Fact | Source | Confirmed |
| --- | --- | --- |
| Artifacts work without DLC: `add_artifact = loot_axe`, an artifact flag, and `transfer_artifact` between rulers | Gold Loans campaign run 51628177624 (harness report) | checked 2026-12-24, CK2 3.3.5.1 Linux, no DLC |
| An artifact whose `active` trigger stops being met still counts for a day: after four books with `active = { NOT = { any_artifact = { artifact_type = <better one> } } }` reached three rulers on one day, `is_artifact_active` and `is_artifact_equipped` were true for all four that day and the next, and only for the best from the day after to the year's end; the other way, a copy was active the day after the book that kept it inactive was destroyed | commissioned_books campaign run [51653402157](https://github.com/senomorf/ck2-mods/actions/runs/51653402157) | checked 2026-12-24 |

## Decisions, focuses and their waiting times

| Fact | Source | Confirmed |
| --- | --- | --- |
| `recent_minor_decision` (730 days, on feasts, hunts, fairs and festivals) holds back only the AI: vanilla's decisions check it only inside `ai_will_do`. `summer_fair_timer` and the character flags `epic_tournament`, `epic_tournament_furusiyya`, `guest_diwali_feast_started`, `guest_zun_feast_started`, `holding_sadah_feast`, `planning_sadah_feast` are checked but never set | `vanilla/decisions/minor_decisions.txt`, `realm_decisions.txt`; `grep -rn` over `vanilla/decisions`, `events` and `common` finds no line that sets them | read 2026-12-24 |
| The Grand Tournament and the Furusiyya tournament are once per ruler: the modifiers `epic_tournament` and `epic_tournament_furusiyya` last 100 years. If a war cancels the tournament, the modifier goes and it can be held again | `vanilla/decisions/realm_decisions.txt`, `hold_a_epic_tournament`, `hold_a_furusiyya`; `vanilla/events/tournament_events.txt`, `furusiyya_events.txt` | read 2026-12-24 |
| `help_liege_manage_titles` stops showing 730 days after the first offer instead of coming back then: its condition on `proposed_to_help_liege_with_titles` is the reverse of the usual one | `vanilla/decisions/councillor_decision.txt` | read 2026-12-24 |
| The five years between two changes of focus are a define (`CHANGE_FOCUS_YEARS`, in the same way `CHANGE_AMBITION_YEARS = 3`); no trigger reads how long ago a focus was chosen, so a mod has to note the date in `on_focus_selected` | `vanilla/common/defines.lua`; `.cwtools/triggers.cwt` | read 2026-12-24 |
| Without the DLC, `has_focus` stays false right after `set_focus` (carousing, seduction, intrigue and scholarship tried), while `join_society` still works for `hermetics` and `secret_religious_cult`. `make_tributary` in the scope of `offmap_china` logs `Invalid scope in make_tributary effect`, so test for `has_dlc = "Jade Dragon"` first | [campaign run 51641952876](https://github.com/senomorf/ck2-mods/actions/runs/51641952876): rulers changed by script and tested the same day | checked 2026-12-24, CK2 3.3.5.1 Linux, no DLC |
| No on_action fires when a decision is taken, or when a flag or a timed modifier runs out. `on_focus_selected` and `on_province_major_modifier` (a province modifier with `major = yes` was removed) are the nearest. So a mod that wants to know has to look now and then, or note the date in its own decision | `vanilla/common/on_actions/00_on_actions.txt`, `.cwtools/on_actions.cwt` | read 2026-12-25 |
| A player can mark a decision as important in the decisions list (`HIGH_PRIO_ON`); `is_high_prio = yes` does the same from script. [Unverified] whether the game's alert then works for every decision | `vanilla/localisation/MonksAndMystics.csv` | read 2026-11-28 |

## Opinion and distance

| Fact | Source | Confirmed |
| --- | --- | --- |
| Difference of faith alone puts many rulers' opinion of each other below -25 across the whole map, so `opinion` with `is_within_diplo_range` picks enemies far apart (the emir of Toledo and the kings of Ireland). `NOT = { distance_from_realm = { who = ROOT value = 300 } }` kept nearly all of them within 300 map units by our own measure from `map/positions.txt` | CI runs 51628520878 and 51641903597, `crs: corsairs offered to` lines | checked 2026-12-24 |
| `num_of_traits` and `num_traits` count every trait, also one with `is_visible` that nobody meets: a ruler with fewer than 6 had 8 or more after getting 8 of Character Search's marks. `personality_traits`, `lifestyle_traits` and `health_traits` left them out | `chstest.2` in `tests/game/character_search/`, campaign runs [51695789742](https://github.com/senomorf/ck2-mods/actions/runs/51695789742) to [51747346317](https://github.com/senomorf/ck2-mods/actions/runs/51747346317), without and with DLC | checked 2026-12-25 |
| The game clears lowborn courtiers out of AI courts: of ten scholars aged 45 created at ten AI courts of 15 or more, none was alive after 330 days; of ten more made with `set_immune_to_pruning = yes`, eight were. The defines behind it are `COURT_PRUNE_SIZE` (10) and `PRUNE_MINIMAL_AGE` (40). A mod that keeps a courtier for longer needs that effect, which can't be undone | commissioned_books run 51754197189; `vanilla/common/defines.lua` | checked 2026-12-25, CK2 3.3.5.1 Linux, no DLC |
| When a ruler dies whose heir already rules elsewhere, lowborn courtiers of the dead ruler are dead a day later, `set_immune_to_pruning` or not (Alfonso VI and García II to Sancho II: one of one and four of four). With an heir who was a courtier, an author at that court lived on in five runs | commissioned_books runs 51747346317, 51754197189 | checked 2026-12-25, CK2 3.3.5.1 Linux |
