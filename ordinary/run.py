"""One encode and one quality measurement per setting; results are appended to res.jsonl, so a stopped run can continue."""
import json,math,os,re,subprocess,sys,threading,concurrent.futures as cf
R={"FourPeople_1280x720_60":400,"KristenAndSara_1280x720_60":400,"vidyo1_720p_60fps":400,"vidyo4_720p_60fps":400,"sintel_trailer_2k_480p24":300,"in_to_tree_420_720p50":1500,"park_joy_420_720p50":2500,"old_town_cross_420_720p50":1200,"ducks_take_off_420_720p50":2500,"big_buck_bunny_720p24":700,"elephants_dream_720p24":700}
LONG=("big_buck_bunny_720p24","elephants_dream_720p24"); 
def N(c):
    h=open(f"clips/{c}.y4m","rb").readline(); w,y=(int(re.search(rb" %c(\d+)"%k,h)[1]) for k in b"WH"); return (os.path.getsize(f"clips/{c}.y4m")-len(h))//(w*y*3//2+6)
M={"cbr0.5":lambda r:["--bitrate",r,"--vbv-maxrate",r,"--vbv-bufsize",r//2],"cbr1":lambda r:["--bitrate",r,"--vbv-maxrate",r,"--vbv-bufsize",r],"cbr2":lambda r:["--bitrate",r,"--vbv-maxrate",r,"--vbv-bufsize",2*r],"crf23cap":lambda r:["--crf",23,"--vbv-maxrate",r,"--vbv-bufsize",2*r]}
def cpu(cmd):
    with open(f"tmp/{threading.get_ident()}.err","w+") as e:
        p=subprocess.Popen(list(map(str,cmd)),stdout=subprocess.DEVNULL,stderr=e); _,s,u=os.wait4(p.pid,0); p.returncode=s; e.seek(0); t=e.read(); assert s==0,(cmd,s,t[-800:]); return u.ru_utime+u.ru_stime,t
def cmd(c,m,p,b,r,t,o): return [f"./x264-{b}","--preset",p,"--threads",t,"--no-progress",*M[m](r),"-o",o,f"clips/{c}.y4m"]
def job(a):
    c,m,p,b,r,t=a; o="tmp/"+"-".join(map(str,a)); s,err=cpu(cmd(c,m,p,b,r,t,o+".264")); size=os.path.getsize(o+".264"); n=N(c); fps=eval(re.search(r"F(\d+:\d+)",open(f"clips/{c}.y4m","rb").readline().decode())[1].replace(":","/"))
    cpu(["./ffmpeg","-v","error","-threads",1,"-i",o+".264","-threads",1,"-i",f"clips/{c}.y4m","-filter_complex_threads",1,"-lavfi",f"[0:v]settb=1/50,setpts=N,split=3[a][b][e];[1:v]settb=1/50,setpts=N,split=3[c][d][f];[a][c]libvmaf=log_fmt=json:log_path={o}.json:n_threads=1;[b][d]ssim=stats_file={o}.ssim;[e][f]psnr=stats_file={o}.psnr","-f","null","-"])
    v=[x["metrics"]["vmaf"] for x in json.load(open(o+".json"))["frames"]]; S=[float(l.split(" Y:")[1].split()[0]) for l in open(o+".ssim")]; P=[float(l.split("mse_y:")[1].split()[0]) for l in open(o+".psnr")]; assert len(v)==len(S)==len(P)==n,(a,len(v),len(S),len(P))
    for e in(".264",".json",".ssim",".psnr"): os.remove(o+e)
    w=sorted(v)
    return dict(clip=c,mode=m,preset=p,build=b,rate=r,threads=t,kbps=size*8/n*fps/1000,vmaf=sum(v)/n,ssim=-10*math.log10(1-sum(S)/n),psnr=10*math.log10(255**2/(sum(P)/n)),worst5=sum(w[:n//20])/(n//20),worst=w[0],under=err.count("underflow"),cpu=s)
if __name__=="__main__":
    os.makedirs("tmp",exist_ok=True); K=("clip","mode","preset","build","rate","threads"); done={tuple(json.loads(l)[k] for k in K) for l in open("res.jsonl")} if os.path.exists("res.jsonl") else set()
    J=[(c,m,p,b,R[c]*k,t) for c in R for p in("medium","veryfast") for m in M for t in(1,4) for k in(1,2,4,8) for b in("stock","A","B","AB") if (t==1 or m=="cbr1") and (c not in LONG or m in("cbr1","cbr2"))]
    part=int(sys.argv[1]); J=[a for a in J[part::2] if a not in done]; L=threading.Lock(); print(len(J),"to do",flush=True)
    with cf.ThreadPoolExecutor(8) as ex, open("res.jsonl","a") as f:
        for r in ex.map(job,J): f.write(json.dumps(r)+"\n"); f.flush()
    print("RUN_DONE",flush=True)
