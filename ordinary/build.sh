#!/bin/bash
# x264 master of 2026-12-24, untouched and with each planner fix. B is fix 2 written for any choice of reference B-frames, as an upstream patch would need.
set -e; [ -d x264 ] || timeout 300 git clone -q https://code.videolan.org/videolan/x264.git; git -C x264 checkout -q 0480cb05fa188d37ae87e8f4fd8f1aea3711f7ee; git -C x264 log -1 --format='%H %cd'
for b in stock A B AB; do rm -rf s-$b; cp -r x264 s-$b; for p in A B; do case $b in *$p*) patch -sp1 -d s-$b < $p-*.patch;; esac; done
 (cd s-$b && ./configure --enable-static --disable-opencl --extra-cflags=-Wno-error >/dev/null && make -j6 >/dev/null 2>&1); cp s-$b/x264 x264-$b; done
sha256sum x264-*; ./x264-stock --version; echo BUILD_DONE
