# Carousing Invitations

One decision invites every eligible guest to your carouse. Needs the Way of Life DLC. Design and vanilla findings: issue #71.

**Status:** v0.1, built 2026-11-28 from the design agreed in #71. Not yet played by a person. The tests in `tests/game/carousing_invites/` play it in the game for a year with AI hosts, with every DLC and without: the invitations, the usual letter and its answer, the party with exactly the guests who accepted, its end, and the guests set free. The summary window was checked as the Byzantine emperor. A test that clicks the decision itself passed with every DLC ([run 51747346317](https://github.com/senomorf/ck2-mods/actions/runs/51747346317)).

## What it does

Adds the decision **Invite Everyone to a Carouse** for a player whose focus is Carousing. One click sends an invitation to everyone the game would let you invite one at a time. AI guests answer at once, and one window sums up who is coming and who refused. The party itself is the game's own.

## Why

In the base game you invite a guest from their diplomacy menu, one guest per click, and every answer comes back as a separate letter. Nothing stops you from inviting a whole realm; only the clicking does, which can run to hundreds. A focus is meant to be a choice that pays off, not a chore, so this mod removes the clicking and leaves the rules on who may come, and what an answer costs, as they are.

History plays little part: the mod changes how invitations are sent, not what a carouse is.

## How it works

1. While you have the Carousing focus, the decision shows in the Decisions menu. It can be taken when you are at peace and at least one guest can be invited.
2. It picks out everyone in your top liege's realm who passes the game's own invitation rules: an adult within diplomatic range, free, not at war, not busy with another event, not already carousing or invited, and not someone who refused you in the past two years.
3. Each AI guest answers on the spot, with the same odds the AI uses for the game's invitation letter (drunkards and hedonists say yes, rivals and the depressed say no, and so on).
4. The answers have the game's usual results. A guest who accepts likes you a little more (+5) for a year, which is what makes them a guest of the party. A refusal costs you 3 prestige, and you can't invite that guest again for two years. A zealous Muslim or a guru may refuse and condemn your decadence: they gain piety and prestige, you lose 10 prestige, and you both think less of each other.
5. A guest played by a person, such as a friend's ruler in multiplayer, gets the game's usual letter a week later and answers it themselves.
6. A window lists how many were invited, accepted and refused, and what the refusals cost. Hovering its button names up to eight guests who accepted and eight who refused, and counts the rest. The people who matter to you come first: close family, friends, rivals and lovers, your councillors, your vassals of count rank and up, kings, and anyone who condemned you.
7. Four months after the first invitation the game holds the party with everyone who accepted, as it does for invitations sent by hand. If you had already invited some guests by hand, the party keeps that date.
8. The game marks a guest who accepts as busy until the party ends, and never tells a guest who has left your realm by then that it ended, so they would stay busy for good and miss every event that skips busy people. Ten days after the party the mod frees such guests.

## Balance

- **No cap and no fee** (owner's choice, 2026-11-28). The mod adds nothing the base game doesn't already allow; it only saves the clicks.
- **Refusals still cost prestige.** In the tests a little over half of the guests refused, so the price grows with the realm: a prince in Denmark lost 135 prestige (45 refusals of 79), the Khan of Liao 171 (57 of 105), and the Byzantine emperor 1,032 (344 of 603), which left him at -982. The decision's tooltip warns of this and the summary shows the total. The owner chose to keep this cost without a cap (2026-11-28, and again on 2026-12-24 with the emperor's figure in view): it is what the base game charges for the same invitations, and the mod is meant to remove clicks, not costs.
- **AI hosts are unchanged.** They still invite one guest at a time, so the mod doesn't make AI parties larger.
- **The game's timers stay:** invitations close 90 days after the first one, and a guest who has just caroused can't come again yet.

## What must hold

What the design and the owner's decisions promise, the in-game check, menu test (`ui/`) or tool test that fails when a promise breaks, and what that check would not notice (found by reading the tests, 2026-12-25).

| Rule | Check that goes red | What it misses |
| --- | --- | --- |
| The decision needs the Carousing focus | `no invitations without the Carousing focus` | |
| Only guests vanilla would let you invite are invited | `nobody the rules exclude can be invited` | diplomatic range, and who refused in the past two years |
| Everyone invited answers or gets vanilla's letter | `every invitation gets an answer or a letter`, `a guest sent vanilla's letter answers it` | |
| AI guests answer with vanilla's odds | Nothing yet | the odds are copied from vanilla by hand |
| A refusal costs what it does in vanilla, without a cap (owner, 2026-11-28 and 2026-12-24) | `the refusals cost the prestige the summary shows` | a price changed in both places |
| Who refused can't be asked again for two years | `a guest who declines can't be invited again`, `nobody is left to invite` | the two years are not waited out |
| Vanilla's own party takes place with those who accepted | `vanilla's party begins with the guests` | needs Way of Life |
| Nobody stays busy after the party | `a guest who left the realm before the party is free again`, `nobody is left busy after the party` | the second leaves out those who were at the party, whom vanilla frees |
| AI hosts still invite one guest at a time | Nothing yet | the decision asks for `ai = no` |

## Caveats

- **Needs Way of Life**, which gives the Carousing focus.
- **Not in wartime.** As in the base game, a host at war can't invite. The decision still shows in the list, but can't be taken until the war is over; the Byzantine emperor of the 1066 start is at war on the first day.
- **Who counts as invitable** copies the game's `invite_to_party` decision, courtiers included. That decision says `only_playable = yes`, which concerns the host, not the guest: vanilla's `order_to_take_vows` (`vanilla/decisions/dynasty_decisions.txt`) says the same and only takes targets with `is_ruler = no`, and the invitation letter WoL.4000 has its own odds for a courtier of the host (`liege` the host, `is_ruler = no`).
- **The summary doesn't name everyone.** A large realm has more guests than a tooltip can show: the campaign test's king invited 182. The rest appear only as counts; the game still shows the Carousing opinion on each guest who accepted.
- **Very large parties are untested.** Parties of 53 and 68 guests did not slow the month they lasted in the tests. [Unverified] One with hundreds of guests may, or may crowd the party's random events.
- If you close the game before closing the summary, its list of names is lost; the answers themselves have already taken effect.
- Two players hosting in the same realm on the same day could see each other's guests in their summaries' name lists. The answers are right either way.
- A later version may invite groups (court, vassals, council, friends) instead of everyone.

## Save and multiplayer

New decision, events and scripted triggers and effects only; no vanilla file is overridden. Existing saves should load with it [Inference: nothing is renamed or removed]. It changes the multiplayer checksum, so every player needs the same version.

## Files

| File | What |
| --- | --- |
| `decisions/cinv_decisions.txt` | The decision |
| `common/scripted_triggers/cinv_triggers.txt` | Who may host and who may be invited, copied from vanilla's `invite_to_party` |
| `common/scripted_effects/cinv_effects.txt` | Sending the invitations, the AI answers and their results |
| `events/cinv_events.txt` | The summary (`cinv.1`) and the relay that sends a human guest the vanilla letter (`cinv.2`) |
