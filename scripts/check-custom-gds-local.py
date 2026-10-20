#!/usr/bin/env python3
"""Run isolated gate simulation and unchanged TT precheck on packaged artifacts."""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
IMAGE = "ghcr.io/librelane/librelane@sha256:d109140b8f17fc54f4fca998beb8124f4949404ec52e339eebd2250854a18b5a"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("--worker", action="store_true")
    args = parser.parse_args()
    work = args.work.resolve()
    if not work.is_relative_to(ROOT / ".local-cmos5l"):
        parser.error("work must be under .local-cmos5l")
    if not args.worker:
        work.mkdir(parents=True, exist_ok=False)
        with (work / "launcher.log").open("x") as log:
            child = subprocess.Popen(["rtk", "proxy", sys.executable, str(Path(__file__).resolve()), str(work), "--worker"],
                cwd=ROOT, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
        print(json.dumps({"pid": child.pid, "work": str(work)}))
        return 0
    manifest = json.loads((ROOT / "submission/MANIFEST.json").read_text())
    status = {"gds_sha256": manifest["gds_sha256"], "started_at": datetime.datetime.now().astimezone().isoformat(), "stage": "VERIFY"}

    def record(**values):
        status.update(values)
        (work / "STATUS.json").write_text(json.dumps(status, indent=2) + "\n")

    def run(command, log, **kwargs):
        with (work / log).open("x") as stream:
            return subprocess.run(command, stdout=stream, stderr=subprocess.STDOUT, **kwargs).returncode

    record()
    subprocess.run(["rtk", "proxy", sys.executable, str(ROOT / "scripts/verify-custom-gds.py")], cwd=ROOT, check=True)
    (work / "src").symlink_to(ROOT / "src", target_is_directory=True)
    (work / "scripts").symlink_to(ROOT / "scripts", target_is_directory=True)
    shutil.copytree(ROOT / "test", work / "test", ignore=shutil.ignore_patterns("sim_build", "__pycache__", "*.fst", "*.vcd", "results.xml", "gate_level_netlist.v"))
    shutil.copyfile(ROOT / "submission/nl/tt_um_chimaera.nl.v", work / "test/gate_level_netlist.v")
    env = os.environ.copy()
    env.update(PDK_ROOT=str(ROOT / ".local-cmos5l/pdk"), PDK="ihp-sg13cmos5l", PYTHONDONTWRITEBYTECODE="1")
    test_bin = ROOT / ".local-cmos5l/custom-gds-test-venv/bin"
    if not (test_bin / "cocotb-config").is_file():
        raise RuntimeError("Create .local-cmos5l/custom-gds-test-venv and install test/requirements.txt first")
    env["PATH"] = str(test_bin) + ":" + str(Path(sys.executable).parent) + ":" + env["PATH"]
    record(stage="GATE_SIMULATION")
    gl_exit = run(["rtk", "proxy", "make", "GATES=yes"], "gate-simulation.log", cwd=work / "test", env=env)
    record(gate_simulation_exit_code=gl_exit, stage="PRECHECK")
    shutil.copytree(ROOT / "tt/precheck", work / "precheck", ignore=shutil.ignore_patterns("reports", "__pycache__"))
    (work / "precheck/reports").mkdir()
    (work / "tech").symlink_to(ROOT / "tt/tech", target_is_directory=True)
    shutil.copyfile(ROOT / "info.yaml", work / "info.yaml")
    (work / "tt_submission").mkdir()
    for source, dest in (("gds/tt_um_chimaera.gds", "tt_um_chimaera.gds"), ("lef/tt_um_chimaera.lef", "tt_um_chimaera.lef"), ("nl/tt_um_chimaera.nl.v", "tt_um_chimaera.v")):
        shutil.copyfile(ROOT / "submission" / source, work / "tt_submission" / dest)
    (work / "bin").mkdir()
    wrapper = work / "bin/klayout"
    wrapper.write_text('#!/usr/bin/env bash\nset -euo pipefail\nexec rtk proxy docker run --rm --user ' + f'{os.getuid()}:{os.getgid()}' +
        ' -e QT_QPA_PLATFORM=offscreen -e PDK_ROOT=' + env["PDK_ROOT"] + ' -e PDK=ihp-sg13cmos5l -v ' + str(ROOT) + ':' + str(ROOT) + ' -w "$PWD" ' + IMAGE + ' klayout "$@"\n')
    wrapper.chmod(0o755)
    env["PATH"] = str(work / "bin") + ":" + env["PATH"]
    pre_exit = run(["rtk", "proxy", sys.executable, str(work / "precheck/precheck.py"), "--gds", str(work / "tt_submission/tt_um_chimaera.gds"), "--tech", "ihp-sg13cmos5l"],
        "precheck.log", cwd=work / "precheck", env=env)
    # Recheck exact submitted bytes after execution; no source modification is allowed.
    actual = hashlib.sha256((work / "tt_submission/tt_um_chimaera.gds").read_bytes()).hexdigest()
    if actual != manifest["gds_sha256"]:
        raise ValueError("package GDS changed during precheck")
    record(stage="COMPLETED", precheck_exit_code=pre_exit, finished_at=datetime.datetime.now().astimezone().isoformat())
    return int(gl_exit != 0 or pre_exit != 0)


if __name__ == "__main__":
    raise SystemExit(main())
