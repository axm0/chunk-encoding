#!/bin/bash
# The 30 AI clips of the main test, in the order of ai-main-names.txt. No stated licence: private testing only.
set -e; mkdir -p raw/ai dl; i=0
while IFS= read -r n || [ -n "$n" ]; do i=$((i+1)); o=raw/ai/$(printf %02d $i).yuv; [ -s $o ] && continue
 u="https://huggingface.co/datasets/krishagarwal/self_forcing_metric_videos/resolve/c2dd815c02e4eb982edc72fc4caf3217b4063c31/metrics_self_forcing_vbench_videos/$(python3 -c 'import sys,urllib.parse as u;print(u.quote(sys.argv[1]))' "$n")"
 for t in 1 2 3 4 5 6; do curl -fsSL --connect-timeout 20 -m 120 -o dl/a.mp4 "$u" </dev/null && break; sleep 3; done
 ./ffmpeg -v error -y -i dl/a.mp4 -pix_fmt yuv420p -f rawvideo $o </dev/null; [ $(stat -c %s $o) = $((832*480*3/2*81)) ]; done < ai-main-names.txt
rm -f dl/a.mp4; ls raw/ai | wc -l; echo AI_DONE
