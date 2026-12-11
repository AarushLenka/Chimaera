# Retry3: bounded fanout redistribution, 2026-10-27

Two independent, sequential physical ECOs reduce fresh max-fanout findings
**3 → 2 → 1 in every FF/TT/SS corner**. Both retain the exact **206-marker
full-die native DRC multiset**, with zero additions and zero removals. Native
antenna and target continuity pass. This is a bounded checkpoint, not signoff;
Phase 7 remains incomplete.

## Acceptance and preserved inputs

Zero max-fanout findings remains the user's required working acceptance gate.
This assumption is not new Jane Street or Tiny Tapeout evidence, and fanout
alone does not prove malfunction. The remaining finding blocks acceptance.
The 6×4 footprint and 20 ns clock remain fixed. No RTL or constraints changed.

The starting ODB is
`.local-cmos5l/fanout-cfg31-existing-buffer-20261026/candidate.odb`, SHA256
`3f58cda21db56a198f8449a1cc587b93767125a99d0b9b6f633dd23b8e2936b3`.
Its exact source/report hashes and preceding session audit passed before work.
The pre-fanout source206 and original GDS/package/recovery evidence remain
unchanged. The 194 dirty files present at session start are retained; chronology
files are appended only. No cleanup, full hardening restart, packaging,
promotion, commit, push, submission or external message occurred.

## net4896: retain the complete four-load branch

Output directory: `.local-cmos5l/fanout-net4896-full-branch-20261027/`.

The existing identity buffer `eco_fanout_20261020_521` had two output loads.
A complete branch transfer moves `_49276_/A1`, `_49106_/A1`, `_48726_/A1`,
and `_30977_/A` from net4896 onto its buffered output. Parent input count
changes **9→5**, child **2→6**. All three pinned Liberty files prove X=A;
this is Boolean substitution only and does not qualify delay.

The plan transfers 44 complete original paths, including the four original
Via1 accesses and all three RECT patches, without moving their geometry.
It removes only the old parent Metal3 leaf from (290.400,656.460) to
(292.800,656.460) µm. A new 0.420 µm Metal3 link at x290.400 joins the transferred
branch to the existing child route at y656.040. The original via at y656.460
is retained. Total target vias remain 95. All 13 target terminals remain,
with one connected component per net. Native antenna has zero net/pin findings.
Exactly two wires and four intended terminal connections change; all other
wires, instances, masters, placements, orientations, ports and connections stay
unchanged. Affected component minimum-area checks pass.

The ODB SHA256 is
`4bd7d0624f5d27e0bc90a37239caf195fa88ebb3b128025cd2013cd8d7b93345`.
The fresh `candidate-whole-die.drc` SHA256 is
`628e00ed8d319182ad1d920713fc2ec8f5c15111c5720cb5668a5ab78740fff2`.
Exact native comparison: 206→206, zero additions/removals. Fresh FF/TT/SS
fanout-only checks reproduce 3→2 findings per corner.

An earlier three-load candidate is rejected and preserved in
`.local-cmos5l/fanout-net4896-section-20261027/`. Its native result was also
exact206 and its fanout count improved, but the complete geometric continuity
check exposed a disconnected retained `_30977_/A` branch. It is not an accepted
checkpoint. The corrected four-load experiment starts from the unchanged
original input, not that rejected ODB. Earlier clearance failures and scripts
are retained in the associated section/full-branch map directories.

## fanout4979: use spare capacity on its equivalent upstream signal

Latest bounded output:
`.local-cmos5l/fanout-net4979-upstream-20261027/candidate.odb`.

SHA256: `18fdf391e7a94c8f7594d06c0a376c2e4e585bb5004dddb0911fb088da34c072`.

Fresh report:
`.local-cmos5l/fanout-net4979-upstream-20261027/candidate-whole-die.drc`.

SHA256: `6a5e1756d1568362ba09305e60e330d9db402c673fc6f0653c6b52fe540b13e9`.

Although net4978/net4977 each already have eight inputs, the upstream
`host_interface.config_spi.frame_data[4]` signal has four. The pinned three-corner
Liberty proves fanout4979's BUF-1 is noninverting. Moving its existing two-load
branch (`fanout4977/A` plus `ANTENNA_453/A`) onto that equivalent upstream signal
reduces net4979 **9→7** and raises upstream **4→6**. The diode remains attached
to the same physical branch and equivalent Boolean signal. No cell changes.

