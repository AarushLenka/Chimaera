# Congested-cluster diagnosis — 2026-10-26

**The verified experimental checkpoint remains at 213 fresh native DRC markers.**
This continuation produces read-only maps and rejected route plans, with no ODB
edit, candidate, marker reduction, extraction or signoff run. Phase 7 remains
incomplete. There is no basis to restart a full flow from these results.

The exact source remains
`.local-cmos5l/drc-remaining-notches-area-20261026/candidate.odb`, SHA256
`8e0d331a0f7136817f58eaeee677a9fc4d2a91f302f45db2a7bf468cdb761022`.
Its fresh `candidate-whole-die.drc` is still the current repair list. It has 184
short and 29 spacing markers, not independent defect counts. The prior native
checkpoint audit passes; this diagnosis does not add new signoff qualification.

## Current Metal4 crossing occupancy

Mapped three current clusters covering fifteen exact Metal4 short markers:
net459/net652, net1313/net2538, and net1159 against event_match and
eco_load_20261017_42_net. The map includes 1,432 regular route/pin/obstruction
shapes and seven special-wire shapes. OpenDB metal-fill enumeration is available
and reports no dbFill objects; instance obstructions and special power geometry
remain included. No power, cell placement or layer limit is changed.

Straight Metal3 replacement bands are occupied. A finite measured-obstacle search
also finds no fixed-neighbor path in each requested window, with 200 nm wires,
210 nm basic metal clearance and 220 nm basic cut clearance, Metal2 through
Metal4 only, and explicit via enclosure geometry. Sampled grids, chosen ports,
fixed neighbors and limited windows restrict the result. Conditional technology
rules and complete physical signoff are outside this model. These are not
physical impossibility proofs or native DRC results.

| Target | Search grid | Visited nodes | Result |
| --- | --- | ---: | --- |
| net652 | [190, 218] | 1186 | No path in bounded model |
| net1313 | [189, 218] | 2079 | No path in bounded model |
| net1159 | [213, 218] | 294 | No path in bounded model |

The historical event_match bridge at y167.580 microns was already blocked by
_18408_; it is not retested as a physical candidate. Inspection also shows that
net459 continues through y179.480 microns: that jog is not a free wire endpoint
around which net652 could simply detour in Metal4.

Evidence: `.local-cmos5l/drc-m4-crossings-map-20261026/`.

## Local lineage and source-access alternative

A separate pass0 map, hash-bound to
`f97089890cd8f48555b92c744d0517fddf578c7ae91a660cbd4f45d85057f0f0`,
contains 971 regular and
5 special shapes. Pass0 has no
markers for net459/net652 or net1313/net2538, versus four per pair currently.
Their old local Metal3 bridge fragments are now occupied by net1904 and net10859,
respectively. Both local-reuse proposals are rejected before mutation. No whole
wire is restored, and the earlier rejected net2519 rollback is not repeated.

The source-access map contains 321 regular shapes and
3 special shapes. A specific
net1313 plan would extend its existing Metal3 source row and move its Via3 to the
right-hand Metal4 column. Exact added-union screening finds occupied net680 and
net495 geometry, including a coincident net495 Via3. The plan is rejected before
mutation; lower marker totals are neither measured nor inferred.

Evidence: `.local-cmos5l/drc-m4-lineage-map-20261026/` and
`.local-cmos5l/drc-m4-source-map-20261026/`.

## Current Metal3 access clusters

Mapped net13691/net1858 and _18825_/net863, including 493 regular shapes and
4 special shapes. Four guarded
bridge patterns are rejected by exact added-metal/via clearance screening:

| Plan | Measured blocking geometry |
| --- | --- |
| net13691 Metal4 bridge with a 0.1449 square-micron Metal3 island patch | net1881 occupies its Metal4 column |
| net13691 Via2 relocation and Metal2 vertical | net3439 occupies the proposed Metal2 route |
| _18825_ Metal2 bridge | net1092, net2127, and net863 landing clearance |
| _18825_ Metal4 bridge | eco_routed_fanout_20261020_11_net and net863 landing clearance |

The Metal3 island patch is included in the rejected Metal4 plan so an isolated
via landing would not be mistaken for an area-qualified route. No physical test
is launched for any plan with measured foreign occupancy. These screens do not
prove that a coupled correction is impossible.

Evidence: `.local-cmos5l/drc-m3-access-map-20261026/`.

## Preserved state and next obligation

All eight detached map executions exit zero in network-disabled containers pinned
to `ghcr.io/librelane/librelane@sha256:d109140b8f17fc54f4fca998beb8124f4949404ec52e339eebd2250854a18b5a`,
OpenROAD `dcf36133a369abc8f3c5e5738cd4d82e4903c0e0` and PDK source record
`IHP-Open-PDK 2bbec755dc67ca3db0261c3d6163e15735d66710`.
Technology is read from the hash-bound ODB. Scripts, occupancy, via shapes,
requests, search results, exact rejected geometry, logs, execution metadata and
payload manifests are preserved. Run `audit-diagnosis.py` in the primary map
directory for a read-only evidence and preservation audit.

All 190 preexisting dirty files are preserved; flow.md and decisions.md receive
only chronological appends. The original GDS, recovery archive, source ODB and
pass0 ODB remain hash-verified. The original submission package is unchanged;
its unresolved fanout applicability/acceptance does not establish malfunction
or mandatory repair. Fixed 6×4/20 ns, RTL, constraints and the old-v2 packaging
target remain unchanged. No full hardening, extraction, package promotion, push,
submission or external message occurs.

The next physical test needs a complete coupled plan that includes the blocking
routes or a demonstrated clear access corridor at another current cluster. Keep
the unchanged 213-marker ODB as the current experimental checkpoint. Any candidate
still needs preserved unrelated geometry/placement/connections and fresh checks
over its complete affected route area with no added violations. A replacement
requires DRC closure, fresh extracted FF/TT/SS timing/electrical, antenna,
complete Magic/KLayout DRC and LVS, final GDS, Tiny Tapeout precheck and an exact
artifact audit before promotion. Original fallback acceptance remains separate.
