"""Turns the uncompressed clips into the AI model's shape: 832x480, 81 frames, about 16 fps by dropping frames. Start frames were fixed before looking at any result."""
import os, subprocess
# output name: source, start frame, keep every Nth frame
S = {c: (f, 0, 3) for c, f in dict(FourPeople="FourPeople_1280x720_60", KristenAndSara="KristenAndSara_1280x720_60", Johnny="Johnny_1280x720_60", vidyo1="vidyo1_720p_60fps", vidyo3="vidyo3_720p_60fps", vidyo4="vidyo4_720p_60fps", in_to_tree="in_to_tree_420_720p50", park_joy="park_joy_420_720p50", old_town_cross="old_town_cross_420_720p50", ducks="ducks_take_off_420_720p50").items()}
S |= {"sintel": ("sintel_trailer_2k_480p24", 100, 2)} | {f"bunny{i}": ("big_buck_bunny_720p24", i, 2) for i in (400, 1000, 1600)} | {f"elephants{i}": ("elephants_dream_720p24", i, 2) for i in (400, 1000, 1600)}
S |= {c: (c + "_1080p", 0, 2) for c in ("aspen", "red_kayak", "west_wind_easy", "touchdown_pass")}
os.makedirs("raw/std", exist_ok=True); os.makedirs("raw/ai", exist_ok=True)
for k, (f, a, n) in S.items():
    o = f"raw/std/{k}.yuv"
    if not os.path.exists(o): subprocess.run(["./ffmpeg", "-v", "error", "-y", "-i", f"clips/{f}.y4m", "-vf", f"select='gte(n,{a})*not(mod(n-{a},{n}))',scale=-2:480:flags=lanczos,crop=832:480,format=yuv420p", "-fps_mode", "passthrough", "-frames:v", "81", "-f", "rawvideo", o], check=True)
    assert os.path.getsize(o) == 832 * 480 * 3 // 2 * 81, k
print(len(S), "clips ready")
