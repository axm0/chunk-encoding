import subprocess,statistics as st,random,json
src=open("flush.py").read(); exec(src.split("for k in clips: subprocess")[0])
S=[("zero","base"),("zero-faster","base"),("batch4","base"),("batch4","abc"),("batch12","base"),("batch12","abc")]; T={}
def par(c): return C[c][1].strip(":")+":bitrate=1200:vbv-maxrate=1200:vbv-bufsize=1200"
J=[(k,s) for k in clips[::2] for s in S]*3; random.Random(0).shuffle(J)
for k,(c,b) in J:
    p,_,f,n=C[c]; x=subprocess.run(["taskset","-c","6",f"./enc-{b}",f"raw/{k}.yuv","832","480",p,"25",par(c),str(f),str(n),"/dev/null"],capture_output=True,text=True).stdout.split(); T.setdefault((k,c,b),[]).append(float(x[3]))
B={k:min(T[k,"zero","base"]) for k in clips[::2]}
for c,b in S:
    r=[min(T[k,c,b])/B[k] for k in B]; print(f"{c}-{b}: {st.median(r):.2f}x  range {min(r):.2f} to {max(r):.2f}  {1000*st.mean(min(T[k,c,b]) for k in B)/81:.2f} ms a frame  repeat spread {100*st.median(max(T[k,c,b])/min(T[k,c,b])-1 for k in B):.0f}%")
