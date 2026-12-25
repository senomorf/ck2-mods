# Allied Contingents

Sends a quarter, half or three quarters of your own levy to an ally who fights a war at your side, from one menu. Nobody raises, gathers or marches the men: they leave your levy and stand beside your ally some weeks later, under your banner or under the ally's command.

**Status:** v0.1, built from issue #73. Its in-game and menu tests passed with every DLC ([run 51747346317](https://github.com/senomorf/ck2-mods/actions/runs/51747346317)) and without ([run 51753372463](https://github.com/senomorf/ck2-mods/actions/runs/51753372463)); later results: #97. No player has tried it yet. What the test box and the in-game tests showed is marked as such below; every other behaviour claim is unverified until played.

## What it does

- Adds a choice to the diplomacy menu of any ruler on your side of a war: **Send a Contingent**.
- The men travel by themselves, by land or on hired ships, and arrive where the ally's army is.
- You pick, war by war, who commands them:
  - **Under our own banner.** The army is yours, placed at the front. You command and pay it, and its battles and sieges count as your part in the war.
  - **Under the ally's command.** The army is the ally's. Its deeds count for the ally, and at peace the ally gives you prestige and gold for the men instead.
- While they serve, the levies of your own holdings are smaller by the men who left. At peace the survivors go home. **Call the Contingent Home** ends the service early.

## Why

**The problem.** Vanilla lets an army follow an ally's ("Attach Army"), but only if the ally has an army to follow, and only after you have raised your levies, gathered them and marched them there. For a war far away that is a lot of clicking, and an ally without an army in the field can't be helped at all. No vanilla order hands troops to an ally.

**The history.** Both ways of sending men are recorded:

