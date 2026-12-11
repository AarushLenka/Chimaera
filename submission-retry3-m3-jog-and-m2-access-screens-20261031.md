# Retry3: M3-jog and M2-access repair screens, 2026-10-31

Status: `BOUNDED_SCREENS_REJECTED_OR_INCOMPLETE_EXACT197_PRESERVED`. No new ODB/GDS, accepted repair or promotion. Phase7 remains incomplete.

Continued from `submission-retry3-blocker-frontier-screens-20261031.md`. Live container state was empty and its preservation audit passed. Before edits, the actual dirty set of 206 files and exact current chronology prefixes were snapshotted in `.local-cmos5l/drc-582-630-map-20261031/`. The new historical-audit adapter substitutes those before snapshots only for historical report-manifest chronology reads. No finalized historical manifest was rewritten.

## Exact source remains unchanged

All maps and screens use `.local-cmos5l/drc-454-left-reattach-20261031/candidate.odb`.

| Artifact | SHA256 |
|---|---|
| ODB | `2080ed10a8052d18a50d63d3075f474c70e64b5e284b74c8e0ace136bf3e8454` |
| Native report | `3b8da467a76e58691c3d616bcc3565e354ed3495da231149e13fd0ef222088b6` |
| Exact exported GDS | `12a8c0bf98a55590da6737301ead2627a02569fbb30a2a96d1e4fa00eb5f7aa3` |
| Powered netlist | `4fcb6f04fe06156152cde121e40c05888cd67ad71db487a8ba56b5068d21a7f6` |

The recorded source evidence remains native197 (176 shorts +21 spacing), zero FF/TT/SS fanout findings, KLayout16, and failing GDS-extracted LVS with net deficit106. No new native/fanout, layout, extraction or timing qualification was run or claimed for a routing-modified candidate: no complete correction passed screening and no candidate was created. Exact197 still lacks extracted20ns timing qualification and fresh Magic DRC.

Fixed6×4/20ns, RTL, SDC/configuration, cells/placements, submission fallback and all earlier experiments remain preserved. Zero fanout remains the user's working gate, not new external acceptance evidence or proof of malfunction. Zero native markers is not asserted as an external Tiny Tapeout requirement. Marker, component and LVS counts are not independent defect counts.

## Confirmed physical crossing and mapped barriers

The exact197 correlation report selected net582/net630, a remaining two-net component with one M3 short marker. Complete target routes, raw wire encodings, terminals, pins/vias, transformed obstructions, ordinary geometry and special geometry were mapped. A later map added complete net498, `eco_coupled_20261020_9_net` and reader words[495] routes. No unsupported route opcodes or metal fill were present.

Read-only KLayout geometry proof confirms a positive **40,000nm²** conductive overlap of the complete named M3 route unions at DBU `[762140,208220,762340,208420]`, entirely present in exact197 GDS. This is a200×200nm crossing near(762.240,208.320)µm. `GDS-CROSSING-582-630.json` binds ODB/GDS/native-report/map hashes. `GDS-LAYER-MAP.json` binds the pinned map establishing Metal3 net geometry on GDS30/0. This is actual layout overlap evidence, not new LVS or an individual extracted-layout-net partition proof.

Net630 path86 is the crossing M3 jog between(762.240,207.900) and(762.240,208.740)µm. Its direct M2 replacement overlaps net498. A direct M4 replacement misses M3 spacing to the existing ECO net's Via2 cap; offsetting the landings then exposes the inherited VPWR M4 strap `[761830,3560,763930,707080]`. Both failures remain recorded. The strap was never modified. Coupled net498 hypotheses therefore tested M2 replacements, including a version reusing net630's existing upper M2 tail and Via2.

The opposite net582 correction retained both tails of original M3 path25 and sought a complete detour around the jog. Mapping was expanded to `[714000,192000,778000,224000]` so the full original long-span endpoints and retained tails were covered. The two retained full-net components were computed with terminals and via connectivity. Their in-box attachment sets contained one left-component point and five right-component points, including the existing M3/M4 trunk at x772.320µm.

## Fourteen screens, with all rejections preserved

Five complete manual proposals failed independent foreign-clearance guards before ODB creation. Nine bounded route searches failed to produce a complete correction. The search variants below share some physical hypotheses; they are not fourteen distinct physical defects or fourteen independent topology proofs.

