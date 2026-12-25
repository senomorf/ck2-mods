# Rival Corsairs

Replaces vanilla's "Pirates!" alliance event. Corsairs no longer strike because you have an ally; they come when a rival, or a ruler who dislikes you, pays them to raid your coast. The damage is small and short, and you can end it early.

**Status:** v0.1, built from issue #74. No player has tried it yet. The campaign test's in-game tests run every corsair step on AI rulers and pass, and a year with every DLC showed the old event gone (campaign run 51724866538, 2026-12-25). What a person sees and feels in play is unverified until the owner has played it.

## What it does

- Removes vanilla's yearly event that blamed an ally or pact partner for pirates and cut tax in every port county by 20% for five years.
- Adds a short chain of events in its place: a ruler with a motive is offered corsairs for gold; if it pays, your coastal provinces lose 5% of their tax for a year; you choose how to answer.
- Lifts vanilla's old penalty from realms that already have it when a save loads.

## Why

**The problem.** In vanilla (Conclave), any independent ruler at peace with a port can get the event once a year if an ally or pact partner of theirs also has a port. Good relations and shared goals don't prevent it, and the partner did nothing to cause it. The only answer offered is an accusing letter that can end the alliance. In play it follows nearly every alliance, and the penalty, a fifth of all port tax for five years, is far out of scale for a rumour (issue #74, owner's report 2026-11-28).

**The history.** Rulers did pay or shelter raiders against their enemies, not their friends:

