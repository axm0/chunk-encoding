#!/bin/bash
# NTIA clips (US government, research use), first 170 frames, in 250 MB pieces. Run after ordinary/fetch.sh.
B=https://media.xiph.org/video/derf/y4m; mkdir -p clips
for c in aspen_1080p red_kayak_1080p west_wind_easy_1080p touchdown_pass_1080p; do
 [ -s clips/$c.y4m ] && continue
 for i in 0 1 2; do n=0; until [ $n -ge 5 ] || curl -fsS --speed-time 30 --speed-limit 1000 -r $((i*250000000))-$((i*250000000+249999999)) -o $c.p$i $B/$c.y4m; do n=$((n+1)); sleep 3; done; done
 cat $c.p0 $c.p1 $c.p2 > $c.all; [ $(stat -c %s $c.all) = 750000000 ] && mv $c.all clips/$c.y4m; rm -f $c.p? $c.all
done; ls -la clips; echo FETCH2_DONE
