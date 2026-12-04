"""Edit real browser captures into the 180-second, captioned submission film.

Requires ffmpeg, ffprobe, and Pillow. Run from any directory after capturing the
clips in output/playwright/demo-3min. No application files or evidence are changed.
"""
import hashlib
import json
import re
import subprocess
import textwrap
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "output/playwright/demo-3min"
DEST = ROOT / "submission/demo"
CHAPTERS = json.loads(Path(__file__).with_name("narration.json").read_text())
FONT = "/System/Library/Fonts/Avenir Next.ttc"
BOLD = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
FINAL = DEST / "coding-task-factory-demo-3min.mp4"
CYAN = (88, 223, 242)
WHITE = (232, 243, 250)
MUTED = (147, 172, 194)

def run(args):
    subprocess.run([str(a) for a in args], check=True)

def ff(*args):
    run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *args])

def duration(path):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)]))

def font(size, bold=False):
    return ImageFont.truetype(BOLD if bold else FONT, size)

def stamp(t, sep=","):
    ms = round(t * 1000)
    return f"{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02}{sep}{ms%1000:03}"

def audio_and_captions():
    cues, wavs = [], []
    offset = 0
    for c in CHAPTERS:
        src = OUT / (c["id"] + ".mp3")
        # Match each chapter at a calm pace, leaving a short clean pause at
        # either end. atempo preserves the narrator's pitch.
        factor = duration(src) / (c["duration"] - 1.4)
        wav = OUT / (c["id"] + ".wav")
        ff("-i", src, "-af", f"aresample=48000,asetpts=PTS-STARTPTS,atempo={factor:.8f},asetpts=PTS-STARTPTS,adelay=700:all=1,apad,atrim=end_sample={c['duration']*48000},asetpts=PTS-STARTPTS", "-ar", "48000", "-ac", "2", wav)
        assert abs(duration(wav) - c["duration"]) < .001
        wavs.append(wav)
        words = json.loads((OUT / (c["id"] + ".words.json")).read_text())
        tokens = c["text"].split()
        assert len(tokens) == len(words)
        for token, word in zip(tokens, words):
            assert re.sub(r"\W", "", token).lower() == re.sub(r"\W", "", word["text"]).lower()
            word["text"] = token  # Restore punctuation stripped by WordBoundary.
        group = []
        for i, w in enumerate(words):
            group.append(w)
            joined = " ".join(x["text"] for x in group)
            last = i == len(words) - 1
            next_len = len(joined) + (len(words[i+1]["text"]) + 1 if not last else 0)
            if last or len(group) >= 12 or next_len > 86 or (len(group) >= 3 and w["text"].endswith((".", "?", "!"))) or (len(group) >= 7 and w["text"].endswith(",")):
                start = offset + .7 + group[0]["offset"] / 1e7 / factor
                end = offset + .7 + (w["offset"] + w["duration"]) / 1e7 / factor + .12
                cues.append({"start": start, "end": min(end, offset+c["duration"]-.15), "text": joined})
                group = []
        offset += c["duration"]
        c["voice_speed_factor"] = factor
    assert offset == 180
    for current, following in zip(cues, cues[1:]):
        current["end"] = min(current["end"], following["start"] - .02)
    concat = OUT / "audio.ffconcat"
    concat.write_text("ffconcat version 1.0\n" + "".join(f"file '{p.name}'\n" for p in wavs))
    raw = OUT / "narration.wav"
    ff("-f", "concat", "-safe", "0", "-i", concat, "-c", "copy", raw)
    measure = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(raw), "-af", "loudnorm=I=-16:TP=-1.5:LRA=7:print_format=json", "-f", "null", "-"], capture_output=True, text=True, check=True)
    stats, _ = json.JSONDecoder().raw_decode(measure.stderr[measure.stderr.rfind("{"):])
    filt = ("loudnorm=I=-16:TP=-1.5:LRA=7:linear=true:"
            f"measured_I={stats['input_i']}:measured_TP={stats['input_tp']}:"
            f"measured_LRA={stats['input_lra']}:measured_thresh={stats['input_thresh']}:offset={stats['target_offset']}")
    ff("-i", raw, "-af", filt, "-ar", "48000", "-c:a", "pcm_s24le", OUT / "mastered.wav")
    srt = "\n\n".join(f"{i}\n{stamp(c['start'])} --> {stamp(c['end'])}\n" + "\n".join(textwrap.wrap(c['text'], 52)) for i, c in enumerate(cues, 1)) + "\n"
    (DEST / "coding-task-factory-demo-3min.en.srt").write_text(srt)
    (OUT / "caption-cues.json").write_text(json.dumps(cues, indent=2)+"\n")
    return cues, stats

