---
paths:
  - "tests/game/**"
  - "tools/gen/**"
  - "tools/harness.py"
  - "tools/ck2save.py"
---

# Rules for tests in the game

They are played by the campaign job: every mod in one game, for a year from a 1067 save. How it works and how to write one: `docs/test-pipeline.md`, "Campaign test" and "Writing testable mods".

## Limits

- **A check that never ran is "not checked", never a pass.** Without the DLC it needs, or without a ruler to try it on, a check says so in a log line and reports nothing as passed. Protects the word "tested".
- **Never take out, loosen or skip a check to get a green run.** Correct the mod or the test, and say which it was.

## Defaults

- **See each new check fail once**: put a fault in the mod on a draft, run it by hand, link the red run, take the fault out. Put several faults in one run, since a run takes 20 to 80 minutes.
- **`pass` and `fail` cover every case.** Use `NAND`, or `if` and `else`: `NOT` with several conditions means "none of them", so a half-failed check would log nothing.
- **Ask the game, not the mod.** A check that calls the mod's own trigger, or adds up the mod's own numbers, stays green when these are wrong. Read the gold, the prestige, the levy or vanilla's own decision, and check at a time when a wrong result would differ from nothing at all.
- **One name per check, values after `: `**, and print the ruler's name and id. A failure has to be traceable without playing it again.
- **A ruler belongs to one test.** Set the character flag `ck2test_ruler` on whoever you take, take only rulers without it, and clear it when done. Free rulers are scarce: take a vassal where any ruler will do, and start your own war if you find none.
- **Who holds the test's events must not die.** Their later events die with them, and the checks never report. Give them `add_trait = immortal` when the test takes them (no death of age or illness; war and murder stay possible).
- **Put back what you change** in a ruler's faith, land or wars.
- **Don't count on the AI's choice.** Make the option you need the only one. It has passed over an option weighted a hundred to one.
- **Start a day or more after the save loads.** Levies read 0 on the first day.
- **What two mods do to each other** goes in `tests/game/_joint/<case>/`.
- **Generated tests:** change the table or script in `tools/gen/`, run it, and commit both. So far: all of Reminders' and Gold Loans' events, part of Commissioned Books' (`cbktest_gen_effects.txt`), and the joint cases `debt_war` and `fleet_loan`. `tests/test_gen_tests.py` fails when one was changed by hand.

## Files

`events/` and `common/` hold the test script, `log_checks.txt` counts lines and runs (`tools/harness.py`), `save_checks.txt` reads the year's last save (`tools/ck2save.py`, which also reads any save by hand), `ui/` holds the menu tests (`.claude/rules/menu-tests.md`).
