# Rebuilds the reel: per-shot camera moves, shake/glow effects, transitions,
# on-screen headlines, and word-by-word captions timed to the voiceover.
import os, re, subprocess
F = "/home/user/.ffpkg/imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v9.0.2"
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
FM = "build/fonts/mont800.woff"   # Montserrat ExtraBold (titles)
FI = "build/fonts/inter700.woff"  # Inter Bold (captions/subtitles)
os.makedirs("build/text", exist_ok=True); os.makedirs("build/cap", exist_ok=True)
D = [4, 3, 6, 7, 7, 10, 6, 6, 5, 4]
TAIL = 8  # frames of overlap per transition (8/30 s)
FPS = 30

def txt(name, s):
    p = f"build/text/{name}.txt"
    open(p, "w").write(s); return p

def dt(font, file_or_text, size, color, y, x="(w-text_w)/2", extra="", alpha=None):
    src = f"textfile={file_or_text}" if file_or_text.endswith(".txt") else f"text='{file_or_text}'"
    a = f":alpha='{alpha}'" if alpha else ""
    return (f"drawtext=fontfile={font}:{src}:fontsize={size}:fontcolor={color}:"
            f"borderw=6:bordercolor=black:x={x}:y={y}{a}{extra}")

GLOW = ("split[a][b];[b]colorchannelmixer=rr=1.6:gg=0.5:bb=0.5,boxblur=30:1[g];"
        "[a][g]blend=all_expr='A*(1-0.35*(0.5+0.5*sin(2*PI*T*2)))+B*0.35*(0.5+0.5*sin(2*PI*T*2))'")
TGLOW = GLOW.replace("rr=1.6:gg=0.5:bb=0.5", "rr=0.5:gg=1.6:bb=1.3")

def motion(i, F_):
    """zoompan expressions: zoom, x, y for each shot (0-based index)."""
    c = "x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
    return {
        0: f"z='1+0.18*on/{F_}':{c}",
        1: f"z='1+0.40*pow(on/{F_},2)':{c}",
        2: f"z='1.2':x='iw/2-(iw/zoom/2)':y='(ih-ih/zoom)*on/{F_}'",
        3: f"z='1+0.10*on/{F_}':{c}",
        4: f"z='1+0.12*on/{F_}':{c}",
        5: f"z='1.1+0.12*on/{F_}':x='(iw-iw/zoom)*on/{F_}':y='ih/2-(ih/zoom/2)'",
        6: f"z='1+0.08*on/{F_}':x='iw/2-(iw/zoom/2)':y='(ih-ih/zoom)*0.3'",
        7: f"z='1.15':x='(iw-iw/zoom)*(1-on/{F_})':y='ih/2-(ih/zoom/2)'",
        8: f"z='1.2-0.2*on/{F_}':{c}",
        9: f"z='1+0.04*on/{F_}':{c}",
    }[i]

def clip(i):
    n = i + 1; d = D[i]; last = (i == 9)
    F_ = d * FPS + (0 if last else TAIL)
    zs = "1188x2112" if i == 0 else "1080x1920"  # shot 01 is oversized for shake crop
    chain = f"[0:v]scale=2160:3840,setsar=1,zoompan={motion(i,F_)}:d={F_}:s={zs}:fps=30"
    if i == 0:
        chain += ",crop=1080:1920:'(iw-ow)/2+12*sin(t*40)':'(ih-oh)/2+10*sin(t*55)'"
    if i == 1:
        chain += ",fade=t=in:st=0:d=0.15:color=white"
    if i == 3:
        chain += "," + GLOW
    if i == 9:
        chain += "," + TGLOW
    lab = "[v]"
    parts = []
    if i == 0:
        parts.append(dt(FM, txt("h01a", "HIS ANKLE BROKE"), 92, "white", 720))
        parts.append(dt(FM, txt("h01b", "IN 2 PLACES!"), 92, "0xFFC107", 830))
        parts.append("drawbox=x=200:y=930:w=680:h=12:color=0xFF4D4D:t=fill:enable='gte(t,0.5)'")
    elif i == 1:
        word = "BIMALL... FRACTURE"
        for k in range(1, len(word)+1):
            p = txt(f"b{k:02d}", word[:k])
            parts.append(dt(FM, p, 100, "white", 760, x="100", extra=f":enable='gte(t,{0.15+k*0.12:.2f})'"))
    elif i == 2:
        parts.append(dt(FM, txt("h03a", "BIMALLEOLAR"), 96, "white", 720))
        parts.append(dt(FM, txt("h03b", "FRACTURE"), 96, "0xFF4D4D", 830))
        parts.append(dt(FI, txt("s03", "Both sides broken"), 56, "0x00C2A8", 960))
    elif i == 3:
        parts.append(dt(FM, txt("h04a", "MEDIAL + LATERAL"), 84, "white", 720))
        parts.append(dt(FM, txt("h04b", "MALLEOLUS BROKEN"), 84, "0xFF4D4D", 830))
    elif i == 4:
        parts.append(dt(FM, txt("h05", "DIAGNOSIS: X-RAY"), 88, "white", 760))
        parts.append(dt(FI, txt("s05", "ORIF REQUIRED"), 60, "0xFFC107", 870))
    elif i == 5:
        parts.append(dt(FM, txt("h06", "TREATMENT: ORIF"), 88, "white", 760))
        parts.append(dt(FI, txt("s06", "Plates + Screws"), 56, "0x00C2A8", 870))
    elif i == 6:
        parts.append(dt(FM, txt("h07a", "6 WEEKS"), 120, "white", 740))
        parts.append(dt(FM, txt("h07b", "NO WEIGHT-BEARING"), 66, "0xFF4D4D", 880))
    elif i == 7:
        parts.append(dt(FM, txt("h08a", "BOOT, THEN"), 100, "white", 740))
        parts.append(dt(FM, txt("h08b", "PHYSICAL THERAPY"), 76, "0x00C2A8", 860))
    elif i == 8:
        parts.append(dt(FM, txt("h09", "HEALED IN 12 WEEKS"), 92, "0xFFC107", 760))
    elif i == 9:
        parts.append(dt(FI, txt("c10a", "FOLLOW"), 72, "0x00C2A8", 1000))
        parts.append(dt(FM, txt("c10b", "@MEDMINDDAILY"), 84, "white", "1100+140*(1-min(t/0.6\\,1))"))
        parts.append(dt(FI, txt("c10c", "New medical breakdown every day"), 40, "0xBBBBBB", 1230))
    if parts:
        chain += "," + ",".join(parts)
    return chain + lab

