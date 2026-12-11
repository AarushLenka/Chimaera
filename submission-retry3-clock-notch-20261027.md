# Retry3: zero fanout and 204 native markers, 2026-10-27

Fresh full-die native DRC improves **206→204**, removing two exact Metal2
same-net spacing markers and adding none. Fresh FF/TT/SS fanout-only checks
remain **zero in every corner**. This is a bounded physical checkpoint, not
signoff; Phase 7 remains incomplete.

The zero-fanout requirement remains the user's working acceptance assumption,
not new Jane Street/Tiny Tapeout evidence. Fanout alone does not prove malfunction.
The fixed 6×4 footprint, 20 ns clock, RTL and constraints remain unchanged.

Candidate: `.local-cmos5l/drc-clock-notch-20261027/candidate.odb`.

SHA256: `3956ef875a559b4a7f685b9a9855836d59a226867a2425739dda2e62f71f3309`.

Fresh full-die report: `candidate-whole-die.drc` in the same directory.

SHA256: `a3e2c6ef79a08f560944355a8d3a61e3326524b24eb4bbd1c786d2b13cdbeb8f`.

The exact source is the retained zero-fanout candidate in
`fanout-06779-west-identity-notch-20261027/`, ODB SHA256
`97c7edb4d1bb70ab83023517c7df7ab977396aec9e1908a408b15bbbbfbaaaf0`.
Its report, rejected 207-marker predecessor and all earlier evidence are retained.
The source audit and the original fallback's 277-hash verifier pass before work.

## Measured clock-jog notch

A read-only exact-source map inventories 502 regular route/pin/obstruction shapes
and six special-wire shapes across three regions. No dbFill objects exist.
Evidence: `.local-cmos5l/drc-self-spacing-map-20261027/`.

The `clknet_0_clk` jog has a real 50×45 nm gap at
(733770,179855)–(733820,179900) DBU. A single Metal2 RECT at
(733770,179655)–(734020,180100) DBU fills that gap. Exact rectangle partitioning
proves **2,250 nm² actual added metal union**, zero removed union. The patch
overlaps the existing connected jog; it creates no isolated metal island or
smaller component. Nearest mapped foreign Metal2 clearance is 375 nm, exceeding
the 210 nm screen. No cuts or vias are added or moved.

The encoder appends the patch and preserves the entire original clock-wire opcode
prefix byte for byte. Independent candidate readback confirms that only this wire
changes. All original route/via/RECT geometry, all unrelated wire encodings,
special wires, instances, masters, origins, orientations, placement status,
connections and block ports remain unchanged. No functional cell moves.

The two exact removed markers are Metal2 spacing on `clknet_0_clk`:
(733770,179855)–(733970,179900) and
(733770,179855)–(734020,179900) DBU. The full-die native comparison has zero
additions. The original270→204 multiset comparison removes 66 exact markers and
adds none; marker counts are not independent defect counts.

The other mapped same-net marker regions, net1433 and net2651, remain covered by
their own existing metal. Their old redundant-RECT diagnostic is preserved; it is
not repeated or claimed as a physical repair. Neither net changes here.

## Checks and qualification boundary

Target continuity retains all nine clock terminals and 51 via groups in one
component, with shape count454→455. Native antenna reports zero net and pin
violations. Native placement exits0. Read-only VPWR/VGND connectivity passes on
both hash-bound baseline and candidate. Independent readback invariants pass.

Fresh fanout-only OpenSTA reads both exact ODBs, pinned FF/TT/SS libraries and
the byte-identical original SDC; no SPEF is read. All six baseline/candidate
corner reports have zero findings. SDC max fanout10 and effective library limit8
remain unchanged. The clock-metal change has no extracted timing qualification:
neither the earlier timing reports nor Boolean substitution proof qualify its RC.

Remaining native breakdown: 183 shorts and21 spacing markers. Metal2 has
133 shorts/18 spacing, Metal3 has10/2, and Metal4 has40/1. Full Magic/KLayout
DRC/LVS, fresh extracted FF/TT/SS setup/hold/slew/capacitance, final antenna
qualification, GDS, Tiny Tapeout precheck, functional qualification and an
exact-artifact audit remain required before replacement acceptance.

Nine detached network-disabled jobs finish with exit0 in the pinned image
`ghcr.io/librelane/librelane@sha256:d109140b8f17fc54f4fca998beb8124f4949404ec52e339eebd2250854a18b5a`.
Execution metadata and logs are retained in the mapping directory. Host process
and Docker checks after completion find no active physical run. No full hardening
or extraction flow is restarted.

## Preservation and next work

All196 preexisting dirty files are preserved, with append-only flow.md and
decisions.md entries. The previous zero-fanout report and finalized manifests
remain unchanged. The historical-audit adapter reads the exact before snapshots
only for its two chronology-hash checks; the new audit separately checks live
append-only prefixes and current report hashes.

`RESULT.json`, `FINAL-STATUS.json` and `CURRENT-STATUS.json` record
`BOUNDED_ZERO_FANOUT_NATIVE204_PASS_NOT_SIGNOFF`, promoted=false. The original
fallback package, recovery archive, rejected variants and all earlier checkpoints
remain intact. No cleanup, commit, push, submission, external message or
attribution was performed.

Audit:
`rtk proxy python3 .local-cmos5l/drc-self-spacing-map-20261027/audit-session.py`.

Continue from this exact204 candidate. The `_03296_`/net1337 geometry is unchanged,
so its two retained fixed-neighbor failures remain applicable as bounded screens.
Do not repeat either unchanged search or the rejected direct Metal3 lift. A new
attempt needs a mapped complete coupled correction, including blocker replacement
routes, or a demonstrated clear complete alternative. No impossibility is claimed.
