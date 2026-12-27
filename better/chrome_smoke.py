"""Run the exact delay.py WebCodecs page on three synthetic AV1 batches."""
import ast
import http.server
import json
import struct
import subprocess
import tempfile
import threading
import time
from pathlib import Path

root = Path(__file__).resolve().parent
chrome = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
page = next(n.value for n in ast.parse((root / "delay.py").read_text()).body
            if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "PAGE")
html = page.left.left.value + (root / "pace.js").read_text() + page.right.value
result = {}
done = threading.Event()


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        streaming = self.path.startswith("/stream?")
        self.send_response(200)
        self.send_header("Content-Type", "application/octet-stream" if streaming else "text/html")
        self.end_headers()
        if not streaming:
            self.wfile.write(html.encode())
            return
        origin = time.monotonic()
        for i, frame in enumerate(frames):
            if i in (9, 21):
                time.sleep(max(0, origin + i/16 - time.monotonic()))
            self.wfile.write(struct.pack(">Ii",len(frame),i) + frame)

    def do_POST(self):
        result.update(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
        self.send_response(200)
        self.end_headers()
        done.set()


with tempfile.TemporaryDirectory() as temp:
    video = Path(temp) / "test.ivf"
    subprocess.run(["ffmpeg","-loglevel","error","-f","lavfi","-i","testsrc2=s=320x192:r=16",
                    "-frames:v","33","-c:v","libsvtav1","-preset","12","-svtav1-params",
                    "lp=2:pred-struct=1",str(video)],check=True)
    frames = []
    with open(video,"rb") as f:
        f.read(32)
        while h := f.read(12):
            frames.append(f.read(int.from_bytes(h[:4],"little")))
    assert len(frames)==33
    with http.server.ThreadingHTTPServer(("127.0.0.1",0),Handler) as server:
        threading.Thread(target=server.serve_forever,daemon=True).start()
        url=f"http://127.0.0.1:{server.server_port}/?name=test.ivf&mode=wc&delay=100"
        p=subprocess.Popen([chrome,"--headless=new","--no-first-run","--no-default-browser-check",
                            f"--user-data-dir={temp}/profile",url],stderr=subprocess.DEVNULL)
        try:
            assert done.wait(12), "Chrome timed out"
        finally:
            p.terminate()
            p.wait(timeout=10)
            server.shutdown()
    assert not result["events"], result["events"]
    shown = result["shown"]
    times = [shown[str(i)] for i in range(33)]
    assert len(set(times)) == 33 and times == sorted(times)
    assert 1950 <= times[-1]-times[0] <= 2200
    print("33 distinct Chrome canvas submissions, span ms",times[-1]-times[0])
