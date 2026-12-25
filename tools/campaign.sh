#!/usr/bin/env bash
# Runtime smoke (roadmap #13, step 2): run CK2 for an in-game year with each mod and fail on new
# error.log lines that name the mod. The game runs headless (Xvfb, Mesa's software OpenGL) and is
# driven through its menus with xdotool clicks from steps files, with a screenshot at each `shot`.
#
# Usage: tools/campaign.sh [mod...]      no mod named: every mod under mods/ but _template
#        tools/campaign.sh --together [mod...]  the same mods, all loaded in one game (flow, 4)
#        tools/campaign.sh --steps FILE  probe: boot vanilla, follow one steps file, keep everything
#        tools/campaign.sh --soak YEARS [mod...]  the same mods in one long game (flow, 6)
#        tools/campaign.sh [--together] --ui MOD [TEST...]
#                                        only MOD's UI tests (flow, 5), all or the named ones, with MOD
#                                        alone or with every mod loaded
#        tools/campaign.sh --together --ui all
#                                        only the UI tests, every mod's (or those in CAMPAIGN_UI)
#        tools/campaign.sh --dlc         only count the DLC the game has active (docs/dlc-testing.md): load
#                                        a save with nothing but the harness's DLC probe, and stop once
#                                        it has reported. No mod is tested
#
# Flow:
#  1. vanilla: start a new game through the menus (tools/campaign/new_game.txt), run it at full
#     speed to the first yearly autosave (CAMPAIGN_START), keep that save, run on to CAMPAIGN_END.
#     Then load the kept save the way each mod does, with the game-day clock (tools/campaign/ticks),
#     and time that year's game days: the figure each mod's speed is compared with. With
#     CAMPAIGN_CACHE, all of this is kept for later jobs.
#     When the menus are slow, the CAMPAIGN_START autosave can be written while the steps still
#     run, or be passed: the first save dated CAMPAIGN_START or later is kept either way, and every
#     run counts its years from that save's date (both dates move by the same number of years).
#  2. each mod: put that save back as the only one, boot with the mod straight into it
#     (tools/campaign/continue.txt), run to CAMPAIGN_END. So each mod plays the same year as
#     vanilla did, from a save made without it: this also checks that existing saves load.
#     With CAMPAIGN_BASE (a git commit) naming a version of the mod that this one changes, that
#     version plays the year first, and this version loads its save and plays the next year:
#     a save made with the old version must load with the new one.
#     The mod is installed as a copy by tools/harness.py, which logs each of its events, event
#     options, decision effects and scripted effects as they run, and adds the mod's in-game
#     tests from tests/game/<mod>/, if any; then the game-day clock goes in, untraced.
#  3. report the mod run's error.log lines that vanilla's run does not have. Lines that name the
#     mod (its prefix, folder or one of its file names) fail the run; the rest are listed as
#     warnings, since the game's own runtime errors differ from run to run. Then the harness's
#     report (harness.txt): a failed test, unfinished tests, or, for a mod with tests, an event that
#     never fired, an option never chosen or a scripted effect that never ran fail the run too. Then the run's last save, read by tools/ck2save.py: the checks
#     in tests/game/<mod>/save_checks.txt, if there is one (save-checks.txt), and, when this
#     version loaded the base version's save, the mod's names that save holds and this version
#     no longer mentions (dangling.txt). A failed check or a dangling name fails the run.
#  4. with --together: one year, from vanilla's save, with all the mods loaded in the same game, each
#     with its in-game tests, to catch mods that break each other. Each mod's checks (3) then read
#     the shared logs and save: reports in _together/, each mod's part in _together/<mod>/. An error
#     line that names no mod is a warning, as in 3. CAMPAIGN_BASE does not apply. The joint tests
#     (tests/game/_joint/<case>/) whose mods are all loaded run in that game too, checked like a mod.
#  5. the UI tests (tests/game/<mod>/ui/): steps files that play a character and click the mod's menus.
#     Each starts the game anew from the same save, vanilla's first day (tools/campaign/day_one.txt,
#     kept in CAMPAIGN_CACHE), so the 1066 start's characters are alive, without the mods' test events.
#     After a mod's year they run with that mod alone; with --together, with all the mods loaded. A
#     failed step fails the run, and so does an error.log line that names the mod. Screenshots:
#     <report>/<mod>.ui.<test>/.
#     Each result is printed as soon as it is known, a mod's checks before its UI tests: a runner that
#     stops takes the reports with it.
#  6. with --soak YEARS: a long game from vanilla's save with all the mods and without their tests, so
#     only what happens in play runs them. Then the game starts again from the save it ended with and
#     plays one more year. Fails on a crash, a run that stops short, or an error.log line that names a
#     mod. Reports in _soak/ (the second game in _soak.reload/): milliseconds per game day in each
#     year next to vanilla's, how often each event, option, decision and scripted effect ran
#     (<mod>.traces.txt), and how much of each mod's state the save held after the first year and at
#     the end (<mod>.save-names.txt), since a count that only grows is a leak. Vanilla plays the same
#     years first, once per host: CAMPAIGN_CACHE keeps its figures.
#
# Steps files, one step per line ('#' starts a comment):
#   shot NAME               screenshot to <report>/NN-NAME.png
#   click X Y               move the pointer to X,Y, left-click, and go on, each once the game has drawn
#                           two new screens (tap)
#   rclick X Y              right-click there the same way, then the pointer leaves the windows (PARK)
#   hold X Y                the same as click, with the button held for 1 s: Find Characters' search
#                           box takes focus only this way (docs/ck2-notes.md)
#   move X Y                move the pointer to X,Y
#   seetext SECONDS TEXT    wait up to SECONDS, at least 15, until the screen shows TEXT, on one line,
#                           drawn with one of the game's fonts (tools/gametext.py); fails the run
#   clicktext SECONDS [+X+Y|@X] TEXT
#                           the same, then left-click the middle of TEXT, or X,Y pixels from it (-X-Y
#                           for left and up), or the place level with it X pixels from the screen's
#                           left edge, once that has lit up under the pointer (point). TEXT in
#                           several places: the topmost. The pointer leaves the windows after the click,
#                           as after rclick, and when the first look misses, since its tooltip can cover
#                           TEXT
#   movetext SECONDS [+X+Y|@X] TEXT
#                           the same with no click, for a tooltip
#   scrolltext SECONDS X Y TEXT
#                           wait up to SECONDS until the screen shows TEXT, for a list longer than its
#                           box: when it is not in sight, the mouse wheel over X,Y takes the list to its
#                           top, then down a little between looks, past SECONDS too as long as the list
#                           still moves; fails the run
#   key KEYSYM...           xdotool key (X keysyms: Escape, Return, grave, space), then wait as after
#                           click. After `key grave` it waits until the console has opened or closed on
#                           the screen (console_key)
#   type TEXT               type TEXT
#   wait SECONDS            sleep
#   focus                   give the game's window the X input focus
#   info                    log windows, pointer, CPUs, memory and the game's RSS
#   until SECONDS REGEX     wait up to SECONDS for REGEX in logs/game.log; fails the run
#   dlc NAME                UI tests: the rest needs this DLC (a name in tools/harness.py's DLC_NAMES);
#                           where it is off, the test ends here as "not run", which fails the run only
#                           when CK2_EXPECT_DLC promises that DLC
#   untilsave DATE SECONDS  wait up to SECONDS for a save dated DATE (Y.M.D) or later; fails the run
#   clickuntil X Y SECONDS REGEX
#                           click X,Y every few seconds until game.log gains a line matching REGEX;
#                           fails the run after SECONDS
#   repeat SECONDS REGEX FILE
#                           follow steps FILE (next to this one) again and again until game.log
#                           gains a line matching REGEX; fails the run after SECONDS
#   clickchange X Y SECONDS RX RY RW RH
#                           click X,Y until the RW x RH pixels at RX,RY differ between two looks
#                           5 s apart and again over the next 5 s, and neither of the last two
#                           looks has a red pixel (the date and speed sign, once the game runs:
#                           the sign is red while paused); fails the run after SECONDS
#   launch ARGS...          not a step: extra arguments for the game, read before it starts.
#                           %SAVE% stands for the name of the newest save in "save games"
#   effects FILE            not a step: a file of effects next to this one, copied to
#                           ck2test_effects.txt in the user folder before the game starts, where the
#                           console's `run ck2test_effects.txt` reads it
#
# Env: CK2_GAME_DIR, CK2_USER_DIR  as for tools/smoke.sh
#      CK2_STEAM_IPC               set by a runner with an offline Steam: the game connects to it and
#                                  counts its DLC (tools/steam-bridge.sh); the run refuses to start
#                                  when that Steam is missing. Empty: the game runs without Steam
#      CK2_DLC=off                 play without that Steam, even where there is one
#      CK2_EXPECT_DLC              the DLC the harness's report requires (docs/dlc-testing.md);
#                                  default `all` with Steam, none without
#      CAMPAIGN_OUT                reports (default campaign-reports/ in the repo)
#      CAMPAIGN_FROM               the date vanilla's new game starts on (default 1066.9.15). Another
#                                  date keeps its own part of CAMPAIGN_CACHE; the mods' in-game tests
#                                  are written for the default, so use it with --soak
#      CAMPAIGN_START, CAMPAIGN_END  dates (default the first two yearly autosaves after CAMPAIGN_FROM:
#                                  1067.1.1 and 1068.1.1)
#      CAMPAIGN_TIMEOUT            seconds each run may take to reach a date (default 1500)
#      CAMPAIGN_SOAK_TIMEOUT       --soak: seconds for each long game (default 900 per year)
#      CAMPAIGN_CACHE              a folder kept between runs (actions/cache): vanilla's save,
#                                  error lines and year, and base versions' saves; reused when there
#      CAMPAIGN_BASE               a commit with the previous version of the mods (the pull
#                                  request's base); unset, each mod loads vanilla's save
#      CAMPAIGN_SLOW_RATIO         warn when a mod's game days take this many times vanilla's (default
#                                  1.5) in both of two readings: above it, vanilla and then the mod
#                                  play the year again in the same job (speed_report)
#      CAMPAIGN_UI                 the mods whose UI tests run, separated by spaces (`none`: no mod's);
#                                  unset, every mod in the run
#      CAMPAIGN_PROBE_SAVE         --steps only: a save to put in "save games" first
#      CAMPAIGN_PROBE_MOD          --steps only: a mod folder to run with (the harness copy)
#      CAMPAIGN_PROBE_TESTS        --steps only: `no` leaves the mod's test events out of that copy
#      CAMPAIGN_PROBE_EFFECTS      --steps only: a file of effects to use in place of the steps file's
#                                  `effects` line (tools/campaign/run_effects.txt has none)
#
# Measured on the fleet runner, PR #15's probe runs (2026-11-13): the game runs full screen at
# 1280x720; a click lands only when the pointer moved about 2 s before it; keys did not reach the
# game in runs 4 and 11; the menus take about 6 minutes under llvmpipe. Coordinates in the steps
# files were read off those runs' screenshots.
set -euo pipefail
repo=$(cd "$(dirname "$0")/.." && pwd)
game=${CK2_GAME_DIR:-/game}
ud=${CK2_USER_DIR:-$HOME/.paradoxinteractive/Crusader Kings II}
out=${CAMPAIGN_OUT:-$repo/campaign-reports}
from=${CAMPAIGN_FROM:-1066.9.15}
[[ $from =~ ^[1-9][0-9]{2,3}\.[0-9]{1,2}\.[0-9]{1,2}$ ]] || { echo "campaign: CAMPAIGN_FROM is no date: $from" >&2; exit 2; }
start_date=${CAMPAIGN_START:-$((${from%%.*} + 1)).1.1}
end_date=${CAMPAIGN_END:-$((${start_date%%.*} + 1)).${start_date#*.}}
limit=${CAMPAIGN_TIMEOUT:-1500}
steps_dir=$repo/tools/campaign

probe='' together='' soak='' ui_only='' ui_names=()
if [ "${1:-}" = --steps ]; then probe=${2:?usage: tools/campaign.sh --steps FILE}; shift 2; fi
if [ "${1:-}" = --together ]; then together=1; shift; fi
if [ "${1:-}" = --soak ]; then
  soak=${2:-}; [[ $soak =~ ^[1-9][0-9]?$ ]] || { echo "usage: tools/campaign.sh --soak YEARS [mod...]" >&2; exit 2; }
  shift 2
fi
if [ "${1:-}" = --ui ]; then
  ui_only=${2:?usage: tools/campaign.sh [--together] --ui MOD [TEST...]}; shift 2; ui_names=("$@")
  for t in "${ui_names[@]}"; do
    [ -f "$repo/tests/game/$ui_only/ui/$t.txt" ] || { echo "campaign: no tests/game/$ui_only/ui/$t.txt" >&2; exit 2; }
  done
  if [ "$ui_only" = all ]; then
    [ -n "$together" ] && [ "${#ui_names[@]}" -eq 0 ] || { echo "usage: tools/campaign.sh --together --ui all" >&2; exit 2; }
  else
    compgen -G "$repo/tests/game/$ui_only/ui/*.txt" >/dev/null || { echo "campaign: $ui_only has no UI tests" >&2; exit 2; }
  fi
  if [ -n "$together" ]; then set --; else set -- "$ui_only"; fi
fi
dlc_only=''
if [ "${1:-}" = --dlc ]; then
  dlc_only=1; shift; [ "$#" -eq 0 ] || { echo "usage: tools/campaign.sh --dlc (it takes no mods)" >&2; exit 2; }
fi
if [ "$#" -gt 0 ]; then
  mods=("$@")
elif [ -n "$probe" ]; then
  mods=()
else
  mods=()
  for d in "$repo"/mods/*/; do d=${d%/}; d=${d##*/}; [[ $d == _* ]] || mods+=("$d"); done
fi
for m in "${mods[@]}"; do
  [ -d "$repo/mods/$m" ] && [ -f "$repo/mods/$m.mod" ] || { echo "campaign: no mods/$m with mods/$m.mod" >&2; exit 2; }
done
[ -x "$game/ck2" ] || { echo "campaign: no executable ck2 in $game (set CK2_GAME_DIR)" >&2; exit 2; }
for t in Xvfb xdotool xwd xwdtopnm pnmtopng; do
  command -v "$t" >/dev/null || { echo "campaign: $t is not installed" >&2; exit 2; }
done
if pgrep -x ck2 >/dev/null; then echo "campaign: ck2 is already running" >&2; exit 2; fi
unshare -rn true 2>/dev/null || { echo "campaign: cannot give the game a network namespace (unshare -rn)" >&2; exit 2; }
# shellcheck source=tools/steam-bridge.sh
. "$repo/tools/steam-bridge.sh"
steam_start campaign || { echo "::error title=no Steam on this runner::the DLC can't be tested (docs/dlc-testing.md, When DLC is missing)"; exit 2; }
if [ "$steam" = on ]; then
  export CK2_EXPECT_DLC=${CK2_EXPECT_DLC:-all}
  # Ask Steam first: a run without the DLC takes an hour on that runner and fails at its end.
  (cd "$game" && LD_LIBRARY_PATH="$game${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}" timeout 60 "${in_net[@]}" python3 "$repo/tools/steam_check.py" "$game") ||
    { echo "::error title=no DLC from this runner's Steam::no mod was tested (docs/dlc-testing.md, When DLC is missing)"; exit 2; }
  echo "campaign: the game uses this runner's offline Steam; DLC expected: $CK2_EXPECT_DLC"
fi

export DISPLAY=:${CAMPAIGN_DISPLAY:-98} SDL_AUDIODRIVER=${SDL_AUDIODRIVER:-dummy} LIBGL_ALWAYS_SOFTWARE=1
Xvfb "$DISPLAY" -screen 0 1280x720x24 -nolisten tcp -noreset >/dev/null 2>&1 &
xvfb=$!
pid=
work=$(mktemp -d)
cleanup() { [ -z "$pid" ] || kill -9 "$pid" 2>/dev/null || true; kill "$xvfb" 2>/dev/null || true; rm -rf "$work"; }
trap cleanup EXIT
sleep 2
kill -0 "$xvfb" 2>/dev/null || { echo "campaign: Xvfb did not start on $DISPLAY" >&2; exit 2; }
# picture: a hash of what the screen shows. Of the pixels only: xwd leaves a byte of each colour entry
# undefined, so two dumps of one picture differ (seen 2026-12-25).
picture() { xwd -root -display "$DISPLAY" 2>/dev/null | xwdtopnm 2>/dev/null | md5sum; }
# Nothing draws yet. If two looks differ now, `drawn` below would never wait for the game.
[ "$(picture)" = "$(picture)" ] || { echo "campaign: two looks at the same empty screen differ" >&2; exit 2; }
rm -rf "$out"; mkdir -p "$out" "$ud/mod"
saves="$ud/save games"

# The game fills in the rest of settings.txt with its defaults (probe run 1: autosave="YEARLY",
# compress_autosaves=no). has_disabled_welcome_screen=yes skips the main menu's welcome dialog.
# The mapRenderingOptions keys are the ones the game wrote; turning the decorations off is meant to
# spare llvmpipe some work. [Unverified] how much that speeds the game up.
write_settings() {
  cat > "$ud/settings.txt" <<'SETTINGS'
gui=
{
	language=l_english
	has_set_language=yes
}
has_disabled_welcome_screen=yes
hints=no
mapRenderingOptions=
{
	draw_terrain=yes
	draw_water=no
	draw_borders=yes
	draw_trees=no
	draw_rivers=no
	draw_postfx=no
	draw_sky=no
	draw_bloom=no
	draw_tooltips=yes
	draw_hires_terrain=no
	draw_citysprawl=no
}
province_embellishment=no
SETTINGS
}

# Y.M.D -> a number that sorts like the date.
datenum() { local y m d; IFS=. read -r y m d <<< "$1"; echo $((10#$y * 10000 + 10#$m * 100 + 10#$d)); }
next_year() { local y m d; IFS=. read -r y m d <<< "$1"; echo "$((10#$y + 1)).$m.$d"; }
# newest_save: "MTIME PATH" of the newest save, MTIME in whole seconds.
newest_save() { find "$saves" -name '*.ck2' -printf '%T@ %p\n' 2>/dev/null | sort -rn | head -n 1 | sed -E 's/^([0-9]+)[.0-9]* /\1 /'; }
# save_date FILE: the game date in a save, or nothing. Probe run 12 (2026-11-13) wrote two
# autosaves (21 and 24 MB, compress_autosaves=no) whose first 64 KB had no line starting with
# date=, so this reads the first MB, takes date= after any non-name character, and opens a zip.
save_date() {
  python3 -I - "$1" <<'PY' 2>/dev/null || true
import re, sys, zipfile
p = sys.argv[1]
if zipfile.is_zipfile(p):
    with zipfile.ZipFile(p) as z:
        name = max(z.infolist(), key=lambda i: i.file_size).filename
        data = z.open(name).read(1 << 20)
else:
    with open(p, 'rb') as f:
        data = f.read(1 << 20)
m = re.search(rb'(?:^|[^_A-Za-z0-9])date="?([0-9]+[.][0-9]+[.][0-9]+)', data)
if m:
    print(m.group(1).decode())
PY
}
# save_head FILE: the first bytes of a save, escaped, for the log.
save_head() { python3 -I -c 'import sys; print(repr(open(sys.argv[1], "rb").read(160)))' "$1" 2>/dev/null || true; }

# watch_dlc: once the loaded game has logged its DLC (the harness's probe, on load), print the report's
# "DLC active:" line and keep it in $dest/dlc.txt. The reports come at the end of a run that can take an
# hour, and a run with a DLC missing is not worth waiting for. Ends with the game.
watch_dlc() {
  local s line
  while kill -0 "$pid" 2>/dev/null; do
    if grep -qaF 'CK2TEST dlc ' "$ud/logs/game.log" 2>/dev/null; then
      s=0; python3 "$repo/tools/harness.py" dlc "$ud/logs/game.log" > "$dest/dlc.tmp" || s=$?
      if [ "$s" != 3 ]; then
        while IFS= read -r line; do log "$line"; done < "$dest/dlc.tmp"
        mv "$dest/dlc.tmp" "$dest/dlc.txt"; return
      fi
    fi
    sleep 2
  done
}

# The game-day clock (#40): tools/campaign/ticks, added to each mod's copy and loaded as a mod of its
# own in vanilla's timed runs, logs `CK2TEST tick` every 30 game days. watch_ticks notes the wall time
# each tick line reaches game.log, in $dest/ticks.txt ("<epoch seconds> <game date>"); it ends with
# the game. tick_rate turns that into milliseconds per game day.
ticks=$steps_dir/ticks
watch_ticks() {
  local l
  tail -n +1 -F -s 0.2 --pid="$pid" "$ud/logs/game.log" 2>/dev/null | while IFS= read -r l; do
    if [[ $l =~ EVENT\ \[([0-9.]+)\]:CK2TEST\ tick ]]; then printf '%s %s\n' "$EPOCHREALTIME" "${BASH_REMATCH[1]}"; fi
  done > "$dest/ticks.txt"
}
# tick_rate FILE TO: "MS DAYS", the milliseconds per game day from the first tick dated 1 July or later
# in the year before TO to the last tick before TO, and the days between them; nothing with fewer
# than two such ticks. The window starts half a year in, when continue.txt's steps are long done and
# the game runs at full speed on every host, and both its ends are dates the game sets, so neither
# the steps nor the unpause click move it. The game has no leap years.
tick_rate() {
  python3 -I - "$@" <<'PY' 2>/dev/null || true
import sys
start = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]
def day(d):
    y, m, dd = (int(x) for x in d.split("."))
    return y * 365 + start[m - 1] + dd - 1
hi = day(sys.argv[2])
lo = day(f"{int(sys.argv[2].split('.')[0]) - 1}.7.1")
first = {}
for line in open(sys.argv[1]):
    t, d = line.split()
    first.setdefault(day(d), float(t))  # both chains log on the same day: keep the first line
pts = sorted((k, v) for k, v in first.items() if lo <= k < hi)
if len(pts) >= 2:
    (d0, t0), (d1, t1) = pts[0], pts[-1]
    print(round(1000 * (t1 - t0) / (d1 - d0)), d1 - d0)
PY
}
# Lines compared without their leading [file:line]: tags, which move between game builds.
norm() { sed -E 's/\r$//; s/^(\[[^]]*\])+[[:space:]]*:?[[:space:]]*//; s/[[:space:]]+$//' "$@" | grep -v '^$' || true; }

dest='' n=0 result=''
log() { printf '%5ss %s\n' "$SECONDS" "$*" | tee -a "$dest/steps.log"; }
shot() {
  xwd -root -display "$DISPLAY" 2>/dev/null | xwdtopnm 2>/dev/null | pnmtopng > "$dest/$(printf '%02d' "$n")-$1.png" 2>/dev/null \
    || echo "campaign: screenshot $1 failed" >&2
}
# fail WHY: set $result, saying so when the game was already gone: a step that waits for it then stops
# early, and "timed out" alone hid that the game had aborted (run 51670162728).
fail() {
  [ -z "$pid" ] || kill -0 "$pid" 2>/dev/null || set -- "the game ended by itself, $1"
  result=$1; shot failed
}
# watch_disk: while the game runs, keep the least free space seen, in MiB, where it and this script
# write, in $dest/disk-free.txt. disk_note: a few words on it when the run in $dest came close to
# none, for the reports: on that run nyx had 74 MB left, the game aborted while loading, and all six
# mods read as failed.
watch_disk() {
  local low='' free
  while kill -0 "$pid" 2>/dev/null; do
    free=$(df -Pm "$ud" "$work" "$out" 2>/dev/null | awk 'NR > 1 { print $4 }' | sort -n | head -n 1) || true
    if [ -n "$free" ] && { [ -z "$low" ] || [ "$free" -lt "$low" ]; }; then low=$free; echo "$low" > "$dest/disk-free.txt"; fi
    sleep 2
  done 2>/dev/null || true
}
disk_note() {
  local low
  [ -f "$dest/disk-free.txt" ] || return 0
  low=$(cat "$dest/disk-free.txt")   # empty: not even this could be written
  [ "${low:-0}" -ge 1024 ] || echo "; the disk was almost full (${low:-0} MiB free): a failure here may not be a mod's fault"
}
# cpu_now: the game's CPU seconds so far, user and system, all its threads (unshare execs the game, so
# $pid is the game). Nothing when the game is gone.
cpu_now() {
  local s f
  s=$(cat "/proc/$pid/stat" 2>/dev/null) || return 0
  read -ra f <<< "${s##*) }"   # fields from the 3rd on: utime is the 14th, stime the 15th
  echo $(((f[11] + f[12]) / $(getconf CLK_TCK)))
}
# throttled: seconds this job's cgroup has been held back by its CPU limit (cpu.max), or nothing.
throttled() { awk '$1 == "throttled_usec" { printf "%d\n", $2 / 1000000 }' /sys/fs/cgroup/cpu.stat 2>/dev/null || true; }
# year_begin, then year_end: the game's CPU seconds for a year of play ($ycpu, empty if unknown) and a
# log line on what the job saw of its host meanwhile (#40: the same year took 118 s in one job and
# 213 s in another).
year_begin() { yc0=$(cpu_now); yth0=$(throttled); }
# year_start: after continue.txt, a loaded save's year runs from the click that unpaused the game
# ($unpaused), so the seconds the steps take after it at slower speeds count too. Measured from the
# end of the steps instead, on a host where a year takes 23 s the steps covered much of the year, and
# the same mod's year read 13 s in one job and 24 s in another (#40). Sets $t0.
year_start() {
  if [ -n "$unpaused" ]; then t0=$unpaused; else t0=$SECONDS; year_begin; fi
}
year_end() {
  local c th
  c=$(cpu_now); th=$(throttled); ycpu=
  [ -z "$c" ] || [ -z "$yc0" ] || ycpu=$((c - yc0))
  log "  year: game CPU ${ycpu:-?}s; host: load $(cut -d' ' -f1-3 /proc/loadavg)," \
    "MemAvailable $(awk '/^MemAvailable/ { print int($2 / 1024) }' /proc/meminfo) MiB," \
    "cpu.max $(cat /sys/fs/cgroup/cpu.max 2>/dev/null || echo none), throttled $([ -n "$th" ] && [ -n "$yth0" ] && echo "$((th - yth0))s" || echo "?")"
}
# region X Y W H: a hash of those pixels on the screen and how many are red, or nothing.
region() {
  xwd -root -display "$DISPLAY" 2>/dev/null | xwdtopnm 2>/dev/null | python3 -I -c '
import hashlib, re, sys
x, y, cw, ch = map(int, sys.argv[1:5])
d = sys.stdin.buffer.read()
m = re.match(rb"P6\s+(?:#[^\n]*\n\s*)*(\d+)\s+(\d+)\s+255\s", d)
if not m:
    sys.exit(1)
w, px = int(m[1]), d[m.end():]
rows = b"".join(px[((y + r) * w + x) * 3:((y + r) * w + x + cw) * 3] for r in range(ch))
if len(rows) != cw * ch * 3:
    sys.exit(1)
reds = sum(1 for k in range(0, len(rows), 3) if rows[k] > 150 and rows[k + 1] < 100 and rows[k + 2] < 100)
print(hashlib.md5(rows).hexdigest()[:12], reds)
' "$@" 2>/dev/null || true
}

# wait_save DATE SECONDS [any]: wait for a save written after this call whose date is DATE or
# later, or whose date can't be read (then the first such save counts, with a warning); keep its
# path in $save. 1 when none comes. Saves written before the call don't count, unless the third
# word is `any`: then the newest save already there counts too. The runs that load a save use
# `any`: on a fast host the game can write the year's save while continue.txt's steps still run
# (CI, 2026-11-16: a 1068 run on nyx missed its 1069.1.1 save and stopped at 1070.1.1), and their
# starting save is dated before the date they wait for, so it never counts.
save=
wait_save() {
  local want=$1 secs=$2 t0=$SECONDS since mt f got size
  since=$(date +%s); [ "${3:-}" != any ] || since=0
  while :; do
    read -r mt f <<< "$(newest_save)" || true
    if [ -n "${f:-}" ] && [ "$mt" -gt "$since" ]; then
      size=-1   # the game writes a 20+ MB save over a few seconds: wait until it stops growing
      while [ "$size" != "$(stat -c %s "$f" 2>/dev/null)" ]; do size=$(stat -c %s "$f" 2>/dev/null); sleep 3; done
      got=$(save_date "$f")
      if [ -z "$got" ]; then
        log "  warning: no date found in $(basename "$f") ($size bytes), counting it as $want; it starts: $(save_head "$f")"
        save=$f; return 0
      fi
      if [ "$(datenum "$got")" -ge "$(datenum "$want")" ]; then
        log "  save dated $got after $((SECONDS - t0))s ($(basename "$f"), $size bytes)"; save=$f; return 0
      fi
      since=$mt
    fi
    if [ $((SECONDS - t0)) -ge "$secs" ] || ! kill -0 "$pid" 2>/dev/null; then
      log "  no save dated $want or later in $((SECONDS - t0))s"; return 1
    fi
    sleep 10
  done
}

# find_text SECONDS TEXT [park]: wait until the screen shows TEXT; its centre in $tx $ty, or 1. With
# park, a first look that misses moves the pointer off the windows, since a tooltip under it can cover
# TEXT (the diplomacy menu's, on the first run in the game, 2026-12-24). It looks twice at least: on
# dunkirk one look took all of 15 s, and the text was free only after the move (run 51763787120).
find_text() {
  local secs=$1 text=$2 park=${3:-} t0=$SECONDS hits looks=0
  while :; do
    looks=$((looks + 1))
    hits=$(xwd -root -display "$DISPLAY" 2>/dev/null | xwdtopnm 2>/dev/null \
      | CK2_GAME_DIR=$game python3 "$repo/tools/gametext.py" find - "$text" 2>>"$dest/gametext.log") || hits=
    if [ -n "$hits" ]; then
      read -r tx ty _ <<< "$hits"
      log "  \"$text\" at ${hits//$'\n'/, } after $((SECONDS - t0))s"; return 0
    fi
    if { [ $((SECONDS - t0)) -ge "$secs" ] && [ "$looks" -ge 2 ]; } || ! kill -0 "$pid" 2>/dev/null; then
      log "  \"$text\" not on the screen in $((SECONDS - t0))s ($looks looks)"; return 1
    fi
    [ -z "$park" ] || { xdotool mousemove "${PARK[@]}"; park=''; drawn 2 6; }
    sleep 1
  done
}

# matches REGEX: how many game.log lines match REGEX.
matches() { local c; c=$(grep -acE "$1" "$ud/logs/game.log" 2>/dev/null) || true; echo "${c:-0}"; }
# launch_args FILE: the game arguments FILE's launch lines give, one per line, %SAVE% and %FROM% filled in.
launch_args() {
  local line cmd rest sv a words
  sv=$(newest_save) || true; sv=${sv#* }; sv=${sv##*/}
  while IFS= read -r line || [ -n "$line" ]; do
    line=${line%%#*}; read -r cmd rest <<< "$line" || true
    [ "${cmd:-}" = launch ] || continue
    read -ra words <<< "$rest"
    for a in "${words[@]}"; do a=${a//%SAVE%/$sv}; printf '%s\n' "${a//%FROM%/$from}"; done
  done < "$1"
}

# put_effects FILE [EFFECTS]: ck2test_effects.txt, from EFFECTS or the file FILE's `effects` line names;
# without either there is none, so a run never finds an earlier one's.
put_effects() {
  local line cmd rest fx=${2:-} here
  here=$(dirname "$1")
  if [ -z "$fx" ]; then
    while IFS= read -r line || [ -n "$line" ]; do
      line=${line%%#*}; read -r cmd rest <<< "$line" || true
      [ "${cmd:-}" != effects ] || fx=$here/$rest
    done < "$1"
  fi
  rm -f "$ud/ck2test_effects.txt"
  [ -z "$fx" ] || cp "$fx" "$ud/ck2test_effects.txt"
}

# run_steps FILE: follow a steps file; sets $result on a failure and returns 1. A clickchange that
# sees the game run sets $unpaused (the seconds count at the click that unpaused it) and starts
# year_begin's CPU count at that click.
unpaused=''
# Mouse wheel clicks between two looks of scrolltext: few enough not to skip rows. Six clicks took the
# decisions list 4 rows down, to its end (CI run 51654567281); its box shows 7.
WHEEL=2
# Where the pointer rests: the minimap's frame, above the minimap, which has no tooltip of its own
# [Unverified]. On bare map (980,300) a province's tooltip covered the right side of the event window.
PARK=(1110 481)
# drawn N SECONDS: wait until the screen has changed N times, SECONDS at most. In a paused game little
# moves (a spot on the map, which a window can cover), and in the lobby nothing, so running out of time
# can also mean a screen that stands still.
drawn() {
  local t0=$SECONDS last now seen=0
  last=$(picture)
  while [ "$seen" -lt "$1" ]; do
    if [ $((SECONDS - t0)) -ge "$2" ]; then log "  $seen new screen(s) in ${2}s: a slow game, or a still screen"; return 0; fi
    sleep 0.2
    now=$(picture)
    [ "$now" = "$last" ] || { seen=$((seen + 1)) last=$now; }
  done
}
# tap BUTTON X Y: click there. The game takes in the pointer, the clicks and the keys once per screen it
# draws, so each waits for two. Frozen on purpose (run 51836548680), it took a click that came with the
# move at the pointer's old place, and after a click and an F6 in one screen the click's window was on
# top, as when found_company failed on dunkirk (run 51826367690).
tap() {
  xdotool mousemove "$2" "$3" sleep 2; drawn 2 6
  xdotool click "$1" sleep 1; drawn 2 6
}
# point X Y: move the pointer there and wait until the pixels under it change, 6 s at most: a button or a
# menu entry lights up once the game has seen the pointer on it. In #133's probes before this wait no
# click on a lit one was lost (27 tries), and 6 of 15 on an unlit one were, after two new screens or not.
point() {
  local was now t0=$SECONDS
  [[ $(xdotool getmouselocation 2>/dev/null) != "x:$1 y:$2 "* ]] || return 0   # it rests there: lit already
  was=$(region $(($1 - 20)) $(($2 - 5)) 40 10) || was=
  xdotool mousemove "$1" "$2"
  while now=$(region $(($1 - 20)) $(($2 - 5)) 40 10) || now=; [ -z "$now" ] || [ "$now" = "$was" ]; do
    if [ $((SECONDS - t0)) -ge 6 ]; then log "  nothing lit up under the pointer in 6s"; return 0; fi
    sleep 0.2
  done
}
# press BUTTON X Y: tap, then take the pointer off the windows (PARK).
press() { tap "$@"; xdotool mousemove "${PARK[@]}"; }
# console_shown: whether the console is on the screen, `yes` or `no`: six pixels of its entry line's top
# and bottom borders, the same on every screenshot of it so far, from both runners.
console_shown() {
  xwd -root -display "$DISPLAY" 2>/dev/null | xwdtopnm 2>/dev/null | python3 -I -c '
import re, sys
d = sys.stdin.buffer.read()
m = re.match(rb"P6\s+(?:#[^\n]*\n\s*)*(\d+)\s+(\d+)\s+255\s", d)
border = {208: (107, 103, 109), 255: (120, 114, 124), 302: (128, 123, 136),
          349: (128, 127, 137), 396: (135, 135, 142), 443: (127, 126, 133)}
def near(x, y, want):
    at = m.end() + (y * int(m[1]) + x) * 3
    return len(d) >= at + 3 and all(abs(a - b) <= 8 for a, b in zip(d[at:at + 3], want))
print("yes" if m and all(near(x, y, c) for y in (666, 694) for x, c in border.items()) else "no")
' 2>/dev/null || echo no
}
# console_key: press the key that opens and closes the console, and wait until it has, 20 s at most. A slow
# machine took more than 3 s to open it (run 51687711269): the first letters typed went to the map,
# where a space starts the clock, and the console got half a command.
console_key() {
  local was t0; was=$(console_shown); t0=$SECONDS
  xdotool key --delay 150 grave
  while [ "$(console_shown)" = "$was" ]; do
    if [ $((SECONDS - t0)) -ge 20 ]; then log "  no console seen to open or close in 20s"; return 0; fi
    sleep 0.5
  done
}
run_steps() {
  local line cmd rest x y tx ty secs re t0 wid keys c0 file tries still here rx ry rw rh h0 h1 h2 tc cc thc
  here=$(dirname "$1")
  unpaused=
  while IFS= read -r line || [ -n "$line" ]; do
    line=${line%%#*}; read -r cmd rest <<< "$line" || true
    [ -n "${cmd:-}" ] && [ "$cmd" != launch ] && [ "$cmd" != effects ] || continue
    n=$((n + 1))
    kill -0 "$pid" 2>/dev/null || { log "step $n: the game is not running"; result=exited; return 1; }
    log "step $n: $cmd $rest"
    case $cmd in
      shot) shot "$rest" ;;
      click) read -r x y <<< "$rest"; tap 1 "$x" "$y" ;;
      rclick) read -r x y <<< "$rest"; press 3 "$x" "$y" ;;
      hold) read -r x y <<< "$rest"; xdotool mousemove "$x" "$y" sleep 2; drawn 2 6; xdotool mousedown 1 sleep 1 mouseup 1; drawn 2 6 ;;
      move) read -r x y <<< "$rest"; xdotool mousemove "$x" "$y" ;;
      seetext | clicktext | movetext)
        read -r secs re <<< "$rest"; x=0 y=0 rx='' file=''
        if [[ $cmd != seetext && $re =~ ^([+-][0-9]+)([+-][0-9]+)\ (.*)$ ]]; then
          x=${BASH_REMATCH[1]} y=${BASH_REMATCH[2]} re=${BASH_REMATCH[3]}
        elif [[ $cmd != seetext && $re =~ ^@([0-9]+)\ (.*)$ ]]; then
          rx=${BASH_REMATCH[1]} re=${BASH_REMATCH[2]}
        fi
        [ "$cmd" = seetext ] || file=park
        # A busy machine took longer than 5 s to take a tooltip off the text under it (run 51727879477).
        [ "$secs" -ge 15 ] || secs=15
        find_text "$secs" "$re" "$file" || { fail "text not found at step $n"; return 1; }
        [ -z "$rx" ] || tx=$rx
        # After a click the pointer leaves: resting there, it raises tooltips over the next window.
        case $cmd in
          clicktext) point $((tx + x)) $((ty + y)); press 1 $((tx + x)) $((ty + y)) ;;
          movetext) xdotool mousemove $((tx + x)) $((ty + y)) ;;
        esac
        ;;
      scrolltext)
        # Past SECONDS it goes on while the list still moves: on a busy host the looks were slow and wheel
        # clicks were lost, so 200 s ended six rows above the text (run 51814182190).
        read -r secs x y re <<< "$rest"; t0=$SECONDS tries=0 still=0 h0=''
        until find_text 0 "$re"; do
          h1=$(region $((x - 60)) $((y - 40)) 120 80) || h1=''
          if [ "$h1" = "$h0" ]; then still=$((still + 1)); else still=0; fi
          h0=$h1
          if { [ $((SECONDS - t0)) -ge "$secs" ] && [ "$still" -ge 3 ]; } || [ "$tries" -ge 100 ] || ! kill -0 "$pid" 2>/dev/null; then
            log "  the list was moved $tries times and stood still for the last $still"
            fail "text not found at step $n"; return 1
          fi
          tries=$((tries + 1)) keys=(--repeat "$WHEEL" --delay 100 5)
          [ "$tries" -gt 1 ] || keys=(--repeat 100 --delay 20 4)   # first to the top, wherever the list stood
          xdotool mousemove "$x" "$y" sleep 0.5; drawn 2 6   # as in press: before that the wheel is lost
          xdotool click "${keys[@]}" sleep 0.5; drawn 2 6; xdotool mousemove "${PARK[@]}" sleep 1
        done
        ;;
      key)
        if [ "$rest" = grave ]; then console_key; else read -ra keys <<< "$rest"; xdotool key --delay 150 "${keys[@]}"; drawn 2 6; fi ;;
      type) xdotool type --delay 100 "$rest" ;;
      wait) sleep "$rest" ;;
      focus)
        wid=$(xdotool search --onlyvisible --name '^ck2$' 2>/dev/null | head -n 1 || true)
        if [ -n "$wid" ]; then xdotool windowfocus --sync "$wid" || true; log "  focus: $(xdotool getwindowfocus 2>&1)"; else log "  no ck2 window"; fi
        ;;
      info)
        { xdotool search --onlyvisible --name . getwindowname %@ getwindowgeometry %@; xdotool getmouselocation --shell
          echo "cpus: $(nproc)"; grep -E '^(MemTotal|MemAvailable)' /proc/meminfo; cat /sys/fs/cgroup/memory.max 2>/dev/null
          ps -o rss=,etime= -p "$pid" | awk '{print "ck2 rss MiB: " int($1/1024) ", running " $2}'; } 2>&1 | tee -a "$dest/steps.log" || true
        ;;
      until)
        read -r secs re <<< "$rest"
        t0=$SECONDS
        until grep -aqsE "$re" "$ud/logs/game.log"; do
          if [ $((SECONDS - t0)) -ge "$secs" ] || ! kill -0 "$pid" 2>/dev/null; then break; fi
          sleep 2
        done
        if grep -aqsE "$re" "$ud/logs/game.log"; then
          t0=$((SECONDS - t0)); log "  found after ${t0}s"
          # A slow host also draws the loaded map slowly, and loses keys meanwhile: after a 90 s load the
          # console was not open yet 28 s later, and what was typed for it hit the game's own hotkeys (run
          # 51693285871). Loads usually take 12 to 33 s, so the steps' own waits are for those.
          if [[ $re == *"Launching SINGLEPLAYER-game"* ]] && [ "$t0" -gt 30 ]; then log "  a slow load: $((t0 - 30))s more"; sleep $((t0 - 30)); fi
        else log "  not found in ${secs}s"; fail "timed out at step $n"; return 1; fi
        ;;
      dlc)
        # The harness's probe logs each DLC as on or off when a save loads (tools/harness.py).
        t0=$SECONDS
        until grep -aqsE "CK2TEST dlc $rest (on|off)" "$ud/logs/game.log" || [ $((SECONDS - t0)) -ge 30 ]; do sleep 2; done
        if grep -aqs "CK2TEST dlc $rest on" "$ud/logs/game.log"; then log "  on"
        elif grep -aqs "CK2TEST dlc $rest off" "$ud/logs/game.log"; then
          log "  off"; result="not run: needs $rest, which is not active"; return 1
        else log "  the DLC probe did not report it"; fail "no word on DLC at step $n"; return 1; fi
        ;;
      untilsave) read -r x secs <<< "$rest"; wait_save "$x" "$secs" || { fail "no save by $x at step $n"; return 1; } ;;
      clickuntil)
        read -r x y secs re <<< "$rest"
        t0=$SECONDS c0=$(matches "$re") tries=0
        while [ "$(matches "$re")" -le "$c0" ]; do
          if [ $((SECONDS - t0)) -ge "$secs" ] || ! kill -0 "$pid" 2>/dev/null; then
            log "  no match in ${secs}s ($tries clicks)"; fail "timed out at step $n"; return 1
          fi
          tap 1 "$x" "$y"; tries=$((tries + 1))
          for _ in 1 2 3; do sleep 1; [ "$(matches "$re")" -le "$c0" ] || break; done
        done
        log "  matched after $((SECONDS - t0))s ($tries clicks)"
        ;;
      clickchange)
        # A click on a screen that is still loading is lost: PR #27's run 43531833583 clicked the
        # date 10 s after "Launching SINGLEPLAYER-game", before the map had finished drawing, and
        # the game stayed paused for 25 minutes. The region must change twice in a row, 5 s apart:
        # one change can be the screen finishing its first draw, and on a box run (2026-11-14) a
        # single change 11 s after launch passed while the game stayed paused at 1067.1.1. A running
        # date keeps changing. All looks are taken with the pointer away, and each is logged: on a
        # later box run, two changes after one click passed while the date's pixels stayed the same
        # in every screenshot, so the region also takes in the speed sign, which is red only while
        # paused (screenshots of a paused and a running game, 2026-11-14), and a failed look is not
        # a change.
        read -r x y secs rx ry rw rh <<< "$rest"
        t0=$SECONDS tries=0
        while :; do
          if [ $((SECONDS - t0)) -ge "$secs" ] || ! kill -0 "$pid" 2>/dev/null; then
            log "  nothing kept changing in ${secs}s ($tries clicks)"; fail "timed out at step $n"; return 1
          fi
          xdotool mousemove "$x" "$y" sleep 2; tc=$SECONDS cc=$(cpu_now) thc=$(throttled)
          xdotool click 1 sleep 1 mousemove 640 600; tries=$((tries + 1))
          sleep 2; h0=$(region "$rx" "$ry" "$rw" "$rh"); sleep 5; h1=$(region "$rx" "$ry" "$rw" "$rh")
          sleep 5; h2=$(region "$rx" "$ry" "$rw" "$rh")
          log "  looks (hash red): ${h0:-none} / ${h1:-none} / ${h2:-none}"
          # No red, but not two changes: the game runs, and a day takes longer than the looks are apart
          # (dunkirk's test box, 2026-12-25). Another click would pause it, so look again instead.
          for _ in 1 2 3 4 5 6; do
            if [ "${h1#* }" != 0 ] || [ "${h2#* }" != 0 ] || { [ "$h0" != "$h1" ] && [ "$h1" != "$h2" ]; }; then break; fi
            if [ "$h1" != "$h2" ]; then h0=$h1 h1=$h2; fi
            sleep 5; h2=$(region "$rx" "$ry" "$rw" "$rh")
            log "  looks (hash red): ${h0:-none} / ${h1:-none} / ${h2:-none}"
          done
          # A failed look is empty and is no change; a red pixel is the pause sign.
          [ -n "$h0" ] && [ -n "$h1" ] && [ -n "$h2" ] && [ "$h0" != "$h1" ] && [ "$h1" != "$h2" ] \
            && [ "${h1#* }" = 0 ] && [ "${h2#* }" = 0 ] && break
        done
        log "  kept changing after $((SECONDS - t0))s ($tries clicks)"
        unpaused=$tc yc0=$cc yth0=$thc
        ;;
      repeat)
        read -r secs re <<< "$rest"; file=${re##* }; re=${re% *}
        t0=$SECONDS c0=$(matches "$re") tries=0
        while [ "$(matches "$re")" -le "$c0" ]; do
          if [ $((SECONDS - t0)) -ge "$secs" ] || ! kill -0 "$pid" 2>/dev/null; then
            log "  no match in ${secs}s ($tries rounds)"; fail "timed out at step $n"; return 1
          fi
          tries=$((tries + 1)); log "  round $tries of $file"
          run_steps "$here/$file" || return 1
          for _ in 1 2 3 4 5 6; do sleep 1; [ "$(matches "$re")" -le "$c0" ] || break; done
        done
        log "  matched after $((SECONDS - t0))s ($tries rounds)"
        ;;
      *) log "  unknown step"; fail "bad step $n"; return 1 ;;
    esac
  done < "$1"
}

