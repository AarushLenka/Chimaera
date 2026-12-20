"""Build and replay all published bindings through the public hardware CLI."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "compiler/examples"

# Source examples without a top-level serial load in pin-results.json.
EXTRA = {
    "basics/pulse_ack.chi": {"pulse_ack.request": 0, "pulse_ack.response": 1},
    "basics/hausen_pulse.chi": {"hausen_pulse.request": 0, "hausen_pulse.response": 1},
    "basics/fault_flip.chi": {"sampled_fault.data": 0, "sampled_fault.response": 1},
    "replay/basic_spi.chi": {"basic_spi.cs": 7, "basic_spi.sclk": 4, "basic_spi.miso": 6},
    "replay/basic_uart.chi": {"basic_uart.rx": 0, "basic_uart.tx": 1},
    "replay/bit_order_translate.chi": {
        "bit_order_translate.source": 0, "bit_order_translate.source_clock": 1,
        "bit_order_translate.destination_clock": 2, "bit_order_translate.destination": 3,
    },
    "replay/spi_firewall.chi": {
        "spi_firewall.cs": 7, "spi_firewall.sclk": 4, "spi_firewall.mosi": 5, "spi_firewall.miso": 6,
    },
    "replay/wire_proxy.chi": {"wire_proxy.side_a": 0, "wire_proxy.side_b": 4},
}


def configurations():
    images = {}
    for file in ("pin-results.json", "sweep-results.json"):
        for case in json.loads((ROOT / "docs" / file).read_text()).values():
            for spec in case["images"]:
                key = (spec["source"], tuple(sorted(spec["bindings"].items())),
                       spec["seed"], tuple(sorted(spec["options"].items())))
                digest = spec["loader_sha256"]
                assert images.setdefault(key, digest) == digest
    for name, pins in EXTRA.items():
        images.setdefault((name, tuple(sorted(pins.items())), 1, ()), None)
    for name, pins, _, _ in list(images):
        images.setdefault((name, pins, 1, ()), None)
        if name == "basics/fault_flip.chi":
            images.setdefault((name, pins, 0xace1, ()), None)
        if name == "loaded/fault.chi":
            for threshold in (0, 1, 255):
                images.setdefault((name, pins, 1, (("fault_threshold", threshold),)), None)
    on_disk = {p.relative_to(EXAMPLES).as_posix() for p in EXAMPLES.rglob("*.chi")}
    assert {key[0] for key in images} == on_disk, "register new examples and their bindings"
    return images


def main():
    if not __debug__:
        raise SystemExit("assertions required")
    images = configurations()
    with tempfile.TemporaryDirectory() as directory:
        for i, ((source, pins, seed, options), digest) in enumerate(images.items()):
            prefix = Path(directory) / str(i)
            args = [sys.executable, "-m", "compiler", EXAMPLES / source, "--clock-hz", "50000000",
                    "--hardware", "--output", prefix, "--fault-seed", str(seed)]
            for name, pin in pins:
                args.extend(["--bind", f"{name}=uio[{pin}]"])
            for name, value in options:
                args.extend(["--" + name.replace("_", "-"), str(value)])
            subprocess.run(args, check=True, cwd=ROOT)
            loader = prefix.with_suffix(".loader.bin").read_bytes()
            if digest:
                assert hashlib.sha256(loader).hexdigest() == digest, source
            result = subprocess.check_output([sys.executable, prefix.with_suffix(".random_test.py")],
                                             cwd=ROOT, text=True)
            assert "PASS: 256 randomized cycles" in result, source
            print(result.strip())
    print(f"PASS: {len(images)} generated replays across {len({key[0] for key in images})} sources")


if __name__ == "__main__":
    main()
