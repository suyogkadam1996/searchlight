#!/usr/bin/env bash
# Set up Searchlight in Google Cloud Shell (https://shell.cloud.google.com). Free, no payment card.
#
#     bash ~/searchlight/scripts/cloud_shell.sh
#
# Run it at the start of EVERY session: Cloud Shell only keeps your home folder, so the database
# program must be started again each time. The data itself is kept in ~/.searchlight. The first run
# takes some minutes, later runs are quick.
set -euo pipefail

project="$HOME/searchlight"
private="$HOME/.searchlight"
mkdir -p "$private"
chmod 700 "$private"

say() { printf '\n\033[1;33m== %s\033[0m\n' "$1"; }

say "1/5 The settings"
# Port 5433, because another project on this computer may use 5432.
cat > "$private/env" <<'ENV'
export DATABASE_URL=postgresql://searchlight:searchlight@localhost:5433/searchlight
export PIP_NO_CACHE_DIR=1
[ -f "$HOME/searchlight/.venv/bin/activate" ] && . "$HOME/searchlight/.venv/bin/activate"
ENV
# Every new terminal reads the settings by itself. Only one project can do that, so DocuMind's line
# is taken out. Its own script puts it back whenever it is started.
touch "$HOME/.bashrc"
documind='[ -f "$HOME/.documind/env" ] && . "$HOME/.documind/env"'
line='[ -f "$HOME/.searchlight/env" ] && . "$HOME/.searchlight/env"'
{ grep -vxF -e "$documind" -e "$line" "$HOME/.bashrc" || true; echo "$line"; } > "$private/bashrc.new"
cat "$private/bashrc.new" > "$HOME/.bashrc"
rm "$private/bashrc.new"
echo "Ready."

say "2/5 The libraries"
cd "$project"
[ -x .venv/bin/python ] || python3 -m venv .venv
set +u; . "$private/env"; set -u
pip install --quiet --disable-pip-version-check -r requirements.txt
echo "Ready."

say "3/5 The database"
if ! docker ps --format '{{.Names}}' | grep -qx searchlight-db; then
    docker rm -f searchlight-db >/dev/null 2>&1 || true
    docker run -d --name searchlight-db -p 127.0.0.1:5433:5432 \
        -e POSTGRES_USER=searchlight -e POSTGRES_PASSWORD=searchlight -e POSTGRES_DB=searchlight \
        -v "$private/database:/var/lib/postgresql/data" pgvector/pgvector:pg16 >/dev/null
fi
for attempt in $(seq 1 30); do
    python -c 'import os, psycopg; psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=2).close()' 2>/dev/null && break
    [ "$attempt" = 30 ] && { echo "The database doesn't answer:"; docker logs --tail 15 searchlight-db; exit 1; }
    sleep 2
done
python scripts/setup_database.py

say "4/5 Saving to GitHub"
# A key only for this one project. GitHub gets the public half; the private half stays here.
key="$private/github_key"
[ -f "$key" ] || ssh-keygen -q -t ed25519 -N "" -C "searchlight cloud shell" -f "$key"
git config core.sshCommand "ssh -i $key -o IdentitiesOnly=yes -o BatchMode=yes -o StrictHostKeyChecking=accept-new"
git remote set-url --push origin git@github.com:suyogkadam1996/searchlight.git
# The same name as in the earlier commits.
git config user.name >/dev/null || git config user.name "$(git log -1 --format=%an)"
git config user.email >/dev/null || git config user.email "$(git log -1 --format=%ae)"
if git push --dry-run --quiet 2>/dev/null; then
    echo "Works."
else
    echo "Not connected yet. Open https://github.com/suyogkadam1996/searchlight/settings/keys/new"
    echo "Title: cloud shell. Tick 'Allow write access'. Paste this whole line as the key:"
    echo
    cat "$key.pub"
fi

say "5/5 This computer"
free -h | sed -n '1,2p'
df -h "$HOME" | sed -n '1,2p'

printf '\n\033[1;32mDONE. Now type:  source ~/.bashrc && cd ~/searchlight\033[0m\n'
