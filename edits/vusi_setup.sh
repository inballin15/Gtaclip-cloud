#!/usr/bin/env bash
# One step to get everything the VUSI edit recipe (edits/vusi_edit.py) needs, into the paths it expects.
# Then: python3 edits/vusi_edit.py   -> /tmp/claude-0/v10/NickEh30_best_of_VUSI_edit_v7.mp4 (~2 min)
# Finished video is kept on the 'hand-edits' branch. Rules Nicholas set: audio never drops out (to the last frame),
# whole facecam always visible, no captions from the WASTED shot / VUSI outro on, every shot holds the real action.
# Save every finished hand-made edit to the 'hand-edits' branch (under 100 MB: re-encode crf 17 if needed).
set -e
R=inballin15/Gtaclip-cloud; T=/tmp/claude-0; cd "$(dirname "$0")/.."
mkdir -p $T/{v10/b,best,g,n,ref,sep}
dl() { rid=$(gh api repos/$R/releases/tags/$1 -q .id)
       set -- $(gh api --paginate "repos/$R/releases/$rid/assets?per_page=100" -q ".[]|select(.name|test(\"$2\"))|\"\(.id) \(.name)\"" | head -1) "$3"
       [ -s "$3/$2" ] || gh api -H "Accept: application/octet-stream" repos/$R/releases/assets/$1 > "$3/$2"; }
for p in '^clip_02_ModernPrettySalmonFloof\-NOA94s2iCBKUu7Kb\.mp4$' '^clip_04_BlindingNeighborlyOxChocolateRain\-ALweat\.mp4$' '^clip_09_InventivePreciousYamCharlieBitMe\-yk4n_Qb\.mp4$' '^clip_14_SolidRelatedLegImGlitch\-NO\-B69FhGvetGvA4\.mp4$' '^clip_18_ObedientMushyHawkLitty\-xYK3Biiuknh7Y3Oi\.mp4$' '^pick_PlainVainBisonCopyThis\-yjsGF\-3aQPwyeMa7\.mp4$'; do dl raw-footage "$p" $T/best; done   # exact names (other streamers' downloads reuse clip_NN_)
dl raw-footage '^vod2945368698_6585_6615' $T/g
[ -s $T/n/granny.mp4 ] || { dl site-big 'ScrumptiousSplendidChickenBudBlast-lpIFNJZqzLXTVkCJ_ab72203e' $T/n; mv $T/n/v__ed__Scrump*.mp4 $T/n/granny.mp4; }
git fetch -q --depth=1 origin edit-audio
git show FETCH_HEAD:ref_audio.m4a > $T/ref/ref_audio.m4a; git show FETCH_HEAD:sep_out/music.wav > $T/sep/music.wav
ffmpeg -v error -y -i $T/ref/ref_audio.m4a -ar 48000 $T/ref/ref_audio.wav
cp edits/data/words.json $T/words.json; cp edits/data/bwords.json $T/bwords.json
echo "ready: python3 edits/vusi_edit.py"
