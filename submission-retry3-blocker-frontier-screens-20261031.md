# Retry3: blocker-frontier and retained-trunk screens, 2026-10-31

Status: `BOUNDED_SCREENS_INCOMPLETE_EXACT197_PRESERVED`. No candidate was written or promoted. Phase 7 remains incomplete.

This session continued from `submission-retry3-retained-access-screens-20261031.md`. The preceding preservation audit passed before work. The actual dirty set contained 205 files; their hashes and exact `flow.md`/`decisions.md` prefixes were captured before edits in `.local-cmos5l/drc-23340-blocker-frontier-20261031/`. Historical manifests were preserved. The new historical-audit adapter substitutes those exact chronology snapshots only for the preceding report-manifest chronology reads.

## Immutable source and qualification boundary

All new maps and proposals use `.local-cmos5l/drc-454-left-reattach-20261031/candidate.odb`:

| Artifact | SHA256 |
|---|---|
| ODB | `2080ed10a8052d18a50d63d3075f474c70e64b5e284b74c8e0ace136bf3e8454` |
| Native report | `3b8da467a76e58691c3d616bcc3565e354ed3495da231149e13fd0ef222088b6` |
| Exact exported GDS | `12a8c0bf98a55590da6737301ead2627a02569fbb30a2a96d1e4fa00eb5f7aa3` |
| Powered netlist | `4fcb6f04fe06156152cde121e40c05888cd67ad71db487a8ba56b5068d21a7f6` |

These four artifacts remain byte-identical. Their recorded qualification is unchanged: zero FF/TT/SS fanout findings; native 197 (176 shorts and 21 spacing); KLayout 16; GDS-extracted LVS still fails with net deficit 106. The 174 native-short affected net names match the 174 LVS bad-reference names in aggregate. Marker, graph-component and LVS counts are not independent physical-defect counts. This session added no native, KLayout, Magic, LVS, fanout or timing qualification, because no complete correction passed screening and no ODB was created. No extracted 20 ns timing qualification or fresh exact197 Magic DRC exists.

The fixed 6×4 footprint, 20 ns clock, RTL, configuration and SDC remain unchanged. The original submission fallback remains preserved. Zero fanout remains the user's local working gate, not new external acceptance evidence or proof of malfunction. Zero native markers is not asserted as an external Tiny Tapeout requirement.

## Mapping and diagnostics

The first diagnostic materialized the preceding partial net2209 proposal as a fixed obstacle, then traced `_23340_`'s finite search frontier. It exhausted 416,019 nodes. Observed nearby barriers included net12872 on M3, net519/net1336 on M4, and the proposed net2209 route itself. Complete routes, terminals, pins, vias, transformed cell obstructions, ordinary routes and special geometry were mapped for those neighbors and additional local blockers. A second map added net1246, net5025 and net1287 after tracing net7542. Unsupported path opcodes and metal fill were absent from the maps.

The net7542 diagnostic reached M3 near (753.510,199.500) µm, with the proposed `_23340_` row occupying its westward corridor. Net1246 blocked an M4 lift; net1293, net12872, net16508, `_06418_` and net5025 also appeared in recorded blocking queries. These are observations from rejected queries, not proof that each net must be rerouted. Query frequencies do not rank necessary repairs.

A separate remaining two-net component, net147/net345, was selected directly from exact197 `CORRELATION.json`. Their native M4 crossing is near (739.100,414.220)–(739.300,414.420) µm. Complete target routes and terminals were mapped. The net147 notch map was expanded to include its full original M4 trunk endpoints at (739.200,392.280) and (739.200,424.620) µm. A final frontier diagnostic identified `_07848_`'s M3 route near y=413.700 µm as one nearby barrier; its complete route was then mapped before a coupled screen.

All proposal searches retained the existing 210 nm M2–M4 metal and 220 nm cut clearance model, technology vias, and M2–M4 transit restriction. The obstacle-derived coordinate grid included retained target junctions and via centers. No track sweep, constraint relaxation or partial ODB write was performed.

## Ten complete-correction proposals screened

Each row describes the whole correction requested, even where the sequential search stopped before routing every net. Partial paths remain evidence only. Full requests, removed path indices, prespecified paths, node counts and hashes are in `ATTEMPTS.json`.

