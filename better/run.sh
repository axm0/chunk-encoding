#!/bin/bash
# push the scripts, then run a pilot: run.sh FILE CLIPS BUFS < variants   (Mac side)
S=/private/tmp/claude-501/s/619612366685/scratchpad; A=$(base64 < /dev/stdin | tr -d '\n')
exec $S/pc.sh --gpu chunkbetter "echo $A | base64 -d > tmp/v.\$\$; ../chunk/.venv/bin/python pilot.py $1 $2 $3 < tmp/v.\$\$; rm tmp/v.\$\$"
