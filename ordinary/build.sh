#!/bin/bash
# Current x264 master, untouched and with each planner fix
set -e; [ -d x264 ] || timeout 300 git clone -q https://code.videolan.org/videolan/x264.git; git -C x264 log -1 --format='%H %cd'
cp ~/video-enc/up/A.patch ~/video-enc/up/B.patch .
for b in stock A B AB; do rm -rf s-$b; cp -r x264 s-$b; for p in A B; do case $b in *$p*) patch -sp1 -d s-$b < $p.patch;; esac; done
 (cd s-$b && ./configure --enable-static --disable-opencl --extra-cflags=-Wno-error >/dev/null && make -j6 >/dev/null 2>&1); cp s-$b/x264 x264-$b; done
sha256sum x264-*; cp ~/video-enc/dl/bin/ffmpeg ffmpeg; ./ffmpeg -version | head -1; ./x264-stock --version; echo BUILD_DONE
