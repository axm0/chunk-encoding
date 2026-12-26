#!/bin/bash
# The 7 TU Munich clips: only the frames that are used (0, 2 to 160), one request at a time, about 252 MB a clip. Run in an empty folder. FFmpeg needed.
set -e; X=https://media.xiph.org/video/derf; T=ftp.ldv.e-technik.tu-muenchen.de/pub/test_sequences/1080p/ReadMe_1080p.txt; mkdir -p dl raw/tum
curl -fsS -m 60 -o ReadMe_1080p.txt "$X/$T"; echo "$X/$T" > ReadMe_1080p.url
cat > frames.py <<'P'
import http.client, sys, time, hashlib
name, out = sys.argv[1:]; S = 1920 * 1080 * 3 // 2; F = S + 6; host = "media.xiph.org"; path = f"/video/derf/y4m/{name}_1080p25.y4m"; c = None
def get(a, b):
    global c
    for t in range(8):
        try:
            if c is None: c = http.client.HTTPSConnection(host, timeout=45)
            c.request("GET", path, headers={"Range": f"bytes={a}-{b}"}); r = c.getresponse(); d = r.read()
            if r.status == 206 and len(d) == b - a + 1: return d
        except Exception as e: print("retry", e, file=sys.stderr)
        c = None; time.sleep(3)
    sys.exit("gave up")
h = get(0, 199); h = h[:h.index(b"\n") + 1]; assert b"W1920 H1080 F25:1" in h, h
with open(out, "wb") as f:
    for k in range(0, 162, 2):
        d = get(len(h) + k * F, len(h) + (k + 1) * F - 1); assert d[:6] == b"FRAME\n", k; f.write(d[6:])
P
for c in blue_sky pedestrian_area riverbed rush_hour station2 sunflower tractor; do o=raw/tum/$c.yuv; [ -s $o ] && continue
 python3 frames.py $c dl/f.yuv; shasum -a 256 dl/f.yuv | sed "s#dl/f.yuv#$c 1080p frames#" >> SHA256.txt
 ffmpeg -v error -y -f rawvideo -pix_fmt yuv420p -s 1920x1080 -r 25 -i dl/f.yuv -vf "scale=-2:480:flags=lanczos:out_color_matrix=bt709,crop=832:480,format=yuv420p" -fps_mode passthrough -f rawvideo $o
 [ $(stat -f %z $o) = $((832*480*3/2*81)) ]; shasum -a 256 $o >> SHA256.txt; echo "$c ok"; done
