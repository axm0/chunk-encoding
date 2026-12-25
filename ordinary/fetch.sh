#!/bin/bash
# Test clips with a stated licence, in pieces under 260 MB. Prefixes of the originals from media.xiph.org.
set -e; mkdir -p clips; B=https://media.xiph.org/video/derf
get(){ [ -s "$2" ] || { curl -fsS --retry 5 --speed-time 30 --speed-limit 1000 -r "$3" -o "$2.part" "$1"; mv "$2.part" "$2"; }; }
cut_(){ python3 -I - "$1" "$2" "$3" <<'P'
import sys,re
a,o,n=sys.argv[1:];n=int(n);f=open(a,'rb');h=f.readline();w,hh=[int(re.search(rb' %c(\d+)'%c,h)[1]) for c in b'WH'];s=w*hh*3//2;c=re.search(rb' C(\S+)',h);assert not c or c[1] in(b'420',b'420jpeg',b'420mpeg2',b'420paldv'),h
q=open(o,'wb');q.write(h);k=0
while k<n:
    l=f.readline();d=f.read(s)
    if len(d)<s or not l.startswith(b'FRAME'):break
    q.write(l);q.write(d);k+=1
print(o,w,hh,k,h.decode().strip())
P
}
# public domain
for c in FourPeople_1280x720_60 KristenAndSara_1280x720_60 vidyo1_720p_60fps vidyo4_720p_60fps Johnny_1280x720_60 vidyo3_720p_60fps in_to_tree_420_720p50 park_joy_420_720p50 old_town_cross_420_720p50 ducks_take_off_420_720p50 sintel_trailer_2k_480p24; do
 [ -s clips/$c.y4m ] && continue
 get $B/y4m/$c.y4m $c.p0 0-249999999; get $B/y4m/$c.y4m $c.p1 250000000-416000000 || :; cat $c.p0 $c.p1 > $c.all 2>/dev/null || cp $c.p0 $c.all; cut_ $c.all clips/$c.y4m 300; rm -f $c.p0 $c.p1 $c.all
done
for c in big_buck_bunny_720p24 elephants_dream_720p24; do
 [ -s clips/$c.y4m ] && continue
 for i in 0 1 2; do get $B/y4m/$c.y4m.xz $c.p$i $((i*250000000))-$((i*250000000+249999999)); done
 cat $c.p0 $c.p1 $c.p2 | xz -dc > $c.all 2>/dev/null || :; cut_ $c.all clips/$c.y4m 2000; rm -f $c.p? $c.all
done
ls -la clips; echo FETCH_DONE
