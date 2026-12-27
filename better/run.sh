#!/bin/bash
# push the scripts, then run a pilot: run.sh FILE CLIPS BUFS < variants   (Mac side)
: "${PC_QUEUE:?Set PC_QUEUE to the local pc.py queue client}"
A=$(base64 < /dev/stdin | tr -d '\n')
exec python3 "$PC_QUEUE" --gpu chunkbetter "echo $A | base64 -d > tmp/v.\$\$; ../chunk/.venv/bin/python pilot.py $1 $2 $3 < tmp/v.\$\$; rm tmp/v.\$\$"
