"""End-to-end delay in Chrome. Sends each batch when it would leave the encoder, in real time, and records video callbacks or canvas submission times.
delay.py FOLDER OUT.json ROUNDS [MODES] [START_DELAY_MS]   (FOLDER has the streams and their logs; needs PyAV and Google Chrome). Frame times: the first batch exists at 0, each later batch exactly when the one before has been played."""
from pathlib import Path
import av, http.server, io, json, os, random, struct, subprocess, sys, tempfile, threading, time, urllib.parse
D, OUT, ROUNDS = sys.argv[1], sys.argv[2], int(sys.argv[3]); MODES = sys.argv[4].split(',') if len(sys.argv) > 4 else ['wc', 'mse']; SD = sys.argv[5] if len(sys.argv) > 5 else '100'; FPS, FIRST, N = 16, 9, 12
# Optional diagnostic only. Send the next batch 400 ms later, then keep
# subsequent batches on the shifted schedule. No EOS or flush during a hold.
HOLDS = {3, 8, 13, 18, 23} if os.getenv("HOLD_NEXT") == "1" else set()
def load(f):
    L = [l.split() for l in open(f"{D}/{f}.log")]; ms = [float(l[2]) for l in L if l[0] == "B"]; L = [l for l in L if l[0] != "B"]; d = open(f"{D}/{f}", "rb").read(); o = 32 if f.endswith("ivf") else 0; P = []
    for l in L:
        o += 12 if f.endswith("ivf") else 0; P.append((d[o:o + int(l[3])], int(l[1]), int(l[5]))); o += int(l[3])
    assert o == len(d); return P, ms
def fragments(f, P):
    """One MP4 fragment per frame; returns the header, all bytes, where each fragment starts, and the shift of the timeline in frames."""
    from fractions import Fraction
    m = f"{D}/{f}.mp4"; lag = max(i - p[1] for i, p in enumerate(P)); flags = "empty_moov+default_base_moof+frag_every_frame+skip_trailer"
    if f.endswith("ivf"): subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{D}/{f}", "-c", "copy", "-movflags", flags, m], check=True)
    else:
        src = av.open(f"{D}/{f}"); out = av.open(m, "w", format="mp4", options={"movflags": flags}); s = out.add_stream_from_template(src.streams.video[0])
        for i, (b, pts, _) in enumerate(P): k = av.Packet(b); k.stream = s; k.time_base = Fraction(1, 16); k.dts = i; k.pts = pts + lag; k.duration = 1; k.is_keyframe = i == 0; out.mux_one(k)
        out.close()
    v = open(m, "rb").read(); o = 0; cuts = []
    while o < len(v):
        n, t = struct.unpack(">I4s", v[o:o + 8])
        if t == b"moof": cuts.append(o)
        o += n
    assert len(cuts) == len(P), (len(cuts), len(P)); return v[:cuts[0]], v, cuts + [len(v)], lag
