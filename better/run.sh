#!/bin/bash
# Run a pilot through the local queue client. Pass FILE CLIPS BUFS and pipe in variants.
set -euo pipefail
: "${PC_QUEUE:?Set PC_QUEUE to the local pc.py queue client}"
variants=$(base64 < /dev/stdin | tr -d '\n')
printf -v args '%q ' "$1" "$2" "$3"
exec python3 "$PC_QUEUE" --gpu chunkbetter "set -e
file=tmp/v.\$\$
trap 'rm -f \"\$file\"' EXIT
echo '$variants' | base64 -d > \"\$file\"
../chunk/.venv/bin/python pilot.py $args < \"\$file\""
