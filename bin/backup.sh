#!/usr/bin/env bash
# Download a full backup of the server as <directory>/YYYY-MM-DD_HH_MM.zip. Restore steps are in its README.txt.
# The zip holds student work and password hashes: keep it private.
# Usage: bin/backup.sh <directory>
#   ROBOTICS_URL                  server address (default http://127.0.0.1:8080)
#   ROBOTICS_INSTRUCTOR           instructor username (prompted if unset)
#   ROBOTICS_INSTRUCTOR_PASSWORD  instructor password (prompted if unset)
# Needs curl and python3.
set -euo pipefail

die() { echo "ERROR: $*" >&2; exit 1; }

[ $# -eq 1 ] || die "usage: bin/backup.sh <directory>"
dir=$1
url=${ROBOTICS_URL:-http://127.0.0.1:8080}
url=${url%/}

user=${ROBOTICS_INSTRUCTOR:-}
[ -n "$user" ] || read -r -p "Instructor username: " user
password=${ROBOTICS_INSTRUCTOR_PASSWORD:-}
if [ -z "$password" ]; then
  read -r -s -p "Instructor password: " password
  echo >&2
fi

umask 077  # the zip and the session cookie are private
mkdir -p "$dir"
cookies=$(mktemp)
partial=$(mktemp "$dir/.backup.XXXXXX")
trap 'rm -f "$cookies" "$partial"' EXIT

# The password goes through the environment and stdin, never onto a command line.
status=$(U="$user" P="$password" python3 -c 'import json, os; print(json.dumps({"username": os.environ["U"], "password": os.environ["P"]}))' |
  curl -sS --max-time 30 -c "$cookies" -o /dev/null -w '%{http_code}' \
    -H 'Content-Type: application/json' --data-binary @- "$url/api/login") || die "cannot reach $url"
[ "$status" = 200 ] || die "login failed (HTTP $status)"

status=$(curl -sS --max-time 600 -b "$cookies" -o "$partial" -w '%{http_code}' "$url/api/instructor/download") ||
  die "download failed"
[ "$status" = 200 ] || die "download failed (HTTP $status); is that the instructor account?"
python3 -c 'import sys, zipfile; sys.exit(zipfile.ZipFile(sys.argv[1]).testzip() is not None)' "$partial" ||
  die "the downloaded zip is damaged"

out=$dir/$(date +%Y-%m-%d_%H_%M).zip
mv -f "$partial" "$out"
echo "$out"
