"""The slower `faster` preset without lookahead under the same caps, to compare at equal CPU time."""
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
W=0.27/0.64  # batch-of-12 CPU sits this far between the two presets; batch of 4: 0.21/0.64
for buf in(1.0,0.25):
    with cf.ThreadPoolExecutor(20) as ex: R=list(ex.map(job,[(k,("zero-faster","base"),kb,buf) for k in clips for kb in KB]))
    json.dump(R,open(f"res-plan-faster-{buf}.json","w")); A=json.load(open(f"res-plan-{buf}.json"))+[list(r) for r in R]; g=lambda k,c,i:[(r[3],r[i]) for r in A if r[0]==k and r[1]==c]
    v=[r for r in R]; print(f"== buffer {buf}s  faster: used {st.mean(r[3]*8/(81/16)/1000/r[2] for r in v):.3f} worst-5% VMAF {st.mean(r[6] for r in v):.2f}")
    for m,i in(("vmaf",4),("ssim",5)):
        F=[-bd(g(k,"zero-base",i),g(k,"zero-faster-base",i)) for k in clips]; print(f"faster {m}: median {st.median(F):.1f}%")
        for c,w in(("batch4-abc",0.21/0.64),("batch12-abc",0.27/0.64)):
            d=[]
            for k,f in zip(clips,F):
                x=-bd(g(k,"zero-base",i),g(k,c,i)); base=(1-f/100)**w; d.append(100*(1-(1-x/100)/base))
            print(f"  {c} {m} at equal CPU time: median {st.median(d):.1f}%  middle half {np.percentile(d,25):.1f} to {np.percentile(d,75):.1f}  worst {min(d):.1f}")
