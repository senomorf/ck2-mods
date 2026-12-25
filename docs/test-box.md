# The live test box

A container with the runner's image and the game, which a cloud session reaches over ssh. It answers in a minute what a campaign run answers in half an hour: does this effect work, where is this button. The homelab project runs it (senomorf/homelab#2440, private).

While CI is busy it is of little use, since it pauses for every ck2-mods job on its host. A `campaign` run started by hand with `mods` or `ui` is then quicker (four minutes of play in a two-hour turn on 2026-12-24).

## Connecting

- The session needs the `CK2_BOX_*` variables, which the `ck2-mod-dev` environment has had since 2026-11-13. They hold the box's keys: never print them.
- The session hook runs `tools/box-connect.sh` in the background. Its log, `/tmp/ck2box-connect.log`, ends with the box's status, or with a diagnosis if the box did not answer.
- `ssh ck2box CMD` runs CMD in the box, and the first command starts it. `ssh ck2box box-status` never does.
- There is no scp. Copy with `ssh ck2box 'cat F' > F`, or with tar.
- `tools/box-run.sh CMD` copies the working tree there, runs CMD and brings the reports back (`docs/test-pipeline.md`, "Trying effects by hand").
- Inside: the game at `/game`, Xvfb and xdotool. Start Xvfb and the game with `setsid nohup ... &`, so that they outlive the ssh command.
- `ssh ck2box box-stop` when done: the box shares its memory with the CI runner on that host.

## When it does not answer

| What you see | Meaning | What to do |
| --- | --- | --- |
| exit 75, "the box is paused until it ends" | a ck2-mods CI job runs on the host | wait for the job, or use a run by hand |
| ssh stops before its banner: a timeout, or `kex_exchange_identification` | the two ends don't find each other's relay, or the session's worker was restarted | run `tools/box-connect.sh` again. It pins the relay to the box's (needed since 2026-11-14) and restarts a daemon started without the pin |
| still nothing | the box's side | file the diagnosis that the script prints as a senomorf/homelab issue labelled `project:ck2-mods`. It holds no addresses |
| the ssh command itself dies | `pkill -f PATTERN` over ssh also matches the shell that carries the pattern | kill by process id |

Never copy `netbird status`, the box's address or the variables into this repo.
