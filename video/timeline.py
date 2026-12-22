"""Single frame clock for the edit, narration and subtitles."""
from dataclasses import dataclass
import math
import os
from pathlib import Path
import wave

ROOT = Path(__file__).resolve().parents[1]
WORK = Path(os.environ["WORK"]).resolve()
WORK.mkdir(exist_ok=True, parents=True)
CUES = [line.split("|") for line in (ROOT / "video/script.txt").read_text().splitlines() if line]
FPS = 30
RATE = 24000


@dataclass
class Cue:
    start: int
    stop: int
    scene: str
    caption: str
    speech: bytes


def timeline():
    cues = []
    start = 0
    for i, (scene, caption, _) in enumerate(CUES):
        with wave.open(str(WORK / f"{i:02d}.wav")) as f:
            assert (f.getnchannels(), f.getsampwidth(), f.getframerate()) == (1, 2, RATE)
            data = f.readframes(f.getnframes())
        hold = 13 if i + 1 == len(CUES) or CUES[i + 1][0] != scene else 8
        frames = max(60, math.ceil(len(data) * FPS / (2 * RATE)) + hold)
        if scene == "end":
            frames = max(frames, 150)
        cues.append(Cue(start, start + frames, scene, caption, data))
        start += frames
    return cues


def stamp(frame):
    s, ms = divmod(round(frame * 1000 / FPS), 1000)
    return f"00:{s // 60:02d}:{s % 60:02d},{ms:03d}"


def export(cues):
    with wave.open(str(WORK / "voice.wav"), "wb") as f, (WORK / "Chimaera.srt").open("w") as subs:
        f.setparams((1, 2, RATE, 0, "NONE", "none"))
        for i, cue in enumerate(cues, 1):
            block = bytes(2 * RATE * 3 // FPS) + cue.speech
            f.writeframes(block.ljust(2 * RATE * (cue.stop - cue.start) // FPS, b"\0"))
            lines = cue.caption.replace("/", "\n")
            assert len(lines.splitlines()) <= 2 and all(len(s) <= 42 for s in lines.splitlines())
            print(i, f"{stamp(cue.start)} --> {stamp(cue.stop)}", lines, "", sep="\n", file=subs)
            print(i, cue.scene, cue.start, cue.stop, round(cue.stop / FPS, 2), cue.caption)


if __name__ == "__main__":
    export(timeline())
