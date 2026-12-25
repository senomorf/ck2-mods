---
paths:
  - "tests/game/**/ui/**"
  - "tools/campaign/**"
  - "tools/gametext.py"
---

# Rules for tests that click menus

A steps file plays a character from the 1066 start and clicks what a player would click. The steps, an example and how to run one: `docs/test-pipeline.md`, "UI tests".

## Limits

- **End on proof.** The last step waits for what the click did: a `game.log` line (`until`) or a text on the screen (`seetext`). A test that ends on a click passes when nothing happened.
- **A red menu test is corrected by its mod's thread,** not taken out to get a merge.

## Defaults

- **Click words, not places** (`clicktext`, `scrolltext`). Other mods, DLC and gold move the entries, and a fixed click once hit Declare War. Fixed places are for the game's own frame.
- **Give the whole label,** as one line of the screen shows it. A short word also shows elsewhere.
- **Wait for the game, not for the clock.** On a busy machine a click or half a command gets lost. The click steps and `key` wait by themselves until the game has drawn; `type`, `move` and `movetext` don't, so put a `wait` after them.
- **Move the pointer off** (`move 1110 481`) before you look for text: a tooltip covers it.
- **Say which DLC the menu needs** (`dlc NAME`), so that a run without it reports "not run" instead of failing.
- **Pick characters by id** from `vanilla/history/characters/`, alive on 1066.9.15, at peace if the decision asks for it.
- **Look at the screenshots** of the first green run. The words can be there and the window still be wrong.
