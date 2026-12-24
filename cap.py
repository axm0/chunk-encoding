"""The batch test again with a bitrate cap: same target bitrate for every setup, small buffer, as live streams run."""
import json,math,os,subprocess,statistics as st
import numpy as np, concurrent.futures as cf
src=open("flush.py").read(); exec(src.split("for k in clips: subprocess")[0])
KB=(400,700,1200,2000)
# one second of buffer is lenient, a quarter second is typical for interactive video
def par(c,kb,buf): return C[c][1].strip(":")+f":bitrate={kb}:vbv-maxrate={kb}:vbv-bufsize={int(kb*buf)}"
def job3(a):
    k,c,kb,buf=a; p,_,f,n=C[c]; o=f"out/c-{k}-{c}-{kb}-{buf}"
    r=subprocess.run(["./enc",f"raw/{k}.yuv","832","480",p,"25",par(c,kb,buf),str(f),str(n),o+".h264"],check=True,capture_output=True,text=True); under=r.stderr.count("underflow")
    subprocess.run(["ffmpeg","-v","error","-i",o+".h264","-f","rawvideo","-pix_fmt","yuv420p","-s","832x480","-r","16","-i",f"raw/{k}.yuv","-lavfi",f"[0:v]setpts=N/16/TB,split[a][b];[1:v]setpts=N/16/TB,split[c][d];[a][c]libvmaf=log_fmt=json:log_path={o}.json:n_threads=1;[b][d]ssim=stats_file={o}.ssim","-f","null","-"],check=True,capture_output=True)
    j=json.load(open(o+".json")); fr=[x["metrics"]["vmaf"] for x in j["frames"]]; assert len(fr)==81
    s=st.mean(float(l.split("All:")[1].split()[0]) for l in open(o+".ssim")); size=os.path.getsize(o+".h264"); os.remove(o+".h264")
    return k,c,kb,size,st.mean(fr),-10*math.log10(1-s),float(np.percentile(fr,5)),under,buf
for buf in(1.0,0.25):
    with cf.ThreadPoolExecutor(6) as ex: R=list(ex.map(job3,[(k,c,kb,buf) for k in clips for c in("zero","batch4","batch12") for kb in KB]))
    json.dump(R,open(f"res-cap-{buf}.json","w")); g=lambda k,c,i:[(r[3],r[i]) for r in R if r[0]==k and r[1]==c]
    print(f"== buffer {buf}s"); 
    for c in("zero","batch4","batch12"): print(c,"actual/target bitrate %.3f"%st.mean(r[3]*8/(81/16)/1000/r[2] for r in R if r[1]==c),"overflows",sum(r[7] for r in R if r[1]==c),"worst-5%% frame VMAF %.1f"%st.mean(r[6] for r in R if r[1]==c))
    for c in("batch4","batch12"):
        for m,i in(("vmaf",4),("ssim",5)):
            d=[-bd(g(k,"zero",i),g(k,c,i)) for k in clips]; print(f"{c} {m}: median {st.median(d):.1f}%  middle half {np.percentile(d,25):.1f} to {np.percentile(d,75):.1f}  worst {min(d):.1f}",flush=True)
