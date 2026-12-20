"""Command-line entry point for the Chimaera compiler front end."""

from __future__ import annotations

import argparse
import tempfile
from pathlib import Path
from typing import Sequence

from .compiler import compile_source
from .errors import ChimaeraError


def _binding(value: str) -> tuple[str, str]:
    if "=" not in value:
        raise argparse.ArgumentTypeError("binding must be ROLE=uio[N]")
    role, physical = value.split("=", 1)
    if not role or not physical:
        raise argparse.ArgumentTypeError("binding must be ROLE=uio[N]")
    return role, physical


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python3 -m compiler", description="Compile a Chimaera DSL source file"
    )
    parser.add_argument("source", type=Path)
    parser.add_argument("--clock-hz", required=True)
    parser.add_argument(
        "--fault-seed",
        default="1",
        help="non-zero 16-bit seed for the deterministic fault LFSR",
    )
    parser.add_argument(
        "--fault-threshold",
        default="255",
        help="inclusive LFSR threshold for flip and delay records (0..255, default 255)",
    )
    parser.add_argument(
        "--bind",
        action="append",
        default=[],
        metavar="PROTOCOL.ROLE=uio[N]",
        help="bind a logical pin role to a bidirectional hardware pin",
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="artifact prefix (default: source path without suffix)",
    )
    parser.add_argument("--hardware", action="store_true",
                        help="require a loadable image or fail without outputs")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    arguments = parser.parse_args(argv)
    prefix = arguments.output or arguments.source.with_suffix("")
    suffixes = (".loader.bin", ".manifest.json", ".chobj", ".states.dot",
                ".wave.txt", ".random_test.py")
    outputs = {suffix: Path(str(prefix) + suffix) for suffix in suffixes}
    if arguments.source.resolve() in (path.resolve() for path in outputs.values()):
        parser.error("an output would overwrite the source")
    try:
        # Remove the old binary first, even on parse or lowering errors. Stage
        # on the same filesystem, then publish the complete loader last.
        for path in outputs.values():
            path.unlink(missing_ok=True)
        # Defer conversion until the destination is known. A malformed
        # binding, frequency or seed must invalidate the same outputs too.
        try:
            clock = int(arguments.clock_hz)
            seed = int(arguments.fault_seed, 0)
            threshold = int(arguments.fault_threshold, 0)
            bindings = dict(map(_binding, arguments.bind))
        except (ValueError, argparse.ArgumentTypeError) as exc:
            parser.error(str(exc))
        if len(bindings) != len(arguments.bind):
            parser.error("each logical role may be bound only once")
        compilation = compile_source(
            arguments.source.read_text(encoding="utf-8"),
            clock_hz=clock,
            bindings=bindings,
            fault_seed=seed,
            fault_threshold=threshold,
        )
        image = compilation.packed_program
        if arguments.hardware and image is None:
            parser.exit(1, f"cannot build hardware image: {compilation.manifest['lowering_error']}\n")
        data = {
            ".chobj": compilation.object_bytes,
            ".states.dot": compilation.state_diagram.encode(),
            ".wave.txt": compilation.waveform_expectation.encode(),
            ".random_test.py": compilation.randomized_test.encode(),
            ".manifest.json": compilation.manifest_json().encode(),
        }
        if image is not None:
            data[".loader.bin"] = image.loader_bytes
        prefix.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=prefix.parent) as directory:
            for suffix, payload in data.items():
                (Path(directory) / suffix).write_bytes(payload)
            try:
                for suffix in data:
                    (Path(directory) / suffix).replace(outputs[suffix])
            except BaseException:
                for path in outputs.values():
                    path.unlink(missing_ok=True)
                raise
    except (OSError, UnicodeError, ChimaeraError) as error:
        parser.exit(1, f"{parser.prog}: error: {error}\n")

    print(
        f"compiled {arguments.source}: {compilation.manifest['state_descriptors']} states, "
        f"CRC32 {compilation.manifest['program_crc32']}"
    )
    if compilation.packed_program is not None:
        print(
            f"chip-loader stream: {len(compilation.packed_program.descriptors)} descriptors, "
            f"CRC16 {compilation.packed_program.crc16:04x}"
        )
    else:
        print(f"host only: {compilation.manifest['lowering_error']}")
    return 0