| Directory under `.local-cmos5l/` | Whole correction or search | Result |
|---|---|---|
| `drc-582-630-map-20261031` | net630 path86 to M2, both existing M3 tails retained | Guard: M2 overlaps net498, gap−205nm |
| `drc-630-m4-jog-20261031` | net630 path86 to M4 | Guard: M3 landing gap190nm to ECO Via2 cap, requires210nm |
| `drc-630-m4-offset-jog-20261031` | Offset M4 landings to clear neighboring M3 caps | Guard: M4 landing overlaps VPWR strap, gap−535nm |
| `drc-630-complete-access-screen-20261031` | Replace complete net630 M3 access paths85/86/87 | Finite frontier exhausted,1,479,931 expansions |
| `drc-630-498-coupled-screen-20261031` | Reserved bent M2 net630 route plus complete net498 paths98–102 replacement | net498 frontier exhausted,266,767 expansions; reserved net630 also independently rejected near `_20415_` |
| `drc-630-498-reuse-tail-screen-20261031` | Reuse original net630 upper M2 tail/Via2, with one new lower Via2; reconnect net498 completely | Reserved new-shape foreign clearances pass conditionally; net498 frontier exhausted,265,768 expansions |
| `drc-582-opposite-notch-map-20261031` | Replace net582 path25 with retained original tails and complete fixed-end detour | Two-million-node limit reached |
| `drc-582-component-reattach-20261031` | Attach anywhere in recorded retained component junction sets | Two-million-node limit reached |
| `drc-582-component-reverse-search-20261031` | Reverse component attachment sets; weighted A* priority, weight3 | Eight-million-expansion limit reached |
| `drc-582-component-closed-search-20261031` | Same reverse finite graph, expand each node at most once | Finite frontier exhausted:1,170,086 discovered and uniquely expanded nodes |
| `drc-1582-m3-span-20261031` | net1582 M2 path38 lifted to M3 | Guard: M3 overlaps net577 |
| `drc-708-m3-span-20261031` | net708 M2 path90 lifted to M3 | Guard: M3 landing overlaps net582 Via3 cap |
| `drc-1582-complete-span-screen-20261031` | Complete replacement of net1582 path38 | Finite frontier exhausted,1,236,813 expansions |
| `drc-708-complete-span-screen-20261031` | Complete replacement of net708 path90 | Finite frontier exhausted,819,526 expansions |

Negative guard gaps flag overlap; they are not overlap dimensions. The closed-set variant prevents repeated node expansion under the inconsistent weighted heuristic. It is a proposal-search method with no shortest-path or signoff claim. Its unique-node count is explicitly recorded; the earlier weighted expansion count is not a distinct-node count. No search failure establishes physical impossibility. Metal/cut clearances, technology vias, mapped area and M2–M4 transit restrictions were unchanged throughout.

The separate M2 groups came directly from exact197 correlation: net1582/net1834 near(886.080,187.740)µm and net621/net708 near(902.400,199.500)µm. Their complete four-net map covers `[870000,172000,918000,216000]`. Nearby ordinary M3 blockers were observed as net577, net582, `_20359_` and net2513. A future coupled attempt needs complete target routes and terminals for any newly changed blocker; observed query geometry alone is insufficient.

No screen produced `PROPOSAL.json` or reached ODB creation. Five guard containers intentionally exited1 on actual clearance assertions; all other execution containers exited0. Copied preparation scripts retain an old informational `_09232_` print label; input/request/result JSON identifies the actual targets. A read-only reserved-clearance calculation initially failed on tied dictionary values in `min`; its corrected result and error note are preserved. No proposal or source was altered by that helper failure.

## Preservation and remaining work

The session retains16 directories and19 stopped containers. All used the pinned LibreLane image `ghcr.io/librelane/librelane@sha256:d109140b8f17fc54f4fca998beb8124f4949404ec52e339eebd2250854a18b5a`, no network and four CPUs. Ordinary checks used8GiB; the two larger reverse searches used16GiB. Full timestamped logs, expected exit codes, raw assertions, requests, map data and hashes are retained. No cleanup was performed.

The new audit preserves all206 preexisting dirty files, both chronology prefixes, the historical audit chain and all four exact197 artifact hashes. The new root report makes207 dirty files. `flow.md` and `decisions.md` are append-only. Evidence in the main session includes `PRESESSION-FILES.json`, `PRIOR-AUDIT.json`, `SESSION-DIRECTORIES.json`, `ATTEMPTS.json`, `GUARD-REJECTIONS.json`, `EXECUTIONS.json`, `EVIDENCE-HASHES.json`, `REPORT-HASHES.json`, `RESULT.json`, `audit.log` and `AUDIT.json`.

Read-only audit:

```sh
rtk proxy python3 -B .local-cmos5l/drc-582-630-map-20261031/audit-session.py
```

Do not rerun one-shot capture/seal helpers or repeat these unchanged screens. Exact197 remains the next isolated experimental source. A new repair needs a different complete mapped blocker topology or a previously untried small connectivity group. Retain all terminals and unrelated geometry; require area/continuity/cut-spacing guards, zero added native findings and fresh zero-fanout corners, then exact exported-GDS LVS improvement with no added KLayout findings. Extracted FF/TT/SS20ns timing/electrical checks, remaining antenna/functional qualification, final DRC/LVS and exact-GDS precheck remain unmet closure obligations. No promotion; Phase7 incomplete.
