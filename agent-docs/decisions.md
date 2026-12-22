# Chimaera decisions

## 2026-09-22 — Rename project from ChronoWeave to Chimaera

**Context:** The project name was changed by the owner.
**Decision:** Use `Chimaera` in project documentation and `tt_um_chimaera` as the Tiny Tapeout top-level module name.
**Alternatives considered:** Keeping the old name would leave repository metadata and implementation instructions inconsistent.
**Consequences:** Documentation, metadata, and the template testbench now use the new project name; no hardware behavior was changed.
**Status:** confirmed by Hausen

## 2026-09-28 — Close the Phase 5 human DSL checkpoint

**Context:** The Phase 5 implementation requires a human-authored DSL program
to compile successfully, not only compiler fixtures written during development.
Hausen wrote `examples/phase5/hausen_pulse.chi` and compiled it with a 50 MHz
clock and explicit `uio[0]`/`uio[1]` bindings. The compiler produced two states,
CRC32 `31d7d3a7`, two loader descriptors, and CRC16 `6886`.
**Decision:** Accept the human DSL usability gate and close the Phase 5
compiler/loader checkpoint. Track the handwritten source and leave its
reproducible compiler outputs ignored and local.
**Alternatives considered:** Reusing an existing example would not demonstrate
that the DSL is usable by the project owner. Committing generated binaries and
manifests would add stale build outputs without adding source-level intent.
**Consequences:** Phase 6 feature work may begin. The current 128-bit descriptor
ABI remains unchanged until the mutation/fault-injection encoding and control
interface are explicitly chosen.
**Status:** confirmed by Hausen

## 2026-09-22 — Use a descriptor-driven Phase 2 UART slice

**Context:** Phase 2 needs to prove one reaction cell, the shared execution path,
and UART TX/RX before committing to the final compiler-visible instruction
encoding.
**Decision:** Build a parameterized reaction cell whose active event, deadline,
sample, and pin-action fields are locally stored. Use a separate temporary UART
descriptor decoder and a shared shift/count engine. A synchronized event commits
the already-decoded action one clock later. Use a 50 MHz clock, 16 clocks per UART
bit for simulation, `uio[0]` for Port A RX, and `uio[1]` for Port A TX.
**Alternatives considered:** Hard-wiring a UART controller would violate the
programmable architecture; freezing a packed microinstruction format now would
prematurely constrain the Phase 5 compiler before Phase 3 area data exists.
**Consequences:** The fast path is generic and its fixed reaction latency is
directly testable. The UART descriptor decoder and 16-cycle divisor are temporary
Phase 2 program/configuration choices, not the final program-memory encoding.
**Status:** proposed

## 2026-09-22 — Phase 3 synthesis checkpoint

**Context:** Phase 3 requires an early area/timing check before adding the second reaction cell or additional protocols.
**Decision:** Keep the Phase 2 one-cell UART slice unchanged after synthesis. Local Yosys synthesis reports 488 generic cells for `tt_um_chimaera` (including submodules); the technology-specific Tiny Tapeout/IHP hardening run for commit `6800e58` also completed successfully at the configured 20 ns clock period. Record the generic count as a directional baseline, not as an IHP cell-area equivalent.
**Alternatives considered:** Proceeding directly to Phase 4 without a synthesis checkpoint would hide area growth; reporting the generic Yosys count as a physical IHP area would be misleading.
**Consequences:** The Phase 2 architecture has a small enough generic baseline to continue, and the official hardening flow has exercised the real PDK before adding scope. A future checkpoint must compare against the technology-mapped IHP report/artifact when it is available locally.
**Status:** confirmed by Hausen

## 2026-09-22 — Phase 4 two-cell protocol checkpoint

**Context:** Phase 4 requires the second reaction cell and I2C/SPI coverage while preserving the fixed-latency reaction path and the open-drain safety property.
**Decision:** Keep cell 0 as the UART context and use cell 1 as a Port B protocol context selected by the temporary `ui_in[1:0]` bootstrap strap (`00` = I2C, `01` = SPI, `10`/`11` = disabled). The temporary I2C program accepts write address `0x42` and one data byte; the temporary SPI mode-0 program captures one command and returns `0x3c`. Both descriptor sources feed one execution-engine instance. I2C output enable is clamped to low-only, and SPI MISO is released when synchronized CS is high.
**Alternatives considered:** Adding separate fixed UART/I2C/SPI hardware blocks would violate the chosen generic descriptor architecture. Implementing the full host loader before the second-cell checkpoint would mix Phase 5 scope into the required Phase 4 area experiment. A compile-time protocol choice would not exercise a reusable second context.
**Consequences:** The Phase 4 demonstrations are deterministic and testable, and Port B pin ownership is now explicit. The bootstrap selector and fixed demo values are temporary and must be replaced or confirmed when the Phase 5 loader is designed; they are not claimed as the final v1 configuration interface.
**Status:** proposed

## 2026-09-22 — Make cocotb bus writes phase-safe

**Context:** The RTL and gate-level cocotb jobs failed when I2C/SPI helpers assigned to DUT inputs after awaiting `ReadOnly`; cocotb correctly rejected those writes as occurring outside a writable simulator phase.
**Decision:** Enter `ReadWrite` before every I2C/SPI bus assignment and before reset input setup/release, while retaining `ReadOnly` for output checks after settling clocks.
**Alternatives considered:** Removing `ReadOnly` would hide the scheduling boundary and make checks race-prone. Moving all checks to arbitrary delays would be less explicit and less portable between RTL and gate-level simulators.
**Consequences:** The same testbench can drive RTL and gate-level DUTs without illegal-phase writes; CI must rerun to confirm both jobs pass.
**Status:** confirmed by Hausen

## 2026-09-22 — Keep reusable cocotb drive helpers writable

**Context:** The first phase-safety repair still ended the I2C/SPI drive helpers in `ReadOnly`, so a caller's next `ReadWrite` caused an illegal backward phase transition.
**Decision:** Drive helpers enter `ReadWrite` only for assignments and return after `ClockCycles`; callers enter `ReadOnly` immediately before each output observation.
**Alternatives considered:** Re-entering `ReadWrite` from every caller would still fail if the helper had already entered `ReadOnly`. Removing output synchronization would reintroduce read races.
**Consequences:** Helper composition is legal under cocotb 2.0, and output checks remain deterministic for RTL and gate-level simulations.
**Status:** confirmed by Hausen

## 2026-09-22 — Phase 4 generic synthesis checkpoint

**Context:** The second reaction cell and two protocol descriptor sources needed an area-growth measurement before higher-level transducer features.
**Decision:** Record the full generic Yosys hierarchy count as 1,747 cells, compared with the Phase 3 baseline of 488 cells. Treat both as technology-independent directional counts; do not infer IHP physical area or routing margin from them.
**Alternatives considered:** Reporting only local top-level cells would hide the cost of the reaction cells and shared engine. Calling the generic count an IHP area number would be misleading because the technology mapping and place-and-route report are not present locally.
**Consequences:** The design remains far below the rough 24,000-cell competition ceiling as a generic estimate, but the 3.6x growth is large enough that the next real-PDK hardening run is required before Phase 5/6 scope is added.
**Status:** proposed

## 2026-09-23 — Accept the Phase 4 CI checkpoint

**Context:** Phase 4 could not close until the repaired cocotb suite and the real-PDK workflow both passed with the two-cell UART/I2C/SPI design.
**Decision:** Accept commit `7a0f415` as the Phase 4 checkpoint. Its six RTL cocotb tests pass, and the Tiny Tapeout workflow passes precheck, IHP hardening, gate-level simulation, and viewer generation. The bootstrap protocol selector and fixed demo values remain temporary Phase 4 mechanisms to be replaced in Phase 5; this decision does not freeze a loader or microcode encoding.
**Alternatives considered:** Keeping Phase 4 open after both simulation and real-PDK CI passed would add no new evidence and would delay the specified compiler phase.
**Consequences:** Phase 5 may begin from a verified hardware baseline. The exact descriptor encoding and host-loader command format still require a separate confirmed design decision before compiler binaries and loader RTL are coupled to them.
**Status:** confirmed by Hausen

## 2026-09-23 — Stage Phase 5 behind a versioned host IR

**Context:** Phase 5 needs a parser, proof checker, compiler, and reference model, but the packed descriptor-memory layout and SPI-like loader command ABI have not been confirmed. Coupling the first parser directly to an unreviewed hardware format would make both sides expensive to change.
**Decision:** Start Phase 5 with a dependency-free Python front end and a deterministic `chimaera-host-ir-v1` object explicitly marked as not chip-loadable. Require compile-time logical-to-physical pin bindings, make the first declared state the entry state, and use `mutation <name> for <protocol>` / `contract <name> for <protocol>` for unambiguous attachment. Edge-wait states may sleep without a timeout, but states with no event/timeout and level-sensitive cycles are rejected as unbounded busy loops.
**Alternatives considered:** Freezing a packed descriptor format immediately would decide memory width, transition encoding, and loader complexity without an area comparison. Emitting only an unchecked syntax tree would not exercise the proof-carrying-microcode claims. Requiring timeouts on idle edge-wait states would waste descriptors and conflate safe sleeping with active looping.
**Consequences:** Parser, safety-checker, artifact, and reference-model behavior can now be tested independently of loader RTL. The object cannot yet be loaded on-chip; shared-engine schedulability, mutation/contract lowering, randomized test generation, the packed ABI, and the loader remain open before Phase 5 can close.
**Status:** confirmed by Hausen

## 2026-09-23 — Use 32 fixed-width descriptors for the first loader checkpoint

**Context:** The architecture's 128-descriptor memory was explicitly a synthesis starting point. A runtime-writable 128-bit-wide standard-cell memory synthesized to 8,743 generic cells at 32 entries, 17,232 at 64 entries, and 34,203 at 128 entries; the Phase 4 design was already 1,747 generic cells before loader, trace, fault, and contract logic.
**Decision:** Use 32 entries × 128 bits for the first production compiler/loader ABI. Keep one-cycle indexed descriptor reads and five-bit state IDs; have the compiler reject post-lowering programs above 32 states. Write each descriptor as eight 16-bit host-interface words and keep the host object marked non-loadable until the exact bit packing is verified against RTL.
**Alternatives considered:** Sixty-four fixed entries preserve timing but leave little directional area margin. The original 128-entry starting point exceeds the rough raw cell budget under standard-cell inference. A compact variable-length 16-bit stream saves bits for simple states but adds pointer storage, variable decode/re-arm latency, and scheduler proof complexity.
**Consequences:** Fixed read latency and the current five-bit RTL IDs are preserved, while v1 programs receive a real 32-state limit. Full-program lowering, generic synthesis, and IHP place-and-route must validate that the remaining state and area margins are sufficient; failure reopens compact encoding rather than silently increasing depth.
**Status:** confirmed by Hausen (delegated implementation choice for the 24-tile budget)

## 2026-09-23 — Freeze the loader ABI and use pending-first descriptor rearm

**Context:** The accepted 32-entry depth still needed exact field positions, a
serial command format, and a scheduler that could share one descriptor read port
without making output reaction time depend on contention.
**Decision:** Freeze the 128-bit layout and 32-bit command frames documented in
`agent-docs/PHASE5_ABI_PROPOSAL.md`. Keep both cells' predecoded event/action paths
independent and use pending-first single-port rearm: simultaneous fires commit both
actions, one descriptor reloads immediately, and the deferred context reloads on
the following edge ahead of new work. Retain the small counter/shift successor
calculation per context so both successors are captured on the fire edge.
**Alternatives considered:** A dual-read descriptor memory would increase the
dominant memory mux cost. Fixed-priority arbitration could starve one context when
the other fires continuously. Serializing successor calculation as well as memory
read would require another queued sample/control record and a longer proof bound.
**Consequences:** Loaded programs retain the one-cycle synchronized-event-to-action
guarantee and receive a two-inclusive-cycle maximum rearm bound. Protocol-only
objects can now be marked chip-loadable; mutations/contracts remain host-only until
Phase 6. The 50 MHz synchronized configuration interface limits SCLK to below
12.5 MHz. A deferred context is unarmed on its reload edge, so two-context
manifests explicitly require at least two cycles between relevant events until the
DSL gains timing-requirement declarations. The reference chip model mirrors the
same pending-first behavior.
**Status:** confirmed by Hausen (delegated implementation choice for the 24-tile budget)

## 2026-09-23 — Phase 5 integrated generic synthesis checkpoint

**Context:** The accepted ABI needed a full-design area comparison after adding
the serial sampler, loader validation, 4,096-bit descriptor memory, loaded runtime,
and legacy regression fallback.
**Decision:** Record the local Yosys 0.63 hierarchy result of 12,344 generic cells.
The loader accounts for 9,214 cells, including 4,096 descriptor flip-flops; the
generic runtime local logic is 185 cells and its counter/shift engine is 276 cells.
Treat these as directional counts only.
**Alternatives considered:** Reusing the earlier 8,743-cell memory experiment would
omit command validation and integrated mux/control costs. Calling 12,344 a physical
fit result would ignore IHP mapping, clock trees, placement, routing, and utilization
overhead.
**Consequences:** The checkpoint is roughly half the raw 24,000-cell planning
ceiling, so the 32-entry design is reasonable to carry forward. Real IHP hardening
is still mandatory before claiming that it fits 24 tiles or meets 50 MHz.
**Status:** proposed

## 2026-09-23 — Declare the 24-tile allocation as 6x4

**Context:** Project specifications and Hausen's confirmed budget are 24 Tiny
Tapeout tiles, but the inherited `info.yaml` still requested the template default
`1x1`. The current official IHP support-tools table includes `6x4` as a valid
rectangular size.
**Decision:** Set `project.tiles` to `"6x4"`, representing all 24 allocated tiles.
**Alternatives considered:** Keeping `1x1` would harden against the wrong physical
budget. `8x4` is supported but requests 32 tiles, while the older template comment
omitted four-row sizes and was stale relative to the current support-tools table.
**Consequences:** The next GDS run will target the intended 24-tile die area and
will provide the first meaningful physical utilization/timing result for Phase 5.
**Status:** confirmed by Hausen

## 2026-09-27 — Replay chip-loadable randomized traces against RTL

**Context:** The Phase 5 compiler already generated deterministic randomized
reference-model traces, but its manifest still listed direct RTL replay as an
unverified gap.
**Decision:** Add a dependency-free Icarus bridge that drives the packed
descriptor runtime at its synchronized-input boundary and compares both context
outputs on every generated cycle. Keep asynchronous input synchronization and
serial loading covered by their existing focused RTL tests.
**Alternatives considered:** Rebuilding a full serial-loader and asynchronous
pin test for every randomized case would duplicate the existing top-level test,
make failures harder to localize, and add substantial simulation time. Comparing
only the reference model would leave the compiler-to-runtime ABI untested.
**Consequences:** Every generated randomized test for a chip-loadable program
now checks model-to-RTL behavior for 256 cycles, including timeout, edge, and
pending-reload paths when the seed reaches them. Mutations and contracts remain
host-only until their Phase 6 hardware records are defined.
**Status:** proposed

## 2026-09-27 — Use explicit local verification before hosted hardening

**Context:** The push-triggered GDS workflow runs the full IHP build, precheck,
gate-level test, and viewer jobs remotely, which makes short RTL/compiler
iterations unnecessarily slow.
**Decision:** Add a dependency-free `scripts/local-verify.sh` gate covering the
host tests, standalone RTL benches, smoke simulation, Verilator lint, and Yosys
synthesis. Add a separate `scripts/local-harden.sh` entry point and checked-in
LibreLane configuration for native IHP hardening; keep the hosted workflow as the
final remote gate after local work is complete.
**Alternatives considered:** Running every iteration through GitHub Actions would
preserve remote coverage but impose the current queue and hardening time on every
commit. Treating generic Yosys output as a substitute for IHP hardening would not
provide physical area, routing, or timing evidence.
**Consequences:** Local commits can be verified without pushing. Full local GDS
still depends on the IHP SG13C5L PDK and native OpenROAD/KLayout/Magic tools;
missing dependencies fail explicitly rather than being mistaken for RTL results.
**Status:** confirmed by Hausen

## 2026-09-27 — Make hosted GDS hardening manual-only

**Context:** The full hosted GDS, precheck, gate-level, and viewer chain is too
slow to run on every development push now that the local verification gate is
available.
**Decision:** Remove the `push` trigger from `.github/workflows/gds.yaml` and
retain `workflow_dispatch`; run the hosted chain manually after local hardening
has been reviewed.
**Alternatives considered:** Keeping the push trigger would continue imposing the
remote hardening delay on every commit. Removing the workflow entirely would lose
the final independent hosted check and its generated artifacts.
**Consequences:** Ordinary pushes do not start the long GDS workflow. The final
IHP-backed hosted check remains one deliberate manual action and is not replaced
by generic Yosys results.
**Status:** confirmed by Hausen

## 2026-09-28 — Restore push-triggered hosted hardening

**Context:** The first push-triggered GDS run completed successfully after its
long hosted queue and hardening time. Hausen chose to use pushes as the project
verification mechanism instead of relying on the unfinished local hardening
setup.
**Decision:** Restore the `push` trigger in `.github/workflows/gds.yaml` and treat
the hosted GDS, precheck, gate-level test, and viewer chain as the authoritative
gate for subsequent commits. Keep the local scripts available as optional tools,
but do not make them a phase prerequisite.
**Alternatives considered:** Keeping GDS manual-only would reduce wait time but
would no longer match the chosen push-based review loop. Requiring local
LibreLane would block progress on environment dependencies that are not needed
for the successful hosted path.
**Consequences:** Each pushed change starts the long hosted chain, so commits
should remain focused and small. The next feature work must still respect the
Phase 5 human DSL usability gate before Phase 6 scope is added.
**Status:** confirmed by Hausen

## 2026-09-28 — Add a separate Phase 6 mutation record path

**Context:** The Phase 5 descriptor uses all functional fields and must retain
its fixed-latency 128-bit ABI. Phase 6 needs a deterministic fault seed and
conditional mutation state without widening every descriptor or changing its
CRC stream.
**Decision:** Preserve the descriptor format and add loader opcode `0x5` for a
non-zero 16-bit shared LFSR seed plus opcode `0x6` for four 32-bit mutation
records per context. The first lowerable effect is conditional `flip bits` on a
sampled shift variable after its post-sample value matches an eight-bit literal.
The LFSR advances on each fired context edge; the compiler emits an always-pass
threshold for this deterministic source form.
**Alternatives considered:** Widening descriptors would change the accepted
loader ABI, CRC layout, runtime read path, and all existing streams. Encoding a
mutation in the two reserved descriptor bits cannot carry its condition and
effect mask. Implementing all DSL effects in one step would hide separate timing
and pin-safety risks behind an untestable large change.
**Consequences:** Mutation-bearing sources with this supported form are now
chip-loadable and replayed against the reference model and RTL. Delay,
NACK/drop, pin hold, edge duplication, late release, random conditions, and
contracts remain explicit Phase 6 work; their source information is not silently
discarded.
**Status:** proposed

## 2026-09-28 — Add bounded delayed-action mutation

**Context:** The separate mutation record has an effect payload byte and the
reaction cell already owns the predecoded action registers. A delay mutation can
therefore change output timing while leaving descriptor successor/reload timing
and the fixed descriptor ABI unchanged.
**Decision:** Interpret effect kind `2` as `delay_action`, using the payload byte
as a one-to-255-cycle delay. Apply it after a matching sampled-variable
condition, hold the predecoded action in a small pending register, and commit it
after the requested clocks. Keep the existing open-drain output mask after the
delay stage.
**Alternatives considered:** Rewriting the descriptor timeout or successor
fields would alter protocol control flow and make delay depend on descriptor
rearming. Supporting 16-bit delays in this first record would consume another
word before the timing semantics are proven; the compiler rejects values above
255 for this slice.
**Consequences:** `delay next action by N cycles` is now compiler-, model-, and
RTL-loadable for the same equality condition as sampled-value flips. Overlapping
delayed actions and the remaining pin-level effects still need explicit safety
checks and demos.
**Status:** proposed

## 2026-09-28 — Extend mutation records to refusal and pin-timing faults

**Context:** The remaining Phase 6 fault forms need to alter protocol output
behavior without widening the accepted 128-bit descriptor or changing the
descriptor CRC stream.
**Decision:** Keep mutation records at four 32-bit slots per context. Assign
effect kinds `3..7` to NACK, byte drop, pin hold, edge duplication, and late
release. Use the low three bits of the record's low byte for the bound physical
pin on pin-targeted effects; keep the existing seeded threshold behavior for
sample/data effects. NACK and drop suppress the current predecoded action,
hold forces a bounded low drive, duplicate reapplies the selected action one
cycle later, and late release preserves output-enable before clearing it.
**Alternatives considered:** Widening records would increase loader traffic and
fault storage; adding per-effect side tables would cost more state than the
unused low-byte encoding and complicate deterministic loading.
**Consequences:** All five remaining mutation forms are host-, model-, and
RTL-loadable for sampled-variable equality conditions. Pin effects remain
bounded to one-byte durations and preserve the top-level open-drain low-only
mask. More general address/transaction/random conditions remain future work.
**Status:** proposed

## 2026-09-28 — Add separate compact timing-contract records

**Context:** Runtime timing contracts must observe synchronized pins and fail
safe without entering the fixed-latency reaction descriptor path.
**Decision:** Add loader opcode `0x7` with four 32-bit contract records per
context. Implement stable-while, high-width minimum/maximum, event-within, and
negative pin-condition records in a compact monitor with a four-entry trace
window, sticky trigger, first violation ID/timestamp, counter, and one-cycle
output release pulse. Keep execution running after a violation.
**Alternatives considered:** Encoding assertions into reaction descriptors
would consume event/action fields and make the response path contract-dependent;
a large trace RAM would violate the deliberately small evidence-window goal.
**Consequences:** The checked-in pulse and I2C timing contracts are now
chip-loadable and replayable against RTL. Named `except` contract clauses are
parsed but rejected by lowering until state-aware exception handling is
specified. The monitor's generic synthesis cost must be evaluated by IHP
hardening before Phase 6 can be considered physically closed.
**Status:** proposed

## 2026-09-28 — Record Phase 6 generic synthesis pressure

**Context:** The full local verification gate now includes mutation controls and
the timing-contract monitor.
**Decision:** Record the Yosys hierarchy result of 35,235 cells including
submodules as directional evidence only. Treat it as an area-pressure warning,
not a physical fit claim, and require the IHP hardening flow before deciding
whether reduction is necessary.
**Alternatives considered:** Treating the count as final silicon area would
violate the project's generic-versus-physical evidence boundary; ignoring it
would hide a likely hardening risk.
**Consequences:** Simulation, lint, and host replay are green, but Phase 6 is
not physically closed. The next hardware checkpoint is IHP area/timing and
routeability evidence, with focused reductions if the real result confirms the
budget problem.
**Status:** proposed

## 2026-09-28 — Tighten timing-contract failure boundaries

**Context:** The timing-contract monitor needed exact deadline behavior for
event-within records and a stable first-failure report.
**Decision:** Treat a target arriving after an exhausted event window as a
violation, preserve the first violation ID and timestamp while continuing to
count later violations, and saturate the eight-bit count. Keep the reference
model and RTL monitor semantics identical.
**Consequences:** Contract edge cases now have explicit host-model coverage;
the monitor remains fail-safe for the violating cycle and keeps its trace
frozen after the first failure.
**Status:** proposed

## 2026-09-28 — Preserve hosted IHP hardening as the physical gate

**Context:** The local hardening entry point was invoked after the Phase 6
implementation, but this environment has no `PDK_ROOT` containing the IHP
SG13C5L PDK. Native cocotb tooling is also unavailable.
**Decision:** Do not alter the workflow or weaken the physical evidence claim.
Use the hosted GDS/precheck/gate-level/viewer chain after the focused change is
reviewed and pushed, or install the matching PDK/toolchain before retrying
`scripts/local-harden.sh` locally.
**Status:** proposed

## 2026-09-28 — Expose hosted synthesis check reports

**Context:** The IHP hardening job stopped at Yosys synthesis checks, but its
private job log and downloaded report artifact are not readable from the current
environment. The pinned PDK Liberty file does contain `sg13cmos5l_buf_4` with
output pin `X`, so changing the driving-cell name without the exact `chk.rpt`
would be speculative.
**Decision:** Add an always-run workflow diagnostic that locates
`pre_synth_chk.rpt` and `chk.rpt` and emits each Yosys warning as a GitHub
annotation. Keep the synthesis checker enabled and defer RTL/config changes
until the two actual warnings are visible.
**Alternatives considered:** Disabling `ERROR_ON_SYNTH_CHECKS`, removing the
`/X` driving-cell syntax, or rewriting the Phase 6 monitor would hide or guess
at the failure and could invalidate the physical gate.
**Consequences:** The next hosted run may still fail, but it will expose the
precise undriven-net or combinational-loop evidence needed for a focused fix.
**Status:** proposed

## 2026-09-28 — Separate contract-monitor loop indices

**Context:** Hosted run 22 identified two pre-synthesis check errors in
`chimaera_contract_monitor`: the clocked and combinational loops shared the
module-level `record_index`, producing conflicting constant drivers on the
Yosys loop-counter register.
**Decision:** Use distinct loop indices for the combinational contract scan
and the clocked state-update loops. Keep the synthesis checker enabled and
rerun the hosted IHP gate.
**Evidence:** The same two conflicts reproduce before this change with local
Yosys when all modules are checked, and disappear after the split. All
standalone Icarus Phase 5 benches remain green.
**Status:** implemented; hosted verification pending

## 2026-10-02 — Accept hosted physical checkpoint

**Context:** Hosted run 23 for commit `dca4ff7` completed the IHP GDS,
gate-level simulation, Tiny Tapeout precheck, and viewer jobs successfully after
the contract-monitor loop-counter repair.
**Decision:** Treat the hosted run as a passing physical-flow checkpoint and
continue Phase 6 demo work. Preserve the evidence boundary: the public run
metadata confirms successful completion, but no numerical area or timing report
was available in the checkout, so this entry does not claim a measured margin.
**Alternatives considered:** Treating generic Yosys counts as physical area or
assuming a timing margin from a green workflow would overstate the evidence.
Waiting for numerical extraction before any software/demo work would not improve
the already-passing physical gate.
**Consequences:** The design has an independent hosted hardening/precheck
checkpoint, while the Phase 6 "all five demos in simulation" criterion remains
open. Future feature commits must stay focused because each push reruns the long
hosted chain.
**Status:** confirmed by hosted run; Phase 6 completion pending

## 2026-10-02 — Use the existing ABI for the first proxy slice

**Context:** The generic loaded descriptor path already binds logical DSL pins to
physical `uio` pins and commits fixed-latency output actions, but no transducer
demo exercised a binding from one logical port to another.
**Decision:** Start transducer validation with a one-bit transparent A-to-B proxy
program using the existing descriptor ABI: `uio[0]` is the input and `uio[4]`
is the output. Preserve rise/fall behavior as two ordinary states and verify the
compiled program through both the reference model and generated RTL replay.
**Alternatives considered:** Adding a new mode opcode or a mailbox before
proving basic forwarding would enlarge the ABI and physical design without
isolating the first timing/ownership behavior. Calling the existing endpoint
examples proxy evidence would not demonstrate cross-port forwarding.
**Consequences:** The first proxy behavior is chip-loadable with no RTL or loader
format change and has an explicit cycle-level test. Multi-bit protocol
forwarding, rewrite policy, and the remaining translation/firewall semantics
remain open.
**Status:** implemented; Phase 6 completion pending

## 2026-10-02 — Complete the Phase 6 simulation gate with finite transducer slices

**Context:** The existing descriptor ABI can express fixed-latency edge actions,
sampled-byte comparisons, output release, and the already-implemented seeded
mutation/contract records. The five SPEC demos needed concrete simulation
evidence without adding a new mode opcode or widening the loader format.
**Decision:** Implement the remaining demo behaviors as small loadable DSL
programs: I2C address/register capture with stretch and delay mutations, SPI
JEDEC identity rewrite, SPI read-only firewall policy, and a one-bit clock-domain
translation slice. Add a single `scripts/phase6_demos.py` runner that compiles
each program, replays synchronized inputs in the reference model, and checks
the generated RTL runtime cycle by cycle. Keep the existing wire proxy as the
new-protocol demo.
**Alternatives considered:** Adding a general transducer-mode opcode or a
mailbox before the finite-state behavior is proven would enlarge the physical
design and make failures harder to localize. Calling host-only assertions
without generated RTL replay would not meet the simulation evidence requirement.
**Consequences:** All five demo scenarios and proxy/translation/rewrite/firewall
slices are now deterministic, chip-loadable simulation artifacts. The DSL still
does not claim arbitrary packet buffering or dynamic register storage; those
remain outside this finite Phase 6 slice.
**Status:** implemented; hosted physical validation pending

## 2026-10-03 — Quantify the current hosted physical-flow boundary

**Context:** Physical-flow closure requires actual routed area, utilization,
timing slack, DRC/LVS evidence, and confirmation against the 24-tile budget. The
current commit `8e278b014e82798a49bd886998278e25b77a265c` has a successful hosted
GDS run 24 (`36910900661`), but GitHub's public artifact API returns HTTP 401 for
the run's protected report bundles.

**Decision:** Record the evidence that is available without inventing missing
metrics. The current hosted GDS, precheck, gate-level, and viewer jobs all passed.
The viewer-deployed `tt_um_chimaera` OAS top cell measures `1289.28 × 710.64 µm`,
with an envelope area of `916213.9392 µm²` (`0.916213939 mm²`), and the checked-in
request is `6x4 = 24` tiles. Routed cell area, utilization, WNS/TNS slack, and
standalone DRC/LVS results remain **unavailable**, so the 50 MHz / 20 ns and
physical-fit gates remain open. The checked-in configuration explicitly sets
`RUN_KLAYOUT_DRC=0` and `RUN_KLAYOUT_XOR=0`, so hosted precheck success is not
relabelled as DRC/LVS closure.

**Alternatives considered:** Treating a green workflow as proof of timing margin
or treating the generic `35235`-cell Yosys count as physical area would violate
the project's generic-versus-IHP evidence boundary. Making an RTL or P&R change
without a failing physical metric would be speculative and could invalidate the
current green checkpoint.

**Consequences:** The exact-commit local gate and same-SHA hosted cocotb regression
are clean, but RTL is not frozen and the submission package is not yet declared
ready. Authenticated access to `GDS_logs` or equivalent numeric reports is the
next required action; only then can the project choose freeze/package versus a
targeted physical fix and hosted rerun.

**Status:** hosted flow passed; physical closure pending report extraction

## 2026-10-03 — Hold RTL freeze on extracted timing and antenna failures

**Context:** The extracted final reports for hosted run 24 and commit
`8e278b014e82798a49bd886998278e25b77a265c` provide the missing physical
numbers. The die is `916214 µm²` (`0.916214 mm²`) with `902417 µm²` core area
and `77.6363%` instance utilization; its `1289.28 × 710.64 µm` envelope matches
the declared `6x4 = 24` tiles. Magic DRC is zero, route DRC is zero, and netgen
LVS matches uniquely with zero mismatch counters. The final slow-corner setup
WNS is `-7.9532009896 ns` and setup TNS is `-1122.8959556 ns` at the 20 ns
target. The manufacturability report also records 3 antenna pin and 3 antenna
net violations.

**Decision:** Do not freeze RTL or prepare the submission package. Apply one
targeted P&R-only change: raise `PL_TARGET_DENSITY_PCT` from 60 to 70, retaining
the 20 ns clock, die size, tile allocation, and all RTL. Rerun the hosted flow
and judge closure using the worst-corner setup slack plus antenna, DRC, LVS,
utilization, and 24-tile results.

**Alternatives considered:** Relaxing `CLOCK_PERIOD` would hide the 50 MHz
requirement. Editing RTL before trying the flow's explicit `GPL-0302` density
warning would not be a targeted physical fix. Treating zero Magic DRC/LVS as
full manufacturability closure would ignore the reported antenna failures.

**Consequences:** The current physical result is recorded as a quantified
non-closure. The hosted rerun must be performed from the new configuration
commit; only a run with non-negative worst-corner setup slack and zero antenna,
DRC, and LVS failures can authorize RTL freeze and package preparation.

**Status:** targeted P&R adjustment prepared; hosted rerun pending

## 2026-10-03 — Require hosted rerun from the adjusted configuration commit

**Context:** Commit `8cab614e857874c35bad333fccd39b23a0effe52` contains only the
targeted placement-density adjustment and the physical evidence records. Its
clean local regression passed all existing host, demo, RTL, lint, and generic
Yosys gates; RTL source is unchanged.

**Decision:** Use `8cab614` as the next hosted-flow baseline. Do not combine any
RTL or clock-period changes with the P&R experiment. Replace the old physical
metrics only after the hosted GDS, precheck, gate-level, timing, antenna, DRC,
LVS, and tile-fit reports are extracted from this exact commit.

**Status:** local regression passed; hosted rerun pending

## 2026-10-04 — Keep RTL unfrozen after latest physical rerun

**Context:** The latest retained GDS artifact is from commit
`c1e860c1498d267341c8efe7e9fb16e985b06941` with placement target density 70
and a 20 ns clock. The 24-tile `6x4` envelope remains `1289.28 × 710.64` µm.
The measured instance utilization is `77.5267%`; antenna, Magic DRC, route
DRC, and netgen LVS all pass. Slow-corner setup remains negative at
`-5.1042833627` ns WNS and `-446.3203550849` ns TNS with `252` violations.

**Decision:** Keep the RTL unfrozen and do not prepare the submission package.
The density-only P&R change is retained because it removed the previous
antenna failures and materially improved timing, but it does not close the
50 MHz / 20 ns requirement. Any next attempt must remain targeted to physical
timing/P&R and must recheck the same area, utilization, timing, antenna, DRC,
LVS, and 24-tile gates.

**Alternatives considered:** Freezing on green workflows would ignore the
negative worst-corner setup slack. Relaxing the clock or changing RTL before
isolating a remaining P&R timing lever would violate the requested closure
criteria and targeted-fix boundary.

**Consequences:** The latest report supersedes the prior density-60 result for
current status, while the old artifact remains useful as a before/after
baseline. The design is physically cleaner but still not submission-ready.

**Status:** hosted rerun verified; timing closure pending

## 2026-10-04 — Replicate synchronized input banks for setup fanout

**Context:** The latest slow-corner path is the synchronized input bit feeding
the loaded runtime action logic: `input_frontend.sync_value[3]` reaches
`loaded_runtime.reaction_cell_0.action_value[0]` at `25.926 ns` against a
`20.641 ns` requirement, for `-5.285 ns` WNS. This is a setup/fanout problem;
another hold-margin adjustment does not remove the broadcast topology.

**Decision:** Restore `PL_RESIZER_HOLD_SLACK_MARGIN` to `0.10` and split the
input frontend into three named, hierarchy-preserved consumer banks: loaded
runtime, legacy reaction path, and execution engine. Each bank retains its own
two-flop synchronizer and previous synchronized sample, and locally derives
`sync_inputs`, `rise_edges`, and `fall_edges`. Preserve the existing logical
latency and signal behavior; do not add a downstream registered snapshot.

**Alternatives considered:** Keeping the `0.05` hold margin would continue to
target the wrong path. A downstream snapshot would be simpler but would add an
event-to-action cycle and require ABI/spec/regression changes. Plain duplicated
register declarations were rejected after Yosys merged them; explicit bank
instances with `keep_hierarchy`/`dont_touch` preserve the intended topology.

**Consequences:** The frontend now contains three physical synchronizer banks,
adding 48 synchronizer/history flops versus the former single bank. The local
generic Yosys hierarchy count is `35347`; this is directional only and is not a
physical area or timing result. The exact flattened synthesized netlist retained
three `input_frontend.{legacy,loaded,execution}_bank` instances. A hosted GDS
rerun is still required to measure the new slow-corner timing, area, utilization,
and signoff reports.

**Status:** confirmed by Hausen; local RTL gate passed; hosted physical rerun pending

## 2026-10-05 — Enable routed timing repair after diagnosing the exact report

**Context:** `GDS_logs_4343ee9/runs/wokwi/final/commit_id.json` identifies RTL
commit `4343ee9868400fb85a6dfa3238d4753c331cd2ac` and hosted workflow
`37219827449`. At 20 ns and target density 70, final slow-corner setup WNS is
`-3.6422794700 ns`, TNS is `-248.1556363971 ns`, and 249 endpoints violate
setup. Standard-cell area is `705103 µm²`, utilization is `78.1349%`, and the
`1289.28 × 710.64 µm` die retains the 24-tile envelope. Final route/Magic DRC,
LVS, antenna, and hold checks are clean. Slow-corner slew violations total 345;
fanout violations total 409, and the maximum capacitance violation count is 20.

The worst path starts at `input_frontend.loaded_bank.sync_previous[7]` and ends
at `loaded_runtime.reaction_cell_1.action_value[3]`. This endpoint stores a
descriptor action value, not the pin-drive output. The path passes through
event matching, shared rearm arbitration/address selection, the asynchronous
32-entry descriptor-memory read, and action-value selection. Its arrival is
`24.359962 ns` against a `20.717682 ns` requirement. Fifteen `fanout*` buffer
output arcs contribute `9.608169 ns`; one frontend hold-delay arc contributes
`0.615390 ns`. These are arc-delay contributions, not a prediction of how much
delay repair can remove.

Post-CTS repair loads fast, slow, and typical libraries, reports no setup
violations with estimated parasitics, then inserts 6,414 hold buffers. The
intermediate STA metrics report typical-corner slack only; they do not prove
slow-corner closure. More decisively, `resolved.json` sets
`RUN_POST_GRT_RESIZER_TIMING=false`, and `flow.log` explicitly skips
`OpenROAD.ResizerTimingPostGRT`. No timing-repair pass follows global routing.

**Decision:** Replace the proposed density-65 trial with one evidence-backed
P&R correction: set `RUN_POST_GRT_RESIZER_TIMING=true`. Preserve every RTL
source from `4343ee9`, `CLOCK_PERIOD=20`, density 70, and both hold margins.
The enabled step estimates parasitics from global routing and performs setup
and hold repair before detailed routing. The current flow's resizer default
already loads all three STA corners; adding a corner override is unnecessary.

**Alternatives considered:** Density 65 does not directly address the skipped
routed repair stage, and the earlier density 60-to-70 improvement does not
establish what 65 would do. Lower hold margins were already tried and do not
address this path's large fanout-buffer delay. An RTL redesign of descriptor
rearm or memory selection is a fallback if routed repair cannot close setup;
adding rearm latency would require explicit ABI/compiler timing consideration.
Neither false-path/multicycle exceptions nor clock relaxation are justified
by this functioning, same-cycle rearm path.

**Consequences:** This corrects a confirmed flow omission but is not a proven
timing fix. LibreLane documents post-GRT timing repair as experimental, with
possible longer runs or hangs. The new exact-commit final report must show
slow-corner setup WNS at least zero and zero setup violations while hold,
DRC/LVS, antenna, and tile fit remain clean. Also compare slew/capacitance
violations, area/utilization, and buffer counts. RTL freeze remains blocked.

**Status:** focused P&R correction verified locally; hosted physical rerun pending

The local gate passed 30 host tests, five Phase 6 demos, seven standalone RTL
benches, Phase 4 smoke, Verilator lint, and generic Yosys synthesis (35,347
hierarchy cells). The RTL diff against `4343ee9` is empty, and configuration
checks confirm that only the routed timing-repair switch changes. Cocotb was
not requested by this gate invocation; hosted gate-level and physical evidence
remain separate obligations.

## 2026-10-05 — Keep Phase 7 open after routed repair

**Context:** The exact hosted report for commit `922824e4a68a5ad210c46bb571526b53a2af9047`
and workflow `37285614053` confirms that the routed timing-repair stage ran with
the RTL, 20 ns clock, density 70, and hold margins preserved. It improved slow
setup WNS to `-3.1490615451 ns`, TNS to `-129.9196733635 ns`, and reduced setup
violations to 159, but did not reach non-negative WNS. Hold, antenna, route DRC,
Magic DRC, LVS, and the 24-tile envelope remain clean. KLayout DRC was skipped;
the final artifact also records 1,001 `EST-0026` missing-route warnings and four
disconnected pins, with zero marked critical.

The final worst path starts at `input_frontend.loaded_bank/_098_` /
`sync_value[2]`, crosses `loaded_rise_edges[2]`, and ends at
`loaded_runtime.reaction_cell_1.action_value[3]`. The post-GRT resizer reported
no setup violations using its estimated routed parasitics, while final detailed
route STA still reports the `-3.149061 ns` violation.

**Decision:** Treat workflow success as verified artifact generation and clean
signoff checks, not as Phase 7 timing closure. Keep `CLOCK_PERIOD=20`, density
70, both hold margins, and `RUN_POST_GRT_RESIZER_TIMING=true`. Keep RTL
unfrozen and investigate the loaded per-cell event/rearm fanout before changing
the clock or trying another unisolated P&R adjustment.

**Alternatives considered:** Freezing on a green workflow would ignore the
negative slow-corner slack. Repeating the hold-margin experiment does not target
this setup path. Adding a rearm cycle would change the fixed-latency contract and
requires an explicit ABI/spec decision, so it is not being introduced here.

**Consequences:** The routed-repair experiment is retained as a measured
improvement, but Phase 7's timing gate remains unmet. Any RTL topology change
must preserve fixed-cycle behavior, pass simulation and synthesis, and then be
validated by a fresh exact-commit hosted GDS run.

**Status:** hosted rerun verified; Phase 7 timing closure pending

## 2026-10-05 — Target the shared descriptor read and its control fanout

**Context:** Further inspection of the exact `922824e` slow-corner report maps
the worst path through cell 0's event matcher, arbitration/request-address
logic, the loader's descriptor-memory read, and cell 1's action-value reload.
The path contains 15 `fanout*` buffers with a combined cell delay of
`9.015922 ns`; this is measured path delay, not a prediction of recoverable
slack. All 159 reported setup violations originate from three loaded-bank
registers (133, 16, and 10 paths respectively). Most endpoints are descriptor
reload fields/control, but current output and fault-state registers also appear.
Reducing input fanout alone therefore does not address every remaining path.

**Decision:** Propose two isolated RTL experiments while retaining the 20 ns
clock, single descriptor read port, 32 x 128-bit ABI, and current arbitration
and cycle behavior:

1. Remove the unused idle-address-zero selection from the runtime. Keep the
   candidate request address on the read port even when no cell loads:

   ```verilog
   wire select_request_1 = !pending_0 &&
       (pending_1 || (!fire_0 && fire_1));
   assign descriptor_address = select_request_1 ? request_state_1 : request_state_0;
   ```

   Existing `service_0`/`service_1` and load enables retain their behavior.
   An exhaustive Boolean/address check passed 32,768 combinations, including
   15,360 combinations with an active read: whenever either cell loads, the
   proposed and current addresses are identical. This checks the address
   invariant only; simulation and synthesis remain required before adoption.

2. Evaluate a partitioned combinational descriptor read with local address
   decoders and balanced selection, starting with eight 16-bit output slices.
   The goal is to limit each decoded select's load rather than distribute a
   late binary select through a long global buffer tree. Preserve the local
   decoder boundaries only as needed and inspect the mapped netlist to ensure
   synthesis did not merge them back. This retains one logical read port and
   the existing storage; decoder replication can increase area and must be
   measured. Its physical benefit remains a hypothesis.

After each functional experiment, run the local verification gate and inspect
the synthesized control/memory topology. Only a fresh exact-commit routed
report can establish improvement or closure. If direct action/fault paths
remain critical, investigate local event/fire distribution separately.

**Alternatives considered:** More input synchronizer banks may reduce early
path loading but leave the shared read/arbitration chain. A second descriptor
read port duplicates substantial read logic. Registering the reload path changes
cell readiness and the accepted rearm schedule. In clarification of the previous
entry, changing rearm latency does not automatically change the current action's
event-to-output latency; these are distinct contracts, and both need validation.
Those larger architecture choices are deferred pending measurements and an
explicit design decision.

**Consequences:** No RTL or P&R configuration has changed in this analysis.
The user reports that the downstream precheck is still running; the completed
GDS build does not establish a completed workflow or final submission signoff.
Let that check finish while preparing local candidates. All 1,001 `EST-0026`
warnings occur in the intermediate post-GRT repair log, not final detailed-route
STA. The disconnected-pin table lists exactly `ena` and reserved `ui_in[5:7]`,
which `project.v` explicitly marks unused; these counts are not evidence of four
broken functional nets. Final slew/capacitance/fanout violations remain real
electrical constraints to inspect alongside setup, and precheck may add findings.

**Status:** proposed; source/netlist diagnosis and address invariant verified;
RTL implementation and physical validation pending

## 2026-10-05 — Implement candidate selection and four local read decoders

**Context:** After discussing decoder replication's possible area cost, Hausen
approved implementation with "ok implement it". The address-only change passed
all seven standalone RTL benches before decoder experiments. Separate snapshots
of the original `922824e` sources and the address-only sources were retained for
the local comparison; the current hosted precheck was not modified or replaced.

**Decision:** Implement the candidate-address selection and partition the one
logical descriptor read into four 32-bit slices with independent row decoders
and balanced OR selection. Preserve hierarchy and prevent merging only at each
decoder instance, allowing storage and the remaining read logic to optimize.
Keep the original 32 x 128-bit memory, write interface, arbitration, output
latency, and bounded rearm schedule. No clock, tile, density, hold-margin, or
workflow configuration changed.

**Alternatives considered:** Eight 16-bit slices reduce each select's load
further, but four 32-bit slices use less logic in the local comparisons. The
initial experiment preserved whole read slices and kept 64 otherwise-unused
descriptor bits alive at the top level. Narrowing the preserved boundaries to
decoders removes that storage penalty. An address-only implementation removes
five generic muxes before ABC but does not address the memory read distribution.

The following measurements use the same local Yosys `synth -flatten -noabc`
followed by `abc -g simple` pipeline. Counts exclude `$scopeinfo` metadata and
include all instantiated submodules. They are generic logic counts, not IHP
standard-cell area, utilization, or delay; differences in gate mix and mapping
mean a higher pre-ABC count need not mean a higher physical area.

| Experiment | Pre-ABC generic cells | After ABC simple mapping | Pre-ABC register bits |
|---|---:|---:|---:|
| Original full top | 26,269 | 28,423 | 5,831 |
| Address-only full top | 26,264 | 28,821 | 5,831 |
| Original loader only | 10,006 | 13,643 | 4,683 |
| Whole 16-bit read slices, loader only | 14,847 | 14,393 | 4,683 |
| Whole 32-bit read slices, loader only | 14,474 | 14,108 | 4,683 |
| Whole 16-bit read slices, full top | 31,232 | 28,496 | 5,895 |
| Decoder-only boundaries, 16-bit slices, full top | 31,040 | 28,238 | 5,831 |
| Decoder-only boundaries, 32-bit slices, full top (selected) | 30,668 | 27,713 | 5,831 |

The selected implementation has 710 fewer generic mapped cells (about 2.50%)
than the original top and the same pre-ABC storage count. This screens out an
obvious mapped-count/storage regression; it does not establish physical area
or timing improvement. The existing unflattened local-verify pipeline reports
39,810 hierarchy cells, versus its prior 35,347 baseline; the initial whole
16-bit slice candidate reported 40,183. Those counts use a different pipeline
from the table and must not be compared directly to its mapped totals. No local
physical area or slack is available because the IHP PDK and OpenROAD are absent.

**Consequences:** The final local gate passed 30 host tests, all five Phase 6
demos, seven standalone RTL benches, Phase 4 smoke, lint, generic synthesis,
and the new topology/equivalence checks. The expanded loader bench performs
512 word writes over all 32 rows and eight ABI words, including rewrites, and
64 full asynchronous row reads; known written words remain readable while
other words are uninitialized. The runtime bench checks consumed addresses
and retains its same-edge simultaneous actions and pending-first rearm checks.

`scripts/check_descriptor_read.py` is part of local verification: it checks
four distinct decoders after flattening, 128 separate row-select nets, a
maximum fanout of 32, and no decoder storage. The same structure check passed
on the ABC-mapped candidate. A SAT proof establishes that a 32-bit read slice
equals the original indexed read for every five-bit address and arbitrary
1,024-bit contents. Four-state/uninitialized-memory behavior is covered by
simulation separately. Cocotb was skipped because no environment is available;
the existing local gate's host-generated RTL replays and standalone benches ran.

The next physical checkpoint is a new exact-commit hosted GDS run comparing
area, utilization, all-corner setup/hold, electrical constraints, DRC, antenna,
LVS, and tile fit against `922824e`. The ongoing precheck belongs to the old
GDS artifact and remains separate evidence. Phase 7 stays open.

**Status:** confirmed by Hausen; implemented and locally verified; physical
validation pending

## 2026-10-06 — Accept the early-decode descriptor-read timing remedy

**Context:** The exact `2bf7f369` report still failed slow setup on the loaded
event/rearm-to-descriptor path. The mapped diagnosis showed that a late binary
request address was driving the shared asynchronous descriptor read through a
large fanout tree.

**Decision:** Keep the 32 × 128-bit descriptor ABI, one logical read port,
20 ns clock, same-edge action behavior, and pending-first rearm schedule, but
decode each preserved candidate state address before arbitration and select the
already-decoded row afterward. Four 32-bit read slices retain independent
5-to-32 decoders with bounded row-select fanout; the late selector chooses one
decoded row per slice.

**Evidence:** The universal SAT miter proves equivalence to the original
indexed read for arbitrary candidate addresses, decisions, and memory contents.
The local gate passes the expanded selector/read tests, topology checks, lint,
and synthesis. A matched OpenROAD screen improved global-route setup from
`-0.70 ns` / `-6.03 ns` TNS on the baseline to `+2.83 ns` / `0 ns` TNS on the
candidate. The screen is not hosted signoff: it reports congestion and omits
detailed routing, extracted SPEF, DRC/LVS, antenna, and KLayout checks.

**Consequences:** The RTL remedy is accepted for an exact-commit hosted GDS
rerun. Physical closure remains open until that workflow produces fresh
slow-corner timing and complete signoff evidence.

**Status:** confirmed by Hausen; locally proven; hosted physical validation pending

## 2026-10-06 — Reject four-bank replication after exact hosted timing

**Context:** Exact hosted GDS run `37435108709` for commit `934ea8b` completed
the GDS and gate-level jobs but reported slow setup WNS `-7.04375 ns`, TNS
`-647.88482 ns`, and `280` violations. Hold still passed with zero violations.
The worst path again starts at `input_frontend.loaded_bank/_098_/Q`; the four
selector banks added enough physical replication/congestion to make the real
flow worse than the `2bf7f369` baseline.

**Decision:** Reject the four-selector implementation for physical closure.
Share the eight early decoders in two selector banks, with each bank feeding
two adjacent 32-bit read slices. This cuts replicated decoder logic while
retaining the registered candidate inputs, one logical read port, fixed ABI,
same-edge actions, and pending-first rearm behavior.

**Evidence:** The two-bank RTL passes the full local gate, selector simulation,
topology check, SAT equivalence, lint, and synthesis. The matched local routed
screen reports `+0.65 ns` setup WNS, `0 ns` TNS, `+0.03 ns` hold slack, and
`702,469 µm²` / `78%` utilization, versus the baseline screen's `-0.70 ns`,
`-6.03 ns`, `+0.01 ns`, and `690,697 µm²`. It still reports global-route
congestion, so a fresh exact-commit hosted GDS is required.

**Status:** confirmed by Hausen; four-bank candidate rejected; two-bank candidate pending hosted validation

## 2026-10-07 — Hold production and isolate per-context descriptor reads

**Context:** The exact hosted GDS run for the current two-bank production
candidate completed as workflow `37508588226`. Its worst slow-corner path
contains `loaded_runtime.select_request_1` at `15.292 ns`, then the shared
descriptor selector/read network, and arrives at the endpoint at `27.560 ns`.

**Decision:** Keep the production RTL and its 20 ns clock, 32 × 128-bit
descriptor ABI, pending-first grant equations, same-edge actions, and existing
rearm schedule unchanged. Evaluate the proposed two-combinational-read
topology only as an isolated candidate: each context owns event, alternate,
timeout, and pending successor selection, while the existing arbiter controls
only `load_0` and `load_1`. Retain two 64-bit selector banks per context and
require a full integrated implementation before any adoption decision.

**Evidence:** The isolated read prototype passes 128 full-width decision
patterns and the reload-data SAT proof. Its IHP mapped read-cone screen rises
from `48,092` to `81,278 µm²` (`+33,185 µm²`); this is not a full-design area
or routed result. The exact production artifact identifies commit
`dc2287144c0042ecdfc21a243ac17d616a9dcac0` and reports slow setup WNS
`-6.7110816581 ns`, TNS `-1086.7175058528 ns`, and `281` setup violations;
hold WNS/TNS are `0`. DRC, LVS, antenna, and power-grid checks are clean, but
the timing gate is unmet.

**Consequences:** No production RTL, workflow, commit, or push changes are
made by this evaluation. The candidate must next be integrated through both
runtime buses, prove full reload/action equivalence, pass the complete local
gate, and receive an exact-commit hosted report with positive slow-corner WNS,
zero setup TNS/violations, clean hold/signoff, and 24-tile fit before it can
replace production.

**Status:** proposed isolated candidate; production held; Phase 7 open

## 2026-10-07 — Accept the local functional gate; hold physical adoption

**Context:** The isolated two-combinational-read topology was integrated
through both runtime buses without changing production RTL, the 20 ns clock,
the 32 × 128-bit descriptor ABI, same-edge actions, or pending-first rearm
behavior. The replay generator now selects the candidate read interface only
when an alternate source root is requested; the default production interface
remains unchanged.

**Evidence:** The candidate gate passed 30 host tests, all five Phase 6 demos,
the adapted loader/host/fault benches, a 528-case per-context selector bench,
the integrated runtime bench, Phase 4 smoke, strict Verilator lint, Yosys
synthesis, topology inspection, and the two-private-bus SAT proof. The
clock-by-clock production/candidate miter passed 260 cycles while observing
`54` simultaneous fires, `54` deferred reloads, `160` timeouts, both branch
outcomes (`205` true / `64` false), `106` dynamic-selector cases, and `244`
saturated-run cycles. It compared the external action/fault/contract outputs
plus pending state, active controls, cell state/timers/actions, and shift/count
state after every edge.

The mapped candidate retains four context selector banks with four early
decoders each; row-select nets remain distinct and max at fanout `64`, while
candidate addresses are register-driven and no cross-context grant enters the
loader selector. The remaining arbitration-to-load path is still visible in
the runtime equations; local structural evidence cannot determine its routed
delay. The matched full-top generic Yosys+ABC screen is `32,633` production
cells versus `40,369` candidate cells (`+7,736`, `+23.71%`). This is a generic
screening count only, not physical area.

**Decision:** Accept the candidate as locally functionally equivalent and keep
it isolated for physical evaluation. Do not replace production based on this
gate or the generic area count. A future exact-commit hosted run must establish
positive slow-corner setup WNS, zero setup TNS/violations, clean hold and
electrical/signoff reports, and 24-tile fit before any adoption decision.

**Consequences:** The production source tree, workflow files, commit history,
and remote state remain unchanged. The isolated candidate has no hosted GDS,
routed timing, utilization, DRC/LVS, antenna, or tile-fit evidence; Phase 7
remains open.

**Status:** locally functionally proven; physical adoption deferred

## 2026-10-07 — Put the independent reads on the production GDS path

**Context:** `GDS_logs_231c021` identifies commit
`231c02136b137af0975a334495217704866eda66`, but its archived production RTL,
final netlist, and final metrics are byte-identical to `dc22871`. The commit
added the candidate under `experiments/`; the source manifest still selected
`src/`. The retained slow setup failure is WNS `-6.7110816581 ns`, TNS
`-1086.7175058528 ns`, and 281 violations. Its worst path crosses
`sync_value[4]`, `select_request_1`, the shared descriptor read, and context 1's
`action_value[5]`. A successful build did not evaluate the candidate.

**Decision:** Hausen requested the work necessary to fix the issue. Integrate
the two private combinational reads into the manifest-selected loader, host
interface, runtime, and top. Keep one shared 32 x 128-bit storage array and
write port, the 20 ns clock, the loader ABI, both fixed-latency action paths,
and pending-first reload arbitration. The grants select reload enables only;
each context consumes its own read bus. This supersedes the previous decision
to hold the candidate exclusively under `experiments/` for physical evaluation.

Freeze the `dc22871` shared-read runtime under `test/reference/`, excluded from
the production manifest, so the sequential comparison cannot silently compare
the new implementation against itself. Promote the private-read selector bench
and universal SAT miter into the production local gate. Check the synthesized
top's selector inputs against the corresponding context's runtime signals,
registered addresses, distinct row selects, bounded fanout, and absence of
added decoder/selector storage. Adapt the original loader/runtime tests and
default compiler replay to the new internal interface.

**Alternatives considered:** Rerunning the unchanged production sources cannot
evaluate the remedy. Changing the clock, rearm schedule, memory depth, or
features does not follow from this diagnosis. Private reads increase data
selection logic, so their area and routed behavior require measurement.

**Evidence:** The production gate passes 30 host tests, all five Phase 6 demos,
ten standalone RTL benches, the Phase 4 smoke test, strict Verilator lint,
synthesis, topology checks, and the universal two-bus read-equivalence proof.
The runtime reference comparison passes 260 cycles, observing 54 simultaneous
fires, 54 deferred reloads, 160 timeouts, 205 true/64 false branches, 106 dynamic
selector cases, and 244 saturated cycles. Six Cocotb pin-level UART/I2C/SPI
tests also pass at the 20 ns clock. This is exercised sequential equivalence,
not a universal proof of all sequential traces.

The matched IHP-mapped screen reports `552549.5136 µm²` versus the retained
shared-read candidate's `521689.2156 µm²` (`+5.92%`), with the same 5,831
register bits. After CTS/hold repair and global routing, the candidate reports
area `737374 µm²`, utilization `82%`, setup slack `+2.20 ns`, setup TNS `0`,
and hold slack `+0.04 ns`. The retained shared-read screen reports area
`702469 µm²`, utilization `78%`, setup `+0.65 ns`, and hold `+0.03 ns`.
Both screens warn about congestion. These are comparative local screens with
LibreLane 3.0.14/OpenROAD, not the hosted 3.1.0.dev3 flow or full signoff.
Reports and scripts are retained in `/tmp/chimaera-two-read-pnr.Od9KEg/`.

A second map using the retained hosted `AREA 0` synthesis configuration with
local LibreLane 3.0.14 reports area `567788.1300 µm²`. Its mapped topology
checks pass, including the maximum row-select fanout of `64`. The mapped IHP
netlist passes `phase5_loader_top_tb` with the fixed-PDK functional cell models:
serial loading, commit/resume, event action, and timeout all pass at 20 ns.
This is functional gate-level simulation without extracted delays. After
placement this screen reports `605150 µm²` and `67%` utilization; after
CTS/hold repair it reports `724978 µm²`, `81%` utilization, setup `+3.97 ns`,
hold `+0.10 ns`, and setup TNS `0`. Global routing for this map and detailed
routing/extraction for the first map are still running. No extracted timing
or final signoff pass is inferred from these intermediate measurements.

**Consequences:** The next GDS build will exercise the private reads. Production
verification is green; detailed-route/extracted screening is in progress.
Exact-commit hosted setup/hold, electrical constraints, DRC/LVS, antenna, and
tile-fit evidence remain required. Phase 7 is open; no physical closure or
final area reduction is claimed.

**Status:** authorized by Hausen; implemented and locally verified; physical
validation in progress

## 2026-10-08 — Reduce private-read duplication with a shared final bus

**Diagnosis:** The exact `dc22871` hosted report remains the physical baseline:
slow-corner setup WNS `-6.7110816581 ns`, TNS `-1086.7175058528 ns`, 281
violations, standard-cell area `697187 µm²`, utilization `77.2577%`, and clean
hold/DRC/LVS/antenna. Its worst path starts in the loaded input synchronizer,
passes event/rearm logic and `select_request_1` at about `15.29 ns`, reaches the
shared descriptor row/data selection at about `20.93 ns`, and arrives at the
reaction action endpoint at `27.56 ns` against a `20.85 ns` requirement. The
private-read local screen removed that late shared selection from the logical
path, but duplicated four context selectors and two 128-bit data trees, growing
the local screen to about `737374 µm²` and `82%` utilization. The hosted private
read attempt stalled before producing routed evidence.

**Decision:** Use a hybrid Option A/C topology. Keep one four-candidate,
context-local selector per context (eight early 5-to-32 decoders total), then
choose between the two decoded one-hot row vectors with the existing
pending-first `descriptor_select_1` grant. Feed one shared 128-bit read tree and
duplicate its result only at the legacy 256-bit interface boundary. This removes
the duplicated private data trees and eight duplicated decoders while preserving
the same-cycle load protocol, 32 × 128-bit storage, 20 ns clock, pending-first
priority, and descriptor ABI. Option B was not inserted because a registered
request would change the same-edge load schedule and requires a control-protocol
redesign. Option D was screened but the existing arbitration equations already
encode the required priority/deferred-reload behavior, so they remain unchanged.

**Measured local screen:** The exploratory one-selector-per-context/private-bus
variant mapped to `48452` generic top hierarchy cells and retained a row-select
fanout of `126`; it was not selected. The shared-final-bus candidate maps to
`40419` generic top hierarchy cells versus `49388` for the current private-read
baseline, a reduction of `8969` cells (`18.16%`). These are generic synthesis
counts, not IHP area, utilization, routed timing, or signoff measurements.

**Verification:** The candidate passes `bash scripts/local-verify.sh`, including
30 host tests, five Phase 6 demos, all standalone Phase 5 benches, the 260-cycle
runtime comparison and its simultaneous/deferred/timeout/branch/dynamic-selector
and saturation cases, Phase 4 smoke, strict Verilator lint, generic Yosys
synthesis, the hybrid topology checks, and the SAT proof for every decision and
descriptor value on one 32-bit read slice. The four generated production slices
use identical wiring. The optional Cocotb run and native IHP synthesis/P&R were
not available in this environment: the IHP SG13G2 PDK is absent, so no candidate
area/utilization/WNS/TNS/hold/fanout/slew/congestion or route/signoff result is
claimed.

**Consequences:** This is the best locally measured candidate and is ready for an
exact hosted comparison, but it is not yet a physical winner. The next gate must
verify that the shallow final row mux and shared data tree improve the routed
path without recreating the `dc22871` congestion pattern. No commit or push was
made.

**Status:** locally functionally proven; exact hosted physical validation required

## 2026-10-08 — Remove live samples from the mutation/branch cone

**Context:** The exact `39c1395` artifact builds the hybrid shared descriptor
bus. Its SS setup is `-7.130902 ns`, TNS `-815.552449 ns`, with 283 violations,
all launched by the loaded input synchronizer's bit 7. The worst path spends
until `15.267402 ns` computing the mutation-dependent byte branch, then traverses
row selection and the shared descriptor tree before reaching a reaction timer
at `27.939173 ns`. Exact-library/SPEF replay reproduces the failing path.

**Decision:** Precompute both possible sampled-bit branch predicates from
registered state and select the one-bit result with the actual sample. Retain
the predicate module boundary through mapping, and check that no live input
reaches its inputs. Combine independent corruption masks in parallel; every
mask predicate still tests the original shifted byte. Keep the original
mutation/action implementation and all registered behavior. Report PNR timing
at FF/TT/SS and enforce final setup at all corners rather than only typical.

**Alternatives considered:** Explicit layer RC overrides were tested and
removed: OpenROAD already falls back to the technology LEF when the layer
override table is zero. A local archived-placement reroute still underestimates
critical capacitance relative to the final extracted artifact, so a green
global-route result cannot demonstrate closure. Adding pipeline cycles,
relaxing the 20 ns clock, or changing the loader ABI/rearm schedule would violate
the existing contract and was not used.

**Consequences:** Matched local IHP AREA-0 mapping grows from `532631.6352` to
`541146.8788 um2` (`1.60%`), with the same 5795 sequential cells. Universal SAT
proves the new branch for arbitrary inputs, including all four mutation slots;
generic and mapped topology checks confirm two combinational predicates fed
only by registered state. The runtime miter now freezes the old execution
engine as well as the old loader topology. Local RTL and functional mapped
simulation pass. Detailed-route/extracted screening is in progress; Phase 7
and exact hosted signoff remain open. See `agent-docs/SS_SETUP_39C1395.md`.

**Status:** requested by Hausen; implemented and locally proven; physical validation in progress

### 2026-10-09 — Local checkpoint and screening progress

The first four-parameterized-predicate map measured `545380.8948 um2`, but the
flow's unmapped-cell checker rejected its retained `$paramod` module names.
The accepted two-dual-output form measures `541146.8788 um2`. The production
generic hierarchy contains 41475 cells; the experimental private-read runner
still passes its gates after adding the frozen-engine reference to its compile
list. Its separate flat generic ABC screen measures 32992 production cells
versus 40369 private-read cells; these are not IHP areas.

The accepted local physical screen reaches post-GRT area `694027.96 um2`
(`76.9077%` core utilization). Setup repair initially sees 21 estimated failing
endpoints at `-1.914 ns`, then resizes two cells, inserts one buffer, and swaps
one pin to reach `+0.114 ns` before rerouting. It also inserts 26 hold buffers.
The subsequent intermediate report has two FF hold violations at
`-0.0216684 ns`. These estimates do not prove extracted setup or hold closure;
detailed routing is still running. The SS-first corner ordering avoids the
intermediate script's first-corner-only reporting behavior.

A regression using the local LibreLane checker reproduces the old gate
accepting 283 SS failures with a warning and confirms the new setup override
rejects them. A functional-proof checkpoint includes the previously untracked
descriptor miter already required by the verification script, without changing
its contents. No archived GDS logs are staged, and no push is authorized.

## 2026-10-09 — Preserve input latency and enforce electrical signoff

**Context:** The completed local branch-lookahead route has SS setup WNS
-6.309755 ns, TNS -599.086280 ns and 300 violations, FF hold WNS -0.047645 ns
with four violations, 89 SS/21 TT slew violations and ten capacitance
violations per corner. FF setup is +9.416074 ns, TT setup +3.661690 ns; TT/SS
hold is +0.125335/+0.440318 ns. Area is 694344 um2, utilization 76.9426%, with
zero routing DRC and antenna counts. These are local screening numbers, not
hosted signoff. The new uncommitted frontend stage violates bank alignment
and changes input observation latency.

**Decision:** Restore the previously verified frontend rather than retain the
extra register stage. Explicitly require all-corner slew/capacitance gates and
Magic DRC, KLayout DRC and LVS in local and production configurations. Inspect
the exact extracted loads and evaluate physical sizing/buffering on a separate
layout copy; do not modify RTL scheduling or the 20 ns clock.

**Alternatives considered:** Merely repairing the pipeline reset would still
leave the extra cycle. Keeping the PDK's disabled slew/capacitance defaults
would still accept electrical violations. Positive repair-time estimates do
not establish closure, particularly when new wiring has no extracted RC.

**Consequences:** Functional behavior is restored and the full local gate
passes. Actual checker regressions reject each recorded violation type under
both configurations. The repair screen performs 135 resize operations on
117 distinct cells, 11 pin swaps and 40 buffer insertions; its pre-reroute area
is 695478 um2 (+0.16%), with the same 5795 sequential cells. The mapped
functional smoke passes. The reusable repair script reproduces the candidate
netlist exactly, but must be followed by a fresh route, extraction and signoff.
It is local screening tooling, not an automatic hosted repair stage.

**Status:** requested by Hausen; functional and gate corrections verified;
physical repair undergoing fresh extracted validation; Phase 7 remains open

## 2026-10-09 — Repair residual hold and electrical violations from fresh RCX

**Context:** `extracted-repair-v2` closes FF/TT/SS setup with worst slack
10.853827/7.625293/0.273237 ns and zero setup TNS/violations. FF hold still
has two violations, WNS -0.036307 ns and TNS -0.049251 ns. SS has 22 slew
violations and each corner has five capacitance violations. Standard-cell
area is 696071 um2 at 77.1341% core utilization. Full DRC/LVS and final
checker stages were omitted from that screen.

**Decision:** Reapply the existing extracted-load repair to this fresh route,
then reroute and re-extract with all-corner timing/electrical checkers and
Magic DRC, KLayout DRC and LVS enabled. Preserve the clock, ABI, RTL and
pending-first behavior. Keep repair-time timing provisional.

**Alternatives considered:** The native post-GRT screen still fails SS setup
around -6.17 ns and omitted extraction/signoff. It cannot replace this
extracted baseline. An added frontend pipeline has already failed alignment
and is not part of the physical repair.

**Consequences:** The second repair resizes 11 instances and inserts 17
electrical buffers and 30 hold buffers. Pre-route standard-cell area is
696733 um2 (+0.095%), with 5795 sequential cells and identical effective
SDC constraints. Mapped top-level serial load, commit, resume, event action
and timeout pass. Fresh route and full signoff run in
`/tmp/chimaera-ss-fix.JiNkH8/runs/extracted-closure-v3-all/`; final results
are pending. The corner arrays in `resolved.json` are verified as `["*"]`.

**Status:** within requested physical repair; reroute/extraction and full
signoff in progress; Phase 7 remains open

The reusable `scripts/audit-physical-signoff.py` requires both final measured
metrics and completed signoff stages, rejecting missing data rather than
treating it as zero. It rejects the actual residual failures/omissions in
`extracted-repair-v2` and the stopped malformed-override run. Functional proof
and source-build provenance remain separate obligations.

## 2026-10-09 — Preserve source and routed candidates before residual repair

**Context:** The v3 fresh extraction leaves one SS setup failure at
-0.038121 ns, with all-corner hold passing, 15 SS slew failures and FF/TT/SS
capacitance counts 4/3/3. Area is 697169 um2 at 77.2557% utilization; routing
DRC and antenna counts are zero. V2 retains the better SS setup margin
(+0.273237 ns) but two FF hold failures. Neither passes full physical signoff.

**Decision:** Stop the v3 Magic streamout, commit the existing source and
documentation state, and archive the complete physical evidence and matched
PDK on the workspace filesystem before applying further repair.

**Alternatives considered:** A Git-only checkpoint cannot restore the routed
ODB/SPEF that produced the measured slack. Keeping the only copy under `/tmp`
would lose that rollback point after a reboot.

**Consequences:** Both routed candidates and the earlier baseline are preserved
in the ignored `.physical-checkpoints/2026-10-09-pre-residual-repair/` archive.
The archive compares identically with the original files. Its hash, exact view
hashes, results and restore procedure are recorded in
`agent-docs/PHYSICAL_CHECKPOINT_2026-10-09.md`. Source/configuration/repair-script
hashes match the experiment inputs; no additional repair has been applied.
The archive is local and must be copied separately when moving machines.

**Status:** explicitly requested by Hausen; checkpoint prepared and verified;
Phase 7 remains open

## 2026-10-09 — Test an RTL event-matching boundary in the standard TT flow

**Context:** Hausen requested a reproducible implementation while preserving the
Tiny Tapeout template and accepted the RTL-first approach. The prior passing
route includes extracted-load resizing/repair followed by thirteen final ECO
buffers; its generated names and coordinates cannot be replayed reliably against
an arbitrary fresh RTL build. The saved baseline's actual SS critical report
shows four immediate receivers on `loaded_rise_edges[2]`, 0.267974 pF load,
3.409807 ns slew and 2.634577 ns driver delay. The earlier "3600 loads" shorthand
does not describe this net's immediate routed fanout.

**Decision:** First test a retained combinational event matcher per reaction
cell. Preserve the existing event-kind equations and all state/cycle behavior;
keep the pin comparison boundary through ABC mapping so pin-dependent logic
cannot be distributed into downstream action/reload logic. Use the unchanged
Tiny Tapeout source manifest/configuration generator, physical pin template,
6x4 die, 20 ns clock and existing hosted workflow for a fresh build. Keep custom
saved-route ECO replay as a fallback rather than production integration.

**Alternatives considered:** Copying the hardcoded ECO targets/placements would
couple the build to one synthesis and routed database. Adding an input pipeline
would violate the same-edge observation/action contract. The standard resizer
remains responsible for physical hold/electrical repair; the RTL boundary alone
does not guarantee closure.

**Consequences:** Local verification with Cocotb required passes: 30 host tests,
five demos, standalone RTL and 260-cycle runtime equivalence, Phase 4 smoke,
Verilator, synthesis, descriptor/branch SAT and event-matcher SAT. All four
matchers survive generic synthesis with no storage; generic cell count remains
41475, equal to the prior screening log. The Cocotb gate's old substring check
mistook `failures="0"` for a failure; it now checks actual failure/error elements.
All six Cocotb tests pass. These functional/generic results do not establish
physical fit or timing. The new local image is LibreLane 3.1.0.dev3, matching the
hosted version, digest
`sha256:d109140b8f17fc54f4fca998beb8124f4949404ec52e339eebd2250854a18b5a`.

**Status:** authorized RTL candidate; functional PASS; clean physical build
pending; Phase 7 remains open

## 2026-10-09 — Isolate the residual v3 wire loads with a targeted ECO

**Context:** The checkpoint preserves a v3 route with one SS setup failure
(-0.038121 ns), clean all-corner hold, 15 SS slew failures and FF/TT/SS cap
counts 4/3/3. The setup gate `_46743_` drives 0.198567 pF with 1.847082 ns
SS delay. The electrical failures include weak drivers feeding long wires.

**Decision:** Upsize that measured NAND2B gate and insert eight BUF-4 cells:
four isolate weak logic outputs and four split geographically dispersed cap
loads. Preserve the saved sequential state, hold buffers and constraints.
Route/extract/check timing before restarting expensive GDS/full signoff.

**Alternatives considered:** The matched library has no NAND3-2, so those
outputs require buffers instead of an unavailable resize. Repeating broad
hold repair would modify already-passing paths; current changes target the
actual violating loads. Repair-time STA retains stale RC on modified nets
and cannot establish closure.

**Consequences:** The accepted pre-route v4c candidate uses 697290 um2
(+121 um2, +0.0174%), retaining 5795 sequential cells. Netlist connectivity
after collapsing identity buffers and the resized Boolean functions match
the saved route. Top-level mapped loading/event/timeout simulation passes.
Fresh detailed route/RCX/STA is running; extracted results are pending. The
new `--extracted-only` audit gates timing/electrical results before GDS,
while the default audit still requires full physical signoff.

**Status:** within Hausen's requested timing repair; locally proven ECO,
fresh physical validation in progress; Phase 7 remains open

## 2026-10-09 — Reject the v4c physical regression

**Context:** Fresh v4c extraction gives SS setup -0.224404 ns, TNS
-0.444715 ns and two failures, versus v3's -0.038121 ns and one failure.
FF/TT/SS hold passes (+0.112277/+0.309873/+0.640001 ns). SS slew increases
to 27; FF/TT/SS cap counts are 9/8/8. Standard-cell area is 697715 um2.

**Decision:** Retain v4c as a failed experiment. Use preserved v2's
+0.273237 ns SS setup baseline to investigate endpoint-local repair of
its two FF hold failures and independent electrical loads. First investigate
route preservation to limit parasitic changes in unaffected paths.

**Alternatives considered:** The targeted NAND2B resize improves that
gate's measured delay, but promotes another branch/read path to worst slack.
Repeating the eight-buffer experiment without examining the new loads
does not address the observed failure. Positive provisional slack is
insufficient evidence to accept another candidate.

**Consequences:** Both preserved baselines and the rollback commit remain
available. V4c fails the extracted-only audit despite zero route DRC,
antenna and critical connectivity errors. Full DRC/LVS/GDS is incomplete.
No production RTL or timing constraint changed in this experiment.

**Status:** v4c rejected; next physical repair requires fresh verification;
Phase 7 remains open

## 2026-10-09 — Preserve v2 placement and isolate endpoint hold repair

**Context:** V2 has +0.273237 ns SS setup margin but two FF hold failures.
The prior experiments discarded all signal wiring before rerouting; v4c
regressed setup and electrical counts despite improving its target gate.

**Decision:** Use the installed incremental `Odb.InsertECOBuffers` step to
insert exactly two endpoint-local delay cells in the pre-filler v2 route.
Keep original placements locked and reroute affected nets. Measure this
hold-only candidate before applying separate electrical repair.

**Alternatives considered:** Automatic broad hold repair added 30 buffers
in v3. The two measured residual endpoints instead allow an isolated,
identity-preserving repair with a much smaller affected routing set.

**Consequences:** Preparation adds 33 um2 (696104 um2 before rerouting),
retains all 5795 sequential cells and moves zero existing cells. Only two
existing routes change, with two new nets. Connectivity/library-function
checks and mapped top-level loading/event/timeout simulation pass. Fresh
extracted setup/hold/electrical results remain pending.

**Status:** within requested timing repair; incremental route in progress

## 2026-10-09 — Endpoint hold repair passes; isolate electrical repair

**Context:** The hold-only incremental route preserves SS setup margin
at +0.273740 ns. FF/TT/SS setup is +10.863861/+7.625305/+0.273740 ns;
hold is +0.011746/+0.207277/+0.573530 ns, all TNS/counts zero. SS slew
remains 22 and capacitance remains five per corner. Area is 696104 um2.

**Decision:** Retain this timing-passing route as the electrical repair
baseline. Add six driver-local BUF-4 cells and five measured geographic
load-group partitions using incremental routing with existing cells locked.

**Alternatives considered:** Upsizing increases footprint and can require
moving neighboring cells. Inserting nearby identity buffers instead allows
existing placement preservation and accommodates masters without stronger
variants. Cap branches require splitting their wire loads, not merely a
stronger driver with the same capacitance limit.

**Consequences:** Electrical preparation adds 159 um2 (696263 um2 before
routing), retains all 5795 sequential cells, moves zero existing cells and
incrementally reroutes 22 affected nets. Connectivity/functions pass. FF
hold has only 11.746 ps remaining margin; fresh extraction must recheck it.
Full signoff remains incomplete and no electrical pass is claimed yet.

**Status:** hold candidate extracted PASS for setup/hold; electrical ECO
under validation; Phase 7 remains open

## 2026-10-09 — Preserve all-corner extracted closure and run signoff

**Context:** The incremental electrical route passes FF/TT/SS setup
(+11.125743/+7.622675/+0.265928 ns) and hold
(+0.012662/+0.208263/+0.574717 ns), with zero timing TNS/counts, slew and
capacitance violations at every corner. Area is 696263 um2 (77.1554%),
+192 um2 (+0.0276%) versus preserved v2. Route DRC, antenna, critical
connectivity and filtered unannotated counts are zero.

**Decision:** Archive this passing extraction as a rollback checkpoint
and resume full GDS/DRC/LVS in a separate signoff run. Supplement absent
resumed-run bbox/grid metrics using a read-only final-ODB grid probe,
cryptographically bound to the audited database.

**Alternatives considered:** A flow-complete result alone skips physical
signoff in the extraction experiment. Importing metrics from another route
is rejected; the probe can supply only grid/bbox measurements for the exact
ODB, and cannot replace timing/electrical results.

**Consequences:** Both the hold-only and electrical-passing routes are
archived outside /tmp. All original placements and 5795 sequential cells
are retained; mapped simulation/connectivity/functions pass. The preliminary
physical audit passes, but full DRC/LVS and hosted reproduction are pending.
The saved-route ECO is not yet integrated into the ordinary RTL-to-GDS flow.

**Status:** local extracted timing/electrical PASS; full signoff running;
Phase 7 remains open

## 2026-10-10 — Partition loaded-runtime synchronized-input fanout in RTL

**Context:** The latest hosted GDS run reproduced the official-template flow but
failed slow-corner setup at -2.3564955 ns WNS with 81 violating paths. The prior
local positive result came from a saved-route physical ECO (+0.265928 ns SS
setup), which is not reproduced by a fresh RTL-to-GDS run. The failing hosted
cone is rooted at the loaded input-bank synchronized/edge buses feeding both
loaded reaction cells.

**Decision:** Keep one shared first-stage synchronizer per input bank, then add
two parallel registered second-stage views for the loaded reaction cells while
retaining the base view for the contract monitor. Each view captures the same
first-stage sample on the same clock edge and computes its own previous sample
and edge signals. This partitions physical fanout without changing the ABI,
event equations, CDC behavior, fixed latency, or external-input cycle timing.

**Alternatives considered:** Adding a pipeline stage would change event latency;
changing the clock or timing constraints would mask rather than repair the
physical path; and replaying the saved ODB/buffer ECO would not make the ordinary
hosted RTL flow reproducible. Those alternatives are rejected.

**Consequences:** Full local functional, equivalence, lint, and generic
synthesis/topology gates pass. The local IHP hardening command cannot run because
the PDK/tools are not installed in this workspace, so hosted fresh P&R remains
the acceptance test for the timing objective.

**Status:** RTL candidate verified locally; exact hosted GDS validation pending

## 2026-10-11 — Replace optimized-away loaded input views with structural consumer banks

**Context:** Hosted GDS run `38058058912` for commit `13d38b9` reached final GDS,
DRC, LVS, antenna, and hold checks but failed slow-corner setup at WNS
`-5.904806 ns`, TNS `-199.942141 ns`, with 160 violations. The uploaded mapped
netlist showed the added `sync_value_view_1/2` registers had been optimized into
buffers from the original `sync_value` flop; the intended physical launch-point
partition therefore did not exist.

**Decision:** Split the loaded front end structurally into one shared
`chimaera_input_sync_stage` and three separate, hierarchy-preserved
`chimaera_input_consumer_bank` instances. The contract monitor, loaded reaction
cell 0, and loaded reaction cell 1 now each receive a distinct second-stage
register bank while capturing the same first-stage sample on the same edge.

**Alternatives considered:** Keeping equivalent duplicate registers in one
module is rejected because the hosted synthesis merged them. Independent full
synchronizers per reaction cell are rejected because they would weaken the
shared CDC sample alignment. Adding a pipeline stage, changing the 20 ns clock,
or relaxing constraints remains rejected.

**Consequences:** The RTL and test benches preserve the two-flop external-input
latency, edge equations, ABI, and fixed scheduling. Local verification passes;
focused generic synthesis reports distinct loaded consumer hierarchy with 16
register cells per bank and zero structural problems. Hosted all-corner timing
and signoff remain the acceptance gate.

**Status:** structural RTL candidate verified locally; hosted GDS validation pending

## 2026-10-11 — Reject VSRC and ABC warnings as the GDS failure cause

**Context:** The supplied `9801429` excerpt reports deferred errors for all
three PNR corners but omits the checker name. The existing full IHP run for
`13d38b9` uses the same Tiny Tapeout power setup and emits the same
`VSRC_LOC_FILES` warning and ABC driving-cell messages. Its VPWR/VGND grids are
connected, its power-grid violation count is zero, and its final deferred
errors explicitly identify setup, maximum-slew, and maximum-capacitance
violations.

**Decision:** Do not add a guessed `vsrc.loc`, alter VPWR/VGND definitions, or
disable corner checkers. `VSRC_LOC_FILES` is an IR-drop source-location input,
not evidence of a disconnected PDN in this block. The next repair must use the
latest supplied checker section or per-corner metrics to target the actual
setup/slew/capacitance failures.

**Consequences:** No source or flow configuration was changed. The current
RTL candidate still passes local functional, lint, equivalence, topology, and
generic synthesis gates; hosted physical closure remains unverified.

**Status:** PDN/ABC hypotheses rejected by artifact evidence; exact `9801429`
checker metrics remain the acceptance input for the next physical repair

## 2026-10-11 — Allow physical repair inside preserved input-bank boundaries

**Context:** The structural `9801429` candidate preserves the loaded
second-stage banks, but its hierarchy instances were also marked
`dont_touch`. That can prevent the physical flow from inserting legal repair
buffers or resizing around the very fanout boundaries introduced to address
the failing path.

**Decision:** Retain `keep_hierarchy` on every input-bank instance and retain
`keep`/`dont_touch` on the synchronizer state registers, but remove
instance-level `dont_touch`. This preserves separate logical launch banks and
CDC state while allowing LibreLane/OpenROAD timing and electrical repair.

**Consequences:** Local simulation, lint, generic synthesis, topology, and
equivalence gates pass, and the mapped netlist still contains distinct
`loaded_bank`, `loaded_cell0_bank`, and `loaded_cell1_bank` instances. Hosted
per-corner setup/slew/capacitance metrics are still required; this is a
physical-repair candidate, not yet a closure claim.

**Status:** candidate implemented and locally verified; exact hosted GDS
validation pending

## 2026-10-11 — Make descriptor reads private to each execution context

**Context:** The latest supplied hosted artifact `GDS_logs_aaf1073` has clean
PDN, IR-drop, route DRC, antenna, and Magic DRC evidence, but its slow corner
still reports setup WNS `-3.213945 ns`, TNS `-82.823692 ns`, 76 setup
violations, 396 slew violations, and six capacitance violations. The worst
path runs from the loaded cell-0 input bank through event matching and the
descriptor/rearm cone. The existing hybrid read path lets the pending-first
cross-context grant select the shared final descriptor bus, so that grant is
inside the late data cone.

**Decision:** Give each context a private 128-bit combinational descriptor
read bus. Retain the shared 32 × 128-bit memory and write port, duplicate the
context selector banks as needed for the four 32-bit read slices, and leave
pending-first arbitration controlling only `load_0`/`load_1`. Preserve the
descriptor ABI, same-edge action behavior, fixed latency, and two-cycle
rearm schedule.

**Alternatives considered:** Adding a pipeline stage, changing the 20 ns
clock, relaxing corner checkers, or adding a guessed `vsrc.loc` would alter or
mask the physical contract. Reusing the hybrid shared bus leaves the observed
cross-context late grant in place. Those alternatives are rejected.

**Consequences:** The local functional/equivalence, lint, generic synthesis,
and topology gates pass. The private buses duplicate combinational read logic
and may increase area or routing pressure; exact hosted GDS setup, slew,
capacitance, and signoff evidence remain mandatory.

**Status:** RTL candidate implemented and locally verified; hosted physical
validation pending

## 2026-10-14 — Gate detailed routing on global-route congestion

**Context:** The 12-thread local CMOS5L run spent about 74 minutes in the
first detailed-routing pass. Post-GRT Metal3 demand was 101.00%, with 15,401
of 16,435 overflow units on that layer. Cell area rose from 583,273 um^2 at
placement to 739,976 um^2 after repair (64.63% to 82.00% utilization);
post-CTS hold repair inserted 6,300 buffers. Both preserved runs show the
same horizontal-layer bottleneck. The 6x4 template permits Metal2 through
Metal4; Metal3 is the only preferred horizontal signal layer in that range.

**Decision:** Preserve both runs and test `GRT_LAYER_ADJUSTMENTS` as
`[0, 0, 0.15, 0, 0]`, reserving 15% of Metal3 routing resources. Set
`GRT_ALLOW_CONGESTION` false so unresolved overflow fails before expensive
detailed routing. This is a congestion-control experiment, not a proven ECO.
Use the verified modern IO/PDN variable names and retain 12-thread settings.

**Alternatives considered:** Increasing threads alone did not resolve the
observed bottleneck. Lowering placement density is ineffective here because
the placer already raised the requested 70% to its feasible 73%. Enlarging
the allocation or using TopMetal1 for signal routing would violate the fixed
template. RTL changes require further net-level evidence if the config trial fails.

**Consequences:** The trial may fail earlier at global routing and provide
measurable evidence for the next repair. Timing constraints, repair margins,
RTL behavior, all-corner gates, and physical signoff requirements remain in place.
Support-tools, PDK, and tool versions are recorded in the matching flow entry.
Final area/timing and routing improvement are still unverified.

**Status:** User authorized stop/diagnose/fix/restart; config trial started,
physical validation pending

## 2026-10-14 — Use measured Metal3 capacity and resume saved placement

**Context:** The 15% trial failed with 312 global-route overflow units,
including 301 on Metal3. The earlier explanation of that trial was incomplete:
zero layer entries had not eliminated the inherited 30% global reduction.
Measured Metal3 resources increased from 194,422 to 243,370 when its layer
adjustment was set to 15%, while physical resources were 296,058.

**Decision:** Clear `GRT_ADJUSTMENT` globally and set layer reductions explicitly
to `[0.3, 0.3, 0, 0.3, 0.3]`. Use actual Metal3 capacity with unchanged Metal2
and Metal4 reductions. Retain `GRT_ALLOW_CONGESTION=false`. Resume the official
flow from the unchanged saved post-CTS state in `src/runs/m3-capacity`.

**Alternatives considered:** Another full synthesis/placement run would change
the test input and add work unrelated to the routing-capacity correction.
RTL edits are unnecessary for this measured global-route failure. Additional
signal layers or allocation changes violate the fixed template.

**Consequences:** The controlled checkpoint test and production flow both
show zero global-route overflow with Metal3 at 67.77% demand and 10-second
routing runtime. Cell area remains 740,701.58 um^2 (82.08% utilization).
The full flow has advanced to antenna repair. Using more actual routing
resources may still expose detailed-route congestion; no final timing,
electrical, or signoff success is inferred. Earlier SS/TT values inherited
in intermediate state metrics are not fresh measurements and cannot be used
as current timing evidence.

**Status:** Measured global-routing correction implemented under existing user
authorization; supersedes the 15% trial; final physical validation pending

## 2026-10-14 — Restart interrupted detailed routing from its input checkpoint

**Context:** The user stopped the previous run and requested another restart.
No containers remain, and the temporary tool/PDK installation has disappeared.
The last preserved routing progress was 20% of iteration zero with zero
intermediate violations. The completed post-GRT state has 742,030 um^2 cell
area and 82.23% utilization; inherited corner metrics are not final signoff.

**Decision:** Restore the pinned environment in ignored `.local-cmos5l/`
storage and start detailed routing from the completed post-GRT STA state in a
new run directory. Preserve all earlier evidence and retain 12 threads.

**Alternatives considered:** Repeating synthesis, placement, CTS, and global
routing adds unnecessary work because their saved checkpoint is intact.
Partial detailed-routing iterations have no completed state to resume.

**Consequences:** Detailed routing restarts its first iteration. The fixed
6x4 geometry, 20 ns constraints, RTL, and signoff gates remain in force.
The new result still requires extracted timing, electrical, DRC/LVS, and
submission evidence before Phase 7 can close.

**Status:** User authorized restart; pinned environment restoration underway.
Restoration completed; the new detailed-routing process is active with the
resolved configuration verified. Final physical validation remains pending.

## 2026-10-15 — Recover routed geometry before selecting a short repair

**Context:** The user authorized stopping the practically stalled run and
diagnosing four remaining Metal2 shorts. Live checks at 14:13:27 and
14:13:38 IST found the container and routing process already absent. Exact
termination time is unknown; the latest stdout mtime is 12:59:46.975061788
IST, ending at iteration 60, 30% complete, with four shorts. No routed
database or violation report survived because snapshots and periodic reports
were disabled and the routing command never returned. Post-GRT area remains
742,029.72 um^2 (82.23%); no fresh routed timing exists.

**Decision:** Preserve all original evidence and archive the run, launcher,
logs, and physical configs in `.local-cmos5l/preserved-20261015/`. Check
the saved input geometry and replay the identical pinned official-flow
checkpoint with per-iteration ODB snapshots and DRC reports enabled in a
separate run. Recover coordinates and conflicting nets before selecting
targeted rip-up/reroute, a controlled Metal2 capacity trial, or an RTL ECO.

**Alternatives considered:** Guessing a capacity reduction or changing RTL
without a report would not establish the short mechanism. The previous
process cannot be resumed from its in-memory iteration because no snapshot
exists. The fixed template and timing contract exclude allocation growth,
clock relaxation, and pipeline changes.

**Consequences:** Recovering the missing geometry requires additional routing
runtime. Diagnostic snapshots permit inspection and future restart without
discarding progress. All-corner setup/hold/slew/cap, DRC/LVS, GDS, and precheck
remain required; no physical success is claimed and no commit/push is allowed.

**Status:** Diagnostic recovery authorized by the user's 2026-10-15 request;
cause and targeted repair remain unproven.

The input ODB geometry check returned zero TritonRoute violations. The
separate diagnostic replay started at 14:16:45 IST and is active with 12
threads. Its resolved config differs only in snapshot/report output controls
and `DRT_OPT_ITERS=55`; this diagnostic cap seeks the geometry previously
seen at iteration 54 before another stalled stubborn pass. It does not
disable any checker or change timing. All other resolved keys and the
production config hash are unchanged. A route with remaining shorts is
expected to fail the normal DRC gate and will require a targeted new trial.

At 19:18:29 IST, stop the diagnostic replay at stubborn-tile iteration 36,
40% complete. It had 79 violations, including 44 Metal2 shorts and 30
Metal2 spacing violations, with snapshots through `drt_iter35.odb`. The
replay is practically stalled and diverged from the original four-short
trajectory. Preserve its snapshots as diagnostic evidence, then inspect the
latest ODB offline. Do not treat this route as a repair candidate or infer
RTL/capacity causation from it; any next routing trial must start from the
unchanged checkpoint in a new directory and retain all signoff gates.

## 2026-10-15 — Measure a Metal2 guide reservation change in isolation

**Context:** The diagnostic replay preserved conflicting Metal2 net pairs and
coordinates but diverged from the original four-short trajectory. Conflicts
span unrelated signals and clock nets. A pinned-command probe found no
`remove_routes`/`remove_route` interface after loading the routed snapshot.
Neither an RTL cause nor a specific capacity or via mechanism is established.

**Decision:** Exercise the user's authorized controlled-capacity fallback in
`runs/cmos5l-m2-reserve40-20261015`. Rerun official global routing and subsequent
stages from the unchanged saved checkpoint with Metal2 capacity reservation
increased from 0.3 to 0.4; keep every other routing policy and timing constraint.
Enable snapshots and per-iteration reports to retain diagnostic evidence.
Treat the setting as experimental until measured against the full acceptance
criteria. Preserve `src/config.json` and every previous run.

**Alternatives considered:** The simple targeted rip-up commands are absent
from this pinned build. Direct database surgery would need a separately
validated method and is not justified by the recovered reports. Changing RTL
has no demonstrated topology basis. Repeating the unchanged guides has already
produced a stalled replay. Reserving an extra ten percentage points tests a
single guide-capacity hypothesis with all overflow and signoff gates active.

**Consequences:** More Metal2 reservation may shift traffic to Metal3/Metal4
or fail the strict global overflow gate. Success requires a completed route
and fresh extracted setup/hold/slew/cap at all three corners, DRC, LVS, GDS,
and Tiny Tapeout precheck. Fixed geometry and 20 ns timing remain immutable.
Inherited post-GRT cell area is 742,029.72 um^2; no new routed area or timing
result exists at launch. The manifest records source and trial identity.

**Status:** User authorized continuation of the controlled routing trial;
launched at 19:55:09 IST in container `ce3ee9e46c68`. Results pending.

The first measurement passed: global routing took 16 seconds with zero
overflow on Metal2/Metal3/Metal4, wirelength 3,528,727 um, and unchanged cell
area 742,029.72 um^2. Metal2 utilization was 73.09%, Metal3 68.24%, and
Metal4 31.76%. The flow advanced to antenna repair. Detailed-route convergence
and extracted timing/electrical/signoff remain unmeasured.

## 2026-10-16 — End the 40% Metal2 reservation trial at its cutoff

**Evidence:** Iterations 42–45 each completed with 81 intermediate routing
violations: 27 Metal2 spacing, 46 Metal2 shorts, and 8 Metal4 shorts.
Iteration 46 reached 10% after 13:31 with the same count. OpenROAD remained
CPU-active, so a quiet log alone was insufficient to declare a dead process.
The repeated completed counts and the user's fixed 01:45 IST cutoff justify
ending this trial without claiming it could never converge.

**Decision and execution:** Stop only container `ce3ee9e46c68` with a
15-second grace period. Launcher finish time is 2026-10-16 01:45:48 IST,
exit 137; Docker confirms it is no longer running. Preserve the complete
run, snapshots through iteration 45, reports, and log. Exit 137 here follows
the requested stop and does not establish an out-of-memory failure.

**Consequences:** The 40% reservation remains an unaccepted experiment;
it stopped with more violations than the original four-short run. Metal4
reports show a cluster near (241, 293), while Metal2 reports include signal,
clock, and power conflicts. Inspect saved ODB geometry and connectivity to
test via and guide mechanisms before another isolated routing trial. A
specific RTL cause remains unproven. Production configuration, 6x4 geometry,
20 ns timing, and all signoff gates remain unchanged. Final extracted
all-corner timing/electrical checks, DRC/LVS, GDS, and precheck remain open.
Evidence hashes and initial coordinates are recorded in `flow.md`. No commit
or push was performed.

## 2026-10-16 — Selective reroute using a validated database copy

**Context:** The saved iteration-45 geometry contains unrelated signal-wire,
signal-via/clock-wire, and signal/power-via conflicts. A fresh router DRC check
reproduces all 54 shorts but reports 26 spacing markers instead of 27 and names
one additional signal net. Broad Metal2 reservation did not close the route.
The Tcl `remove_routes` command is absent, but exact pinned-source inspection
confirms existing-route import, and the public OpenDB wire-removal API exists.

**Decision:** In a separate run, remove only the 63 signal-net routes named by
the union of the saved and freshly checked marker reports. Preserve clock and
power routes at preparation. Resume the official full detailed-routing stage
using unchanged guides and all downstream gates. This tests route-history/local
repair behavior without a new capacity change or RTL ECO. The user's original
targeted-reroute authorization and current "do it" cover this isolated trial.

**Alternatives considered:** Repeating the stalled worker without change has
an established plateau. Another global-capacity sweep lacks a stronger causal
basis. Direct editing of individual segments could introduce disconnections;
removing complete selected routes preserves logical connectivity and lets the
normal router recreate them. Power-via removal would need separate power-grid
justification and is not part of this experiment. No RTL cause is established.

**Verification and consequences:** Exact topology, placement, guides, special
routes, and every unselected wire encoding matched before/after and on ODB
reload. The manifest stores selected nets, hashes, and retained-route identity.
This verifies preparation only, not routed connectivity or signoff. The full
router may change additional nearby routes during repair. Keep the prior 40%
Metal2 reservation and 64 routing iterations for an isolated comparison; the
production config remains untouched. Full extracted all-corner timing and
electrical checks, DRC, LVS, GDS, and precheck are still required at 6x4 and 20 ns.

**Status:** Preparation verified; official trial launched at 01:53:35 IST in
`runs/cmos5l-targeted-ripup-20261016`, container `ae9a1acdaff4`. Results pending.

## 2026-10-16 — End selective reroute at the user's elapsed checkpoint

**Evidence:** Completed iterations 40–42 retained 21 intermediate markers.
Iteration 43 reduced the live count to 19 at 70%, after 73:09 elapsed.
The process was improving slowly; calling it dead or conclusively stalled
would overstate the evidence. The user requested action after the 11:45 IST
checkpoint had passed.

**Decision and execution:** End this bounded trial and inspect its retained
geometry before another run. Stop container `ae9a1acdaff4` with a 15-second
grace period. Launcher finish time is 2026-10-16T12:30:15+05:30, exit 137
following the requested stop. Preserve all logs, snapshots, and reports.

**Consequences:** The best latest saved state is iteration 42 with 21 markers;
the live count of 19 has no completed saved snapshot. This improves on the
81-marker capacity-trial endpoint but does not close routing or establish
physical signoff. Inspect the matching `drt-run-1` report and ODB next.
No RTL cause has been established. Keep 6x4, 20 ns, and all signoff gates.
No commit or push was performed. Artifact hashes are recorded in `flow.md`.

## 2026-10-16 — Preserve antenna repair and minimize the next reroute set

**Context:** The full selective-reroute log shows an initial zero-marker
completion followed by 71 antenna-net violations, 84 diode insertions, and
a second detailed-routing invocation. The stopped snapshot belongs to that
second invocation. Previous status messages omitted this distinction.
Its iteration report has 21 markers; a fresh independent router check finds
24. Concrete geometry shows wire intersections and signal-via conflicts,
including `net1457` against the clock trunk. No RTL-specific cause is proven.

**Decision:** Retain the post-antenna snapshot and all inserted diodes, and
remove only a minimum-cardinality signal-net cover of both marker reports.
Exactly 15 selected nets cover every marker. Keep all other routes as input,
then resume the unchanged official detailed-route and downstream flow in
`runs/cmos5l-postantenna-cover-20261016`.

**Alternatives considered:** Using the pre-antenna zero-marker database as
signoff input would leave measured antenna failures unresolved. Removing all
marker endpoints again increases routing disturbance; an exact cover tests
a smaller footprint. Capacity changes, power/clock edits and RTL ECOs have
no stronger causal evidence from this inspection.

**Verification and consequences:** Exact source topology/placement/guide/
special-route/unselected-wire equality holds before/after and after reload.
All 84 added instances are independently confirmed as antenna diodes and
retained. These checks validate the prepared input only. The normal router
may change neighboring routes, and future antenna repair may insert more
diodes. Preserve 6x4, 20 ns and all signoff gates; config equals the previous
trial. Inherited metrics remain stale until replaced by fresh extraction.

**Status:** Trial launched 2026-10-16T13:01:13.964459+05:30 in container
`be127686bb0f`; pin access active. An earlier startup-only ownership failure
is preserved separately. Full closure remains pending. No commit or push.

## 2026-10-16 — Stop the one-short trial and isolate its wire/via conflict

**Context:** The minimum-cover trial reached one Metal2 short in iteration 48
and retained it through completed iterations 49–52. Iteration 53 still had
one at 90%, 42:02 elapsed, when the agreed 16:15 IST checkpoint had passed.

**Decision:** Stop container `be127686bb0f` and preserve all artifacts rather
than extend the checkpoint. Launcher finish: 2026-10-16T16:22:10+05:30,
exit 137 following the operator stop. Latest saved state is iteration 52.

**Evidence and consequences:** The remaining marker involves `_10146_` and
`_10149_` at approximately (257.28,254.23) micrometres. Saved geometry shows
an `_10146_` wire intersecting an `_10149_` Via1_YY enclosure. Inspect pin
access and the nearby segments before choosing the next isolated repair.
This trial demonstrates a smaller residual conflict set, not physical
closure. All antenna diodes and saved evidence remain. Keep 6x4 and 20 ns;
all final signoff obligations remain open. Hashes are in `flow.md`.

**Status:** Trial stopped; single-conflict geometry extracted. No new trial,
RTL/config edit, commit, or push at this checkpoint.

## 2026-10-16 — Repair the wire-side net of the confirmed final short

**Context:** Independent router checking reproduces the one saved short
exactly. `_10146_` wire metal overlaps the `_10149_` via enclosure by 35 nm
in y. Both nets have two terminals and guides; they connect to input B and
output Y of the same NAND4 cell. The previous cover selected the via-side
net `_10149_` for rip-up, leaving `_10146_` as retained input at preparation.

**Decision:** Remove only `_10146_`'s whole route from a separately validated
database copy, preserving `_10149_` as input. Resume the unchanged official
flow in `runs/cmos5l-single-wire-20261016`. This tests the other side of the
specific conflict with one-net initial disturbance.

**Alternatives considered:** Further waiting passed the agreed cutoff with
the same marker. Repeating the prior multi-net selection needlessly expands
the preparation footprint. Manually shifting the via/segments could lose
connectivity or introduce enclosure/spacing errors. Neither an RTL change
nor a capacity sweep follows from this local two-net evidence.

**Verification and consequences:** Logical connectivity, placement, guides,
special routes, retained diodes and every unselected wire encoding match
before/after and on reload. The source snapshot and production config hashes
remain unchanged. Normal routing can change nearby nets and antenna repair
can add diodes; preparation equality is not signoff. Keep 6x4, 20 ns and all
extracted timing/electrical/DRC/LVS/GDS/precheck gates.

**Status:** Official trial launched 2026-10-16T18:25:37.611555+05:30; results
pending. Evidence and preparation hashes are in `flow.md` and the manifest.
No RTL/config edits, commit, push, or evidence deletion.

## 2026-10-16 — Continue the converging reroute after eight antenna insertions

**Context:** The single-net trial's first detailed-routing invocation reached
zero markers. Antenna checking then measured eight net/eight pin violations,
and the enabled official repair inserted eight diodes. Its second routing
invocation reduced completed counts from 2,390 through 866, 437, 186 to 140.

**Decision:** Continue the active second invocation in the background while
completed-iteration counts decrease. Distinguish the initial routing result,
remaining antenna repairs, and final signoff instead of reporting only the
latest marker count as the entire trial's outcome.

**Consequences:** The original short has been cleared in a completed route,
but antenna and routing closure must both hold on the final database. Fresh
all-corner extracted setup/hold/electrical checks, DRC/LVS, GDS and precheck
remain required at 6x4 and 20 ns. No new physical policy or RTL change.

**Status:** At 19:35:41 IST, container `df9c41349999` active; second invocation
iteration 13 at 40%, latest completed count 140. Signoff remains open.

## 2026-10-16 — Preserve routed closure and diagnose extracted failures

**Context:** The single-wire trial completed its final detailed-routing
invocation at zero markers after antenna repair rounds inserting 8+1+4
diodes. The separate antenna check reports zero net/pin violations; routing
DRC checker passed. All-corner RC extraction and post-PnR STA completed,
and GDS streamouts exist. Magic DRC is running as of 22:15 IST.

**Measured result:** Slow setup WNS -1.658124 ns, TNS -7.441296 ns, 16
violations. Fast hold WNS/TNS -0.014600 ns, one violation. Slew counts
fast/slow/typical are 0/290/34; cap counts are 14/12/13. Other setup/hold
corners pass. Exact per-corner values are recorded in `flow.md`.

**Decision:** Let the remaining physical checks complete and preserve the
routed evidence. Diagnose the extracted slow branch-lookahead feedback
path and fast program-loader hold path before choosing a repair. Route-zero,
antenna-zero and generated GDS do not overcome measured timing/electrical
failures. Do not accept this run as final signoff or infer an RTL cause yet.

**Consequences and status:** Phase 7 remains open. Require a new passing
extracted result after any repair, plus complete DRC/LVS/GDS/precheck evidence.
Maintain 6x4, 20 ns, original pipeline behavior and all error gates. No RTL
or config change, commit, push, or evidence deletion in this inspection.

**22:36 IST follow-up:** Magic DRC remains CPU-active (99.6%, 51:47 CPU),
with no report result yet. Do not stop it based on log silence. Extracted
setup paths share A221OI_1 output stages in both branch-lookahead blocks
with about 0.10 pF load and 1.7 ns cell delay. The matched library has no
larger A221OI variant, so targeted load isolation/buffering warrants testing
before any RTL change. NOR3 sizing and over-capacitance buffer branches are
additional physical candidates. No repair is selected or applied yet;
preserve this routed baseline and finish its physical evidence first.

## 2026-10-17 — End waiting; use completed physical baseline for timing repair

**Evidence:** The single-wire flow finished at 2026-10-16T23:12:38+05:30
with exit 2 after all 80 stages and final view export. Final metrics show
zero Magic/KLayout DRC, antenna and LVS errors. Extracted setup, hold,
slew and capacitance failures remain as recorded in `flow.md`; precheck
is not established.

**Decision:** Do not wait on the completed run or call it signoff. Preserve
its routed artifacts as the physical-clean baseline and prepare a separate
evidence-based physical timing/electrical repair, starting from the measured
branch-lookahead loads, overloaded drivers and fast hold path. A repair must
be followed by fresh routing, extracted all-corner checks and physical checks.

**Constraints:** 6x4, 20 ns and original RTL/pipeline behavior remain fixed;
no constraint relaxation, commit, push or evidence deletion. Phase 7 stays open.

## 2026-10-17 — Test extracted-load isolation while preserving original signal placement

**Context:** The archived single-wire baseline passes routing, antenna,
Magic/KLayout DRC and LVS, but fails slow setup (WNS -1.658124 ns,
TNS -7.441296 ns, 16 violations), fast hold (-0.014600 ns, one violation),
slew (fast/slow/typical 0/290/34) and cap (14/12/13). Exact diagnostic replay
reproduces its extracted slacks. Actual long weak-driver nets include
`_35950_/Y` with 4.285561 ns cell delay and 5.509247 ns slew. Baseline
signal-cell area is 743254 um2; core area is 902417 um2. Physical fit and
functional equivalence must remain separate from timing acceptance.

**Decision:** Within the authorized physical repair scope, test 91 BUF_4
insertions plus one DLYGATE4SD1_1, confined to 67 identified nets. Use
spatial load partitioning for cap failures and buffer isolation for slew
failures and four branch-lookahead A221OI/NAND4 outputs. Add delay only
on the dedicated fast-hold endpoint data net. Verify X=A for inserted
masters against all three libraries and preserve every original signal
cell's master, placement, orientation and connectivity modulo those cells.

**Placement evidence:** Fill_1/fill_2 removal alone leaves fragmented gaps
too narrow for BUF_4 because decap fillers still occupy available space.
The accepted preparation uses adjacent physical-only filler/decap intervals,
removes 176 selected decaps and moves zero original signal cells. Bounded
legalization and packing prototypes were rejected before flow launch and
their evidence remains preserved. The final candidate passes independent
connectivity/placement/untouched-wire/special-route checks and OpenROAD
placement validation. Keep 50,798 unselected raw wire encodings unchanged
in the prepared ODB. Reinsert physical fill through the official flow.

**Alternatives considered:** Unavailable stronger A221OI/NAND4 masters,
indiscriminate hold-buffer removal, broad RTL changes and full signal-route
rip-up lack justification for this first trial. Moving nearby original logic
was investigated during preparation but selected decap footprints permit
the smaller placement delta. NOR3 sizing is deferred pending extracted
results from the chosen changes.

**Replay and acceptance:** Preserve the baseline archive before mutation
(SHA256 `61fb92d8ed8414ed848696551ff1b7343156e2bf6fc151fddfd7e8456658063f`).
Use the exact actual resolved config, including its experimental 0.4 Metal2
reservation, in a separate run. Start at official global routing and skip
only post-GRT timing optimization to retain the controlled ECO; retain all
validation/checker stages and antenna repair. No timing constraint changes,
pipeline changes or production-config acceptance. Fresh extracted all-corner
setup/hold/slew/cap, antenna, DRC/LVS, GDS and Tiny Tapeout precheck remain
mandatory. Record precheck's host Python layout API and pinned container
DRC binary versions explicitly rather than conflating them.

**Status:** Trial `cmos5l-load-isolation-decap-slots-20261017` launched
2026-10-17T00:39:26.499861+05:30. Repair benefit, final area and signoff are
unmeasured until the official reroute/extraction completes. Phase 7 open;
no commit or push. Production config SHA256 remains
`46f5234857a31fdc45f306e8c22bd81f98f0b4cda1003d88e04cf4991428deca`.

**00:40:58 IST result:** Official GRT failed with 525 overflow units
(Metal2/Metal3/Metal4 36/458/31) after all 50 extra iterations on 159 nets.
The retained routed wires occupy the remaining grid. No repair timing/area
acceptance or signoff result can be inferred. Precheck did not run because
GDS was never generated. Preserve the trial; obtain geometric congestion
evidence before considering a narrowly selected neighbouring-net reroute.
No congestion-gate bypass is accepted.

## 2026-10-17 — Free only geometry-selected neighbours of ECO congestion

**Context:** Official ECO GRT fails at 525 overflow units while only 159
changed/new nets are routed around retained wires. Exact official-environment
diagnostic reproduction identifies 519 overloaded gcells, predominantly
horizontal Metal3, with the same summed overflow. Zero-capacity local
edges explain why low total grid demand is insufficient to prove routability.

**Decision:** In a separate trial retain the same 92-cell ECO and release
200 existing signal routes selected by actual directional wire intersection
with those marked gcells. Use greedy coverage weighted by released wire
length, requiring each marker's overflow plus one neighbouring occupancy.
Record all candidates, markers, selections and hashes in `neighbour-plan.json`.
This selection is justified by congestion geometry, not a blind parameter
sweep. Keep clock/power routes and all original signal-cell placement fixed.

**Alternatives considered:** Do not bypass the failed congestion gate, alter
layer reservations, relax timing constraints or broadly rip up all wiring.
The measured regions support a bounded neighbouring-route experiment before
any larger reroute. A different typical-only diagnostic is not used to select
routes because it does not exactly reproduce the official failed routing.

**Consequences:** The selected 200 routes total 69,545.135 um. Including
the original ECO, 267 original nets may reroute; 50,598 original raw wire
encodings and special routes remain identical in the prepared ODB.
Connectivity modulo the verified noninverting added cells, original cell
masters/placements/orientations/statuses and placement legality pass again.
Any final timing, antenna and DRC/LVS outcomes must be freshly measured;
local geometric coverage does not guarantee congestion or signoff closure.

**Status:** `cmos5l-load-isolation-neighbours-20261017` launched detached at
2026-10-17T00:48:25.243992+05:30, PID 818855. Exact baseline resolved config,
6x4 and 20 ns retained; only post-GRT timing optimization skipped. All
verification/checker stages remain enabled. Phase 7 open; no commit/push.

**00:50:26 IST result:** The 200-neighbour trial worsened official GRT
overflow to 1,616 (Metal2/Metal3/Metal4 95/1,378/143) on 359 nets and exited
2. No detailed-route/extracted timing result exists. Preserve this failed
trial and its explicit precheck-not-run record.

**Next physical decision:** Keep the identical measured-net ECO and fixed
original signal-cell placement, and test a full signal-network reroute in
a separate directory. Two partial-route failures make the retained-signal-
wire restriction an unpromising continuation strategy. Trace and preserve
the entire original clock tree, all sequential clock endpoints and power
special routes. Do not alter layer reservations, clock constraints, RTL,
pipeline or checker enables. The broader routing delta is explicit and
rollback-safe through the verified archived baseline; closure is unproven.

**Signal-reroute preparation and launch:** Independent verification and
placement checks pass for `cmos5l-load-isolation-signal-reroute-20261017`.
Release 50,311 retained signal routes in addition to the original ECO's
67 changed nets. Preserve 458 traced clock-tree routes, every one of the
5,827 sequential clock sinks, clock diodes/dummy loads, and special power
routing. No original signal-cell movement or further topology changes.
Same 91 buffers and one delay cell, exact baseline trial config and all
checkers. Detached launch at 2026-10-17T00:54:10.189524+05:30, PID 822033.
The larger signal reroute is explicit; final results are pending, not signoff.

## 2026-10-18 — Diagnose pin-access failure before restarting the signal reroute

**Context:** The user reported accidentally stopping the last run. Durable
completion evidence instead records flow exit 2 at 01:01:27 IST on October
17: GRT passed with zero overflow, then DRT failed with `DRT-1231` on 51
distinct pins. No flow process is active at this inspection.

**Decision:** Preserve the failed run and its completed antenna-repaired
pre-DRT checkpoint. Diagnose actual pin geometry and routing access before
preparing a separate continuation. Do not blindly relaunch identical inputs.

**Alternatives considered:** Restarting the same inputs would not address
the recorded tool error. Returning to synthesis or changing RTL is not
justified by this physical pin-access evidence.

**Consequences:** The archived baseline remains available for rollback.
Fresh extracted timing and full physical/precheck evidence are still required.

**Status:** Recovery assessment recorded; no new physical trial launched.

## 2026-10-18 — Test DRT before mixed-mode pre-DRT antenna mutations

**Context:** All 51 failing pins have unchanged physical geometry and saved
preferred access points. DRT's initial access generation reports zero pins
without access. Between clean GRT and failed DRT, the official pre-DRT
antenna step detects existing clock wires as a detailed-routing source
(`GRT-0121`) and creates raw wires on 42,231 globally routed signal nets.
It inserts 124 diodes and four jumpers. This mixed-state transformation is
a stronger diagnosis lead than unsupported cell movement or RTL edits.

**Decision:** Test exact copies of the verified zero-overflow GRT checkpoint
in a separate run beginning at official `OpenROAD.DetailedRouting`. Leave
its post-route antenna check/repair loop enabled for three rounds and keep
every subsequent validation stage. Preserve clock routes and power routes,
the existing 92-cell ECO, and all original cell placement and constraints.
Record that the earlier pre-DRT antenna stage is excluded by checkpoint
selection; it is not evidence of an antenna pass.

**Alternatives considered:** Moving 51 original cells lacks geometric
evidence. Clearing only the newly created pre-DRT signal wires would retain
the additional diode/jumper mutations of the suspect step. Rerouting the
clock tree adds a larger physical delta. The earlier saved checkpoint
permits a smaller, auditable test with official post-route antenna repair.

**Consequences:** Preparation verifies unchanged topology, all instance
attributes, 458 clock-route hashes, 5,827 clock endpoints and power special
routes. Config is exactly the original baseline trial's resolved JSON.
The suspected failure mechanism remains unproven until the new DRT result.
Fresh timing, antenna and all physical/precheck evidence are required.

**Status:** `cmos5l-load-isolation-grt-to-drt-20261018` launched detached at
22:04:40 IST, PID 55092. No later stages skipped; no commit or push.

**Startup reassessment:** OpenROAD PID 55524 is CPU-active in the first DRT
optimization iteration after completing pin access and track assignment.
No `DRT-1231` has appeared at elapsed 3m23s. An iteration has not completed;
this is progress evidence only, not a proven fix or a timing/signoff result.

## 2026-10-19 — Accept the completed continuation as a preserved electrical-work baseline

**Context:** The clean-GRT-to-DRT continuation finished while the previous
session was no longer monitoring it. Its completion record, final exports,
all-corner STA, physical checks and isolated Tiny Tapeout precheck must be
classified before further diagnosis.

**Decision:** Treat `runs/cmos5l-load-isolation-grt-to-drt-20261018` as a
completed, preserved trial with passing setup/hold, routing, antenna, Magic/
KLayout DRC, LVS, GDS and precheck evidence. Keep its 92-cell physical ECO,
exact resolved configuration, final extracted views and provenance together;
do not call it full signoff. Diagnose the four current max-cap drivers, the
slow-corner 25 max-slew pins and the separately reported max-fanout findings
from this exact extracted result before selecting another physical repair.

**Alternatives considered:** Waiting for the already-completed PID would risk
relaunching a finished trial. Calling the precheck or setup/hold result full
closure would ignore the remaining electrical failures. Treating all 369 raw
unannotated drivers as failed extraction would contradict the per-corner zero
filtered-unannotated evidence.

**Consequences:** The October 18/19 result is the latest promising baseline and
must be archived before mutation. The fast hold margin is only 0.0218828295 ns,
so any load partition or driver change must be checked at all corners and must
retain the dedicated hold-delay ECO. Max fanout is recorded as an additional
audit obligation; protected clock-tree examples are not a justification to
blindly repartition the clock tree. Phase 7 remains open. No RTL, production
configuration, commit or push is authorized by this decision.

**Status:** confirmed by Hausen's continuation instructions; electrical repair
and submission reproducibility remain unresolved.

## 2026-10-19 — Classify residual electrical topology before another ECO

**Context:** The completed physical ECO passes setup/hold and physical/precheck
gates but still reports four max-cap drivers, 25 slow-corner max-slew pins and
428 max-fanout violations per corner. The prior pin lists were not sufficient to
choose a safe repair; actual extracted net topology, parasitics, sink cells and
library limits were required.

**Decision:** Use the exact final netlist, DEF, nominal extracted SPEF, matched
corner Liberty files and official `checks.rpt`/path reports to group and audit
the current violations. Treat the four cap violations as four `BUF_1` output
nets with measured distributed parasitics and ECO/antenna participation. Treat
the 25 slew pins as four real nets, not 25 independent repairs. Keep the
fanout audit separate: all report rows use limit 8, while the resolved SDC and
Liberty defaults expose a 10-versus-8 constraint interaction; do not touch the
protected clock tree based only on these findings.

**Measured evidence:** The four cap drivers are `fanout4867/X`, `fanout4908/X`,
`fanout5005/X` and `fanout513/X`, all `sg13cmos5l_buf_1`, with slow caps
0.335588/0.324089/0.354047/0.336695 pF. The slew nets are `_06642_`,
`_15404_`, `_22175_` and `_24175_`; their violating pins are grouped 3/3/10/9.
The matched library has only the verified BUF sizing sequence `_1`, `_2`,
`_4`, `_8`, `_16`; `BUF_2` raises the output max-cap limit from 0.3 to 0.6 pF,
but any use remains a physical trial requiring legal placement, routing and
fresh all-corner extraction. The diagnosis artifact also records baseline SPEF
comparisons and timing-path participation where the path reports contain the
net.

**Alternatives considered:** Changing RTL would not address the extracted
driver/net evidence. Blindly inserting one buffer per listed pin would duplicate
repairs on shared nets. Rebuilding or repartitioning the clock tree to satisfy
the 392 clock-class fanout rows is not justified before the official flow's
constraint interaction is understood. Treating the raw 369 unannotated count
as failure remains incorrect because each corner has zero filtered entries.

**Consequences:** A future physical trial should start from the archived latest
final/restore path, preserve the dedicated hold-delay cell and protected clock/
power routing, and test the smallest measured sizing or topology change. The
current container cannot replay official OpenROAD/STA, so no repair is prepared
or accepted here. The local signoff auditor's measured FAIL plus missing
provenance gates are recorded in `.local-cmos5l/audit-physical-signoff-20261019.json`.

**Status:** diagnosis confirmed; repair selection and Phase 7 closure remain open.

## 2026-10-19 — Keep local ECO closure separate from hosted submission lineage

**Context:** The local final GDS passes the isolated CMOS5L precheck, but the
repository's hosted action may generate a different implementation. The exact
artifact path must be understood before calling the project submission-ready.

**Decision:** Do not claim that the standard hosted workflow reproduces or
accepts the local post-synthesis ECO. The inspected `ihp-cmos5l` action invokes
`tt_tool.py --harden` on checked-out RTL/configuration, and
`create_tt_submission()` copies only `runs/wokwi/final` artifacts. Its precheck
and gate-level jobs consume that generated `tt_submission` artifact. Record a
separate evidence-backed assessment in
`submission-compatibility-20261019.md`; do not modify workflow files, package a
private artifact as if accepted, contact maintainers, submit, commit or push.

**Alternatives considered:** Treating local precheck as portal acceptance
would conflate two gates. Blindly adding a copy step to the hosted workflow
would change submission scope without an official supported mechanism. Reverting
to RTL solely to make the hosted path convenient would discard the measured
physical ECO and violate the hardening objective.

**Consequences:** The standard hosted RTL path and the exact local ECO path are
separate milestones. A future exact-artifact route requires primary official
documentation or explicit authority, plus coherent GDS/netlist/LEF/SPEF/PDK and
commit lineage. Phase 7 and submission reproducibility remain open.

**Status:** evidence recorded; no submission path accepted.

## 2026-10-19 — Keep generic local verification separate from physical signoff

**Context:** Hausen asked to continue if a safe next step existed. The repository
has useful dependency-free RTL/host checks, but the CMOS5L physical environment is
not installed in this container.

**Decision:** Install only the generic Debian verification tools (`iverilog`,
Verilator and Yosys) and run the existing local gates. Treat the results as host/
RTL evidence only. Do not install or invent a replacement for the pinned Docker/
LibreLane/OpenROAD/STA flow, and do not launch another physical ECO from a
different toolchain.

**Measured result:** 30 host tests, all five Phase 6 demos, the standalone RTL
benches through `program_runtime_tb`, the Phase 5 top-level bench, Phase 4 smoke,
Yosys synthesis and descriptor/branch/event topology checks pass. The full local
wrapper remains incomplete because Icarus 11.0 aborts at the runtime-equivalence
miter with its internal `vthread.cc:900` `of_AND` assertion. Verilator 5.006
rejects the existing `WIDTHTRUNC` lint pragma as an unknown warning code. Neither
failure is treated as physical closure evidence.

**Alternatives considered:** Running a fresh ECO with generic or mismatched tools
would invalidate the pinned-flow evidence. Installing Docker without a runtime or
socket would not provide a usable official environment. Silencing the simulator
abort or removing the miter would weaken a required check, so neither was done.

**Consequences:** Local host/RTL checks have more coverage, but the physical
baseline and archive are unchanged. A future session must restore the official
container/toolchain before repair, extracted STA, DRC/LVS or submission evidence
can advance. Phase 7 remains open.

**Status:** confirmed by Hausen's continuation instruction; physical repair pending
official tool access

## 2026-10-19 — Screen and prepare eight residual electrical driver resizes

**Context:** The completed ECO result is already archived (archive SHA256
`50b772ce8c4dc923add72bc701cac74a58f662ed316b0d01c663790c881b936f`);
its archive hash passes again. The current host has working Docker and the
original pinned LibreLane image, unlike the earlier restricted container.
OpenROAD identifies as `dcf36133a369abc8f3c5e5738cd4d82e4903c0e0`, and a fresh
read-only replay reproduces every corner's setup/hold slack exactly.

**Decision:** Prepare `cmos5l-residual-sizing-20261019` as a separate physical
trial: replace the four measured over-cap `BUF_1` drivers with `BUF_2`, and
the four slow-slew NOR2B/NOR4/NAND2 drivers with their verified `_2` variants.
Retain all connections and the dedicated hold-delay ECO. Place only these
eight targets in nearby physical-only filler/decap footprints, remove only
the 13 overlapping physical-only cells, and release the 21 signal routes
connected to changed pins. Keep all other instance attributes, raw wires,
clock routes, route guides and power special routes unchanged. Preserve exact
resolved config, including the trial-only Metal2 reservation, 6x4 and 20 ns.

**Measured screening:** On the existing extracted wires, the eight replacements
clear reported slew/cap violations with unchanged positive worst setup/hold
slacks at all corners. This screen is not routed signoff. Seven targets
overlap neighbours if resized in place; the prepared legal alternative moves
only the eight targets by at most 15.66 um. ODB round-trip invariants and the
official pinned `check_placement -verbose` pass. Updated powered/unpowered
netlists contain the eight stronger masters. The initial preparation attempt
stopped before creating a run because wrapper-object equality failed to include
a target's own old footprint; explicit instance-name comparison corrected that
preparation bug without changing the archived source.

**Alternatives considered:** More buffer insertion would enlarge topology when
matched stronger masters exist. Moving original neighbouring logic or clearing
all signal routes would add physical changes without current evidence.
Accepting old-wire STA as final would miss the effect of new pin geometry,
placement and route parasitics.

**Consequences:** Start at official detailed routing with its antenna repair
loop and all subsequent checkers enabled; require fresh RCX, all-corner STA,
Magic/KLayout DRC, LVS, GDS and precheck. Prepared state contains no inherited
extraction/signoff views or metrics. The separately reported max-fanout audit
and hosted submission reproducibility remain open; sizing does not resolve
them. Phase 7 remains open. No RTL/production-config edit, commit or push.

**Status:** prepared and placement-verified under the existing physical-repair
authorization; fresh routing and signoff pending.

**Launch:** Detached at 2026-10-19T23:01:52+05:30, launcher PID 4126892.
Startup reached official detailed-routing pin access. Log:
`.local-cmos5l/cmos5l-residual-sizing-20261019.log`. No new routed timing or
signoff result exists at this checkpoint; downstream checks and isolated
precheck are queued by the durable runner.

## 2026-10-20 — Preserve passing residual-sizing implementation and compact snapshots

**Context:** The residual-sizing flow and isolated precheck both completed with
exit 0. Fresh extracted setup/hold/slew/cap pass at all three corners; worst
setup is +0.780616 ns and worst hold +0.024949 ns. Routing, antenna,
Magic/KLayout DRC and LVS are clean, and final GDS exists. Run directories
consume approximately 41 GiB. The user requested archiving and disk cleanup.

**Decision:** Preserve the exact ECO implementation in a new verified archive.
Compress detailed-router snapshot directories losslessly and verify every file
hash before removing expanded copies; retain each run and all final evidence.
Keep the pinned tools, PDK, source changes and pre-existing archives intact.

**Alternatives considered:** Deleting old trials would discard diagnostic
evidence. Keeping all snapshots expanded consumes disk without improving their
recoverability. Lossless verified archives satisfy both needs.

**Consequences:** Snapshots require extraction for replay. Per-archive manifests
and restore instructions record this explicitly. Missing power-grid/die-bbox
audit evidence, max-fanout classification and hosted submission reproducibility
remain unresolved, so successful flow gates do not close Phase 7.

**Status:** confirmed by the user's preservation and cleanup instruction;
archive/compaction completion is recorded in the preservation manifests.

## 2026-10-20 — Keep exact ECO separate from the supported submission route

**Context:** The residual-sizing physical ECO now passes the local CMOS5L flow
and isolated precheck, but the repository's pinned hosted action rebuilds from
checked-out RTL/configuration and creates `tt_submission` only from
`runs/wokwi/final`. The official local-hardening and revision-submission guides
describe that source-driven repository route; neither the action nor
`tt-support-tools` exposes an external ODB/GDS input.

**Decision:** Treat the standard source-driven hosted route as the only
submission-reproducible route established here. Do not inject the archived ECO
into `tt_submission`, change the remote workflow, or call a locally assembled
package portal-accepted. If the exact ECO is required, first obtain either a
source-level implementation that reproduces it through the normal flow or an
explicitly authorized upstream-supported prebuilt-artifact route.

**Alternatives considered:** Copying the local GDS alone is incomplete because
the official package also carries matching LEF/SPEF/netlist, resolved/PDK
metadata and commit lineage. Staging all those files would still be a private
packaging experiment, not evidence that the portal accepts the artifact.

**Consequences:** `submission-compatibility-20261019.md` now contains a
reviewable route proposal and `scripts/verify-submission-route.py` checks the
supported repository/artifact contract without modifying CI. No physical run
was launched for packaging reasons.

**Status:** evidence-backed proposal; exact ECO acceptance remains unresolved.

## 2026-10-20 — Classify current max-fanout findings without weakening signoff

**Context:** The passing residual-sizing run still records 428 max-fanout rows
per corner, while the detailed report uses limit 8, the resolved SDC uses 10,
and the matched Liberty declares default max fanout 8.

**Decision:** Parse the current all-corner reports directly and classify rows by
the generated instance prefix only: 392 protected CTS clock rows, 11
`eco_load_*` rows, and 25 other signal rows. Because the report limit matches
the Liberty default and no inspected pinned-flow rule authorizes suppressing it
because SDC is 10, record the result as **APPLICABLE_UNRESOLVED**. Keep it
separate from setup/hold/slew/cap and do not touch clocks or constraints based
on classification alone.

**Alternatives considered:** Calling the rows a Liberty-only packaging issue
would ignore the actual post-PNR checker output. Treating the SDC value as an
automatic waiver would weaken the audit. Rebuilding the clock tree blindly
would change a protected physical structure without measured repair evidence.

**Consequences:** `scripts/audit-fanout-applicability.py` produces a hash-bound
current-run classification JSON and fails on report/metric inconsistency. The
428 findings remain an open signoff obligation; no auditor metric was weakened
to obtain PASS.

**Status:** diagnosis confirmed; disposition/repair remains open.

## 2026-10-20 — Use a pinned read-only probe for missing physical provenance metrics

**Context:** The final run's DEF has the required 6x4 die rectangle and its
IR-drop report records connected VPWR/VGND shapes, but the standalone auditor
requires the exact `design__die__bbox` and
`design__power_grid_violation__count` metrics. The resumed flow skipped
`GeneratePDN`, so those metrics were not freshly emitted by the continuation.

**Decision:** Keep the auditor strict and use the existing
`scripts/check-eco-grid.tcl` only through a new wrapper,
`scripts/probe-physical-signoff.py`, which mounts the repository read-only,
runs the pinned LibreLane image as user 1000:1000, binds the probe output to the
checked ODB SHA-256, and refuses to overwrite evidence. Do not synthesize a
zero count from the IR-drop text or copy a prior-run probe.

**Alternatives considered:** Parsing the DEF can establish the bbox but cannot
establish the OpenROAD power-grid violation metric. Treating “all shapes are
connected” as the exact missing metric would conflate two different checks.
Weakening `audit-physical-signoff.py` would hide a provenance gap.

**Consequences:** The wrapper's dry-run command is verified, but its actual
attempt returned Docker exit 125 because this continuation environment has no
Docker daemon. The audit correctly remains INCOMPLETE; no unsupported physical
claim is made.

**Status:** implementation prepared; execution pending a usable pinned Docker environment.

## 2026-10-20 — Resolve missing grid evidence with a successful bound probe

**Context:** The earlier continuation lacked a Docker daemon. This host has a
working daemon and the exact pinned image; the completed residual-sizing run
and preserved archive hash still match.

**Decision:** Execute the existing read-only grid/bbox probe against the final
ODB, retain its transcript and input/image hashes, and supply only those two
missing metrics through the auditor's existing `--grid-probe` interface.

**Measured result:** VPWR/VGND grid checks complete with zero errors; ODB die
bounds are `0 0 1289.28 710.64`; input hash is unchanged. The unchanged standalone
auditor now passes with the supplement. Without it the auditor remains
INCOMPLETE, and deliberately mismatched ODB evidence is rejected with FAIL.
See `.local-cmos5l/grid-probe-residual-20261020-recorded.evidence/` and
`.local-cmos5l/audit-verification-20261020.json`.

**Alternatives considered:** Inferring a count from IR-drop prose or changing
the auditor would weaken evidence. Repeating P&R/signoff would add cost without
answering this specific provenance gap.

**Consequences:** The two missing audit metrics are resolved for this exact
ODB. Separate fanout and source/submission provenance remain open. This
supersedes only the previous Docker execution blocker, not the archived results.

**Status:** executed and verified under the user's local-investigation authorization.

## 2026-10-20 — Propose official post-GRT design repair before RTL ECO translation

**Context:** The exact local ECO passes its physical gates but the normal action
rebuilds RTL/configuration. The pinned baseline disables
`RUN_POST_GRT_DESIGN_REPAIR`. Pinned Classic already supports this stage and
passes routed estimates to its normal signal fanout/slew/cap repair. Final ODB
connectivity confirms 392 clock and 36 signal fanout findings. Pinned OpenSTA
chooses the tighter Liberty limit 8; pinned signal repair excludes clocks.

**Decision:** Prepare a review-only candidate enabling this single official
configuration option. Keep production routing adjustments, RTL, 6x4, 20 ns and
all checking gates intact. Prepare immutable official action/tools/image pins
as a separate workflow proposal outside `.github/workflows`.

**Alternatives considered:** Replaying post-synthesis instance names in CI has
no established input in the pinned action. Translating 91 inserted buffers and
eight resizes into RTL is a larger intervention before testing an available
standard physical repair stage. Copying the archived GDS into an official-looking
directory does not prove portal acceptance. Promoting experimental Metal2 0.4
alongside repair would confound this first experiment.

**Consequences:** `scripts/prepare-submission-rebuild.py` and
`.local-cmos5l/submission-source-repair-20261020-v3/` provide concrete inputs,
source hashes, generated/resolved configuration and the workflow proposal.
Pinned config generation/resolution passes; no physical steps ran. This candidate
must prove closure through a full fresh source-driven run in a separate real
checkout. It does not guarantee the exact ECO bytes, solve the CTS disposition,
or establish submission acceptance. All 428 fanout findings remain
APPLICABLE_UNRESOLVED. Phase 7 remains open.

**Status:** proposed for review; no production adoption, workflow edit, physical
run, commit, push, contact or submission authorized by this proposal.

## 2026-10-20 — Authorize and launch the isolated source-driven repair experiment

**Context:** Hausen approved the concrete one-option experiment with “alright
do it.” The archived residual-sizing result remains preserved. Phase 7 remains
open pending a reproducible implementation and separate fanout disposition.

**Decision:** Create a separate local clone at
`.local-cmos5l/submission-source-repair-run-20261020/project`, overlay the live
tracked working-tree inputs, and enable only `RUN_POST_GRT_DESIGN_REPAIR` in
that clone's configuration. Preserve production routing reservations, 6x4,
20 ns and all physical checking gates. Launch official pinned Classic from
RTL and an empty state, bounded at `OpenROAD.STAMidPNR-3` before detailed routing.
No historical ODB, ECO replay, extraction or metrics enter the initial run.

**Verification and checkpoints:** Fresh local compiler/demo/RTL/smoke/lint and
generic synthesis/topology/SAT checks pass. The pinned Icarus 13.0 simulator
aborted internally on the unchanged class-based runtime miter; native Verilator
5.046 runs that same miter successfully for 260 cycles (54 simultaneous fires,
54 deferred reloads, 160 timeout fires). The failure log and hash-bound alternate
simulator result are retained. Cocotb and final gate-level testing are separate
obligations and have not been claimed as passing.

The detached runner uses the pinned image as user 1000:1000. After the fresh GRT
checkpoint it invokes unmodified official STA steps for all three corners as
estimated screens and classifies fanout using checkpoint ODB net types. It
continues to detailed routing only for nonnegative setup/hold slack, zero
slew/cap violations and zero signal-fanout findings in every corner. Clock
findings remain an open disposition; they are not waived. Failure stops the
experiment with reports intact. A successful continuation enables all remaining
routing, extraction and signoff stages, then isolated precheck and grid/audit
checks; source-commit/hosted acceptance, final fanout and GL tests remain separate.

**Alternatives considered:** Starting from the archived ECO would not test
source-driven reproducibility. Repeating physical work in the live checkout
would risk its existing `runs/wokwi`. Removing the runtime miter to evade the
Icarus assertion would weaken functional verification; switching simulator
retains the unchanged stimulus and assertions.

**Consequences:** Production sources/configuration and real workflows remain
unchanged. This is an uncommitted snapshot experiment, not an exact-commit hosted
artifact. All attempts and wrapper fixes are preserved: the first functional
attempt hit the Icarus assertion; a subsequent CLI attempt required creating its
empty `--force-run-dir` directory before invocation and stopped before synthesis.
The corrected physical launch began at 13:57:49 IST, launcher PID 279980
(runner PID 279981), and reached Yosys synthesis. Run, logs, input hashes,
scripts and bounded checkpoint criteria are in the trial directory.

**Status:** confirmed by Hausen; launched in background. No commit, push,
production adoption, workflow publication or submission.

## 2026-10-20 — Retain the failed source-repair checkpoint without routing

**Context:** The approved source-driven trial completed global routing and
three diagnostic corner screens. Its reporting wrapper then failed on Decimal
serialization; saved official outputs allow recovery without repeating work.

**Decision:** Recover the saved metrics and classify report pins with pinned
OpenDB. Enforce the agreed gate: 24 signal fanout findings per corner remain
(fanouts 9–13, limit 8), alongside 392 unresolved clock findings. Estimated
timing, slew and cap checks pass, but signal fanout fails. Do not advance this
trial into detailed routing or adopt the candidate in production.

**Alternatives considered:** Rerunning RTL-to-GRT would repeat completed work.
Ignoring signal fanout would weaken the authorized checkpoint. A second config
or RTL change has not been justified by the remaining-net evidence.

**Consequences:** All reports, failed wrapper logs and recovered GRT-SCREEN.json
remain in the isolated trial. No new physical run, commit, push or submission.
Trace remaining nets across repair/timing stages before choosing a next repair.
Phase 7 and submission readiness remain open.

**Status:** confirmed gate applied; source-driven candidate insufficient.

## 2026-10-20 — Diagnose antenna/fanout interaction before a new full rebuild

**Context:** Saved checkpoints prove that antenna insertion adds the 77 diode
loads responsible for the 24 source-trial signal findings. The 392 clock
findings instead originate in CTS leaves with 11–18 loads and no diodes.

**Decision:** Test existing official repair steps only in separate bounded
checkpoint diagnostics. Validate the documented config-level insertion hook
through pinned Tiny Tapeout generation and LibreLane construction; do not
promote it to production or spend on detailed routing while simultaneous
antenna/fanout closure is absent.

**Alternatives considered:** Disabling antenna repair, changing Liberty diode
loads, waiving clock findings, or increasing the fanout constraint would hide
the obligations. A second full source rebuild would repeat work before the
repair-order hypothesis was checked. No RTL changes are justified by these nets.

**Consequences:** Extra design repair clears signal fanout but leaves 103 antenna
net/114 pin findings. A following antenna pass clears antenna findings but
returns 16 signal findings per corner, with 138 more diodes. Estimated timing,
slew and cap pass throughout; clock findings remain 392. Both finite diagnostics
completed with all evidence retained. A supported configuration hook is now
demonstrated; a closing configuration and accepted submission are not.

`submission-repair-diagnosis-20261020.md` records numbers, paths and the next
bounded questions. An explicit CTS cluster-size-eight diagnostic is an
evidence-based hypothesis, not an applied clock change. Production config and
workflows remain untouched; no full rebuild, commit, push or submission.

**Status:** diagnostic findings confirmed; additional flow/CTS candidates
remain proposals, not production decisions or a Phase 7 completion.

## 2026-10-20 — Bound the next fanout diagnostics before any full rebuild

**Context:** The prior diagnosis measured 392 CTS leaf findings with 11–18
loads and a signal/antenna interaction that reduced signal findings from 24
to 16 after one paired repair/recheck, without estimated timing failure.

**Decision:** Screen two specific hypotheses in separate checkpoint directories:
supported CTS sink-cluster size eight, and at most three further paired
design/timing/antenna repair rounds. Preserve all parent states and stop the
paired experiment if the residual stops decreasing or any checked timing,
electrical or antenna gate fails. Full detailed routing remains outside these
diagnostics.

**Alternatives considered:** Starting a new full physical run would spend on
routing before either hypothesis is resolved. Waiving max fanout, changing diode
Liberty weights, or relaxing the clock would obscure the findings. Unbounded
alternating repairs provide no controlled evidence of convergence.

**Consequences:** Only new diagnostic views can change. CTS8 may increase clock
and hold-repair area, so fanout improvement alone cannot justify adoption. The
paired sequence must demonstrate simultaneous closure and retain all-corner
estimated timing/electrical checks. Neither diagnostic is clean-commit source
reproduction, final extraction, portal acceptance or a Phase 7 completion.

**Status:** bounded screening within the ongoing local investigation; production
adoption remains undecided. No commit, push or submission.

## 2026-10-20 — Carry the measured CTS candidate only to the GRT checkpoint

**Context:** The cluster-eight screen leaves four internal clock branches with
fanout 16. The separate 100 µm spacing screen removes all reported fanout
findings while retaining legal placement and passing all-corner estimated
timing/electrical checks. Its post-CTS-timing cell area is 752397 µm², 11525 µm²
above the original checkpoint. Paired signal/antenna repairs instead stall at
16 → 10 → 11 and stop under the declared progress rule.

**Decision:** Retain the two-option CTS hypothesis for a bounded official-CLI
GRT/antenna continuation and regenerate its reviewable source configuration.
Do not promote it or launch DRT based on pre-routing timing alone. Do not extend
the failed paired-repair loop.

**Alternatives considered:** Cluster size alone cannot fix the four internal
branches. A full RTL-to-GDS run cannot yet establish sufficient added value
over a GRT checkpoint test. Further alternating signal/antenna repair has no
measured decreasing residual at the last round.

**Consequences:** The next separate run must measure actual signal/clock fanout,
fresh post-timing antenna findings, all-corner estimated timing/electrical
results and area. Full extracted signoff and source replay remain later gates.
The verified built-in ECO buffer/diode steps are another source-config
integration mechanism, but their pin-local insertion semantics do not express
the complete archived ECO; no target list or equivalent-result claim is made.

**Status:** screening-only candidate; production adoption and Phase 7 completion
remain undecided. No commit, push or submission.

## 2026-10-20 — Require fresh antenna evidence after the final reroute

**Context:** The CTS-to-GRT diagnostic completes with zero clock fanout, 21
signal findings per corner and passing estimated timing/slew/cap checks. Its
antenna step checks clean, but the following timing stage reruns global routing
and retains the earlier zero antenna metric. Fresh checking of its output
instead finds 102 net/108 pin violations. Diode insertion creates all 21 signal
findings; target connectivity is unchanged by the timing stage.

**Decision:** Treat this candidate as unresolved. Require fresh antenna and
all-corner fanout checks on the same final checkpoint after any subsequent
reroute. Retain the measured CTS improvement for review, without adopting it or
starting DRT. Prepare any further signal repair from actual sink/diode groups;
do not restart the completed trial or extend the stalled alternating loop.

**Alternatives considered:** Trusting inherited antenna metrics would miss a
measured failure. A full rebuild cannot yet demonstrate simultaneous closure.
Increasing fanout limits or removing diode loads would conceal the obligations.

**Consequences:** The next targeted proposal has concrete nets and a shared
antenna/fanout gate. Estimated cell area 753856 µm² and utilization 0.835374 do
not prove final routing fit. Source reproducibility and submission acceptance
remain unproven. No production configuration or actual workflow changed.

**Status:** diagnostic evidence confirmed; production adoption and Phase 7 remain
open. No new physical run, commit, push or submission.

## 2026-10-20 — Authorized custom GDS submission route

**Context:** Hausen supplied Jane Street's reply accepting locally hardened GDS
with matching LEF/Verilog, a passing Tiny Tapeout precheck, and ECO scripts,
exact tool/PDK versions and timing reports in the repository. Hausen requested
implementation. This supersedes the earlier requirement to reproduce the ECO
through hosted RTL hardening solely to establish the submission route.

**Decision:** Prepare the exact preserved residual-sizing GDS in `submission/`.
Use official custom GDS action CMOS5L commit
`3412659307918422f3f0727917cf9b499aaca588` and support-tools commit
`d66cf179e7bc4d296362ab7e2e3b344dc3c4f665`. Include the physical stub; pass the
matching full functional netlist to the action so GL testing exercises the
submitted implementation. Keep 6x4 and 20 ns fixed. Retain historical dirty
source lineage rather than assigning the packaging commit to the original build.

**Alternatives considered:** A source-only repair is no longer necessary solely
to satisfy the old route assumption. Copying files without addressing fanout
would leave an existing obligation unresolved. A readiness job therefore fails
on recorded fanout findings while allowing artifact/precheck/GL screening.

**Consequences:** The workflow packages checked-in artifacts rather than
rebuilding RTL. Archive-bound hashes, complete compressed reports, ECO scripts,
source snapshots and tool/PDK provenance accompany the GDS. All 428 fanout
findings remain applicable. Separate bounded buffer-splitting experiments retain
the original passing run and do not relax SDC/Liberty limits.

**Status:** confirmed by Hausen for local implementation. No push or external
submission; Phase 7 remains open pending fanout and final verification.

## 2026-10-20 — Functional IHP models for gate simulation

**Context:** Exact-netlist simulation failed all six tests with unknown register
values. Icarus cannot drive the pinned PDK's delayed clock/data/reset signals
through unsupported timing checks. The existing FUNCTIONAL define has no effect
on those models.

**Decision:** Generate a separate zero-delay model copy: retain original gates
and UDPs, remove specify blocks, alias delayed inputs to original inputs, and
hold the unused timing notifier at zero. Record source/output hashes and
per-module aliases. Never change installed PDK files or submitted design bytes.

**Alternatives considered:** Ignoring unknowns invalidates verification.
Handwritten replacement cells would create a second functional specification.

**Consequences:** All six existing UART/I2C/SPI tests pass against the exact ECO
netlist, including false start, wrong address and aborted frame. This is
zero-delay functional simulation; extracted STA remains the timing evidence.

**Status:** implemented and locally verified; hosted execution pending push.


## 2026-10-20 — Fresh routing after measured incremental congestion

The clock-fanout ECO needs changes to hundreds of routed branches. Two measured incremental GRT failures justify testing a fresh SIGNAL/CLOCK route in an isolated checkpoint. Clear only non-special raw signal/clock wires, preserve power routes and every non-wire invariant, keep GRT_ALLOW_CONGESTION false and the existing routing reservations. This bounded diagnostic clears congestion but exposes two small hold and 77 antenna-net violations; repair only measured endpoints and run fresh antenna checks after the last route-changing step. Estimated timing and structural fanout do not authorize package promotion. Preserve the original GDS and every failed trial.


## 2026-10-20 — Respect the antenna-repair filler lifecycle

The pinned OpenROAD contract and DPL warning require filler removal before antenna repair. Filled final checkpoints are not ordinary pre-routing inputs. Remove physical-only filler/decap cells in the experiment, preserve functional masters/connections, measure any official legalization movements, and restore fillers with the normal post-DRT FillInsertion step. Subsequent observed fanout falls 16 to 14 to seven; use spatial branches of at most four on the seven remaining signal nets to leave room for measured diode loads. Resolve the five measured fast hold endpoints with delay cells. Fresh final extracted checks, signoff, precheck and functional gates remain mandatory; no waiver, relaxed clock/die or submission-closure claim.

## 2026-10-21 — Remove redundant expanded intermediates with verified recovery

**Context:** Hausen requested deletion of unnecessary repository-local files before
advancing. Physical experiments and checkpoints occupy most of the roughly 34 GB
working directory; preserving the original GDS and evidence remains essential.

**Decision:** Remove disposable bytecode and simulator build outputs. Replace only
146 expanded intermediate physical-view files from four inactive historical trees
with compressed archives, after verifying every archived member's SHA256 against
the unchanged original. Retain sources, final views, reports/logs, configurations,
ECO lineage, submission payload, prior archives, PDK/environments and the active
repair run. Keep per-file manifests, completion audit and restore instructions in
`.local-cmos5l/cleanup-20261021/`.

**Alternatives considered:** Broad run-directory deletion would discard useful
evidence. Compacting the current retry is unsafe while its host process is active.

**Consequences:** Reclaimed 2,564,544,914 bytes net. Historical intermediate views
remain recoverable and must be restored before resuming those old stages. Current
submission files and physical checks are unchanged; this cleanup does not advance
submission acceptance or resolve fanout disposition.

**Status:** implemented under Hausen's cleanup request.

## 2026-10-22 — Reject isolated bridge edits; bound the next routing repair

**Context:** Retry3's 972 routing findings persist with identical local geometry
in checkpoints 56/57. Fresh DRC confirms the first net1199/net1421 Metal2 crossing.
A 0.96 um Metal3 bridge clears its four short markers but collides with net761
and violates via-landing clearance. Both tested via orientations fail.

**Decision:** Retain both rejected diagnostics and the original package. Do not
promote a lower-count route that introduces new shorts. The smallest currently
justified next investigation is a coordinated local patch involving net1199,
net1421 and net761, preserving boundary connectivity and unselected geometry.
This is a proposed repair scope, not a proven legal solution or global cause.

**Alternatives considered:** Another full fresh route has no new supporting
evidence. An isolated layer lift has now failed measured clearance checks.
Changing RTL, routing-rule limits, footprint or the 20 ns clock is outside the
authorized scope. Treating the original fanout findings as proof of malfunction
or as an explicitly mandated Jane Street repair is unsupported.

**Consequences:** Checkpoints, reports, inputs and diagnostic scripts remain
preserved separately. Any successful patch still needs fresh full extracted
FF/TT/SS timing/electrical, antenna, DRC/LVS, GDS, exact-GDS precheck and artifact
audit. The old packaging plan remains bound to v2 and must not be represented as
a retry3 promotion path. See submission-routing-diagnosis-20261022.md.

**Status:** rejected single-jog diagnostics completed; coordinated local repair
scope proposed within the authorized physical-only investigation.

## 2026-10-22 — Keep geometric search failures separate from physical closure

**Context:** The proposed three-net repair has to share an occupied Metal3
corridor and a Metal4 barrier. The first obstacle decoder omitted 11 patch-wire
rectangles. A full net trace also shows that a local segment endpoint is not
the end of net1178's Metal4 barrier.

**Decision:** Use the corrected 599-shape index and full-net traces. Reject all
partial paths and obstacle-removal-only results as corrections. Retain the
bounded negative screens, but do not equate finite sequential search failure
with physical impossibility. No new physical candidate is selected for signoff.
A concrete native-worker trace or an explicit connected patch is needed before
further physical changes; a reduction in marker count alone remains insufficient.

**Alternatives considered:** Ignoring net628/net1368 opened paths but left the
ignored net unreconnected. Reconnecting either neighbor, both neighbors, or the
Metal4 blocker did not yield a complete tested patch. Extending north past the
fully traced Metal4 endpoint also found no complete three-net path. Another
blind full reroute, constraint relaxation and an unsupported larger ECO are
unjustified by these results.

**Consequences:** The original GDS remains the fallback, with its separate 428
max-fanout findings per corner and unresolved TT/IHP applicability. Retry3 still
has 972 routing findings and no fresh extracted/signoff result. Any eventual
patch must preserve exact connectivity and unselected geometry, pass fresh
local/global DRC, and then all required extracted/signoff/precheck/artifact gates.
The old v2 packaging plan is not retargeted. Details and hashes are recorded in
submission-routing-diagnosis-20261022.md and the local SUMMARY.json.

**Status:** Bounded diagnostics completed; no physical correction validated;
Phase 7 replacement closure and Phase 8 acceptance remain open.

## 2026-10-22 — Check geometry before treating a report delta as regression

**Context:** Iteration 59 reports 960 findings versus 972. Independent checking
confirms a four-to-zero local repair, while its added marker overlaps a short
already present in iteration 58.

**Decision:** Retain the live native run and preserved checkpoint 59. Use the
confirmed repair as a bounded diagnostic reference. Reject count-only rollback
of the added marker; require actual geometry correction and independent DRC.

**Alternatives considered:** Calling every added row a newly introduced short
would misidentify an existing crossing. A new full reroute is unjustified while
the existing run produces measured repairs. Copying the Metal4 detour directly
to the first crossing ignores its independently measured occupied corridor.

**Consequences:** Counts remain useful progress evidence, interpreted alongside
geometry and fresh checking. The candidate still has 960 findings and needs
all fresh signoff gates before promotion. Original fanout acceptance remains
unresolved; footprint, clock, RTL and fallback package remain unchanged.

**Status:** Local diagnostic result confirmed; global closure and acceptance
remain incomplete.


## 2026-10-23 — Use the measured routing boundary before another experiment

**Context:** Retry3 made completed progress to 870 markers; the first stubborn
cluster still independently checks at nine. No manual correction has validated.
**Decision:** Preserve checkpoint 63 and let the existing routing invocation
reach its configured 64-iteration bound. Inspect the resulting report and antenna
transition before choosing another physical experiment. Treat 64 as a per-pass
bound: pinned Tcl can initiate further passes during antenna repair.
**Alternatives considered:** A new full reroute or reuse of rejected local bridges
would lack evidence of a viable correction. Provisional progress cannot justify
candidate promotion.
**Consequences:** No RTL, footprint, clock, constraints or package changed. Fresh
all-corner extraction and every physical/precheck/artifact gate remain required.
Old v2 packaging PLAN is still inapplicable to retry3. Original fanout acceptance
remains unresolved independently of candidate shorts/spacing.
**Status:** Diagnostic continuation within the authorized repair scope; replacement
artifact and submission readiness unproven.


## 2026-10-25 — Reject retry3 and the isolated whole-net rollback

**Context:** Retry3 completed with 1,563 routing findings, extracted FF hold failure,
SS slew failure and all-corner capacitance findings, despite clean antenna. The
antenna-repair routing passes retained all 843 initial markers and added new actual
short geometry. The first pass boundary comparison changes 3,605 wire encodings,
3,582 outside newly inserted diode nets, without moving existing cells or changing
existing connections.
**Decision:** Do not promote or restart retry3. Preserve terminal artifacts and use
the original GDS/package as fallback. Test only the concrete net2519 restoration
in an isolated copy; reject it after native DRC rises 6 to 19 across its full route
box, even though the targeted new short disappears and only net2519 changes.
**Alternatives considered:** More iterations of the same full reroute, suppressing
fanout/antenna checks, or promoting on positive setup slack lack closure evidence.
A whole-wire rollback cannot safely assume neighboring wires stayed unchanged.
**Consequences:** No valid replacement or manual patch exists. Any next experiment
must address measured interacting geometry and pass native checks before full
extraction/signoff. Original max-fanout acceptance remains an independent unresolved
question; this failed repair does not prove original malfunction or mandatory repair.
No RTL, footprint, clock, constraints, package, remote workflow or external state changed.
**Status:** Diagnostic rejection established by preserved reports and invariants;
submission acceptance remains open.


## 2026-10-25 — Bind DRC repair targets to fresh exact-ODB geometry

**Context:** The final flow report retains two historical clusters that fresh
native checking finds clean. Independent full-die checks report 270 final markers
instead of 1,563, identically before/after fill; fresh pass 0 has 841. The earlier
interpretation of overall routing regression from retained counts is superseded.
**Decision:** Use the fresh exact-ODB marker list for physical diagnosis, retaining
the original failed flow/metrics unchanged. Abort a jog edit whose exact source
geometry is absent. Test a single 1.44um net800 layer lift only at the newly
confirmed seven-marker crossing; require no unrelated geometry/connection changes
and no new native violations before considering the pattern useful.
**Alternatives considered:** Patching historical report locations would modify
geometry with no present defect. Replacing metrics with zero, bypassing the failed
checker, or promoting on one fresh report would not establish closure.
**Consequences:** Native DRC still fails at 270, and extracted hold/electrical
checks still fail. No constraints, RTL or package changed. Further physical
work must use fresh reports bound to exact artifact hashes; full GDS signoff and
Tiny Tapeout acceptance remain open. The precise internal marker-retention cause
is not yet proven from source.
**Status:** Fresh-check reconciliation established; diagnostic bridge under test,
not a validated replacement artifact.


### Fresh-crossing bridge decision — test outcome

Both tested net800 bridges are rejected, despite counts falling from 126 to 122
inside the complete old/new net route box: each removes seven target markers but
introduces three. Same-track Metal3 is occupied by net795 with an inadequate
195nm Metal2 via landing gap to net1445. The one-track-lower variant hits _06937_
and has a 175nm landing gap to net729. These measurements require local occupancy
or a specific coupled repair before any next trial. Shape/instance/connection
invariants passed, and both exact candidate artifacts are preserved. No new full
flow, constraints change, RTL edit, original package change or promotion occurred.


## 2026-10-25 — Retain a bounded source-pin repair checkpoint

**Context:** Both net800 Metal3 bridges introduce new violations. Measured local
geometry instead shows the crossing word net's Metal1 Q pin is continuous between
its existing lower access and a legal upper access. New landing metal fits wholly
within that same pin and the existing Metal2 wire; nearest different-net Metal2
clearance is 260 nm against 210 nm.
**Decision:** In an isolated baseline copy, retain the lower Q access, remove six
Metal2 fragments, shorten the upper fragment and add one Via1_XY at
(896.645,173.145) microns. Retain this as an experimental native repair checkpoint:
whole affected-route DRC is 29 to 16 and fresh full-die DRC is 270 to 257, with 13
exact markers removed and none added. Only this word-net wire changes; unrelated
wire/cell/placement/connection invariants pass. Target geometry remains one
component containing all four terminals; fresh native antenna is zero nets/pins.
**Alternatives considered:** Repeating the rejected net800 bridges remains
unjustified. Read-only maps of _03296_/net1337 and word[869]/net14563 reject obvious
same-track Metal3 bridges because net16359 and net1146 occupy those corridors;
no additional physical trial was made. A new full flow while 257 actual native
findings remain would not establish closure.
**Consequences:** This validates one bounded native correction, not a replacement
GDS, full-design LVS or extracted timing. Fresh all-corner extraction and complete
physical/precheck/artifact qualification remain mandatory before promotion. The
6x4 footprint, 20 ns clock, RTL, original package and old-v2 packaging plan are
unchanged. Original fanout acceptance remains unresolved and repair is not asserted
mandatory. See submission-retry3-pin-access-20261025.md and its hash-bound evidence.
**Status:** Measured bounded native repair checkpoint retained; Phase 7 and
replacement submission readiness remain unmet.


## 2026-10-25 — Accept only native-clean deltas in two further repairs

**Context:** The 257-marker checkpoint still contains actual shorts/spacing.
Expanded _03296_/net1337 occupancy includes a previously unmapped VPWR Metal4
strap, and no complete bounded coupled corridor is demonstrated there. Nearby
net795 has four 5nm jogs, while a same-cell B2/Y crossing admits a coupled B1/Y
access change with unchanged placement and pin connections.
**Decision:** Preserve the blocked-region diagnosis without mutation. Retain the
net795 straightening after full-route and full-die native comparisons remove eight
markers with none added (257 to 249). Reject the first coupled access test because
it adds a Metal2 minimum-area marker, despite removing seven target markers.
Independently test and retain the variant with a measured-clear 0.1491um² landing
against the pinned 0.144um² rule: full-route 25 to 18, full-die 249 to 242, seven
removed and none added. Target continuity and native antenna checks pass; unrelated
wire geometry, cells, placement, orientation and terminal connections are unchanged.
**Alternatives considered:** Blind track trials, a Metal4 lift through a power
strap, accepting a lower total with a new minimum-area failure, or another full
hardening/extraction while 242 native findings remain lack the required evidence.
The finite route model is diagnostic and cannot prove physical impossibility.
**Consequences:** The cumulative native chain removes 28 exact markers from 270
without additions. The new current experimental ODB is hash-bound in
submission-retry3-local-repairs-20261025.md. Full extracted FF/TT/SS checks and
complete DRC/LVS/GDS/precheck/artifact qualification remain unmet. No RTL, 6x4
footprint, 20ns clock, constraints, original package or old-v2 packaging plan changes.
Original fanout acceptance remains unresolved; repair is not asserted mandatory.
**Status:** Two measured bounded native checkpoints retained; Phase 7 and
replacement submission readiness remain unmet.

## 2026-10-26 — Retain measured spacing repair without claiming a cleared short

**Context:** The current _22723_ cluster contains same-net and net13806 spacing
findings plus a net1337 short. Pin geometry permits a 55 nm landing relocation and
Via1 orientation change without a new Metal1 route.
**Decision:** Retain the isolated spacing checkpoint: whole-route 16 to 6 and
full-die 242 to 232 exact markers, with zero additions. Require unchanged unrelated
wires, placement/connections, connected target terminals and native antenna zero.
Eight removed spacing markers correspond to the physical correction. Two removed
short markers occur at an unchanged crossing that still shorts, so record them as
a marker multiplicity change, not a repaired physical short. Do not infer the
unproven internal checker mechanism from this observation.
**Alternatives considered:** A bounded Metal2–Metal4 route search did not find a
short correction, which does not prove impossibility. Extending net1337's B2 pin
left on Metal1 would hit _41676_/Y. Neither proposal justifies an ODB mutation or
a full routing restart. Further coupled work needs measured geometry first.
**Consequences:** The preserved experimental candidate is hash-bound in
submission-retry3-spacing-20261026.md; native DRC remains 232. Fresh all-corner
extraction and complete physical/GDS/precheck qualification are still required.
Fixed 6x4/20 ns, RTL, constraints and the original submission package remain intact.
Original fanout acceptance remains unresolved independently of these experiments.
**Status:** Measured bounded native checkpoint retained; Phase 7 and replacement
submission readiness remain unmet.

## 2026-10-26 — Retain the guarded three-net crossing correction

**Context:** A fixed-neighbor route model found no corridor for _22723_; adjacent
net1337 and net13997 pin accesses can instead move within measured clear geometry.
**Decision:** Retain the isolated three-net physical-only correction after fresh
full-route 92 to 90 and full-die 232 to 230 checks, two target short markers removed
and none added. Only the intended wires change. Every target terminal/via remains
in one geometric component; native antenna and unrelated-wire/cell invariants pass.
**Alternatives considered:** Repeating the fixed-neighbor model, blind track sweeps
or the blocked leftward Metal1 shortcut does not supply a validated correction.
The chosen accesses introduce small Metal1 via-landing extensions beyond existing
pins; retain their exact overlap and clearance evidence rather than claiming the
landings remain wholly contained. Native DRC passes; complete LVS is still required.
**Consequences:** The current experimental ODB is hash-bound in
submission-retry3-coupled-crossing-20261026.md. It still has 230 native markers and
requires fresh all-corner extraction and complete physical/GDS/precheck gates.
Fixed 6x4/20 ns, RTL, constraints and the original package remain unchanged.
Original fanout acceptance remains unresolved independently of these repairs.
**Status:** Measured bounded native checkpoint retained; Phase 7 remains unmet.

## 2026-10-26 — Hold _15096_ at measured diagnosis

**Context:** The next current cluster contains a crossing and spacing failures;
neighboring Metal3/Metal4 occupancy blocks the immediate bridge proposals.
**Decision:** Preserve the read-only map and bounded fixed-neighbor no-path result,
without editing the 230-marker checkpoint or testing successive tracks blindly.
**Alternatives considered:** A direct Metal3 bridge overlaps net3873. An immediate
Metal4 lift encounters occupied columns. Finite-grid no-path results are not
physical impossibility proofs; a coupled correction may still exist.
**Consequences:** No further candidate or promotion. A next test requires measured
coupled geometry or another current cluster; complete signoff gates remain unmet.
**Status:** Read-only diagnosis retained; no physical correction validated here.

## 2026-10-26 — Retain exact notch repair, reject moved spacing marker

**Context:** Current same-net native spacing markers expose tiny jogs and notches;
direct alternatives at _15011_ remain blocked by measured neighboring routes.
**Decision:** Retain the independent seven-wire candidate with five guarded jog
corrections and two exact notch fills, after fresh full-die 230 to 217 checking:
thirteen exact markers removed, none added. Original net2114 segments are retained.
**Alternatives considered:** Reject the 219-marker trial because selector
straightening adds a new marker. Preserve the 218-marker intermediate but do not
count its ineffective net2114 loop cleanup as a repaired notch. All trials start
from the unchanged 230-marker source; no rejected ODB is used as a new baseline.
**Consequences:** Unrelated geometry/cells/connections and original vias/patches
are unchanged. Target continuity and native antenna pass, with complete design
LVS and fresh extracted timing/electrical still required. Native markers are not
independent defect counts. Use the new exact 217-marker report for further mapping,
not stale flow markers. Evidence: submission-retry3-small-jogs-20261026.md.
**Status:** Bounded native checkpoint only; Phase 7 and replacement signoff remain
unmet. Original GDS/package and 6x4/20 ns constraints preserved; original fanout
acceptance unresolved. No full flow, promotion or external action.

## 2026-10-26 — Preserve physical and representation evidence separately

**Context:** Fresh same-net markers include a real _07614_ notch and regions
already covered by the existing metal union; marker totals alone conflate these.
**Decision:** Retain the two-wire physical correction after fresh full-die
217 to 213 checking (4 exact markers removed, zero added), with unrelated
geometry/cells/connections, original vias/RECTs and target continuity preserved.
**Alternatives considered:** Do not blindly move vias or fill metal that already
exists. Test two redundant covered RECTs separately as a zero-union diagnostic;
its 217-marker result is not a physical repair claim,
defect waiver, proven internal mechanism or next physical checkpoint.
The first uncompensated jog trim is rejected for a new minimum-area marker;
retain its failure evidence and use only the independently area-compensated
variant as the physical checkpoint, subject to its native gate.
**Consequences:** Use the physical candidate's exact fresh list for further
mapping. Native marker changes do not establish independent manufactured defects;
complete physical signoff and fresh all-corner extracted timing remain required.
Evidence and exact source/tool hashes: submission-retry3-remaining-notches-20261026.md.
**Status:** Bounded native checkpoint retained; Phase 7 incomplete. Original
6x4/20 ns package, dirty changes and unresolved original fanout boundary preserved.
No full flow, promotion, push, submission or external message.

## 2026-10-26 — Reject occupied local bridges before physical mutation

**Context:** The current 213-marker ODB has real crossing clusters surrounded by
occupied routes. Historical local corridors no longer describe free geometry.
**Decision:** Preserve measured fixed-neighbor no-path results, local-lineage
comparisons, and source/bridge rejections without writing an ODB or restarting
hardening. The 213-marker checkpoint remains unchanged.
**Alternatives considered:** Old net652/net1313 Metal3 fragments now overlap
net1904/net10859. A source-via extension hits net680/net495. Direct Metal2/Metal4
bridges for net13691 and _18825_ hit measured occupied columns/landings. None is
justified as a physical trial. No whole-wire rollback or blind track sweep.
**Consequences:** These bounded model results do not prove impossibility, change
the original GDS's fanout applicability, or provide new physical signoff. A next
trial must include a complete coupled correction of blockers or a measured clear
corridor. Evidence: submission-retry3-congested-clusters-20261026.md.
**Status:** Read-only diagnosis retained; no new correction validated. Phase 7
remains incomplete; original 6x4/20 ns package and dirty work preserved.

## 2026-10-26 — Current native spacing and coupled access corrections

**Context:** Exact213 retained 29 spacing markers. Previously rejected bridges
and occupied corridors remained unsuitable repair targets.
**Decision:** Accept only each hash-bound physical correction with a fresh
full-die exact-marker subset, unchanged unrelated geometry/placement/connections,
original RECTs, target continuity and native antenna. The resulting chain is
213 → 211 → 208 → 207; current ODB is `.local-cmos5l/drc-coupled-upper-notch-20261026/candidate.odb`, SHA256
`d282185d6b2b2fe124d2adc5dafef979ccc7a0fafe6fe946bd25ddc7823f2091`. Use the report [submission-retry3-current-spacing-20261026.md](submission-retry3-current-spacing-20261026.md) and retained audit.
**Alternatives considered:** Offset net1014 alignment, unaccompanied access
straightening and wider two-row moves were rejected by measured foreign
occupancy. Include the blocking via access and compute its clearance instead.
The net129/net14211 direct Metal3 bridge also remains rejected before mutation.
**Consequences:** 207 exact native markers remain; no
modified ODB gains extracted/signoff/GDS/precheck qualification from these checks.
Keep 6×4/20 ns, original package/fanout disposition, all prior evidence and dirty
changes. No full-flow restart or package promotion is justified by this result.
**Status:** confirmed by Hausen's authorized bounded physical-only continuation;
native-only checkpoints, with Phase 7 incomplete and original fanout acceptance
unresolved.


## 2026-10-26 — Native source-pin2412 correction to 206 markers

**Context:** The current exact207 native report identifies a 15nm Metal2 overlap
between net2412's source Via1 and _15095_; retained historical flow markers are
not repair inputs. The original submission fallback and all dirty work must stay
preserved under the authorized fixed6x4/20ns physical-only scope.
**Decision:** Retain the isolated180nm net2412 Via1 move with YY-to-XX landing
and shortened M2 stub as experimental206. Measured pin overlap250x30nm, added
foreign M1/M2 gaps205/210nm, component minimum area, unchanged unrelated
geometry/placement/connections, target continuity, native antenna and full-die
native207->206 with one exact removal and zero additions all pass.
**Alternatives considered:** A direct net4999 M4 bridge intersects VGND. A coupled
escape including a30nm _18437_ column move is blocked by net631/net1315/_22335_.
Both are rejected before mutation, not treated as impossibility proofs.
**Consequences:** Current206 still has183 short and23 spacing markers. The moved
source landing has180nm M1 pin overhang; complete GDS checks and fresh extraction
remain required. No replacement packaging or full flow is justified. Original
428-fanout applicability/acceptance remains unresolved; passing fallback stays.
**Status:** confirmed by Hausen for bounded physical-only scope; experimental
native checkpoint retained, not extracted signoff or submission readiness.

## 2026-10-26 — Require zero fanout and reuse an existing buffered branch

**Context:** The user said “keep going on, just assume fanout is not accepted”.
The preserved package has428 findings per corner; retained retry3 and fresh206
fanout-only checks identify four drivers at9 against the pinned library limit8.
**Decision:** Treat zero max-fanout findings as a required working acceptance gate,
without claiming a newly established external rule or malfunction. In a separate
bounded physical ECO, move only _30788_/B from cfg_status_word[31] to the output of
its existing noninverting eco_fanout_20261020_4 buffer. Preserve placement, all other
connections, external junctions and original RECT physical geometry. Retain a
computed area extension; reject every new exact native marker.
**Alternatives considered:** Do not waive fanout or change limits. Do not remove
antenna protection. Four coupled DRC lifts and the direct net4896 existing-access
transfer are blocked and rejected before mutation; do not repeat those fixed plans.
A first guard attempt failed before mutation and is preserved separately.
**Consequences:** The candidate keeps the exact206 native multiset, zero additions,
13 retained target terminals, native antenna zero, and fixed6x4/20ns. Fresh
three-corner fanout-only checks improve4->3; parent inputs9->8, child2->3. The
remaining drivers _31434_/Y, fanout4896/X and fanout4979/X still block acceptance.
The Boolean signal is preserved by pinned X=A, but delay must be requalified by
fresh extraction/timing. Complete physical signoff, final GDS and precheck remain
unperformed. Original package and baseline ODB remain unchanged.
**Status:** confirmed by Hausen for the zero-fanout working requirement; bounded
existing-buffer ECO passes local checks only, with no submission promotion.


## 2026-10-27 — Redistribute whole branches under the zero-fanout gate

**Context:** The authorized exact206/three-finding checkpoint has spare capacity
on net4896's existing BUF-2 output. fanout4979's immediate outputs are full,
but its equivalent upstream signal has four loads. Zero max-fanout findings
remains the user's working requirement, not new external acceptance evidence.
**Decision:** Retain two independent bounded physical ECOs: transfer the complete
four-load net4896 branch to the existing BUF-2 output, then transfer fanout4977/A
and its branch diode from net4979 to its existing equivalent upstream signal at
a measured M4/M3 crossing. Verify pinned X=A, unchanged unrelated geometry and
placement/connections, all original RECTs, whole target continuity, minimum area,
native antenna and exact zero-added-marker full-die DRC before retaining each.
**Alternatives considered:** Reject the three-load net4896 cut for disconnecting
_30977_/A; exact native DRC alone does not prove continuity. Preserve that ODB.
For the remaining _06779_ driver, two complete inverter-pair access plans are
blocked and rejected before mutation; mapped nearby filler groups fit INV-1
but not BUF-1. A wider finite filler map has no buffer-sized gap. Do not repeat
those fixed plans, waive fanout, remove antenna protection or blindly sweep tracks.
**Consequences:** Fresh fanout-only FF/TT/SS checks improve3->2->1; native remains
exact206 with zero added/removed markers. Both identity substitutions preserve
Boolean value only; no fresh extracted setup/hold/slew/cap or complete physical
signoff exists. _31434_/Y remains9/8 and blocks acceptance. Original GDS/package
and recovery evidence are unchanged. Phase7 remains incomplete.
**Status:** confirmed by Hausen's authorized physical-only continuation; bounded
checkpoints retained with promoted=false, fixed6x4/20ns and zero-fanout gate.


## 2026-10-27 — Retain zero fanout only with exact zero-added native evidence

**Context:** The preceding bounded checkpoint has206 native markers and one9/8 fanout finding per corner. The user requires zero fanout for acceptance. No adjacent four-site BUF-1 filler gap exists in the mapped whole-die inventory.
**Decision:** Within the already authorized physical-only scope, retain the bounded two-INV-1 identity-buffer revision in fanout-06779-west-identity-notch-20261027. It replaces exactly the existing filler area, preserves the original branch diode and all unrelated state, and has zero fanout findings in fresh FF/TT/SS plus exact206->206 native evidence.
**Alternatives considered:** Earlier complete access proposals are blocked before mutation. The first native-tested zero-fanout variant adds one self-spacing marker and is rejected despite its fanout improvement. The revision starts independently from the accepted source and fills measured missing metal, not a redundant covered patch. Later read-only detours at _03296_/net1337 find no route in two finite fixed-neighbor models; no ODB mutation follows.
**Consequences:** Signal-cell area increases10.8864um2 while filler area decreases by exactly that amount; footprint remains6x4 and clock20ns. Two inverter delays need fresh extracted timing. Fanout-only checks and Boolean substitution do not qualify setup/hold/slew/cap, full LVS/DRC, final GDS, precheck or functional timing.206 native markers still block closure. Preserve rejected evidence, original fallback and recovery; no promotion or full-flow restart.
**Status:** bounded experiment within the users authorized physical-correction scope; not signoff; Phase7 incomplete.


## 2026-10-27 — Fill a measured clock-metal notch and retain the zero-fanout gate

**Context:** The audited zero-fanout candidate still has206 native markers.
Fresh geometry mapping identifies an actual 50 by45 nm gap in clknet_0_clk.
The separate net1433/net2651 marker regions are already covered by their net's
metal and their earlier redundant-RECT diagnostic did not remove markers.

**Decision:** Within the authorized physical-only continuation, append one
Metal2 RECT at (733770,179655)-(734020,180100) DBU to clknet_0_clk. Exact added
union is2,250 nm2, no original metal is removed, and mapped foreign clearance
is at least375 nm. Retain the complete original encoded wire prefix, all vias,
all cells and connections. Accept only as a bounded checkpoint after native
206 to204 with zero additions, fresh three-corner zero fanout and independent
continuity, antenna, placement, power and readback checks pass.

**Alternatives considered:** Repeating the covered-RECT diagnostic or either
unchanged fixed-neighbor crossing search would add no new evidence. A crossing
repair still needs complete mapped routes for every displaced blocker.

**Consequences:** Native204 remains183 shorts and21 spacing markers. Nine clock
terminals and51 vias remain in one component. Clock RC and extracted timing
are unqualified; prior timing reports do not qualify this routing change.
The user's zero-fanout acceptance assumption remains mandatory, without any new
external acceptance claim or inference of malfunction from fanout alone.
Fixed6x4/20ns, RTL, constraints, original fallback and all earlier evidence remain.
Exact hashes and checks are in submission-retry3-clock-notch-20261027.md.

**Status:** Bounded physical correction verified within authorized scope;
not signoff or package promotion. Phase7 incomplete.


## 2026-10-27 — Reject incomplete detours and blocked B/D column corrections

**Context:** Exact204 has zero retained FF/TT/SS fanout findings but unresolved
native shorts/spacing. Independent net129/net14211 detours and current B/C/D pin
access geometry provide specific next repair candidates without changing RTL.

**Decision:** Preserve exact204. Reject four finite detour screens without ODB
mutation: both preferred-direction branch alternatives, the more complete
Manhattan net129 model, and a coupled net129/net1131 model that fails before its
second route. Reject the B/D column proposal at60/65 nm foreign Metal2 clearance.
Reject its three-net18433 extension at125/130 nm Metal2 gaps to net2073 and75/120
nm Metal3 gaps to net475. Required basic clearance remains210 nm. Preserve exact
maps, paths, rejected proposals and straight-column bounds for a coupled next step.

**Alternatives considered:** Repeating earlier occupied bridges or treating a
partial route as a correction would not satisfy the required complete plan.
Allowing nonpreferred Manhattan segments expands the search model, consistent
with existing geometry; it does not relax physical or submission constraints.

**Consequences:** No new physical candidate or native marker reduction. The
accepted exact204 ODB/report and zero-fanout evidence remain unchanged. The new
read-only screens do not establish irreparability. A further B/D correction must
account for net2073/net475, use a different measured topology, or select another
cluster. Fresh extracted timing/electrical and full signoff remain open.
Fixed6x4/20ns, RTL, constraints, dirty changes and fallback/recovery are preserved.
Evidence and exact hashes: submission-retry3-coupled-screens-20261027.md.

**Status:** Rejected before mutation within authorized physical continuation;
Phase7 incomplete; no promotion.


## 2026-10-27 — Cross-check native findings against exact-candidate layout DRC/LVS

**Context:** The user asked whether every native marker must be removed. The fresh OpenROAD count is screening evidence; no external Tiny Tapeout requirement for this fresh count to be zero has been established. The explicit user working acceptance policy remains zero max-fanout. Real physical shorts still require resolution.
**Decision:** Following the user's “ok continue,” export the exact 204-marker, zero-fanout ODB to a separate GDS and regenerated powered netlist, then run pinned KLayout/Magic DRC and GDS-based Magic extraction/Netgen LVS. Preserve the candidate, fixed 6×4 footprint, 20 ns SDC, existing deck options, fallback and historical evidence. Do not mutate routing or promote the export. Use GDS extraction for the connectivity cross-check; this strengthens the diagnostic input rather than relaxing a physical constraint.
**Alternatives considered:** Continuing manual native-marker removal without final-layout disposition would not establish which findings affect acceptance. Dismissing markers without evidence would also leave physical correctness unqualified.
**Consequences:** The isolated directory is `.local-cmos5l/native204-layout-crosscheck-20261027/`. This diagnostic does not qualify extracted timing, functional behavior, precheck, or external acceptance. Phase 7 remains incomplete pending exact-artifact physical and timing qualification.
**Status:** confirmed by Hausen


## 2026-10-27 — Preserve interrupted diagnostics and resume only missing checks

**Context:** Laptop shutdown stopped the diagnostic container with exit255 during Magic DRC. No completed Magic result, extraction or LVS was available; completed export/KLayout evidence and exact artifact hashes survived.
**Decision:** Continue the already authorized cross-check in a fresh isolated recovery directory. Retain all original container/files/status/manifests, reuse the exact GDS and regenerated powered netlist, and run interrupted Magic DRC independently of GDS extraction/Netgen LVS. Verify actual host/Docker state before launch and never interpret an unfinished empty report or stale active status as a completed check.
**Alternatives considered:** Restarting the original worker would attempt to reuse evidence directories and repeat completed checks. Serializing the entire recovery behind Magic DRC would unnecessarily withhold independent connectivity results. Neither is needed.
**Consequences:** Existing thresholds, fixed6×4 footprint and20ns SDC remain unchanged. This is recovery of authorized diagnostics, not a new RTL/physical design decision. The shutdown cause is undiagnosed. No candidate promotion or physical/timing pass follows merely from successful recovery.
**Status:** confirmed by Hausen (continuation authorization)


## 2026-10-27 — Prioritize connectivity groups using exact LVS correlation

**Context:** The user asked what comes next after the recovery. LVS fails with108 fewer layout nets. The native-short graph predicts the same deficit and its178 named nets exactly match the LVS bad-reference-net set.
**Decision:** Prioritize mapped connectivity repairs by connected net group, starting with small components whose full replacement route can be screened. Use fresh native/GDS/LVS evidence to measure improvement while retaining zero fanout and fixed6×4/20ns. Keep native spacing disposition separate and do not equate marker counts with independent defects.
**Alternatives considered:** Waiting for Magic DRC is unnecessary before investigating an established LVS failure. Treating every native marker as a proven distinct defect would misrepresent the graph and checker results.
**Consequences:** This is a read-only prioritization within existing repair authorization. No physical candidate or new design choice is implemented; the aggregate match is not a proof of each individual extracted-net partition. Phase7 remains incomplete.
**Status:** confirmed by Hausen (continuation authorization)

## 2026-10-28 — Reject incomplete routes and power-strap collisions before ODB mutation

**Context:** The exact204 candidate's real shorts correlate with failed GDS LVS. Recovery Magic now completes with34 spacing findings, while independent route screens cannot complete the investigated fixed-neighbor repairs.
**Decision:** Retain the unchanged checkpoint. Reject five finite-frontier route searches and the complete net630 lift that intersects the fixed VPWR strap. Preserve every original terminal and all prior evidence; no partial connection, simple disconnected-section deletion or regular-route-only clearance claim qualifies as a repair.
**Alternatives considered:** Direct net10891 replacement; original-endpoint and alternate-attachment net1051 branch replacement; net345/net147 crossing-section detours; a measured two-via M4 lift of net630. The finite screens fail; the lift collides with power metal. These are bounded negative results, not impossibility proofs.
**Consequences:** No ODB/GDS changes, fresh candidate STA/LVS/DRC qualification or promotion. Continue with complete coupled blocker maps or a demonstrated different topology, under fixed6×4/20ns and zero-fanout working policy. Zero native markers is not newly asserted as an external requirement. Physical closure and extracted timing remain outstanding.
**Status:** confirmed by Hausen — continuation of explicitly authorized bounded physical repair investigation and preservation policy.

## 2026-10-28 — Retain coupled net1313/net10859 repair as a bounded experimental checkpoint

**Context:** Exact204 GDS/LVS establishes real shorted connectivity. The initial net1051/net10891 trial violated the inherited Metal2–Metal4 routing range and added native findings; complete M2–M4 alternatives failed their bounded screens.
**Decision:** Preserve every rejected artifact and retain the separately screened net1313/net10859 correction as an unpromoted200-marker checkpoint. It repairs one named crossing, with native204→200/zero additions, zero FF/TT/SS fanout, unchanged KLayout16 and extracted LVS deficit108→107. Cells/cell area, footprint6×4, clock20ns, RTL, constraints, ports, unrelated routing and power geometry remain unchanged; exact metal union increases0.2457µm². No extracted timing number is claimed.
**Alternatives considered:** Reject Metal1 transit, the native206 trial, incomplete fixed-neighbor/coupled routes and connectivity-safe deletions that retain the conductive short. Do not repeat preserved failed screens unchanged or treat aggregate counts as separate defects.
**Consequences:** Remaining179 native short markers and21 spacing, failed LVS with107 net deficit, and unqualified extracted timing keep Phase7 incomplete. This candidate needs continued physical closure and all remaining extracted20ns FF/TT/SS/antenna/functional/exact-GDS precheck gates before promotion. The original fallback and exact204 source remain intact.
**Status:** confirmed by Hausen (previously authorized bounded repair scope); experimental candidate, not promoted or submitted.

## 2026-10-31 — Reattach all three net454 branches before retaining a repair checkpoint

**Context:** The exact200 candidate still fails extracted LVS with107 fewer layout nets. Fixed-neighbor and several coupled screens cannot complete replacement routes. Complete net454/net4985 mapping shows that deleting the crossed M4 paths separates three original terminal groups.
**Decision:** Preserve21 incomplete proposals and retain a separately guarded full net454 correction as an unpromoted197-marker checkpoint. A lower M4 detour and upper M2–M4 reattachment reuse the original trunk via and reconnect every original terminal. Only net454 changes; the small mapped `_03423_` blocker, net4985, all unrelated raw wires, cells/cell area, ports, placement, connections and special wires remain unchanged. No RTL,6×4 footprint or20ns constraint change. Exact metal union increases3.713225µm² and six technology vias are added; no extracted timing number is claimed.
**Alternatives considered:** Preserve and reject incomplete fixed-neighbor/coupled routes, an independently rejected lower landing that misses spacing by10nm, and a proposed tail via that violates same-net cut spacing. The final correction detours on M4 below the crossing and reuses the original tail via. Do not repeat unchanged failed screens or treat native marker counts as separate physical defects.
**Consequences:** Fresh native200→197 adds zero findings; FF/TT/SS fanout remains zero; KLayout's exact16 findings are unchanged. Actual GDS extraction/LVS improves the deficit107→106 and removes only net454/net4985 from the bad-reference set. LVS still fails,176 native short markers/21 spacing remain, and extracted20ns timing/electrical plus remaining physical/antenna/functional/exact-GDS precheck obligations keep Phase7 incomplete. Earlier candidates, fallback and all evidence remain intact. Zero fanout is the user's working policy; no external zero-native-marker requirement is asserted.
**Status:** confirmed by Hausen (previously authorized bounded repair scope); experimental candidate, not promoted or submitted.

## 2026-10-31 — Retained-component access model and terminal-via repair boundary

**Context:** Sixteen complete proposals from exact197 failed conservative bounded screens; partial first-net connections could not reconnect their coupled blockers. The inherited search coordinate set omitted many exact retained target junctions and via centers.
**Decision:** Preserve all failed proposals and extend the search model to include retained target coordinates and complete retained-component attachment sets, keeping metal/cut clearances and M2–M4 fixed. Do not create an ODB until a complete correction independently passes continuity, area and spacing guards. An exact-GDS query additionally fixes the net16508/net2209 repair boundary: all34,300nm2 of conductive overlap lies on net16508's original terminal Via1 landing, so changing only net16508 path4 cannot repair it while preserving that via. A new topology must separate net2209 paths43/44 and reconnect both original components.
**Alternatives considered:** Keeping the old coordinate omission, accepting partial coupled paths, or deleting a disconnected branch would not establish a valid correction. The revised fixed-neighbor node-limit result and component frontier exhaustion are finite-model negative evidence, never impossibility proofs. No previous failed screen is silently repeated or promoted.
**Consequences:** No routing, cell area, placement, RTL, clock, configuration, footprint or constraint change. Exact197 remains the source with retained zero FF/TT/SS fanout evidence, native197, KLayout16 and failed LVS deficit106; no fresh candidate or extracted timing qualification exists. All204 prior dirty files, historical manifests, fallback and interrupted/rejected evidence are preserved. Sixteen proposal directories and27 stopped pinned containers remain available. See submission-retry3-retained-access-screens-20261031.md. Zero fanout remains the user's working policy, without asserting external acceptance or malfunction from fanout alone. Phase7 remains incomplete; no promotion.
**Status:** confirmed by Hausen through existing physical-repair authorization; bounded investigation only.


### 2026-10-31 — Reject incomplete blocker-frontier and trunk corrections

Retain exact197 as the immutable bounded experimental source. Reject all ten new
complete-correction hypotheses: net2209/_23340_ coupled with net7542 (two access
topologies), net7542/net1246, net1336 (horizontal and full-bend variants), or
net12872 (greedy and reserved-net2209 variants), plus the net345 horizontal,
net147 retained-trunk notch and net147/_07848_ coupled variants. The reserved
variant reconnecting _23340_ is insufficient because net12872 remains disconnected.
No partial route may be written to ODB. Finite search exhaustion and query counts
do not establish impossibility or mandatory reroutes of observed blockers.

Preserve all proposals, maps, diagnostics, logs, stopped containers and manifests;
do not repeat these topologies unchanged. Any next correction must reconnect all
affected terminals and preserve unrelated geometry before ODB creation, then pass
the established independent/native/fanout and exact-GDS layout/LVS gates. Keep
zero fanout as the user's working acceptance gate, separate from external
acceptance evidence. No RTL/constraint/footprint change, promotion or signoff;
Phase7 timing and physical closure remain unmet. See
`submission-retry3-blocker-frontier-screens-20261031.md` and its session audit.


## 2026-10-31 — Reject incomplete jog and access corrections

**Context:** Exact197 still contains real shorts and fails GDS-extracted LVS.
The new maps confirm net582/net630 M3 overlap and reveal the inherited power strap
and neighboring M2/M3 access barriers; two further small groups were also mapped.

**Decision:** Keep exact197 immutable. Reject every new manual or searched
correction that fails a foreign-clearance guard or cannot reconnect all affected
components. Preserve all14 screens, including the weighted-search and closed-set
variants, without interpreting expansion counts as physical defect counts or
finite failure as an impossibility proof. No partial route is written to ODB.

**Alternatives considered:** Direct M2/M4 net630 lifts; complete net630 access and
coupled net498 reroutes; opposite net582 trunk/component reattachments; direct and
complete net1582/net708 replacements. The reserved net630 tail-reuse geometry
clears foreign shapes conditionally, but net498 reconnection still fails. Earlier
reserved geometry also fails an independently recorded `_20415_` clearance.

**Consequences:** No accepted routing change, area/footprint change, promotion or
new signoff evidence. A next correction needs a different complete mapped blocker
topology or an untried group, followed by independent/native/fanout and actual
exported-GDS layout/LVS improvement gates. Preserve zero fanout as the user's
working gate, separately from external acceptance evidence. Phase7 remains
incomplete, including extracted20ns timing/electrical and final-layout closure.

**Status:** confirmed by Hausen for continued bounded physical-only repair;
all new routing hypotheses rejected or incomplete, with no candidate accepted.
Evidence: `submission-retry3-m3-jog-and-m2-access-screens-20261031.md`.


## 2026-10-31 — Retain complete two-branch correction as bounded native195

**Context:** Both _18383_ M3 paths4/11 overlap net1293 at the same crossing, so
one-segment removal leaves the physical short. The census and bounded failed
searches did not qualify partial routes.

**Decision:** Preserve a separate two-branch correction after complete guards,
serialization/readback, zero-added native, all-corner zero fanout and actual
exact-GDS LVS improvement. Retain all original vias and terminals, reuse the
existing M4 trunk through one new Via3, and keep a proven original M3 tail to
satisfy0.144um2 component area. Keep exact197 unchanged; do not promote195.

**Alternatives considered:** One-segment adjacent-layer and same-layer detours,
small blocker coupled corrections, and direct/component attachment searches. The
first complete two-path corridor failed minimum area; preserve that failure and
use the corrected original-tail geometry with the same guard, rather than relax
the rule. The prepared broader via-landing model is deferred after this repair.

**Consequences:** Native197->195, zero added; fresh FF/TT/SS fanout remains zero.
Metal union+0.0782um2 with fixed6x4/20ns and no RTL/configuration/cell change.
KLayout adds no findings and GDS-extracted LVS deficit106->105; LVS still fails.
All173 remaining affected names match native short names only in aggregate.
Preserve failed screens, stopped jobs, logs, manifests, interrupted/recovery runs
and the fallback. Require remaining physical closure and fresh extracted20ns
timing/electrical plus final-layout qualification before promotion. Local fanout
policy is not new external acceptance evidence or proof of malfunction, and zero
native markers is not asserted as an external requirement. Phase7 is incomplete.

**Status:** confirmed by Hausen for continued bounded physical-only repair;
new195 checkpoint is bounded and unpromoted. Evidence: `submission-retry3-two-branch-short-repair-20261031.md`.


## 2026-10-31 — Screen complete multiple-path cuts from exact197

**Context:** The supplied handoff names197; current disk also contains preserved later195 evidence and extensive failed one-path and coupled searches. Repeating a single crossed segment can retain the same physical short through another branch.
**Decision:** Honor the explicit exact197 experimental source, preserve195, and screen seven previously unrecorded complete multiple-path removal sets with all original vias/terminals retained. Reuse hash-bound full target maps, transformed obstructions and special geometry; require complete independent guards before isolated ODB creation.
**Alternatives considered:** Repeating historical removal topologies is excluded; changing source to195 would depart from the explicit source instruction. Partial reconnections remain unaccepted evidence.
**Consequences:** No RTL, cell, footprint,20ns SDC, library or acceptance threshold change. New routes require zero added native markers and fresh FF/TT/SS zero fanout, then actual exact-GDS LVS improvement and no added KLayout findings. No extracted timing qualification or promotion follows from a corridor.
**Status:** confirmed by Hausen through the authorized physical-repair continuation; bounded screens in progress, Phase7 incomplete.


## 2026-10-31 — Reject staircase notches and preserve a clean orthogonal repair

**Context:** A complete net3873 corridor passed foreign-clearance and connectivity guards after a small M3 cap-area correction, but fresh native checking found ten added same-net M2 findings around tiny jogs.
**Decision:** Preserve and reject that206 ODB. Start again from the explicit exact197 source, replace the jogs with three mapped aligned M2 spans, retain all original terminals/vias and the144000nm² M3 cap correction, and require all bounded and actual exact-GDS improvement gates anew.
**Alternatives considered:** Accepting the short removal despite additions violates the authorized gate. Patching the rejected ODB or rolling back whole wires would lose the source/preservation boundary. Copying the separate195 checkpoint would not implement the requested exact197 experiment.
**Consequences:** New196 candidate changes only net3873, adds one Via2 and0.9469µm² metal, preserves cell area/6×4/20ns, passes fresh zero fanout and zero added native findings, keeps KLayout16 unchanged and improves extracted LVS deficit106→105. This remains a separate branch from195. The foreign-only search model does not certify same-net planar notch rules; native checking remains required. No extracted timing, fresh Magic DRC, complete LVS, precheck or promotion is claimed.
**Status:** confirmed by Hausen through authorized physical repair; bounded improvement measured, Phase7 incomplete.

## 2026-10-31 — Consolidate both bounded repairs from exact197

**Context:** Separate preserved195 and196 candidates repair different complete Metal3 crossings but neither alone includes the other correction.
**Decision:** Build a new isolated candidate directly from exact197 using both previously qualified final routes, with a fresh combined obstacle/continuity/area/cut-spacing screen before ODB mutation and complete fresh bounded/exported-GDS qualification afterward. Preserve both branches and all rejected evidence; use exact194 only as an unpromoted experimental checkpoint.
**Alternatives considered:** Advancing only one branch loses the other's measured improvement. Assuming independent results combine without fresh checks would miss potential geometric/connectivity interactions. No failed finite search was repeated and no threshold was relaxed.
**Consequences:** Only `_18383_`/net3873 routes change; metal union+1.025100um2, cell area/footprint unchanged. Native197→194, zero added, all FF/TT/SS fanout checks zero; KLayout16 unchanged; actual GDS-extracted LVS deficit106→104, still FAIL. Fanout is local policy; native/graph/LVS counts are not independent defects. Timing and final signoff remain unqualified.
**Status:** confirmed by existing autonomous physical-repair authorization; bounded experiment only, promoted=false; Phase7 incomplete.

## 2026-10-31 — Reject fragmented native-spacing regressions; retain exact193 bounded improvement

The first complete net1170/net1348 corridor passed foreign-clearance, target connectivity, cut-spacing and minimum-area guards but native194→375 added182 net1348 M4 spacing markers. Reject it despite removal of the intended short; preserve its ODB/evidence. Complete orthogonal replacements were screened before a new ODB; the lower-area xfirst variant passes native194→193 with zero additions, fresh six zero-fanout checks, exact GDS shape/removal proof, unchanged KLayout16 and actual LVS deficit104→103. Use its hash-bound exact193 ODB as the next bounded source after audit; do not overwrite or promote it. Preserve the alternate complete orthogonal proposal,25 incomplete finite corridors, one minimum-area rejection and all preliminary versions/errors. Fourteen prepared hypotheses remain unexecuted and three long blockers require extended complete maps; finite frontier exhaustion is not an impossibility proof.

All original vias and16 terminals remain, only the two mapped target raw wires change, fixed6x4/20ns/configuration/SDC preserved. Native/LVS graph agreement is aggregate evidence only; counts are not independent defects and zero native markers is not established external acceptance policy. Require zero max-fanout locally without claiming fanout proves malfunction. Residual LVS FAIL, fresh Magic DRC/extracted timing/electrical/functional/final precheck outstanding; no promotion, Phase7 incomplete.


## 2026-10-31 — Repair the M2 crossing through a complete coupled M3 reattachment

**Context:** Exact193 still has a40000nm2 net1370/_22721_ crossing on M2. Lifting net1370 to M3 conflicts with net1461, which must be fully reconnected. The previously prepared206 hypothesis had not been route-screened.
**Decision:** Preserve193; freshly map complete target/blocker/partner routes and qualify a new isolated two-net correction. Reject partial routes. Preserve the first complete50x75nm staircase as a proposal only; independently screen both orthogonal replacements before writing the lower-area yfirst ODB. Add a merged-polygon spacing regression guard, while retaining fresh native DRC as mandatory because that screen is not native rule equivalence.
**Alternatives considered:** Both single and coupled net1348/net764 reattachments, the wider upper-branch topology, previous unexecuted one-blocker hypotheses and three formerly map-limited hypotheses. Eighteen finite route searches failed; none proves physical impossibility. Three one-blocker and two three-net prepared proposals remain unexecuted after success.
**Consequences:** Only net1370/net1461 change; all13 original terminals/every via retained, two Via2_XX added; metal union+0.217800um2, cell area/fixed6x4/20ns unchanged. Fresh native193→192 removes one M2 short with zero additions; six fanout-only corners zero; antenna/placement/power pass. Exact GDS12-shape proof, unchanged KLayout16 and actual LVS deficit103→102 support a bounded repair, with LVS still FAIL. No extracted timing or final physical acceptance follows; local fanout policy is not new external evidence. Preserve every checkpoint, rejected experiment/log and finalized manifest.
**Status:** confirmed by the existing autonomous physical-repair authorization; bounded, unpromoted experiment only. Phase7 incomplete.


## 2026-10-31 — Recover preservation audit with the repository owner's UID

**Context:** The first final audit container's default root user triggers Git's dubious-ownership guard, unlike the prior passing1000:1000 audit. This is an audit transport/ownership failure, not a failure of native192/fanout/layout/LVS improvement checks.
**Decision:** Preserve the failed receipt/log, empty placeholder, root-user probe and containers. Run a new versioned read-only audit as repository owner1000:1000 with GIT_OPTIONAL_LOCKS=0. Keep all original seals and reports untouched; bind the append-only recovery note with exact chronology before snapshots and separate current hashes. Do not change Git configuration or substitute process output.
**Consequences:** Physical results and exact artifacts are unchanged. CURRENT-CHECKPOINT-v2.json requires AUDIT-v2.json PASS before experimental continuation. No physical rerun or promotion; LVS still fails, Phase7 remains incomplete.
**Status:** confirmed by existing autonomous physical-repair and preservation authorization.


## 2026-10-31 — Load the historical audit explicitly as text

**Context:** Audit v2 fixes container ownership but its text-only compile hook is bypassed by runpy's bytes input; the first historical live chronology hash therefore fails. Independent checks confirm both exact before snapshots still equal the prior193 seal.
**Decision:** Preserve v2 as FAIL and use an explicit text loader for that one historical audit. Keep actual Git status unchanged, preserve all original audit/evidence seals, use exact snapshots for historical reads and independently verify current209-path/prefix/hash guards. Version all receipts/helpers instead of overwriting them.
**Consequences:** No physical rerun or geometry change. Native192/GDS/LVS improvement remains bounded and unpromoted. Require AUDIT-v3 PASS before experimental continuation; Phase7 incomplete.
**Status:** confirmed by existing preservation/repair authorization.

## 2026-10-31 — Preserve exact192 after thirteen incomplete complete-route screens

**Context:** The net1348/net764 connectivity group survives exact192; five prepared alternatives had never been route-screened. Earlier bounded portals excluded several retained via access regions.
**Decision:** Refresh complete exact192 maps, run the five proposals, then map additional retained via access before expanded single/coupled/three-net corrections. All13 searches remain incomplete. Preserve partial routes, preparation failures and exact192; do not create an ODB or claim new native/fanout/layout qualification.
**Alternatives considered:** Repeating narrow corridors or accepting only the tentative net764/net1348 half would not reconnect every original component. The new jointly freed three-net topology also fails to reconnect net1170. Finite failure is not impossibility.
**Consequences:** Footprint6x4,20ns, RTL, constraints and all source artifacts remain unchanged. Existing native192, zero-fanout working-policy evidence, KLayout16 and failing LVS deficit102 remain the bounded baseline. Further repair must start with a different fully mapped topology; final extracted timing/DRC/LVS/functional/precheck gates remain outstanding.
**Status:** Authorized bounded physical-only screens complete; no promotion; Phase7 incomplete.

## 2026-10-31 — Preserve exact192 after blocker-mapped coupled corrections

**Context:** Prior net1170/net1348/net764 finite screens did not reconnect every original component. Full blocker geometry was needed before a different correction.
**Decision:** Map complete blockers and test row exchanges, M2 branch replacements and new coupled topologies. All17 requests remain incomplete; partial routes never become an ODB. Preserve exact192 and every failure/placeholder. Align new bounded geometry distance with the pinned PDK's explicit Euclidean metal/cut rules, retaining all numeric values and adding conservative wide-metal guards; fresh native/KLayout zero-addition gates remain mandatory.
**Evidence:** Direct M3 diagnosis identifies15 foreign nets; separately guarded reserved four-net routes cannot establish the final net6465 reconnection. The left three-net topology fails in both orders. Six positive/negative/exact-bound PDK metric calibration cases pass; six new metric-aligned route requests also remain incomplete.
**Consequences:** No new native/fanout/layout qualification or promotion. Fixed6x4/20ns, RTL, SDC/config and source hashes remain unchanged. Native192, inherited zero fanout/KLayout16 and failing actual-GDS LVS deficit102 remain the baseline. Finite search failure is not impossibility; further repair needs genuinely new full topology/endpoint-blocker evidence. Extracted timing, final layout/functional/precheck gates remain outstanding.
**Status:** Bounded screen evidence preserved; Phase7 incomplete.


## 2026-10-31 — Reject incomplete alternate-group and four-net repairs

**Context:** Exact192 still fails LVS. Fresh full maps and exact-GDS queries confirm distinct net376/net388 and net13691/net1858 crossings; historical fixed and coupled failures remain preserved.
**Decision:** Reject all ten incomplete complete-correction searches and both foreign-clearance-failing complete manual alternatives. Conditional prescribed routes reconnecting one, two or three nets are evidence only until every additional blocker is fully reconnected and all independent/native/layout guards pass. Preserve the175nm landing rejection and versioned correction without altering original vias or spacing values. Keep the calibrated Euclidean metric and conservative wide-metal search guards; no numerical rule relaxation.
**Consequences:** No ODB/GDS, accepted repair, new native/fanout/signoff qualification or promotion. Exact192/native192, inherited zero-fanout working-policy evidence/KLayout16 and LVS FAIL deficit102 remain unchanged; fixed6x4/20ns and52 configuration/PDK/library hashes preserved. Actual209 dirty files, chronology prefixes, all ten stopped containers and all old/new evidence are retained with a transparent historical audit adapter. Finite graph failure is not impossibility; a next proposal needs a different complete topology or fresh full endpoint-blocker maps. Local fanout policy is not external acceptance or proof of malfunction. Phase7 incomplete.
**Status:** Authorized bounded physical-only investigation completed; no candidate promoted.


## 2026-11-01 — Retain original via landings and reject partial trunk exchanges

**Context:** Exact192 retains real conductive crossings and failed LVS. Historical single-segment M4 screens did not establish a complete correction. Old `_15019_` bases removed original Via2 instances, which the current boundary requires retaining.
**Decision:** Use fresh complete maps and different whole-trunk/joint-trunk topology, preserving every original via/terminal. Reject all five incomplete searches; first-net routes and the conditional net610 bridge remain diagnostic evidence only. Preserve failures and newly observed fixed blockers. Keep calibrated Euclidean distance, all numeric spacing/width/area/PRL constraints and conservative240/600nm wide-metal guards unchanged.
**Consequences:** No ODB/GDS, new native/fanout/signoff qualification or promotion. Exact192, fixed6x4/20ns, RTL,52 configuration/PDK/library inputs, original fallback and209 dirty files are preserved through full before copies and a transparent historical audit chain. Native192, inherited zero fanout/KLayout16 and actual-GDS LVS FAIL deficit102 remain unchanged. Further repair requires a different complete topology or full additional blocker maps; final timing/layout/functional/precheck gates remain outstanding.
**Status:** Authorized bounded physical-only investigation complete; no accepted correction; Phase7 incomplete.


## 2026-11-01 — Reject incomplete whole-branch and three-net Metal2 corrections

**Context:** Exact192 retains small Metal2 crossing groups. Historical crossed-path cuts did not establish a complete repair, and fixed endpoint blockers must be fully mapped before coupling.
**Decision:** Use fresh full maps, complete retained-component branches and original-via-preserving reservations. Reject thirteen incomplete complete-correction searches and two foreign-clearance-failing manual alternatives. Conditional target connectivity never substitutes for complete blocker reconnection. Keep calibrated Euclidean semantics, exact144000nm2 component area and all numeric spacing/width/PRL constraints with conservative240/600nm wide-metal guards unchanged.
**Consequences:** No ODB/GDS or fresh native/fanout/signoff qualification. Preserve all209 dirty files, earlier checkpoints/rejections/empty placeholders and original fallback. Actual dirty-set checks remain live while historical chronology hashes use only exact before snapshots through two documented adapter substitutions. Exact192 is unpromoted, LVS still fails with deficit102; final extracted timing/layout/functional/precheck gates remain outstanding.
**Status:** Authorized bounded physical-only searches complete; no accepted correction; Phase7 incomplete.


## 2026-11-02 — Require complete blocker reconnection for word832 reservation

**Context:** Exact192 word832 overlaps an original net13005 Via1 enclosure. Older3/6 screens and primitive failures exist; current full maps expose fixed via/M3/M4 endpoint blockers.
**Decision:** Preserve all original vias and terminal geometry. Test the broader whole dogleg and a genuinely different three-net topology with complete net14449 M3branch2 and net763 M4trunk49 reconnection. Reject three incomplete whole-correction searches and four prescribed foreign-clearance failures before ODB. The connected word832 reservation's exact area, cut/bounds and same-net checks do not waive either blocker's reconnection or native/extracted layout gates. Keep all numeric constraints and calibrated Euclidean semantics unchanged.
**Consequences:** All209 dirty files, prior seals/checkpoints/rejections/empty placeholders, interrupted queries and unused helper versions remain preserved. Historical chronology reads use only exact before snapshots through two narrow documented substitutions; all actual live dirty-path checks remain independent. No ODB/GDS, promotion or new native/fanout/signoff qualification. Exact192 remains LVS FAIL deficit102; final extracted timing/layout/functional/precheck gates remain open.
**Status:** Bounded physical-only screens complete without an accepted correction; Phase7 incomplete.


## 2026-11-02 — Preserve original vias in opposite whole-branch M2 screens

**Context:** Exact192 _17050_/net1293 retains a confirmed40000nm2 conductive crossing after the earlier _18383_ repair. Primitive path6 failures are known; no matching complete route request exists in the bound273+3 history.
**Decision:** Freshly map both complete targets and screen broader whole-component branch removals, retaining every original via/terminal and all unrelated geometry. Reject both incomplete requests before ODB creation. Keep Euclidean spacing, wide-metal/PRL, exact144000nm2 component area and all numerical constraints unchanged.
**Consequences:** No ODB/GDS, promotion or fresh native/fanout/signoff qualification. All209 dirty files, old seals/checkpoints/rejections/interruptions/empty placeholders and fallback remain preserved. Historical chronology reads use exact snapshots only; actual live dirty-path/hash checks remain independent. Exact192 remains LVS FAIL deficit102; final extracted20ns timing/layout/functional/precheck gates remain open.
**Status:** Authorized bounded physical-only screens complete without accepted correction; Phase7 incomplete.


## 2026-11-02 — Reject partial coupled reconnections

Both complete coupled _17050_/net1293 orders remain without a guarded correction. Jointly freed _17050_ M2paths1..7 and net1293 M2paths86/87/88, retaining every original via/terminal. All partials/logs remain evidence only; finite failure is not impossibility. Exact192/native192, inherited zero fanout/KLayout16 and actual LVS FAIL deficit102 remain unchanged; no ODB/GDS or promotion. Fixed6x4/20ns/RTL/constraints and209 dirty files preserved. See `.local-cmos5l/drc-native192-coupled17050-20261102/REPORT.md` and ATTEMPTS.json. Phase7 incomplete.


## 2026-11-02 — Keep complete small-group screens isolated

**Context:** Exact192 retains native shorts and failed LVS. Prior small-group and coupled branches are already exhausted in their recorded finite models.
**Decision:** Keep exact192 as the immutable source. Freshly map full route geometry for three small correlation groups, retain every original via/terminal, and screen six different complete branch requests. Treat all finite exhaustion as bounded evidence, not impossibility. Keep Euclidean210nm metal/220nm cut spacing, conservative240/600nm wide-metal guards, exact144000nm2 component area, fixed6x4 and20ns unchanged.
**Consequences:** No request produced a complete route; no ODB/GDS, new candidate qualification or promotion. Preserve all preparation failures/recoveries, logs, maps and prior seals. Native192, inherited KLayout16 and actual exact-GDS LVS FAIL deficit102 remain unchanged. Zero fanout remains the local user policy only. Final timing/layout/functional/precheck gates remain open.
**Status:** Authorized physical-only route screens complete for this batch; no accepted correction; Phase7 incomplete.


## 2026-11-03 — Preserve exact192 and reject incomplete `_15096_` branch screens

**Context:** Exact192 contains confirmed conductive Metal2 overlaps for `_15096_`/`_15097_` and `_15096_`/net1445. Complete topology requires preserving all original vias and terminals; connectivity diagnostics show crossed-path deletion disconnects terminal groups.
**Decision:** Use fresh complete maps and actual exact-GDS overlap evidence, then retain all four finite complete-route search outcomes and the paired helper's pre-search clearance failure. Do not treat finite exhaustion as impossibility or the failed helper as a route result. Keep the exact192 ODB unchanged.
**Consequences:** No guarded correction, candidate ODB/GDS, fresh native/KLayout/LVS/fanout/signoff evidence, or promotion. Preserve all209 existing dirty paths, failed preparation/capture attempts, empty placeholders, worker receipts, prior seals and original fallback. Keep fixed6x4/20ns, RTL/constraints, numeric rules and the user's zero-max-fanout local policy unchanged. Exact192 remains native192; inherited extracted LVS still fails with deficit102. Final extracted timing/layout/functional/precheck gates remain open.
**Status:** Authorized physical-only screens complete without an accepted correction; Phase7 incomplete.


## 2026-11-03 — Keep the three-net correction complete and bounded

**Context:** Exact192 GDS confirms three coupled Metal2 overlaps among `_18995_`, `_22766_`, and `net2480`; removing any one source branch requires preserving full terminal connectivity.
**Decision:** Keep exact192 immutable and screen complete path replacements with all original vias and terminals represented. Expand the search from the local M2-M4 box to the full mapped region, then include Via1/Metal1 routing under the unchanged spacing and area rules.
**Alternatives considered:** A single `_18995_` branch search, a coupled `_18995_`/`_22766_` order, wider mapped bounds, and an M1-enabled topology. Each finite model exhausted before finding the first `_18995_` route; the coupled requests did not reach `_22766_` path 5.
**Consequences:** No ODB/GDS candidate or qualification was produced. The exact192 baseline, fixed 6x4 footprint, 20 ns clock, zero-max-fanout local gate, and all numeric physical rules remain unchanged. Select another small exact192 component after refreshing the bound request history.
**Status:** Bounded screening completed; no candidate accepted or promoted.


## 2026-11-04 — Preserve the exact192 word869/net14563 bounded search results

**Context:** Exact192 GDS contains a named Metal2 overlap between word869 and net14563. Both complete target routes, original vias and terminals were freshly mapped.
**Decision:** Keep exact192 immutable and retain seven complete or coupled route-search outcomes. Preserve the partial original word869 crossing branch and distinguish the net14563 M1 search limit from finite frontier exhaustion. Do not mutate an ODB or accept a partial route.
**Alternatives considered:** The two single-net word869 screens, two net14563 screens, both coupled orders and the search-only keepout variants were retained as bounded evidence. The coupled path6-first route does not remove the crossing; the blocker net still failed its finite search. Search limits and finite exhaustion do not establish physical impossibility.
**Consequences:** No candidate ODB/GDS, fresh qualification or promotion. Exact192 remains native192/KLayout16/LVS FAIL with deficit102. Fixed6x4,20ns,RTL,constraints, numeric guards and fallback remain unchanged. Refresh bounded route-request history after sealing, then select a different small exact192 group; Phase7 remains incomplete.
**Status:** Bounded physical-only screens complete; no candidate accepted or promoted.


## 2026-11-04 — Retain the _06627_/net6245 route as an unpromoted bounded candidate

**Context:** Exact192 GDS contains a measured Metal2 overlap between _06627_ and net6245. Complete maps showed that removing net6245 path3 requires a full reconnection while retaining its original vias and terminals and preserving the other net's geometry.
**Decision:** Keep exact192 immutable and retain the guarded net6245 path3 replacement in a separate candidate ODB. Reject the direct reconnect after same-net spacing/notch observations and reject the existing-M3-anchor route after its 60,900 nm2 component failed the fixed 144,000 nm2 minimum. The supported route passes the independent same-net and complete-geometry guards.
**Alternatives considered:** The direct Via2 reconnect and the M3-anchor route were rejected by their recorded independent checks. The M2-support variant is the only candidate created; it replaces net6245 path3 and preserves the source path's supported M2 segment.
**Consequences:** Fresh native DRC improves192 to191 with zero added markers, fresh FF/TT/SS max-fanout checks remain zero under the local user policy, KLayout stays16 with zero additions/removals, and actual exact-GDS LVS improves deficit102 to101 while still failing. The candidate is not promoted. Exact192 remains the next source; fixed6x4,20ns, RTL, constraints and numeric physical rules remain unchanged. Extracted timing/electrical, final DRC/LVS, functional and exact-GDS precheck gates remain open.
**Status:** Bounded candidate retained; no promotion; Phase7 incomplete.

## 2026-11-04 — Keep the exact192 pair repair bounded

**Context:** The selected native short links `_10023_` path 3 and word773 path 13. Exact source GDS contains the same geometric overlap, but does not provide per-net extraction identity.

**Decision:** Keep the exact192 ODB immutable. Reject the mapped south U bypass because it overlaps `_08049_`; complete a full-window M2–M4 search replacing only `_10023_` path 3. Record its finite frontier exhaustion as a bounded negative result, not a physical impossibility result. Create no candidate and promote nothing.

**Alternatives considered:** The south U bypass had a direct mapped collision. Earlier word773 path13 bypass and visibility-graph attempts exhausted or hit blockers; a prior `_10023_` whole-net attempt used a different descendant ODB and is not transferable. No complete replacement route was produced.

**Consequences:** Candidate-specific native DRC, KLayout, six-corner fanout, antenna, placement, power, extracted LVS, timing, and exact-GDS precheck remain unrun. The 6×4 footprint and 20 ns clock remain fixed. Phase 7 is incomplete.

**Status:** Bounded investigation recorded; no route topology accepted.
## 2026-11-04 — Record the coupled A-variant/B-acceptance search negative result

**Context:** After the bounded single-net attempts (`_10023_` path 3 full-window graph and word773 path 13 graphs) exhausted, a materially different topology class (coupled removal of both `_10023_` path 3 and word773 path 13 with per-variant penalty escalation) was offered as a potentially clean pair repair under the exact192 ODB.

**Decision:** Run a bounded coupled search with fresh mapping byte-checked against the sealed map, remove both path shapes and their vias, re-route `_10023_` on a 6393×5583×4 grid with the word773 approach unaffected, then re-route word773 with all prior A corridors as foreign. Preserve all launch crashes as receipts/logs. Stop at the first terminal exhaust and do NOT re-derive beyond the 40-variant/2M-expansion budget. Record the variant-0 pair rejection (B pass exhausted at 61,227 unique expansions with the variant-0 A corridor present as foreign geometry) and the variant-1 A collapse (a single expanded node after the variant-0 corridor acts as a penalty on every adjacent edge) as `A_VARIANT_SEARCH_TERMINAL_FRONTIER_EXHAUSTED_IN_FINITE_MODEL_NOT_IMPOSSIBILITY_PROOF`. Neither finding is a physical impossibility result.

**Alternatives considered:** Running a third variant without penalty escalation, or with the terminal exemption removed, would have reproduced the sealed single-net result rather than a new topology. Accepting the variant-0 pair after the B pass had already rejected that corridor would have been dishonest, so the pair was not accepted. A smaller or different route box for word773 would be a different topology; it was not attempted here, so nothing is claimed about it.

**Consequences:** No candidate and no corridor accepted; `candidate_odb_or_gds_created` is false in every record; exact192 and the fallback remain unchanged. The crash receipts (`ROUTE-CRASH-LOG-01/02.txt`, `PROGRESS-CRASH-01/02.json`) document that the two earlier launch generations failed before reaching any terminal state, and that the corrected third launch stopped well short of its absolute 40-variant / 2M-expansion-per-pass budget with no fresh pair found. Phase 7 remains incomplete; no native DRC, KLayout, fanout, antenna, placement, power, LVS, timing, or precheck gates ran.
## 2026-11-05 — Record the _15078_/net566 coupled pair search negative result

**Context:** First bounded investigation of the never-selected exact192 component 16 (`_15078_` path 3 × `net566` path 72), ran on the never-tried joint-removal topology using the same coupled model inherited from the g10023/word773 session (including its terminal-gate exemption correction).

**Decision:** Remove both shorting Metal2 segments jointly; enumerate bounded A-variants with penalty escalation; accept a pair only when both passes return complete corridors. Record the variant-0 rejection (B pass exhausted at 185,099 with the A corridor present as foreign geometry) and the variant-1 single-expansion A collapse as `A_VARIANT_SEARCH_TERMINAL_FRONTIER_EXHAUSTED…`. Stop there; do not re-derive beyond the 40-variant / 2M-expansion budget. Not a physical impossibility result.

**Alternatives considered:** A single-net replacement of only `_15078_` path 3 or only `net566` path 72 (with the other net held fixed) is a different, still-untried topology for this group — nothing is claimed about it; a smaller or differently-centered map/route box likewise remains untried, so absence of a pair here is not absence of any repair. Moving to the next group after this bounded negative result is the standard rotation.

**Consequences:** No candidate and no corridor accepted; `candidate_odb_or_gds_created` false in every record; exact192 and the fallback unchanged; no native DRC, KLayout, fanout, antenna, placement, power, LVS, timing, or precheck gates ran because no complete pair was ever produced to screen. Phase 7 remains incomplete.

## 2026-11-06 — Record the _17024_/net1438 coupled pair search negative result

**Context:** First bounded investigation of exact192 component 18 (`_17024_` path 5 × `net1438` path 88), the next single-marker group in the standard rotation after components 10 and 16, run on the same joint-removal coupled topology inherited through the sealed 15078/566 worker.

**Decision:** Remove both shorting Metal2 segments jointly, enumerate bounded A-variants with penalty escalation, and accept a pair only when both passes return complete corridors. Variant 0's single A corridor survived pass A (598 expansions) but the downstream `net1438` pass exhausted the finite frontier at 1,202,942 expansions, so the pair was rejected; variant 1's A frontier collapsed to one expansion. Stop at that bounded result rather than widening the budget mid-session. Not a physical impossibility result.

**Alternatives considered:** A single-net replacement of only `_17024_` path 5 or only `net1438` path 88 with the other net held fixed is a different, still-untried topology for this group, and a smaller or differently centred map/route box likewise remains untried; nothing is claimed about either. Selecting a multi-marker group (indices 4, 8, 32, 35) instead would have changed scope rather than continuing the existing rotation, so those stay deferred and documented in `TARGET-GROUP-SELECTION.json`.

**Consequences:** No candidate and no corridor accepted; `candidate_odb_or_gds_created` false in every record; exact192 and the fallback unchanged; no native DRC, KLayout, fanout, antenna, placement, power, LVS, timing, or precheck gates ran because no complete pair was produced to screen. Phase 7 remains incomplete; the next single-marker rotation candidate is component 25 (`_20457_`/`net13878`).

## 2026-11-10 — Record the _20457_/net13878 coupled pair search negative result

**Context:** Fourth bounded coupled investigation in the standard single-marker rotation (component 25: `_20457_` path 1 × `net13878` path 4), again an orthogonal Metal2 crossing with both shorting spans single via-free segments.

**Decision:** Keep the joint-removal paired topology and the 2,000,000-expansion per-pass bound unchanged, so this group is comparable with components 10, 16 and 18. Variant 0's A corridor (547 expansions) was rejected when the `net13878` pass exhausted at 521,389 expansions; variant 1's A frontier collapsed to one expansion. Stop at that bounded result.

**Alternatives considered:** Single-net replacement of `_20457_` path 1 or `net13878` path 4 alone is untried for this group, as is a smaller or differently centred route box. Because all four groups now produce the identical one-A-then-B-exhaustion signature, changing the search model (single-net, or calibrated penalties) would test something the coupled model has not, whereas repeating the same topology on groups 45/47 would mostly re-measure the model. No claim of infeasibility is made for any option.

**Consequences:** No candidate and no corridor accepted; exact192 and the fallback unchanged; no native DRC, KLayout, fanout, antenna, placement, power, LVS, timing or precheck gates ran. Phase 7 remains incomplete. Remaining single-marker groups are 45 (`net1294`/`net1488`) and 47 (`net1336`/`net1487`), both Metal4 and therefore a different layer than this run.


Chronology note: this session's directory and container labels carry the `20261106` suffix inherited from the predecessor template; the artifacts were actually produced on 2026-11-10 and the entries are dated accordingly. Artifact names are left unchanged so the recorded launch commands match what really ran.

## 2026-11-10 — Treat component 45's coupled pair as non-representable, not as a negative

**Context:** Component 45 (`net1294`/`net1488`) is an orthogonal Metal4 crossing, but `net1294`'s shorting shape is a 40,500 nm trunk ending 12,500 dbu outside the 33 µm mapped window, while `net1488`'s is a 1,640 nm wire wholly inside it.

**Decision:** Do not run the joint-removal pair model here, and do not enlarge the diagnostic window. Record the pair as *not representable in the mapped basis* — a scope fact, not a search result — and instead run the complete in-window repair: single-net replacement of `net1488` path 90 with the trunk retained as foreign geometry. Two route boxes were tried (3.2 µm tall, then 4.3×32 µm covering the window height) under identical rules and the unchanged 2,000,000-expansion bound.

**Alternatives considered:** Enlarging the window to cover the full trunk was explicitly declined for this session because it changes the established 33 µm diagnostic convention and the basis would no longer be comparable with sealed sessions. Rerouting `net1294`'s trunk instead is the same non-representable case. A higher-layer crossing is impossible: this design's routing stack ends at Metal4.

**Consequences:** Both single-net attempts exhausted with no corridor (16,705 and 276,286 expansions), and the diagnosis identifies the mechanism — Metal3 is 99.8% occupied in the window and no Metal4 point sampled had a legal via, so no layer change can cross the retained trunk. No candidate, no corridor accepted, exact192 and the fallback unchanged, no acceptance gate ran, Phase 7 incomplete. This is the first group where the failure mode is *not* the coupled model's second-pass exhaustion, so the four earlier identical outcomes remain attributable to that topology rather than established as a general property of the design's shorts. Remaining single-marker group: 47 (`net1336`/`net1487`, Metal4).

## 2026-11-10 — Screen before searching, and correct receipts by superseding, not rewriting

**Context:** Component 45 ended in a bounded exhaustion whose stated mechanism turned out to rest on a vacuous probe (a via family that does not exist in this stack). Group 47 is the last untried single-marker group and the same topology class, with the trunk fully inside the window.

**Decision (process):** When a receipt's check is found to be unsound, append a dated correction and a superseding file; never edit the sealed receipt, its hashes, or the audit that references it. The audit stays byte-identical and the correction names exactly which field it supersedes. Also: any probe that assembles candidate names from a layer family must assert the assembled set is non-empty and each name exists — `all()` over an empty set must not read as a pass.

**Decision (scope):** For a duck-under repair, run the Metal3-passage screen before spending a corridor search. If no legal Metal3 component spans the trunk anywhere in the window, the search is predicted to exhaust; record the prediction and skip the container. The screen is only trusted because it is conservative in the safe direction: coarsening can only add connectivity, and index-based adjacency over-connects.

**Alternatives considered:** Launching the corridor search anyway for an observed (not predicted) exhaustion was rejected as spending a container to confirm a screen that is already conservative. Declaring group 47 closed was rejected because the joint pair model *is* representable here and the screen does not model it.

**Consequences:** The single-marker duck-under rotation has no untried groups left; group 47 remains open on the pair model only, and component 45 remains bounded-incomplete with a corrected mechanism. Exact192, the fallback GDS and the source ODB are unchanged; nothing was promoted; Phase 7 incomplete.

## 2026-11-10 — Record component 47 joint-pair bounded result

**Context:** Component 47 is the last representable untested scope under the established 33×33 µm window. Its earlier Metal3-passage screen applied only to a single-net duck-under and did not test joint removal. The exact map places both shorting shapes, endpoints, original vias and terminals inside the window.

**Decision:** Search the joint-removal pair once, replacing `net1336` path 81 first and then `net1487` path 57 with each A corridor materialized as foreign geometry. Keep the pinned exact192 ODB immutable, preserve every original via, terminal and unrelated route, and retain the existing 2,000,000-expansion per-pass and 40-variant bounds. The full-window pair basis passed its independent shape, containment, via-family, via-retention and terminal-retention checks.

**Result and boundary:** Variant 0's `net1336` corridor (556 expansions) did not produce a pair because the `net1487` pass exhausted its finite frontier at 180,984 expansions. Variant 1's `net1336` frontier exhausted after one expansion. Record `BOUNDED_COUPLED_INCOMPLETE_NO_MUTATION`, not impossibility. No ODB/GDS candidate or mutation resulted, so no native DRC, KLayout, spacing, area, fanout, antenna, placement, power, ODB→GDS or LVS acceptance gate ran. The worker did not retain the rejected A path geometry; no replay or container restart was made.

**Next decision recommended:** Revisit the 33×33 µm window convention before selecting another repair scope. Component 45's coupled removal could not fit that window; component 47's representable pair did not yield a bounded pair. A wider window would be a new search convention and needs a fresh target-history derivation and hash-bound session. This result does not establish physical impossibility, does not change the fixed 6×4 footprint or 20 ns clock, and does not close Phase 7.

## 2026-11-10 — Test component 45 joint removal in a 60 µm diagnostic window

**Context:** The component-45 pair was not representable in the 33×33 µm window because the net1294 trunk extended 12,500 dbu past its upper edge. A 60,000-dbu window was selected for a new, isolated diagnostic search and fully contains both removed spans. This changes only the search box, not the floorplan, footprint, clock, or source ODB.

**Decision and result:** Remove net1488 path 90 and net1294 path 88 together, retaining every other route, all special geometry, 103 original vias, and 14 terminals. The pair basis passed. In the pinned one-shot worker, net1488 variant 0 found an A corridor at 288 expansions, but net1294's finite frontier exhausted at 895,370 expansions; net1488 variant 1 then exhausted after one expansion. Record `BOUNDED_COUPLED_INCOMPLETE_NO_MUTATION`, not impossibility. The worker did not preserve the rejected A geometry, and the exited container was not replayed.

No candidate or mutation was made, no acceptance gate ran, and Phase 7 remains incomplete. **Next decision:** decide whether 60 µm becomes the working diagnostic-window convention for future bounded searches, or whether to move to another group. This exhaustion does not show that a wider model or physical route is impossible.
## 2026-11-10 — Search component 4's joint Metal2 removal in a 33 µm window

**Context:** Select exact192 component 4, the unselected two-marker group `_07217_` / `host_interface.program_loader.context_read[0].read_slice[2].reader.words[867]`. Map both full Metal2 paths inside the centered `[714505,317610,747505,350610]` window. Remove path 4 from each net in the coupled basis while retaining all unrelated geometry, 94 special shapes, 11 vias and 6 terminals. The preparation audit passes 12 checks.

**Search and result:** The first pinned run found an `_07217_` A corridor in 196 expansions, then the `words[867]` B pass reached its 2,000,000 cap at 2,000,001 states; it did not exhaust its frontier. A separate run kept the same basis and raised only that cap to 8,000,000. The B pass exhausted its finite frontier after 3,219,146 expansions; the next A variant exhausted after one. The extended worker persisted the rejected first A geometry. Both containers exited 0 without OOM or restart. Record `BOUNDED_COUPLED_INCOMPLETE_NO_MUTATION`; this finite graph result is not impossibility.

No complete pair, candidate ODB/GDS, source mutation or promotion resulted. Acceptance gates did not run, and Phase 7 remains incomplete. **Next decision:** revise the 33 µm search-window convention before the next target rotation. Component 45's joint removal did not fit that box; component 4's bounded exhaustion does not establish a physical routing limit. A wider search box requires a fresh hash-bound session.
## 2026-11-11 — Adopt containment-derived diagnostic windows (convention v2)

Replace the fixed 33,000-dbu search square with a rule recorded before mapping: window = union(legacy 33,000-dbu square centred on the marker union, both complete shorting path bboxes, every via enclosure on those paths) expanded by 3,000 dbu. The rule guarantees complete removals and their endpoints are inside, keeps the old square as a floor so no previously available corridor is lost, and requires an explicit inventory of off-window vias and terminals instead of assuming they are modeled. Rationale: component 45's joint removal fell outside the fixed box, while component 8's net447 spans 671 µm, so literal full-net containment is infeasible; even untouched groups 32 and 35 would need 92–110 µm windows.

Component 8 (`_09232_`/net447, Metal4) was mapped and prepared as a joint pair in the derived `[499380,258460,538380,299300]` window: 8,436 → 8,434 regular shapes, 244 special shapes and all 98 vias and 11 terminals retained; 13 preparation checks passed. One pinned search found an `_09232_` corridor after 193 expansions, then the net447 pass closed its entire finite frontier at 349,820 expansions; the next variant exhausted after one. Record `BOUNDED_COUPLED_INCOMPLETE_NO_MUTATION`. No candidate, no acceptance gate, no promotion, and Phase 7 remains incomplete. This finite-model result is not a physical impossibility proof, and the limit was not re-raised because the B pass genuinely exhausted rather than hitting a cap.
## 2026-11-11 — Cap-bridge is a distinct topology class, and it also exhausts

Record that whole-path removal was not the sole cause of the component-8 failures. Reopening component 8 with an unchanged pool, an untouched `_09232_` and only a 620-dbu net447 cap to bridge still exhausted net447's full finite frontier, at 31,168 expansions. The measured cause is local: the Metal4 channels flanking the shorting horizontal are 270 and 280 dbu against a 620-dbu requirement, the trunk column is otherwise open above and below, and Metal3 has no channel containing the trunk axis.

Consequences adopted here: (1) a single-net cap bridge is now a recorded topology class with its own basis, derivation and review, not an ad hoc variant; (2) component 8 is treated as locally unrepairable in the Manhattan model, while the untested L/T-shaped Metal3 area landing stays an explicit, named experiment rather than an assumed impossibility; (3) untouched groups remain 32 and 35 because this session reopened a sealed component and consumed no new group; (4) with 192 markers and one successful local repair to date, per-marker repair is not a credible path to submission — the next decision is whether to close fanout on the packaged fallback or re-route the failing region as a block. Phase 7 remains incomplete and nothing was promoted.

## 2026-11-11 — Component 8 is exhausted across three topology classes, and the sealed area guard was optimistic

Adopted: (1) exact union area replaces the sealed `pad_area + 200*dist` accounting for the 144,000-dbu2 Metal3 minimum in every future derivation, because the sealed formula overstates a 465-dbu stem by 24% and would have accepted a landing below the real minimum; (2) an L/T landing is now a screened class rather than an open question at component 8; (3) component 8 local repair is recorded as exhausted across whole-path joint removal, single-net straight-stub cap bridge, and single-net L/T cap bridge, each a bounded frontier exhaustion and not a physical-impossibility proof; (4) the remaining recorded escapes are a 45-degree jog, an off-grid via placement, or a block-level re-route — not another landing shape.

Why the L/T relaxation is empty here: no Via3 pad can legally land anywhere on the trunk column inside the cap box, so the area-support shape never becomes the binding constraint. The binding constraint is the 270-dbu and 280-dbu Metal4 channels flanking the untouched shorting horizontal, which no Metal3 shape can widen.

Consequences: per-marker local repair of exact192 has produced one success in 192 markers and now three bounded negatives on this marker; submission readiness is unchanged and Phase 7 stays incomplete.

## 2026-11-11 - cluster exact192 markers before attempting another repair

Decision: read the 192 native markers as families before any further per-marker repair attempt. Source is the preserved routed DEF rather than the 53 MB GDS, because DEF carries per-net attribution and the marker windows are quantized (101 of 192 are exactly 200x200), so marker size carries no mechanism information.

Reasons and consequences: (1) the marker count is not the defect count - 192 markers are 108 defects, so per-marker repair accounting has overstated the remaining work by 1.78x; (2) the binding layer is Metal3 for 166 of 192 markers and only 2 markers are bound by their own layer, so repair attempts that harvest free space on the marker layer are measuring the wrong layer, which matches the three bounded negatives at component 8; (3) 155 of 171 shorts are local touches of one 200x200 contact rather than area overlaps, so the family structure is one contact class repeated in three layers, not many mechanisms; (4) the 45-degree-jog escape recorded in the prior session does not exist in this DEF, so that branch should be dropped from the escape list rather than carried forward.

Corridor and grouping are heuristics, not rule checks or access proofs. Nothing here shows any family is repairable; the ranking only says where the room is.

## 2026-11-11 - stop per-marker repair; the constraint is track occupancy one layer up

Decision: treat per-marker repair of exact192 as exhausted as a strategy, on structural grounds rather than another failed attempt. The binding-layer attribution shows 258 pinning shapes on 199 nets with no shape clearing more than 3 of 108 defects, and 239 shapes pinning exactly one; 206 of 258 pins are long parallel neighbour wires, and 105 of 192 markers have a binding escape of exactly one Metal3 track channel (440 dbu = 2 x (420 - 200)).

Reasons: (1) a one-obstacle-per-defect structure predicts the observed 1 success in 192, so further per-marker attempts are expected to keep failing for a reason that is now measured rather than suspected; (2) the binding escape is a track-grid quantity, not a shape quantity, so a local edit that frees the marker layer changes nothing while both adjacent Metal3 tracks stay occupied; (3) the defects are confined to one 661 x 308 um band and collapse to 13 clusters at 20 um, so a re-route is spatially bounded even though it is not shape-bounded - which makes a block-level Metal3 re-route the only instrument whose unit of work matches the size of the obstacle.

Consequences: Phase 7 remains incomplete; no candidate, no gate, no promotion. If repair resumes, it should resume as a re-route of the affected band, and its acceptance measure should be how many of the 108 defect groups clear, not how many markers are retried. Corridor, pin and cluster figures remain heuristics over reconstructed DEF geometry, not rule-deck or router-legal results.

## 2026-11-11 - repair instrument fixed at band rip-up; escape formula corrected

Decision: if repair of exact192 resumes, it resumes as a rip-up and re-route of the affected band, sized at 195 nets (0.38% of the 51,679 routed nets) over 191 implicated tracks. Do not plan a targeted vacate of a few tracks or shapes: the track-level structure shows 191 units with a maximum of 5 of 108 defect groups each, and 190 of the 191 are needed to cover the list. That is the same one-obstacle-per-defect structure previously measured at shape level (258 shapes, max 3), so grouping by track changes the unit count but not the leverage.

Correction of record: the escape is `2*pitch - wall_width - marker_width`, not "220 dbu per side". Only 57 of the 102 Metal3 markers at 440 dbu are centred between their two walls; the other 45 are offset within their own track and split unevenly while summing to 440. The geometric support is stronger than before: 84.9% of pins sit exactly on a track centre, and 116 of 157 two-sided markers are bracketed by walls on tracks t-1 and t+1.

Consequences: no candidate, no gate, no promotion; Phase 7 remains incomplete. Any acceptance measure for a resumed repair should count how many of the 108 defect groups clear, and no claim should be made about reroute length or area from this data - it was not estimated.

## 2026-11-11 - escape clusters are track geometry, not rule minimums; Mn.e/Mn.f left open

Decision: treat the track reading of the binding wall as validated against the rule deck and stop describing the 440-dbu cluster as `220 per side`. The deck has no rule at 440 dbu; 101 of 102 Metal3 markers at 440 are predicted by `escape = 2*pitch - wall_width - marker_width`, and where the walls sit at 220 dbu they are 10 dbu above the Mn.b minimum (210), i.e. legal and immovable closer.

Reasons: exact-equality matching against every Mn./Vn. value gives 131 track-predicted escapes, 11 rule matches (Mn.b and Mn.j, the latter coinciding with track geometry for 290-wide markers) and 56 unexplained - so neither a pure rule story nor a pure track story, but a track story with a small rule-coincident tail.

Open item of record: Mn.e (0.24 um) and Mn.f (0.60 um) apply on sides where a shape is wider than 0.39 um or 10 um; 17 of 469 pinning rectangles clear the first threshold and two are 23 um wide, so the requirement there is 240 or 600 dbu rather than 210. Any repair legality claim must resolve this first, and this session did not.

Consequences: no candidate, no gate, no promotion; Phase 7 remains incomplete. Do not cite a "slack" figure for a marker whose pinning shape is wide until Mn.e/Mn.f are evaluated.

## 2026-11-11 - Mn.b governs all 469 pinned sides; Mn.e/Mn.f retraction

Decision: close the Mn.e/Mn.f open item. On this design neither augmented space rule fires at any pinned side, so the required same-layer space is Mn.b = 210 dbu everywhere and no "240 or 600 dbu" caveat attaches to the corridor analysis.

Reasons: the deck implements both rules with an isotropic opening at Mn_e_w/2 = 0.195 um (and 5.0 um for Mn.f), which keeps a shape only if both dimensions reach 390 dbu (10 um for Mn.f). Every pinning rectangle is 200 dbu thick, so max min-dim is 200 and nothing survives; a merged-layer opening probe independently returns zero area on Metal2/3/4. The earlier warning was produced by testing only the thickness normal to the pinned edge.

Supersedes: the prior entry's "17 of 469 pinning rectangles clear the first threshold ... requirement there is 240 or 600 dbu". That reading is retracted; it is recorded here rather than edited in place.

Consequences: the 220-dbu corridor with 10 dbu of Mn.b slack is confirmed as the real repair obstacle, and the repair must move nets off tracks rather than reclaim local spacing. Still no candidate, no gate, no promotion; Phase 7 incomplete. Next analysis item is the 56 escapes that neither the track formula nor a rule value explains.

## 2026-11-11 - adopt escape = n*pitch - (t_lo+t_hi)/2 - mw; retract the Mn.b/Mn.j rule-coincidence reading

Decision: replace the two-interval identity with the general one and treat the 210-dbu and 350-dbu escape clusters as grid arithmetic rather than rule minimums.

Reasons: with n allowed to vary and each wall's own thickness used, 176 of 192 markers satisfy the law exactly in whole dbu, with the wall track indices apart by n (33 at n=1, 131 at n=2, 12 at n=3). The 5 markers at 210 have 10-dbu-wide markers and the 6 at 350 have 290-dbu markers, so both groups land on `n*pitch - 200 - mw` and only coincide with Mn.b/Mn.j numerically. The 16 leftovers all have an off-grid wall.

Supersedes: the rule-deck session's "rule-only (Mn.b)" and "both (Mn.j)" attributions and its "56 unexplained". Recorded here rather than edited in place.

Consequences: the analysis phase is closed - every corridor is either grid-derived (176) or off-grid with a named wall (16). The repair must change n or leave the grid; local spacing tuning cannot help, because 220 dbu per side already sits 10 dbu above Mn.b. Still no candidate, no gate, no promotion; Phase 7 incomplete, and the next step is the band rip-up of 195 nets as a routed candidate, not more sizing analysis.

## 2026-11-11 - attribute the Mn.e/Mn.f falsification to r2, the merged probe to today

Decision: keep the credit split explicit. `drc-native192-mne-mnf-resolution-20261116-r2` (PARTIAL) falsified the 17-rectangle reading; `drc-native192-mne-mnf-20261111` (SEALED) supplied the merged-opening probe and the per-side predicate that close r2's open caveat within the sealed shape set.

Reasons: r2's own finding states that pin rectangles alone cannot settle the merged-GDS question, and it stopped there. Today's probe answers it for the 258 sealed shapes with zero opened area, which is evidence, not proof, for the full layout.

Consequences: cite r2 for the falsification and today's session for the merged probe. The residual limit - a wide feature elsewhere on a net outside the sealed shape set - remains open and is not to be described as closed. No candidate, no gate, no promotion; Phase 7 incomplete.

## 2026-11-26 - repair framing changes: crossings need re-routing, not spacing

Decision: stop citing corridor escape as the mechanism of the exact192 defects. The evidence is the marker kind itself (`Short`) plus 171/171 verified same-layer overlaps; the escape identity describes nearby Metal3 geometry and its fit does not make it causal.

Why: a same-layer crossing cannot be removed by moving parallel wires apart, so the earlier "change n or leave the grid" rule was answering a question about the wrong geometry. 32 of the 171 crossings are on Metal4, where no layer above exists in the routing stack, so a local hop is impossible for them regardless of space.

What follows: the band rip-up of the nets involved in the 171 crossings remains the instrument, now for a sound reason - a track-based detailed router cannot emit same-layer crossings, so re-routing those nets removes this defect family by construction. The 21 spacing markers are a separate, smaller family with a 200-dbu shortfall and should be treated as such rather than folded into the 192 count.

Bounds: the hop screen is conservative and model-dependent; it is evidence against local repair, not proof of impossibility. No candidate, no DRC, no container, no promotion; Phase 7 stays incomplete.

## Decision: the 192-marker route stays the reference; a from-scratch re-route is not an improvement at default effort

Measured, not assumed: full rip-up plus global route is cheap (6.1 s) but detailed routing at `droute_end_iter 5` ends at 15,226 internal violations and 4,072 PDK markers, versus 192 for the current candidate. We therefore do not replace the candidate with any re-routed DB, and we stop describing "rip up and re-route" as the repair path. The remaining honest paths are a much larger DRT iteration budget (each iteration ~20-40 min at 4 CPUs, convergence unproven) or a floorplan/pitch change. `set_nets_to_route` is recorded as non-functional here and must not be cited as a selective-routing capability in any future claim; there is no net-selective detailed router in the pinned image.

## 2026-11-27 - extended detailed-route iteration withdrawn as a closure path

Decision: stop counting "let the detailed router run longer" as a route to a DRC-clean GDS.
Measured on the production route (`drt-effort-envelope-20261127`): the tail decays ~1.6% per
iteration at 2.51 h per iteration, so single-digit violations are ~29.5 days of continuous 4-CPU
compute away, and the observed curve is non-monotone (iteration 17 rises from 3,838 to 9,239).
That is not a bounded search and no signoff can rest on it.

Consequence: the 192-marker candidate stays as the reference artifact. No re-route replaces it,
and no further routing-effort experiment is queued. The only remaining lever with headroom is
placement density: re-place the same cells in the same 6x4 die at a lower `PL_TARGET_DENSITY_PCT`
(currently 70) and re-run CTS, global route and detailed route. That preserves the fixed 6x4 /
20 ns design, changes no RTL, and costs hours of compute per attempt; it is not attempted in this
session and must be opened as its own sealed session if pursued.

## 2026-11-27 - density is the only open lever; cleanup authorised

The routing-effort options are closed by measurement (envelope entry above). Placement density is
the one variable never tested, so a single sealed session tests it: same RTL, same cells, same 6x4
die, same 20 ns clock, `PL_TARGET_DENSITY_PCT` 50 instead of 70. Any further density point is a new
session; this one is never edited in place.

The config is derived rather than copied because `src/config_merged.json` predates the installed
LibreLane config schema and is rejected verbatim (integer where a boolean is required). Both hashes
and the exact transformation are recorded in the session `INPUT.json`: integer-to-boolean conversion
and renamed `PDN_*`/`IO_PIN_*` variables only, plus explicit `DRT_OPT_ITERS = 64`. If that
transformation is ever disputed the run is void, because the transformation - not the router - would
be the suspect.

The user authorised deleting redundant repository output to recover space. Intermediate
per-iteration router snapshots and superseded archives are removable; tracked files, the PDK, the
reference candidate, and the `final/` directories of runs are not. Deletion is not a closure claim
and changes no DRC number.

---

## 2026-11-28 - Spend the host's idle cores on the running density-50 DRT

Decision: raised the live container's CPU quota from 4 to 11 (`docker update --cpus=11`),
memory unchanged at 12 GiB, rather than leaving 8 of 12 host cores idle and rather than
splitting the work into parallel branches.

Why: cgroup counters proved the run was throttled rather than slow - 34.5 h throttled
against 19.4 h used, 171,203 throttled periods of 177,952 - while `OPENROAD_THREADS` was
already 12. Parallel branches were rejected because detailed-routing iterations are strictly
sequential within a run, a second branch would have to be a different configuration (and
therefore a different experiment, not a duplicate of this one), and the host had only ~8 GiB
RAM available against a 3.5 GiB DRT working set, so a second full flow would contend for the
same memory the running one needs.

Why not a restart: the quota is a cgroup property, so it applies to the running process
without losing the 5 h of routing already completed, without replaying the pre-route stages,
and without reopening the sealed session. A restart to apply a new recipe would have cost
more wall clock than it saved.

Measured consequence: 1.80x faster iterations on the 40% checkpoint (12:48 vs 23:00) at
10.4 cores, with the clock dropping from ~3.66 GHz to ~1.80 GHz under all-core load. This
is a real but sub-linear gain and is not extrapolated beyond what was measured.

Cost accepted: this session now has two compute envelopes. Timings before 07:40Z are
4-core timings and are labelled as such; nothing is compared across the boundary without
saying so. The density-50 run also remains non-completion by construction - it will reach
iteration 64 with residual violations, as the density-70 envelope did at 870, so the widened
quota buys a shorter wait to a known-incomplete result, not closure.

---

## 2026-12-02 - Stop treating placement density as a lever on this die

Decision: close `PL_TARGET_DENSITY_PCT` as a tuning knob and stop spending runs on it, instead
of continuing to push for extra whitespace to give post-route diode repair room.

Why: the 45 run was proposed on the theory that five points more whitespace would let the
post-DRT repair loop absorb its diode insertions. The placer made the theory untestable - it
rejected 0.45 and 0.50 alike with `[GPL-0302] Target density ... too low for the available free
area` and clamped both to the same uniform 0.7300, because movable cell area over free core area
is ~0.73 on a die that Tiny Tapeout fixes at 6x4 tiles. The evidence is byte-identity, not a
trend: `39-openroad-globalrouting/tt_um_chimaera.odb` at sha16 `21836b35547d2863` and
`43-openroad-resizertimingpostgrt/tt_um_chimaera.odb` at `468bef268ba70700` are identical across
the two runs, and global routing matches to the via (364,842), the wirelength (3,504,520 um) and
the DRT iteration-0 partial counts.

Rejected alternative: continuing the 45 run to completion to "see". A duplicate cannot produce
new information about a hypothesis it never varied, and at 11 cores a DRT pass is days.

Consequence: congestion on this design is a property of the fixed die and the netlist, not of a
configuration field. The only remaining levers change what is placed (diode strategy) or how it
is routed (router settings), and both are now treated as the real search space.

## 2026-12-02 - Rank the two remaining artifacts by gate shape, and promote neither

Decision: keep both the frozen density-50 `drt-run-0` database and candidate `a69bb982` on the
record as live evidence, and promote neither to a candidate, instead of picking the one with the
smaller headline DRC number.

Why: they fail complementary gates, and the headline numbers are not comparable. `drt-run-0` has
4 route violations (all Metal2 shorts) and 3 LVS net differences - 34x closer on the connectivity
measure that reflects its shorts - but reports antenna 69 net / 73 pin. The candidate is antenna
0 / 0 but has 192 route violations and 102 LVS net differences. Bridging them by comparing PDK
marker counts would have been wrong twice over: the KLayout deck does not see shorts at all (the
candidate's 171 shorts collapse to 14 `M2.b` markers), and `drt-run-0`'s 4,130 `NW.b` markers are
already present at step 43 before routing because the database has zero fill and zero decap
cells, so they describe flow position, not a defect.

Rejected alternative: promoting the candidate because "16 versus 4,132" looked decisive. That
comparison is the exact error the control run refuted; re-streaming the candidate through the
session's own `write_def` and `stream_out.py` reproduced 16 markers, so the pipeline is faithful
and the 4,130 is real - it is just not a route property.

Consequence: `audit-physical-signoff.py` cannot run on either artifact (neither has
`final/metrics.json`), so Phase 7 stays open and the answer is a run that closes antenna before
routing, not a repair of a finished layout.

## 2026-12-03 - Close antenna before routing with heuristic insertion at 400 um, and accept
## the 84% density

Decision: take the in-flow heuristic diode path rather than any post-route repair, with
`RUN_HEURISTIC_DIODE_INSERTION: true`, `HEURISTIC_ANTENNA_THRESHOLD: 400`,
`DIODE_CELL: sg13cmos5l_antennanp/A`, `DRT_ANTENNA_REPAIR_ITERS: 8`, and padding left at 0.
Launch as `runs/diode-heuristic-20261203e`.

Why this path: post-DRT `repair_antennas -diode_only` was measured first and rejected on
evidence. It does reach antenna 0 / 0 with 79 diodes and adds no metal DRC or placement
illegality, but the repaired layout fails LVS top-level pin matching with +259 nets while
`drt-run-0` passes the same netgen pipeline, and its GDS loses ~4,400 routing polygons. A repair
that moves geometry it does not own is not a fix. Inserting before routing means the router never
sees a violation to repair, and step 43/2 confirmed 0 net / 0 pin with the routing untouched.

Why 400 um: thresholds were swept offline against the frozen pre-insertion database rather than
by launching runs, because a run costs days. 90 um gives 33,089 diodes and fails legalization
(DPL-0036 on 3,095 instances). 400 gives 4,373 diodes and legalizes inside the flow's default
500/100 window with a 77.5 um maximum displacement and +3% HPWL. 500/600/700 halve or quarter the
count but buy less coverage for a saving that the measured congestion cost did not justify:
iteration-0 violations at 30% were 12,775 baseline versus 14,179 with the diodes, +11% for +25%
instance count. 400 was the most coverage that kept verified legalization headroom.

Why padding 0 and displacement at default: 2 is the smallest padding value that does anything
(`cell_pad_value / 2` per side) and it made CTS legalization fail on 24 instances, then 3 with a
widened `PL_MAX_DISPLACEMENT_X/Y`, all at row ends. Padding that cannot be legalized is not a
safety margin, so it stays 0 and the displacement window stays 500/100 to keep the placement
perturbation at the value that was actually measured as passing.

Accepted risk, stated before the result: cell density is 84% of core (768,083 of 916,312 um2)
against 70% for the lineage that already ended with 4 Metal2 shorts. DRT may fail to converge or
leave DRC. That is not a reason to skip the run - the gate list cannot pass on any artifact that
exists - but if DRT fails, the cause is density and the honest next step is to report it as such
and ask before screening congestion levers, not to re-describe a repaired layout as a candidate.

### 2026-12-03 - Stop the diode-heuristic run and report the standing instead of waiting out DRT

Run `runs/diode-heuristic-20261203e` was stopped at 3h00m inside `drt-run-0` iteration 6, with
13,505 violations at the last completed iteration against 9,979 for the density-50 baseline at the
same point. The gap was shrinking in absolute terms (6,488 at iteration 0, 3,526 at iteration 5)
but holding near +35% in relative terms, which is a trajectory toward a worse floor rather than a
slow start. Waiting it out had no expected payoff that justified the days: the baseline never
converged either, ending `drt-run-0` at 500 violations after 48 iterations and spending 3d17h
across four DRT runs to arrive at 4 Metal2 shorts.

What the stop does and does not settle. It settles the antenna half of the question: heuristic
insertion at 400 um closes the gate before routing (170 net / 197 pin -> 0 net / 0 pin, 4,373
diodes, 56,182 cells legalized, no illegality). It does not settle routing: no ODB was written, so
no DRC, LVS, antenna or timing result exists for this layout, and the 84% cell density that was
declared as the accepted risk before launch remains the leading explanation for the worse floor.
The honest standing is that every Chimaera artifact fails a different gate - `drt0` fails antenna
with only 4 Metal2 shorts, `a69bb982` passes antenna with 171 shorts, run e closes antenna but has
no database - and no layout has passed Magic DRC, LVS and antenna together.

Not decided here, and not to be started without a fresh authorization: a different threshold (600
um gives 1,335 diodes, 700 gives 765), a different router or settings budget, or a floorplan
aspect-ratio change. Density itself is already closed as a lever in this image, since
`PL_TARGET_DENSITY_PCT` 45 and 50 clamp to a uniform 0.7300 and emit byte-identical ODBs.

### 2026-12-04 - Reopen the diode count at 1,335 instead of abandoning pre-routing insertion

Run e failed as an attempt, not as a mechanism. Two measurements from the baseline lineage decide
the next step. First, the stock flow closes the global-routing antenna gate with 298 diodes and 12
jumpers, so 4,373 was a 14.7x overshoot whose only measured effect was to push detailed routing
into a 35% relative deficit against the same baseline - and density is not the explanation, since
GPL-0302 clamps 0.5000 to uniform 0.7300 in every run of this design. Second, `repair_antennas`
inside DRT converges (69 -> 8 -> 1) but leaves nothing in the saved database: the frozen
`drt-run-0` ODB still reports 69 net / 73 pin and contains none of the 88 repair diodes. Post-route
antenna repair is therefore not a lever in this image, and the gate that drt0 fails can only be
closed before detailed routing.

So the count is the variable, and the only known post-route-clean point is the 845 diodes in
`candidate.odb`. Threshold 600 gives 1,335 diodes: 1.58x that point, 31% of run e, legalized with
0.3 um average displacement. That is the run now in flight
(`runs/diode-heuristic-20261204f`), with `DRT_ANTENNA_REPAIR_ITERS` left at the baseline 3 rather
than run e's 8, because that repair is churn that does not persist. If 1,335 leaves post-route
antenna violations the conclusion is that the two gates trade against each other in this flow
image and the search must move to the router or the floorplan, not to another threshold.

### 2026-12-04 - Diode count is the wrong variable; the antenna repair has no workable mode

Run f was stopped at iteration 59 of DRT pass 1 (226 violations, unchanged for three consecutive
iterations, the last of which cost 4h48m of wall clock) against the baseline's 16 at the same
iteration. The stopping reason is a measurement, not a budget: with 1,335 pre-placed diodes pass 1
plateaus roughly 210 violations above the 298-diode baseline and then stops moving.

The baseline's own four passes explain why every count failed. Pass 1 reaches 4 violations, the
antenna check then finds 69 net / 73 pin that detailed routing itself created, `repair_antennas`
inserts 79 diodes into a fully routed database, and the next pass starts at 13,667. The pass floors
then rise monotonically: 4, 311, 445, and >=500 when the run was abandoned. The repair is not
recovering, it is accumulating damage, and no amount of extra passes or pre-placed diodes changes
that, because the diodes are placed against the global-routing graph while detailed routing builds a
different graph on different layers.

Three measurements close the repair question for good. Jumper-only repair on the frozen `drt-run-0`
database inserts exactly zero jumpers and leaves 69/73. Diode-only repair clears the checker but
fails LVS against its own database with 259 extra extracted nets - it is disconnected metal, not a
fix. And the failing nets are almost entirely unprotected: 63 of the 69 carry no pre-placed diode at
all, which is the direct explanation for why thresholds 400 through 800 moved the fail count nowhere.

What remains is one rule on one layer. All 73 failing entries are cumulative Metal3 area ratio,
required 200, actual 200.7 to 449.6, median 1.26x - marginal failures that a layer hop would clear.
Taxing Metal3 capacity to force that hop was tested and rejected in 20 minutes instead of a four-day
run: the design converges in 4 extra global-routing iterations at baseline and had not converged
after 46 with Metal3's 30% capacity advantage removed. The only untested structural option left is
adding capacity above (RT_MAX_LAYER TopMetal1) rather than removing it below.

### 2026-12-04 - Layer rebalancing is too weak; the antenna gate is not reachable by configuration

Two probes closed the last configuration levers in under a minute of compute. First, restoring the
PDK default `GRT_LAYER_ADJUSTMENTS` (0,0,0,0,0) in place of the project's
`[0.3, 0.3, 0.0, 0.3, 0.3]` converges exactly as fast as baseline (4 extra global-routing
iterations, 26 s) and does move wire off Metal3 - but only 3.5% of Metal3 length on the failing nets,
median 2.5% per net, against the 21-26% those nets need. It is real, it is cheap, and it is an order
of magnitude short. Second, jumper-only repair returns zero jumpers with `-allow_congestion` as well,
so congestion avoidance was not what blocked it: standalone `repair_antennas` cannot insert a jumper
on a routed database at all.

So the antenna gate now has no configuration path left. Diodes cannot be connected after routing
(LVS shows disconnected metal), jumpers cannot be inserted at all, the repair margin is a proven
no-op, pre-routing insertion targets the global-routing net set and covers 6 of the 69 nets that
actually fail, density is clamped, taking capacity from Metal3 does not converge, and giving capacity
back to the other layers moves Metal3 by 3.5% where 26% is needed.

What is left is design-level and needs an explicit decision because it sits outside the permitted
change set: grow the gate area on the failing nets (the rule is metal area over gate area, so
upsizing the loads on those 63 nets is the one mechanism with the right order of magnitude), or
accept the post-route antenna gate as unmet and record it as such. Nothing here closes Phase 7.

### 2026-12-05 - TopMetal1 is closed on both axes; the run was stopped rather than finished

The TopMetal1 run was stopped inside detailed-routing pass 1 iteration 13, and the lever is closed.
It delivered what it promised on antenna - the step-04 repair loop reached 0 net / 0 pin with 26
diodes and 132 jumpers where the Metal4 baseline needed 298 diodes - and it is worse on the thing
that actually blocks closure. At every equal pass-1 iteration Metal3's new neighbour carries 1.5 to
2.4x the baseline's violations, and its per-iteration cost rises to 5-6 h of CPU and stays there
while baseline's falls to 41-48 min by the same point. That is not a marginal regression that more
iterations would recover; it is a run that would need hundreds of CPU-hours to reach a floor the
baseline already reached and then lost.

The stop was only justified once the layer cap on the jumper probes was removed as an explanation.
Both earlier jumper probes had set `set_routing_layers -signal Metal2-Metal4`, so a zero-jumper
result could have meant "no legal destination layer" rather than "impossible". Re-run with
TopMetal1 in the layer set, on the same frozen database, the repair still inserts nothing. So TM1
cannot pay for itself by enabling post-route repair either, and continuing it would have been days
of compute to answer a question already answered. Two cheap checks rode along: 0 of the 69 failing
nets are clock nets, so the clock-layer lever is dead; and the comparison had to be made on CPU time
because the logged elapsed values are wall clock and are inflated by host suspends.

Every configuration lever is now measured and closed. The failing rule is metal area over gate area,
and every repair mechanism that would change the numerator (diodes, jumpers, layer hop, capacity
rebalance) has been tested. The numerator is therefore fixed by placement and driver sizing, which
leaves the denominator: gate area on the 63 failing nets. Upsizing the driver on a net raises its
gate area directly and the failures are marginal - 70 of 73 under 2x, median 1.26x - so a one or two
step upsize on those drivers is the only remaining mechanism with the right magnitude that does not
touch RTL. It is proposed, not measured: it changes the netlist/sizing and needs a full flow to
evaluate, and it must be shown not to break timing or the PVT gates. Nothing here closes Phase 7 and
no signoff is claimed.

### 2026-12-05 - The gate area lever was measured the same day it was proposed, and it works

The previous entry proposed load upsizing as the one remaining mechanism and called it unmeasured.
It took one probe. On the frozen post-detailed-routing database, swapping the load pins of the 69
failing nets up one drive step (217 of 287 possible; 70 cells have no larger variant in this PDK)
drops the antenna gate from 69 net / 73 pin to 19 net / 19 pin, with no change to any wire. Two
thirds of the failures were never a routing-topology problem at all - they were nets whose driven
gate area was too small for the metal already routed, which is why every repair mechanism aimed at
the metal failed to move them.

This restores a closure path that the previous three entries had written off, and it is the only
result in this campaign with 70%+ authority against a requirement of 21-26%. It is not a candidate:
the swapped masters are wider and their pins moved, so the probe database overlaps and its routing
no longer connects; the 19 residual nets have no single-cell answer in this PDK; and the timing and
area cost of 217 larger loads is entirely unmeasured. What it changes is the shape of the next full
run: a sizing pass biased toward the antenna-critical nets, then the ordinary flow, then the PVT and
timing gates that were already the last thing standing. Nothing here closes Phase 7 and no signoff is
claimed.

### 2026-12-05 - The sizing fix is now in a stock flow, and the flow does not undo it

The probe was taken into the real flow rather than discussed. The post-CTS-resizer database was
upsized (217 `replace_cell` swaps), re-legalized, and injected at `OpenROAD.GlobalRouting` of a new
LibreLane run with the unchanged `density50.json`. Two things were previously unknown and are now
answered. The flow's resizer preserves the swaps: all 217 are still present at the detailed-routing
input. And the flow's own antenna repair now converges to 0 violations (240 diodes, 15 jumpers),
where the baseline run stopped at 3 and then failed detailed routing at 69 net / 73 pin.

What this does not answer is detailed routing itself, which is running: the gate that matters is
DRT's own antenna check on real wires, and the post-GRT count (169 net / 192 pin vs baseline 170 /
197) shows the GRT-stage violation set is dominated by estimated wire length, not by gate area, so
the GRT number is not evidence either way. The 19 residual nets that no single-cell upsizing in this
PDK can clear are still unresolved and are expected to require a topology change or a library cell
that does not exist. Timing, area, PVT, DRC, LVS and antenna signoff are all unrun on this database.
No candidate exists and Phase 7 remains incomplete.

## 2026-12-06 11:20 IST — Slow-corner timing is gated from an explicit STA, never from flow metrics

The flow's STA steps analyze only the first defined corner (`sta/corner.tcl` breaks after the first
entry of the corner dict), so the slow-corner fields in every step's metrics are step 12's pre-layout
numbers, not measurements. The -7.510824175195863 ns that has looked like a standing setup failure
since the first placed database is therefore not evidence of anything about the placed or routed
design. Measured directly on the post-GRT database, the slow corner is +4.022027 ns and met, with the
fast corner reproducing the flow's own 11.143327 ns exactly, so the two-corner script is calibrated
against the flow rather than trusted.

Decision: no timing gate is read from `final/metrics.json`'s per-corner fields, and slow-corner
signoff comes only from an explicit all-corner STA of the final database with the run's SDC and
propagated clock. This applies to `scripts/audit-physical-signoff.py`, which currently reads
`timing__{setup,hold}__ws/wns/tns/vio_count__corner:...` from those fields and would fail a clean
candidate on a stale -7.51 ns while being equally capable of passing on a stale value that hides a real
violation. The script is not modified in this session; the finding is recorded so that its verdict is
interpreted correctly and so that the fix is deliberate rather than incidental. Detailed routing of
`upsized-issue1` continues unaffected; nothing here is signoff.
## 2026-12-06 — Max-fanout closure is a clock-topology requirement, so the submission candidate is a rebuild

The submission gate's only red item is `design__max_fanout_violation__count`, and the governing limit is
8 pins per net — the PDK's library-level `default_max_fanout : 8` is tighter than the SDC's
`set_max_fanout 10`, and the checker takes the tighter value. Five thousand eight hundred twenty-seven
flip-flops on 392 clock leaves put that requirement out of reach of any sizing or antenna action: the
clock tree itself has to be rebuilt with at most eight sinks per leaf. That makes fanout closure an
implementation change, not an ECO on the packaged layout, and it means the packaged GDS cannot be
edited into compliance — it has to be replaced by a build that is fanout-clean by construction and then
signed off from scratch.

Decision: the submission candidate is a stock Classic flow on the unchanged density-50 production
configuration plus the two supported CTS knobs (`CTS_SINK_CLUSTERING_SIZE: 8`,
`CTS_DISTANCE_BETWEEN_BUFFERS: 100`) that a 2026-10-20 placement screen already showed gives zero
findings at three corners. It is staged at `OpenROAD.STAMidPNR-3` and gated on measured evidence —
post-GRT fanout from the actual database, a fresh antenna check, and three-corner timing — before any
detailed routing is committed. Antenna on this build is closed by gate-area upsizing, never by diodes,
because diode loads are what broke the earlier attempts by pushing 21 signal nets to fanout 9-15 after
the antenna step reported clean.

Consequences recorded so they are not rediscovered: the 217-cell upsizing run `upsized-issue1` is an
antenna experiment only and cannot produce a submittable artifact, whatever its detailed route does;
`submission/` stays untouched and remains the declared-evidence package for the previous build, not the
submission candidate; and the earlier 955-buffer hand-built split, while fanout-clean at placement, is
evidence rather than a deliverable because it is unrouted, unextracted and not reproducible from source.
Nothing is committed, pushed or submitted under this decision.
## 2026-12-06 — Fanout is closed in a stock flow, so no hand-built ECO is needed

Measured, not projected: the staged build with `CTS_SINK_CLUSTERING_SIZE: 8` and
`CTS_DISTANCE_BETWEEN_BUFFERS: 100` reports 21 max-fanout findings at the flat fast-corner report instead
of 414, and every one of the 21 is a signal net loaded by antenna diodes. Adding the supported
`{"+OpenROAD.RepairAntennas": "OpenROAD.RepairDesignPostGRT"}` substitution takes the measured database
to **0 max-fanout, 0 max-cap and 0 antenna findings** at 754,714 µm² and 0.836325 utilization, with hold
and register-to-register setup still positive at all three corners.

Decision: the submission candidate is that flow — two supported CTS settings plus one supported step
substitution, reproducible from `src/` — and not the 955-buffer hand-built split, not the trace-repair
ECO line, and not any diode-resize combination. Consequence: fanout closure no longer depends on
invented post-route edits, so every later question is answered by rerunning the flow rather than by
patching an unrouted checkpoint. The `upsized-issue1` antenna experiment is superseded and its result
must not be mixed into this candidate.

Carried forward and not waived: two estimated fast-corner max-slew violations appear in that flow's
metrics but do not reproduce in a fresh read-only check of the same ODB, so they are judged only from
real post-route extraction; and the per-corner metric fields remain unusable for gating, since the same
run writes fanout 1247 and slew 1176/1082 at slow and typical corners while its register-to-register
numbers are clean and only one flat `checks.rpt` exists.


Detailed routing was stalling on a netlist that no global router had seen, not on the design. Decision:
rerun `OpenROAD.GlobalRouting` on the post-antenna-repair state before detailed routing, and take
`fanout-cts8-5` (base density 50 plus the two CTS settings and the post-GRT design repair) as the
submission candidate. Stopping `fanout-cts8-3` and `fanout-cts8-4` is not a lost result - both are kept
on disk as evidence and both were launched from a state whose guides predated more than 67 antenna
diodes. Consequence: the anchor for anything downstream is `fanout-cts8-5`, whose pre-route checks read
fanout 0, slew 0, cap 0 and antenna 0; `fanout-cts8-4` is recorded as the negative control that shows the
base flow leaves 12 clock-buffer nets at 9 pins after antenna insertion. `upsized-issue1` is stopped; it
remains superseded and its 20 h of routing must not be mixed into this candidate.

### 2026-12-08 - Fanout is closed as unreachable by configuration; the package goes out with it recorded

`fanout-cts8-5` pass 2 was stopped at its 50th iteration with 988 violations, flat within one
violation for four iterations, against pass 1's 470 at the same index and its 336 floor at the cap.
Pass 2 was 2.1x behind the pass that had already failed, so continuing was a 13 h purchase of a
number, not of a closure. The run is stopped, its pass-1 database (`drt-run-0`, 68,913,822 B ODB
plus the 336-entry DRC report) is left on disk as evidence, and the negative result is recorded in
`flow.md` under 2026-12-08.

What that run settled is the mechanism, and it is not a tuning miss. The 428 fanout findings are not
a scattering of hot spots: every row is a generated clock leaf buffer (`clkbuf_leaf_*_clk`, master
`sg13cmos5l_buf_8`) driving 18 sinks against the Liberty default limit of 8. Meeting that limit needs
roughly 730 leaves in place of the packaged lineage's 392 over 5,827 sequential cells - about 340
more clock buffers and about twice the clock net count. The two netlists price it exactly: the
packaged database starts detailed routing at 471 violations and reaches 0 in seven iterations at
0.8255 utilisation; the clustering-8 netlist starts at 9,892 and needs more than 128 iterations to
floor at 336 at 0.8368 over the same core. And every lever that could have funded the difference is
already measured closed - Metal3 capacity tax, TopMetal1, density, post-route diode and jumper
antenna repair. Fanout at 8 and route DRC at 0 are not simultaneously reachable on this netlist at
this area by configuration. That is the finding; a fifth attempt at it would be the same experiment.

Decision: the package ships with the fanout finding recorded as a measured deviation rather than
treated as a blocker. Three grounds, in order of weight. First, the finding is a LibreLane checker
metric evaluated at the Liberty default limit, not a physical violation - the same database closes
route DRC at 0, antenna 0/0, Magic 0, KLayout 0, LVS 0 on all three extractions, and setup/hold/slew/
cap at 0 across all three corners with the slow corner at +0.7806 ns setup and +0.5980 ns hold.
Second, the acceptance path that actually gates a shuttle does not evaluate it: the packaged GDS was
run through the Tiny Tapeout precheck (`runs/cmos5l-residual-sizing-20261019/precheck-work`,
exit 0, magic DRC 0 errors across 33 checks, KLayout sg13cmos5l DRC, zero-area, top macro name,
forbidden layers including TopMetal1, prBoundary and pin check), and that precheck reads the GDS,
not a LibreLane metrics file. Third, the alternative on the table was a design-level change to the
clocked structure, which is outside the change set this project has been operating under.

Re-verified 2026-12-08 against the unchanged package: `scripts/verify-custom-gds.py` PASS (277
package hashes, fixed 6x4 / 20 ns, exact GDS bound to the passing recorded precheck),
`scripts/verify-submission-route.py` PASS (authorised custom-GDS route and package identity
consistent), `scripts/audit-physical-signoff.py runs/cmos5l-residual-sizing-20261019 --grid-probe
.local-cmos5l/grid-probe-residual-20261020-recorded.json` PASS (recorded physical gates). No file in
`submission/` was modified, so its hashes and its `fanout: APPLICABLE_UNRESOLVED` /
`hosted_workflow: NOT_RUN` status lines remain truthful as written.

What this decision does not do: it does not claim the hosted workflow passes, and it does not
establish shuttle acceptance. Both remain NOT_RUN and NOT_SUBMITTED, and submission is the user's
action. If the hosted workflow reports a max-fanout failure, this disposition is wrong and the
reopening evidence is already in hand - the finding is 428 clock-leaf rows at fanout 18 against
limit 8, and the only remaining repair is fewer clocked leaves in the design.

## 2026-12-10 - Correction: what the packaged 428 max-fanout rows actually are

**Correction, appended rather than edited.** An earlier entry in this file ends "the
finding is 428 clock-leaf rows at fanout 18 against limit 8". That sentence is wrong on
both counts, and the error is now measured rather than argued.

Re-counted from the packaged signoff reports,
`runs/cmos5l-residual-sizing-20261019/12-openroad-stapostpnr/nom_slow_1p08V_125C/checks.rpt`
(the count is identical at all three corners: 428 / 428 / 428):

- **388** of the rows are `clkbuf_leaf_*` clock leaves, and their fanout is **10-18, not
  18**: 24 rows at 18, 75 at 17, 147 at 16, 94 at 15, 34 at 14, 6 at 13, 1 at 12, 4 at 11,
  3 at 10.
- **40** of the rows are not clock leaves at all: 4 upper-level clock buffers
  (`clkbuf_{0,1,2,3}_0_clk`, fanout 16), 26 `fanout*` ECO buffers spanning 12 signal nets,
  10 `eco_load_*` load-split buffers, and 5 gate/flop outputs (`_/Y` x4, `_/Q` x1), all at
  fanout 9-12.

**Consequence.** The headline number 428 is unchanged and stays the open signoff
obligation; only its description was wrong. Two claims do not survive: that the residual
defect is entirely clock-leaf fanout, and that fanout 18 is the single shape of it. Any
repair that only reduces clock sinks per leaf therefore cannot close the finding by
construction - 40 rows sit on signal and upper-clock nets. Nothing else changes: no file
in `submission/` was touched, the package hashes are as recorded, and the
`fanout: APPLICABLE_UNRESOLVED` opinion in the package status stands as written.

**Correction to the correction (same day, appended).** The entry directly above states the
40 non-leaf rows as "26 `fanout*` ECO buffers ... 10 `eco_load_*` ... all at fanout 9-12".
The measured split is **20 `fanout*` buffers, 11 `eco_load_*` buffers, 4 upper clock
buffers, 5 gate/flop outputs**, and the fanout of the non-leaf rows is 9-12 for 36 of them
plus **16** for the 4 upper clock buffers. The leaf figures in the entry above (388 rows,
fanout 10-18, distribution 24/75/147/94/34/6/1/4/3) are correct and unchanged.

## D-2026-12-11-01 — the 8×4 slew residual is a slow-corner-only repair gap, not a routing defect

The repair screen left 27 slow-corner slew and 3–4 capacitance violations and
three rounds changed nothing. Two probes on the routed database (`runs/repair-probe2`,
`runs/eco-close*`) established why:

- `repair_design -slew_margin 0.5 -cap_margin 0.2` on the routed database finds
  32 slew, 44 fanout and 4 cap violations and fixes most of them: 466 violating
  report rows → 26. Fanout reaches zero. The resizer does see the slow corner;
  the earlier screen's failure was its own per-pin limit edits, not blindness.
- What survives is structural, not marginal. The twelve slew pins sit on eleven
  nets driven by `sg13cmos5l_nand3_1` (no stronger variant exists) or
  `sg13cmos5l_nand2_1`, loading 2–8 sinks plus antenna diodes. The resizer will
  not split a net on its own here, and sizes up only within a cell family.
- The capacitance violations are clock buffers: `fanout4862/X`,
  `fanout4816/X`, `fanout4833/X`, `fanout4856/X`, `fanout4731/X`, all
  `sg13cmos5l_buf_1` driving 2–10 sinks at 0.30–0.38 pF. LibreLane marks clock
  nets `dont_touch` for the resizer, so they are never touched.
- The library sets `default_max_capacitance : 0.3` for every cell, so sizing a
  buffer up does **not** raise its limit. A cap violation is only removed by
  taking load off the net. (This invalidates the first ECO attempt, which
  upsized `fanout4862` three times and watched the measured cap rise.)

Second finding, about method: iterating repairs against the extracted SPEF is
meaningless once cells are inserted. The SPEF segment capacitances still
describe the pre-ECO wires, so `_07535_` reported the same 2.7338 ns at its
driver after six splits — each round "re-found" the same violation and chained
another buffer. ECO decisions must be made from the baseline report, and judged
only after reroute + re-extraction. `runs/eco-close2` is the evidence for that
trap and is kept as a recorded negative.

Decision: one deterministic ECO pass (`checks/eco-close5.tcl`) on the repaired
database — upsize `nand2_1`→`nand2_2` where the family allows and no cap
violation is involved, otherwise insert one buffer at the driver/load midpoint
(`sg13cmos5l_buf_2` for slew, `sg13cmos5l_buf_4` for the clock cap nets) — then
reroute, re-extract, and judge only on signoff STA. 8 upsizes, 8 splits, layout
legalized, 750,057 µm². No timing number is claimed until RCX/STAPostPNR.

## D-2026-12-12-01 — the missing post-GRT design repair was the real 8×4 gap

`runs/g2-fanout8/resolved.json` records `RUN_POST_GRT_DESIGN_REPAIR = False`. The
8×4 build therefore never ran `repair_design` at global route, which is the step
that clears fanout and most slew. That, not the die size, is why the 8×4 build
arrived at detailed routing with 44 fanout and 287 slow-corner slew violations
while the 6×4 package had none.

Rebuilt tail (`runs/g4-repair`, from `OpenROAD.GlobalRouting`, with
`RUN_POST_GRT_DESIGN_REPAIR=true`, `GRT_DESIGN_REPAIR_MAX_SLEW_PCT=30`,
`GRT_DESIGN_REPAIR_MAX_CAP_PCT=20`):

| Check | Result |
|---|---|
| detailed-route DRC | 0 (449 → 0 over 44 iterations, 05:44:16) |
| Magic DRC / KLayout DRC | 0 / 0 |
| LVS | 0 errors, 0 unmatched |
| setup / hold violations | 0 / 0 at all three corners |
| max slew (fast/typ/slow) | 0 / 0 / **307** |
| max cap (fast/typ/slow) | 27 / 26 / **23** |
| max fanout | 47 (not gated by the flow) |
| antenna | 1 violating net |

So the repair at global route did not close the electrical checks: it judges slew
on global-route estimates, and detailed routing adds the detours that push nets
over. Of the 307 slow-corner slew violators, 278 are logic cells, 28 antenna
diodes and 1 clock buffer; of the cap violators, 7 are CTS clock buffers and 16
logic cells.

Also recorded: rerouting an already-routed database is invalid. `runs/g4-eco`
injected the ECO database into `OpenROAD.DetailedRouting` while the old detailed
wires were still present; iteration 0 reported 181,456 violations and rose to
182,161, against 39,252 for the clean run. Detailed routing must start from a
database with no wires.

Decision: repair against the extracted SPEF of a finished route while the
database is still wireless. `checks/eco-pre-route2.tcl` does that on
`g4-repair/06-openroad-resizertimingpostgrt` with `g4-repair/18-openroad-rcx`
parasitics: 1,464 violating rows → 12 after `repair_design -slew_margin 30
-cap_margin 20`, then one split → 8 rows (one pin). `checks/eco-pre-route3.tcl`
splits that pin's three input nets. The remaining numbers from those scripts are
not evidence: the SPEF still describes the pre-ECO wires, so they are only used
to choose what to change. `runs/g4-eco3` reroutes that database from global
routing and is the first run that can judge the result.

### Result of attempt 2 (`g4-eco3`) and the placement rule it breaks

`runs/g4-eco3` finished (Misc.ReportManufacturability 06:22). It is the first run
that can judge the repaired database:

| Check | Result |
|---|---|
| detailed-route DRC | 0 (03:28:58, 44 iterations) |
| Magic DRC / KLayout DRC | 0 / 0 |
| LVS | 0 errors |
| max slew (fast/typ/slow) | 0 / 0 / 0 |
| max cap (fast/typ/slow) | 1 / 0 / 0 |
| max fanout | 38 |
| setup violations, slow corner | **26**, WNS -1.9525 ns, TNS -29.758 ns |
| hold violations | 0 |

So the electrical repair worked — slew closed and cap fell from 27 to 1 — but it
cost 2.6 ns of setup on one path. That is not a submittable result.

Cause, from the DEF at `g4-eco3/06-openroad-resizertimingpostgrt`: the ECO
inserted `eco_in_buf_117526` and `eco_buf_117525` into the `_30834_ → _30837_ →
_40589_` path and both landed at (1716480, 703080) and (1718880, 703080), the top
right corner of the core. Their driver `_30834_` is at (1338720, 147420) and their
load `_30837_` at (1329600, 166320). The requested midpoint was (1334160, 156870).
`detailed_placement` placed the new instances at the first free legal sites it
found, not near the net. The slow corner then reports `_30834_/Y → eco_in_buf/A`
at 1.81 ns of wire delay and 2.05 ns of slew, where the unrouted net `_06367_`
was 0.34 ns and 0.24 ns slew. All 26 setup violators are endpoints of the single
startpoint `input_frontend.loaded_cell1_bank/_067_/Q`.

Rule for the next attempt: `insert_buffer -location` plus a global
`detailed_placement` does not keep a new cell near its net at 62 % utilization.
Set the instance origin explicitly and legalize it locally, then check the
distance from the new cell to its driver and load before spending a route. A
buffer placed hundreds of micrometres away turns a 0.3 ns net into a violation.

`g4-repair` stays the timing-clean artifact (setup +0.639 ns, hold 0, DRC/LVS 0)
and `g4-eco3` stays as the electrical-clean, timing-broken one. Neither is a
signoff. Recorded, not promoted.

### Attempt 3: place the ECO cells ourselves (`eco-pre-route4`, run `g4-eco4`)

The defect found in attempt 2 is not only in our insert_buffer call: it is in the
placer path itself. Measured on `g4-repair/06-openroad-resizertimingpostgrt`
before any change of ours, 75 pairs of instances already overlap, and the 14
buffers that the flow's own post-global-route `repair_design` added sit 39 µm to
270 µm from the cells they connect. So `-location` plus a global
`detailed_placement` is not a usable way to place a new cell at this utilization.

Decision: `checks/eco-pre-route4.tcl` does the same repair as attempt 2 and then
places every new instance itself. For each new instance it takes the mean origin
of the cells on its nets as the target, walks the rows nearest that target, and
takes the first site that is free with two sites of clearance on each side, using
the real bounding boxes of the design. It then re-audits overlaps over the whole
block and prints the pairs that involve a new instance. This is an exact legaliser
for the 15 new cells only, and it is cheap.

Measured result of that script: 366 baseline violating rows -> 3 after
`repair_design -slew_margin 30 -cap_margin 20` -> 1 net split (`_06370_`, the
700 µm net from `_30837_/Y`) -> 0 rows. All 15 new instances moved; worst travel
after placement 44 µm, and 0 new overlapping pairs (the block keeps the 35 base
overlaps it arrived with). The screen then runs global routing plus estimated
parasitics and reports no violating pin at any of the three corners. That screen
is what would have caught the corner placement in attempt 2, and it is now part
of the ECO script rather than a later surprise.

The reroute is launched with `RUN_POST_GRT_DESIGN_REPAIR=false`, because the
input database is already the output of that repair and running it again would
add cells with the same misplaced-placement defect.

## 2026-12-14 — the organiser's answer settles both open questions

Jane Street replied to the mail draft. Two statements matter and both are now
recorded in `submission/evidence/organizer-disposition.json`:

1. 32 tiles (8x4) may be submitted. Tiny Tapeout confirmed 8x4 as the maximum
   allocation for the March 2027 CMOS5L shuttle, and each winner receives a full
   8x4 slot.
2. Max-fanout rows do not block acceptance. Tiny Tapeout precheck does not
   enforce a fanout limit, and fanout rows counted against the Liberty default of
   8 are acceptable when slew, capacitance, setup, hold, DRC and LVS are clean.

Decisions taken on that basis:

- The 8x4 build `g4-eco4` is the submission, not the 6x4 build. Its 42 fanout
  rows are 42 SIGNAL nets at fanout 9-14 (`eco4-fanout-classify.log`); no clock
  net appears. Only 5 of the 42 exceed the SDC limit of 10.
- The fanout rows are RECORDED, not rounded to PASS. `MANIFEST.status.fanout` is
  `ACCEPTED_BY_ORGANIZER`, and `verify-custom-gds.py --require-ready` clears a
  non-zero count only when `evidence/organizer-disposition.json` exists, names
  its source, and carries exactly the per-corner counts the signoff measured. If
  the counts drift, the gate fails again.
- The hardcoded 6x4 die in the gate scripts was the real blocker to packaging
  8x4, not the design. `verify-custom-gds.py`, `audit-physical-signoff.py` and
  `verify-submission-route.py` now accept a declared tile allocation and check it
  against the pinned IHP tile table, so the die size is still verified and no
  longer assumes one value.
- Buffering the 42 nets is optional per the reply. It is deferred until after the
  package exists, so a failed ECO attempt cannot cost the submittable state.
- The old 6x4 package is retained on disk as
  `scoping/8x4/submission-6x4-retired/` and in git at `ee3a34f`.

Limits stated plainly: `hosted_workflow` and `submission_acceptance` are still
NOT_RUN and NOT_SUBMITTED. Nothing here is a hosted precheck result.

## 2026-12-14 — attempt 5 result, and the choice to try attempt 6

`g5-fanout-split` ended 20:52 after 7 h 32 m. All gating checks are clean: Magic
DRC clear, KLayout DRC clear, LVS clear, antenna 0 violating nets and 0 violating
pins, setup worst slack +0.384 ns, hold worst slack +0.105 ns, max slew 0 rows.

Two changes against `g4-eco4` (the package in `submission/`):

* max fanout rows fell from 42 per corner to 27 per corner (down 15).
* max cap rows rose from 0 to 1 per corner: `fanout4890/X`, 0.302497 pF against
  the 0.300000 pF Liberty limit, over by 0.0025 pF. `fanout4890` is a buffer that
  attempt 5 added, so the reroute created the row.

Jane Street's exemption covers max-fanout rows only. A cap row is not covered, so
`g5` is not acceptable as shipped and `submission/` stays at `g4-eco4`.

The user chose to make one more attempt (option 2 in the reply): split every
remaining fanout net, including `fanout4890`, and reroute again. Attempt 6
(`g6-fanout-split2`) starts from the `g5` signoff view and splits 27 nets with one
hand-placed buffer each. Cost is another 7-8 h, and the outcome may still not be
zero fanout rows, so the exemption stays needed either way. If `g6` shows any cap,
slew, setup, hold, DRC or LVS row, the shipped package stays `g4-eco4`.

## 2026-12-14 — gate that decides attempt 6, and the watcher that runs it

The user asked to make sure attempt 6 does not add problems. A rule that depends
on somebody reading five reports by eye can miss a regression, so the accept or
reject call is now a script: `scoping/8x4/checks/gate-run.py <run>`.

The gate fails the run on any of these, for any corner:

* max capacitance count above 0, or the flow's "No max cap violations found"
  line missing from `flow.log`;
* max slew count above 0, or that clear line missing;
* setup or hold worst slack that is zero or negative;
* setup or hold worst slack more than 25 ps worse than `g4-eco4` at the same
  corner (checked per corner, not just the worst);
* any max fanout row that the organizer record does not match exactly, or a
  fanout count higher than the `g4-eco4` count;
* any missing clear line for route DRC, Magic DRC, KLayout DRC or LVS, or a
  non-zero design violation, antenna or power grid count.

Checked against the two runs we have: `g4-eco4` passes, and `g5-fanout-split`
fails on the cap row, the missing cap clear line, the organizer record mismatch
(42 in the record, 27 in the run) and the 62 ps setup drop. So the gate is not a
rubber stamp.

`scoping/8x4/checks/wait-and-gate.sh` waits for the `chimaera-g6` container to
exit and then runs that gate, writing `scoping/8x4/runs/g6-gate.log` and
`g6-fanout-split2/gate-result.json`. It does not touch `submission/`. A pass is
necessary but not sufficient: the package, precheck, gate simulation and the
three verifier scripts still run before any swap.

Limit: the gate reads the run's own reports. It cannot see a mistake that the
flow itself makes in the same way twice, and it does not replace the hosted
precheck.

## 2026-12-15: ECO attempt 6 (`g6-fanout-split2`) rejected by the gate

Flow completed with no error. All clear lines present: route DRC, Magic DRC,
KLayout DRC, LVS, antenna, power grid, no setup, hold, slew or cap violations.
Max fanout fell to 17 per corner (g4-eco4: 42). Die area unchanged (1225260 um^2).

`gate-run.py g6-fanout-split2 g4-eco4` returns FAIL:
- setup slow corner 0.446292 -> 0.375319 ns (-71 ps), over the 25 ps limit.
- setup typ corner 7.802777 -> 7.751211 ns (-52 ps), over the 25 ps limit.
- fanout record mismatch (42 in organizer record, 17 in run). This one is in the
  safe direction: the run has fewer fanout nets than the accepted record.
- all hard rows pass: cap 0, slew 0, design violations 0, antenna 0, power grid 0.
- setup fast -7 ps, hold +18 / -0 / +9 ps, all inside the limit.

Decision: keep the shipped 8x4 package at g4-eco4. The setup loss matches the
risk noted before the run (2 buffers moved more than 44 um). No change to
`submission/` or `info.yaml`.

Limit: the gate decides from the run's reports and the one baseline run. It does
not judge whether the 71 ps loss matters for the competition; the agreed rule
rejects it, so it stays rejected. This was the last planned ECO; no further ECO
is started without a new decision from the user.

Record: `scoping/8x4/runs/g6-fanout-split2/gate-result.json`.


## 2026-12-15: user accepts g6 timing drop; gate rule changed

User reviewed the g6 numbers and accepted the setup drop because all setup and
hold slacks stay positive. New rule for this adoption only: a setup margin lower
than g4-eco4 is accepted when `gate-run.py` gets `--accept-setup-drop=<reason>`;
the reason is stored in `gate-result.json`. All other gates are unchanged. The
fanout record check now accepts a run count at or below the recorded count.

`gate-run.py g6-fanout-split2 g4-eco4 ... --accept-setup-drop=...` returns PASS:
- setup slow -71 ps (0.375319 ns), typ -52 ps (7.751211 ns), fast -7 ps
- hold +18 / -0 / +9 ps
- fanout 17 per corner, all signal nets (0 clock), covered by the record (42)
- accepted regressions recorded in `scoping/8x4/runs/g6-fanout-split2/gate-result.json`
- g4-eco4 still returns PASS with the same script.

Gate simulation on the g6 final netlist in `scoping/8x4/runs/gl-test-g6`:
TESTS=6 PASS=6 FAIL=0 SKIP=0. Fanout classification on the g6 ODB
(`scoping/8x4/runs/g6-fanout-classify.log`): 17 SIGNAL, 0 CLOCK, 0 POWER/GROUND,
2 rows above the SDC limit of 10. Exact-GDS precheck started in
`scoping/8x4/runs/g6-precheck` (first try with system Python 3.14 failed on a
missing package; reran with `.local-cmos5l/venv311/bin/python`).
`scoping/8x4/checks/finish-g6.sh` waits for the precheck, then builds the
package, verifies it, and swaps `submission/` only if every check passes; the
g4-eco4 package goes to `scoping/8x4/submission-g4-eco4-retired`.

## 2026-12-16 — g6-fanout-split2 shipped in submission/ (ECO attempt 6)

- User accepted g6 on 2026-12-15 despite the setup drop (fast 11.153438 ns, typ 7.751211 ns, slow 0.375319 ns; all positive; hold 0.109792 / 0.297869 / 0.620771 ns). Gate pass uses --accept-setup-drop; all hard gates unchanged.
- Precheck on the exact g6 GDS (sha256 e84e68b5a5cdfcdaea75087a650585cbe8a3edbde9c412c232bc22dd14235914) ran 21:44 to 00:09 IST and exited 0 (PROVENANCE.json in scoping/8x4/runs/g6-precheck).
- finish-g6.sh chain: candidate build OK, verify-custom-gds --require-ready PASS (249 hashes, 8x4/20 ns), audit-physical-signoff PASS (fanout 17 each corner), swap of submission/ done, re-verify PASS, verify-submission-route PASS. SWAP_DONE 2026-12-16T00:09:25+05:30.
- submission/ now holds g6: GDS sha256 e84e68b5a5cdfcdaea75087a650585cbe8a3edbde9c412c232bc22dd14235914, 249 files, manifest status.fanout ACCEPTED_BY_ORGANIZER, evidence/organizer-disposition.json counts 17 each corner.
- Old packages archived: scoping/8x4/submission-g4-eco4-retired (GDS d74d16310e5186ffd51c2233455402e23f747d718c12070252f668909a5e5642), scoping/8x4/submission-6x4-retired.
- The first finisher process died silently before the precheck ended; it was restarted detached at 23:51 IST and ran to completion. Reason for the first death is unknown. No partial action had happened.
- Still open: local commit (not done), hosted workflow run, portal submission (user account needed).

## 2026-12-17 — Why g6 still has 17 signal drivers above fanout eight

The user requested an optional 8×4, 20 ns physical ECO while keeping the locally
verified g6 package in place. The organiser's December 14 decision still applies.
The December 15 timing decision covers g6 alone.

Comparing the g5, ECO6, global-route, antenna, timing-resizer, three detailed-route
and final ODBs shows that all 27 splits retained their original loads across the
two branches. Neither branch of any of those splits exceeds eight. The 17 final
drivers are disjoint from that list. They started at eight inputs each except
`_50885_/Y`, which started at seven. Seven new antenna diode inputs on these nets
pushed five drivers over eight in step 04. Step 05 preserved the load sets. Another
18 diode inputs between drt-run-0 and drt-run-1 pushed 12 more over eight.
`fanout2220/X` and `fanout4827/X` each acquired four and reached 12. They are the
only ones above the SDC's ten. Liberty counts these inputs at its limit of eight.

For attempt 7, retain antenna protection and split just the 17 measured signal
nets. Count the buffer input on the parent, keep diodes with nearby functional
loads and choose legal sites in both axes. Avoid another design repair and leave
all checks enabled. A fresh full route can add diodes on unrelated nets, so the
target is zero across the whole extracted design. No setup exception or package
replacement is authorised for this attempt.

## 2026-12-17 — Attempt 7 splits the 17 measured g6 signal nets

`scoping/8x4/checks/eco-pre-route7.tcl` uses the g6 final ODB
`29b5de798a71e4c6bab3b39bcc941208d43adeba880e00cc2f10ca02dbbe06d3`
and its 20 ns SDC. The fixed cuts keep each diode with a nearby input and leave
at least one spare pin per branch. For each new `sg13cmos5l_buf_2` the search
compares free sites across rows by Manhattan distance, applies the row orientation
and checks the actual bounding box. This avoids the long horizontal detours
seen with the earlier first-row search. There is no extra design repair.

The pre-route pass reported 752,131 µm² design area and 62% utilisation. All
34 branches carry at most seven inputs, with the buffer counted on its parent.
All 17 cells placed within 17.241 µm of their target by Manhattan distance.
Zero overlaps and zero old signal or clock wires remained. The 51 initial
corner rows fell to zero before antenna repair. The empty estimate provides
no electrical result. The unmodified 8×4 configuration and g4-eco4 gate apply.

The resumed run `g7-fanout-split3` reached detailed routing. The step 06
report shows three other drivers over eight after step 04 diode insertion.
The design-wide zero target remains open until extraction and full checks.

## 2026-12-18 — Retain the incomplete g7 attempt at host power-off

The g7 worker exited 137 at 23:27:47 IST on December 17. Docker reported
`OOMKilled=false` and the preceding boot journal recorded system power-off
at 23:27:48. Detailed routing completed four iterations at 39,480, 26,707,
25,507 and 5,354 violations. It stopped during the next iteration with no
routed ODB, final metrics or gate verdict. These figures describe progress
only. No extracted area or timing result exists for the interrupted attempt.

The saved wireless input to step 07 matches step 06 output byte for byte.
Every one of the 51,335 regular nets was checked against the g6 terminal sets
plus the 17 splits. Only 19 antenna diode inputs were added. The three
newly overloaded nets already exist at this point. A fresh run must preserve
the original evidence, test the new loads and repeat all signoff checks.

## 2026-12-18 — Couple new signal splits to the antenna repair passes

**Context** — All 17 g6 drivers met the limit after the initial splits, but
the interrupted run already had three new findings from global antenna repair.

**Decision** — The user selected an isolated Classic run with hand placement
after each antenna repair, restricted to newly violating signal nets. Keep
all checks intact. A repeat without extra splits would carry three known
findings forward. A one-time split of those three could miss diodes inserted
later by detailed routing. Neither setup loss nor a package swap is approved.

`checks/run-antenna-eco.py` under `scoping/8x4/` extends the existing detailed
routing step. It checks the pinned Tcl SHA-256, keeps the 80-step sequence and
inserts `checks/eco-antenna-loads.tcl` before each ordinary detailed routing
pass. The ECO requires identical three-corner reports, internal signal nets,
diodes, legal sites, power connections and exact terminal partitions. It
refreshes guides around changes and requires zero reported fanout rows before
the router proceeds. All router passes, antenna tests and signoff checks remain.
The first two screens were unrouted or partly wired tests only. No area or
timing claim follows.

**Status** — Recovery method confirmed by the user. The launched run
`g7b-fanout-antenna` must qualify independently against g4-eco4.

## 2026-12-19 — g7b reaches zero fanout under extracted load

The isolated `g7b-fanout-antenna` run closed the Liberty limit of eight
at fast, typical and slow. The step 18 checks also give zero slew and
capacitance violations. All three setup and hold margins remain positive.
The route needed 16 additional splits after the 17 pre-route splits.
A comparison against the g6 DEF accounts for all new loads and preserves
the original signal endpoints when collapsing just the logged buffers.

The slow and typical setup losses against g4-eco4 exceed the 25 ps
threshold. The comparison against g6 is useful for weighing the trade,
but the gate still uses g4-eco4. An explicit decision on the g7b setup
losses is required before the gate can accept them. Keep g6 in place
through the outstanding physical checks and separate package decision.

## 2026-12-18 — User approval for the two g7b setup changes

**Context** — In session order this follows the 2026-12-19 step 18 entry.
The host clock showed 2026-12-18 22:39 IST on resumption while Docker
retained later timestamps. The run ID and the gate baseline are unchanged.
The die remains 1,225,260 µm² with 0.622967 utilisation. At 20 ns the
extracted setup and hold slacks in ns are +11.150736/+0.108370 fast,
+7.741781/+0.296468 typical and +0.354099/+0.624576 slow.

**Decision** — The user replied “Accept these g7b setup drops and continue
validation” for `g7b-fanout-antenna` only. The approval covers 92.193 ps
less slow setup and 60.997 ps less typical setup against g4-eco4 if all
other checks pass. Fast setup is down 9.422 ps and stays within the gate.
The slow setup change from the shipped g6 is −21.220 ps.

**Consequences** — Preserve the original gate result. Only the two named
regressions may use the exception. The original g6 remains the fallback.
A package swap requires a separate decision.

**Status** — User confirmed the timing trade. Other physical checks pending.

## 2026-12-18 — Physical signoff and gate results for g7b

**Context** — `scoping/8x4/runs/g7b-fanout-antenna` completed with 752,651 µm²
of standard cells on the 1,225,260 µm² die. Utilisation is 0.622967. Final
extracted setup/hold slacks in ns are +11.150736/+0.108370 fast,
+7.741781/+0.296468 typical and +0.354099/+0.624576 slow. Max fanout
at the Liberty limit of 8 fell from 17 to 0 at each corner. The SDC
is byte-identical to g6. No clock net or signal net exceeds 10.

**Decision** — The initial g4-eco4 comparison failed only for the 92 ps
slow and 61 ps typical setup reductions. The original result remains in
`runs/g7b-recovery/gate-first.json`. After the physical audit passed, the
same gate with the user's g7b-only approval passed. The accepted result is
in `gate-result.json` in the run and `runs/g7b-recovery/gate-approved.json`.
There was no other exception. No organiser disposition is needed to
clear the zero fanout count.

**Status** — Physical audit and six zero-delay gate tests passed. The
exact-GDS precheck is running. Keep g6 installed pending the precheck,
candidate verification and a separate user decision.

## 2026-12-19 — Qualify the zero-fanout g7b candidate

**Context** — The fresh Tiny Tapeout precheck exited 0 on the exact
`g7b-fanout-antenna` GDS. All nine XML checks passed. The already
approved gate result, six passing gate tests and physical audit refer to
the same run.

**Decision** — Built `scoping/8x4/submission-g7b-fanout-antenna-candidate`.
Report fanout as PASS with zero findings in all three corners. Keep the
organiser's written statement separate from these measured counts. The
package includes the final classifier, the approval in the gate receipt,
the Classic extension, its executed routing Tcl and the associated hashes.

**Consequences** — The verifier checked 278 payload hashes. The physical
audit passed again. The route check also passed against the candidate in
an isolated directory. The g6 fallback passed its own 249-hash check.
The package decision remains independent of the earlier setup approval.

**Status** — Verified candidate. Hosted workflow and portal submission
are outside this local validation.

## 2026-12-19 — Replace g6 with the verified g7b package

**Decision** — The user explicitly chose “Archive g6, install g7b and
reverify” after reviewing the candidate results. The 8×4 implementation
in `submission/` is now `g7b-fanout-antenna`. Preserve g6 in
`scoping/8x4/submission-g6-fanout-split2-retired/`. Both directories
were moved on the same filesystem without regenerating any payload.

**Consequences** — The installed design has zero max-fanout rows at the
Liberty limit of eight in all three corners. Worst extracted setup is
+0.354099 ns and worst hold is +0.108370 ns. The setup trade is documented
above and in `submission/evidence/gate-result.json`. The tile count, clock,
RTL and SDC are unchanged. The GDS SHA-256 is
`3d62948f0333127f6fd4181c2861421ef62a48ae3f3c03d089a4b8815d2266d0`.

**Status** — User confirmed. Installation and all three post-swap checks
passed. The retired g6 still passes its original readiness check. No
commit, push, hosted run or portal submission was performed.

## 2026-12-19 — Scope of the SPI firewall demonstration

**Context** — A review of the programmable examples checked whether a device
on the bus can observe the difference between the two command classes in
`examples/phase6/spi_firewall.chi`.

**Evidence** — The 0x03 read reaches the allowed state in the model. The
0x02, 0x20 and 0x9f commands reach the blocked state. Both branches release
MISO. The generated runtime RTL matched the expected drive value and enable
on all 21 cycles of each trace. Both signals stayed zero in all four cases.

**Consequence** — These tests demonstrate opcode classification. The internal
state alone cannot establish that the downstream device received an allowed
command or that it was protected from a blocked command. The separate SPI
identity rewrite test still demonstrates an observable 0x9f to 0xef response.

**Status** — Verification scope clarified. No design or package change.

## 2026-12-19 — Reconstruct the three 8×4 package milestones

**Context** — The owner authorized the submission branch, reversible cleanup and
post-freeze software work. The live public default at 37d8b0d already contains
eleven of the fifteen commits beyond the earlier cached ref.

**Decision** — Preserve the working GDS, RTL, metadata, generated configs and
all 280 package files. Use the saved g4 and g6 trees in an isolated index.
Author dates reflect the last surviving file timestamps in each logical group
(IST), except the documented g6 and g7b installation times. Committer dates
record this reconstruction. The original clocks crossed midnight out of order.
Retain the complete log suffix together at its last saved time.

**Alternatives considered** — Editing earlier history or interpolating missing
script versions would obscure provenance. The retired 6×4 files match HEAD
at the start of this session. A duplicate tree would add no evidence.

**Consequences** — Keep the action and support tool pins. The live ttihp27a
tag differs, so check its compatibility separately. No change to any physical
gate or organizer record. **Status** — Owner authorized.

## 2026-12-19 — Keep a recoverable physical history outside the working tree

**Context** — The first normal push was verified at `c93359ad7fb6a0ebe78f86ce3668a4a226a30aea`.
The working directory occupied about 70 GiB, largely old runs and 6×4 screens.

**Decision** — Keep g7b and its audit run, local tool environments, support
tools, active ECO scripts and all sealed files intact. Archive superseded
diagnostics, duplicate snapshots, generated products and 6×4 build paths.
The optional development container now uses the package support revision
and no longer pulls a moving branch into an existing tools checkout.

**Alternatives considered** — Moving virtual environments risks breaking
absolute paths. Rewriting the logs would destroy historical evidence.

**Consequences** — Older launchers require restored run state. Public
validation uses the frozen package. **Status** — Owner authorized.

## 2026-12-19 — Demonstrate new protocols and observable decisions at the package boundary

**Context** — The earlier loaded firewall selected branches without a downstream effect. A model and a runtime replay could agree while missing a loader, pin or timing error.

**Decision** — Register the draw in 6fe9f57. Use actual SPI configuration frames and independent pin decoders for a bounded TAP scan and a digital GRB pixel. Keep the classification example and add a separate one-byte command regenerator and a second end-of-frame marker context. Exercise UART framing, identity, reprogramming and faults. Expose the existing inclusive threshold byte for flip and delay while keeping the old default. Run the same pin experiments on the verified g7b netlist. Preserve gds.yaml and use a second run for the competition's ttihp27a release because both actions publish the same artifact name.

**Alternatives considered** — A transparent flash filter needs address/data handling and backpressure beyond the selected byte experiment. A new action in place of the pinned path would change the validation environment. The additional release run checks compatibility without disturbing that baseline.

**Consequences** — The challenge images fit the original compiler. A different seed now gives a direct external control. A complete byte requires its own select interval and a gap. Pin timing is checked at specific rates. The release precheck uses a different PDK revision from the signoff run. No physical change or new signoff claim.

**Status** — Implemented under the authorized post-freeze scope. Hosted results belong to their tested commits.

## 2026-12-19 — Publish the test boundary and bind downloaded files to a full Git revision

**Context** — A valid-looking commit marker does not say which revision produced an upload. Some early design goals, such as a serial trace dump, did not reach the wrapper. Pin traces can also be misread as physical measurements.

**Decision** — Add an explicit expected revision option to the route verifier. Keep the sealed package untouched. Document operation, coverage and caveats separately, including the reset programs, status timing, conditional scheduling, independent decoder logic, failure controls, AI assistance and the accepted physical trade. Draw the plots from raw samples and retain only compact results in Git. Mark design targets and historical checkpoints as such.

**Alternatives considered** — A rolling update to the sealed status or a new commit for each run would lose the link between evidence and tested revision. The owner instructions derive permalinks from the checkout. Run receipts stay outside the package.

**Consequences** — Reviewers can reproduce the loaded experiment and bind the exact GDS, LEF and full netlist to an Actions run. Internal timestamp, trace and violation ID have no host read command. The public checkout does not contain the large working databases required to rerun the entire physical flow.

**Status** — Implemented and checked locally. Final hosted evidence is keyed to the pushed revision.

## 2026-12-20 — Group compiler examples, tests and design history by purpose

**Context** — Finding a program or its test used to require knowing the development phase. The owner asked for a shorter repository root and both project logs under `agent-docs/`.

**Decision** — Keep `chimaera/` importable from the checkout and group its programs under `chimaera/examples/`. Keep the Tiny Tapeout harness in `test/` alongside the host, RTL, formal and pin tests. Store the two append-only logs and the 8×4 study in `agent-docs/`. Retain original paths inside historical records, archived ECO scripts and sealed evidence.

**Alternatives considered** — Moving the Python package deeper would add a setup step to the compiler examples. Moving the harness would break the gate action's entry point. Duplicate copies at old paths would leave two places to maintain each program.

**Consequences** — Scripts, CI and guides now use the new paths. The loaded report changes three source labels. Its measurements and the frozen g7b package are unchanged. The companion lab still uses its tagged checkout at `6f17d9f`.

**Status** — The owner authorized one branch push after local checks and background monitoring of the resulting workflows.

## 2026-12-20 — Name the Python package for its purpose

**Context** — The package repeated the repository name, which made the compiler hard to identify in the root listing.

**Decision** — Use `compiler/` for the Python package and its 17 examples. Invoke it from the checkout with `python3 -m compiler`. Update generated replay imports, test paths, ignore rules and guides together.

**Alternatives considered** — An alias would leave a second entry point to maintain. Renaming the host object format would break existing data without improving navigation.

**Consequences** — External Python callers should import from `compiler` and regenerate older randomized replay scripts. Loader bytes and the host object format stay compatible. Inventory commands in the challenge record apply to its original checkpoint.

**Status** — Implemented at the owner's request.

## 2026-12-20 — Invalidate failed builds and check autonomous paths

**Context** — The generated guard replay failed at cycle 10. A separate level loop fired 1,000 times while labelled bounded, and an impossible count of 16 left a prior 84-byte image.

**Decision** — Follow conditional, implicit and explicit level edges. Reject cycles in that graph and withhold proof on possible timer cycles. Stage all CLI output together and install the loader last. Require --hardware for a mandatory loader.

**Alternatives considered** — Rejecting all timer cycles would also reject useful counted waveforms. Host-only objects retain the lowering diagnostic.

**Consequences** — A pass requires an external edge in each cycle. A timer warning requires a separate application check. One writer per prefix is assumed.

**Status** — Implemented within the authorized g7b software work.

## 2026-12-20 — Budget a reload for every comparison

**Context** — An atomic source branch marked the guard observer free at cycle 10. One extra row also cost a single-context program a falling edge.

**Decision** — Keep ReferenceModel for source semantics. ChipReferenceModel executes the encoded physical rows, uses four and eight bit registers, and arbitrates after both fires. Record worst-case service per path.

**Alternatives considered** — Changing the random seed or counting only declared states would hide contention. A single scalar cannot describe application waits.

**Consequences** — Manifest gaps cover the immediate source successor. Program-specific timing still needs a peer. Mutation scheduling uses pre-edge values and last-write priority.

**Status** — Implemented within the authorized g7b software work.

## 2026-12-20 — Make the g7b upper pulse threshold explicit

**Context** — Widths 3, 4 and 5 produced clear, trip, trip at both levels for an advertised inclusive four.

**Decision** — Expose strict < N in hardware and keep <= N in the host model. Use < 5 for the four-clock ACK budget. Score release at rise plus N even if that sample is low.

**Alternatives considered** — Silently biasing an inclusive limit delays the decision and cannot encode 65,536. Gating the comparison on continued high needs an RTL change and new signoff.

**Consequences** — The legal range is 1 to 65,535. A short low gap also requires clearing the reported bit against the prior active state.

**Status** — Implemented within the authorized g7b software work.

## 2026-12-20 — Confirm the image before reconnecting peers

**Context** — A second COMMIT restored bootstrap high on UIO 1 and HALT did not release it. A 10 MHz master could also sample stale MISO.

**Decision** — Validate the compiler stream and every snapshot after BEGIN. Read validity with HALT before RESUME. Require clean running status before reconnecting peers. Use 1 MHz by default.

**Alternatives considered** — Retrying COMMIT is unsafe. SCLK frequency alone omits the low interval needed by synchronized MISO.

**Consequences** — The transport must provide independent isolation. A sticky monitor needs reset. The aligned pin harness now checks both external and post-edge samples.

**Status** — Implemented within the authorized g7b software work.

## 2026-12-20 — Observe both I²C wires and qualify UART starts

**Context** — The stuck clock survived 500 released samples. The loaded responder answered even after a one-clock start.

**Decision** — Remove the unreleased hold and retain a separate stuck-clock control. Check both lines before every rising system edge. Sample UART low after 25 clocks.

**Alternatives considered** — Keeping stretch would require a proven release. Qualifying later than the midpoint would trade away valid starts.

**Consequences** — The sensor accepts bounded writes only. Its delay predicate matches a data byte of 84 too. Midpoint qualification still accepts a 26-clock low followed by nominal data.

**Status** — Implemented within the authorized g7b software work.

## 2026-12-20 — Stop driving after a truncated identity read

**Context** — A truncated reply kept MISO active for all 500 observed idle clocks. Row actions also commit on timeout.

**Decision** — Separate the falling-edge wait from the bit action. Use a timeout into an explicit release and keep the dedicated-bus restriction.

**Alternatives considered** — Adding expiry directly to id0 would start driving on timeout without a clock. Depending on a host restart alone leaves the line driven.

**Consequences** — The checked launch moves from fall +2 to fall +3, with three clocks before sampling. Normal CS release stays at +2. Use six-clock halves and at least 40 idle.

**Status** — Implemented within the authorized g7b software work.

## 2026-12-20 — Expose the serial right shift

**Context** — Both context reload paths already latch a dynamic low bit. The compiler emitted only modes zero and one.

**Decision** — Add shift_out byte to pin, require a single sampled register and an exclusive push-pull action. Zero unreachable targets for the new serial images only.

**Alternatives considered** — Hand packing bypasses safety checks. Static response tables cannot cover 256 bytes within 32 rows.

**Consequences** — Existing encodings remain compatible. The live byte is shifted on firing after the output bit has been captured on reload.

**Status** — Implemented within the authorized g7b software work.

## 2026-12-20 — Observe the unmodified command while changing the response

**Context** — A clean bridge demonstrates live data. A test fixture also needs to reveal whether a deliberate fault was applied to a matching transaction.

**Decision** — Use a second sampler with an independent A5 comparison and a marker. Clear the high bit on an admitted draw in the serializer. Decode input and UART pins separately and check every sample.

**Alternatives considered** — The first eleven transactions altered every A5. Extending that same history without reseeding exposed both missed and admitted draws. One long gate process can be split at idle boundaries with identical prefixes.

**Consequences** — The marker indicates the original input, regardless of mutation. A partial transfer can merge with the next and a busy transmitter drops traffic.

**Status** — Implemented within the authorized g7b software work.

## 2026-12-20 — Bring the companion lab into the main pin suite

**Context** — The offline package uses the example paths and logs from 6f17d9f.

**Decision** — Port the keyboard and independent protocol decoders into the current compiler and pin runner. Keep all four timing seeds and require all nine transitions.

**Alternatives considered** — Reapplying the whole patch would duplicate historical logs and require a second test harness.

**Consequences** — The archived 573,132 paired samples include the original eight programs. Only 264,493 of these belong to the two additional tests.

**Status** — Implemented within the authorized g7b software work.

## 2026-12-20 — Bind decoded reports to raw simulation files

**Context** — Two equal summaries can hide different waveforms. The generated replay previously ran on only a few images.

**Decision** — Record input and output SHA-256 for each case. Rebuild every published image with --hardware and exercise both default and documented settings. Regenerate plots from the same traces.

**Alternatives considered** — The aligned bridge prefix is checked four times at gates but counted once in the common report. Exhaustive firmware sweeps have a separate RTL report.

**Consequences** — Each published waveform has a sample origin. The gate comparison checks raw equality as well as the decoder and recorded digests.

**Status** — Implemented within the authorized g7b software work.

## 2026-12-20 — Run the paired suites on independent CI workers

**Context** — Serial conversion, jitter and PS/2 take much longer at functional gates than in RTL. A partial matrix could silently miss a case.

**Decision** — Keep one complete RTL job and four paired jobs. Require host success without skips, fresh replay, sweep reports and all plots. Keep both pin streams and SPI logs.

**Alternatives considered** — A single long serial gate run would delay failure feedback.

**Consequences** — The new jobs require a hosted run on the approved candidate. Local actionlint checked the workflow.

**Status** — Implemented within the authorized g7b software work.

## 2026-12-20 — Check the current inputs before copying a frozen layout

**Context** — The package verifier checked 278 retained entries but could pass after an edit to live RTL. The old build commit was never recorded.

**Decision** — Check the exact manifest, RTL sets, digests, project fields, reviewed pins, src/config.json, views, resolved file and both publication workflows. Write a separate commit receipt at publication. Update only the live allocation comment and descriptive labels.

**Alternatives considered** — Claiming a build SHA from a later commit would misstate provenance. The actual loader ownership mux requires the loaded pin roles in the datasheet.

**Consequences** — Publication workflow updates require digest review. Archive and physical inputs stay unchanged. Source identity alone cannot establish equivalence.

**Status** — Implemented within the authorized g7b software work.

## 2026-12-20 — Close the malformed-option and waveform reporting gaps

**Context** — A malformed binding still left 84 bytes because CLI conversion ran ahead of invalidation. The text report could also suggest that every response occurs one full clock later.

**Decision** — Convert option values after output invalidation. Retain the v1 IR and waveform notation with explicit inclusive timing, source semantics and successor scope.

**Alternatives considered** — Discarding the existing +1cy spelling broke its public compatibility test. Qualifying it retains the original check and seed vectors.

**Consequences** — Callers should always require a successful command and give each concurrent build its own destination. Command syntax must identify source and prefix before compilation.

**Status** — Implemented within the authorized g7b software work.

## 2026-12-20 — Require complete hosted precheck receipts

**Context** — The pinned physical route produces nine checks. The shuttle route adds a tenth Verilog syntax check. The same SHA can appear on two runs.

**Decision** — Verify names, exact counts, XML status and Markdown agreement by route, plus the exact workflow URL when comparing uploads.

**Alternatives considered** — Trusting a green job alone would miss a skipped test or a receipt from the wrong upload.

**Consequences** — Future changes to the pinned check inventory require review.

**Status** — Implemented within the authorized g7b software work.

## 2026-12-20 — Align the programming contract, pinout and datasheet with g7b

**Context** — The specification mixed initial goals with guarantees. Frequency alone left MISO ambiguous, and bootstrap can reacquire pins after a malformed load.

**Decision** — Show timing in clocks and nanoseconds, a complete isolated recovery, mode 2 at row 4, auxiliary fields and limits on progress, monitor and bus claims. Preserve historical build and decision records.

**Alternatives considered** — A single frequency ceiling or a generic claim of load safety fails under characterized inputs.

**Consequences** — A real transport needs independent peer isolation. The status snapshot and CRC have limited coverage.

**Status** — Implemented within the authorized g7b software work.

## 2026-12-20 — Explain the scope and provenance of each result

**Context** — A total can include the archived base cases twice, or count repeated bridge configuration as new application traffic.

**Decision** — Separate aligned paired clocks, independent RTL sweeps, the host timing grid and physical analysis. Document the exact test matrix, legacy placeholder and null build revision.

**Alternatives considered** — The physical tools and published metadata alone cannot recover a source commit for the historical build.

**Consequences** — The archive remains immutable. A fresh checkout can recreate the listed evidence except the local run-state audit.

**Status** — Implemented within the authorized g7b software work.

## 2026-12-20 — Lead the entry with data-dependent behavior and its failure boundary

**Context** — The first judge-facing program used a fixed regeneration pattern. A changed data byte, observed independently while being modified, makes the post-layout programming capability directly testable.

**Decision** — Lead with the 14-row conversion, the 20-row experiment and the lost byte. Retain the seven-clock collision, the post-layout challenge, closure tradeoffs and AI disclosure. Tie the owner checklist to each hosted artifact.

**Alternatives considered** — Do not treat the companion base captures as new evidence or imply FPGA, pad, board or fabrication results.

**Consequences** — One command exercises all three serial cases. Hosted readiness still belongs to the exact revision after owner-authorized publication.

**Status** — Implemented within the authorized g7b software work.

## 2026-12-20 — Keep the minimum SCL contract active in the short replay

**Context** — The final review found that the historical address-only runtime demo dropped its contract for one-clock inputs. Top-level pin tests used the intact program. The external gate workflow also needed a local counterpart checking every bootstrap test by name.

**Decision** — Run the complete image on both the original short sequence and an exact four-clock boundary. In CI run the six fallback gate cases with the same minimal models and reject missing, failed or skipped XML cases.

**Alternatives considered** — A short high legitimately masks the ACK at sample 18. Treat it as a negative control and retain the legal sequence separately.

**Consequences** — No compiler, image, top-level stimulus, physical input or protocol expectation changed in this step. Fresh Yosys 0.63 synthesis reported 50,540 generic cells including submodules. This functional count has no physical area or timing interpretation. No new placement, routing or extraction.

**Status** — Implemented within the authorized g7b software work.

## 2026-12-23 | Separate current instructions from archived results

**Context** The test guide still counted ten benches and eight loaded cases. A reader following the receipt loop stopped on a cancelled legacy job before checking the shuttle.

**Decision** Check the branch shuttle for the selected SHA independently. Keep both older outcomes visible. Document the full netlist input, fresh versus recorded tests, descriptor retention on BEGIN and the extra status frame.

**Alternatives considered** Editing the archived README or swapping the stub into publication would break the link to the original evidence.

**Consequences** The software guides now distinguish 117 compiler words from 118 frames in the bridge capture. The host installer adds a further HALT for isolated readback. All sealed views remain intact.

**Status** Implemented under the approved presentation scope.

## 2026-12-23 | Use the two identical replies as the first experiment

**Context** The old one-minute page assumed a simulator and mixed the demo with release administration.

**Decision** Use the published viewer to compare transfers 2, 5 and 15. Keep the fresh command beside it. Put the official receipt procedure in verification and record the distinct stub and functional views in the physical guide.

**Alternatives considered** The C7 and 04 pair still explains dynamic output. The two 25 replies make the need for the other context visible immediately.

**Consequences** The pulse identifies the original input even on a missed draw. The datasheet now gives the marker behavior and the release procedure in two pages.

**Status** Implemented under the approved presentation scope.

## 2026-12-23 | Draw the film from checked samples and the routed layout

**Context** Two 25 replies have the same ten UART symbols. A label on TX alone cannot distinguish the injected fault.

**Decision** Decode the release files independently, show UIO 3 enable at CS +2 through +4, then expose three marked but unchanged A5s. Use the actual top-level GDS polygons for the physical view. Label the schematic and keep the two close-up time scales separate.

**Alternatives considered** A desktop recording would leave less space for the bit labels. Drawing directly from samples lets each annotation follow the capture at 1080p. Offline speech keeps private working files on the host.

**Consequences** The film source requires the v2 lab and unchanged GDS. The MP4, WAVs and model downloads stay outside Git. A change in any of the selected pin files or the GDS stops the render.

**Status** Implemented under the approved presentation scope.

## 2026-12-23 | Explain the route check's tile-table dependency

**Context** A clean clone can verify the 278 package files without support tools. Running the separate route check before the tt/ checkout caused a FileNotFoundError.

**Decision** Fail immediately when the IHP tile table is absent and point to the pinned setup in the verification guide.

**Alternatives considered** Inferring the table from the package would remove an external check of the die size.

**Consequences** A missing installation and incorrect geometry still fail independently. The official hosted result stays bound to the published commit.

**Status** Implemented under the approved presentation scope.

## 2026-12-23 | Distinguish the two A5 trials from the two 25 replies

**Context** The witness plot aligns two original A5s. The opening viewer exercise instead aligns two 25 replies with different inputs. The adjacent text could lead a reader to infer the wrong pair.

**Decision** Name both inputs above the plot and point to data bit 7. Give the shared 32-row limit and the private register sizes beside the diagram.

**Alternatives considered** Replacing the generated graphic would break agreement with the released plot set.

**Consequences** Readers can reach the short architecture explanation from the first figure and verify both comparisons against the original viewer.

**Status** Implemented under the approved presentation scope.
