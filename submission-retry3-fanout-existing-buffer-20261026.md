# Retry3: bounded existing-buffer fanout correction, 2026-10-26

The independent experimental ECO reduces max-fanout findings **4→3 in fresh
FF/TT/SS fanout-only checks**, while retaining the exact **206-marker native DRC
multiset**: zero additions and zero removals. This is a bounded physical ECO,
not extracted timing or complete signoff. Phase 7 remains incomplete.

## Acceptance requirement

The user instructed: “keep going on, just assume fanout is not accepted”.
Zero max-fanout findings is therefore a required working acceptance gate. This
is an explicit user assumption, not new Jane Street or Tiny Tapeout evidence.
Historical reports retain their original unresolved external applicability and
acceptance boundary. Fanout findings alone do not establish malfunction.

The original submission GDS/package is preserved as recovery evidence. Its
verifier still passes 277 package hashes, fixed 6×4 / 20 ns, and the recorded
exact-GDS precheck. Its 428 fanout findings per corner block acceptance under
this working requirement; package integrity is not readiness.

## Exact inputs and experimental output

Source: `.local-cmos5l/drc-source-pin2412-20261026/candidate.odb`

SHA256: `8ecc47185242e39df54daad65f04dce5b6b42f27634442a26ad2e6bc30101c42`

Separate output: `.local-cmos5l/fanout-cfg31-existing-buffer-20261026/candidate.odb`

SHA256: `3f58cda21db56a198f8449a1cc587b93767125a99d0b9b6f633dd23b8e2936b3`

Fresh full-die native report:
`.local-cmos5l/fanout-cfg31-existing-buffer-20261026/candidate-whole-die.drc`

SHA256: `a146c076f7bc985d8cc20453729a2174c51a1982e0c180865d5f29da8c999146`

The original source ODB/report remain unchanged. No GDS or package was promoted.
The output retains 183 short markers and 23 spacing markers: Metal2 133/20,
Metal3 10/2, Metal4 40/1. Marker counts are not independent defect counts.
Cumulative original270→this206 remains 64 exact markers removed, zero added.

## Physical and connectivity correction

`cfg_status_word[31]` had nine input terminals. Its existing
`eco_fanout_20261020_4` buffer output drove only two antenna diodes. The ECO moves
one functional input, `_30788_/B`, onto that existing buffered branch, reducing
the parent to eight inputs and increasing the child from two to three.

All three pinned Liberty files specify `sg13cmos5l_buf_2` output `X=A`. The
buffer input remains on the parent net. This preserves the Boolean signal value;
it does not qualify propagation delay or extracted timing.

The original Via1 at (295.200,508.620) µm and its original RECT patch transfer
physically unchanged to the buffered net. Only the old root leaf access and
its Via2 at (295.200,509.040) µm are removed. All root Metal3 junctions remain.
A new Metal3 link runs from (292.800,508.620) to (295.200,508.620) µm, with Via2
at both ends. The Metal2 island extends to y509.095 µm to meet minimum area.
Its computed rectangle-union area is **148,900 nm² ≥ 144,000 nm²**.

The guarded ODB comparison proves exactly two changed wires and exactly one
changed terminal connection. Masters, placement, orientation, all block ports,
all other terminal connections and unrelated wire encodings are unchanged.
The original RECT geometry is retained, including the explicitly transferred
patch. No cell, RTL or constraint was changed. All 13 target terminals remain
in the expected connected components: one component per target net, before and
after. Total target vias change 64→65 as planned. Native antenna reports zero
net violations and zero pin violations.

A first implementation attempt stopped at a SWIG wrapper equality guard before
mutation and produced no candidate. Its script, log, status and execution record
are preserved. The second attempt compares stable net names and passes.

## Fanout verification and remaining targets

The fanout check reads the exact baseline/candidate ODBs, the pinned FF/TT/SS
Liberty files and an unchanged byte-for-byte copy of the original SDC. It loads
no SPEF and performs only `report_check_types -max_fanout -violators`. All three
corners reproduce four findings on the baseline and three on the candidate.
The unchanged SDC sets 10 at design scope; the pinned standard-cell library's
`default_max_fanout : 8` supplies the reported limiting value. No limit was
changed. Fresh terminal counts independently agree with these targets.

| Remaining driver | Net | Reported fanout/limit | Existing branch capacity |
|---|---|---|---|
| `_31434_/Y` | `_06779_` | 9/8 | No immediate buffer branch |
| `fanout4896/X` | `net4896` | 9/8 | `eco_fanout_20261020_521_net` has two inputs; `net4895` has eight |
| `fanout4979/X` | `net4979` | 9/8 | `net4978` and `net4977` each have eight inputs |

A complete direct `net4896` sink-transfer plan for `_49208_/A1` was screened
before mutation. Its existing antenna access row y641.340 µm is occupied by
`net5009` on Metal3; its Metal2 access crosses `net3186`. It is rejected, with
full proposed paths and obstacle rectangles retained. Do not repeat it without
including those blocking routes in a coupled correction. No second ODB was made.

The retained retry3 extracted reports also show four fanout findings per corner,
plus electrical/hold failures. They are historical inputs only and do not
qualify this routing-modified candidate.

## Other bounded corridor screens

The exact206 route list was used throughout. An initial 106 existing-endpoint
Metal2-to-Metal3 segment screens found no clear plan. Expanded read-only mapping
includes complete access legs in 46 regions, 7,140 regular shapes and 115 special
shapes; metal-fill enumeration found none. The combined map contains 23,780
regular shapes and 404 special shapes, including the earlier marker windows.

Analytic forbidden-interval screening in finite 4 µm vertical windows finds
50 cases without an admissible band; three junction cases are excluded and two
previously rejected direct-bridge nets are skipped. Four complete coupled
Metal2→Metal3 / blocking-Metal3→Metal4 plans are also rejected before mutation:
`_01415_`/`net2505`, `_15057_`/`net17005`, `net1881`/`net13538`, and
`net356`/`net3540`. Their added Metal4 routes intersect occupied geometry.
These fixed-neighbor, bounded, basic-clearance screens are not native checks,
defect waivers or proofs of impossibility. None produced a routing candidate.

## Evidence and remaining gates

Primary session evidence: `.local-cmos5l/drc-segment-access206-map-20261026/`.
Accepted bounded fanout experiment:
`.local-cmos5l/fanout-cfg31-existing-buffer-20261026/`.
Both retain exact inputs, complete proposals, rejection geometry, area proofs,
execution logs/metadata, native and fanout comparisons, and hashes. Long checks
ran detached, network-disabled, in the pinned image with OpenROAD threads12.

Audit:
`rtk proxy python3 .local-cmos5l/drc-segment-access206-map-20261026/audit-session.py`

The 193 preexisting dirty files are preserved; `flow.md` and `decisions.md` are
appended only. Recovery archive, original GDS/package, failed retry3 evidence and
old packaging PLAN are preserved. No full hardening run was launched or restarted.

Continue from the separate bounded variant only with its explicit one-pin
connectivity change and all preserved source evidence. It still has 206 native
markers and three max-fanout findings per corner. Replacement requires DRC closure,
zero fanout, fresh extracted FF/TT/SS setup/hold/slew/cap checks, antenna, complete
Magic/KLayout DRC and LVS, final GDS, Tiny Tapeout precheck, functional qualification
and an exact-artifact audit. None of those broader obligations is waived.
