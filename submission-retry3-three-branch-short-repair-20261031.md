# Retry3 three-branch physical-short repair — 2026-10-31

The net454/net4985 crossing is repaired in a new isolated checkpoint. Fresh native DRC improves200→197 with zero added markers. Exact-GDS LVS improves the net deficit107→106 and removes exactly net454/net4985 from the bad-reference-net set. **LVS still fails; Phase7 remains incomplete. No candidate is promoted.**

## Exact checkpoint

Directory: `.local-cmos5l/drc-454-left-reattach-20261031/`.

- Status: `BOUNDED_ZERO_FANOUT_NATIVE197_LVS_IMPROVED_NOT_SIGNOFF`; promoted=false.
- `candidate.odb` SHA256: `2080ed10a8052d18a50d63d3075f474c70e64b5e284b74c8e0ace136bf3e8454`.
- `candidate-whole-die.drc` SHA256: `3b8da467a76e58691c3d616bcc3565e354ed3495da231149e13fd0ef222088b6`.
- `01-klayout-streamout/tt_um_chimaera.gds` SHA256: `12a8c0bf98a55590da6737301ead2627a02569fbb30a2a96d1e4fa00eb5f7aa3`.
- Powered netlist SHA256: `4fcb6f04fe06156152cde121e40c05888cd67ad71db487a8ba56b5068d21a7f6`, byte-identical to the source export.

The exact200 source remains `.local-cmos5l/drc-1313-2538-10859-map-20261028/candidate.odb`, SHA256 `394d2a27feb073115325b5ecf0997abd1b8526727552abe24f390ce83b0c1ae9`. Its GDS SHA256 remains `457cd055e72a4bf1ecf5f4050f682282962fff5b488fcab60bb0f301a90c3577`. Earlier204/206 checkpoints, rejected ODBs, original fallback, interrupted/recovery runs and all manifests remain preserved.

## Complete correction

The shared Metal4 geometry is around (909.020,172.540)–(909.700,172.740)µm. Removing the crossed net454 paths separates three groups of original terminals. A valid repair therefore needs all three branches reconnected.

Only net454 changes. Original paths54/55/58/60 are replaced with a complete lower Metal4 detour and an upper Metal2–Metal4 reattachment to its existing trunk. The lower detour joins the original Via3 at (910.055,172.620)µm. The upper route also reuses that original via instead of adding a near-duplicate cut. All original vias and all six original net454 terminals remain. Six new pinned technology vias are added: two Via2 and four Via3. net4985 and the mapped small blocker `_03423_` remain byte-identical, as do every unrelated raw wire, cell/master/placement/orientation/connection, port and special wire after ODB serialization/readback.

Complete target paths, original terminals/pins/vias, surrounding regular routes, transformed cell obstructions and special geometry are mapped before mutation. The final independent screen passes37 proposed route/via shapes against foreign geometry, full target connectivity, same-net cut spacing, mapped-area bounds and the0.144µm² per-layer component-area guard. All new signal routing stays in inherited Metal2–Metal4. Resolved configuration and20ns SDC remain byte-identical. Exact metal union increases3.713225µm²; cell area and the fixed6×4 footprint do not change. No extracted timing number is claimed for the longer route.

## Fresh checks

| Check | Result |
| --- | --- |
| Whole-die OpenROAD native DRC |200→197; three exact Metal4 short markers removed, zero added |
| Cumulative original native comparison |270→197;73 exact markers removed, zero added |
| Remaining native findings |176 shorts+21 spacing: M2 133+18, M3 10+2, M4 33+1 |
| Baseline/candidate FF/TT/SS fanout-only |Zero findings in all six fresh checks; SDC max10/effective library8 unchanged |
| Native antenna |Zero net and pin violations |
| Placement and read-only VPWR/VGND connectivity |Pass |
| Exact GDS stream-out |Matching GDS for every LEF cell; exact ODB/DEF/netlists/GDS bound by export hashes |
| KLayout DRC |16→16; exact semantic edge-pair comparison adds/removes zero findings;14 M2.b+2 M3.b |
| GDS geometry |All37 proposed shapes present with zero missing area; three separating Metal4 break regions become empty |
| GDS extraction/Netgen LVS |Layout nets51910→51911; reference52017 unchanged; deficit107→106; aggregate errors108→107 |
| LVS devices |52847 layout/reference; zero device difference, unmatched devices, property failures or unmatched pins |
| Exact bad-reference-net comparison |176→174; only net454/net4985 removed; zero added names |

