#!/bin/bash
set -e
cd "$(dirname "$0")"
source cl.sh
bash run.sh p4.jsonl "$AI$UN" 1.0,0.25 < pilot/p5.txt
bash run.sh p4q.jsonl "$AI$UN" 0 < pilot/p5q.txt