# start NAME [game args...]: boot the game with a fresh report folder $dest.
start() {
  dest="$out/$1"; shift
  n=0 result=ok
  rm -rf "$dest" "$ud/logs"; mkdir -p "$dest"
  write_settings
  : > "$work/started"
  (cd "$game" && LD_LIBRARY_PATH="$game${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}" exec "${in_net[@]}" ./ck2 -skiplauncher -debugscripts "$@") \
    > >(steam_private > "$dest/stdout.log") 2>&1 &
  pid=$!
  watch_dlc &
  watch_ticks &
  watch_disk &
  log "started ck2 -skiplauncher -debugscripts $*"
}
# sweep_shm FILE: delete the shared memory this user's programs have made since FILE. Every game that uses Steam
# leaves 130 MB there (MemMappedFileM::Open in its stdout.log). After 31 games in one job the next three died
# at once with "Bus error" (run 51747346317): [inference] /dev/shm was full.
sweep_shm() {
  local f got=()
  mapfile -d '' got < <(find /dev/shm -maxdepth 1 -type f -user "$(id -u)" -newer "$1" -print0 2>/dev/null)
  [ "${#got[@]}" -gt 0 ] || return 0
  log "shared memory: ${#got[@]} file(s) left by the game, $(df -m --output=used,size /dev/shm | awk 'NR==2 {print $1 " of " $2}') MB used; deleted"
  for f in "${got[@]}"; do rm -f "$f" || true; done
}
# stop: end the game, keep its logs and the newest save's date.
stop() {
  local f
  n=$((n + 1)); shot end
  kill -0 "$pid" 2>/dev/null || { [ "$result" != ok ] || result=exited; }
  if [ -n "$pid" ]; then
    kill "$pid" 2>/dev/null || true
    for _ in 1 2 3 4 5; do kill -0 "$pid" 2>/dev/null || break; sleep 1; done
    kill -9 "$pid" 2>/dev/null || true; wait "$pid" 2>/dev/null || true; pid=
  fi
  [ "$steam" != on ] || sweep_shm "$work/started"
  # A copy without the lines that name Steam's account (tools/steam-bridge.sh).
  for f in "$ud"/logs/*.log; do [ ! -f "$f" ] || steam_private < "$f" > "$dest/${f##*/}"; done
  log "result: $result$(disk_note)"
  [ "$result" = ok ] || [ -z "$(disk_note)" ] || echo "::error title=campaign disk::${dest##*/}: $result$(disk_note)"
}

