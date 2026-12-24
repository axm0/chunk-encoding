"""Is lookahead still worth it when the zero-delay baseline may spend the same CPU time on a slower preset?"""
import json,os,re,resource,subprocess,statistics as st,sys
sys.argv=["bd.py","veryfast"]; src=open("bd.py").read().split("os.makedirs(")[0]; exec(src)
import concurrent.futures as cf
os.makedirs("out",exist_ok=True); os.makedirs("raw",exist_ok=True); clips=[f[:-4] for f in sorted(os.listdir("src"))]
R={("veryfast",r[1],r[0]):[] for r in json.load(open("res-veryfast.json"))}
for r in json.load(open("res-veryfast.json")): R["veryfast",r[1],r[0]].append((r[3],r[4],r[5]))
def run(p):
    global PRESET; PRESET=p
    with cf.ThreadPoolExecutor(6) as ex:
        for k,c,q,n,v,s in ex.map(job,[(k,"zero",q) for k in clips for q in CRF]): R.setdefault((p,"zero",k),[]).append((n,v,s))
for p in("faster","fast","medium"): run(p)
T={}
for k in clips[:8]:
    subprocess.run(["ffmpeg","-v","error","-y","-i",f"src/{k}.mp4","-pix_fmt","yuv420p",f"raw/{k}.y4m"],check=True)
    for p,c in [("veryfast","zero"),("faster","zero"),("fast","zero"),("medium","zero"),("veryfast","look3"),("veryfast","look11")]:
        best=9e9
        for _ in range(3):
            a=resource.getrusage(resource.RUSAGE_CHILDREN).ru_utime
            subprocess.run(["ffmpeg","-v","error","-y","-i",f"raw/{k}.y4m","-an","-c:v","libx264","-threads","1","-preset",p,"-crf","25","-x264-params",CFG[c],"-f","null","-"],check=True,capture_output=True)
            best=min(best,resource.getrusage(resource.RUSAGE_CHILDREN).ru_utime-a)
        T.setdefault((p,c),[]).append(best)
b=("veryfast","zero"); print("config, CPU vs veryfast zero-delay, median saving VMAF / SSIM")
for key in T:
    s=[st.median(-bd([(x[0],x[i]) for x in R[(*b,k)]],[(x[0],x[i]) for x in R[(*key,k)]]) for k in clips) if key!=b else 0 for i in(1,2)]
    print(key,"%.2fx"%(sum(T[key])/sum(T[b])),"%.1f%% / %.1f%%"%tuple(s))
for c in("look3","look11"):
    for p in("faster","fast","medium"):
        d=[-bd([(x[0],x[1]) for x in R[p,"zero",k]],[(x[0],x[1]) for x in R["veryfast",c,k]]) for k in clips]; print(f"{c} at veryfast against zero-delay at {p}: median {st.median(d):.1f}%  middle half {np.percentile(d,25):.1f} to {np.percentile(d,75):.1f}")
