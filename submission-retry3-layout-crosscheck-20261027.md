# Exact204 layout cross-check — active checkpoint, 2026-10-27

The zero-fanout candidate has **16 KLayout DRC findings**, and one native
cross-net crossing is independently confirmed in its exported GDS. It is not a
replacement submission. Magic DRC and GDS extraction/LVS remain pending at this
checkpoint; the detached worker continues without further input.

## Exact inputs and export

Directory: `.local-cmos5l/native204-layout-crosscheck-20261027/`.

Source: `.local-cmos5l/drc-clock-notch-20261027/candidate.odb`, SHA256
`3956ef875a559b4a7f685b9a9855836d59a226867a2425739dda2e62f71f3309`.
Its fresh native report SHA256 remains
`a3e2c6ef79a08f560944355a8d3a61e3326524b24eb4bbd1c786d2b13cdbeb8f`:
204 markers, comprising 183 shorts and 21 spacing findings. Counts are not
independent defect counts. Retained FF/TT/SS fanout-only results are zero; no new
STA or timing qualification is claimed here.

OpenROAD exports DEF and both ordinary and powered Verilog directly from this
ODB. KLayout stream-out reports matching GDS cells for every LEF cell. Export:
`01-klayout-streamout/tt_um_chimaera.gds`, SHA256
`b64ac1d3092ff3ad06e6e2829e6febc6ccc2e7e056df97f42aa10f43ea5e3b95`.
The powered netlist SHA256 is
`4fcb6f04fe06156152cde121e40c05888cd67ad71db487a8ba56b5068d21a7f6`.
INPUTS.json and EXPORT-HASHES.json bind the export and byte-identical 20 ns SDC.
The fixed 6×4 footprint and source ODB remain unchanged.

## Measured findings

Pinned KLayout DRC completes with 14 M2.b and two M3.b spacing findings. All
16 items are in the top cell and touch or overlap a same-layer native marker
bounding box. KLAYOUT-NATIVE-SPATIAL.json retains their edge pairs and associations.
This is spatial association, not rule equivalence or a connectivity proof.
The inherited deck options remain `no_recommended=1`, `run_mode=deep`, 12 threads.
No thresholds or existing physical constraints are relaxed.

A separate read-only KLayout geometry query confirms the specific native
net129/net14211 crossing at (265.820,295.100)–(266.020,295.300) µm on Metal2,
GDS layer10/datatype0. The named route rectangles are respectively
(265.820,294.320)–(266.020,296.620) and
(264.380,295.100)–(266.500,295.300) µm. Both complete rectangles are covered
by the exported GDS metal, with zero missing area. Their intersection has
40,000 nm² positive area: a 200×200 nm conductive overlap of distinct ODB nets.
GDS-CROSSING.json binds this result to the exact GDS and retained source map.
This confirms one physical short; it is not full LVS or disposition of all183
native short markers. KLayout spacing DRC does not flag this crossing as a short.

Zero fresh native markers has not been established as a specific external
Tiny Tapeout requirement. The user's explicit working gate remains zero
max-fanout; that assumption is not external acceptance evidence. The measured
spacing findings and confirmed crossing nevertheless prevent physical acceptance
of this candidate. Uncorroborated native findings are not automatically waived.

## Active run and remaining work

Container: `chimaera-native204-layout-crosscheck-20261027`, image
`ghcr.io/librelane/librelane@sha256:d109140b8f17fc54f4fca998beb8124f4949404ec52e339eebd2250854a18b5a`,
network disabled, limited to12 CPUs. Initial host/Docker checks found no active
physical run before launch. CHECKPOINT-EXECUTION.json records the active Magic
DRC process; an empty unfinished report is not a zero result.

worker.py queues GDS-based Magic extraction and Netgen LVS after Magic DRC.
Extraction explicitly reads this GDS (`MAGIC_EXT_USE_GDS=true`, abstract=false);
LVS uses the regenerated powered netlist including the fanout ECOs. Each
diagnostic is recorded independently, allowing LVS to run after a measured DRC
failure. It does not route, change RTL, extract timing parasitics, or promote.

On continuation, first inspect actual live state and STATUS.json. Do not launch
a duplicate. When this worker exits, capture logs/metadata with the one-shot
capture-execution.py only if EXECUTION.json does not yet exist, inspect all
results and exceptions, then append a completion report and a separately sealed
audit. The active checkpoint manifests must remain unchanged. Full extracted
FF/TT/SS timing/electrical, antenna qualification, functional checks, precheck and
external acceptance remain separate obligations. Phase7 is not complete.

All198 preexisting dirty files and the historical audit chain are preserved;
flow.md and decisions.md receive append-only entries. Original fallback package
verification passes277 hashes and its recorded exact-GDS precheck; its428 fanout
findings per corner do not pass the user's zero-fanout assumption. No cleanup,
commit, push, submission, external message or attribution occurs.

Checkpoint audit:
`rtk proxy python3 .local-cmos5l/native204-layout-crosscheck-20261027/audit-session.py --checkpoint`.
The checkpoint seals only completed/static evidence; active worker status and
unfinished diagnostic outputs are deliberately outside that manifest.