The three Metal4 break boxes, in DBU, are:

- `[909500,172100,909700,172540]`
- `[909020,172740,909220,177100]`
- `[909700,172540,909910,172740]`

Their source-GDS metal areas are88000,872000 and42000nm²; all become zero in the exact candidate GDS. Complete final named net454/net4985 route unions have zero same-layer overlap on Metal2/3/4. These geometric checks and the extracted LVS improvement independently support the repaired connectivity.

The remaining176 native short markers describe110 distinct pairs over174 nets and68 graph components. Predicted net reduction174−68=106 matches the measured LVS deficit106. All174 native-short net names exactly match the174 LVS bad-reference-net names, using only established whitespace/Verilog escape normalization. This remains aggregate correlation, not individual extracted-layout-net partition matching. Marker counts, graph counts and LVS errors are not independent physical defect counts.

KLayout options remain no_recommended=1, deep mode and12 threads. Magic extraction uses actual GDS, MAGIC_EXT_USE_GDS=true and MAGIC_EXT_ABSTRACT=false. Its zero illegal-overlap metric and successful process exit do not establish correct connectivity: Netgen still says “Netlists do not match.” No fresh Magic DRC or SPEF/extracted timing qualification exists for this197-marker checkpoint. The old204 Magic result does not transfer.

## Preserved investigation and guards

The session starts with203 preexisting dirty files and exact chronology snapshots. Fresh audit passes and Docker has no active run before work starts. A later service interruption does not restart the detached checks; actual process/container state is inspected before continuation.

Twenty-two complete replacement proposals are screened. Twenty-one remain incomplete: fixed-neighbor `_09232_`, its net151 coupling, net363, seven other horizontal M4 crossing paths, three opposite crossing wires, three net554/net2536 topologies, two net1442/`_15019_` topologies, net376/net1114, `_05326_`, and the initial net454/`_03423_` coupling. Partial paths are retained but never accepted or written to ODB. These finite frontier results are not impossibility proofs; do not repeat them unchanged.

A read-only census prioritizes small two-terminal M3 blockers. Its first attempt stops on normalized-versus-ODB escaped net spelling; the preserved second version uses exact established normalization with a uniqueness assertion. It identifies `_03423_`. Its coupled correction cannot reconnect the blocker, but complete maps expose a different attachment through net454's existing trunk, leaving `_03423_` untouched.

Two preliminary independent guards reject the successful topology before ODB mutation: a lower via landing misses foreign M3 spacing by10nm, and a proposed tail Via3 violates same-net cut spacing to a retained original via. The final proposal replaces the lower landing with an M4 detour and reuses the original tail via. Every script/version/rejection remains retained. No rejected ODB is created in this session.

Main session evidence: `.local-cmos5l/drc-09232-447-map-20261031/`. All30 pinned network-disabled execution containers and their logs are retained; only the initial census exits nonzero. Full layout/review logs are captured after sandbox authorization. Empty placeholders from the earlier blocked capture remain preserved separately. All physical checks finish; no container remains running at seal time. No cleanup, commit, push, submission, external message or attribution occurs.

## Remaining obligations

Zero max-fanout is the user's working acceptance policy, not new external Tiny Tapeout/Jane Street evidence. Fanout alone does not prove malfunction. Zero OpenROAD markers is not asserted as a specific external acceptance requirement. Remaining real shorts, failed LVS and final-layout spacing require further closure.

Use the exact197 ODB only as the next bounded experimental source, preserving all earlier checkpoints. Select another remaining connectivity group from its fresh CORRELATION.json, map complete blockers and screen a complete correction before mutation. Require preserved terminals/unrelated geometry, zero fresh FF/TT/SS fanout, zero added native findings, no added KLayout findings and actual exact-GDS LVS improvement. After routing/connectivity/layout closure, perform fresh extracted20ns FF/TT/SS timing/electrical checks, remaining antenna/functional qualification, final-layout DRC/LVS and exact-GDS precheck before considering promotion.

Preservation audit: `rtk proxy python3 -B .local-cmos5l/drc-09232-447-map-20261031/audit-session.py`.