def endcard():
    im = Image.new("RGB", (1920, 900), (5, 13, 23))
    d = ImageDraw.Draw(im)
    for y in range(900):
        d.line((0,y,1920,y), fill=(5,13+int(y/150),23+int(y/65)))
    for x in range(0,1920,64):
        d.line((x,0,x,900),fill=(12,29,42))
    for y in range(0,900,64):
        d.line((0,y,1920,y),fill=(12,29,42))
    d.rounded_rectangle((112,126,1808,774),radius=28,fill=(7,20,33),outline=(31,74,91),width=2)
    d.rectangle((164,184,172,610),fill=CYAN)
    d.text((208,191),"PIXELTRENDANALYTICS  /  CODING TASK FACTORY", font=font(22,True), fill=CYAN)
    d.text((202,255),"Real repository in.",font=font(78,True), fill=WHITE)
    d.text((202,350),"Verified tasks out.",font=font(78,True),fill=WHITE)
    d.text((208,479),"6 tasks   /   12 Harbor trials   /   21 fault variants caught", font=font(30),fill=MUTED)
    d.text((208,562),"mk-tdev.github.io/coding-task-factory",font=font(40,True),fill=CYAN)
    d.text((208,673),"Team leader: Muthukumar Arunachalam",font=font(24),fill=MUTED)
    im.save(OUT / "endcard.png")
    # Editorial graphic, derived from the stored study rather than simulated UI.
    summary = json.loads((ROOT / "submission/release/evidence/summary.json").read_text())
    initial = json.loads((ROOT / "submission/release/evidence/agent-study/codex-initial/study.json").read_text())
    assert '"reward": 0.9' in json.dumps(initial)
    im = Image.new("RGB", (1920,900),(5,13,23))
    d = ImageDraw.Draw(im)
    d.text((100,68),"REAL AGENT STUDY  /  CODEX gpt-5.6-sol",font=font(22,True),fill=CYAN)
    solved=summary["agent_study"]["solved"]
    trials=summary["agent_study"]["trials"]
    d.text((91,124),f"{solved}/{trials}",font=font(155,True),fill=WHITE)
    d.text((103,312),"Final trials solved",font=font(34),fill=MUTED)
    d.text((103,365),"6 tasks · 3 trials per task",font=font(25),fill=MUTED)
    d.rounded_rectangle((772,135,1810,464),radius=20,fill=(10,29,43),outline=(31,74,91),width=2)
    d.text((817,171),"PARTIAL CREDIT EXPOSED AN UNCLEAR BRIEF",font=font(22,True),fill=(255,188,92))
    d.text((814,221),"0.9",font=font(77,True),fill=(255,188,92))
    d.text((1014,246),"earlier help-table trial",font=font(28),fill=WHITE)
    d.text((816,344),"Instruction clarified → 3/3 follow-up solves",font=font(31,True),fill=CYAN)
    d.rounded_rectangle((100,540,1810,746),radius=20,fill=(10,29,43))
    d.text((140,576),"MEASURED SOLVABILITY",font=font(25,True),fill=CYAN)
    d.text((140,628),"The same model family generated and solved the tasks.",font=font(33),fill=WHITE)
    d.text((140,682),"Independent difficulty has not been established.",font=font(27),fill=MUTED)
    d.text((100,801),"Source: release evidence · codex-initial/study.json · codex-followup/study.md · summary.json",font=font(20),fill=MUTED)
    im.save(OUT / "agent-study-card.png")
    im = Image.new("RGB",(1920,900),(5,13,23))
    d = ImageDraw.Draw(im)
    d.text((96,62),"STANDARD HARBOR 0.25 PACKAGE",font=font(25,True),fill=CYAN)
    d.text((94,112),"A task you can inspect and run.",font=font(49,True),fill=WHITE)
    d.rounded_rectangle((96,224,954,775),radius=20,fill=(10,29,43),outline=(31,74,91),width=2)
    d.text((132,257),"click-helpformatter-write-table/",font=font(28,True),fill=CYAN)
    package=ROOT/"submission/release/tasks/click-helpformatter-write-table"
    files=["instruction.md","task.toml","environment/Dockerfile","tests/test.sh","tests/feature_checks.py","solution/solve.sh","solution/reference.patch"]
    for n, name in enumerate(files):
        assert (package/name).is_file()
        d.text((151,322+n*55),name,font=font(28),fill=WHITE)
    d.text((1040,230),"12 / 12",font=font(80,True),fill=CYAN)
    d.text((1046,328),"Harbor trials as expected",font=font(29),fill=WHITE)
    d.text((1046,375),"nop 0.0  /  oracle 1.0",font=font(26),fill=MUTED)
    d.text((1040,454),"21 / 21",font=font(80,True),fill=CYAN)
    d.text((1046,552),"Fault variants caught",font=font(29),fill=WHITE)
    d.text((1046,610),"114 isolated observations",font=font(29),fill=MUTED)
    d.text((96,823),"Source: submission/release/tasks/ · submission/release/evidence/summary.json",font=font(21),fill=MUTED)
    im.save(OUT / "package-proof-card.png")

