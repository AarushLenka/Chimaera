"""Make one local voice recording per cue. The last field is the spoken spelling."""
import hashlib
import os
from pathlib import Path
import wave

import numpy as np
import onnxruntime
from kokoro_onnx import Kokoro

from timeline import CUES, WORK

MODELS = {
    "kokoro-v1.0.onnx": "7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5",
    "voices-v1.0.bin": "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d",
}


def record():
    onnxruntime.disable_telemetry_events()
    models = Path(os.environ["MODELS"])
    for name, digest in MODELS.items():
        if hashlib.sha256((models / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Unexpected weights: {name}")
    engine = Kokoro(*(models / name for name in MODELS))
    for i, (scene, _, speech) in enumerate(CUES):
        signal, sr = engine.create(speech, voice="af_heart", speed=1.07, lang="en-us")
        active = np.flatnonzero(np.abs(signal) > .006)
        signal = signal[max(0, active[0] - 1080):active[-1] + 1920]
        signal = signal * (.83 / np.max(np.abs(signal)))
        with wave.open(str(WORK / f"{i:02d}.wav"), "wb") as out:
            out.setparams((1, 2, sr, 0, "NONE", "none"))
            out.writeframes((signal * 32767).astype("<i2").tobytes())
        print(i, scene, round(len(signal) / sr, 2), speech, flush=True)


if __name__ == "__main__":
    record()
