# Retry3 coupled physical-short repair — 2026-10-28

One named crossing is repaired in an isolated, unpromoted checkpoint. Fresh native DRC improves204→200 with zero added markers; exact-GDS LVS improves its net deficit108→107, and the two repaired net names disappear from the bad-reference-net set. **LVS still fails; Phase7 remains incomplete.**

## Exact improved checkpoint

Directory: `.local-cmos5l/drc-1313-2538-10859-map-20261028/`.

- `candidate.odb` SHA256: `394d2a27feb073115325b5ecf0997abd1b8526727552abe24f390ce83b0c1ae9`.
- `candidate-whole-die.drc` SHA256: `551ceff05bfc145d4037299b655931eb75623ac4e23b11ec3bd3f28222c9a9e3`.
- `01-klayout-streamout/tt_um_chimaera.gds` SHA256: `457cd055e72a4bf1ecf5f4050f682282962fff5b488fcab60bb0f301a90c3577`.
- Powered netlist SHA256 remains `4fcb6f04fe06156152cde121e40c05888cd67ad71db487a8ba56b5068d21a7f6`, byte-identical to the exact204 export.
- Status: `BOUNDED_ZERO_FANOUT_NATIVE200_LVS_IMPROVED_NOT_SIGNOFF`; promoted=false.

The source remains the preserved exact204 ODB, SHA256 `3956ef875a559b4a7f685b9a9855836d59a226867a2425739dda2e62f71f3309`. No fallback or prior candidate is overwritten.

## Complete coupled correction

The net1313/net2538 crossing lies on Metal4 around (532.700,120.100)–(532.935,120.300)µm. Complete net1313/net2538 paths and terminals were mapped with surrounding regular routes, pins, transformed cell obstructions and special wires. A fixed-neighbor complete route failed. Additional complete net10859/net1411 maps then exposed the blocking Metal3 access.

The final correction changes only net1313 and net10859. It replaces net1313's original Metal4 path70 with a complete Metal3 crossing and two Via3 landings. It replaces net10859 paths6/12 with complete Metal2 access, a Via2 landing and the retained original eastern Metal3 suffix. The unused original net10859 Via2 path17 is removed to avoid leaving an orphan58000nm² Metal3 cap. All original terminals are retained. net2538, net1411, all other raw encoded wires, cells, masters, placements, orientations, pin connections, ports and special wires remain identical after ODB serialization/readback.

New signal routing stays within the inherited Metal2–Metal4 range. The original resolved configuration and SDC remain byte-identical. All four mapped nets retain one geometric component, both before and after. Every final Metal2–Metal4 component meets the pinned technology's0.144µm² minimum-area guard. Exact metal union changes by+0.2457µm² in total; cell area and the fixed6×4 footprint do not change. The clock remains20ns.

## Fresh bounded and layout evidence

| Check | Result |
| --- | --- |
| Whole-die OpenROAD native DRC |204→200; four exact Metal4 short markers removed, zero added |
| Cumulative original native comparison |270→200;70 exact markers removed, zero added |
| Remaining native breakdown |179 shorts+21 spacing: M2 133+18, M3 10+2, M4 36+1 |
| Fresh baseline/candidate FF/TT/SS fanout-only |Zero findings in all six checks; SDC max10/effective library8 unchanged |
| Native antenna |Zero net and pin violations |
| Placement and read-only VPWR/VGND connectivity |Pass |
| Exact GDS stream-out |Every LEF cell has matching GDS; exported artifacts hash-bound |
| KLayout DRC |16→16; exact geometric finding comparison adds zero;14 M2.b+2 M3.b |
| GDS geometry |All new route/via rectangles present with zero missing area; two measured Metal4 break boxes contain zero metal |
| GDS-based extraction/Netgen LVS |Layout nets51909→51910; reference52017 unchanged; deficit108→107; aggregate errors109→108 |
| LVS devices |52847 layout and52847 reference; zero device difference/unmatched devices, property failures or unmatched pins |
| Exact bad-reference-net comparison |178→176; only net1313 and net2538 removed, zero added names |

