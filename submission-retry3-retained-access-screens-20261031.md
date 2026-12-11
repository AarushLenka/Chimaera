# Retry3 retained-access and coupled screens — 2026-10-31

Sixteen complete correction proposals remain incomplete in bounded screens. No
candidate ODB or GDS is created. A separate read-only query of exact197's GDS
confirms a **34,300 nm² conductive overlap between net16508 and net2209** on
Metal2. **No repair is accepted or promoted; Phase 7 remains incomplete.**

## Preserved source and live state

The exact experimental source remains
`.local-cmos5l/drc-454-left-reattach-20261031/candidate.odb`, SHA256
`2080ed10a8052d18a50d63d3075f474c70e64b5e284b74c8e0ace136bf3e8454`.
Its native report SHA256 remains
`3b8da467a76e58691c3d616bcc3565e354ed3495da231149e13fd0ef222088b6`.
Its exported GDS SHA256 remains
`12a8c0bf98a55590da6737301ead2627a02569fbb30a2a96d1e4fa00eb5f7aa3`.

Actual Docker and process inspection finds no active physical job before work.
The latest historical preservation audit passes. A new snapshot records all204
preexisting dirty files and exact flow.md/decisions.md prefixes before new edits.
The historical audit chain is extended with a new adapter; historical hashes and
finalized manifests are unchanged. A nested read-only Docker census at the end
of preparation is sandbox-denied after snapshots and scripts are written. Its
exception is recorded; the one-shot preparation is not rerun. A separate direct
Docker check confirms the idle state before the first detached job.

Main session evidence:
`.local-cmos5l/drc-459-652-map-20261031/`.
`SESSION-DIRECTORIES.json` lists16 new directories. `ATTEMPTS.json` binds every
proposal, removal set, route request, frontier result and preserved partial path.

## Complete maps and failed corrections

Maps include complete original target paths, terminal/pin geometry, vias and raw
wire opcodes, nearby regular routes, transformed cell obstructions and special
geometry. No metal fills are present in the mapped source. All proposals retain
the inherited Metal2–Metal4 range and conservative metal/cut clearances.

The16 complete correction proposals are:

- net459 crossing replacement and net652 opposite-wire replacement.
- net13691 terminal reattachment, its local net3439 coupling, and a different
  full lower-branch net3439 reattachment.
- Full `_18816_` replacement and full `_18807_`/`_18816_` coupling.
- `_15010_` crossing replacement, its `_18347_` coupling, its `_15009_` coupling,
  and a different full `_15010_` replacement coupled with `_15009_`.
- Full `_10023_` replacement.
- net2209 crossing replacement coupled with `_23340_`, then a different full
  `_23340_` replacement.
- net2209 fixed-neighbor search with exact retained-junction coordinates, then
  a component-to-component reattachment search using those coordinates.

Several coupled screens reconnect the first net but cannot reconnect the blocker.
Those partial paths remain evidence, never accepted routes. No ODB is written
from any screen. Independent mutation, native DRC, fanout, extraction and LVS
qualification are consequently not launched for a nonexistent new candidate.

Read-only censuses use the fresh exact197 correlation and exact normalized ODB
names with a uniqueness assertion. They prioritize path complexity and small
two-terminal M3 blockers; they do not establish route feasibility. In particular,
`_15009_` and `_23340_` are mapped completely before coupled screens.

## Search-model limitation and revised model

The inherited visibility model derives coordinates from foreign obstacles and
the two requested endpoints. It omits many exact retained target junctions and
via centers. This can miss access along a narrow retained route. The revised
model explicitly adds those retained target coordinates without relaxing any
clearance, layer constraint or independent acceptance guard. Earlier negative
frontiers remain finite-model results, not physical impossibility proofs.

The revised fixed-neighbor net2209 search reaches its2,000,000-node bound
(2,000,001 expansions), rather than exhausting its frontier. That is a search
limit result, not an impossibility result.

A further read-only decomposition removes proposed net2209 paths43–47 and finds
two retained route/via components. The new multi-source/multi-goal search offers
seven and22 exact M2–M4 endpoint/via-center attachment points in the mapped box.
It exhausts its finite frontier after1,205,723 expansions. It still establishes
no complete correction and no impossibility. Scripts, model-change notes,
component membership and all frontier results are preserved separately.

## Exact-GDS physical evidence

`GDS-CROSSING-2209.json` binds the new independent geometry query to the exact
source ODB, native report, complete target map and exported GDS. Complete named
Metal2 route unions intersect at
(749.660,198.515)–(749.800,198.760)µm, with exact area34,300nm². The entire
intersection is present in actual GDS layer10/datatype0, with zero missing area.

All of this overlap lies on net16508's retained original terminal Via1 Metal2
landing, bbox(749.660,198.515)–(749.860,198.805)µm. Therefore changing only
net16508 path4 cannot remove this short while preserving that terminal via.
net2209 paths43/44 must be separated from the retained landing. This is a
concrete requirement for the next topology, not a claim that any screened
replacement is routable. The two related native markers are not two independent
physical defects. This geometry query is not a new extraction or LVS run.

## Qualification and preservation boundaries

The retained exact197 evidence remains176 native shorts plus21 spacing findings,
zero fanout findings in its recorded FF/TT/SS baseline/candidate checks,
KLayout16, failed LVS with106 net deficit and174 matching affected net names.
No fresh native DRC, fanout, Magic DRC, extraction, timing or LVS result is claimed
in this session. No physical geometry, instance, connection, RTL, SDC,
configuration, cell area,6×4 footprint or20ns clock changes.

Zero max-fanout remains the user's working acceptance policy, not new external
Jane Street/Tiny Tapeout acceptance evidence. Fanout alone does not prove
malfunction. No specific external zero-native-marker requirement is asserted.
The confirmed short, failed LVS and unresolved final-layout spacing remain real
closure obligations.

All27 detached execution containers finish with exit0 and remain retained,
network disabled, using the pinned image
`ghcr.io/librelane/librelane@sha256:d109140b8f17fc54f4fca998beb8124f4949404ec52e339eebd2250854a18b5a`.
CPU limits are2–4; full logs and execution metadata are retained. Successful
screen processes mean the diagnostic completed, not that a route passed.

The new preservation audit checks the204-file snapshot, append-only chronology,
historical chain, all16 failed proposals, absence of new ODB/GDS, source hashes,
GDS crossing proof, execution metadata and sealed evidence. Original fallback,
interrupted/recovery evidence, prior checkpoints and rejected experiments remain
unchanged. No cleanup, commit, push, submission, external message or attribution
occurs.

Continue from exact197. Do not repeat these16 searches unchanged. The next
net2209 topology must preserve net16508's terminal via and reconnect both retained
net2209 components; any freed blocker must also be completely reconnected before
mutation. The revised component router is available, but it is not a route or
acceptance proof. A new candidate still requires independent guards, zero added
native findings, fresh FF/TT/SS zero fanout and exact-GDS LVS improvement with no
added KLayout findings. Final physical closure, extracted20ns timing/electrical,
antenna/functional qualification and exact-GDS precheck remain outstanding.

Audit:
`rtk proxy python3 -B .local-cmos5l/drc-459-652-map-20261031/audit-session.py`.
