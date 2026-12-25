# Allied Fleets

Lets a ruler borrow or hire galleys from another ruler, for crusades and other wars overseas. It is made above all for multiplayer, where a player without a fleet can now sail with an ally who has one.

**Status:** v0.2.2, on `main` since 2026-12-24. It gets no release of its own: the joint package of all mods carries it (#97), and the [releases](https://github.com/senomorf/ck2-mods/releases) of this mod alone stop at v0.2.1. The campaign test's in-game tests run every step on AI rulers and pass, and AI rulers played 20 years with v0.2.1 on the test box without a crash or an error that names the mod. No player's report has come in yet, and no multiplayer game has been run: every claim below about what players see is unverified until then (test steps: #60; play test: #97).

## What it does

- **War loan:** ask an ally, or anyone on your side of a war, for 50 to 500 galleys until peace.
- **Charter:** hire galleys from any ruler with ships who is not your enemy, for a year, for gold. A player may also offer ships for hire to another player.
- **Galley company:** a player whose ships stand idle turns them into a mercenary company that anyone may hire.
- **AI rulers take part (v0.2):** they answer requests by a score you can read before you ask, and they hire ships themselves when they are at war overseas.
- The ships are never free. Whoever lends them raises that many fewer galleys while they are away, and whoever uses them pays the crews and a margin to the lender.

## Why

**The problem.** In CK2 an army boards only its own ruler's ships (engine behaviour, per player reports in #8), so an ally with a hundred galleys cannot carry your men. A landlocked ruler, or one with little coast, must hire one of the few naval mercenary companies or miss the crusade. In multiplayer that splits friends who meant to sail together.

**The history.** Rulers who needed ships hired them, with their crews, by contract. The contract set the men and horses to carry, a price, a term, a port and a date. Venice's 1201 contract for the Fourth Crusade carried 33,500 men for one year at four marks per horse and two per man, and Venice added fifty galleys of its own for half the conquests (Villehardouin). Allies in the same war sailed with the army; everyone else bought passage. Maritime republics hired out fleets again and again, as Genoa did to Castile in 1147 and to France in 1190, 1246 and 1340. The design doc linked in #8 lists the sources.

So the mod has one kind of contract with two sets of terms: easy ones for allies and war partners, and a merchant's price for everyone else.

## How it works

1. Right-click a ruler who has shipyards of its own and choose **Ask for Ships** (an ally or war partner) or **Hire Ships** (anyone you are not at war with). The game shows how an AI ruler would answer, with its reasons. A ruler with a fleet at sea can't be asked until it disbands it.
2. Pick how many galleys, in steps from 50 to 500. Only as many as that ruler's own holdings give are offered. A galley carries 100 men.
3. If it agrees, a fleet of that size appears under your command: near you for a war loan, in the lender's port for a charter. It is a new fleet of yours, since no script can hand over the lender's own ships.
4. Meanwhile the lender's holdings carry "Ships away" and raise that many fewer galleys.
5. Each month you pay the crews' wages, as for your own ships, and a margin to the lender. After two unpaid months in a row the ships go home.
6. A war loan ends at peace, or when the lender recalls the ships. A charter ends after a year and can't be recalled. Either ends if the two of you go to war. Then the fleet disbands, once no army is aboard, and the lender's galleys come back.

## Balance

- **A swap, not extra ships.** What the borrower gains, the lender loses, to within 1% of its galleys, so lending has a real cost and two friends can't conjure fleets. Nobody lends and borrows at once, and nobody lends with a fleet already raised, or the same ships would serve twice.
- **Allies pay little, strangers pay properly.** A war loan costs the wages and a tenth more. A charter costs the wages, a quarter more, and two months' wages on signing. For 50 galleys that is about 17 gold a month against 30 on signing and 19 a month.
- **Only the lender's own ships.** Vassals keep theirs, so no one's fleet is given away over their head.
- **AI rulers follow the same prices and contracts,** and ask rarely: at most five borrow at once in the whole world, each once a war, and no player is asked more than once a year. In the 20-year run they signed 17 charters; 12 ran their year and 5 ended on unpaid wages. They made no war loan in that time. Those figures are v0.2.1's, before the limit on distance below.
- **Refusals have reasons.** Republics like to hire out; rulers of another faith, at war elsewhere or allied with your enemy mostly say no.

## What must hold

What the design and the owner's decisions promise, the in-game check, menu test (`ui/`) or tool test that fails when a promise breaks, and what that check would not notice (found by reading the tests, 2026-12-25).

| Rule | Check that goes red | What it misses |
| --- | --- | --- |
| What the borrower gains the lender loses, to within 1% of its galleys | `the cut takes at least 50 galleys, and under 1% of the lender's more`, `each of the lender's own holdings with ships carries the cut` | they reckon the cut, and don't count the ships the lender can raise |
| Vassals keep their ships | `the lender's vassals keep their ships` | |
| A ruler with a fleet raised can't lend, hire out ships or found a company (owner, 2026-12-24) | `a ruler with a fleet raised may not lend or found`, `an offer signed while the lender has a fleet raised lapses`, `ui/fleet_raised` | |
| One contract for each ruler at a time; a request or an offer nobody can answer lapses, and an answer given too late changes nothing (#123) | `a ruler in a loan may neither borrow nor lend`, `a ruler in a contract may not found one`, `a request or offer nobody answers lapses within 185 days`, `a yes after 185 days changes nothing`, `ui/letter_asker_dies`, `ui/letter_asked_dies` | the menu tests kill a ruler by script on a stopped clock; two players in one game were not tried |
| Prices: a tenth of the wages for allies; a quarter, and two months on signing, for others; a quarter of a hired company's pay to its founder | `the margin for 50 galleys is 1.5 gold a month, on both`, `the terms for 50 galleys: 30 gold on signing, 3.75 a month, wages about 15, on both`, `a month's hire of 50 galleys pays the founder 11.25` | |
| Two unpaid months send the ships home | `unpaid wages a second month send the ships home`, `a second unpaid month ends a charter` | |
| A war loan ends at peace, a charter after a year; the lender's ships come back once the fleet is gone | `the monthly check ends a loan at peace`, `the twelfth month ends the term and sends the ships home`, `a contract that waited closes once its fleet is gone` | the last looks only at the borrower |
| An AI ruler hires only within 800 map units (owner, 2026-12-24) | `a lender 700 to 790 away is near enough to hire from`, `a lender 810 to 900 away is too far to hire from` | a limit between 790 and 810 |
| At most five AI rulers borrow at once, and a player is asked at most once a year | `the cap holds at 5 AI rulers who borrow or wait`, `a player at peace may be asked once a year` | they try the conditions, not that an AI's check asks for them; nor the length of the year |
| The answer a player is shown is the one the AI gives | `ui/request_ships`, `ui/hire_ships`, `tests/test_afl_score.py` | the menu tests compare the score of one pair of rulers each; the last compares the two lists of reasons |

## Caveats

- **Disband your own fleet before you lend.** The offer, the request and the founding of a company all wait until you have no fleet at sea. [Inference] A vassal whose ships sail in its liege's fleet has none of its own raised, so it can still lend them.
- **Some hires still cross Europe.** An AI ruler hires only within 800 map units of its capital, in a straight line. That stops Yemen hiring from Valencia, as it did in the 20-year run, but not Gotland's galleys going to Salerno, about 600 away: Venice to Acre, a voyage the mod must allow, is further, at about 640.
- **Untested paths:** no crusade came up in any run, and a script can't start one, so AI crusaders asking for ships has never been seen working.
- **An heir doesn't inherit the ships.** The borrower's death ends the contract.
- **Sometimes the ships stay a while.** Now and then the game leaves the lent fleet standing when a contract ends. [Inference] It does so while men are aboard, at sea or in a harbour. The mod then tries again every five days until the ships are gone (v0.2.2; the longest wait in the test games was 35 days). Until then the lender doesn't have them back, and the borrower goes on paying the crews.
- **Galley companies can be hired by the founder's enemies,** as the game's own companies can.
- **DLC:** none needed. All the mod's tests also pass with every DLC on (2026-12-25). With The Republic a player can be a doge, and the family palace counts toward his ships: the Doge of Venice can spare 73, of which 43 come from the palace and its shipyards (UI test `doge_ships`).
- **Other mods:** no vanilla file is overridden.
- **Saves:** see "Save compatibility" below. **Multiplayer:** every player needs the same version; see "Multiplayer" below.

## Design

The rules in full, with the reasons and the probes behind them.

### Who may lend and borrow

- **Borrower:** any playable ruler. No port is needed: armies board ships at sea from any coast.
- **Lender:** a ruler with a holding of its own whose buildings give galleys (a shipyard, an arsenal, a nomad harbour, or a family palace). It lends from its own holdings only (owner's choice, 2026-11-15): its vassals' ships are theirs, and serve their liege, not the liege's ally.
- **War loan:** the two are allied, or on the same side of a war (crusade partners are temporary war allies, whom `is_allied_with` misses).
- **Charter:** anyone not at war with the lender. A player asks for one, or a player with ships offers one to another player (owner's choice, 2026-11-14).
- **Galley company:** a player with ships founds a mercenary company of its galleys, which anyone the game lets hire mercenaries may hire (owner's choice, 2026-11-15).
- One contract per ruler at a time, as borrower or as lender (a galley company counts as one). Nobody lends and borrows at once, so two allies can't trade fleets to avoid paying for their own. A lender considers one request at a time, so two askers can't overwrite each other's terms. A request or an offer nobody answers lapses after 180 days: a ruler can die while a player's letter is open, and the other would otherwise be held for life (#123). 180 days is our choice: long enough for a player who reads slowly in a running multiplayer game.
- **No fleet raised** (v0.2.2; owner's choice, 2026-12-24): a ruler with a fleet at sea can't lend, hire out ships or found a galley company until it disbands that fleet, player or AI. "Ships away" cuts what the lender can raise from then on, not what is already at sea, so without this rule the same ships would serve twice. The trigger is `any_fleet`, which saw a spawned fleet in a probe (`any_army` and `has_raised_levies` did not). It is checked before a request can be made and again when the answer is given: if the lender raised a fleet while the window was open, saying yes counts as a refusal, and the option's tooltip says so.

### What is lent

- **A number of galleys:** 50, 100, 150, 200, 300, 400 or 500 (multiples of 50, settled with the owner on 2026-11-14 and 2026-11-15, since armies in play run from about 5,000 men to 50,000 and more, and a galley carries 100, `NUMBER_OF_TROOPS_PER_GALLEY` in `vanilla/common/defines.lua`). The borrower picks the count in an event of three pages: 50 or 100 (afl.10), 150 or 200 (afl.14), 300, 400 or 500 (afl.15), each page with "more galleys" and "never mind", since an event window has four option slots (`vanilla/interface/eventwindow.gui`; a box UI probe showed four of eight options at 1280x720 and 1920x1080). Only the counts the lender's own holdings hold are offered, each with its men and its monthly cost. Its fleet is spawned with exactly that many (`troops = { galleys = { N N } }`).
- **What the lender holds:** the galleys its own holdings' buildings give before bonuses, counted in script: each building's `galleys` (every level counts: `ct_shipyard_1` 7, `ct_shipyard_2` 8, an arsenal 15 a level, and so on, `vanilla/common/buildings/`), and 25 for a family palace (`vanilla/common/static_modifiers.txt`). On the test box this gave the Doge of Venice 73 in 1067 (Venezia 30, the Contarini palace 43), which the game raises as about 88 (box probe 6, `docs/ck2-notes.md`). The game adds percentage bonuses to that base, so a lender keeps at least those while its ships are away.
- **Where it appears:** a war loan appears at once, near the borrower; a charter, on signing, at the lender's port.
- **Ships away:** each of the lender's own holdings with ships carries the same percentage cut, so together they lose the count lent: 100 x count / base, rounded up, so up to 1% of the base more. The cut is stacked copies of two holding modifiers, −10% and −1% `galleys_perc`, at most 19 on a holding. A percentage takes that share of the holding's base whatever its other bonuses (in probe 6, ten −1% copies took Venezia from 36 galleys to 33). Earlier probes ruled out the alternatives: a flat `galleys = -10` took 10 off each holding and emptied the small ones, `galleys_max_levy` is not a modifier the game accepts, and no script can read a fleet's size.
- **Vassals keep their ships.** Their holdings carry no cut, so they have nothing to mind.
- **The lent fleet keeps its size.** If the lender loses holdings, its remaining ones take the cut, up to 100% of their base, and the borrower keeps the count it was lent.

### Payment

- **Crew wages:** the fleet's upkeep, charged by the game to the borrower as for its own ships (`spawn_fleet` with `maintenance_multiplier = 1`). Galley upkeep is a fixed rate, `GALLEYS_MAINTENANCE = 300` in `vanilla/common/defines.lua`; in a probe, 50 galleys cost their owner 15.4 gold a month (about 0.3 a galley), and a fleet spawned without the multiplier cost nothing. Seafarer religions pay less (`LOOTER_SHIP_MAINT_MULT = 0.1`).
- **The lender's margin:** each month the borrower also pays the lender a tenth of the usual wages, 0.03 gold a galley (owner's choices, 2026-11-14 and 2026-11-15: a share of the wages, a tenth, and it goes to the lender). That is 1.5 gold a month for 50 galleys and 15 for 500.
- **Unpaid crews:** a borrower in debt at the monthly check pays no margin and leaves the wages unpaid; the first month warns both rulers, and a second in a row sends the ships home.
- A war loan runs until peace and has no payment up front; a charter has both (below).

### The contract

- **The monthly check:** a monthly event on the borrower carries the lender and the lender's main title as event targets. Each month it checks whether the contract ends, takes the margin, counts the lender's holdings again and renews "Ships away" on them for 45 days. Renewing means removing every copy (`remove_holding_modifier` removes them all, probe 6) and adding them again.
- **Reloads:** modifiers with their expiry dates, flags, earmarks and delayed events with their targets are all kept in the save. A probe saved, reloaded, and its delayed event fired on its day with both its character and title targets.
- **Holdings and shipyards change:** a new shipyard on a holding with ships is cut by the percentage from the day it is built, and the next check counts it in the base, so the cut shrinks. A new holding with ships is cut from the next check. A holding the lender loses keeps its copies until they lapse after their 45 days; the game removed an expired province modifier between 14 and 42 days after its date, and holding modifiers are not yet observed.
- **A ruler dies:** after the lender's death or a new doge, the contract stays with the main title: the monthly check finds the title's holder, who is told of the loan and may recall the ships. The cut moves to the new holder's holdings, and the old holder's, if still landed, are cleared. The borrower's death ends a war loan or a charter (on_death, before succession); an heir keeping the fleet to the term is for later. If the fleet does not disband at once, the heir only takes over the wait for it, unless the heir has a contract of its own. An answer that comes too late does nothing: when one of the two has died, has a contract by then, or the 180 days are over, no gold and no ships change hands. If one has died, the answer frees the other at once.
- **It ends** at the term, at peace for a war loan, on recall of a war loan, after a second missed payment, or if the two go to war with each other. A recall takes effect at the next monthly check, so the ships leave within the month. Then the fleet is disbanded (`disband_event_forces`) and "Ships away" is removed from the lender's holdings. Now and then the game leaves the fleet standing, [Inference] while men are aboard (`docs/ck2-notes/ships.md`). Then the contract stays open: "Ships away" stays on, no margin is due, and afl.25 tries again every five days until the fleet is gone (v0.2.2). Before that, one borrower in a test game kept 150 lent galleys for the rest of the year. In two later games King Cadwgan of Morgannwg's charter ended with his army at sea; his ships went home ten and twenty days later. At peace the game disbands the fleet itself (`disband_on_peace`), and the next check ends the contract.
- **If the monthly event ever stopped,** "Ships away" would lapse by itself, a few weeks after its 45 days. The in-game tests check the chain on every run.

### Charters

- **Asking:** Hire Ships, in the lender's diplomacy menu, for a player in no other contract, of a ruler with ships of its own who is not at war with them. The asker picks the count on three pages as for a war loan (afl.40, afl.41, afl.42); only the counts the lender's own holdings hold and the asker can pay on signing are offered. The lender signs or refuses (afl.43).
- **Offering:** Offer Ships for Hire, in another player's diplomacy menu, for a ruler with ships of its own (owner's choice, 2026-11-14). The lender picks the count (afl.50, afl.51, afl.52), and the player signs or declines (afl.53). Players only: an AI ruler that needs ships asks for them itself (below).
- **Price** (owner's choice, 2026-11-15): the crews' wages through the game's upkeep, as for a war loan; a margin of a quarter of the wages to the lender each month, 0.075 gold a galley; and two months' wages on signing, 0.6 gold a galley, which the lender keeps however the charter ends. For 50 galleys: 30 gold on signing, then about 15 in wages and 3.75 to the lender a month.
- **Where the ships wait:** at the lender's port, its capital if that has one, else one of its own holdings with ships (`capital_scope = { port = yes }`; holding: `location`). The fleet appears there on signing, under the borrower's command, whatever the count or the season (owner's choice, 2026-11-15), and "Ships away" goes on the lender's holdings. The borrower's army marches to the port to board, or the fleet sails to the army.
- **Term:** a year from signing, counted by the monthly check: twelve checks, each taking the margin; the eleventh warns both rulers (afl.46). Peace doesn't end it, and the lender can't recall the ships: the fleet is spawned without `disband_on_peace`, and Recall Our Ships is for war loans only.
- **It ends early** if the two go to war with each other, after a second unpaid month, at the borrower's death, or if the fleet is gone. After the lender's death the title's new holder takes the contract over, as for a war loan.

### Galley companies

- **Why** (the owner's idea, 2026-11-15): a ruler whose ships stand idle hires them out to whoever pays, without choosing a borrower. The game's own mercenary companies do the hiring, the fleet and the upkeep, so the mod adds only the founding and the end.
- **Founding:** Found a Galley Company, a decision for a player in no other contract, with ships in its own holdings and no company yet. It picks 50 to 500 galleys on three pages (afl.60, afl.61, afl.62), as many as its own holdings hold. The company is a landless mercenary title with a new captain of the founder's culture and religion (`create_title` with `mercenary = yes` and `army_template`, as in `vanilla/decisions/ze_decisions.txt`), sized to the count chosen with `change_mercenary_composition`. It works without DLC in probes, though vanilla gates its own companies behind one. "Ships away" goes on the founder's holdings at once, and a monthly check (afl.65) renews it while the company exists.
- **Price:** the game's own, as for any company it makes; in probes a hirer paid 1 gold a galley on hiring, which went to the captain, then 0.9 a galley a month: 50 and 45 gold for 50 galleys. The game has a setting that should give the founder part of this (`siphons_income_to_creator`), but at 0.25 it paid nothing in a 45-day test without DLC, and the captain's gold did not change either: the monthly pay simply leaves the hirer.
- **The founder's share:** so the mod pays it. At the monthly check a hired company brings its founder a quarter of the pay, 0.225 gold a galley: 11.25 for 50 galleys, 112.5 for 500. The hirer pays nothing extra, so together the two still lose gold and can't make any by hiring each other's company. The check looks only at whether the company is hired that day, so a hire shorter than a month may bring a full share or none. The game's own setting is 0, so that a DLC that might make it work can't pay the founder twice.
- **Who hires it:** anyone the game lets hire it from the Mercenaries list (F6), the founder's enemies included: in probes a ruler kept the company when its founder declared war on him, and hired it again during the war. No effect dismisses a company or refuses a hire, and a created title has no `allow` block, so the mod can't stop it.
- **Where the fleet appears:** off the hirer's capital if it is coastal; for a hirer without a port, at the company's base (probes: King Harold's off Dover; Bohemia's in the Sound by Sjælland, though the tooltip said "nearby Prag").
- **Its home port** (owner's choice, 2026-11-15): each hire moves the company's base to the hirer's capital, so AI hirers in observe mode carried a Danish company to Béjaïa and then Fès within nine months. When a hirer dismisses it (`on_mercenary_dismissed`, afl.66), the mod sets its base back to the founder's port (`set_preferred_capital`, which a probe confirmed).
- **Its end:** Disband Our Galley Company, only while nobody has hired it, since destroying a hired company left its hirer a fleet that named a missing title in a probe. The founder's death ends it too (afl.68): at once if idle, otherwise the day after its hirer dismisses it (afl.69). "Ships away" is removed, and the founder is told (afl.67). A founder who loses all its land loses the company at the next monthly check.
- **Limits:** one company per player; while it exists the founder can't lend or hire ships. AI rulers don't found companies; whether they should was left out of v0.2. [Unverified] How often AI rulers hire one over a long game, and so what a founder earns in a year.

### The lender's score (v0.2)

- **Why:** in v0.1 an AI lender agrees three times in four, whatever is asked. In the cases the design doc for v0.2 found, maritime powers hired out their fleets for pay (Genoa to Castile in 1147, to France in 1190, 1246 and 1340), and lenders refused for reasons beyond gold: the Almohad caliph probably turned down Saladin's request for ships around 1190 (disputed). A borrower's credit mattered too: the Fourth Crusade's leaders owed Venice 85,000 silver marks, "could only initially pay 35,000", collected 14,000 more under threat, and paid the rest by attacking Zara for Venice (Wikipedia, "Fourth Crusade", read 2026-11-15).
- **How:** one score, built from the reasons below. An AI lender answers a war loan request (afl.11) or a charter request (afl.43) by it: 20 or more always agrees, 10 to 19 two times in three, 1 to 9 one in three, 0 or less never. A player sees the same score on Ask for Ships and Hire Ships before asking, as the game shows its own diplomacy: "yes", "maybe" or "no" with each reason and its value (`ai_acceptance`, `vanilla/decisions/00_decisions.info`). A "no" greys out the decision. A player lender gets +100, so the decision stays open to them, and answers for themselves as before.
- **The reasons** (Root = the lender, From = the ruler asking; `common/scripted_triggers/afl_score_triggers.txt`):

| Reason | Value |
|---|---|
| Base: war loan / charter | -5 / 10 |
| A merchant republic (charters only) | +15 |
| Opinion of the asker 50 or more / 25 to 49 | +25 / +10 |
| Opinion -25 to -49 / -50 or less | -15 / -40 |
| Allied with the asker | +15 |
| In the asker's realm | +10 |
| On the asker's side of a war | +10 |
| At war in a war without the asker on its side | -20 |
| Of another religion group | -40 |
| The asker is pledged to or fights a crusade of the lender's religion | +15 |
| The asker is at war with the lender's ally | -50 |
| The lender is in debt and wants the pay | +10 |
| The asker is in debt | -20 |
| The lender is a player | +100 |

- [Inference] The base of -5 for a war loan follows the design doc's finding: no case was found of a king lending his own fleet to an ally, so an AI ally lends readily only when it likes the asker or shares its war. No source was found for the faith reason (a Church ban on selling galleys to Muslims was looked for and not confirmed); it rests on every case found being between rulers of one faith, or of Rome and Byzantium.
- **One list, written twice:** the game can't compute an `ai_acceptance` from an effect, so the reasons are in the decisions (what a player sees) and in `common/scripted_effects/afl_score_effects.txt` (what the AI answers by). `tests/test_afl_score.py` fails if the two differ, and a decision taken logs whether the score it showed is the one computed, which the UI tests `request_ships` and `hire_ships` wait for (box probe 20 found the shown score readable as `local_ai_acceptance_score`).
- **Unchanged:** a player's own answers, the counts, the prices and the contracts.

### AI rulers ask for ships (v0.2)

- **Why:** in every case the design doc found, a land power at war overseas hired a maritime city's fleet for pay (above), and crusaders most of all: Philip II hired a Genoese fleet for the Third Crusade, and Andrew II of Hungary embarked at Split on Venice's fleet in 1217 (Wikipedia, "Third Crusade", "Fifth Crusade", read 2026-11-15). No case was found of a king lending his own fleet to an ally, so the AI hires a charter when it can pay, and asks an ally for a war loan only when it can't.
- **Who asks:** an AI ruler, independent, a duke or higher and not a religious head, who is the attacker or the defender of a war that has just started, or an attacker in a crusade. A week after the war starts, and every 90 days while it is at war, a hidden check (afl.71) asks:
  - **Is an enemy overseas?** Its capital has no land path from the ruler's capital, or one of 1000 or more, the length vanilla takes as out of reach by land (`HF_warrior_lodge_mission_events.txt`); 700 or more for a crusader. Box probe 24 measured some: Paris to Jerusalem 1200-1300, Esztergom to Jerusalem 700-800, Constantinople to Jerusalem 400-500 (`docs/ck2-notes.md`). So the Levant is overseas from France and Germany, and for crusaders from Italy and Hungary too; Mahdia is from Genoa and Sicily; Constantinople's wars in Anatolia and Syria are not. The game joins Sicily to Italy by a strait crossing, which armies walk (Messina to Bari has a land path, box probe 23), so Sicily is not overseas.
  - **Does it need ships?** A galley carries 100 men (`NUMBER_OF_TROOPS_PER_GALLEY`, `vanilla/common/defines.lua`), so its army needs its levies ÷ 100 galleys (`realm_levies`), at least 50 and at most 500, the counts a contract offers. It needs ships when its own holdings hold fewer.
  - **Whom does it ask?** With 30 gold or more, the sum on signing for 50 galleys, it hires a charter from a ruler of its religion group, at peace with it and not allied with the enemy, who can spare 50 galleys and whose capital lies within 800 of its own on the map: a merchant republic first, then one at peace. Otherwise it asks an ally, or one on its side of a war, who can spare 50, for a war loan, one within 800 first. Either may be a player (below).
  - **How many?** The largest count on offer, no more than it needs, the lender can spare and, for a charter, it can pay the sum on signing for. The lender answers by its score, as for a player.
- **Why 800** (v0.2.2; owner's choice, 2026-12-24): in v0.2.1's 20-year run an AI ruler with no lender near it hired from anywhere, so Yemen hired from Valencia (about 1,350 apart). The unit is a pixel of the game's map (`vanilla/map/positions.txt`), in a straight line between capitals. 800 keeps the Italian republics in reach of the crusader states (Venice to Acre about 640, Genoa to Acre about 710) and of France (Genoa to Paris about 240). A limit by seas, which would also keep northern ships out of the Mediterranean, was offered and not chosen. War loans have no limit, since they come only from allies and war partners. Players may still hire from anyone.
- **Limits,** so that AI requests stay rare and no player is pestered (the design doc's defaults, kept when the owner chose the v0.2 design, 2026-11-15):
  - **In the world:** while 5 AI rulers borrow ships or wait for an answer, no other asks; its next check tries again (`afl_ai_cap_trigger`). [Inference] Few rulers can spare 50 galleys (in the campaign test's 1068, the lenders its requests found with 50 or more were Venice, Pisa, Genoa, Denmark, Byzantium, Norway and six others), which also keeps AI contracts few.
  - **For one ruler:** one contract a war: once a war loan or charter starts, it asks for no other until it is at peace (flag `afl_ai_served`). A ruler a lender refused waits a year before it asks anyone again (flag `afl_ai_refused`). [Inference] "A war" is a spell of war: a ruler whose next war starts before its check sees it at peace counts both as one.
  - **Players:** an AI ruler may ask a player, who answers in the same window as a player's request (afl.11, afl.43) and may refuse. No AI ruler asks a player who is at war with the enemy the ships are for, since that player needs its own ships, nor one any AI ruler asked in the last year (flag `afl_ai_asked`). Players are asked as AI lenders are, in the same order. A box UI test (`tests/game/allied_fleets/ui/ai_asks_player.txt`) has King Salamon of Hungary ask the player, King Svend II of Denmark, for a charter: the window opens, the player refuses, and Svend is marked asked and Salamon refused.
- **Not covered:** a ruler already at war when the mod is added starts its check only at its next war. [Inference] Crusaders who pledged may join the crusade's war after it starts; afl.72 checks its attackers a day later and then every 30 days while the ruler who started it still attacks in a crusade, so one who joins late waits up to a month for its check. If that ruler dies or leaves the war, crusaders who join after that are not checked. No crusade came in a test year, and a script can't start one (box probes 27 and 29, `docs/ck2-notes.md`), so that branch is untested.

## Files

- `decisions/afl_decisions.txt`: Ask for Ships (`afl_ask_war_loan`), Hire Ships (`afl_hire_ships`) and Offer Ships for Hire (`afl_offer_ships`), all in the other ruler's diplomacy menu, and Recall Our Ships (`afl_recall_ships`); Found a Galley Company (`afl_found_company`) and Disband Our Galley Company (`afl_dissolve_company`), in the decisions list.
- `events/afl_events.txt`: the choice of count (afl.10, afl.14, afl.15), the lender's answer (afl.11), notices (afl.12, afl.13, afl.21, afl.23, afl.24), the monthly check (afl.20), the wait for a fleet that did not disband (afl.25) and the borrower's death (afl.30); for charters, the asker's count (afl.40, afl.41, afl.42), the lender's answer (afl.43), the lender's count for an offer (afl.50, afl.51, afl.52), the answer to it (afl.53) and notices (afl.44, afl.46, afl.54); for galley companies, the founder's count (afl.60, afl.61, afl.62), notices (afl.63, afl.67), the monthly check (afl.65), a dismissal (afl.66), the founder's death (afl.68) and the end after a dismissal (afl.69).
- `common/scripted_triggers/afl_triggers.txt` and `common/scripted_effects/afl_effects.txt`: every condition and step, so the in-game tests in `tests/game/allied_fleets/` run the same code players do (#38). The lender's score (v0.2): `common/scripted_triggers/afl_score_triggers.txt`, `common/scripted_effects/afl_score_effects.txt` and `localisation/afl_score.csv`. AI rulers who ask for ships (v0.2): `events/afl_ai_events.txt` (afl.70 at a war's start, afl.71 the check, afl.72 a crusade's attackers, monthly), `common/scripted_triggers/afl_ai_triggers.txt` and `common/scripted_effects/afl_ai_effects.txt`.
- `common/event_modifiers/afl_modifiers.txt` ("Ships away", two holding modifiers), `common/on_actions/afl_on_actions.txt` (on_death, on_mercenary_dismissed, and in v0.2 on_war_started), `localisation/afl_localisation.csv`.
- No vanilla file is overridden.

## Log lines

Each step writes an `afl:` line to `game.log`: `request from ... to ..., who can spare N`, `request withdrawn by`, `refused by`, `... has a fleet raised and can't lend` (or `... can't found a company`), `war loan of N galleys from ... to ...`, `margin of M paid by ... to ...`, `wages unpaid by`, `... passed from ... to ...; the loan goes on`, `recalls the ships`, `borrower ... died`, `war loan ended`; for charters, `charter request from`, `charter offer from`, `charter offer withdrawn by`, `charter offer declined by`, `charter of N galleys from ... to ...: L paid on signing`, `charter fleet of N galleys ready in P`, `charter's term over after 12 months`, `charter ended`; for galley companies, `company of N galleys founded by ...: NAME, captain ...`, `company not founded by`, `NAME based at P`, `NAME serves HIRER`, `share of M paid to FOUNDER for its galley company`, `NAME dismissed by HIRER`, `founder ... died`, `... has no company any more`, `NAME dissolved`, `NAME dissolves when its hirer dismisses it`; for the lender's score (v0.2), `war loan score N by ... for ...`, `charter score N by ... for ...`, and at each request a player makes `score shown is the score computed: N` (or `score shown differs from the score computed by D`); for AI rulers who ask (v0.2), `AI charter request from ... to ... for N galleys against ...: it needs N, has N, the lender can spare N` (or `... dropped`), the same for `AI war loan request from`, and `AI ... needs N galleys against ..., has N, and found no lender` (or `... and waits: 5 AI rulers borrow ships or wait for an answer`). v0.2.1 adds why a contract is over, one line for each reason that holds, before `war loan ended` or `charter ended`: `war loan over: ... is at peace`, `... the fleet of ... is gone, sunk or disbanded`, `... and the lender are at war`, `... the lender died`, `... the lender holds no land` and `... the lender recalled the ships`, and the same four for `charter over:`; `Ships away on the holdings of ...: K percent of their B galleys, for N lent` at each monthly renewal; and for AI rulers, `AI ... is in a new war: its check starts in a week`, `... is at peace: its checks stop`, `... skips its check: ...` with the reason, `... needs N galleys against ... and has N of its own: enough`, `... has no enemy overseas`, and for crusades `crusade check: the attackers in the crusade of ... start their checks` and `crusade check over: ...`. v0.2.2 adds `the fleet of ... did not disband; the contract with ... stays open until it does`, `... has an army at sea` or `... has no army at sea` at each try, and `the heir ... waits for the fleet to disband`. Later: `too late: nothing comes of the answer between ... and ...`. [Unverified] They appear only when the game runs with `-debugscripts` or `-scriptlog` (per `vanilla/ChangeLog.txt`), so normal play shows nothing. To include them in a bug report, add `-scriptlog` to the game's Steam launch options and send `Documents/Paradox Interactive/Crusader Kings II/logs/game.log`.

## Save compatibility

- Each version only adds to the last: decisions, events, localisation, modifiers, variables, flags, earmarks and, with galley companies, created mercenary titles (`d_dyn_N` in the save, flag `afl_company`). The campaign test loads the previous version's save with the new one on every change, and passes.
- [Inference] A save made with the mod should load without it, leaving at most stray flags, timed modifiers that lapse, and earmarked fleets. Not tested.
- In a save from before v0.2, an AI ruler already at war starts asking for ships only at its next war.

## Multiplayer

Every player needs the same version, because the checksum changes. Both players see the terms, a note when the ships arrive, a warning after a missed payment, and a note when they go home. Only a multiplayer game shows Offer Ships for Hire, since it is offered to players only, and a player hiring another player's galley company. With v0.2's lender score, a player asking another player sees "maybe" with the reasons (`show_maybe_for_human`), [Unverified] never "no", since a player lender adds 100. v0.2's AI borrowers may ask a player, at most once a year, in the window a player's request opens (afl.11 or afl.43), on that player's machine; their checks run on every machine (hidden events), and [Unverified] no out-of-sync has been seen, since no multiplayer game has run.

## Open questions for the owner

1. Should a borrower's heir keep the ships to the end of the term?
