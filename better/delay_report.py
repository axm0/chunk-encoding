"""delay_report.py OUT.json: per version and player, the time from a batch's arrival to the screen, and frames that only appear once the next batch is there."""
import json, statistics as st, sys
R = json.load(open(sys.argv[1])); b = lambda i: 0 if i < 9 else 1 + (i - 9) // 12; G = {}
for r in R: G.setdefault((r["mode"], r["name"]), []).append(r)
for (m, n), rs in sorted(G.items()):
    place = {k: [] for k in range(12)}; wait = tot = miss = 0; every = []; last = []
    for r in rs:
        s = {int(k): v for k, v in r["shown"].items()}; A = r["arrive"]
        for i in range(9, 309):
            if i not in s: miss += 1; continue
            k = b(i); d = s[i] - A[k]; place[(i - 9) % 12].append(d); tot += 1; wait += s[i] >= A[k + 1]; every.append(d)
            if (i - 9) % 12 == 11: last.append(d)
    med = [f"{st.median(place[k]):.0f}" if place[k] else "-" for k in range(12)]
    print(f"{m:4}{n:10} frames after the next batch arrived {wait:4}/{tot} | never shown {miss:3} | ms after arrival by place: {' '.join(med)} | median of all {st.median(every):.0f} | stalls while playing {sum(1 for r in rs for e in r['events'] if e[0]=='waiting' and .1 < e[2] < 19.9)}, dropped {sum(int(r['info']) for r in rs) if m == 'mse' else '-'}")