The two measured Metal4 break boxes are (532.485,120.100)–(532.700,120.300)µm and (532.935,120.100)–(533.145,120.270)µm. Both are empty in the exported GDS. Complete final named ODB routes for net1313/net2538 have zero same-layer overlap on Metal2/3/4. Their new route/via shapes are present in that exact GDS. The extracted LVS change independently supports the repaired crossing.

Remaining179 native short markers form111 distinct pairs over176 nets and69 graph components. Their predicted net reduction176−69=107 matches the measured LVS deficit107; all176 affected net names exactly match the remaining176 LVS bad-reference-net names. This is aggregate correlation, not individual extracted-layout-net partition matching. Four removed markers describe this crossing; marker counts, graph counts and LVS errors are not independent physical defect counts.

KLayout options remain no_recommended=1, deep mode and12 threads. Magic extraction uses actual GDS with MAGIC_EXT_USE_GDS=true and MAGIC_EXT_ABSTRACT=false. Its zero illegal-overlap count and successful process exits do not establish correct connectivity: Netgen still reports “Netlists do not match.” No fresh Magic DRC was run on this200-marker candidate; the prior204 candidate's completed Magic34 result does not transfer.

## Preserved rejected work

The session began with202 preexisting dirty files and snapshots of both chronology files. Main session evidence is `.local-cmos5l/drc-1051-coupled-20261028/`. The completed recovery container was already stopped; the original interrupted container, its58 evidence files and historical manifests remain unchanged.

Complete net114/net179 blocker maps were made around net1051/net10891. An initial two-net complete corridor used Metal1 transit, outside the inherited signal-routing range. Its isolated ODB SHA256 `5d4f53cc6bfc59a26f1bcb4b9758d2c69edbb02470be2fe91fa627278973934a` is retained and rejected. Fresh native DRC independently rejected it:204→206, one short marker removed but three findings added (one spacing and two minimum-area). No GDS or fanout qualification is claimed for that rejected ODB.

Subsequent complete Metal2–Metal4 screens were unsuccessful: net10891/net114; the same coupling with net179's full local vertical branch freed; net10891 retaining its right-hand access with net114 rerouted; and net1051's complete antenna reattachment coupled with net114 access replacement. The fixed-neighbor net1313 crossing screen also failed before the final mapped coupled correction succeeded. All finite search frontiers, partial unaccepted paths, scripts and failed attempts are retained. None is an impossibility proof. Do not repeat these screens unchanged.

A read-only census tested116 complete short-touching path deletions. Five preserved all terminals and remaining shapes in one component, but their same-layer conductive overlap with the foreign net was unchanged; all five were rejected as repairs. No deletion candidate was written from that census. `ATTEMPTS.json` retains the initial pre-mutation API failure and the improved proposal's area/bounds guard corrections. No old finalized evidence was rewritten.

## Remaining obligations

Zero max-fanout remains the user's working acceptance policy, not new external Tiny Tapeout/Jane Street evidence. Fanout alone does not prove malfunction. No specific external requirement for zero fresh OpenROAD markers is asserted. Remaining physical shorts, failed LVS and final-layout spacing still prevent acceptance.

Use the exact200 ODB only as the next bounded experimental source, retaining the204 source and this entire lineage. Repair remaining real shorts with complete mapped routes, exact preservation guards, zero fresh FF/TT/SS fanout and zero added native findings; require actual exact-GDS LVS improvement and no added KLayout findings at bounded checkpoints. No routing/electrical timing qualification transfers from the fallback. After routing/connectivity/layout closure, perform fresh extracted20ns FF/TT/SS setup/hold/slew/cap/electrical qualification, final-layout DRC/LVS, antenna/functional qualification and exact-GDS precheck before considering promotion.

No RTL change, clock/constraint relaxation, footprint expansion, cleanup, commit, push, submission or external message occurred. No candidate is promoted. Preservation audit: `rtk proxy python3 -B .local-cmos5l/drc-1051-coupled-20261028/audit-session.py`.
