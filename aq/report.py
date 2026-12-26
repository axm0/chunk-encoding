"""Batches and zero delay with adaptive quantization (AQ) on or off, and NVENC with the same choice. See NOTE.md: found after the results, CPU time not matched."""
import sys, pathlib, statistics as st
sys.path.insert(0, str(pathlib.Path(__file__).parents[1])); from match.report import Results, load, BUFS; from measure import KINDS, interval; from rules import CONFIRM, short
ROOT = pathlib.Path(__file__).parents[1]; T, OFF = "trellis=1", ":aq-mode=0"
ON, NO, OPP = ("batch12", "all", T), ("batch12", "all", T + OFF), ("zero", "resume", "subme=3:ref=2:" + T + OFF)
def add(R, path):
    for r in load(ROOT / path): R.q.setdefault((r["clip"], r["buf"], *((r["setup"], r["build"], r["extra"]) if "setup" in r else ("nvenc", r["mode"], ""))), []).append(r)
    return R
def unused(): return add(Results(**CONFIRM), "aq/aq-confirm.jsonl")
def main(): return add(add(add(Results(), "aq/aq-main.jsonl"), "aq/aq-nvenc.jsonl"), "nvenc/nvenc.jsonl")
def line(R, k, buf, ref, new): return f"VMAF {short(R.savings(k, buf, ref, new, 'vmaf')):20} SSIM {short(R.savings(k, buf, ref, new, 'ssim')):20} worst frames {R.mean(k, buf, ref, 'worst5'):.2f} -> {R.mean(k, buf, new, 'worst5'):.2f}"
def hardest(R, k, buf, new, modes): return min((("nvenc", m, "") for m in modes), key=lambda v: st.median(R.savings(k, buf, v, new, "vmaf")))
MODES = {"on": ("ll-p4", "ll-p7", "ll-p4-2pass", "ll-p7-2pass"), "off": ("ll-p7-aq0", "ll-p7-2pass-aq0")}
if __name__ == "__main__":
    U, M = unused(), main()
    print("Unused clips. Bits saved, %: median over sources [95%]")
    for k in ("ai", "clean"):
        for buf in BUFS:
            z = ("zero", "resume"); planned = (*z, U.compare(k, buf, ON)["base"]); print(f"\n{KINDS[k]}, {'no cap' if buf is None else f'{buf} s buffer'}")
            for name, a, b in (("AQ on, on both sides (planned test)", planned, ON), ("AQ off, on both sides", OPP, NO), ("batches on, opponent off", OPP, ON), ("only turning AQ off, zero delay", (*z, T), (*z, T + OFF)), ("only turning AQ off, batches", ON, NO)): print(f"  {name:36} {line(U, k, buf, a, b)}")
    print("\nMain-test clips against the NVENC mode that is hardest to beat at equal VMAF")
    for k in ("ai", "clean"):
        for buf in BUFS[1:]:
            for n, new, m in (("on, on both sides", ON, MODES["on"]), ("off, on both sides", NO, MODES["off"]), ("batches on, NVENC off", ON, MODES["off"])): v = hardest(M, k, buf, new, m); print(f"  {KINDS[k]:12} {buf:4} s  AQ {n:22} {v[1][3:]:13} {line(M, k, buf, v, new)}")
    print("\nMain test, planned opponent: clean clips with the four NTIA clips put back in (17 sources)")
    for buf in BUFS:
        o = ("zero", "resume", M.compare("clean", buf, ON)["base"]); both = {q: M.savings("clean", buf, o, ON, q) + M.savings("ntia", buf, o, ON, q) for q in ("vmaf", "ssim")}
        print(f"  {'no cap' if buf is None else f'{buf} s':7} VMAF {short(both['vmaf'])}  SSIM {short(both['ssim'])}")
