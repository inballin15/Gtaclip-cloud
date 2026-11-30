#!/usr/bin/env bash
# Fast copy of the site branch (Nov 30): fetch only the file list, then download just the files that are new or
# changed since the last copy in OUT (kept in the Actions cache). Before, every run downloaded the whole ~1 GB site
# (2-3 min) even when only a few clips had changed.
#   site_sync.sh <branch> <out dir> [path prefix ...]     e.g.  site_sync.sh gh-pages _minesite_src v/m
# Prints how much it downloaded. <out dir>.oids remembers which version of each file is there.
set -euo pipefail
ref=$1; out=$2; shift 2
man="$out.oids"
mkdir -p "$out"; touch "$man"
# a second name for the same repo, "site", that only ever downloads files on request - "origin" stays a normal
# remote, so everything else (upload parts, edits, ...) still downloads whole as before
git remote get-url site >/dev/null 2>&1 || git remote add site "$(git remote get-url origin)"
git config remote.site.promisor true
git config remote.site.partialclonefilter blob:none
git config remote.site.fetch "+refs/heads/$ref:refs/remotes/origin/$ref"
git config gc.auto 0
git fetch -q --depth=1 --filter=blob:none site "+$ref:refs/remotes/origin/$ref"
git ls-tree -r "origin/$ref" -- "$@" | awk -F'\t' '{split($1,a," "); if (a[2]=="blob") print a[3] "\t" $2}' | LC_ALL=C sort > /tmp/site_new.oids
LC_ALL=C sort "$man" > /tmp/site_old.oids
# files that are gone or changed: remove them
LC_ALL=C comm -23 /tmp/site_old.oids /tmp/site_new.oids | cut -f2- | while IFS= read -r p; do rm -f "$out/$p"; done
LC_ALL=C comm -13 /tmp/site_old.oids /tmp/site_new.oids > /tmp/site_get.oids
# a file that is in the list but missing on disk (cache saved halfway) is fetched again
LC_ALL=C comm -12 /tmp/site_old.oids /tmp/site_new.oids | while IFS=$'\t' read -r o p; do [ -f "$out/$p" ] || printf '%s\t%s\n' "$o" "$p"; done >> /tmp/site_get.oids
n=$(wc -l < /tmp/site_get.oids)
if [ "$n" -gt 0 ]; then
  # one request for all the missing files (not one per file)
  cut -f1 /tmp/site_get.oids | sort -u | { grep -v '^e69de29bb2d1d6434b8b29ae775ad8c2e48c5391$' || true; } \
    | xargs -r -n 400 git -c fetch.negotiationAlgorithm=noop fetch -q --no-tags --no-write-fetch-head site
  while IFS=$'\t' read -r o p; do
    mkdir -p "$out/$(dirname "$p")"
    if [ "$o" = e69de29bb2d1d6434b8b29ae775ad8c2e48c5391 ]; then : > "$out/$p"; else git cat-file blob "$o" > "$out/$p"; fi
  done < /tmp/site_get.oids
fi
cp /tmp/site_new.oids "$man"
mb=0
[ "$n" -gt 0 ] && mb=$(cut -f2- /tmp/site_get.oids | (cd "$out" && xargs -r -d '\n' du -cm 2>/dev/null) | tail -1 | cut -f1)
echo "site copy: $(wc -l < /tmp/site_new.oids) files, downloaded $n new/changed (${mb} MB of $(du -sm "$out" | cut -f1) MB)"
[ -n "${GITHUB_OUTPUT:-}" ] && echo "mb=${mb}" >> "$GITHUB_OUTPUT" || true
