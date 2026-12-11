# Native-short/LVS correlation and repair priority — 2026-10-27

The next work is physical connectivity repair. The exact204, zero-fanout
candidate fails LVS, and its native short graph agrees with the LVS failure
in both affected reference-net set and aggregate net deficit.

The fresh native report contains183 short markers naming112 distinct net pairs
and178 distinct nets. The graph has70 connected components. Merging each
component predicts178−70=108 fewer nets. LVS measures51,909 layout nets against
52,017 reference nets: exactly108 fewer. All178 native-short net names exactly
match the178 LVS bad-reference-net names, after removing surrounding whitespace,
the leading Verilog escape and escaped bracket syntax. No functional names are
renamed and no fuzzy matching is used. Both sides have52,847 devices.

This is strong aggregate correlation supporting real connectivity repair. It is
not individual layout-net partition matching, proof that every marker is unique,
or a complete disposition of every native spacing finding. The prior independent
GDS proof of the net129/net14211 conductive overlap remains applicable. The21
native spacing markers remain distinct from the16 KLayout spacing findings.
No specific external zero-native-marker requirement is asserted. The explicit
user working acceptance gate remains zero max-fanout.

Reproducible evidence:
`.local-cmos5l/lvs-native-short-correlation-20261027/CORRELATION.json`.
It includes all70 components, named pairs, exact marker locations and input hashes.
Source ODB SHA256 remains
`3956ef875a559b4a7f685b9a9855836d59a226867a2425739dda2e62f71f3309`.
Native report SHA256 remains
`a3e2c6ef79a08f560944355a8d3a61e3326524b24eb4bbd1c786d2b13cdbeb8f`.
The completed recovery's LVS JSON is read directly and hash-bound. This analysis
does not rerun or modify any physical artifact.

## Next repair sequence

1. Map a small two-net component and all surrounding blockers, then screen a
   complete replacement route before modifying an isolated ODB copy. One target
   for investigation is net1051/net10891: one Metal2 marker at
   (855.260,359.900)–(855.460,360.100)µm. Its size does not establish route
   feasibility; no repair proposal or clear corridor is claimed here. Do not
   repeat the previously exhausted net129/net14211 or _03296_/net1337 screens.
2. Require preserved original terminals/unrelated geometry, area/continuity,
   fresh zero FF/TT/SS fanout and zero added native markers. Export the resulting
   checkpoint and verify measured LVS improvement and no added KLayout findings.
3. Continue until connectivity and layout gates pass; then run fresh extracted
   timing/electrical checks at20ns, remaining antenna/functional checks and
   exact-GDS precheck before considering replacement acceptance.

Actual Docker/process inspection finds the recovery container still running
Magic DRC. It remains separate from the completed failed LVS pipeline. No duplicate
check or new routing candidate is launched in this analysis. Inspect actual state
again before any later launch; do not infer completion from elapsed wall time.

All200 preexisting dirty files, interrupted evidence and prior manifests remain
preserved, with append-only flow.md/decisions.md entries. No RTL, footprint,20ns
SDC, routing or constraints change. No cleanup, push, submission or promotion.
Phase7 remains incomplete. Audit:
`rtk proxy python3 .local-cmos5l/lvs-native-short-correlation-20261027/audit-session.py`.
