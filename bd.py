"""How much could an encoder save by looking ahead inside a generated chunk? Rolling lookahead gives an upper bound."""
import json,subprocess,sys,os,concurrent.futures as cf,statistics as st,math
import numpy as np
from scipy.interpolate import PchipInterpolator as P
PRESET=sys.argv[1]; CRF=[20,25,30,35]
base="sliced-threads=0:sync-lookahead=0:keyint=infinite:scenecut=0:force-cfr=1:"
CFG={"zero":base+"bframes=0:rc-lookahead=0:mbtree=0","look3":base+"bframes=2:rc-lookahead=3:mbtree=1:b-adapt=1","look11":base+"bframes=3:rc-lookahead=11:mbtree=1:b-adapt=1"}
def job(a):
    clip,c,q=a; o=f"out/{PRESET}-{clip}-{c}-{q}"
    r=subprocess.run(["ffmpeg","-v","error","-y","-i",f"src/{clip}.mp4","-an","-c:v","libx264","-threads","1","-preset",PRESET,"-crf",str(q),"-x264-params",CFG[c],o+".mp4"],capture_output=True,text=True)
    if r.returncode: raise RuntimeError(r.stderr[-300:])
    subprocess.run(["ffmpeg","-v","error","-i",o+".mp4","-i",f"src/{clip}.mp4","-lavfi",f"[0:v]split[a][b];[1:v]split[c][d];[a][c]libvmaf=log_fmt=json:log_path={o}.json:n_threads=1;[b][d]ssim=stats_file={o}.ssim","-f","null","-"],check=True,capture_output=True)
    v=json.load(open(o+".json"))["pooled_metrics"]["vmaf"]["mean"]; s=st.mean(float(l.split("All:")[1].split()[0]) for l in open(o+".ssim")); n=os.path.getsize(o+".mp4"); os.remove(o+".mp4"); return clip,c,q,n,v,-10*math.log10(1-s)
def bd(a,b):
    a=sorted(a,key=lambda x:x[1]); b=sorted(b,key=lambda x:x[1]); lo=max(a[0][1],b[0][1]); hi=min(a[-1][1],b[-1][1])
    f=[P([x[1] for x in z],np.log([x[0] for x in z])) for z in(a,b)]; return (math.exp((f[1].integrate(lo,hi)-f[0].integrate(lo,hi))/(hi-lo))-1)*100
os.makedirs("out",exist_ok=True); clips=[f[:-4] for f in sorted(os.listdir("src"))]
with cf.ThreadPoolExecutor(6) as ex: R=list(ex.map(job,[(k,c,q) for k in clips for c in CFG for q in CRF]))
out={}
for m,i in(("vmaf",4),("ssim",5)):
    for c in("look3","look11"):
        d=[-bd([(r[3],r[i]) for r in R if r[0]==k and r[1]=="zero"],[(r[3],r[i]) for r in R if r[0]==k and r[1]==c]) for k in clips]; out[m,c]=d
        print(PRESET,m,c,"median saving %.1f%%  quartiles %.1f to %.1f  worst %.1f best %.1f"%(st.median(d),*np.percentile(d,[25,75]),min(d),max(d)))
json.dump([list(r) for r in R],open(f"res-{PRESET}.json","w")); print("vmaf range",round(min(r[4] for r in R),1),round(max(r[4] for r in R),1))
