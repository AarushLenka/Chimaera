# Exact204 diagnostic recovery after laptop shutdown — 2026-10-27

The laptop shutdown interrupted the original Magic DRC check. The completed
export, KLayout16 result, confirmed GDS crossing, source ODB and historical
evidence survived. Missing diagnostics resumed in a new isolated directory.
GDS extraction and LVS have now completed: **LVS fails**. Magic DRC remains
active; there is no signoff pass or promotion.

## Preserved interruption

Original container: `chimaera-native204-layout-crosscheck-20261027`, exit255,
not running, Docker FinishedAt `2026-10-27T11:41:18.860282924Z`. Its last worker
status remains `Magic.DRC`; the unfinished report is empty and no state_out.json
exists for that step. GDS extraction and LVS had not started. An empty report
does not mean zero violations. The cause of the laptop shutdown is not diagnosed.

Original directory: `.local-cmos5l/native204-layout-crosscheck-20261027/`.
All58 files are hash-bound in the recovery's INTERRUPTED-FILES.json. Original
container, logs, statuses, scripts, partial output and finalized manifests remain
unchanged. INTERRUPTION.json records the terminal state and idle host/Docker
checks before recovery. The original active-checkpoint audit passes again.

Source ODB SHA256 remains
`3956ef875a559b4a7f685b9a9855836d59a226867a2425739dda2e62f71f3309`;
exported GDS SHA256 remains
`b64ac1d3092ff3ad06e6e2829e6febc6ccc2e7e056df97f42aa10f43ea5e3b95`.
The retained native result is204; retained FF/TT/SS fanout-only findings are zero.
The 16 KLayout spacing findings and confirmed200×200nm net129/net14211 Metal2
crossing remain unresolved. No external zero-native-marker requirement is newly
asserted, and the user's zero-fanout working policy remains unchanged.

## Recovery

Directory: `.local-cmos5l/native204-powerloss-recovery-20261027/`.
Container: `chimaera-native204-recovery-20261027`.
Image: `ghcr.io/librelane/librelane@sha256:d109140b8f17fc54f4fca998beb8124f4949404ec52e339eebd2250854a18b5a`,
network disabled,12 CPU limit. RECOVERY-CHECKPOINT.json records active processes.

The recovery reads the exact retained exported-state.json, GDS, powered netlist
and pinned configuration. It repeats neither export nor completed KLayout DRC.
Only interrupted Magic DRC must restart from its input: it left no resumable
completed result. Independent worker processes now run Magic DRC and the GDS
extraction/Netgen LVS pipeline concurrently. This avoids withholding connectivity
results while DRC runs. Extraction uses GDS=true and abstract=false as previously
authorized. No RTL, routing, footprint,20ns SDC, deck threshold or constraint changes.

GDS-based Magic extraction completes with zero reported illegal overlaps; that
metric does not establish correct signal connectivity. Netgen LVS finishes with
52,847 devices on each side, but51,909 extracted layout nets against52,017
reference nets. It reports108 net difference, one unmatched net and109 aggregate
errors, with zero reported device difference, unmatched devices, property failures
or unmatched pins. These are checker metrics, not independent physical defect
counts. The final report says “Netlists do not match.” Both net129 and net14211
appear among unmatched reference-net listings. The earlier geometric crossing
proof remains valid; the full candidate's connectivity is now independently known
to fail LVS. LVS-RESULT.json binds all completed extraction/LVS files and metrics
to the exact GDS and regenerated powered netlist.

At this checkpoint Magic DRC is active; extraction/LVS are complete independently
of DRC. RUN-STATUS.json, drc-STATUS.json and
lvs-STATUS.json are worker-owned mutable observations. They must be read together
with actual container/process state: a shutdown can leave an old active status
on disk. Do not restart the original worker or launch duplicate diagnostics.

All199 preexisting dirty files are retained, with append-only flow.md/decisions.md.
The prior audit adapter substitutes exact before snapshots only for historical
flow/decisions report hashes; it does not rewrite historical manifests. The
recovery checkpoint seals static evidence and configuration/state inputs, excluding
active reports/logs/status. Later completion requires a separately sealed report
and execution capture. Original fallback/recovery evidence is preserved. No
cleanup, commit, push, submission, external message or attribution occurs.

Audit:
`rtk proxy python3 .local-cmos5l/native204-powerloss-recovery-20261027/audit-session.py`.
This verifies preservation and recovery provenance, not physical acceptance;
the completed LVS result is explicitly a measured failure. The original fallback
verifier again passes277 package hashes and its recorded exact-GDS precheck.
Phase7 remains incomplete: final physical checks and fresh extracted20ns
FF/TT/SS timing/electrical qualification are outstanding.
