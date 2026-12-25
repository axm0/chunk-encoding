#!/bin/bash
# Puts everything the runs need into one flat folder (default: work/). Linux only. Give it a static FFmpeg build with libvmaf and NVENC:
#   bash setup.sh /path/to/ffmpeg/bin
set -e; cd "$(dirname "$0")"; T=work; mkdir -p $T/tmp
cp confirm/ai-names.txt enc.c measure.py pyproject.toml uv.lock patches/*.patch ordinary/*.patch $T/
for d in parts match first nvenc ordinary confirm; do for f in $d/*.py $d/*.sh; do [ -f "$f" ] || continue; n=$(basename $f); case $n in report.py|neg_report.py|__init__.py) continue;; match.py|neg.py) ;; *) n=$d-$n;; esac; cp $f $T/$n; done; done
cp "$1/ffmpeg" "$1/ffprobe" $T/; cd $T; sha256sum ffmpeg ffprobe; ./ffmpeg -version | sed -n 1p
uv sync -q --frozen; bash ordinary-build.sh; bash parts-build.sh; echo "SETUP_DONE. Next: bash ordinary-fetch.sh && bash parts-fetch.sh && .venv/bin/python parts-prep.py"
