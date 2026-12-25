# CK2 notes: menus

What the game's windows show, and where. What belongs here and how to add a line: [the index](../ck2-notes.md).

## Event windows and tooltips

| Fact | Source | Confirmed |
| --- | --- | --- |
| An event window shows at most four options: `vanilla/interface/eventwindow.gui` has `EventOptionButton1` to `4` in each window type, and the window keeps its size whatever the screen. With eight options (and with five) offered, it showed the first four at 1280x720, 1024x768 and 1920x1080. Option text longer than the button, about 75 characters, is cut | box UI probes, afl.10 and afl.14 fired for a played character, screenshots | checked 2026-11-15 |
| An event option's tooltip and a decision's window list every effect they run, scripted effects included, variables too ("Set afl_ask to 50", "Barony of Ringsted: King Svend II: Change afl_base by 6"), and a decision's requirements list each trigger of a scripted trigger. Effects in `hidden_tooltip = { ... }` run without a line, `custom_tooltip = { text = KEY }` adds one, and `custom_tooltip = { text = KEY <triggers> }` in `allow` shows one line, ticked or crossed | box UI test `tests/game/allied_fleets/ui/request_ships.txt`, screenshots before and after; patterns in `vanilla/decisions/HFP_realm_decisions.txt` | checked 2026-11-15 |
| A `;` inside a localisation text ends the text there: the summary of carousing_invites showed only the part before it, the rest falls into the next language's column. Lint now fails such a line | UI test run [51660506323](https://github.com/senomorf/ck2-mods/actions/runs/51660506323), screenshot | checked 2026-12-24 |
| In an option's tooltip, `top_liege = { any_realm_character = { custom_tooltip } }` puts the liege's name before the first guest's ("Basileus Konstantinos X: Doux Iosephos: is coming"), also when the liege is ROOT | UI test run [51660506323](https://github.com/senomorf/ck2-mods/actions/runs/51660506323), screenshot | checked 2026-12-24 |
| In a character modifier's title, `[This.X.GetValue]` and a persistent event target by its bare name (`[gln_creditor.GetTitledName]`) come out empty; vanilla writes `[Root....]` there (`borrowed_from_jews`) | Gold Loans UI tests, run 51674544046, screenshot of the tooltip | checked 2026-12-24, CK2 3.3.5.1 Linux, no DLC |
| In a character modifier's title a persistent event target shows by way of ROOT (`[Root.gln_creditor.GetTitledName]`), not by its bare name; a variable shows neither as `[This.X.GetValue]` nor as `[Root.X.GetValue]`, though the latter works in events and decisions. The game marks neither in `error.log` | Gold Loans UI test offer_loan, screenshots of the tooltip, runs [51674544046](https://github.com/senomorf/ck2-mods/actions/runs/51674544046) and [51681027873](https://github.com/senomorf/ck2-mods/actions/runs/51681027873) | checked 2026-12-24, CK2 3.3.5.1 Linux, no DLC |
| A reason for war needs `<its id>_desc` in the localisation as well as its `name`: without it the war window's tooltip shows the key | Gold Loans UI test collect_debt, screenshot, run [51681027873](https://github.com/senomorf/ck2-mods/actions/runs/51681027873) | checked 2026-12-24, CK2 3.3.5.1 Linux, no DLC |

## Diplomacy menu and decisions

