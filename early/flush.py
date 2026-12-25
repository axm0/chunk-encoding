"""Bits saved when the encoder may look ahead only inside each batch and must output the whole batch before the next one arrives."""
import json,math,os,subprocess,statistics as st,sys
import numpy as np, concurrent.futures as cf
src=open("bd.py").read(); sys.argv=["bd.py","veryfast"]; exec(src.split("os.makedirs(")[0])
Z,L3,L11=CFG["zero"],CFG["look3"],CFG["look11"]
C={"zero":("veryfast",Z,0,0),"zero-faster":("faster",Z,0,0),"batch4":("veryfast",L3,1,4),"batch12":("veryfast",L11,9,12),"roll3":("veryfast",L3,0,0),"roll11":("veryfast",L11,0,0)}
clips=[f[:-4] for f in sorted(os.listdir("src"))]
def enc(k,c,q,o):
    p,par,a,n=C[c]; r=subprocess.run(["./enc",f"raw/{k}.yuv","832","480",p,str(q),par.strip(":"),str(a),str(n),o],check=True,capture_output=True,text=True).stdout.split(); assert r[0]==r[1],(k,c,q,r); return int(r[2]),float(r[3])
def job2(a):
    k,c,q=a; o=f"out/f-{k}-{c}-{q}"; late,_=enc(k,c,q,o+".h264"); n=os.path.getsize(o+".h264")
    subprocess.run(["ffmpeg","-v","error","-i",o+".h264","-f","rawvideo","-pix_fmt","yuv420p","-s","832x480","-r","16","-i",f"raw/{k}.yuv","-lavfi",f"[0:v]setpts=N/16/TB,split[a][b];[1:v]setpts=N/16/TB,split[c][d];[a][c]libvmaf=log_fmt=json:log_path={o}.json:n_threads=1;[b][d]ssim=stats_file={o}.ssim","-f","null","-"],check=True,capture_output=True)
    j=json.load(open(o+".json")); assert len(j["frames"])==81; s=st.mean(float(l.split("All:")[1].split()[0]) for l in open(o+".ssim")); os.remove(o+".h264")
    return k,c,q,n,j["pooled_metrics"]["vmaf"]["mean"],-10*math.log10(1-s),late
for k in clips: subprocess.run(["ffmpeg","-v","error","-y","-i",f"src/{k}.mp4","-pix_fmt","yuv420p",f"raw/{k}.yuv"],check=True)
with cf.ThreadPoolExecutor(6) as ex: R=list(ex.map(job2,[(k,c,q) for k in clips for c in C for q in CRF]))
json.dump(R,open("res-flush.json","w")); g=lambda k,c,i:[(r[3],r[i]) for r in R if r[0]==k and r[1]==c]
print("most frames held back after a batch:",max(r[6] for r in R))
for ref in("zero","zero-faster"):
    for c in C:
        if c==ref: continue
        for m,i in(("vmaf",4),("ssim",5)):
            d=[-bd(g(k,ref,i),g(k,c,i)) for k in clips]; print(f"{c:12} vs {ref} {m}: median {st.median(d):.1f}%  middle half {np.percentile(d,25):.1f} to {np.percentile(d,75):.1f}  worst {min(d):.1f}")
for c in C: print("cpu",c,"%.3f s per 81 frames"%st.mean(min(enc(k,c,25,"out/cpu.h264")[1] for _ in range(3)) for k in clips))
