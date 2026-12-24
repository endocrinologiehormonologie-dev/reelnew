# Mixes voiceover + synthesized music bed + SFX cues into a 48 kHz master WAV.
import math, random, struct, subprocess, wave, os
F = "/home/user/.ffpkg/imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v9.0.2"
SR = 48000; TOTAL = 58.0; N = int(TOTAL * SR)
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

def load_vo(path, atempo=None):
    cmd = [F, "-loglevel", "error", "-i", path, "-ac", "1", "-ar", str(SR)]
    if atempo: cmd += ["-af", f"atempo={atempo}"]
    cmd += ["-f", "s16le", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    return [s / 32768.0 for s in struct.unpack("<%dh" % (len(raw) // 2), raw)]

# (file, start seconds, atempo) — start times adjusted from script to avoid overlaps
VO = [("audio/vo_01.wav", 0.0, None), ("audio/vo_02.wav", 4.5, None), ("audio/vo_03.wav", 7.0, None),
      ("audio/vo_04.wav", 14.2, None), ("audio/vo_05.wav", 20.7, None), ("audio/vo_06.wav", 27.0, 1.12),
      ("audio/vo_07.wav", 38.3, None), ("audio/vo_08.wav", 43.0, None), ("audio/vo_09.wav", 49.0, None),
      ("audio/vo_10.wav", 54.0, 1.07)]
voice = [0.0] * N
for path, start, tempo in VO:
    s = load_vo(path, tempo); o = int(start * SR)
    for k, v in enumerate(s):
        if o + k < N: voice[o + k] += v
    print(f"{path}: start {start:.2f}s, length {len(s)/SR:.2f}s, ends {start+len(s)/SR:.2f}s")

# Music bed: 60 BPM pulsing low drone, uplifting swell from 49s
music = [0.0] * N
for i in range(N):
    t = i / SR
    pulse = 0.7 + 0.3 * math.exp(-8 * (t % 1.0))
    m = 0.25 * math.sin(2*math.pi*55*t) * pulse + 0.12 * math.sin(2*math.pi*82.5*t)
    if t >= 49:
        f = min(1.0, (t - 49) / 3.0)
        m += f * (0.15 * math.sin(2*math.pi*220*t) + 0.10 * math.sin(2*math.pi*330*t))
    music[i] = m * min(1.0, t / 2.0) * (1.0 if t < 56 else (58 - t) / 2)

# SFX cues (synthesized placeholders)
rnd = random.Random(7)
def tone_env(length, f, decay):
    return [math.sin(2*math.pi*f*(k/SR)) * math.exp(-decay*(k/SR)) for k in range(int(length*SR))]
def noise_env(length, decay):
    return [(rnd.random()*2-1) * math.exp(-decay*(k/SR)) for k in range(int(length*SR))]
def whoosh(length):
    out = []; prev = 0.0
    for k in range(int(length*SR)):
        t = k/SR; x = rnd.random()*2-1; prev = prev*0.97 + x*0.03  # low-pass noise
        out.append(prev * 8 * math.sin(math.pi * min(t/length, 1.0)))
    return out
def sweep(length, f0, f1, amp):
    out = []; ph = 0.0
    for k in range(int(length*SR)):
        f = f0 + (f1-f0)*k/(length*SR); ph += 2*math.pi*f/SR
        out.append(amp*math.sin(ph) * math.sin(math.pi*k/(length*SR)))
    return out
SFX = [
 (0.00, noise_env(0.12, 60), 0.9),                 # bone crack
 (4.00, tone_env(0.6, 55, 9), 0.9),                # impact thud
 (4.00, whoosh(0.9), 0.5),                         # slow-mo whoosh
 (7.00, tone_env(0.12, 1000, 20), 0.5),            # monitor beep
 (13.00, tone_env(0.15, 880, 18), 0.4),            # heart-rate pulse
 (14.00, tone_env(0.15, 880, 18), 0.4),
 (20.00, noise_env(0.05, 120), 0.6),               # X-ray film flap
 (20.40, tone_env(0.04, 2200, 90), 0.5),           # marker click
 (27.00, sweep(1.0, 150, 260, 0.35), 1.0),         # surgical drill whir
 (30.00, tone_env(0.12, 1000, 20), 0.5),           # OR monitor beep
 (37.00, noise_env(0.04, 150), 0.6),               # crutch tap
 (43.00, tone_env(0.05, 1800, 120), 0.5),          # boot strap click
 (49.00, noise_env(0.06, 120), 0.5),               # footsteps
 (49.60, noise_env(0.06, 120), 0.5),
 (50.20, noise_env(0.06, 120), 0.5),
]
sfx = [0.0] * N
for start, s, gain in SFX:
    o = int(start*SR)
    for k, v in enumerate(s):
        if o+k < N: sfx[o+k] += gain*v

# Sidechain-style duck: music at 15% base, -6 dB (x0.5) while voice is active
win = int(0.05*SR); env = [0.0]*N
for i in range(0, N, win):
    seg = voice[i:i+win]; r = math.sqrt(sum(x*x for x in seg)/max(1,len(seg)))
    for k in range(i, min(N, i+win)): env[k] = r
mix = [0.0]*N
for i in range(N):
    duck = 0.5 if env[i] > 0.01 else 1.0
    mix[i] = voice[i] * 1.0 + music[i] * 0.15 * duck + sfx[i] * 0.6
peak = max(abs(x) for x in mix); g = 0.89/peak if peak > 0 else 1
out = "audio/master_audio.wav"
with wave.open(out, "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes(b"".join(struct.pack("<h", int(max(-1, min(1, x*g))*32767)) for x in mix))
print("wrote", out, f"{N/SR:.2f}s, peak gain {g:.2f}")