def run(args):
    subprocess.run([F, "-y", "-loglevel", "error"] + args, check=True)

# 1) clips
for i in range(10):
    n = f"{i+1:02d}"; d = D[i]
    frames = d * FPS + (0 if i == 9 else TAIL)
    fc = clip(i)
    run(["-loop", "1", "-i", f"images/shot_{n}.jpg", "-filter_complex", fc,
         "-map", "[v]", "-frames:v", str(frames), "-r", "30", "-c:v", "libx264",
         "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", f"clips/clip_{n}.mp4"])
    print("clip", n, "frames", frames)

# 2) transitions: xfade chain; boundary offsets = nominal shot starts
TR = ["fadewhite", "zoomin", "zoomin", "zoomin", "slideleft", "zoomin", "zoomin", "zoomin", "zoomin"]
args = []
for i in range(10):
    args += ["-i", f"clips/clip_{i+1:02d}.mp4"]
fc = []; prev = "[0:v]"; start = 0
for k in range(1, 10):
    start += D[k-1]
    lab = f"[t{k}]" if k < 9 else "[vx]"
    fc.append(f"{prev}[{k}:v]xfade=transition={TR[k-1]}:duration={TAIL/FPS:.6f}:offset={start}{lab}")
    prev = lab
open("build/xfade.txt", "w").write(";".join(fc))
run(args + ["-filter_complex", open("build/xfade.txt").read(), "-map", "[vx]", "-c:v", "libx264",
            "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "build/video_xfade.mp4"])
print("transitions done")

# 3) word-by-word captions, timed to voiceover slots (even split per line)
VO = [("We", 0)]  # placeholder to keep structure clear
LINES = [
 (0.0, 4.47, "One wrong move on the court... and his ankle breaks in TWO places."),
 (4.5, 2.23, "This is a bimalleolar fracture."),
 (7.0, 7.03, "Both sides of the ankle are broken. The medial malleolus on the inside, and the lateral malleolus on the outside."),
 (14.2, 6.39, "The joint becomes completely unstable. Swelling, bruising, and pain. You can't put weight on it."),
 (20.7, 5.43, "On X-ray, both fractures are clear. And this type almost always needs surgery."),
 (27.0, 11.11, "In the operating room, the surgeon realigns the bones and fixes them with plates and screws. This is called ORIF — open reduction and internal fixation — restoring the ankle perfectly."),
 (38.3, 3.51, "Six weeks of nothing — no weight-bearing, in a cast."),
 (43.0, 4.47, "Then a walking boot, then physical therapy to rebuild strength and motion."),
 (49.0, 3.51, "And by twelve weeks... he's walking. Healed."),
 (54.0, 3.87, "Follow MedMind Daily. A new medical breakdown every single day."),
]
KEY = {"two", "bimalleolar", "unstable", "orif", "surgery", "plates", "screws", "cast", "boot", "healed", "follow", "six", "twelve"}
caps = []; idx = 0
for start, dur, line in LINES:
    words = line.split(); n = len(words)
    for j, w in enumerate(words):
        a = start + dur * j / n; b = start + dur * (j+1) / n
        clean = re.sub(r"[^a-z]", "", w.lower())
        color = "0x00C2A8" if clean in KEY else "white"
        p = txt(f"cap_{idx:03d}", w)
        caps.append(f"drawtext=fontfile={FM}:textfile={p}:fontsize=100:fontcolor={color}:borderw=8:"
                    f"bordercolor=black:x=(w-text_w)/2:y=1380:enable='between(t,{a:.3f},{b:.3f})'")
        idx += 1
open("build/captions.txt", "w").write("[0:v]" + ",".join(caps) + "[v]")
run(["-i", "build/video_xfade.mp4", "-i", "audio/master_audio.wav", "-filter_complex", open("build/captions.txt").read(),
     "-map", "[v]", "-map", "1:a", "-t", "58", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
     "-pix_fmt", "yuv420p", "-r", "30", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart",
     "video/medmind_bimalleolar_final.mp4"])
print("captions:", idx, "words; final written")
