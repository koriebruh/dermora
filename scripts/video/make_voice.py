"""Voice-over for the Remotion edit: edge-tts (id-ID-GadisNeural), one file per line, with word timings.

    python3 scripts/video/make_voice.py   -> video/remotion/public/voice/<key>.wav + manifest.json (gitignored)

Reads video/remotion/src/narration.json. Each line is synthesized on its own (better prosody), then
cleaned with ffmpeg: high-pass, de-esser, gentle compression, light warmth EQ, a barely-audible
small-room echo, and a two-pass loudnorm to -16 LUFS. Cached by a hash of voice/rate/pitch/text.
Only the narration text is sent to the TTS service; it must never contain personal data.
"""
import asyncio
import hashlib
import json
import subprocess
from pathlib import Path

import edge_tts

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "video/remotion/src/narration.json"
OUT = ROOT / "video/remotion/public/voice"
CHAIN = (
    "highpass=f=70,deesser=i=0.35,"
    "acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120:makeup=2,"
    "equalizer=f=220:t=q:w=1:g=1.5,equalizer=f=7000:t=q:w=1.5:g=-1,"
    "aecho=0.8:0.6:22:0.05"
)


def key(voice, line):
    raw = "|".join([voice, line.get("rate", "-3%"), line.get("pitch", "+0Hz"), line["say"]])
    return hashlib.sha1(raw.encode()).hexdigest()[:12]


def ff(*args, capture=False):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-y", *args], capture_output=True, text=True, check=True)
    return r.stderr if capture else None


def master(mp3: Path, wav: Path):
    pre = wav.with_suffix(".pre.wav")
    ff("-i", str(mp3), "-af", CHAIN, "-ar", "48000", "-ac", "2", str(pre))
    log = ff("-i", str(pre), "-af", "loudnorm=I=-16:TP=-2:LRA=7:print_format=json", "-f", "null", "-", capture=True)
    m = json.loads(log[log.rindex("{"): log.rindex("}") + 1])
    ln = (f"loudnorm=I=-16:TP=-2:LRA=7:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
          f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    ff("-i", str(pre), "-af", ln, "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(wav))
    pre.unlink()


def duration(p: Path) -> float:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)], capture_output=True, text=True, check=True)
    return float(r.stdout.strip())


async def synth(voice, line, k, manifest, sem):
    wav = OUT / f"{k}.wav"
    if k in manifest and wav.exists():
        return
    async with sem:
        c = edge_tts.Communicate(line["say"], voice, rate=line.get("rate", "-3%"), pitch=line.get("pitch", "+0Hz"), boundary="WordBoundary")
        audio, words = b"", []
        async for ch in c.stream():
            if ch["type"] == "audio":
                audio += ch["data"]
            elif ch["type"] == "WordBoundary":
                t0 = ch["offset"] / 1e7
                words.append([round(t0, 3), round(t0 + ch["duration"] / 1e7, 3), ch["text"]])
    mp3 = OUT / f"{k}.mp3"
    mp3.write_bytes(audio)
    await asyncio.to_thread(master, mp3, wav)
    mp3.unlink()
    manifest[k] = {"dur": round(duration(wav), 3), "words": words}
    print("ok", k, manifest[k]["dur"], line["say"][:50])


async def main():
    OUT.mkdir(parents=True, exist_ok=True)
    data = json.loads(SRC.read_text())
    voice = data["voice"]
    mf = OUT / "manifest.json"
    manifest = json.loads(mf.read_text()) if mf.exists() else {}
    sem = asyncio.Semaphore(4)
    jobs = [synth(voice, line, key(voice, line), manifest, sem) for lines in data["scenes"].values() for line in lines]
    await asyncio.gather(*jobs)
    keys = {key(voice, line) for lines in data["scenes"].values() for line in lines}
    manifest = {k: v for k, v in manifest.items() if k in keys}
    mf.write_text(json.dumps(manifest, ensure_ascii=False, indent=1))
    # per-scene view for Remotion: file + duration + word timings, in narration order
    scenes = {sid: [{"file": f"voice/{key(voice, ln)}.wav", **manifest[key(voice, ln)]} for ln in lines] for sid, lines in data["scenes"].items()}
    (OUT / "scenes.json").write_text(json.dumps(scenes, ensure_ascii=False))
    for old in OUT.glob("*.wav"):
        if old.stem not in keys:
            old.unlink()
    print("lines:", len(manifest), "speech seconds:", round(sum(v["dur"] for v in manifest.values()), 1))


if __name__ == "__main__":
    asyncio.run(main())