- King John of England employed Eustace the Monk on and off from 1205 to 1212 against Philip II of France; Eustace raided the Normandy coast. He later raided English coasts too, was briefly outlawed by John, and was pardoned because John needed him. He was captured and executed after the Battle of Sandwich in 1217, and the Treaty of Lambeth that year made Louis remove Eustace's brothers from the Channel Islands. ([Eustace the Monk](https://en.wikipedia.org/wiki/Eustace_the_Monk))
- In 1392 the Dukes of Mecklenburg hired the Victual Brothers against Queen Margaret I of Denmark. They turned to open piracy, sacked Bergen in 1393 and nearly brought Baltic trade to a halt. Margaret sought to charter English ships against them; the Teutonic Order took their base on Gotland in 1398, and a Hamburg warship caught their best-known captain in 1401. ([Victual Brothers](https://en.wikipedia.org/wiki/Victual_Brothers))
- Licensed reprisals at sea are recorded in England from the 13th century, and a 1324 treaty between England and France renounced privateering, though it came back in every later war between them. ([Letter of marque](https://en.wikipedia.org/wiki/Letter_of_marque); read as a summary, not checked line by line)

So the mod keeps the backer an enemy or rival, makes it pay, and offers the remedies these cases show: ships to hunt the raiders, finding who pays them, and pressing the backer to call them off. A backer paying damages is a game choice: neither medieval case above records one.

## How it works

1. Each year a ruler at peace with a coast may be targeted: a chance of 300 in 5,300 (about 6%) in a yearly draw of the mod's own, and only if someone has a motive. Vanilla's event had the same weight, 300, but in a list it shared with some 360 other events whose weights add up to 56,000, so it was drawn less often the more of those a ruler qualified for. If some ruler has a motive and the means, a corsair captain offers that ruler his services. A motive is being your rival, or an opinion of you below −25 in a ruler whose lands lie near yours (within 300 units on the game's map: Tunis to Naples or Denmark to the Baltic, but not Spain to Ireland). The means are a port and the captain's price. Allies, pact partners and rulers tied to you by tribute never get the offer; rivals are asked first.
2. The backer pays a tenth of a year's income (at least 5 gold, at most 100) or sends him away. AI rulers pay more often when deceitful, ambitious or envious, or when you are their rival; seldom when honest or just.
3. If paid, every coastal province of your realm yields 5% less tax for one year. You are told corsairs are raiding and that someone pays them, but not who. You choose one answer:
   - **Hunt them down:** 2% of your yearly income (at least 1 gold, at most 20); in 30 days they are driven off and the penalty ends.
   - **Find out who pays them:** your spymaster tries for 60 days: 40% chance, 60% with intrigue 12 or more, 80% with 18 or more. If the backer is found you may demand they recall the corsairs and pay damages, as much as the captain cost them (a tenth of their yearly income, 5 to 100 gold), denounce them in public (they lose 50 prestige and you think 25 worse of them for five years), or keep quiet. A backer faced with a demand pays and recalls them, or denies it (you think 25 worse of them for five years, and the raids go on).
   - **Let the steward guard the harbours:** free; in 90 days the corsairs may give up: 40%, 60% with stewardship 12 or more, 80% with 18 or more.
   - **Wait them out:** the penalty lasts the year.
4. While corsairs raid you, no one else can send more.

## Balance

- **Only enemies of a kind.** Allies who like you never raid you. Rivals and rulers who dislike you can, at a price.
- **Prices follow income.** Fixed prices can't fit a game where one independent ruler earns 5 gold a year and another 300. In the 1067 start, the middling independent king earns 87 gold a year and the middling lesser ruler 23 (counted from a save: 242 independent rulers with an income). So each price is a share of the payer's yearly income, as vanilla does for many events, with a floor so that it is never free and a cap so that a late-game empire isn't asked for a fortune. The option's tooltip should show the exact sum before you choose [Unverified until a UI test reads it].
- **The backer pays more than it destroys.** In a test game with every coast raided at once, a raid took about 3% of the raided ruler's yearly income in the median, and under 5.5% for 72 of the 73 rulers whose income was otherwise steady; the median loss was 0.9 gold a year. Hiring costs the backer 10% of its own. The AI does it out of spite or rivalry, not profit; a player who backs corsairs pays the same, and risks paying it again as damages.
- **No answer is always best.** By our arithmetic, hunting saves the median ruler about 2.9% of a year's income for 2%, a sure gain of 0.9%. The steward costs nothing and saves 1% on average with poor skill, 1.4% at 12 and 1.9% at 18. So hunting suits a ruler with a poor steward or much coast, a good steward should be trusted, and the spymaster suits a ruler who wants the culprit's name or gold. The 1 gold floor makes hunting a loss below about 35 gold a year.
- **Only nearby enemies, unless they are rivals.** Rulers of another faith often think badly of each other across the whole map. Without a distance limit, the emir of Toledo kept paying corsairs to raid Ireland. A rival may strike from anywhere within diplomatic range.
- **Mild damage.** −5% tax in coastal provinces for one year (the owner's figure), against vanilla's −20% for five years.
- **Same rules for players and AI.** Players get the captain's offer as an event, as AI rulers do; there is no decision to start raids on demand.
- **No reason for war.** Finding out who pays the corsairs lets you demand damages or shame them, never attack them (owner, 2026-12-24). A war is far out of proportion to 5% of coastal tax for a year, and it would turn a hired nuisance into a cheap way to manufacture claims.
- **Idle allies may still walk away.** Vanilla's separate rule, that an AI war leader may end the alliance with an ally who sat out its war for four years, is kept unchanged (owner, 2026-12-24): four years is long, and an alliance should ask something of both sides.

## Changes to vanilla

- **Overrides one vanilla file:** `events/ze_alliance_events_2.txt`. A mod can't replace one vanilla event by reusing its id (box probe, `docs/ck2-notes.md`), and removing the event from the yearly list would mean overriding `common/on_actions/00_on_actions.txt`, which most mods touch. So this file is replaced whole, and it defines every event vanilla's did, written for this mod:
  - ZE.9000 and ZE.9001, where an AI war leader whose ally sat out a war for four years may end the alliance, behave as in vanilla and use vanilla's text. One small fix: vanilla's check for a war leader who pays tribute to that ally could never match [Inference: it compares the war leader's suzerain with the war leader]; this mod checks it directly.
  - ZE.9100 does nothing. The mod's chain starts from its own yearly event (crs.0) instead, which needs no DLC, unlike vanilla's, and doesn't depend on the ZE event group (below).
  - ZE.9101 to ZE.9132, vanilla's accusation letters, do nothing: they are kept only so that a letter already on its way in an old save has an event to arrive as.
- **Conflicts** with any other mod that replaces the same file. CK2 3.3.5.1 is the final version, so no game update will change the file under it.

## What must hold

What the design and the owner's decisions promise, the in-game check, menu test (`ui/`) or tool test that fails when a promise breaks, and what that check would not notice (found by reading the tests, 2026-12-25).

| Rule | Check that goes red | What it misses |
| --- | --- | --- |
| Vanilla's pirates, −20% tax for five years, are gone, from old saves too | `absent marauding_pirates`, `vanilla's marauding pirates are lifted` | that loading a save starts the clean-up: the test starts it itself |
| Opinion alone makes a backer only of a ruler nearby; a rival may be anywhere | `no far-off ruler backs corsairs over opinion alone`, `a rival with a port and gold can back corsairs` | a rival far away |
| Allies, pact partners and tributaries never back corsairs | Nothing yet | `crs_can_back_corsairs` rules them out, and no test tries one |
| One raid on a ruler at a time | `a raided ruler can't be raided again` | |
| Prices stay between their floor and cap, and damages equal the captain's price | `the captain's price is between 5 and 100 gold`, `the hunters' price is between 1 and 20 gold`, `damages cost the backer as much as the captain did, to a tenth` | the cap, unless a ruler with over 1000 gold a year comes up |
| Each answer does what it says | `hunting ends the raid`, `a working harbour watch ends the raid`, `a failed harbour watch leaves the raid on`, `a backer who pays off the demand ends the raid` | the steward's and the spymaster's odds, and that their answers start at all |
| The end of a raid lifts its penalty | `ending the raid lifts its modifiers` | |
| The penalty is 5% of coastal tax for one year (owner's figure) | Nothing yet | neither the 5% nor the year is checked |
| No reason for war comes of it (owner, 2026-12-24) | Nothing yet | |
| An idle ally may still leave after four years, as in vanilla (owner, 2026-12-24) | Nothing yet | no test war has lasted four years (ZE.9000). The letter was seen once, in 20 years of play: the war leader let it pass ([run 51771206778](https://github.com/senomorf/ck2-mods/actions/runs/51771206778)) |

## Caveats

- **The file replacement works on the test runner:** the game's load log lists `events/ze_alliance_events_2.txt` once, with this mod's event count, and a test event placed in it ran. Without DLC none of the events in the ZE group (vanilla's Conclave events) run when fired, in this file or in another, with no error. With every DLC active they do (run 51724866538): the yearly pulse reached ZE.9100 for 738 rulers and it did nothing, as meant, and ZE.9001 and the retired letters ran when the tests fired them. ZE.9000 is still untested: it needs an ally who sits out a war for four years.
- **DLC:** none needed for the corsairs. Without Conclave vanilla's "Pirates!" never happens anyway.
- **Old saves** should load [Inference]: the mod adds events and modifiers and keeps every event id vanilla's file had. On load, vanilla's "Marauding Pirates" is removed from every independent realm that has it (crs.100). Accusation letters in flight are dropped silently.
- **Multiplayer:** every player needs the same version; it changes the checksum.
- **Corsairs follow the realm, not the coast:** the penalty is on the coastal provinces in your realm when the raid starts, your vassals' included, as vanilla's was.
- **The investigation's result** comes even if the raid has already ended; the steward's and the hunters' do not.

## Files

- `events/ze_alliance_events_2.txt`: the replaced vanilla file (above).
- `events/crs_events.txt`: crs.0 (the yearly start), crs.1 (the offer), crs.2 (the raid), crs.3 (hunted down), crs.4 and crs.5 (the spymaster's findings), crs.6 to crs.8 (the demand and its answers), crs.9 and crs.10 (the steward's watch), crs.100 (load-time cleanup).
- `common/scripted_triggers/crs_triggers.txt`, `common/scripted_effects/crs_effects.txt`: the conditions and steps, shared with the tests.
- `common/event_modifiers/crs_modifiers.txt`: `crs_corsair_raids` (−5% local tax) and the hidden `crs_corsairs_at_large`.
- `common/opinion_modifiers/crs_opinion_modifiers.txt`: `crs_opinion_backed_corsairs` (−25).
- `common/on_actions/crs_on_actions.txt`: crs.100 on load; crs.0 in a yearly draw of its own.
- Options check `crs_test_allows_a` to `_d`, which are always true in play. They let the in-game tests (`tests/game/rival_corsairs/`) leave an AI ruler exactly one option, by giving it a flag with `crs_test_pick_*_effect`.
