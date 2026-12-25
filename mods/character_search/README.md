# Character Search

Finds every character who has any of several traits, such as Genius, Quick or Attractive, and lists them in the game's own Find Characters window. Comes with four ready searches (spouses, commanders, councillors, kin abroad) and three searches of your own, saved in your game.

**Status:** v0.1, built for issue #72. Automated tests play it in the real game: they take every menu option and check every search on an AI ruler, and UI tests click through it as a player would, from the Decisions list to the marked people in Find Characters (`tests/game/character_search/`). No person has played with it yet. It rests on two things checked in the game: Find Characters' search box finds a mod trait by its shown name, or part of it, and only where the viewer is allowed to see that trait (`docs/ck2-notes.md`).

## What it does

- **Searches by several traits at once.** A search finds characters with *any* of its traits. Vanilla's Find Characters matches one trait name at a time.
- **Ready searches:**
  - *Spouses:* unmarried, not betrothed and free to marry (so no monks, nor bishops of a faith whose priests stay single), with a trait children can inherit (Genius, Quick, Attractive, Strong). Shrewd and Brawny are not among them, since children don't inherit those (`vanilla/common/traits/02_traits.txt`); a saved search finds them. Children count too, since they can be betrothed; the window's *Adult* filter leaves them out.
  - *Commanders:* any leadership trait (Inspiring Leader, Organizer, Defender, and so on), the top two tiers of a martial education, or the Strategist lifestyle.
  - *Councillors:* the top two tiers of any education.
  - *Kin abroad:* members of your dynasty outside your realm, to marry off or invite.
- **Three saved searches of your own.** Pick their traits from nearly fifty choices, in six groups: mind and body (Genius, Quick, Shrewd, Strong, Brawny, Attractive), education, leadership, virtues, personality and lifestyle. Limit a search to your dynasty if you want. They stay in your save.
- **Keeps the vanilla window's tools.** Its scope buttons (Search All, Realm, Vassals, Court), its filters (gender, married, adult, diplomatic range, would join your court, religion, culture) and its sort buttons all work on the results.

## Why

Finding a spouse, a general or a new courtier means hunting through Find Characters one trait at a time and remembering who turned up in each search. Players do this many times a game. The window's filters are built into the game engine, so a mod cannot add a filter button to it; but it can give the characters it wants a trait, and the window's search box finds traits by name.

There is no historical model to follow here: this is a convenience mod, and it changes nothing about how the game plays (see Balance).

## How it works

1. Take the decision **Find Characters by Traits**. A short menu offers the ready searches and your saved ones.
2. Choose a search. Everyone alive who fits it gets a mark, a trait named **Sought** that only you can see, and a window says how many were found.
3. Open Find Characters (the `.` key), choose **Search All**, and type `sought` in its search box. Only the marked characters are listed. Narrow them with the window's own filters and sort them as usual.
4. The next search replaces the marks. The decision **Clear Search Marks** removes them, along with any left by rulers who have died.

To set up a saved search: in the menu, choose *My saved searches*, a search, then *Choose traits in the Decisions list*. While you choose, your Decisions list shows an *Add* decision for each trait that search does not look for yet and a *Remove* decision for each one it does. Take *Finish Choosing Traits* to go back to the search and run it.

Why the Decisions list: an event window shows only four options, so picking among fifty choices there would take a dozen pages. The Decisions list shows them all at once, each taken with a click.

## Balance

- Almost no effect on play, with one exception below. The Sought mark has no modifiers, no opinion effects, and no event or decision looks for it. The game may not hand it out by itself or offer it in the ruler designer. Searches cost nothing. Other players never see your marks.
- The exception: the game counts a mark as a trait where it counts all of a character's traits (`num_of_traits`, `num_traits`; checked in game). Some vanilla events, most about friends, rivals and feasts, give a new trait only to someone with fewer than five, and three events for teenagers ask for at least four. So someone just short of five traits can miss a new one while marked. The counts of personality, lifestyle and health traits leave marks out. Take *Clear Search Marks* when you are done and the effect ends.
- Searches only look; they don't change whether anyone would marry you or join your court. The window's *Join Court* filter is the game's own answer to who would accept an invitation now [Inference: from its name, not tested].
- AI rulers never use the mod (its decisions are for players only).

## What must hold