def edit_base():
    edit = json.loads(Path(__file__).with_name("edit.json").read_text())
    cuts = []
    endcard()
    for i, cut in enumerate(edit):
        src = OUT / cut["file"]
        output = OUT / f"cut-{i:02}.mp4"
        if not output.exists():
            input_args = ["-loop", "1", "-framerate", "30"] if src.suffix == ".png" else ["-ss", str(cut.get("start", 0))]
            # Preserve the full 1920x900 viewport. The older opening capture is
            # 1080 high and is center-cropped only in cinema mode.
            filt = ("scale=1920:-2,crop=1920:900,setsar=1,fps=30,"
                    f"tpad=stop_mode=clone:stop_duration={cut['duration']},trim=duration={cut['duration']},setpts=PTS-STARTPTS,"
                    f"fade=t=in:st=0:d=0.18,fade=t=out:st={cut['duration']-.18}:d=0.18")
            ff(*input_args, "-i", src, "-t", str(cut["duration"]), "-an", "-vf", filt, "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p", output)
        cuts.append(output)
        print("Edited", cut["file"], flush=True)
    assert sum(c["duration"] for c in edit) == 180
    concat = OUT / "picture.ffconcat"
    concat.write_text("ffconcat version 1.0\n" + "".join(f"file '{p.name}'\n" for p in cuts))
    ff("-f", "concat", "-safe", "0", "-i", concat, "-c", "copy", OUT / "picture.mp4")
    return edit

