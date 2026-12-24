"""Bitrate-cap test: the stock planner against the fixed planner (ab) and the fixed planner with the relaxed row rule (abc)."""
import json,math,os,subprocess,sys,statistics as st
import numpy as np, concurrent.futures as cf
src=open("flush.py").read(); exec(src.split("for k in clips: subprocess")[0])
KB=(400,700,1200,2000); S=[("zero","base")]+[(c,b) for c in("batch4","batch12") for b in("base","ab","abc")]
def par(c,kb,buf): return C[c][1].strip(":")+f":bitrate={kb}:vbv-maxrate={kb}:vbv-bufsize={int(kb*buf)}"
def job(a):
    k,(c,b),kb,buf=a; p,_,f,n=C[c]; o=f"out/p-{k}-{c}-{b}-{kb}-{buf}"
    r=subprocess.run([f"./enc-{b}",f"raw/{k}.yuv","832","480",p,"25",par(c,kb,buf),str(f),str(n),o+".h264"],check=True,capture_output=True,text=True); x=r.stdout.split(); assert x[0]==x[1]=="81"
    subprocess.run(["./dl/bin/ffmpeg","-v","error","-i",o+".h264","-f","rawvideo","-pix_fmt","yuv420p","-s","832x480","-r","16","-i",f"raw/{k}.yuv","-lavfi",f"[0:v]setpts=N/16/TB,split[a][b];[1:v]setpts=N/16/TB,split[c][d];[a][c]libvmaf=log_fmt=json:log_path={o}.json:n_threads=1;[b][d]ssim=stats_file={o}.ssim","-f","null","-"],check=True,capture_output=True)
    fr=[x["metrics"]["vmaf"] for x in json.load(open(o+".json"))["frames"]]; assert len(fr)==81
    s=st.mean(float(l.split("All:")[1].split()[0]) for l in open(o+".ssim")); size=os.path.getsize(o+".h264")
    for e in(".h264",".json",".ssim"): os.remove(o+e)
    return k,c+"-"+b,kb,size,st.mean(fr),-10*math.log10(1-s),float(np.percentile(fr,5)),r.stderr.count("underflow"),buf,int(x[2])
for buf in(1.0,0.25):
    with cf.ThreadPoolExecutor(20) as ex: R=list(ex.map(job,[(k,s,kb,buf) for k in clips for s in S for kb in KB]))
    json.dump(R,open(f"res-plan-{buf}.json","w")); g=lambda k,c,i:[(r[3],r[i]) for r in R if r[0]==k and r[1]==c]; N=[c+"-"+b for c,b in S]
    print(f"== buffer {buf}s")
    for c in N:
        v=[r for r in R if r[1]==c]; print(f"{c:13} used {st.mean(r[3]*8/(81/16)/1000/r[2] for r in v):.3f}  overflows {sum(r[7] for r in v)}  held {max(r[9] for r in v)}  mean VMAF {st.mean(r[4] for r in v):.2f}  worst-5% VMAF {st.mean(r[6] for r in v):.2f}")
    for c in N[1:]:
        for m,i in(("vmaf",4),("ssim",5),("worst",6)):
            d=[]
            for k in clips:
                try: d.append(-bd(g(k,"zero-base",i),g(k,c,i)))
                except Exception as e: pass
            d=[x for x in d if x==x]; print(f"{c:13} {m:5} n={len(d)} median {st.median(d):5.1f}%  middle half {np.percentile(d,25):.1f} to {np.percentile(d,75):.1f}  worst {min(d):.1f}",flush=True)
