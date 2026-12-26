#!/bin/bash
cd /private/tmp/claude-501/s/619612366685/scratchpad/chunk-better/better
source cl.sh
bash run.sh p4.jsonl "$AI$UN" 1.0,0.25 < p5.txt
bash run.sh p4q.jsonl "$AI$UN" 0 < p5q.txt