PAGE = """<!doctype html><video id=v muted style="width:832px"></video><canvas id=c width=832 height=480></canvas><script>
const q=new URLSearchParams(location.search), name=q.get('name'), mode=q.get('mode'), T0=performance.timeOrigin, now=()=>T0+performance.now(), shown={}, dec={}; let info=null, events=[];
async function read(on){const r=(await fetch('/stream?mode='+mode+'&name='+name)).body.getReader();let b=new Uint8Array(0);for(;;){const {done,value}=await r.read();if(done)break;const n=new Uint8Array(b.length+value.length);n.set(b);n.set(value,b.length);b=n;
 for(;;){if(b.length<8)break;const v=new DataView(b.buffer,b.byteOffset);const l=v.getUint32(0),p=v.getInt32(4);if(b.length<8+l)break;on(p,b.slice(8,8+l));b=b.slice(8+l);}}}
const send=async()=>{await fetch('/done',{method:'POST',body:JSON.stringify({name,mode,shown,dec,events,info})});document.title='done'};
""" + Path(__file__).with_name("pace.js").read_text() + """
async function wc(){const x=document.getElementById('c').getContext('2d');const player=presenter(+q.get("delay"),(i,f,t)=>{x.drawImage(f,0,0);shown[i]=T0+t;});const d=new VideoDecoder({output:f=>{const i=Math.round(f.timestamp*16/1e6);dec[i]=now();player.add(i,f);},error:e=>events.push('error '+e)});
 const cfg={codec:name.endsWith('ivf')?'av01.0.04M.08':'avc1.64001f',optimizeForLatency:true};info=JSON.stringify(await VideoDecoder.isConfigSupported(cfg));d.configure(cfg);
 const tick=t=>{player.tick(t);requestAnimationFrame(tick)};requestAnimationFrame(tick);let k=0;
 await read((p,b)=>{d.decode(new EncodedVideoChunk({type:k++?'delta':'key',timestamp:Math.round(p*1e6/16),data:b}))});await d.flush();d.close();
 const deadline=now()+3000;
 while(player.pending() && now()<deadline) await new Promise(r=>setTimeout(r,20));
 if(player.pending()) events.push("fatal presentation timeout");
 send();}
async function mse(){const v=document.getElementById('v'),m=new MediaSource(),lag=+q.get('lag'),D=+q.get('delay');v.src=URL.createObjectURL(m);await new Promise(r=>m.onsourceopen=r);
 const s=m.addSourceBuffer('video/mp4; codecs="'+(name.endsWith('ivf')?'av01.0.04M.08':'avc1.64001f')+'"');let Q=[];const go=()=>{if(!s.updating&&Q.length)s.appendBuffer(Q.shift())};s.onupdateend=go;let started=0;
 for(const e of ['waiting','playing','stalled','error'])v.addEventListener(e,()=>events.push([e,now(),v.currentTime]));
 const cb=(t,x)=>{shown[Math.round(x.mediaTime*16)-lag]=T0+x.expectedDisplayTime;v.requestVideoFrameCallback(cb)};v.requestVideoFrameCallback(cb);
 await read((p,b)=>{Q.push(b);go();if(p>=0&&!started){started=1;setTimeout(()=>{v.currentTime=lag/16+.001;v.play()},D)}});await new Promise(r=>setTimeout(r,900));info=v.getVideoPlaybackQuality().droppedVideoFrames;send();}
(mode=='wc'?wc:mse)().catch(e=>{events.push('fatal '+e);send()});</script>"""
S = {}; RES = []; DONE = threading.Event(); BATCH = {}
class H(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def log_message(self, *a): pass
    def out(self, b, t="text/html"): self.send_response(200); self.send_header("Content-Type", t); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_POST(self): d = json.loads(self.rfile.read(int(self.headers["Content-Length"]))); d["arrive"] = BATCH.get("t"); d["held"] = BATCH.get("held", {}); RES.append(d); self.out(b"ok"); DONE.set()
    def do_GET(self):
        u = urllib.parse.urlparse(self.path); q = dict(urllib.parse.parse_qsl(u.query))
        if u.path != "/stream": return self.out(PAGE.encode())
        P, ms, (head, data, cuts, lag) = S[q["name"]]; self.send_response(200); self.send_header("Content-Type", "application/octet-stream"); self.send_header("Transfer-Encoding", "chunked"); self.end_headers()
        def put(p, b): x = struct.pack(">Ii", len(b), p) + b; self.wfile.write(b"%x\r\n" % len(x) + x + b"\r\n"); self.wfile.flush()
        if q["mode"] == "mse": put(-1, head)
        t0 = time.time() + 0.3; sent = 0; T = []
        held = {}
        BATCH["held"] = held
        for k, m in enumerate(ms):
            if k in HOLDS:
                t0 += 0.4
            exist = t0 + (0 if k == 0 else (FIRST + N * (k - 1)) / FPS); T.append(exist * 1000); time.sleep(max(0, exist + m / 1000 - time.time())); BATCH["t"] = T
            if k in HOLDS:
                held[str(k)] = time.time() * 1000
            while sent < len(P) and P[sent][2] <= FIRST + N * k: put(P[sent][1], P[sent][0] if q["mode"] == "wc" else data[cuts[sent]:cuts[sent + 1]]); sent += 1
        self.wfile.write(b"0\r\n\r\n"); self.wfile.flush()
names = ["plain.ivf", "three.ivf", "one.ivf", "plain.264", "b.264"]
for f in names: P, ms = load(f); S[f] = (P, ms, fragments(f, P))
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start(); port = srv.server_address[1]
J = [(n, m) for _ in range(ROUNDS) for n in names for m in MODES]; random.Random(1).shuffle(J)
for n, m in J:
    DONE.clear(); profile = tempfile.TemporaryDirectory(prefix="delay-chrome-", ignore_cleanup_errors=True); prof = profile.name; u = f"http://127.0.0.1:{port}/?name={n}&mode={m}&lag={S[n][2][3]}&delay={SD}"
    p = subprocess.Popen(["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "--headless=new", f"--user-data-dir={prof}", "--no-first-run", "--no-default-browser-check", "--autoplay-policy=no-user-gesture-required", "--window-size=900,1100", u], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        if not DONE.wait(60):
            raise TimeoutError(f"{n} {m} did not finish")
        print(n, m, "ok", len(RES[-1]["shown"]), RES[-1]["events"][:3], RES[-1]["info"], flush=True)
    finally:
        p.terminate()
        p.wait()
        profile.cleanup()
json.dump(RES, open(OUT, "w"))
