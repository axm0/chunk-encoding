#!/bin/bash
set -e
cd "$(dirname "$0")"
source cl.sh
bash run.sh p4.jsonl "$AI$UN" 1.0 < pilot/p6.txt