| Proposal directory under `.local-cmos5l/` | Distinct topology | Failed reconnection |
|---|---|---|
| `drc-2209-23340-7542-coupled-20261031` | Replace net7542 M2 accesses and M3 span, retaining terminal Via1s | net7542; 55,230 nodes |
| `drc-2209-23340-7542-access-20261031` | Keep both net7542 M2 accesses and Via2s; replace only M3 span | net7542; 507,099 nodes |
| `drc-2209-23340-7542-1246-coupled-20261031` | Also free net1246 M4 path56; require its complete reconnection | net7542; 1,037,017 nodes; net1246 request not reached |
| `drc-2209-23340-1336-coupled-20261031` | Keep net7542; free net1336 horizontal M4 path81 | `_23340_`; 461,229 nodes |
| `drc-2209-23340-1336-bend-20261031` | Free the complete net1336 M4 bend, paths57/81 | `_23340_`; 478,647 nodes |
| `drc-2209-23340-12872-coupled-20261031` | Free net12872 M3 path13 | `_23340_`; 416,160 nodes |
| `drc-2209-23340-12872-reserved-20261031` | Reserve earlier net2209 route so it cannot consume the freed M3 corridor | net12872; 839,462 nodes |
| `drc-147-345-map-20261031` | Replace complete net345 horizontal M4 path177 | net345; 1,143,666 nodes |
| `drc-147-notch-map-20261031` | Replace net147 path26 with both original trunk tails plus a complete local detour | net147; 472,327 nodes |
| `drc-147-07848-coupled-map-20261031` | Also free `_07848_` M3 path51; retain its vias and require reconnection | net147; 628,732 nodes |

The reserved-net2209 variant is useful negative evidence: `_23340_` did reconnect in 237,019 nodes, but net12872 could not. The whole correction therefore remained unacceptable. Similarly, the first three proposals reconnected net2209 and `_23340_` but could not reconnect net7542.

All ten screens ended `BOUNDED_CORRIDOR_INCOMPLETE_NO_MUTATION`. Finite frontier exhaustion is not an impossibility proof. None reached the independent complete-route guards, ODB creation, native DRC or layout export. Some copied preparation scripts retain an old informational `_09232_` print label; their actual input, request and result JSON identify the nets above.

## Preservation and next work

The new session retains 14 directories, ten rejected proposals, three frontier diagnostics, and 18 completed/stopped containers. All containers used the pinned LibreLane image `ghcr.io/librelane/librelane@sha256:d109140b8f17fc54f4fca998beb8124f4949404ec52e339eebd2250854a18b5a`, no network, four CPUs and 8 GiB memory. Timestamped full logs and execution metadata were captured without deleting containers or prior artifacts. All 205 preexisting dirty files are preserved, with only authorized chronology appends; the additional root report makes the dirty set 206 files.

Main evidence:

- `PRESESSION-FILES.json`, `PRIOR-AUDIT.json`, `audit-prior-preserved.py`
- `SESSION-DIRECTORIES.json`, `ATTEMPTS.json`, `FRONTIERS.json`
- `EXECUTIONS.json`, `execution-logs/`
- `EVIDENCE-HASHES.json`, `REPORT-HASHES.json`, `RESULT.json`
- `audit-session.py`, `audit.log`, `AUDIT.json`

Read-only preservation verification:

```sh
rtk proxy python3 -B .local-cmos5l/drc-23340-blocker-frontier-20261031/audit-session.py
```

Do not rerun the one-shot capture helper or repeat these unchanged proposals. The next repair needs a different complete topology: either preserve net7542's usable corridor while reconnecting `_23340_`, or map and screen another small exact197 connectivity component. A future net147 attempt must account for the observed M3 access barriers; merely removing `_07848_` path51 was insufficient. Keep exact197 as the isolated experimental source. Require continuity, terminal/unrelated-geometry preservation, area and cut-spacing guards, zero added native findings, fresh zero-fanout corner checks, and actual exported-GDS LVS improvement with no added KLayout findings before accepting another bounded checkpoint. Extracted timing/electrical, remaining antenna/functional checks, final DRC/LVS and exact-GDS precheck remain subsequent closure obligations.