- After Las Navas de Tolosa (1212), Alfonso VIII of Castile assigned his vassal Lord Diego to the king of León, who took Alcántara with him and at least 600 knights: a contingent serving another king. The king of Navarre had come to Las Navas with a few men of his own, and Alfonso gave him castles back: an ally's own contingent, rewarded. ([The Latin Chronicle of the Kings of Castile](https://www.deremilitari.org/RESOURCES/SOURCES/tolosa2.htm), a contemporary source in translation)
- By the Treaty of Dover, dated 1101 or 1103, the count of Flanders promised Henry I of England 1,000 knights, for a yearly 400 marks. ([The National Archives, C3624434](https://discovery.nationalarchives.gov.uk/details/r/C3624434))
- A vassal's unpaid service was usually reckoned at forty days, and whether it was owed abroad was disputed. ([Knight-service](https://en.wikipedia.org/wiki/Knight-service)) So the men come from your own lands, not from your vassals'.
- Edward I paid Adolf of Nassau for an army against France, and got little fighting for it. Paying month by month, after the service, is the safer bargain. (The amounts differ between accounts, so none is given here.)

So the men's own lord feeds them at first, an ally who started the war may take over the pay, a commander who borrows men owes their lord something at peace, and nobody is paid ahead.

## How it works

1. You and another ruler are on the same side of a war, and none of your own levies are raised. In that ruler's diplomacy menu, choose **Send a Contingent**.
2. Choose how many men go: a quarter, half or three quarters of what your own holdings can raise now, in whole hundreds. The window shows the numbers and how long the march takes.
3. Choose who commands them. The window shows what the men cost each month and what the ships cost, if ships are needed.
4. The ally answers. If the ally started the war, it may offer to pay the men from their third month of service on. AI allies always accept, and pay if they hold half a year's pay.
5. The men gather for a month and leave your levy. Keep your own levies at home until they have left: if you raise them in that month, the men answer your call and nobody goes. The ally sees them after the march, that month included: one month for a neighbour, up to eight months overland, two to four months by sea. They appear where the ally's army is by then, or at the ally's capital if it has none in the field.
6. Under your banner, the army is yours to lead like any other. Under the ally's command, the ally leads it.
7. The men come home when the war ends, when you or the ally leave it, when the two of you go to war with each other, or when you call them. Men who can't disband at once, such as men aboard ships, go home as soon as they can. If nothing is left of them, you are told.
8. If you die, your heir takes the contingent over if it is in the war. The heir of a ruler who led the war is; the heir of one who had only joined it is not, and then the men go home. If the ally dies, the same holds for the ally's heir. In both cases the contingent goes with the dead ruler's main title. That matters for a bishop, an abbot or another ruler whose successor is chosen at the death. If the game can name no heir at all, as for some popes, someone at the other ruler's court keeps the contract until the next day; if there is nobody at that court, or nobody then holds the title, the men go home. An heir who already ruled land would lose the men, because the game drops the dead ruler's event army then, so the mod puts them back beside the ally the next day: all of them in their first month of service, two thirds of them later.

**What the ally gives for men it commanded.** Prestige: up to 100, by how large a part of the two armies the men were, and in full from six months of service on. In a war against another faith, as much piety. Gold, from the ally's own treasury: what you paid for the men, plus three months' pay after a victory.

| End | Prestige and piety | Gold |
| --- | --- | --- |
| Victory | all | what you paid, and three months' pay |
| No victor, or the men all lost | half | half of what you paid |
| Defeat | a quarter | none |
| You called them home | none, and the ally likes you 15 less for a year | none |
| The two of you went to war with each other | none | none |

After any end but the last, the ally likes you 15 better for five years.

## Balance

- **No free men.** The men are taken from the levies of your own holdings, and no more arrive than those holdings lost, to the nearest hundred. The game adds the reduction to your other levy bonuses, so nobody can tell its real size beforehand. The mod therefore starts with one that is large enough for most rulers, counts your levy again after a month, and then sets the reduction to the men who went. If your holdings gave up too many, the surplus is home within a month or two. If they gave up too few, fewer arrive. Tried on 111 rulers in the game, 91 sent all the men agreed, and the average was 96 percent. The holdings of 30 rulers first gave up over a tenth of their levy too much. After the correction, the levies of six other rulers were smaller by 93 to 106 percent of the men who went.
- **Losses are the game's.** The game doesn't tell a mod how many men survived, so two thirds of those sent come home, at about a sixth of your full levy a month: one month for a quarter of the levy, three for three quarters. Three months after the end, six rulers had 83 to 134 percent of those men back, the levy's own growth included. In a test, 1,358 of 2,000 men were left after a year of war. The rest grows back at the game's own pace, about 3 percent of your levy a month. If nothing was left of the contingent, all of it grows back at that pace; if it never reached the ally, all of it comes home.
- **No teleport.** The march takes about as long as walking there would (3 map units a day, `ARMY_MOVEMENT_SPEED`), and by sea it costs the ships' hire: two months of the men's upkeep, 0.55 gold per 100 men, about what galleys for them cost in that time.
- **The usual upkeep.** The army costs its owner what a raised levy of the same men costs: about 0.28 gold per 100 men a month. When the ally commands it, you pay the ally that sum each month. A ruler without the gold skips the month.
- **Prestige as in vanilla.** Most vanilla war reasons share out 100 prestige by contribution at victory. Men under the ally's command earn no contribution, so the mod pays from the same scale; the gold makes up for the rest.
- **Vassals' levies stay out of it.** They stay yours to call, at the usual price in opinion.
- **One at a time.** You have one contingent out, and an ally commands one.
- **No nomads.** A horde's men aren't a levy, so the mod couldn't take them from it. Nomad allies can still receive a contingent.
- **Players only.** AI rulers bring their own armies to a war, as in vanilla. They receive contingents and answer offers.

## What must hold

What the design and the owner's decisions promise, the in-game check, menu test (`ui/`) or tool test that fails when a promise breaks, and what that check would not notice (found by reading the tests, 2026-12-25).

| Rule | Check that goes red | What it misses |
| --- | --- | --- |
| The men come out of the sender's own levy: no more arrive than it lost | `no more men go than the levy lost`, `the levy misses about the men who went` | the first allows 50 too many, the second is content with one ruler of six |
| Vassals' levies stay where they are, and a retinue keeps its men | `a vassal's levy is not cut for the men its lord sent`, `a retinue keeps its men while a contingent comes and goes` | each is content with one ruler of several; the second needs Legacy of Rome and a retinue that has grown by 40 men since January, and allows 15 men fewer and 100 more |
| Nobody leaves while the sender's levies are raised | `nobody leaves once the sender has raised its levies` | |
| Under the sender's own banner the men count as its part in the war | `men under our own banner earn a part in the war` | |
| Only men the ally commanded bring a reward; a defeat or a recall brings no gold | `no reward for men under their own banner`, `a defeat brings no gold`, `men called home bring no reward` | the first two read the mod's own figures, not the ruler's purse |
| The men go home at peace, when the two no longer share a war, and when they fight each other | `the men leave the ally at peace`, `no war in common ends the contingent`, `no men serve a ruler their lord is at war with` | |
| At least half of the survivors are back in the levy after three months | `the survivors are back within three months` | content with one ruler of six |
| After a death the contract follows the main title, also when the dead ruler had no heir, and an heir who already had land keeps the men | `the heir takes the contingent over`, `the ally's heir takes the contingent over`, `alc: the succession lost the men`, `without an heir, the men sent go to whoever gets the title`, `without an heir, the command goes to whoever gets the title` | |
| A player can send men, call them home and answer an offer through the menus | `ui/send_contingent`, `ui/answer_offer` | |
| AI rulers never send a contingent, and nomads can't | `count took alc_send == 0`, `no nomad ruler can send men` | the second needs Horse Lords |

## Caveats

- **Levies only, no retinue.** Script can make levies smaller and stand an army somewhere else, but it can't move a retinue or take men from one. A retinue is always in the field, so vanilla's Attach Army serves it once the ally has an army.
- **Contribution follows the army's owner.** The game decides that, and no script can change it, so men under the ally's command never count for you. Send them under your own banner when the contribution matters.
- **Don't disband your own contingent.** Call it home from the decisions; if you disband it, the mod takes it for destroyed.
- **The figures are estimates.** The upkeep in the window is for the full number; as men fall, the game charges less. The arrival notice gives the number of men who came. The levy reduction in your character window reads higher than the part of the levy it takes, because the game adds your levy bonuses to it.
- **Every contingent has the same mix.** Of each 100 men, 40 are light foot, 25 heavy foot, 20 archers, 8 light horse and 7 pikemen: the make-up of all the world's levies together in the 1066 start, and close to that of most peoples. The game can't copy your own levy at a size worked out by script. Under the ally's command, the men join the ally's army where they arrive.
- **Commanders.** The game doesn't let script choose who leads the flanks; assign them as for any army.
- **DLC:** none needed.
- **Saves:** can be added to a running game. Before removing the mod, call your contingent home; otherwise an army of it stays until peace, and your levy is cut for up to 45 days more.
- **Multiplayer:** every player needs the same version; it changes the checksum. A player as the ally answers the offer in a window; one who doesn't answer within 30 days lets it lapse.
- **Overrides no vanilla file.**

## Log lines

With `-debugscripts`, each step writes a line starting `alc:` to `logs/game.log`: the offer, the departure, the arrival, who pays, and the end with its figures. Attach that file to a report.

## Files

- `decisions/alc_decisions.txt`: `alc_send` (in the ally's diplomacy menu) and `alc_recall`.
- `events/alc_events.txt`: alc.10 (how many), alc.11 (whose command), alc.20 (the ally's answer), alc.21 and alc.22 (accepted, refused), alc.31 and alc.32 (arrived), alc.35 and alc.36 (a sender's death), alc.37 and alc.38 (an ally's death), alc.40 (the monthly check), alc.41 to alc.43 (the end), alc.44 (men who did not disband at once), alc.50 to alc.52 (a war ended), alc.53 (a war began).
- `common/scripted_triggers/alc_triggers.txt`, `common/scripted_effects/alc_effects.txt`: the conditions and steps, shared with the tests. The file headers list every flag and variable.
- `common/event_modifiers/alc_modifiers.txt`: men away, men coming home.
- `common/opinion_modifiers/alc_opinion_modifiers.txt`, `common/on_actions/alc_on_actions.txt`.
- AI chances also react to the flags `alc_test_option_a` to `_d`, set only by the test hooks `alc_test_pick_*_effect`, which only the in-game tests call (`tests/game/allied_contingents/`).
- The in-game tests are written by `tools/gen/allied_contingents_tests.py`, and those with Allied Fleets and Gold Loans by `joint_fleet_contingent.py` and `joint_gold_contingent.py` beside it: change them there, then run the script.
