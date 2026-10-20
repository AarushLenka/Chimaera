#!/usr/bin/env python3
"""Adapt IHP timing models for zero-delay Icarus functional simulation.

Icarus does not drive the delayed inputs in $setuphold/$recrem. Retain the
original gates and UDPs, remove specify blocks, and wire each delayed input
directly to its original input. STA remains responsible for physical timing.
The PDK files are never modified.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    original = args.source.read_text()
    source = re.sub(r"\bspecify\b.*?\bendspecify\b", "", original, flags=re.S)
    assignments = {}

    def adapt(match):
        module, name, body, end = match.groups()
        # Do not derive assignments from comments or timing statements.
        clean = re.sub(r"//[^\n]*|/\*.*?\*/", "", body, flags=re.S)
        declared = []
        for declaration in re.findall(r"\bwire\s+([^;]+);", clean):
            declared += re.findall(r"\bdelayed_([A-Za-z_][A-Za-z0-9_]*)\b", declaration)
        if declared:
            inputs = set()
            for declaration in re.findall(r"\binput\s+([^;]+);", clean):
                inputs.update(re.findall(r"\b[A-Za-z_][A-Za-z0-9_]*\b", declaration))
            if not set(declared) <= inputs:
                raise ValueError(f"{name}: delayed signals do not map to original inputs")
            assignments[name] = declared
            body += "\n// Zero-delay functional inputs; Icarus cannot drive timing-check outputs.\n"
            body += "".join(f"assign delayed_{pin} = {pin};\n" for pin in declared)
        if re.search(r"\breg\s+notifier\s*;", clean):
            body += "\ninitial notifier = 1'b0;\n"
        return module + body + end

    source = re.sub(r"(^[ \t]*module\s+([A-Za-z_][A-Za-z0-9_]*)\b)(.*?)(\bendmodule\b)", adapt, source, flags=re.S | re.M)
    if not assignments:
        raise ValueError("expected timing-model delayed inputs; inspect PDK model before proceeding")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(source)
    args.output.with_suffix(".provenance.json").write_text(json.dumps({
        "source": str(args.source), "source_sha256": hashlib.sha256(original.encode()).hexdigest(),
        "output_sha256": hashlib.sha256(source.encode()).hexdigest(), "zero_delay_input_aliases": assignments,
        "boundary": "FUNCTIONAL_SIMULATION_ONLY_NO_SDF_OR_TIMING_CHECKS"}, indent=2) + "\n")


if __name__ == "__main__":
    main()