The original branch Metal4 column crosses the upstream Metal3 route at
(931.200,469.980) µm. The plan transfers the 23 original branch paths, retains
all original RECTs, and splits only the original Metal4 column: the moved branch
ends at y469.980, the retained parent begins at y470.460. One Via3_XY connects
the transferred branch to the existing upstream Metal3 crossing. The minimum
new parent/child Metal4 gap is 235 nm after via landing geometry. All 15 target
terminals remain in one component per net; minimum-area and native antenna
checks pass. Exactly two wires and two intended terminal connections change;
all unrelated geometry, placement and connectivity remain unchanged.

Fresh fanout-only FF/TT/SS checks reproduce **2→1** findings. Exact full-die native
comparison remains **206→206**, zero additions/removals. The 183 short and
23 spacing markers are unchanged; marker counts are not independent defects.
The original270→206 reduction remains 64 exact marker removals with zero added.

## Remaining fanout and rejected buffer-access plans

The only remaining driver is `_31434_/Y`, net `_06779_`, at 9 against limit8
in each fresh corner. Its seven functional inputs and two antenna diodes have
no existing buffer branch. Read-only topology and route maps are retained in
the section-map and `.local-cmos5l/fanout-06779-buffer-map-20261027/` directories.

The two nearby three-site filler groups can fit INV-1 cells (1.440 µm wide),
but cannot fit BUF-1 (1.920 µm). Two pinned `Y=!(A)` functions would compose to
an identity buffer; two complete three-net path proposals were screened without
mutating an ODB or replacing a filler. The direct plan has 14 blocked shapes,
including net3152/net3122/_23919_ Metal2 and net4031/net4824/net2678 Metal3.
The derived pin-escape/Metal4 plan has 16 blocked shapes, including descriptor
word routes, net6055 and `_05278_`. Exact new paths, proposed cell pins, filler
replacements, terminal moves, function proofs and obstacle rectangles are saved.
The initial Liberty spelling assertion and corrected script are retained too.

A wider read-only placement map covers x1096–1150, y370–430 µm. Its mapped
adjacent filler groups contain no four-site buffer gap. This finite placement
and fixed-neighbor routing screen is not a proof that a physical buffer is
impossible. Do not repeat either rejected route plan or blindly sweep tracks.
A next attempt needs mapped blocking routes for a coupled correction, or a
complete demonstrably clear corridor and legal placement elsewhere. Keep antenna
protection and Boolean equivalence, and reject every new exact native marker.

## Verification boundary and audit

Every successful fanout report reads the exact input/output ODB, pinned FF/TT/SS
Liberty and a byte-identical copy of the original SDC, with no SPEF. The SDC
still sets design max fanout10 and the pinned library supplies the limiting8.
No limits were changed. These reports do not qualify extracted setup, hold,
slew, capacitance, full LVS/DRC or functional timing.

All 27 detached execution/mapping containers finished and their logs, image,
network mode, command, state and IDs are retained in
`.local-cmos5l/fanout-net4896-section-map-20261027/EXECUTIONS.json`.
They used the pinned image, network none, and OpenROAD threads12 where applicable.
Final live host/Docker checks found no active physical run. No duplicate flow
was started. A restricted Python-to-Docker metadata query was denied; the same
read-only evidence capture completed with the required sandbox approval.

Session audit:
`rtk proxy python3 .local-cmos5l/fanout-net4896-section-map-20261027/audit-session.py`

The historical audit's old flow.md/decisions.md hashes are checked against exact
retained pre-append snapshots by `audit-prior-preserved.py`. Historical evidence
and manifests are not modified; the current audit checks live append-only
prefixes and current report hashes separately. A first new helper had a local
variable-name failure before executing the historical audit; its source and
diagnosis are preserved, and the corrected helper passes.

The original fallback verifier passes277 package hashes, fixed6×4/20ns, and its
recorded exact-GDS precheck; --require-ready still fails as expected. Its 428
fanout findings per corner block acceptance under the user's working policy.

Replacement still requires zero fanout, closure of all206 native markers, fresh
extracted FF/TT/SS setup/hold/slew/capacitance, antenna, complete Magic/KLayout DRC
and LVS, final GDS, Tiny Tapeout precheck, functional qualification and an exact
artifact audit. Nothing is promoted. Phase7 remains incomplete.