What the design and the owner's decisions promise, the in-game check, menu test (`ui/`) or tool test that fails when a promise breaks, and what that check would not notice (found by reading the tests, 2026-12-25).

| Rule | Check that goes red | What it misses |
| --- | --- | --- |
| A search marks everyone who fits, and nobody else | `spouse search marks its matches`, `commander search marks its matches`, `councillor search marks its matches`, `kin search marks its matches` | a wrong trait in the mod's own list, which the check uses too |
| A saved search finds any of its traits, and can keep to the dynasty | `a saved search misses nobody who is a Genius, Shrewd or Brawny`, `ui/saved_search` | |
| Nobody is marked without a search | `nobody gets a mark without a search`, `chstest: stray mark` | |
| One player's search leaves another's marks alone | `a second search keeps the first searcher's marks` | content with one mark left |
| Players don't see each other's marks | Nothing yet | takes two players (#97) |
| Clear Search Marks removes the player's own marks and dead rulers', not other players' | `clearing removes every mark`, `clearing takes a dead searcher's marks`, `clearing keeps a living searcher's marks` | in the test the searcher only counts as dead |
| Typing `sought` in Find Characters lists the marked | `ui/spouses`, `ui/saved_search` | |
| A mark counts as no personality, lifestyle or health trait | `marks are no personality, lifestyle or health traits` | |
| Searches don't disturb the other mods | `searching leaves the other mods' marks alone` | |
| AI rulers never search | `count ran chs_run_spouse_effect == 3`, `count fired chs.5 == 16` | |

## Caveats

- **Typing `sought` each time.** The mod cannot open Find Characters or fill its search box for you [Inference: no effect or GUI hook for either found in `.cwtools/` or `vanilla/interface/`]. The window's *Save Filters* does not help: a slot keeps the filters but not the text, and loading one leaves whatever is typed. The round reset button leaves the text too.
- **Search All.** The window opens on *Search Realm*, which hides marked characters outside your realm until you press *Search All*.
- **"Would join after a gift"** (a character who refuses an invitation now but would accept after you send gold): the mod adds nothing for this, since Find Characters already shows it (owner's choice, 2026-12-24). A small icon at the bottom right of the portrait is yellow for these people, and its tooltip says that a bag of gold might convince them; red means that they would refuse. The game decides invitations in code that script cannot read [Inference], so a search cannot use the answer as a condition.
- **Multiplayer:** each player who searches gets a mark of their own, shown only to them, so players don't see or replace each other's results. There are eight marks; a ninth player searching at the same time is told that none is free. A mark is tied to the character, so after succession the heir takes a new one on their first search.
- **Speed:** each search checks every living character once. At the 1066 start the result came within about two seconds on the test machine; late in a game, with more people alive, it may take longer [Inference].
- **Removing the mod:** the game's own notes warn that removing traits breaks old saves (`vanilla/common/traits/traits.info`), because a save stores traits by number. Take *Clear Search Marks* and save before removing the mod; with no mark left in the save it should load [Inference, not tested].
- **Other mods that add traits:** the same notes say new traits must come last. This mod's file sorts after vanilla's, so existing saves keep their traits. Adding or removing another trait mod in the middle of a game can still shift the numbers.

## Files

| File | What |
| --- | --- |
| `decisions/chs_decisions.txt` | Find Characters by Traits, Clear Search Marks |
| `decisions/chs_trait_decisions.txt` | The Add and Remove decisions for saved searches (generated) |
| `events/chs_events.txt` | The menu (chs.1 to chs.4) and the result (chs.5) |
| `common/scripted_effects/chs_effects.txt` | The ready searches, the result |
| `common/scripted_effects/chs_gen_effects.txt` | Marking, clearing, the saved searches (generated) |
| `common/scripted_triggers/chs_triggers.txt` | What each search looks for (generated) |
| `common/traits/chs_traits.txt`, `interface/chs_traits.gfx` | The eight Sought marks and their icon (vanilla's Scholar icon; generated) |

The generated files come from `tools/gen/character_search.py`; edit its trait tables and run it. It overrides no vanilla file.

## Save and multiplayer impact

- Loads into an existing save: it only adds traits, decisions and events, and the campaign test loads a save made without the mod and plays a year.
- All multiplayer players need the same version; it changes the checksum.
