#!/bin/bash
# Unused clips, in pieces of at most 250 MB, one at a time. Run inside the confirmation folder; needs ./ffmpeg and uv.
set -e; mkdir -p dl raw/ai raw/clean; X=https://media.xiph.org/video/derf/y4m
VF="scale=-2:480:flags=lanczos:out_color_matrix=bt709,crop=832:480,format=yuv420p"
one(){ local n=0; until curl -fsSL --connect-timeout 20 -m 120 --speed-time 20 --speed-limit 1000 -o "$2" "$1"; do n=$((n+1)); [ $n -lt 8 ] || exit 1; sleep 3; done; }
piece(){ local n=0; until curl -fsS --connect-timeout 20 -m 900 --speed-time 30 --speed-limit 1000 -r "$2" -o "$3" "$1"; do n=$((n+1)); [ $n -lt 6 ] || exit 1; sleep 5; done; }
big(){ : > "$2"; local a=0; while [ $a -lt $3 ]; do b=$((a+249999999)); [ $b -lt $3 ] || b=$(($3-1)); piece "$1" $a-$b dl/p; cat dl/p >> "$2"; a=$((b+1)); done; rm -f dl/p; }
check(){ [ $(stat -c %s "$1") = $((832*480*3/2*81)) ] && echo "ok $1" || { echo "BAD $1"; rm -f "$1"; }; }
pick(){ echo "select='gte(n,$1)*not(mod(n-$1,$2))'"; }
i=0; while IFS= read -r n; do i=$((i+1)); o=raw/ai/$(printf %02d $i).yuv; [ -s $o ] && continue
 one "https://huggingface.co/datasets/krishagarwal/self_forcing_metric_videos/resolve/c2dd815c02e4eb982edc72fc4caf3217b4063c31/metrics_self_forcing_vbench_videos/$(python3 -c 'import sys,urllib.parse as u;print(u.quote(sys.argv[1]))' "$n")" dl/a.mp4 </dev/null
 ./ffmpeg -v error -y -i dl/a.mp4 -pix_fmt yuv420p -f rawvideo $o </dev/null; check $o; done < ai-names.txt
for c in mobcal:720p50_mobcal_ter parkrun:720p50_parkrun_ter shields:720p50_shields_ter stockholm:720p5994_stockholm_ter; do o=raw/clean/${c%%:*}.yuv; [ -s $o ] && continue
 big $X/${c#*:}.y4m dl/c.y4m 370000000; ./ffmpeg -v fatal -y -i dl/c.y4m -vf "$(pick 20 3),$VF" -fps_mode passthrough -frames:v 81 -f rawvideo $o; check $o; done
o=raw/clean/crowd_run.yuv; [ -s $o ] || { big $X/crowd_run_1080p50.y4m dl/c.y4m 760000000; ./ffmpeg -v fatal -y -i dl/c.y4m -vf "$(pick 0 3),$VF" -fps_mode passthrough -frames:v 81 -f rawvideo $o; check $o; }
for c in tears_of_steel:tearsofsteel/tearsofsteel-1080bis-png cosmos_laundromat:cosmoslaundromat/Cosmos_Laundromat_1-2k-png; do o=raw/clean/${c%%:*}.yuv; [ -s $o ] && continue; rm -rf dl/png; mkdir dl/png
 for k in $(seq 0 80); do one https://media.xiph.org/${c#*:}/$(printf %05d $((5000+2*k))).png dl/png/$(printf %03d $k).png; done
 ./ffmpeg -v error -y -i dl/png/%03d.png -vf "$VF" -f rawvideo $o; check $o; done
# ShakeNDry has only 300 frames, too few for every 7th frame, so it was dropped as RULE.md says
for c in Beauty Bosphorus HoneyBee Jockey ReadySetGo YachtRide; do o=raw/clean/${c,,}.yuv; [ -s $o ] && continue; u=https://ultravideo.fi/video/${c}_1920x1080_120fps_420_8bit_YUV_RAW.7z
 z=; until [ -n "$z" ]; do z=$(curl -fsSI --connect-timeout 20 -m 40 $u | tr -d '\r' | awk 'tolower($1)=="content-length:"{print $2}'); done; big $u dl/c.7z $z; [ $(stat -c %s dl/c.7z) = $z ]; rm -rf dl/x; mkdir dl/x
 uv run -q --no-project --with py7zr==1.0.0 python -I -c "import py7zr;py7zr.SevenZipFile('dl/c.7z').extractall('dl/x')"; f=$(find dl/x -name '*.yuv'); [ $(stat -c %s "$f") -ge $((1920*1080*3/2*561)) ]
 ./ffmpeg -v error -y -f rawvideo -pix_fmt yuv420p -s 1920x1080 -r 120 -i "$f" -vf "$(pick 0 7),$VF" -fps_mode passthrough -frames:v 81 -f rawvideo $o; check $o; rm -rf dl/x dl/c.7z; done
rm -rf dl; ls raw/ai | wc -l; ls raw/clean; echo FETCH3_DONE
