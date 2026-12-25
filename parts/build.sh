#!/bin/bash
# x264 0480cb0 with the resume change only (batching alone), plus each planner fix alone, plus all three
set -e; R=0480cb05fa188d37ae87e8f4fd8f1aea3711f7ee; [ -d x264 ] || timeout 300 git clone -q https://code.videolan.org/videolan/x264.git
for b in resume f1 f2 f3 all; do [ -x enc-$b ] && continue; rm -rf l-$b; cp -r x264 l-$b; git -C l-$b checkout -q $R; P="0-resume"
 case $b in f1) P="$P 1-last-group";; f2) P="$P 2-pyramid-cost";; f3) P="$P 3-row-rule";; all) P="$P 1-last-group 2-pyramid-cost 3-row-rule";; esac
 for p in $P; do patch -sp1 -d l-$b < $p.patch; done
 (cd l-$b && ./configure --enable-static --disable-cli --disable-opencl >/dev/null && make -j6 >/dev/null 2>&1); gcc -O2 enc.c -Il-$b l-$b/libx264.a -lm -lpthread -ldl -o enc-$b; echo $b $P; done
sha256sum enc-*; echo LIB_DONE