if [ -n "$probe" ]; then
  rm -rf "$saves"
  if [ -n "${CAMPAIGN_PROBE_SAVE:-}" ]; then mkdir -p "$saves"; cp -p "$CAMPAIGN_PROBE_SAVE" "$saves/"; fi
  put_effects "$probe" "${CAMPAIGN_PROBE_EFFECTS:-}"
  mapfile -t args < <(launch_args "$probe")
  if [ -n "${CAMPAIGN_PROBE_MOD:-}" ]; then
    m=$CAMPAIGN_PROBE_MOD
    notests=(); [ "${CAMPAIGN_PROBE_TESTS:-}" != no ] || notests=(--no-tests)
    rm -rf "${ud:?}/mod/$m"; python3 "$repo/tools/harness.py" install "$m" "$ud/mod/$m" "${notests[@]}"; cp "$repo/mods/$m.mod" "$ud/mod/"
    args+=("-mod=mod/$m.mod")
  fi
  start probe "${args[@]}"
  run_steps "$probe" || true
  stop
  [ "$result" = ok ]
  exit
fi

# dates: $first, the date of vanilla's kept save ($work/start.ck2), and $end, CAMPAIGN_END moved by
# as many years as $first is past CAMPAIGN_START, so that each run plays the same span.
dates() {
  first=$(save_date "$work/start.ck2"); first=${first:-$start_date}
  end=$((10#${end_date%%.*} + 10#${first%%.*} - 10#${start_date%%.*})).${end_date#*.}
}

# mod_args MOD...: sets $loads, the game arguments that load these mods from the user folder.
mod_args() { local x; loads=(); for x; do loads+=("-mod=mod/$x.mod"); done; }

# time_year NAME TO MOD...: load the save in "save games" with these mods, follow continue.txt and run
# to TO, to time that year: sets $cy and $ccpu (its wall and CPU seconds) and $cday (milliseconds per game
# day), each empty when it failed. $result stays as it was, and nothing else of the run is checked.
time_year() {
  local name=$1 till=$2 keep=$result; shift 2
  cy='' ccpu='' cday=''
  mod_args "$@"
  mapfile -t args < <(launch_args "$steps_dir/continue.txt")
  start "$name" "${loads[@]}" "${args[@]}"
  log "the year again from the same save, to time it"
  if run_steps "$steps_dir/continue.txt"; then
    year_start
    if wait_save "$till" "$limit" any; then cy=$((SECONDS - t0)); year_end; ccpu=$ycpu; fi
  fi
  stop
  read -r cday _ <<< "$(tick_rate "$dest/ticks.txt" "$till")" || true
  log "  game days: ${cday:-?} ms each (ticks: $(grep -c . "$dest/ticks.txt" 2>/dev/null || echo 0))"
  result=$keep
}

# control_year: vanilla again, without a mod but with the game-day clock, loading vanilla's start save
# in this job and timed as the mod runs are (time_year). A mod's year starts from a freshly loaded
# save, while vanilla's own year runs in the game it started, so on PR #34's run vanilla's year took
# 73 s and the mod's 204 s (2.79), against 214 s and 184 s (0.86) on #31's: the job can't see what
# else the host runs.
control_year() {
  rm -rf "$saves"; mkdir -p "$saves"; cp -p "$work/start.ck2" "$saves/"
  rm -rf "${ud:?}/mod/ck2tick"; cp -R "$ticks" "$ud/mod/ck2tick"; cp "$steps_dir/ck2tick.mod" "$ud/mod/"
  time_year _vanilla.control "$end" ck2tick
  rm -rf "${ud:?}/mod/ck2tick" "$ud/mod/ck2tick.mod"
}

# Runs with Steam keep their saves apart: what vanilla writes depends on which DLC are active.
cache=${CAMPAIGN_CACHE:-}
if [ -n "$cache" ] && [ "$steam" = on ]; then cache=$cache/dlc; fi
[ -z "$cache" ] || [ "$from" = 1066.9.15 ] || cache=$cache/from-$from

# tests_of NAME: the folder of a mod's in-game tests, or of a joint test, which has no mod folder.
tests_of() {
  if [ ! -d "$repo/mods/$1" ] && [ -f "$repo/tests/game/_joint/$1/mods.txt" ]; then echo "$repo/tests/game/_joint/$1"; else echo "$repo/tests/game/$1"; fi
}

# mod_names MOD: what an error.log line about the mod mentions: its folder, prefix or a file's name.
mod_names() {
  local prefix tests; tests=$(tests_of "$1")
  prefix=$(tr -d '[:space:]' 2>/dev/null < "$repo/mods/$1/PREFIX" || true)
  {
    printf '%s\n' "$1"
    [ -z "$prefix" ] || printf '%s_\n%s.\n' "$prefix" "$prefix"
    [ ! -d "$repo/mods/$1" ] || find "$repo/mods/$1" -type f ! -name PREFIX ! -name README.md ! -name .gitkeep -printf '%f\n'
    [ ! -d "$tests" ] || find "$tests" -type f ! -name log_checks.txt ! -name save_checks.txt ! -name mods.txt -printf '%f\n'
  } | grep -v '^$' | sort -u
}

# day_one: vanilla's first day in $work/ui/day-one.ck2, from the cache or a new game; 1 when there
# is none. It is not in $work itself, whose saves every mod's year starts from.
day_one() {
  [ ! -f "$work/ui/day-one.ck2" ] || return 0
  mkdir -p "$work/ui"
  if [ -n "$cache" ] && [ -f "$cache/ui/day-one.ck2" ]; then cp -p "$cache/ui/day-one.ck2" "$work/ui/"; return 0; fi
  rm -rf "$saves"
  mapfile -t args < <(launch_args "$steps_dir/day_one.txt")
  start _vanilla.day-one "${args[@]}"
  log "vanilla's first day, for the UI tests"
  if run_steps "$steps_dir/day_one.txt"; then
    if wait_save 1066.9.15 120 any; then cp -p "$save" "$work/ui/day-one.ck2"; else fail "no save"; fi
  fi
  stop
  [ -f "$work/ui/day-one.ck2" ] || return 1
  [ -z "$cache" ] || { mkdir -p "$cache/ui"; cp -p "$work/ui/day-one.ck2" "$cache/ui/"; }
}

# dlc_expected RESULT: whether CK2_EXPECT_DLC (docs/dlc-testing.md) promises the DLC that a UI test's
# `dlc` step missed; then the test fails instead of being skipped.
dlc_expected() {
  local name=${1#not run: needs } want=${CK2_EXPECT_DLC:-}
  name=${name%, which is not active}; want=${want//, /,}
  [ "$want" = all ] || [[ ",$want," == *",$name,"* ]]
}

# ui_tests MOD [TEST...]: run MOD's UI tests, all or the named ones, with MOD alone or, with --together,
# with every mod in $mods loaded; a line for each in <report>/MOD.ui-tests.txt, printed as the test ends;
# 1 when one fails. Keeps the caller's $result and $dest. CAMPAIGN_UI can leave MOD's tests out.
ui_tests() {
  local m=$1 f t t0 step errors x bad=0 kept=$result keptd=$dest summary="$out/$1.ui-tests.txt" with=("$1") loads; shift
  [ -z "$together" ] || with=("${mods[@]}")
  if [ -n "${CAMPAIGN_UI:-}" ] && [[ " $CAMPAIGN_UI " != *" $m "* ]]; then
    echo "UI tests: left out of this run (CAMPAIGN_UI)" > "$summary"; return 0
  fi
  : > "$summary"; echo "== $m: UI tests"
  for f in "$repo/tests/game/$m/ui"/*.txt; do
    [ -f "$f" ] && [[ $f != *_effects.txt ]] || continue
    t=${f##*/}; t=${t%.txt}
    [ "$#" -eq 0 ] || [[ " $* " == *" $t "* ]] || continue
    if ! day_one; then
      echo "UI tests: not run, vanilla's first day could not be saved ($result; see _vanilla.day-one)" | tee -a "$summary"
      bad=1; break
    fi
    rm -rf "$saves"; mkdir -p "$saves"; cp -p "$work/ui/day-one.ck2" "$saves/"
    put_effects "$f"
    loads=()
    for x in "${with[@]}"; do
      rm -rf "${ud:?}/mod/$x"
      python3 "$repo/tools/harness.py" install "$x" "$ud/mod/$x" --no-tests; cp "$repo/mods/$x.mod" "$ud/mod/"
      loads+=("-mod=mod/$x.mod")
    done
    mapfile -t args < <(launch_args "$f")
    t0=$SECONDS
    start "$m.ui.$t" "${loads[@]}" "${args[@]}"
    run_steps "$f" || true
    stop
    for x in "${with[@]}"; do rm -rf "${ud:?}/mod/$x" "$ud/mod/$x.mod"; done
    mod_names "$m" > "$dest/names.txt"
    norm "$dest/error.log" 2>/dev/null | grep -iF -f "$dest/names.txt" | sort | uniq -c > "$dest/mod-errors.txt" || true
    errors=$(grep -c . "$dest/mod-errors.txt" || true)
    if [[ $result == 'not run: needs '* ]] && ! dlc_expected "$result"; then
      echo "UI test $t: $result" | tee -a "$summary"
    elif [ "$result" = ok ] && [ "$errors" -eq 0 ]; then
      echo "UI test $t: ok ($((SECONDS - t0))s)" | tee -a "$summary"
    else
      bad=1
      step=$(sed -nE "s/^ *[0-9]+s step ${result##* }: //p" "$dest/steps.log" | head -n 1)
      echo "UI test $t: FAILED, ${result/#ok/steps passed}${step:+ ($step)}, $errors error.log line(s) that name the mod; see $m.ui.$t/$(disk_note)" | tee -a "$summary"
      tee -a "$summary" < "$dest/mod-errors.txt"
    fi
  done
  [ -s "$summary" ] || echo "no UI tests (tests/game/$m/ui/)" | tee "$summary"
  result=$kept dest=$keptd
  return "$bad"
}

# --dlc: load vanilla's kept save, or its first day, with only the DLC probe, until watch_dlc has printed
# what the probe logged. The game stays paused: nothing here needs a day to pass.
if [ -n "$dlc_only" ]; then
  if [ -n "$cache" ] && [ -f "$cache/vanilla/start.ck2" ]; then kept_save=$cache/vanilla/start.ck2
  elif day_one; then kept_save=$work/ui/day-one.ck2
  else echo "campaign: vanilla's first day could not be saved ($result), so there is no save to load; see $out/_vanilla.day-one" >&2; exit 1; fi
  rm -rf "$saves" "${ud:?}/mod/ck2dlc"; mkdir -p "$saves"; cp -p "$kept_save" "$saves/"
  python3 "$repo/tools/harness.py" probe "$ud/mod/ck2dlc"
  mapfile -t args < <(launch_args "$steps_dir/continue.txt")
  start _dlc "-mod=mod/ck2dlc.mod" "${args[@]}"
  [ "$steam" = on ] || log "this runner has no Steam, so the game is expected to count no DLC"
  t0=$SECONDS
  while [ ! -f "$dest/dlc.txt" ] && kill -0 "$pid" 2>/dev/null && [ $((SECONDS - t0)) -lt "$limit" ]; do sleep 1; done
  if [ ! -f "$dest/dlc.txt" ]; then fail "the DLC probe did not report"
  elif ! python3 "$repo/tools/harness.py" dlc "$ud/logs/game.log" >/dev/null; then fail "DLC missing"; fi
  stop
  rm -rf "$ud/mod/ck2dlc" "$ud/mod/ck2dlc.mod"
  [ "$result" = ok ] || echo "::error title=DLC count::$result (docs/dlc-testing.md, When DLC is missing)"
  [ "$result" = ok ]
  exit
fi

if [ -n "$ui_only" ]; then
  bad=(); if [ "$ui_only" = all ]; then clicked=("${mods[@]}"); else clicked=("$ui_only"); fi
  for m in "${clicked[@]}"; do ui_tests "$m" "${ui_names[@]}" || bad+=("$m"); done
  [ "${#bad[@]}" -eq 0 ] || { echo "failed UI tests: ${bad[*]}"; exit 1; }
  exit
fi

# 1. vanilla, from a new game, or from CAMPAIGN_CACHE when an earlier run left it there. The game
# never changes (3.3.5.1 is the last version), so vanilla's run depends only on this script and its
# steps files, which the workflow's cache key hashes.
if [ -n "$cache" ] && [ -f "$cache/vanilla/start.ck2" ] && [ -f "$cache/vanilla/error.norm" ]; then
  dest="$out/_vanilla"; mkdir -p "$dest"
  cp -p "$cache/vanilla/start.ck2" "$work/"
  cp "$cache/vanilla/error.norm" "$dest/"
  cp "$cache/vanilla/steps.log" "$dest/cached-steps.log" 2>/dev/null || true
  cp "$cache/vanilla/year-seconds" "$cache/vanilla/year-cpu" "$cache/vanilla/day-ms" "$dest/" 2>/dev/null || true
  log "vanilla: restored from the cache ($(cat "$cache/vanilla/made-by" 2>/dev/null || echo unknown run)), not run"
else
  rm -rf "$saves"
  mapfile -t args < <(launch_args "$steps_dir/new_game.txt")
  start _vanilla "${args[@]}"
  if run_steps "$steps_dir/new_game.txt"; then
    # `any`: "save games" was emptied before the game started, so a save already there is this
    # run's, written while the steps still ran.
    if wait_save "$start_date" "$limit" any; then
      cp -p "$save" "$work/start.ck2"
      year_begin
      dates
      log "  kept $(basename "$save") ($first) as the start for the mod runs"
      # The year from one save's last write to the other's: with `any` the start save may be older
      # than this call.
      if wait_save "$end" "$limit"; then
        echo $(($(stat -c %Y "$save") - $(stat -c %Y "$work/start.ck2"))) > "$dest/year-seconds"
        # CPU from when each save was seen, up to 13 s after it was written.
        year_end; [ -z "$ycpu" ] || echo "$ycpu" > "$dest/year-cpu"
      else
        fail "vanilla did not reach $end"
      fi
    else
      fail "vanilla did not reach $start_date"
    fi
  fi
  stop
  vanilla=$result
  norm "$out/_vanilla/error.log" 2>/dev/null | sort -u > "$out/_vanilla/error.norm"
  if [ "$vanilla" != ok ] || ! [ -f "$work/start.ck2" ]; then
    echo "campaign: vanilla run failed ($vanilla); see $out/_vanilla" >&2
    exit 1
  fi
  # The year above ran in the game vanilla started; each mod's year runs from a freshly loaded save.
  # Time vanilla once more the mods' way, so the figure the cache keeps compares like with like
  # (#40). The workflow keys the cache on the host, so the figure also comes from the same machine.
  control_year; dest="$out/_vanilla"
  if [ -n "$cy" ] && [ "$cy" -gt 0 ]; then
    log "vanilla's year from its start save: ${cy}s (in the game it started: $(cat "$out/_vanilla/year-seconds" 2>/dev/null || echo ?)s)"
    echo "$cy" > "$out/_vanilla/year-seconds"
    if [ -n "$ccpu" ]; then echo "$ccpu" > "$out/_vanilla/year-cpu"; else rm -f "$out/_vanilla/year-cpu"; fi
  fi
  if [ -n "$cday" ]; then echo "$cday" > "$out/_vanilla/day-ms"; fi
  if [ -n "$cache" ]; then
    rm -rf "$cache/vanilla"; mkdir -p "$cache/vanilla"
    cp -p "$work/start.ck2" "$out/_vanilla/error.norm" "$out/_vanilla/steps.log" "$cache/vanilla/"
    cp "$out/_vanilla/year-seconds" "$out/_vanilla/year-cpu" "$out/_vanilla/day-ms" "$cache/vanilla/" 2>/dev/null || true
    echo "run ${GITHUB_RUN_ID:-local} on $(date -u +%Y-%m-%d)" > "$cache/vanilla/made-by"
  fi
fi

# play NAME MOD...: load the save in "save games" with these mods, which the user folder holds, follow
# continue.txt and run to $to; sets $year and $mcpu (the year's wall and CPU seconds, empty when it
# failed) and keeps the last save in $work/last.ck2. The mods then leave the user folder: they and the
# save the run started from stay in $work/again, for year_again.
play() {
  local name=$1 x; shift
  played=("$@")
  rm -rf "$work/again"; mkdir -p "$work/again/mod"; cp -Rp "$saves" "$work/again/saves"
  mapfile -t args < <(launch_args "$steps_dir/continue.txt")
  year='' mcpu=''
  rm -f "$work/last.ck2"
  mod_args "$@"
  start "$name" "${loads[@]}" "${args[@]}"
  if run_steps "$steps_dir/continue.txt"; then
    year_start
    if wait_save "$to" "$limit" any; then
      cp -p "$save" "$work/last.ck2"; year=$((SECONDS - t0)); year_end; mcpu=$ycpu
    else
      fail "did not reach $to"
    fi
  fi
  stop
  for x in "${played[@]}"; do mv "$ud/mod/$x" "$ud/mod/$x.mod" "$work/again/mod/"; done
}

# year_again NAME: the year of the last play once more, with the same mods from the same save, for its
# speed only (time_year).
year_again() {
  local x
  rm -rf "$saves"; cp -Rp "$work/again/saves" "$saves"
  cp -R "$work/again/mod/." "$ud/mod/"
  time_year "$1" "$to" "${played[@]}"
  for x in "${played[@]}"; do rm -rf "${ud:?}/mod/$x" "$ud/mod/$x.mod"; done
}

# over RATIO: whether it is above CAMPAIGN_SLOW_RATIO. ratio A B: A / B, to two decimals.
over() { awk -v r="$1" -v t="${CAMPAIGN_SLOW_RATIO:-1.5}" 'BEGIN { exit !(r > t) }'; }
ratio() { awk -v a="$1" -v b="$2" 'BEGIN { printf "%.2f", a / b }'; }
# speed_report WHAT: set $speed, the run in $dest against vanilla (#40): milliseconds per game day
# over the year's second half (tick_rate), against vanilla's measured the same way from the same save
# on this host (the workflow keys the cache on the host). Above CAMPAIGN_SLOW_RATIO, when vanilla's
# figure came from another job's cache, vanilla plays the year again in this job (control_year), and
# that ratio counts. Still above it, the mod plays its year again too, and the faster of its two
# readings counts: whatever else the host runs during one of the years only ever slows it (#89: the
# same mod read 2.66 and 1.70 in two jobs, and 0.70 to 1.22 in others). Only that last ratio warns,
# and it never fails the run. The year's wall and CPU seconds are reported for information only: they
# include continue.txt's steps at lower speeds, which on the faster host hid a mod that touched every
# character 15 times a day.
speed_report() {
  local run=$dest mday mdays vd vy vc info r
  read -r mday mdays _ <<< "$(tick_rate "$dest/ticks.txt" "$to")" || true
  vd=$(cat "$out/_vanilla/day-ms" 2>/dev/null || true)
  vy=$(cat "$out/_vanilla/year-seconds" 2>/dev/null || true)
  vc=$(cat "$out/_vanilla/year-cpu" 2>/dev/null || true)
  info="the year took ${year:-?}s (vanilla's ${vy:-?}s), game CPU ${mcpu:-?}s (vanilla's ${vc:-?}s)"
  if [ -n "${mday:-}" ] && [ -n "$vd" ] && [ "$vd" -gt 0 ]; then
    r=$(ratio "$mday" "$vd")
    speed="a game day took ${mday} ms over ${mdays} days, vanilla's ${vd} ms: ratio $r"
    [ ! -f "$out/_vanilla/cached-steps.log" ] || speed="$speed (vanilla's from the cache: another job on this host)"
    if [ -f "$out/_vanilla/cached-steps.log" ] && over "$r"; then
      control_year; dest=$run
      if [ -n "$cday" ] && [ "$cday" -gt 0 ]; then
        vd=$cday r=$(ratio "$mday" "$cday")
        speed="$speed; vanilla again from the same save in this job: ${vd} ms, ratio $r"
      else
        speed="$speed; vanilla's second run measured no game days (see _vanilla.control), so this ratio stands"
      fi
    fi
    if [ "$result" = ok ] && over "$r"; then
      year_again "${run##*/}.again"; dest=$run
      if [ -n "$cday" ] && [ "$cday" -gt 0 ]; then
        speed="$speed; $1 again from the same save: ${cday} ms, ratio $(ratio "$cday" "$vd"); the faster of the two counts"
        [ "$cday" -ge "$mday" ] || mday=$cday
        r=$(ratio "$mday" "$vd")
      else
        speed="$speed; $1's second run measured no game days (see ${run##*/}.again), so this ratio stands"
      fi
    fi
    if over "$r"; then
      speed="$speed; warning: slower than ${CAMPAIGN_SLOW_RATIO:-1.5} times vanilla"
      echo "::warning title=campaign speed::$1: a game day took $r times vanilla's (${mday} ms against ${vd} ms)"
    fi
  else
    speed="not measured (no game days from this run or vanilla's)"
  fi
  speed="$speed; $info"
}

# check_mod MOD DIR: MOD's checks on the run in $dest, written to DIR: the harness's report
# (harness.txt), the save's state (save-checks.txt: tests/game/MOD/save_checks.txt on the last save,
# and names the base version's save $loaded holds that this version dropped, #20: the game logs
# nothing for those), and the new error lines that name the mod (mod-errors.txt; names.txt holds the
# names). Sets $nm, their number, and $seen, and returns 1 when any of it fails.
check_mod() {
  local m=$1 dir=$2 prefix hs=0 ss=0 dirs tests; tests=$(tests_of "$1")
  prefix=$(tr -d '[:space:]' 2>/dev/null < "$repo/mods/$m/PREFIX" || true)
  mkdir -p "$dir"
  python3 "$repo/tools/harness.py" report "$m" "$dest/game.log" > "$dir/harness.txt" || hs=$?
  {
    echo "Save checks: $m"
    if [ -f "$tests/save_checks.txt" ]; then
      if [ -f "$work/last.ck2" ]; then
        python3 "$repo/tools/ck2save.py" "$work/last.ck2" check "$tests/save_checks.txt" || ss=1
      else
        echo "CK2SAVE fail no save from this run to check"; ss=1
      fi
    else
      echo "no ${tests#"$repo"/}/save_checks.txt"
    fi
    if [ -n "$loaded" ] && [ -n "$prefix" ]; then
      dirs=("$repo/mods/$m"); [ ! -d "$repo/tests/game/$m" ] || dirs+=("$repo/tests/game/$m")
      if python3 "$repo/tools/ck2save.py" "$loaded" dangling "$prefix" "${dirs[@]}" > "$dir/dangling.txt"; then
        echo "dangling names in the base version's save: none"
      else
        echo "CK2SAVE fail dangling names: the base version's save holds these, and this version no longer mentions them"
        echo "(remove nothing old saves hold, or label the pull request save-breaking):"
        cat "$dir/dangling.txt"; ss=1
      fi
    fi
  } > "$dir/save-checks.txt"
  mod_names "$m" > "$dir/names.txt"
  grep -iF -f "$dir/names.txt" "$dest/new-errors.txt" > "$dir/mod-errors.txt" || true
  nm=$(grep -c . "$dir/mod-errors.txt" || true) seen=false
  if grep -aqsF "mod/$m" "$dest/system.log"; then seen=true; fi
  [ "$nm" -eq 0 ] && [ "$seen" = true ] && [ "$hs" -eq 0 ] && [ "$ss" -eq 0 ]
}
# new_errors: the run's error.log lines that vanilla's run does not have, in $dest/new-errors.txt.
new_errors() {
  norm "$dest/error.log" 2>/dev/null | grep -vxF -f "$out/_vanilla/error.norm" | sort | uniq -c | sort -rn > "$dest/new-errors.txt" || true
}

# 2. each mod, from vanilla's save
dates
[ "$first" = "$start_date" ] || log "vanilla's start save is dated $first, not $start_date: the runs go to $end instead of $end_date"
# Every mod at once (--together): one game from vanilla's save, then each mod's own checks.
if [ -n "$together" ]; then
  rm -rf "$saves"; mkdir -p "$saves"; cp -p "$work"/*.ck2 "$saves/"
  to=$end loaded='' bad=() joints=()
  for m in "${mods[@]}"; do
    python3 "$repo/tools/harness.py" install "$m" "$ud/mod/$m"; cp "$repo/mods/$m.mod" "$ud/mod/"
  done
  # The joint tests whose mods are all here, each a mod of test files only (tools/harness.py).
  for d in "$repo"/tests/game/_joint/*/mods.txt; do
    [ -f "$d" ] || continue
    m=${d%/mods.txt}; m=${m##*/}; missing=''
    while read -r x _ || [ -n "$x" ]; do
      [[ -z $x || $x == '#'* || " ${mods[*]} " == *" $x "* ]] || missing="$missing $x"
    done < "$d"
    if [ -n "$missing" ]; then log "joint test $m left out: not loaded:$missing"; continue; fi
    python3 "$repo/tools/harness.py" install "$m" "$ud/mod/$m"
    joints+=("$m")
  done
  rm -rf "${ud:?}/mod/ck2tick"; cp -R "$ticks" "$ud/mod/ck2tick"; cp "$steps_dir/ck2tick.mod" "$ud/mod/"
  play _together "${mods[@]}" "${joints[@]}" ck2tick
  new_errors
  echo "all mods in one game: $result$(disk_note)"
  for m in "${mods[@]}" "${joints[@]}"; do
    ok=ok; check_mod "$m" "$dest/$m" || { ok=FAILED; bad+=("$m"); }
    {
      echo "== $m, loaded with the others: checks $ok"
      echo "mod named in logs: $seen"
      echo "new error.log lines that name the mod: $nm"
      cat "$dest/$m/mod-errors.txt"
      echo
      cat "$dest/$m/harness.txt"
      echo
      cat "$dest/$m/save-checks.txt"
      echo
    } | tee "$dest/$m/report.txt"
  done
  rm -f "$work/last.ck2"
  # For the workflow, which then plays these mods alone. None when the game itself failed: that is no
  # check of theirs, and eight years alone take hours.
  if [ "$result" = ok ]; then for m in "${mods[@]}"; do [[ " ${bad[*]} " != *" $m "* ]] || echo "$m"; done; fi > "$dest/failed.txt"
  speed_report "all mods together"
  sort -u "$dest"/*/names.txt > "$dest/names.txt"
  grep -viF -f "$dest/names.txt" "$dest/new-errors.txt" > "$dest/other-errors.txt" || true
  {
    echo "CK2 campaign test, all mods in one game: ${mods[*]}"
    echo "joint tests: ${joints[*]:-none}"
    echo "result: $result (vanilla's $first save loaded with every mod, run to $to)$(disk_note)"
    echo "speed: $speed"
    echo "new error.log lines that name no mod (warnings): $(grep -c . "$dest/other-errors.txt" || true)"
    head -n 50 "$dest/other-errors.txt"
    echo
  } | tee "$dest/report.txt"
  badui=()
  for m in "${mods[@]}"; do
    ui_tests "$m" || badui+=("$m")
    { cat "$out/$m.ui-tests.txt"; echo; } >> "$dest/$m/report.txt"
  done
  for m in "${mods[@]}" "${joints[@]}"; do cat "$dest/$m/report.txt"; done >> "$dest/report.txt"
  [ "${#badui[@]}" -eq 0 ] || echo "failed UI tests: ${badui[*]}"
  if [ "$result" != ok ]; then echo "failed together: the run itself ($result), so no mod's checks above count"; exit 1; fi
  [ "${#bad[@]}" -eq 0 ] || echo "failed together: ${bad[*]}"
  [ $((${#bad[@]} + ${#badui[@]})) -eq 0 ] || exit 1
  echo "all mods clean together: ${mods[*]}; joint tests: ${joints[*]:-none}"
  exit
fi

# 6. the long game (--soak YEARS)
years_later() { echo "$((10#${1%%.*} + $2)).${1#*.}"; }   # DATE YEARS
# long_game NAME TO [game args...]: load the save in "save games", follow continue.txt and run to TO;
# the save of a year in is kept as $work/soak/early.ck2, the last one as $work/soak/last.ck2.
long_game() {
  local name=$1 to=$2 early; shift 2
  early=$(years_later "$first" 1)
  mkdir -p "$work/soak"; rm -f "$work"/soak/*.ck2
  mapfile -t args < <(launch_args "$steps_dir/continue.txt")
  start "$name" "$@" "${args[@]}"
  if run_steps "$steps_dir/continue.txt"; then
    year_start
    if [ "$(datenum "$early")" -lt "$(datenum "$to")" ] && wait_save "$early" "$soak_limit" any; then
      cp -p "$save" "$work/soak/early.ck2"
    fi
    if wait_save "$to" "$soak_limit" any; then cp -p "$save" "$work/soak/last.ck2"; year_end; else fail "did not reach $to"; fi
  fi
  stop
}
if [ -n "$soak" ]; then
  soak_limit=${CAMPAIGN_SOAK_TIMEOUT:-$((900 * soak))}
  to=$(years_later "$first" "$soak") bad=() tick=("-mod=mod/ck2tick.mod")
  rm -rf "${ud:?}/mod/ck2tick"; cp -R "$ticks" "$ud/mod/ck2tick"; cp "$steps_dir/ck2tick.mod" "$ud/mod/"
  # vanilla's years, from the cache or played now
  vs="$out/_vanilla.soak" kept="${cache:+$cache/soak-$soak}"
  if [ -n "$kept" ] && [ -f "$kept/error.norm" ]; then
    mkdir -p "$vs"; cp "$kept/error.norm" "$kept/ticks.txt" "$vs/"
    dest="$vs"; log "vanilla's $soak years: restored from the cache ($(cat "$kept/made-by" 2>/dev/null || echo unknown run))"
  else
    rm -rf "$saves"; mkdir -p "$saves"; cp -p "$work/start.ck2" "$saves/"
    long_game _vanilla.soak "$to" "${tick[@]}"
    norm "$vs/error.log" 2>/dev/null | sort -u > "$vs/error.norm"
    if [ "$result" != ok ]; then echo "campaign: vanilla's $soak years failed ($result); see $vs" >&2; exit 1; fi
    if [ -n "$kept" ]; then
      mkdir -p "$kept"; cp "$vs/error.norm" "$vs/ticks.txt" "$kept/"
      echo "run ${GITHUB_RUN_ID:-local} on $(date -u +%Y-%m-%d)" > "$kept/made-by"
    fi
  fi
  # A long game passes vanilla events its first year does not, so its lines count as known as well.
  sort -u "$vs/error.norm" "$out/_vanilla/error.norm" -o "$out/_vanilla/error.norm"
  loads=()
  for m in "${mods[@]}"; do
    loads+=("-mod=mod/$m.mod")
    rm -rf "${ud:?}/mod/$m"; python3 "$repo/tools/harness.py" install "$m" "$ud/mod/$m" --no-tests
    cp "$repo/mods/$m.mod" "$ud/mod/"
  done
  for m in "${mods[@]}"; do mod_names "$m"; done | sort -u > "$work/soak-names.txt"
  rm -rf "$saves"; mkdir -p "$saves"; cp -p "$work/start.ck2" "$saves/"
  long_game _soak "$to" "${loads[@]}" "${tick[@]}"
  soaked=$result report="$out/_soak/report.txt"
  new_errors
  for m in "${mods[@]}"; do
    grep -aqsF "mod/$m" "$dest/system.log" || bad+=("$m was not loaded")
    python3 "$repo/tools/harness.py" report "$m" "$dest/game.log" --no-tests > "$dest/$m.traces.txt" || bad+=("$m: $(tail -n 1 "$dest/$m.traces.txt")")
    prefix=$(tr -d '[:space:]' 2>/dev/null < "$repo/mods/$m/PREFIX" || true)
    for s in early last; do
      [ ! -f "$work/soak/$s.ck2" ] || { echo "== $s save"; python3 "$repo/tools/ck2save.py" "$work/soak/$s.ck2" names "$prefix"; }
    done > "$dest/$m.save-names.txt" 2>&1 || true
  done
  grep -iF -f "$work/soak-names.txt" "$dest/new-errors.txt" > "$dest/mod-errors.txt" || true
  grep -viF -f "$work/soak-names.txt" "$dest/new-errors.txt" > "$dest/other-errors.txt" || true
  # the same mods again, from the save that game ended with
  reloaded="not run"
  if [ -f "$work/soak/last.ck2" ]; then
    rm -rf "$saves"; mkdir -p "$saves"; cp -p "$work/soak/last.ck2" "$saves/"
    long_game _soak.reload "$(years_later "$to" 1)" "${loads[@]}" "${tick[@]}"
    reloaded=$result
    new_errors
    grep -iF -f "$work/soak-names.txt" "$dest/new-errors.txt" > "$dest/mod-errors.txt" || true
    [ ! -s "$dest/mod-errors.txt" ] || bad+=("errors that name a mod after loading the save again")
  fi
  for m in "${mods[@]}" ck2tick; do rm -rf "${ud:?}/mod/$m" "$ud/mod/$m.mod"; done
  dest="$out/_soak"
  [ "$soaked" = ok ] || bad+=("the long game: $soaked")
  [ "$reloaded" = ok ] || bad+=("loading its last save again: $reloaded")
  [ ! -s "$dest/mod-errors.txt" ] || bad+=("errors that name a mod")
  {
    echo "CK2 long game, all mods in one game: ${mods[*]}"
    echo "result: $soaked (vanilla's $first save loaded with every mod, run to $to)"
    echo "loaded again from its last save and played a year: $reloaded"
    echo "new error.log lines that name a mod: $(grep -c . "$dest/mod-errors.txt" || true)"
    cat "$dest/mod-errors.txt" "$out/_soak.reload/mod-errors.txt" 2>/dev/null || true
    echo "other new error.log lines (warnings): $(grep -c . "$dest/other-errors.txt" || true)"
    head -n 50 "$dest/other-errors.txt"
    echo
    echo "milliseconds per game day, second half of each year: mods, vanilla, ratio"
    for ((k = 1; k <= soak; k++)); do
      y=$(years_later "$first" "$k")
      read -r a _ <<< "$(tick_rate "$dest/ticks.txt" "$y")" || true
      read -r b _ <<< "$(tick_rate "$vs/ticks.txt" "$y")" || true
      echo "  $((10#${y%%.*} - 1)): ${a:-?} ${b:-?} $(awk -v a="${a:-0}" -v b="${b:-0}" 'BEGIN { if (a > 0 && b > 0) printf "%.2f", a / b; else print "?" }')"
    done
    echo
    for m in "${mods[@]}"; do cat "$dest/$m.traces.txt"; echo; done
    for m in "${mods[@]}"; do echo "$m's names in the saves:"; cat "$dest/$m.save-names.txt"; echo; done
  } > "$report"
  cat "$report"
  if [ "${#bad[@]}" -gt 0 ]; then printf 'failed: %s\n' "${bad[@]}"; exit 1; fi
  echo "long game clean: ${mods[*]}"
  exit
fi

failed=()
for m in "${mods[@]}"; do
  rm -rf "$saves"; mkdir -p "$saves"; cp -p "$work"/*.ck2 "$saves/"
  from="vanilla's $first save" to=$end loaded=
  # 2a. a mod that CAMPAIGN_BASE has and this version changes: play the year with the base version
  # first, so this version loads a save that holds the old version's state.
  if [ -n "${CAMPAIGN_BASE:-}" ] && git -C "$repo" cat-file -e "$CAMPAIGN_BASE:mods/$m.mod" 2>/dev/null &&
     ! git -C "$repo" diff --quiet "$CAMPAIGN_BASE" -- "mods/$m" "mods/$m.mod"; then
    rm -rf "$work/upgrade"; mkdir -p "$work/upgrade"
    # The base version's save depends only on that version's files (and this script, which the
    # cache key hashes), so it is kept under their tree's hash.
    based=""; [ -z "$cache" ] || based="$cache/base/$m-$(git -C "$repo" rev-parse "$CAMPAIGN_BASE:mods/$m").ck2"
    if [ -n "$based" ] && [ -f "$based" ]; then
      cp -p "$based" "$work/upgrade/"
      dest="$out/$m.base"; mkdir -p "$dest"; log "the ${CAMPAIGN_BASE:0:12} version's save: restored from the cache, not run"
    else
      rm -rf "$work/base" "${ud:?}/mod/$m"; mkdir -p "$work/base" "$ud/mod"
      git -C "$repo" archive "$CAMPAIGN_BASE" "mods/$m" "mods/$m.mod" | tar -x -C "$work/base"
      cp -R "$work/base/mods/$m" "$ud/mod/$m"; cp "$work/base/mods/$m.mod" "$ud/mod/"
      mapfile -t args < <(launch_args "$steps_dir/continue.txt")
      start "$m.base" "-mod=mod/$m.mod" "${args[@]}"
      log "the version in ${CAMPAIGN_BASE:0:12}, to make a save with its state"
      if run_steps "$steps_dir/continue.txt" && wait_save "$end" "$limit" any; then
        cp -p "$save" "$work/upgrade/"
        if [ -n "$based" ]; then mkdir -p "$cache/base"; cp -p "$save" "$based"; fi
      else
        [ "$result" != ok ] || fail "did not reach $end"
      fi
      stop
      rm -rf "${ud:?}/mod/$m" "$ud/mod/$m.mod"
    fi
    if compgen -G "$work/upgrade/*.ck2" >/dev/null; then
      rm -rf "$saves"; mkdir -p "$saves"; cp -p "$work"/upgrade/*.ck2 "$saves/"
      from="the ${CAMPAIGN_BASE:0:12} version's $end save" to=$(next_year "$end")
      loaded=$(compgen -G "$work/upgrade/*.ck2" | head -n 1)
    else
      log "  the base version made no save; this version loads vanilla's save instead"
      from="vanilla's $first save (the base version's run failed: see $m.base)"
    fi
  fi
  # 2b. this version. A copy, not install.sh's link: tools/harness.py marks each event and adds
  # tests/game/$m.
  python3 "$repo/tools/harness.py" install "$m" "$ud/mod/$m"
  cp -R "$ticks"/. "$ud/mod/$m/"   # the game-day clock; the harness neither traces nor counts it
  cp "$repo/mods/$m.mod" "$ud/mod/"
  play "$m" "$m"
  # 3. the run's new error lines, split by whether they name the mod, and its checks
  new_errors
  ok=yes; check_mod "$m" "$dest" || ok=''
  rm -f "$work/last.ck2"
  grep -viF -f "$dest/names.txt" "$dest/new-errors.txt" > "$dest/other-errors.txt" || true
  {
    echo "CK2 campaign test: $m"
    echo "result: $result ($from loaded with this version, run to $to)$(disk_note)"
    echo "mod named in logs: $seen"
    echo "new error.log lines that name the mod: $nm"
    cat "$dest/mod-errors.txt"
    echo "other new error.log lines (warnings; the game's own runtime errors vary between runs): $(grep -c . "$dest/other-errors.txt" || true)"
    head -n 50 "$dest/other-errors.txt"
    echo
    cat "$dest/harness.txt"
    echo
    cat "$dest/save-checks.txt"
    echo
  } | tee "$dest/report.txt"
  speed_report "$m"
  echo "speed: $speed" | tee -a "$dest/report.txt"
  # 5. the mod's UI tests
  us=0; ui_tests "$m" || us=1
  { echo; cat "$out/$m.ui-tests.txt"; } >> "$dest/report.txt"
  if [ "$result" != ok ] || [ -z "$ok" ] || [ "$us" -ne 0 ]; then failed+=("$m"); fi
done
[ "${#failed[@]}" -eq 0 ] || { echo "failed: ${failed[*]}"; exit 1; }
echo "all mods clean: ${mods[*]}"
