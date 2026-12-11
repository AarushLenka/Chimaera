# Retry3: coupled-route screens, 2026-10-27

The accepted bounded checkpoint remains **204 native markers and zero
FF/TT/SS max-fanout findings**. This continuation creates no repair ODB and
claims no marker reduction. Complete detour searches and two measured coupled
pin-access proposals fail their pre-mutation screens. All evidence is retained.

The exact source is `.local-cmos5l/drc-clock-notch-20261027/candidate.odb`,
SHA256 `3956ef875a559b4a7f685b9a9855836d59a226867a2425739dda2e62f71f3309`.
Its full-die report SHA256 is
`a3e2c6ef79a08f560944355a8d3a61e3326524b24eb4bbd1c786d2b13cdbeb8f`.
The source audit passes before work and is verified again through the historical
preservation adapter. Its six zero-fanout reports are retained, not rerun here.

Zero fanout remains the user's working acceptance requirement. It is not new
Jane Street/Tiny Tapeout evidence and does not establish malfunction by itself.
Fixed 6×4/20 ns, RTL, constraints, placement and all prior physical artifacts remain
unchanged. Phase 7 is incomplete: the 204 native markers and extracted timing,
electrical, full DRC/LVS, GDS, precheck and functional qualification remain open.

## Complete detours at net129/net14211

Map: `.local-cmos5l/drc-net129-coupled-map-20261027/`.
The exact source is mapped over (259,288)–(273,303) µm, including 1,118 regular
route/pin/obstruction shapes and 90 special-wire shapes. No dbFill objects exist.
Complete paths for net129, net14211, net1131 and the blocking ECO net are retained.
The earlier rejected same-row Metal3 bridge is not repeated.

The finite visibility model uses explicit via geometry, Metal2–Metal4, 5 nm
coordinates, 200 nm wire width, 210 nm basic metal and 220 nm cut clearance,
fixed foreign geometry and a (260,289)–(272,302) µm routing window.

| Screen | Retained endpoints (µm) | Model | Expanded nodes | Grid |
| --- | --- | --- | ---: | --- |
| net14211 complete U replacement | (264.480,296.310)→(266.400,296.520), Metal2 | Preferred directions | 12,990 | 1183×1218×3 |
| net129 complete branch replacement | (264.960,294.000)→(265.440,296.520), Metal2 | Preferred directions | 61,037 | 1179×1214×3 |
| net129 same endpoints | As above | Both Manhattan directions on each layer | 121,133 | 1179×1214×3 |
| Coupled net129/net1131 plan | net129 as above; net1131 endpoints (264.050,295.680)→(266.895,295.680), Metal3 | Both Manhattan directions; only the selected net1131 dogleg removed in the model | 119,918 | 1174×1214×3 |

All four exhaust their finite frontier without a complete route. The coupled
screen fails on its first net129 route; the required net1131 replacement is
therefore not reached. No partial plan is accepted. The model retains every
unselected path, pin and special-wire obstacle. Allowing nonpreferred segments
changes the search model only; existing routed paths already use such segments.

These results are **not impossibility proofs or native DRC evidence**. They do
not exclude other endpoints, larger mapped windows, other topology or complete
corrections involving more blockers. The route requests, selected path indices,
obstacles, scripts, results and execution logs are preserved. Do not rerun these
unchanged requests as a new repair attempt.

## Coupled B/D access proposals at _41706_

Map: `.local-cmos5l/drc-15096-access-map-20261027/`.
The exact source is mapped over (896,167)–(908,179) µm: 1,064 regular shapes and
three special-wire shapes. It retains full paths and pins for `_15096_` (B),
`_15097_` (C), net1445, plus complete supplemental `_15098_` (D) and `_18433_`
blocker paths. The earlier net1445 bridge and sampled search are not repeated.

The first proposal leaves B/C source vias and pins fixed, moves the B Metal2
column from x902.880 to902.595 µm, and moves the D column/access from x902.400
to902.185 µm. This would separate B from the fixed C access by 210 nm and retain
210 nm between B and D. The shifted D Metal1 landing extends 90 nm left of its
pin while retaining positive overlap; its nearest mapped foreign Metal1 gap is
305 nm. This is a geometric proposal, not qualified cell access.

`COUPLED-PROPOSAL.json` rejects it: the new D column and landing have only
60/65 nm Metal2 clearance to `_18433_`, against the 210 nm screen. No mutation,
area qualification or native DRC test follows this failed guard. This proposal
addresses the two B/C short markers only; it does not resolve the separate
`_15096_`/net1445 crossing and spacing group.

The second proposal includes the complete `_18433_` replacement: shorten its
left Metal2 run, move its column and Via2 from x901.920 to901.770 µm, and extend
its connected Metal3 run left by150 nm. All its original terminal accesses remain.
`THREE-NET-PROPOSAL.json` rejects four added shapes before mutation. The nearest
gaps are 125/130 nm to net2073 on Metal2 and 75/120 nm to net475 on Metal3, all
below210 nm. No new ODB is written.

`COLUMN-BOUNDS.json` records the specific straight-column conflict. With fixed C,
B's center must be at most902595 DBU; D then needs at most902185. Keeping the
original `_18433_` access instead requires D to be at least902335. Moving that
blocker left requires its center at most901770, but net2073 and net475 require
at least901855 and901905 respectively for this via orientation. These bounds
reject this proposal family, not every physical correction.

A next attempt must include complete routes for the additional blockers, change
the topology/access plan with measured clearance, or investigate another cluster.
Do not apply either rejected proposal or repeat an earlier occupied bridge.

## Preservation and audit

All197 preexisting dirty files remain; flow.md and decisions.md receive append-only
entries. Older reports, finalized manifests, rejected variants, the original
277-hash fallback package and recovery evidence remain unchanged. The historical
audit uses before snapshots only for the two chronology report-hash reads;
the live prefix and current report-hash checks are separate.

Ten detached jobs finish with exit0 using the pinned network-disabled image
`ghcr.io/librelane/librelane@sha256:d109140b8f17fc54f4fca998beb8124f4949404ec52e339eebd2250854a18b5a`.
OpenROAD mapping jobs use12 threads. Logs and execution metadata are retained in
the net129 mapping directory. Final host/Docker checks find no active physical run.

Audit: `rtk proxy python3 .local-cmos5l/drc-net129-coupled-map-20261027/audit-session.py`.
The new status is `READ_ONLY_COUPLED_SCREENS_REJECTED_NO_MUTATION`, promoted=false.
There is no new native report, fanout STA, extraction, full flow, GDS, cleanup,
commit, push, submission, external message or attribution in this continuation.