def overlays(cues):
    chapter_times, t = [], 0
    for i,c in enumerate(CHAPTERS):
        chapter_times.append((t,t+c["duration"],i,c))
        t += c["duration"]
    boundaries = sorted({0.,180.,*[v for c in cues for v in (c["start"],c["end"])],*[a for a,b,i,c in chapter_times]})
    listing = ["ffconcat version 1.0"]
    for n,(a,b) in enumerate(zip(boundaries,boundaries[1:])):
        mid = (a+b)/2
        _,_,idx,c = next(x for x in chapter_times if x[0] <= mid < x[1])
        cue = next((q for q in cues if q["start"] <= mid < q["end"]), None)
        im = Image.new("RGBA",(1920,1080),(0,0,0,0))
        d = ImageDraw.Draw(im)
        d.rectangle((0,0,1920,89),fill=(5,13,23,255))
        d.line((48,88,1872,88),fill=(31,66,85,255),width=1)
        accent = (255,188,92) if idx==3 else CYAN
        d.rounded_rectangle((48,20,101,70),radius=8,fill=(*accent,255))
        d.text((74,44),f"{idx+1:02}",font=font(22,True),fill=(5,13,23),anchor="mm")
        d.text((120,11),c["label"],font=font(15,True),fill=(*accent,255))
        d.text((117,34),c["title"],font=font(32,True),fill=(*WHITE,255))
        d.text((1872,22),"PIXELTRENDANALYTICS",font=font(18,True),fill=(*WHITE,255),anchor="ra")
        d.text((1872,51),"CODING TASK FACTORY  /  03:00 DEMO",font=font(15),fill=(*MUTED,255),anchor="ra")
        d.rectangle((0,990,1920,1080),fill=(5,13,23,255))
        d.line((48,990,1872,990),fill=(31,66,85,255),width=1)
        if cue:
            lines = textwrap.wrap(cue["text"], 80)
            # The longest line is under 1500 px; use two lines only when needed.
            if len(lines)==1 and d.textlength(lines[0],font=font(29))>1680:
                lines=textwrap.wrap(cue["text"],52)
            y = 1020 if len(lines)==1 else 1001
            for line in lines:
                d.text((960,y),line,font=font(29),fill=(*WHITE,255),anchor="ma")
                y += 35
        d.rectangle((48,1076,1872,1078),fill=(21,40,55,255))
        d.rectangle((48,1076,48+1824*mid/180,1078),fill=(*accent,255))
        path=OUT/f"overlay-{n:03}.png"
        im.save(path)
        listing += [f"file '{path.name}'", "option framerate 30", f"duration {b-a:.6f}"]
    listing += [f"file '{path.name}'", "option framerate 30"]
    (OUT/"overlays.ffconcat").write_text("\n".join(listing)+"\n")

def main():
    cues, stats = audio_and_captions()
    edit = edit_base()
    overlays(cues)
    srt=DEST/"coding-task-factory-demo-3min.en.srt"
    ff("-i",OUT/"picture.mp4","-f","concat","-safe","0","-i",OUT/"overlays.ffconcat","-i",OUT/"mastered.wav",
       "-filter_complex","[0:v]pad=1920:1080:0:90:color=0x050d17[base];[base][1:v]overlay=0:0:format=auto[v]",
       "-map","[v]","-map","2:a","-t","180","-r","30","-c:v","libx264","-preset","fast","-crf","17","-pix_fmt","yuv420p",
       "-c:a","aac","-b:a","192k","-ar","48000",
       "-metadata","title=Coding Task Factory | Three-minute demo","-metadata","artist=PixelTrendAnalytics",
       "-metadata","comment=Actual public app captures; recorded campaign replay with compressed timing. Generic synthesized narration. Evidence: submission/release/evidence/summary.json.",
       "-movflags","+faststart",FINAL)
    sources={"duration_seconds":180,"resolution":"1920x1080","fps":30,"recorded_date":"2026-12-03","voice":"en-US-AndrewNeural (generic synthesized narration)",
      "editing":"Actual browser footage; compressed recorded replay, no new campaign claimed. Cuts and short fades. Captions burned in; SRT supplied separately. Voice normalized to -16 LUFS, -1.5 dBTP target.",
      "git_commit":subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip(),"chapters":CHAPTERS,"edit":edit,"audio_input_measurement":stats,
      "evidence":{"file":"submission/release/evidence/summary.json","sha256":hashlib.sha256((ROOT/"submission/release/evidence/summary.json").read_bytes()).hexdigest()},
      "sources":[{"file":c["file"],"sha256":hashlib.sha256((OUT/c["file"]).read_bytes()).hexdigest()} for c in edit],
      "video_sha256":hashlib.sha256(FINAL.read_bytes()).hexdigest()}
    (DEST/"coding-task-factory-demo-3min.sources.json").write_text(json.dumps(sources,indent=2)+"\n")
    print(FINAL,flush=True)

if __name__=="__main__":
    main()
