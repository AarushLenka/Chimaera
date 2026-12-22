"""Render the evidence and mix the local narration at 30 fps."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys

from art import Canvas, H, W
import evidence
from scenes import DARK, SCENES, thumbnail
from timeline import FPS, WORK, export, timeline


def encoder(dest):
    if sys.byteorder != "little":
        raise RuntimeError("Use a little-endian machine for Cairo BGR0 frames")
    cmd = [os.environ.get("FFMPEG", "ffmpeg"), "-hide_banner", "-loglevel", "warning",
           "-y", "-f", "rawvideo", "-pixel_format", "bgr0", "-video_size", f"{W}x{H}",
           "-framerate", str(FPS), "-i", "-", "-i", str(WORK / "voice.wav"),
           "-c:v", "libx264", "-threads", "6", "-crf", "16", "-preset", "fast",
           "-vf", "scale=out_color_matrix=bt709,format=yuv420p",
           "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
           "-profile:v", "high", "-level:v", "4.1", "-af", "loudnorm=I=-16:TP=-1.8:LRA=7",
           "-ar", "48000", "-ac", "1", "-c:a", "aac", "-b:a", "160k",
           "-metadata", "title=Chimaera | Which 25 was injected?",
           "-metadata", "artist=Aarush Lenka", "-movflags", "+faststart", str(dest)]
    return subprocess.Popen(cmd, stdin=subprocess.PIPE)


def draw(cues, traces, movie):
    start = 0
    for i, cue in enumerate(cues):
        if i and cues[i-1].scene != cue.scene:
            start = i
        length = cue.stop - cue.start
        frames = range(length) if movie else (0, length // 2, length - 1)
        for frame in frames:
            p = Canvas(cue.scene in DARK)
            SCENES[cue.scene](p, i - start + frame / length, *traces)
            p.caption(cue)
            if movie:
                movie.stdin.write(p.surface.get_data())
            elif frame == length // 2:
                p.save(WORK / f"cue{i + 1:02d}.png")
        print(i + 1, cue.scene, cue.stop, flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=WORK)
    parser.add_argument("--preview", action="store_true")
    args = parser.parse_args()
    out = args.output.resolve()
    out.mkdir(exist_ok=True, parents=True)
    traces = evidence.read()
    cues = timeline()
    export(cues)
    thumbnail(traces[1], out / "Chimaera.png")
    if args.preview:
        draw(cues, traces, None)
        return
    if out != WORK:
        shutil.copyfile(WORK / "Chimaera.srt", out / "Chimaera.srt")
    (out / "Chimaera-script.txt").write_text("\n".join(c.caption.replace("/", " ") for c in cues) + "\n")
    with encoder(out / "Chimaera.mp4") as movie:
        draw(cues, traces, movie)
    if movie.returncode:
        raise SystemExit(movie.returncode)


if __name__ == "__main__":
    main()
