#!/usr/bin/env bash
# Connect the game to the runner's own Steam client, so that it counts the DLC that Steam's account
# owns (#88, docs/dlc-testing.md). Sourced by tools/campaign.sh and tools/smoke.sh.
#
# A runner with the label ck2-dlc sets CK2_STEAM_IPC to a read-only folder with steam.sock, a socket bridged to
# the port an offline Steam answers games on, and steamclient.so, that Steam's own library. Jobs get
# nothing else of Steam, so no login. Other runners leave it unset, and the game runs without Steam.
#
# How the game gets there (measured by senomorf/homelab#3274, 2026-12-05): its libsteam_api.so loads
# $HOME/.steam/sdk64/steamclient.so, wants $HOME/.steam/steam.pid to name a live process, and talks
# to Steam on 127.0.0.1:57343. The game runs in a network namespace of its own (unshare -rn), where
# that port is free, but which cannot open the runner's socket: its owner has no name in there. So
# there are two hops: one outside, from a socket this job owns to steam.sock, and one inside, from
# the port to the job's socket.
#
# CK2_DLC=off keeps a run off Steam on that runner too. The workflows set it unless a run asks for the DLC
# (input dlc), so an ordinary run plays the same game on either runner (docs/dlc-testing.md).
#
#   steam_start NAME    set $steam to on or off, and $in_net to the command that runs the game in its
#                       own network namespace, with Steam's port when on. Returns 1, with a
#                       message that starts with NAME, when the runner should have Steam and it
#                       can't be used; the game can then still run without it.
#                       setsid, since a game that uses Steam passes the SIGTERM that ends it on to
#                       its whole process group: without a session of its own, that was the script
#                       and the runner itself (senomorf/homelab#3274, 2026-12-25). It keeps the
#                       process id, as long as $in_net is not started as a group's leader.
#   steam_private       a filter that leaves out the lines that name Steam's account. Logs and reports
#                       are public, and Steam's library prints the account's number to the game's
#                       stdout, so that and the game's own logs go through here into a report
#   steam-bridge.sh inside SOCKET COMMAND...    what $in_net runs in there: not for use by hand

steam_port=57343

# A 17-digit account number, its two short forms, or any mention of a Steam id. LC_ALL=C: the logs are not
# all valid UTF-8, and sed's `.` stops at a byte that is not. -u: a line at a time, as the game writes.
steam_account='s/^.*(7656119[0-9]{10}|\[U:[0-9]+:[0-9]+|STEAM_[0-9]+:[0-9]+:|steam[ _]?id).*$/(a line about the Steam account, left out)/I'
steam_private() { LC_ALL=C sed -uE "$steam_account"; }

steam_start() {
  local ipc=${CK2_STEAM_IPC:-} t sock=$HOME/.steam/ck2-bridge.sock
  steam=off in_net=(setsid unshare -rn)
  [ -n "$ipc" ] && [ "${CK2_DLC:-on}" != off ] || return 0
  if [ ! -S "$ipc/steam.sock" ] || [ ! -f "$ipc/steamclient.so" ]; then
    echo "$1: this runner's Steam is not running: no steam.sock or steamclient.so in $ipc" >&2
    return 1
  fi
  for t in socat ip setpriv; do
    command -v "$t" >/dev/null || { echo "$1: $t is not installed, so the game can't reach this runner's Steam" >&2; return 1; }
  done
  mkdir -p "$HOME/.steam/sdk64"
  cp -f "$ipc/steamclient.so" "$HOME/.steam/sdk64/steamclient.so"
  # --pdeathsig: ends with the script that sourced this, however that ends.
  setpriv --pdeathsig TERM socat "UNIX-LISTEN:$sock,fork,unlink-early" "UNIX-CONNECT:$ipc/steam.sock" &
  for _ in $(seq 50); do [ ! -S "$sock" ] || break; sleep 0.1; done
  [ -S "$sock" ] || { echo "$1: the bridge to this runner's Steam did not start" >&2; return 1; }
  # shellcheck disable=SC2034 # read by the scripts that source this
  steam=on in_net=(setsid unshare -rn bash "$(dirname "${BASH_SOURCE[0]}")/steam-bridge.sh" inside "$sock")
}

# steam_inside SOCKET COMMAND...: bring up this namespace's loopback, put Steam's port on it, then
# become COMMAND, which keeps this process id (campaign.sh reads the game's CPU time by it).
steam_inside() {
  local sock=$1; shift
  ip link set lo up
  # Ends with the game (--pdeathsig: exec keeps the parent).
  setpriv --pdeathsig TERM socat "TCP-LISTEN:$steam_port,bind=127.0.0.1,fork,reuseaddr" "UNIX-CONNECT:$sock" &
  echo $! > "$HOME/.steam/steam.pid"
  # Listening (state 0A) on the port, as /proc/net/tcp writes it.
  for _ in $(seq 50); do
    ! grep -qi "$(printf ':%04X 00000000:0000 0A ' "$steam_port")" /proc/net/tcp || break
    sleep 0.1
  done
  exec "$@"
}

if [ "${BASH_SOURCE[0]}" = "$0" ]; then
  set -euo pipefail
  [ "${1:-}" = inside ] && [ "$#" -ge 3 ] || { echo "steam-bridge.sh: sourced by tools/campaign.sh and tools/smoke.sh; see its header" >&2; exit 2; }
  shift
  steam_inside "$@"
fi
