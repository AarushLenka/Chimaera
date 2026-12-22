# Which 25 was injected?

Two identical UART replies open this 88-second film about Chimaera.
The [one-minute lab](../docs/demo.md) lets you inspect either transaction
without installing the video tools. Transmitting every byte takes one
14-row program. The second image uses 20 rows to introduce a fault
and mark what was on the input wire.

## Where each shot came from

The time column is elapsed film time. Signal axes count 50 MHz samples.
Offsets use the raw rising edge of application CS as zero. All captured
activity comes from digital simulation.

| Seconds | Evidence |
| --- | --- |
| 0 to 6 | `test_intervene` selections 2 and 5. TX is identical for 500 samples starting at CS +2. CS rises at file indices 29522 and 31496, counting from zero. |
| 6 to 17 | Schematic of the [reload rule](../docs/report.md#what-happens-on-an-edge). The table shows the 20 actual intervention descriptors, most significant bit on the left. Empty bands indicate unused capacity. |
| 17 to 23 | [Bridge source](../compiler/examples/loaded/bridge.chi) and descriptor 4 decoded from configuration traffic. Bits 125 and 124 contain binary 10. |
| 23 to 37 | `test_bridge`, C7 then 04, CS at 20148 and 20809. Read MOSI on SPI clock rises. Read UART at the center of each 50-clock symbol. The SPI and UART close-ups have separate horizontal scales. |
| 37 to 44 | One cell lights per verified byte in stimulus order. The grid is addressed by hex value. The continuous RTL stream matches [four functional gate batches](../docs/verification.md#follow-one-byte) after alignment. |
| 44 to 66 | [Intervention source](../compiler/examples/loaded/intervene.chi), seed 0x1234 and threshold 127. UIO 3 shows **enable**. The line is released outside the high pulse. Selection 15 at index 38076 is the first marked A5 that stayed A5. |
| 66 to 73 | `test_overlap`, final three selections on one time scale. A6 starts 60 clocks after 53 deselects. There is no corresponding TX frame. |
| 73 to 76 | A temporary copy of 04 with the +77 sample inverted decodes as 05. The [pin viewer](https://github.com/AarushLenka/Chimaera/releases/download/g7b-lab-v2/Chimaera-pin-lab.html) exposes the same control. |
| 76 to 88 | g7b top-level routing from the [GDS](../submission/gds/tt_um_chimaera.gds), layers 8, 10, 30 and 50, datatype 0. Setup and hold round the worst [extracted slacks](../docs/physical.md) to picoseconds. |

[The decoder](evidence.py) imports neither the compiler nor its model.
It compares both pin files at both simulation levels with their
[hashes](../docs/pin-hashes.json), reconstructs the four gate batches,
checks the loader stream and tests every UART sample. It rejects a
different GDS. The motion of the cursor is editorial. The signal steps
stay at recorded sample boundaries.

## Rebuild from the repository root

Use 64-bit little-endian Linux, Python 3.11, venv, curl, unzip, DejaVu
Sans and DejaVu Sans Mono. Building Pycairo needs a C toolchain, Python
headers, pkg-config and the Cairo development files. FFprobe is useful
for checking the result. Keep assertions enabled. Use the same shell
throughout.

First check the evidence with standard Python.

```sh
scratch=$(mktemp -d)
export LAB="$scratch/Chimaera-lab" WORK="$scratch/work" MODELS="$scratch"
release=https://github.com/AarushLenka/Chimaera/releases/download/g7b-lab-v2
curl -fL "$release/Chimaera-lab.zip" -o "$scratch/lab.zip"
echo "a94478cb79b41e43e975a52070d9a0fc203bb9fdff5b8de8cbb20a14d55efff2  $scratch/lab.zip" | sha256sum -c -
unzip -q "$scratch/lab.zip" -d "$scratch"
(cd "$LAB" && python3.11 -B verify.py)
python3.11 -B video/evidence.py
```

The result in `$WORK/samples.json` lists all selected transfers, including
the truncated prefix and the lost byte. No renderer needs network access
after the input downloads.

```sh
python3.11 -m venv "$scratch/env"
. "$scratch/env/bin/activate"
python -m pip install -r video/requirements.txt
models=https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0
for file in kokoro-v1.0.onnx voices-v1.0.bin; do
  curl -fL "$models/$file" -o "$MODELS/$file"
done
python video/voice.py
python video/layout.py
export FFMPEG=$(python -c 'import imageio_ffmpeg as i; print(i.get_ffmpeg_exe())')
python video/render.py --preview
python video/render.py --output "$scratch/media"
ffprobe -hide_banner "$scratch/media/Chimaera.mp4"
```

The [dependency pins](requirements.txt) support one environment.
Production used Python 3.11 for speech and the FFmpeg locator, then
system Python 3.14.7 with Pycairo 1.28.0, Cairo 1.18.4, NumPy 2.4.2
and gdstk 1.0.1 for drawing. The encoder was FFmpeg 7.0.2 with libx264.
The preview creates one PNG per cue in `$WORK`. The encode produces
the MP4, thumbnail, plain script and SRT. Captions are already visible.
An extra subtitle overlay can cover them.

## Edit the film

[script.txt](script.txt) has one line per cue. The fields separated by
`|` are scene, caption and spoken spelling. A slash marks a caption line
break. [voice.py](voice.py) checks both model hashes before producing
00.wav through 26.wav. To reuse the takes, copy those WAVs into
`$WORK` and skip both model downloads and speech generation.
[timeline.py](timeline.py) derives every cue from the audio length at
30 frames/s. [scenes.py](scenes.py) selects the samples and labels.
[art.py](art.py) draws the traces and text. [layout.py](layout.py)
reads routing polygons. [render.py](render.py) writes the frames
straight into the encoder. Keep outputs outside the checkout.

The voice is the stock synthetic `af_heart` preset from
[Kokoro 82M](https://huggingface.co/hexgrad/Kokoro-82M) (Apache 2.0)
through [kokoro-onnx](https://github.com/thewh1teagle/kokoro-onnx)
(MIT). The [model files](https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0)
are separate downloads. There is no voice clone, music or stock footage.
The geometry, code and traces come from Chimaera. See the
[AI disclosure](../docs/report.md#development-and-ai-assistance).
