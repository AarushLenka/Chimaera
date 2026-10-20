#!/usr/bin/env python3
"""Copy the preserved ECO into a reviewable, hash-bound custom GDS package.

Never routes, changes a layout, overwrites a package, or fabricates commit lineage.
"""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
TOP = "tt_um_chimaera"
IMAGE = "ghcr.io/librelane/librelane@sha256:d109140b8f17fc54f4fca998beb8124f4949404ec52e339eebd2250854a18b5a"


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, default=ROOT / "runs/cmos5l-residual-sizing-20261019")
    parser.add_argument("--output", type=Path, default=ROOT / "submission")
    args = parser.parse_args()
    run, out = args.run.resolve(), args.output.resolve()
    if out.exists():
        parser.error("output already exists; use a new directory")
    completion = json.loads((run / "COMPLETION.json").read_text())
    if completion["flow_exit_code"] != 0 or completion["precheck_exit_code"] != 0:
        parser.error("source flow/precheck did not pass")
    config = json.loads((run / "resolved.json").read_text())
    if config["CLOCK_PERIOD"] != 20 or config["DIE_AREA"] != [0, 0, 1289.28, 710.64]:
        parser.error("source violates the fixed clock/die")
    precheck = json.loads((run / "precheck-work/PROVENANCE.json").read_text())
    gds = run / f"final/gds/{TOP}.gds"
    if sha(gds) != precheck["gds_sha256"]:
        parser.error("precheck does not bind the source GDS")
    archive = json.loads((ROOT / ".local-cmos5l/preserved-20261020-residual-sizing/passing-result.tar.gz.manifest.json").read_text())
    for suffix in (f"gds/{TOP}.gds", f"lef/{TOP}.lef", f"nl/{TOP}.nl.v", f"pnl/{TOP}.pnl.v"):
        source = run / "final" / suffix
        if sha(source) != archive["files"][str(source.relative_to(ROOT))]["sha256"]:
            parser.error(f"preserved file hash mismatch: {source}")
    subprocess.run(["rtk", "proxy", "python3", str(ROOT / "scripts/audit-physical-signoff.py"),
        str(run), "--grid-probe", str(ROOT / ".local-cmos5l/grid-probe-residual-20261020-recorded.json")], check=True)
    out.mkdir(parents=True)
    sources = {}

    def copy(source, relative, compress=False):
        dest = out / relative
        dest.parent.mkdir(parents=True, exist_ok=True)
        if compress:
            with source.open("rb") as inp, dest.open("xb") as raw:
                with gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as encoded:
                    shutil.copyfileobj(inp, encoded)
        else:
            shutil.copyfile(source, dest)
        sources[str(relative)] = {"source": str(source.relative_to(ROOT)), "source_sha256": sha(source)}

    for kind, suffix in (("gds", "gds"), ("lef", "lef"), ("nl", "nl.v"), ("pnl", "pnl.v"), ("sdc", "sdc")):
        copy(run / f"final/{kind}/{TOP}.{suffix}", f"{kind}/{TOP}.{suffix}")
    header = (out / f"pnl/{TOP}.pnl.v").read_text().split("\n wire ", 1)[0]
    if "inout VPWR;" not in header or "inout VGND;" not in header:
        raise ValueError("powered netlist header does not contain power pins")
    (out / "stub").mkdir()
    (out / f"stub/{TOP}.v").write_text("// Physical interface only. Functional verification uses the matching nl netlist.\n(* blackbox *)\n" + header + "\nendmodule\n")
    for name in ("resolved.json", "TRIAL-MANIFEST.json", "COMPLETION.json", "final/metrics.json"):
        copy(run / name, "evidence/" + name)
    for stage in sorted(run.glob("[0-9][0-9]-*")):
        for source in sorted(stage.rglob("*")):
            if source.is_file() and (source.suffix in {".rpt", ".log"} or source.name in {"state_out.json", "config.json"} or source.parent.name == "reports"):
                # Preserve complete reports/logs, compressed individually for Git.
                copy(source, "evidence/signoff/" + str(source.relative_to(run)) + ".gz", True)
    for source in sorted((run / "precheck-work").rglob("*")):
        if source.is_file() and ("reports" in source.parts or source.name in {"PROVENANCE.json", "precheck.log"}):
            copy(source, "evidence/original-precheck/" + str(source.relative_to(run / "precheck-work")))
    for name in ("fanout-applicability-20261020-odb.json", "fanout-connectivity-20261020.json", "grid-probe-residual-20261020-recorded.json", "audit-verification-20261020.json"):
        copy(ROOT / ".local-cmos5l" / name, "evidence/" + name)
    for source in sorted((ROOT / ".local-cmos5l/grid-probe-residual-20261020-recorded.evidence").iterdir()):
        if source.is_file():
            copy(source, "evidence/grid-probe/" + source.name)
    # Keep the original scripts byte-for-byte, including absolute historical paths.
    # These are the build record, not a claim of a portable one-command rebuild.
    for source in sorted((ROOT / ".local-cmos5l").iterdir()):
        if source.is_file() and source.suffix in {".py", ".tcl", ".sh"} and "20261020" not in source.name:
            copy(source, "eco/historical/" + source.name)
    for parent in ("cmos5l-single-wire-20261016", "cmos5l-load-isolation-v3-20261017", "cmos5l-load-isolation-decap-slots-20261017", "cmos5l-load-isolation-signal-reroute-20261017", "cmos5l-load-isolation-grt-to-drt-20261018"):
        for name in ("TRIAL-MANIFEST.json", "resolved.json"):
            source = ROOT / "runs" / parent / name
            if source.is_file():
                copy(source, f"evidence/lineage/{parent}/{name}")
    for name in ("container-tool-versions.txt", "image.json", "git-head.txt", "git-status.txt", "host-packages.txt", "support-tools-head.txt", "worktree.patch"):
        copy(ROOT / ".local-cmos5l/preserved-20261017-single-wire" / name, "evidence/baseline-provenance/" + name)
    copy(ROOT / ".local-cmos5l/pdk/ihp-sg13cmos5l/SOURCES", "evidence/PDK-SOURCES.txt")
    manifest = {
        "schema": 1, "top_module": TOP, "pdk": "ihp-sg13cmos5l", "tiles": "6x4", "clock_period_ns": 20,
        "build_run": str(run.relative_to(ROOT)), "build_source_commit": None,
        "source_lineage": "Historical dirty build; see baseline worktree.patch and original manifests. Packaging commit is not the build commit.",
        "gds_sha256": sha(gds), "odb_sha256": sha(run / f"final/odb/{TOP}.odb"),
        "preserved_archive_sha256": archive["archive_sha256"],
        "tools": {"librelane_image": IMAGE, "librelane": "3.1.0.dev3", "openroad_commit": "dcf36133a369abc8f3c5e5738cd4d82e4903c0e0", "klayout": "0.30.9", "magic": "8.3.674", "yosys": "0.66", "yosys_commit": "86f2ddebce7e98ce7cacc27e8a5c14cb53b51b51", "netgen": "1.5.320", "pdk_commit": "2bbec755dc67ca3db0261c3d6163e15735d66710", "support_tools_commit": precheck["support_tools_commit"], "custom_gds_action_commit": "3412659307918422f3f0727917cf9b499aaca588"},
        "status": {"recorded_physical_audit": "PASS", "original_precheck": "PASS", "fanout": "APPLICABLE_UNRESOLVED", "fanout_findings_per_corner": 428, "package_precheck": "PENDING", "package_gate_simulation": "PENDING", "hosted_workflow": "NOT_RUN", "submission_acceptance": "NOT_SUBMITTED"},
        "sources": sources,
    }
    manifest["files"] = {str(p.relative_to(out)): {"sha256": sha(p), "bytes": p.stat().st_size} for p in sorted(out.rglob("*")) if p.is_file()}
    (out / "MANIFEST.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"Prepared {len(manifest['files'])} files in {out}; fanout remains unresolved")


if __name__ == "__main__":
    main()
