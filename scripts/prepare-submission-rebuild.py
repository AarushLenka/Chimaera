#!/usr/bin/env python3
"""Prepare and resolve a configuration-only submission experiment; never run P&R.

Use a NEW output directory beneath the repository. The bundle records the live
source/config hashes, regenerates user_config with pinned tt-support-tools, and
validates the resulting Classic configuration inside the pinned image. No live
source, production configuration, workflow, or existing run is changed.
"""

import argparse
import hashlib
import json
import os
import shlex
import shutil
import subprocess
from pathlib import Path

PINNED_IMAGE = (
    "ghcr.io/librelane/librelane@sha256:"
    "d109140b8f17fc54f4fca998beb8124f4949404ec52e339eebd2250854a18b5a"
)
PINNED_TOOLS = "d66cf179e7bc4d296362ab7e2e3b344dc3c4f665"
PINNED_PDK = "2bbec755dc67ca3db0261c3d6163e15735d66710"
PROPOSED_ACTION = "3412659307918422f3f0727917cf9b499aaca588"
OVERLAY = {"RUN_POST_GRT_DESIGN_REPAIR": True}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(command, cwd, env=None):
    result = subprocess.run(["rtk", "proxy", *command], cwd=cwd, text=True,
                            capture_output=True, env=env)
    print(result.stdout, end="")
    print(result.stderr, end="")
    if result.returncode:
        raise RuntimeError(f"command failed ({result.returncode}): {shlex.join(command)}")
    return result.stdout.strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument(
        "--post-antenna-repair", action="store_true",
        help="also insert an official design-repair step after antenna repair; proposal only",
    )
    parser.add_argument(
        "--cts-sink-clustering-size", type=int, choices=[8],
        help="include the separately screened CTS cluster-eight hypothesis; proposal only",
    )
    parser.add_argument(
        "--cts-distance-between-buffers", type=int, choices=[100],
        help="include the 100 um CTS spacing hypothesis; requires cluster size eight",
    )
    args = parser.parse_args()
    if args.cts_distance_between_buffers is not None and args.cts_sink_clustering_size is None:
        parser.error("CTS buffer spacing requires --cts-sink-clustering-size 8")
    repo = Path(__file__).resolve().parents[1]
    output = args.output.resolve()
    output.relative_to(repo)  # All input paths stay within the read-only mount.
    if output.exists():
        raise FileExistsError(f"refusing to overwrite {output}")
    tt_python = repo / ".local-cmos5l/venv311/bin/python"
    pdk = repo / ".local-cmos5l/pdk"
    tools_commit = run(["git", "-C", str(repo / "tt"), "rev-parse", "HEAD"], repo)
    if tools_commit != PINNED_TOOLS:
        raise ValueError(f"tt-support-tools drift: {tools_commit}")
    if run(["git", "-C", str(repo / "tt"), "status", "--porcelain"], repo):
        raise ValueError("tt-support-tools has unrecorded changes")
    if run(["git", "-C", str(pdk), "rev-parse", "HEAD"], repo) != PINNED_PDK:
        raise ValueError("PDK revision drift")
    production = json.loads((repo / "src/config.json").read_text())
    if production.get("CLOCK_PERIOD") != 20:
        raise ValueError("production clock is not 20 ns")
    if production.get("RUN_POST_GRT_DESIGN_REPAIR", False):
        raise ValueError("post-GRT design repair is already enabled; reassess candidate")
    if production.get("GRT_LAYER_ADJUSTMENTS") != [0.3, 0.3, 0.0, 0.3, 0.3]:
        raise ValueError("production routing reservation changed; reassess candidate")

    output.mkdir(parents=True)
    (output / "src").mkdir()
    shutil.copyfile(repo / "info.yaml", output / "info.yaml")
    # No archived state, netlists, or generated configuration enters the bundle.
    inputs = [repo / "info.yaml", repo / "src/config.json"]
    # Exclude ignored historical netlists under src/runs and other generated trees.
    source_names = run(["git", "ls-files", "--cached", "--others", "--exclude-standard",
                        "--", "src"], repo).splitlines()
    for path in sorted(repo / name for name in source_names):
        if path.is_file() and path.suffix in {".v", ".vh", ".sv", ".svh"}:
            target = output / path.relative_to(repo)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, target)
            inputs.append(path)
    (output / "tt").symlink_to(repo / "tt", target_is_directory=True)
    overlay = dict(OVERLAY)
    if args.cts_sink_clustering_size is not None:
        overlay["CTS_SINK_CLUSTERING_SIZE"] = args.cts_sink_clustering_size
    if args.cts_distance_between_buffers is not None:
        overlay["CTS_DISTANCE_BETWEEN_BUFFERS"] = args.cts_distance_between_buffers
    if args.post_antenna_repair:
        if "meta" in production:
            raise ValueError("production has flow metadata; reassess insertion before replacing it")
        overlay["meta"] = {"flow": "Classic", "substituting_steps": {
            "+OpenROAD.RepairAntennas": "OpenROAD.RepairDesignPostGRT"}}
    candidate = {**production, **overlay}
    (output / "src/config.json").write_text(json.dumps(candidate, indent=2) + "\n")
    (output / "overlay.json").write_text(json.dumps(overlay, indent=2) + "\n")
    workflow = (repo / ".github/workflows/gds.yaml").read_text()
    if workflow.count("pdk: ihp-sg13cmos5l") != 1:
        raise ValueError("workflow shape changed; reassess pinning proposal")
    proposal = workflow.replace("@ihp-cmos5l", f"@{PROPOSED_ACTION}")
    proposal = proposal.replace("          pdk: ihp-sg13cmos5l",
        f"          pdk: ihp-sg13cmos5l\n          tools-ref: {PINNED_TOOLS}\n"
        "          librelane-version: 3.1.0.dev3\n"
        "        env:\n"
        f"          LIBRELANE_IMAGE_OVERRIDE: {PINNED_IMAGE}")
    (output / "gds.workflow-proposal.yaml").write_text(proposal)
    tt_env = {**os.environ, "PATH": f"{tt_python.parent}:{os.environ.get('PATH', '')}"}
    run([str(tt_python), str(repo / "tt/tt_tool.py"), "--create-user-config",
         "--ihp"], output, env=tt_env)

    # Constructing Classic resolves/validates all options but executes no steps.
    validation = '''
import sys
import json
from pathlib import Path
from librelane.config import Config
from librelane.flows import Flow
p = Path(sys.argv[1])
config_file = str(p / "src/config_merged.json")
meta = Config.get_meta(config_file)
classic = Flow.factory.get("Classic")
selected = classic.Substitute(meta.substituting_steps) if meta.substituting_steps else classic
f = selected(config_file,
    pdk="ihp-sg13cmos5l", pdk_root=sys.argv[2], design_dir=str(p / "src"))
c = f.config
assert [float(x) for x in c["DIE_AREA"]] == [0, 0, 1289.28, 710.64]
assert c["CLOCK_PERIOD"] == 20
assert c["RUN_POST_GRT_DESIGN_REPAIR"] is True
assert c["RUN_POST_GRT_RESIZER_TIMING"] is True
assert [float(x) for x in c["GRT_LAYER_ADJUSTMENTS"]] == [0.3, 0.3, 0, 0.3, 0.3]
overlay = json.loads((p / "overlay.json").read_text())
for key in ("CTS_SINK_CLUSTERING_SIZE", "CTS_DISTANCE_BETWEEN_BUFFERS"):
    if key in overlay:
        assert c[key] == overlay[key], key
for key in ("RUN_SPEF_EXTRACTION", "RUN_MCSTA", "RUN_MAGIC_DRC", "RUN_KLAYOUT_DRC", "RUN_LVS"):
    assert c[key], key
for key in ("SETUP_VIOLATION_CORNERS", "HOLD_VIOLATION_CORNERS", "MAX_SLEW_VIOLATION_CORNERS", "MAX_CAP_VIOLATION_CORNERS"):
    assert "*" in c[key], key
(p / "validated-resolved.json").write_text(c.dumps())
ids = [step.id for step in f.Steps]
base = [step.id for step in classic.Steps]
if meta.substituting_steps:
    pos = ids.index("OpenROAD.RepairAntennas") + 1
    assert ids[pos] == "OpenROAD.RepairDesignPostGRT-1"
    assert ids[:pos] + ids[pos+1:] == base
else:
    assert ids == base
(p / "validated-step-order.json").write_text(json.dumps(ids, indent=2) + "\\n")
print("PASS: pinned configuration and step order resolved; no physical steps executed")
'''
    run(["docker", "run", "--rm", "--user", "1000:1000", "--mount",
         f"type=bind,src={repo},dst={repo},readonly", "--mount",
         f"type=bind,src={output},dst={output}", "--entrypoint", "python3",
         PINNED_IMAGE, "-c", validation, str(output), str(pdk)], repo)
    manifest = {
        "status": "CONFIGURATION_VALIDATED_ONLY",
        "source_commit": run(["git", "rev-parse", "HEAD"], repo),
        "source_is_working_tree_snapshot": True,
        "tt_commit": tools_commit,
        "pdk_commit": PINNED_PDK,
        "proposed_action_commit": PROPOSED_ACTION,
        "image": PINNED_IMAGE,
        "overlay": overlay,
        "production_input_sha256": {str(p.relative_to(repo)): digest(p) for p in inputs},
        "generated_sha256": {str(p.relative_to(output)): digest(p) for p in (
            output / "src/config.json", output / "src/user_config.json",
            output / "src/config_merged.json", output / "validated-resolved.json",
            output / "validated-step-order.json")},
        "physical_run_started": False,
        "acceptance": "Not a physical pass, exact-ECO replay, hosted artifact or portal acceptance",
    }
    (output / "MANIFEST.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"Prepared review bundle: {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
