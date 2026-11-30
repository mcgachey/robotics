#!/usr/bin/env bash
# Take a full backup of the server as <directory>/YYYY-MM-DD_HH_MM.zip, holding a YYYY-MM-DD_HH_MM/ directory.
# Restore steps are in the README.txt inside it.
# The zip holds student work and password hashes: keep it private.
# Usage: bin/backup.sh <directory> [user@host]
#   With user@host, runs from another computer over SSH; that user needs passwordless sudo on the server.
#   Without it, backs up this machine (run on the server; uses sudo).
#   ROBOTICS_SSH_KEY   private key for SSH (default: your normal SSH configuration)
# No instructor login is needed. Needs python3.
set -euo pipefail

die() { echo "ERROR: $*" >&2; exit 1; }

[ $# -eq 1 ] || [ $# -eq 2 ] || die "usage: bin/backup.sh <directory> [user@host]"
dir=$1
host=${2:-}
export_cmd=/opt/robotics/app/scripts/backup-export  # installed by scripts/deploy

stamp=$(date +%Y-%m-%d_%H_%M)  # this machine's time, for both the file and the directory in it

if [ -n "$host" ]; then
  fetch=(ssh -o ConnectTimeout=15)
  [ -z "${ROBOTICS_SSH_KEY:-}" ] || fetch+=(-i "$ROBOTICS_SSH_KEY" -o IdentitiesOnly=yes)
  fetch+=(-- "$host" sudo -n "$export_cmd" "$stamp")  # -n: fail rather than wait for a password
else
  [ -x "$export_cmd" ] || die "no server installed here; give user@host to back up over SSH"
  fetch=(sudo "$export_cmd" "$stamp")
fi

umask 077  # the zip is private
mkdir -p "$dir"
partial=$(mktemp "$dir/.backup.XXXXXX")
trap 'rm -f "$partial"' EXIT

"${fetch[@]}" >"$partial" || die "backup failed (see the message above)"
python3 -c 'import sys, zipfile; sys.exit(zipfile.ZipFile(sys.argv[1]).testzip() is not None)' "$partial" ||
  die "the backup zip is damaged"

out=$dir/$stamp.zip
mv -f "$partial" "$out"
echo "$out"
