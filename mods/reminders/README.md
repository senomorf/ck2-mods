# Reminders

Tells you when something you can only do now and then becomes possible again: a feast in season, another round of carousing, a new focus, the next book, a favor from China. It watches 113 actions, sends one small notice for each when its time comes, and lets you switch every one on or off. Design and vanilla findings: issue #79.

**Status:** v0.1, built 2026-12-24. In-game tests (`tests/game/reminders/`) try every reminder on a ruler it fits, or on one made to fit it, and play a year with one ruler standing in for a player. With every DLC 103 of the 113 reminders found such a ruler and came (runs [51747346317](https://github.com/senomorf/ck2-mods/actions/runs/51747346317) and [51763787120](https://github.com/senomorf/ck2-mods/actions/runs/51763787120)), without DLC 21. Since then the conditions have been compared with vanilla's own files and about twenty of them corrected (#119); no game has been played with the corrections yet. Eleven reminders no test can stage, and they have been checked for script errors only. No player has tried it. Later results: #97.

## What it does

- **One notice when a wait is over.** When a cooldown ends, a season opens or a once-in-a-lifetime act comes within reach, you get a message that names the action, what it costs and when it can be done. It does not pause the game or need closing.
- **Only when you can act on it.** The notice waits until the rest is in place too: peace, the gold, the prestige, a free moment. If a feast's cooldown ends in the middle of a war, you hear about it when the war is over and the season is right.
- **Once per wait.** You are not told again until you have used the action, or its season has passed and come back.
- **A switch for each.** *Reminder Settings* in the Decisions list opens five groups, each with a switch for every reminder that fits your ruler. A whole group, or everything, can be switched at once. Your heirs keep your choices.

## Why

CK2 hides most of its waiting times. A festival comes back after five years, carousing after some months, a private conversation after six, a change of focus after five years, and for most of them the game shows nothing when the wait ends. So players open menus to check, or forget, and get less out of their focus, faith and court than the game offers. This mod takes over the watching. It changes no rule and gives no advantage beyond a good memory, the kind a ruler's household would have supplied [Inference; no source cited].

Vanilla does have alerts for part of this. A decision marked important raises an alert for as long as it is available, and any decision in the list can be marked. The mod repeats those on purpose (owner's choice, 2026-12-24): an alert shows a state and stays up, a notice marks the moment something changes, and one list of switches covers everything, also actions taken on other characters, which the player cannot mark [Inference].

## How it works

1. Once a week a hidden check looks at your ruler, and nobody else's.
2. For each action that fits you (your DLC, faith, focus, rank, society) it asks three things: is something holding it back for now, do you have everything else it needs, and have you been told already?
3. While the action is held back, the check only remembers that. The first week it is free and you have what it takes, it sends the notice.
4. Some actions are also announced the first time they become possible, without a wait before them: those tied to a season, to a condition (your liege starts a war chest, China falls into famine) or to one use in a lifetime. Plain cooldowns are announced only after you have used the action once.

The game's own five-year wait between focuses can't be read by a mod, so the mod notes the date whenever a ruler chooses one.

## What it watches

Each is one reminder with its own switch. The wait is in brackets.

| Group | Reminders |
| --- | --- |
| Feasts and Festivals (25) | *Seasonal, every year:* great feast (November and December), summer fair (May to July, again after 60 days), grand hunt (September and October), tiger hunt (January to October), Diwali and Kali Puja feasts (October to December), Festival of the Sun (April to September). *Every few years, in season:* the Nerge (2), Great Blot (9), Ukon Juhla, Uzgavenes, Jarilo, Passover, Bema and Sadeh festivals (5). *Any time of year:* ancestor worship and patron deity (10), Ramadan (5), great tribal festival (15), nomad wargames (5), blood games (5), mass sacrifice (100), temple dedication (3 to 4). *Once in a lifetime:* Grand Tournament, Furusiyya tournament |
| Focus, Person and Court (22) | Change of focus (5 years), carousing (the party and its aftermath, up to about a year), seduction and spying (while one is running), duel (3 to 12 months), strong claim duel (3 months), private conversation (6 months), intimidation (2 years), alcohol gift (1), academy hero (5), Fountain of Youth (10), book (20, and one at a time), smith (2), court physician (3), campfire story (5), shutting the gates (1), going into hiding (6 months). *Once:* observatory, pilgrimage, Indian pilgrimage, Hajj, runestone |
| Realm and Faith (29) | Extorting subjects (6 months, 15 years after some events), donation to the liege (5), donation to a holy order (1), asking the liege for land, a title or a council seat (2), repentance when excommunicated (4), welcoming the Jews (20), help with managing titles, for yourself or your liege (up to 2), coronation (5 months), mass conversion (1 month), Teutonic help (6 months), adventurers (1), adopting a clan's religion (10), pagan branch (5), great pillar (30), the ambition to see the realm prosper (5 to 25), faction demands after a failed revolt (10), the six bloodline and Meliorism powers (5 or 10), four loans you can repay |
| China (13) | Gift (15 years), eunuch, concubine and commander (20), relief (10), tributary status (30), boons (1), trade contract (15 to 50), peace deal (50), dealings after a raid (5), forcing China open (15), honor guard and regiment (1, in war) |
| Societies (24) | Rank (3 years in each), dark powers: familiar, divorce, healing, recruiting (3 months to 5 years), Hermetics: scrying, stargazing, ingredients, theorem, grand debate (1 to 10), monastic orders: penance, meditation, charity, ascetic (1 to 5), secret religions: ceremony, blending in (about 3), warrior lodges: joining after a refusal (10), legendary gathering (100), war sacrifice, call of the steppes, battle trance, warriors of Ukko, standing together, fetish (once a war to 10 years) |

The exact conditions, with the vanilla file each comes from, are in `tools/gen/reminders_table.py`.

## Balance

- **No effect on play.** The mod gives no gold, bonus or shortcut, and the AI never uses it.
- **Everything starts switched on.** A new game or heir may get several notices in the first week, one for each season, pilgrimage or tournament that is open to them. That doubles as an overview; the switches are there for what you don't care about.
- **Weekly, not daily.** A notice comes up to a week late. More often would cost speed for little gain.

## What must hold

What the design and the owner's decisions promise, the in-game check, menu test (`ui/`) or tool test that fails when a promise breaks, and what that check would not notice (found by reading the tests, 2026-12-25).

| Rule | Check that goes red | What it misses |
| --- | --- | --- |
| A reminder comes when the action can be taken, by vanilla's own conditions | `reminds when ready` and, with every DLC, `found its ruler`; `tests/test_reminders_vanilla.py` compares the copied conditions of 110 of the 113 with vanilla's | a wrong reason in `tools/gen/reminders_differences.py`; what vanilla asks of a target; how long a cooldown lasts and what the notice says of it; a need listed as a wait, or the other way round. Three rows stand for several decisions and are compared only in what these share: holy orders, boons, seeking grace after a raid. In the game no test can stage eleven of the 113 (`UNTESTED` in the table) |
| It waits while the cooldown runs, and while something else is missing | `waits for its cooldown`, `keeps quiet while something is missing` | |
| It comes once for each wait | `the reminder comes once` | tried for carousing only (needs Way of Life) |
| Seasonal reminders come in their season | `no word of the feast before November`, `the feast is announced in November`, `the summer fair is announced in May` | the other seasons |
| Each reminder can be switched off | `stays quiet when off`, `the group switches turn reminders off`, `ui/settings` | |
| Kin of one dynasty, so heirs too, share the switches | `a kinsman shares the switches` | |
| Only players are checked, once a week | `the weekly check stops for a character nobody plays`, `count ran rmd_check_all_effect <= 75` | |
| The notice shows without a pause | `ui/notice` | |
| Script, texts and tests match the table they are made from | `tests/test_gen_reminders.py` | |
| The mod changes nothing but its own flags | Nothing yet | |

## Caveats

- **Where the notices show** follows your own message setting for *Notification Events*. The game's default is the high-priority message tab (`priority=2` in `vanilla/interface/messagetypes.txt`): a small window at the top right shows the text of the newest notice, without a pause, and the tab counts the rest (seen in a CI run, 2026-12-25). If you switched those messages off, you will not see the reminders.
- **A notice is about you, not your target.** Whether a certain guest, liege, rival or courtier can be chosen depends on them: someone who refused your party, or was lately asked for land, may still be blocked. The notice says you can act again, not that everyone will do.
- **What it can't see.** Some waits are inside the game's engine, and no script condition reads them: a law the council turned down, the ten years of reign some laws ask, a realm peace just ended, a new ambition within three years, a non-aggression pact, usurping titles [Inference: no trigger found in `vanilla/` or `.cwtools/`]. They have no reminder.
- **Left out on purpose:** waits that belong to one target or place, such as sacrilege in one province, pillaging one holding or swaying one person.
- **Conditions are copied by hand** from vanilla's decisions into the mod's own script, and a test compares the two. Where they differ on purpose, `tools/gen/reminders_differences.py` says why: for example, a notice waits until you are free to act even where vanilla doesn't ask for it. If another mod changes those decisions, a reminder may come early or late. Actions other mods add are not known to it. The Carousing Invitations mod's invite-everyone decision follows the same waits as vanilla's invitations, so the carousing reminder covers both.
- **A focus chosen before the mod was added** has no date, so its first change is not announced.
- **Small differences.** *Negotiate with an Adventurer* does not check that you have a county to offer them. *Request a Boon* waits for 500 grace, the price of an artifact; a doctor or a peace deal costs 250, but not everyone can ask for one. *Faction Demands* waits for the last of your faction timers when you have several. *Dedicate Temple* does not check that you still have a temple without a god.
- **DLC:** actions from a DLC you don't have are never mentioned. Most of the 113 need one.

## Save and multiplayer

- New events, decisions and flags only; no vanilla file is overridden. Existing saves should load with it [Inference: nothing is renamed or removed].
- It changes the multiplayer checksum, so every player needs the same version.
- Each player gets their own reminders. The switches are stored on the dynasty, so that heirs keep them: two players of the same dynasty share one set.

## Files

| File | What |
| --- | --- |
| `events/rmd_events.txt` | The weekly check (`rmd.1`) and the focus date (`rmd.2`) |
| `common/on_actions/rmd_on_actions.txt` | What starts them: loading, a new game, succession, every new year, choosing a focus |
| `events/rmd_notices.txt` | The notices, `rmd.100` and up (generated) |
| `common/scripted_triggers/rmd_triggers.txt` | Who each action fits, what it waits for, what it needs (generated) |
| `common/scripted_effects/rmd_effects.txt` | The checks and the group switches (generated) |
| `decisions/rmd_decisions.txt` | Reminder Settings and its switches (generated) |
| `localisation/rmd_localisation.csv` | All texts (generated) |

The generated files come from `tools/gen/reminders.py`, which reads the table in `tools/gen/reminders_table.py`. To add or correct an action, change its row and run the script; it also writes the action's in-game test. Then run `tools/gen/reminders_vanilla.py`, which needs `vanilla/`: it prints every condition that differs from vanilla's and is not explained in `tools/gen/reminders_differences.py`.