| Fact | Source | Confirmed |
| --- | --- | --- |
| Right-clicking a character's portrait on their screen opens the diplomacy menu, which lists a targeted decision whose `potential` holds; hovering it shows its `_desc` and `allow` requirements; clicking opens the decision's window, whose "Do it!" runs the effect. The menu lists the actions the player may take first, then the ones they may not, so an entry's place depends on what else is allowed | live test box, probe runs for #38 step 7, CK2 3.3.5.1 Linux, screenshots of Request Ships (allied_fleets) as Harold II of England on Svend II of Denmark | checked 2026-11-14 |
| In Svend II's (101515) diplomacy menu for Harold (122) on 1067.1.1, the mod's Ask for Ships (y 267) and Hire Ships (y 293, 1280x720) sit between Plot to Kill and Declare War, in the order of `afl_decisions.txt`; Offer Ships for Hire is absent, since Svend is AI | box UI probe and test, screenshots | checked 2026-11-15 |
| An `ai_acceptance` on a targeted decision shows "Yes" or "Maybe" above "Do it!" (606,494 at 1280x720); hovering it lists "Acceptance Score: N", "Base: <factor>" and each `additive_modifier` that applies as "<localisation>: +V". A negative `factor` (-5) works. `[Root.GetTitledFirstName]` in a reason names the target ("King Svend II") | box UI tests request_ships and hire_ships with Allied Fleets v0.2's lender score | checked 2026-11-15 |
| `play ID` in the console keeps an open diplomacy menu open. A click on the player's own portrait closes a character screen that is open; a second click opens the player's | Allied Fleets' and Commissioned Books' UI tests | noted 2026-12-25 |

## Find Characters

| Fact | Source | Confirmed |
| --- | --- | --- |
| The `.` key opens Find Characters (`minimap_characters`, `shortcut = "."` in `vanilla/interface/main.gui`); it opens on Search Realm. Under Xvfb, xdotool clicks on its search box (at 600,62 and 640,58, 1280x720) did not focus it: typed letters reached the map as hotkeys (map modes, camera) | box UI probe, issue #72 | checked 2026-11-27 |
| Find Characters' search box takes focus when the left button is held down about a second on it (`xdotool mousedown 1`, wait 1 s, `mouseup 1`); a plain click, a double click and Tab left it unfocused, so typed letters reached the map | box UI probes, issue #72 (PR #85), screenshots | checked 2026-11-28 |
| Find Characters' search box matches a mod trait by its shown name (localisation), whole or in part: a trait shown as "Quarrymark" on Harold II (122) and his male courtiers listed them for `quarrymark` and for `quarry`; vanilla `fair` matched "attractive" | box UI probes, issue #72 (PR #85), Search Realm as Harold | checked 2026-11-28 |
| The search box only matches a trait its viewer may see: as Harold, a trait with `is_visible = { always = no }` and one with `hidden = yes` matched nobody, and one with `is_visible = { character = FROM }` (shown only on the viewer) matched Harold alone | box UI probes, issue #72 (PR #85) | checked 2026-11-28 |
| Find Characters' Save Filters opens a list of four slots, Slot 0 to Slot 3 | box UI probes, issue #72 (PR #85), screenshot | checked 2026-11-28 |
| Find Characters' Save Filters keeps the filters, not the text in the search box: a slot saved with Gender: Women and `sought` typed, loaded with `quick` typed, sets Women again and leaves `quick`. The reset button sets every filter to Any and leaves the text too | UI test `character_search` `save_filters`, screenshots of [run 51681027873](https://github.com/senomorf/ck2-mods/actions/runs/51681027873) (reset) and [run 51741517420](https://github.com/senomorf/ck2-mods/actions/runs/51741517420) (slot) | checked 2026-12-25 |
| In Find Characters, the icon at the bottom right of a row's portrait says whether the character would come to your court: yellow "Might be convinced to join our Court by a bag of gold", red "Would not accept an invitation to our Court"; by its text (`IS_WILLING_TO_JOIN_COURT`), a third state is "Would accept". Own courtiers and some others (a bishop) have none | UI test `tests/game/character_search/ui/spouses.txt`, campaign run 51671485601, screenshots; `vanilla/localisation/` | checked 2026-12-24, CK2 3.3.5.1 Linux, no DLC |

## Military screen

| Fact | Source | Confirmed |
| --- | --- | --- |
| At 1280x720 the Military screen's Mercenaries list (F6, tab at 244,346) shows four rows and its bottom is below the screen, so the last rows, where a created company sits, can't be scrolled into view; clicking the Cost header twice (316,375) sorts cheapest first and put a 50-galley company (50 gold) at the top, Hire/Dismiss at 429,406. Its Hire tooltip for Harold read "They will arrive in or nearby Middlesex" | box UI test `tests/game/allied_fleets/ui/found_company.txt`, screenshots | checked 2026-11-15, CK2 3.3.5.1 Linux |
