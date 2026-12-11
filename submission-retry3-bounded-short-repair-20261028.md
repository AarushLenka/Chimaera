# Retry3 bounded short-repair investigation — 2026-10-28

Recovery diagnostics are complete. **Magic reports34 spacing findings; LVS remains failed.** Five complete-route searches and one measured layer-transfer proposal fail their bounded screens. No repair ODB or replacement GDS is created, and no candidate is promoted. Phase7 remains incomplete.

## Completed recovery

Container `chimaera-native204-recovery-20261027` exited0 at `2026-10-27T16:21:06.722156122Z`. Fresh inspection finds it stopped. Magic has a completed `01-magic-drc/state_out.json`, a nonempty report, and metric `magic__drc_error__count=34`. The report lists30 M2.b and4 M3.b coordinate findings. These are checker findings, not34 independent physical defects. Magic's34 and KLayout's16 are separate deck results; no rule-equivalence or defect-count equivalence is claimed.

The completed LVS failure remains52,847 devices on each side,51,909 layout nets versus52,017 reference nets,108 net difference and109 aggregate errors. Successful worker/container exits establish diagnostic completion, not physical acceptance. Original interrupted evidence and recovery checkpoint manifests remain untouched. A new `RECOVERY-COMPLETION.json` separately seals completed Magic files and statuses; `EXECUTIONS.json` records the terminal recovery state.

## Complete target maps and failed screens

The session baseline contains201 preexisting dirty files. Main evidence is `.local-cmos5l/drc-1051-connectivity-map-20261027/`; auxiliary maps are `.local-cmos5l/drc-147345-map-20261027/` and `.local-cmos5l/drc-582630-map-20261028/`. Each map inventories regular routes, pins, transformed cell obstructions and special wires in its stated regions, plus complete original target paths, wire opcodes, terminal geometry and vias. The first map has6,149 regular/pin/obstruction shapes; the other two have4,047 and2,630 respectively. Special-wire evidence is stored separately and included in every screen.

All searches use obstacle-derived visibility coordinates, both Manhattan directions on Metal1–Metal4, all mapped regular via variants, conservative metal clearance180nm on M1/210nm on M2–M4 and220nm cut clearance. They preserve fixed foreign geometry. These are finite conservative models, not native DRC or impossibility proofs. No partial route is accepted.

| Complete proposed connection | Expanded nodes | Result |
| --- | ---: | --- |
| Entire net10891 between unchanged M2 landings |304,050|Finite frontier exhausted |
| net1051 former branch, M2 (854400,350700)→(854400,361620) DBU |745,353|Finite frontier exhausted |
| net1051 antenna branch reattached to retained M4 (842400,349860) |436,904|Finite frontier exhausted |
| net345 M4 crossing section between its original endpoints |196,547|Finite frontier exhausted |
| net147 M4 section (739200,405000)→(739200,424620) |448,671|Finite frontier exhausted |

Read-only removal checks also establish that the proposed removed net345 crossing section separates terminals into two components, and the former net1051 branch separates `ANTENNA_562/A` from the remaining seven terminals. Simple deletion would therefore disconnect required original terminals. No deletion or wire mutation is performed.

A read-only census maps79 markers in two-net groups to their target route shapes. None touches an encoded RECT patch, so no patch-trimming repair is proposed from that census. This is neither a full-design repair nor proof that the routes cannot be improved.

For net582/net630, a complete local replacement lifts net630's short M3 vertical jog onto M4, preserving the original terminals and Via1/Via2 geometry. Independently screened M3 access pads have minimum210nm clearance. **The M4 route and both M4 via landings overlap the existing VPWR strap** at (761830,3560)–(763930,707080) DBU. `PROPOSAL.json` therefore rejects the complete proposal before ODB mutation. Checking only regular signal routes would have missed this blocker; special-wire geometry is mandatory. Preserve this rejected proposal and do not repeat it unchanged.

## Preservation and remaining work

Exact source ODB SHA256 remains `3956ef875a559b4a7f685b9a9855836d59a226867a2425739dda2e62f71f3309`; native report SHA256 remains `a3e2c6ef79a08f560944355a8d3a61e3326524b24eb4bbd1c786d2b13cdbeb8f`. The source remains the unpromoted204-marker, zero-fanout bounded checkpoint. Existing fanout-only evidence is retained; no fresh STA or extracted timing is claimed because no ODB changes. Original fallback, interrupted runs, rejected candidates, reports and manifests remain preserved. No cleanup, commit, push, submission, external message, RTL change, constraint relaxation, cell move or footprint change occurs. The footprint remains6×4 and clock20ns.

Zero max-fanout remains the user's working policy, not new external acceptance evidence; fanout alone does not prove malfunction. No specific external zero-native-marker requirement is asserted. Actual shorts, failed LVS and final-layout spacing findings still prevent physical acceptance.

Next work needs a mapped coupled correction or a demonstrated different complete topology. For net1051/net10891, retain the complete terminal maps and measure additional blockers before proposing changes: the reset landing has net114 on M3 at its Via2-access height, net179 to its west, and the existing net1051 M2 path around it. The five preserved fixed-neighbor searches must not be repeated unchanged. The net630 M4 lift needs a different topology or a complete coupled correction; the VPWR strap is fixed. No clear corridor is established for any of these next proposals.

Only after a complete proposal passes independent geometry/connectivity/area guards may an isolated ODB be written. Require preserved terminals/unrelated geometry, fresh FF/TT/SS zero fanout and zero added native markers, then measured GDS-based LVS improvement and no added KLayout findings. Final closure still requires fresh extracted20ns FF/TT/SS timing/electrical, antenna/functional qualification and exact-GDS precheck.

Audit: `rtk proxy python3 -B .local-cmos5l/drc-1051-connectivity-map-20261027/audit-session.py`.
