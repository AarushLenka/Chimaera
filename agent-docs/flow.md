# Chimaera development flow

## 2026-09-22 — Repository and naming audit

Inspected the agent instructions, specification documents, Tiny Tapeout metadata,
RTL scaffold, and test harness. The repository is still at the Phase 0/1 setup
stage: basic RTL tools are present, but the full Tiny Tapeout toolchain and the
actual Chimaera implementation are not yet present. Renamed the project references
to Chimaera and aligned the template top-level module with that name. The next
session should verify the template simulation environment and then lock the spec.

## 2026-09-22 — Phase 2 UART slice started

The local template cocotb run could not start because cocotb is not installed;
Hausen clarified that the full toolchain is expected to run in GitHub CI. Work
therefore moved to the first hardware slice with local Icarus checks as a fast
fallback. The scaffold adder was replaced by a two-flop input synchronizer, one
descriptor-driven reaction cell, a shared shift/count execution engine, and a
UART RX/echo-TX program. Cocotb coverage now checks a normal `0xA5` frame and a
rejected false start, with a dependency-free Verilog smoke test for local use.
The first smoke run falsely reported a short stop bit because concurrent Verilog
tasks shared a non-reentrant loop counter; making the testbench tasks automatic
fixed the checker rather than changing the RTL. The resulting waveform passed
with RX `0xA5`, TX `0xA5`, 16 clocks per bit, and the short false-start pulse
rejected; Verilator lint and Yosys structural checks also passed. The next step is
GitHub CI. Phase 2 is not complete until the cocotb UART TX/RX tests pass there.
Hausen also established the repository policy that work must be split into
focused local commits without AI contributor attribution, and that the agent must
stop and announce when those commits are ready rather than pushing automatically.

## 2026-09-22 — Repair CI metadata and cocotb signal trigger

The first Phase 2 push reached all three workflows but failed in two independent
ways: the cocotb test indexed the packed `uio_out` handle directly, which the CI
simulator rejects, and `info.yaml` still had an empty author. The GDS lint-log
error was a downstream symptom of metadata validation stopping the build before
that artifact could be generated. The testbench now exposes TX as a scalar edge
trigger while the test still extracts the bit from the output bus, and the
metadata names the repository author.
The Python 3.11 CI-equivalent cocotb run then passed both tests, and the local
smoke simulation plus Verilator lint remained clean. The focused fix is ready
for review and push.

## 2026-09-22 — Add IHP functional models to gate-level test

The remote GDS hardening, viewer, and precheck completed successfully, but the
gate-level simulation stopped during Icarus elaboration because the IHP
`ihp_dff_r` and `ihp_mux2` primitives were missing from the simulator inputs.
The gate-level Makefile now explicitly includes the IHP functional standard-cell
model before the regular standard-cell model. The next check is a fresh GDS
workflow run; local RTL checks remain available, but the IHP PDK is only
installed in the CI runner.

The pinned CI PDK does not contain the assumed `_func.v` file. Inspection of its
Verilog sources showed that `sg13cmos5l_stdcell.v` instantiates `ihp_dff_r` and
`ihp_mux2`, while `sg13cmos5l_udp.v` defines them. The gate-level setup therefore
uses the UDP model followed by the standard-cell model, with parse-time checks
for both paths.

## 2026-09-22 — Phase 3 synthesis and hardening checkpoint

The Phase 2 UART slice was synthesized before any Phase 4 feature work. The local
Yosys run mapped the complete `tt_um_chimaera` hierarchy to 488 generic cells,
with 380 wires and 888 wire bits; this is a technology-independent directional
baseline, not an IHP area estimate. The dependency-free RTL smoke test still
passed with `RX=0xA5`, `TX=0xA5`, 16 clocks per bit, and the rejected short false
start.

The official Tiny Tapeout workflow for commit `6800e58` then completed the IHP
SG13C5L GDS hardening, viewer generation, precheck, and gate-level test
successfully at the configured 50 MHz / 20 ns target. The generated GDS and
reports are retained as workflow artifacts; the exact technology-mapped cell
table and numerical slack are not present in this checkout, so the generic count
is deliberately not presented as physical area. Phase 3's go/no-go result is
positive: the real-PDK hardening checkpoint passed, and the next session can add
the second reaction cell plus I2C/SPI while preserving this baseline.

## 2026-09-22 — Phase 4 two-cell I2C/SPI slice

Started Phase 4 after the Phase 3 hardening checkpoint. Cell 0 remains the
descriptor-driven UART context; cell 1 now shares the execution-engine module
and selects a temporary I2C or SPI descriptor program from `ui_in[1:0]`. The I2C
program accepts address `0x42`, ACKs one write byte, and records that byte. The
SPI mode-0 program captures one command and returns `0x3c`. I2C SDA/SCL outputs
are clamped to low-only, and an incomplete SPI transaction releases MISO when
CS returns high.

The dependency-free `smoke_phase4` simulation passed UART baseline behavior,
valid I2C ACK/data capture, wrong-address NACK, SPI response/capture, and SPI
CS abort. Verilator lint, Yosys structural checks, and Python syntax checks also
passed. The full generic Yosys hierarchy count is 1,747 cells, versus 488 for
the Phase 3 baseline; this is a directional generic comparison, not an IHP area
or timing result. The local cocotb command could not run because `cocotb-config`
is not installed, so the CI cocotb result remains outstanding. The temporary
bootstrap selector and fixed demo values need Hausen's confirmation before this
checkpoint is treated as a final Phase 4 decision.

## 2026-09-22 — Repair cocotb simulator-phase writes

The first CI run of the Phase 4 tests failed before exercising I2C or SPI: their
helpers ended in `ReadOnly`, then assigned the next bus value while the simulator
was still in that read-only phase. The repair imports `ReadWrite` and enters it
before reset, I2C, and SPI input assignments; output checks remain explicitly in
`ReadOnly`. Python syntax and the dependency-free Phase 4 smoke test pass after
the repair. A fresh CI run is still needed to verify both RTL and gate-level
jobs, since cocotb and the PDK are not installed locally.

The first repair exposed a second scheduling mistake: the helpers themselves
still returned in `ReadOnly`, so a caller's next `ReadWrite` was an illegal
backward transition. The final repair leaves helpers writable after their settle
clocks and places `ReadOnly` only before output assertions. Local syntax, smoke
simulation, and diff checks pass; CI must be rerun for the definitive RTL and GL
result.

## 2026-09-23 — Phase 4 closes in CI

Commit `7a0f415` completed the Phase 4 checkpoint. The clean Python 3.11/Icarus
cocotb run passed all six UART, I2C, and SPI tests, including wrong-address I2C
NACK and aborted-SPI release behavior. GitHub Actions also passed the test, docs,
precheck, IHP hardening, gate-level simulation, and viewer jobs. This supplies the
real-PDK evidence that was missing from the local 1,747-cell generic synthesis
comparison.

The next phase is the host-side DSL/compiler toolchain and reference model. The
current RTL exposes the descriptor fields needed for an initial compiler IR, but
the packed microcode encoding and SPI-like loader command format are intentionally
still undecided; they must be confirmed before compiler binaries and loader RTL
are built around them.

## 2026-09-23 — Phase 5 host toolchain starts

Phase 5 began on the software track without changing the verified Phase 4 RTL. A
dependency-free Python front end now tokenizes and parses protocol, mutation, and
contract blocks; resolves named pin roles and physical-time durations; rejects
invalid targets, conflicting output ownership, active-high open-drain drives,
unbounded internal states, and level-sensitive busy loops; and emits a deterministic
host object with a proof manifest, state diagram, and textual event/action timing
expectation. A cycle-step reference model executes the same checked IR.

Twelve initial unit tests passed, including negative electrical-safety and ownership
cases. The sample `pulse_ack` program asserted `uio[1]` at the fixed one-cycle
reaction point after the synchronized `uio[0]` rise and released it on the bounded four-cycle timeout;
its initial host object CRC was `b5843f37`. This starts but does not complete Phase
5. The host object is deliberately not chip-loadable until the packed
descriptor-memory and SPI-like loader ABI are confirmed; scheduler proof,
mutation/contract execution, generated randomized cocotb, and Hausen's own
hand-written DSL compile also remain.

Hausen confirmed the versioned-host-IR staging decision. The compiler checkpoint
then gained a CRC-validating object reader, a two-context model that merges only
disjoint output enables, and a generated fixed-seed randomized test. The first
standalone generated test failed because an absolute script path placed `/tmp`, not
the repository, on Python's import path; the generator now discovers a repository
package from its working directory. The corrected artifact replayed 256 randomized
cycles twice with seed `1906236818` and produced identical traces.

A five-state I2C DSL example also compiled and ran through the reference model. It
recognized wire byte `0x84`, drove only low for ACK on open-drain `uio[4]`, and
released SDA on the following falling SCL edge. Sixteen host-toolchain tests passed
after this addition.

The first loader-memory sizing experiment exposed the cost of the architecture's
128-descriptor starting point. A simulated 128-bit record memory passed eight-word
write/read, then generic Yosys synthesis measured 8,743 cells for 32 entries,
17,232 for 64, and 34,203 for 128. Because the original depth alone exceeds the
rough raw budget under standard-cell inference, a 32 × 128-bit fixed descriptor
ABI is now proposed for confirmation. Production RTL and chip-loadable packing
remain unchanged pending that decision.

## 2026-09-23 — The compiler stream reaches the loaded reaction cells

Hausen accepted the 32 × 128-bit direction and delegated the remaining area/timing
choices against the 24-tile budget. The compiler backend now freezes the exact
descriptor fields, lowers condition chains through helper states, emits an
MSB-first 32-bit loader stream, and marks protocol-only manifests chip-loadable.
The two-state `loader_pulse` example produces 21 frames (84 bytes) with descriptor
CRC `ca08`. Mutation and contract sources intentionally remain host-only for Phase
6 rather than pretending unsupported records can run on the chip.

The RTL now synchronizes the three configuration inputs, rejects partial and
out-of-order frames, writes the 32-entry memory in eight 16-bit words per state,
checks CRC, entry points, complete records, and every successor target, and keeps
execution halted until an explicit valid resume. A top-level serial test loads the
compiler's exact frame stream, observes the request action, and observes the
four-cycle timeout action. Open-drain values are clamped low in the final output
stage, including on the loaded path.

The first two-context arbitration assertion failed for a testbench reason: it
sampled `fire_1` after the firing edge, by which point that cell had correctly made
itself inactive while awaiting reload. Moving the match check before the edge made
the intended behavior visible. The final test proves both actions commit together,
the losing context becomes pending, and pending-first arbitration rearms it on the
following edge. This removes starvation while keeping one descriptor read port and
a two-inclusive-cycle worst-case rearm bound.

All 18 Python 3.11 toolchain tests pass. Standalone RTL tests pass for the loader,
serial sampler, combined host interface, loaded runtime, and full top-level stream;
the Phase 4 UART/I2C/SPI smoke regression also still passes. Full `-Wall` Verilator
lint is clean. Local Yosys synthesis reports 12,344 generic cells, with 9,214 in
the loader and 4,096 descriptor storage flip-flops. This is encouraging directional
evidence, not a physical-fit claim; IHP hardening remains the next hardware check.

The inherited metadata still requested `1x1`. The current official IHP tile table
supports `6x4`, so `info.yaml` now requests that 24-tile rectangle instead of
silently hardening against the template default.

A final model/RTL consistency audit caught that the two-context reference model
still rearmed both contexts immediately after a simultaneous fire. It now models
the same single pending reload as RTL. The audit also narrowed the scheduling
claim: pending-first arbitration proves a two-cycle bound and no starvation, but a
deferred cell cannot capture an event on its reload edge. Manifests now state the
minimum safe inter-event spacing as an explicit assumption, and adding DSL timing
requirements to discharge that assumption remains open.

Phase 5 is not yet complete under `IMPLEMENTATION.md`: Hausen still needs to write
and compile a small DSL program personally. Direct randomized-test replay against
RTL also remains a useful strengthening task, while mutations/contracts belong to
Phase 6.

## 2026-09-27 — Connect generated replay to the loaded RTL runtime

The next Phase 5 gap was addressed without changing the runtime ABI: generated
randomized tests now derive synchronized input, rising-edge, and falling-edge
traces, compare the reference model's two context outputs, and feed the same
trace into an Icarus simulation of `chimaera_program_runtime` with the packed
descriptors. A chip-loadable `loader_pulse` replay covers 256 deterministic
cycles; the existing contract-bearing `pulse_ack` artifact remains model-only
because contracts are intentionally deferred to Phase 6. The host suite and all
standalone Phase 5 RTL tests should remain the next verification gate. Hausen
still needs to write and compile a small DSL program personally before Phase 5's
documented completion criterion is met.

## 2026-09-27 — Restore the original test workflow’s Make default

The restored GitHub test workflow reported a failure in `Test Summary`, not in the
test command: `test/results.xml` was missing. The first target in `test/Makefile`
was the standalone `phase5` target, so an unqualified `make` ran the dependency-free
Verilog regressions and returned success without invoking cocotb. The Makefile now
sets `sim` as its explicit default goal; `make phase5` remains available for the
focused RTL regressions, while the unchanged workflow’s `make` produces the JUnit
results file expected by its summary and artifact steps.

## 2026-09-27 — Establish the local verification gate

The current checkout was verified without GitHub Actions: all 20 host-toolchain
tests passed, all five standalone Phase 5 Icarus benches passed, and the Phase 4
smoke bench reported UART baseline, I2C ACK/NACK, SPI response/abort, and two-cell
coverage. Verilator lint passed, and local Yosys synthesis completed with a
15,431-cell mapped hierarchy count; this remains a generic directional number.

The repository now has `scripts/local-verify.sh`, `config.local.json`, and
`scripts/local-harden.sh` so iteration can stay local until the final hosted gate.
The local machine has LibreLane itself but does not currently have the IHP SG13C5L
PDK or native OpenROAD/KLayout/Magic binaries, so the full local GDS run remains
blocked on those environment dependencies. Cocotb is also not installed in the
active Python environment; the script requires it explicitly when
`RUN_COCOTB=1` is requested instead of silently claiming that stage passed.

The GDS workflow is now manual-only. This keeps the full hosted IHP hardening,
precheck, gate-level simulation, and viewer chain available as a final independent
check without making every development push wait for it.

## 2026-09-28 — Return to push-based hosted verification

Hausen confirmed that the last push-triggered GDS workflow eventually completed
successfully after roughly four and a half hours. The project therefore returns
to push-based verification: the GDS workflow once again runs on every push, and
its hosted IHP hardening, precheck, gate-level simulation, and viewer results are
the authoritative gate for future commits. The local LibreLane entry point stays
available, but local hardening is no longer required for this work loop. Phase 5
still has one documented human gate—Hausen must personally write and compile a
small DSL program—before Phase 6 features should begin.

The successful baseline was run 18 (`36326526525`) on `ee9b64d`, before this
push-trigger restoration commit. Its `gds`, `gl_test`, `precheck`, and `viewer`
jobs all completed successfully. The GDS job took 2h19m55s, gate-level testing
took 44s, precheck took 2h12m23s, and viewer publication took 14s. This confirms
the hosted chain is viable, but it also explains why each push must carry a small,
focused change: the long wait is dominated by hosted GDS and precheck work.

## 2026-09-28 — Complete the human-written DSL gate

Hausen wrote and compiled `examples/phase5/hausen_pulse.chi`, a two-state
request/response protocol using explicit `uio[0]` and `uio[1]` bindings. The
compiler reported two states with program CRC32 `31d7d3a7`; the chip-loader
stream contained two descriptors with CRC16 `6886`. This closes the remaining
human-authored Phase 5 criterion. The generated `.chobj`, loader, manifest,
random-test, graph, and waveform files remain ignored build products. Phase 6
now starts at the unresolved mutation/fault-injection hardware ABI decision.

## 2026-09-28 — Implement the first Phase 6 fault slice

The descriptor ABI stayed at 32 fixed 128-bit records. The loader now accepts a
non-zero 16-bit fault seed and four separate 32-bit mutation records per
context. The compiler lowers a sampled-variable equality mutation into a
three-field record, the model applies the XOR after sampling, and the generic
RTL execution engine applies the same fault before successor-condition
evaluation. A targeted mutation trace matches the loaded runtime.

Verification passed locally: 24 dependency-free host tests, six standalone
Icarus benches including the new seed/mutation frame test, Verilator lint, and
Yosys elaboration/synthesis preparation. The generic Yosys result is directional
only; the hosted IHP workflow remains the physical gate after the eventual push.

## 2026-09-28 — Add bounded delayed-action mutation

The same four-record table now supports effect kind `2`: a one-to-255-cycle
delay of the predecoded output action. The reaction cell holds the action while
the normal state successor and descriptor reload continue, then commits the
action after the requested clocks. A targeted four-cycle model/RTL replay proves
the delayed output timing; the previous sampled-bit mutation behavior remains
covered.

The expanded local checks pass: 26 dependency-free host tests, six standalone
Icarus benches, and Verilator lint. No hosted push was made.

## 2026-09-28 — Implement remaining Phase 6 fault records and timing contracts

Phase 6 resumed with the five remaining requested fault forms: NACK/drop,
pin-low holds, duplicated actions, late release, and timing contracts. The
descriptor stayed at 128 bits. The compiler/backend now emits effect kinds
`3..7` through the existing four-record mutation table, with physical pin
selection in the low three bits for pin faults. A new `WRITE_CONTRACT` loader
opcode carries four compact timing records per context. The runtime monitor
evaluates stable-while, high-width minimum/maximum, event-within, and negative
conditions; it records a first violation ID/timestamp, increments a counter,
freezes a four-entry window, raises the loaded-path trigger on `uo_out[7]`, and
pulses output release for the violating cycle while execution continues.

The reference model and generated RTL replay were updated together. Focused
replays covered all five mutation effects; the contract-bearing pulse example
also replayed through RTL, and a deliberate high-width violation produced a
trigger, violation ID 0, count 1, and zero output-enable for that cycle. The
full local gate passed 29 host tests, all standalone Icarus benches, Phase 4
smoke simulation, Verilator lint, and top-level Yosys elaboration/synthesis.
Yosys reported 35,235 hierarchy cells including submodules, which is above the
rough 24,000-cell budget and is only directional generic evidence. Phase 6
feature behavior is covered in simulation, but the phase is not physically
closed: IHP place-and-route and the remaining transducer/demo evidence are next.

## 2026-09-28 — Tighten timing-contract failure boundaries

The follow-up host test covers a late event-within target, a second contract
failure, and sticky first-failure ID/timestamp behavior. The corrected local
gate remains green with 29 host tests, all standalone Icarus benches, Phase 4
smoke simulation, Verilator lint, and 35,235 directional generic hierarchy
cells. No hosted push was made.

## 2026-09-28 — Local physical-gate attempt

`scripts/local-harden.sh` was invoked and stopped before synthesis because
`PDK_ROOT` does not contain `ihp-sg13cmos5l`. Local cocotb is unavailable as
well. No workflow changes were made; hosted IHP hardening remains the next
physical checkpoint.

## 2026-09-28 — Add hosted synthesis diagnostics

The pinned IHP Liberty source was checked directly and contains
`sg13cmos5l_buf_4/X`; the local pre-synthesis Yosys check also reports zero
problems. A rough local technology-mapped reproduction still showed the ABC
driving-cell format warning, but its legacy output warnings also appeared on the
known Phase 5 baseline, so it was not sufficient evidence for an RTL rewrite.
Because the hosted job report is not readable in this environment, the GDS job
now always emits `pre_synth_chk.rpt` and `chk.rpt` warning lines as annotations.
The next step is to use those exact warnings for the smallest RTL or tool
configuration fix, then remove this diagnostic once the physical gate is green.

The first diagnostic run (21, commit `2b15deb`) confirmed that the two Yosys
errors occur in `06-yosys-synthesis/reports/pre_synth_chk.rpt`: one constant
`1'b0` driver conflict and one constant `1'b1` driver conflict. The final
`chk.rpt` reported zero problems, so the ABC driving-cell message is not the
cause of the checker failure. The annotations initially exposed only the
warning headers; the diagnostic now includes the following driver-detail lines
on the next run.

## 2026-09-28 — Fix hosted pre-synthesis driver conflicts

Run 22 annotations identified both conflicts as the shared `record_index`
integer in `src/chimaera_contract_monitor.v`: its combinational violation scan
and clocked update loops drove the same synthesized loop-counter register.
The loop indices are now separate. Local all-module Yosys reproduction no
longer reports either constant-driver conflict, and `make -C test phase5`
passes all standalone Icarus benches. Cocotb and the IHP PDK remain hosted
validation dependencies.

## 2026-10-02 — Hosted physical checkpoint passes

Hausen reported that the push containing the contract-monitor loop-counter fix
passed all GitHub Actions. The public run for commit `dca4ff7` confirms four GDS
workflow jobs succeeded: IHP GDS hardening, gate-level simulation, Tiny Tapeout
precheck, and viewer publication. The GDS job completed in 5h42m57s and the
precheck in 3h12m33s. Numerical area and timing margins were not included in the
checkout or public run summary, so this is recorded as a successful hosted
physical-flow checkpoint, not as a quantified area/slack result.

The next work remains Phase 6 completion: the current RTL/compiler evidence
covers endpoint programs, seeded fault records, and timing contracts, but does
not yet provide simulation evidence for the specified proxy, translation,
rewrite, and firewall transducer modes or the full five-demo script. The next
session should choose and implement one narrowly specified forwarding/rewrite
slice, with its configuration path and simulation evidence, before calling Phase
6 complete or moving to submission preparation.

## 2026-10-02 — First loaded transparent-proxy slice

After the hosted physical checkpoint, the next Phase 6 gap was narrowed to a
forwarding behavior that does not require a new configuration ABI. Added
`examples/phase6/wire_proxy.chi`, binding Port A `uio[0]` to Port B `uio[4]`.
The loaded program mirrors a synchronized rise and fall through two fixed
descriptor reactions. Its explicit trace is `00 -> 10 -> 10 -> 00 -> 00` for
`drive_value/drive_enable`, where `0x10` is Port B high and enabled, followed by
Port B low while remaining enabled.

The reference-model result and generated Icarus runtime replay match. The local
gate now reports 30 host tests, six standalone Phase 5 Icarus benches, Phase 4
smoke coverage, clean Verilator lint, and the same 35,235-cell directional
generic hierarchy. This is the first transducer evidence, not full Phase 6
closure: protocol-level proxying, translation, SPI identity rewrite, firewall
policy, and the complete five-demo simulation script remain to be built and
tested.

## 2026-10-02 — Five-demo Phase 6 simulation gate passes

Added loadable DSL examples for a basic UART/SPI endpoint pair, an I2C sensor
slice, SPI flash identity rewrite, SPI firewall policy, and one-bit clock-domain
translation. The sensor captures a second byte after address `0x84`; its two
seed-independent mutations hold SCL low for two cycles and delay the ACK action
by two cycles. The rewrite recognizes `0x9f` and emits the patched byte `0xef`,
while non-ID commands release MISO. The firewall classifies `0x03` as allowed
and releases MISO for writes/unknown commands.

`python3 scripts/phase6_demos.py` now runs five end-to-end scenarios: basic
UART/SPI/I2C compliance, I2C sensor impersonation, SPI identity rewrite,
same-seed fault replay, and the new wire protocol with translation/firewall
checks. Each scenario compiles through the host proof checks, runs the reference
model, and compares its synchronized trace with generated Icarus RTL replay.
The runner passed all five scenarios. `scripts/local-verify.sh` invokes it before
the standalone RTL benches, so the complete Phase 6 simulation gate is now part
of the normal local verification path.

This closes the Phase 6 simulation criterion. It does not claim silicon behavior,
physical area, or timing margin; the next step is a focused commit followed by
the hosted IHP GDS/gate-level/precheck/viewer workflow.

## 2026-10-03 — Current-commit physical-flow extraction and clean regression

The hosted IHP workflow for commit `8e278b014e82798a49bd886998278e25b77a265c`
completed successfully as run 24 (`36910900661`). Its GDS hardening, Tiny Tapeout
precheck, gate-level test, and viewer jobs all passed. The public viewer deployment
also exposes the current `tt_um_chimaera` OAS: the top-cell envelope is
`1289.28 × 710.64 µm`, or `916213.9392 µm²` (`0.916213939 mm²`), consistent with
the configured `6x4` / 24-tile submission rectangle. This is die-envelope and
tile-allocation evidence, not routed-cell utilization.

The public run metadata does not expose the numeric contents of the protected
`GDS_logs` artifact. Therefore routed area, utilization, WNS/TNS slack, and
standalone DRC/LVS results could not be extracted. The repository configuration
also has `RUN_KLAYOUT_DRC=0` and `RUN_KLAYOUT_XOR=0`; a green precheck is not being
represented as a DRC/LVS report. The 50 MHz / 20 ns target is configured and the
hosted build is green, but timing closure cannot be claimed without the actual
slack report.

The exact-commit local regression passed: 30 host tests, all five Phase 6 demos,
six standalone Icarus benches, the Phase 4 smoke simulation, Verilator lint, and
generic Yosys elaboration/synthesis (`35235` hierarchy cells, directional only).
The same SHA's hosted test run 23 also passed its cocotb-backed `Run tests` step
and JUnit summary. No RTL or P&R fix was made because the missing physical reports
do not identify a failing metric. The next session must obtain authenticated
access to `GDS_logs` (or equivalent numeric reports), then either freeze/package
the RTL if all limits are demonstrated or make one targeted physical fix and
rerun the hosted flow.

## 2026-10-03 — Extract final GDS reports and identify the physical blocker

The locally available `GDS_logs` tree contains the final LibreLane metrics for
the same RTL commit `8e278b014e82798a49bd886998278e25b77a265c` and hosted run 24
(`36910900661`). Final physical numbers are: die bbox `0.0 0.0 1289.28 710.64`
µm, die area `916214 µm²` (`0.916214 mm²`), core/instance area `902417 µm²`
(`0.902417 mm²`), standard-cell area `700603 µm²`, and instance utilization
`0.776363` (`77.6363%`). The die rectangle matches the declared `6x4` / 24-tile
allocation, so the tile-envelope gate passes.

The final 20 ns clock analysis passes hold (`WNS=0`, `TNS=0`) but fails setup at
the slow `nom_slow_1p08V_125C` corner: setup WNS `-7.9532009896 ns`, setup TNS
`-1122.8959556 ns`, and 255 setup violations. Fast and typical setup WNS/TNS
are zero in the final metrics, but the slow-corner failure governs the 50 MHz
gate. Magic DRC reports `0` errors and the final metrics report route DRC `0`;
netgen reports `Final result: Circuits match uniquely` and the LVS mismatch
counters are all zero. However, the manufacturability report fails antenna
checking with `3` pin violations and `3` net violations, so signoff is not yet
clean despite DRC/LVS passing.

The same-SHA clean local regression and hosted cocotb regression were already
verified before this report extraction. Because the physical timing and antenna
gates fail, RTL remains unfrozen and no submission package is declared ready.
The flow emitted `GPL-0302` (`Target density 0.6000 is too low for the available
free area`), so the next hosted attempt uses the targeted P&R-only change
`PL_TARGET_DENSITY_PCT: 60 -> 70` in both hosted and local configurations. The
20 ns clock target and RTL are unchanged; the next run must re-check timing,
antenna, DRC/LVS, utilization, and the 24-tile envelope.

## 2026-10-03 — Clean regression after targeted P&R adjustment

Commit `8cab614e857874c35bad333fccd39b23a0effe52` changes only the hosted/local
placement target density from 60 to 70 plus the evidence logs. The clean local
regression passed at this commit: 30 host tests, all five Phase 6 demos, six
standalone RTL benches, Phase 4 smoke simulation, Verilator lint, and generic
Yosys elaboration. No RTL source changed. The hosted GDS/precheck/gate-level
flow still needs to be rerun from this commit before any physical conclusion is
updated.

## 2026-10-04 — Latest hosted GDS reports after density adjustment

The retained `GDS_logs_latest` artifact is for commit
`c1e860c1498d267341c8efe7e9fb16e985b06941` and hosted workflow
`37123217138`. The 20 ns clock and `PL_TARGET_DENSITY_PCT=70` are present in
the resolved flow configuration. The final physical metrics are: die bbox
`0.0 0.0 1289.28 710.64` µm, die area `916214` µm² (`0.916214` mm²),
core/instance area `902417` µm² (`0.902417` mm²), standard-cell area
`699614` µm², and instance utilization `0.775267` (`77.5267%`). The die
envelope remains the configured `6x4` / 24-tile allocation, so the tile-fit
gate passes.

At the slow `nom_slow_1p08V_125C` corner, setup WNS is `-5.1042833627` ns,
setup TNS is `-446.3203550849` ns, and there are `252` setup violations.
Hold WNS/TNS are zero; fast and typical setup WNS/TNS are zero. Relative to
the prior density-60 run, setup WNS improved by `2.8489176269` ns and setup
TNS improved by `676.5756005` ns, but the worst-corner setup requirement is
still not met for 50 MHz / 20 ns.

The manufacturability report now passes antenna, LVS, and DRC. The antenna
reports contain zero net and pin violations, Magic DRC reports zero errors,
route DRC is zero in final metrics, and netgen reports `Final result: Circuits
match uniquely` with zero LVS mismatches. The hosted workflows and the clean
same-commit regression are green, but physical timing is still open; RTL is
not frozen and no submission package is ready.

## 2026-10-04 — Replace the input broadcast with preserved consumer banks

The extracted timing diagnosis identified the remaining setup blocker as a
fanout topology rather than a hold-repair margin: `sync_value[3]` reaches the
loaded runtime action path at `25.926 ns` against a `20.641 ns` requirement.
The placement-only hold-margin experiment was therefore restored to
`PL_RESIZER_HOLD_SLACK_MARGIN=0.10`, and the RTL input frontend was changed to
feed three independent consumer banks. Loaded runtime, legacy reaction cells,
and the execution engine each receive a complete two-flop synchronizer plus
bank-local edge history, preserving the previous synchronized-event latency.

The first implementation duplicated registers in one module, but the initial
Yosys netlist check caught equivalent-register merging back into one broadcast.
That was corrected with explicit `chimaera_input_bank` instances and preserved
hierarchy attributes. An explicit flattened Yosys run then retained the three
instances `input_frontend.legacy_bank`, `input_frontend.loaded_bank`, and
`input_frontend.execution_bank`. The focused bank-latency test and full local
verification passed: 30 host tests, five Phase 6 demos, standalone RTL benches,
Phase 4 smoke, Verilator lint, and generic synthesis (`35347` hierarchy cells).

This is a new RTL checkpoint, not physical closure. The retained GDS reports are
from the prior commit, so the new fanout fix still needs a hosted GDS/precheck/
gate-level rerun and exact-commit timing, area, utilization, DRC/LVS, antenna,
and tile-fit extraction.

## 2026-10-05 — Trace the remaining setup failure to the descriptor-rearm path

The retained report from `4343ee9` and workflow `37219827449` establishes the
result of the three input-bank change: slow-corner WNS improves to
`-3.6422794700 ns`, TNS to `-248.1556363971 ns`, with 249 setup violations.
Standard-cell area is `705103 µm²`, utilization is `78.1349%`, and the 24-tile
die still fits. Hold, antenna, route/Magic DRC, and LVS remain clean, although
345 slow-corner slew violations and 409 fanout violations remain.

Tracing the final worst path clarified that `reaction_cell_1.action_value[3]`
is an active-descriptor register, not the output-drive register. The path runs
from loaded-bank edge history through event matching, shared rearm selection,
and the 32-entry asynchronous descriptor read. Its 15 fanout-buffer output
arcs account for `9.608169 ns` of the `24.359962 ns` arrival time. The
post-CTS repair log loads all three corners; typical-only intermediate reports
must not be mistaken for typical-only optimization.

The flow then explicitly skips post-global-route timing repair because
`RUN_POST_GRT_RESIZER_TIMING` is false. The next correction enables that one
step, allowing setup/hold repair using routed parasitic estimates. RTL,
density 70, the 20 ns period, and the existing hold margins remain unchanged.
This replaces the proposed density-65 experiment with a change directed at a
confirmed missing flow stage. The local gate passed 30 host tests, all five
Phase 6 demos, seven standalone RTL benches, Phase 4 smoke, Verilator lint,
and generic Yosys synthesis (35,347 hierarchy cells). Configuration and
source-diff checks confirm that the routed-repair switch is the sole
flow-parameter change and RTL matches `4343ee9`. A new exact-commit physical
report is still required; enabling repair alone does not establish closure,
and Phase 7 remains open.

## 2026-10-05 — Routed timing-repair rerun still misses slow setup

The hosted GDS build for exact commit `922824e4a68a5ad210c46bb571526b53a2af9047`
completed successfully in workflow `37285614053`. The retained report confirms
`CLOCK_PERIOD=20`, target density 70, `RUN_POST_GRT_RESIZER_TIMING=true`, and
the existing `0.10` placement / `0.05` global-route hold margins. The final die
remains `1289.28 × 710.64 µm` within the configured 24-tile envelope.

Enabling routed timing repair improved the slow-corner result from the exact
`4343ee9` report: setup WNS moved from `-3.6422794700 ns` to
`-3.1490615451 ns`, TNS from `-248.1556363971 ns` to `-129.9196733635 ns`,
and setup violations from 249 to 159. Hold has zero violations. Standard-cell
area is `705168 µm²`, utilization is `78.1422%`, and the timing-repair buffer
count remains 10,921. Final route DRC, Magic DRC, LVS, and antenna metrics are
clean; KLayout DRC is skipped/unreported. The artifact also records 1,001
`EST-0026` missing-route warnings and four disconnected pins, of which zero are
critical. Max slew remains at 287 violations and max fanout at 419.

The remaining worst path starts at `input_frontend.loaded_bank/_098_`
(`sync_value[2]`), travels through `loaded_rise_edges[2]` and the loaded
runtime's event/rearm logic, and ends at
`loaded_runtime.reaction_cell_1.action_value[3]`. Its arrival is `23.859707 ns`
against a `20.710646 ns` requirement, for `-3.149061 ns` slack. The post-GRT
resizer log reported no estimated setup violations before detailed routing, so
the final residual remains a routed manifestation of the loaded event/rearm
topology. Phase 7 remains open and RTL remains unfrozen; the next session
should evaluate a per-cell event-path fanout change before another blind P&R
knob trial.

## 2026-10-05 — Trace the remaining failures through the descriptor read

The user clarified that the GDS build had passed but its downstream precheck
was still running, with an estimated three hours remaining. That check remains
pending; local timing analysis can proceed without cancelling or replacing it.

Mapping the retained worst path into the final netlist showed that cell 0's
event match feeds arbitration, the descriptor request address, the shared
32-entry memory read, and cell 1's next action register. Fifteen fanout buffers
on that path account for `9.015922 ns` of cell delay. All 159 reported setup
failures start at three loaded-bank registers, predominantly ending at descriptor
reload/control fields, with some current output/fault-state endpoints. This
narrows the next experiment beyond simply adding more input synchronizer banks.

An exhaustive 32,768-combination check verified a proposed address simplification:
keep a candidate request address on the read port while idle, instead of selecting
zero, and retain the existing load/arbitration signals. All 15,360 combinations
where a read is consumed retain exactly the original address. The next proposed
experiment is a single-port read split into local decoder/output slices, with
simulation and mapped-netlist inspection before any hosted physical comparison.
Neither experiment has been applied to RTL, and neither has physical results yet.

The warning review also clarified the previous entry: all 1,001 `EST-0026`
warnings belong to intermediate post-GRT repair. The four disconnected pins
are the explicitly unused `ena` and reserved `ui_in[5:7]`, rather than internal
functional disconnections. Final slew, capacitance, fanout, and setup violations
still require attention. Precheck results must be assessed when available;
Phase 7 stays open.

## 2026-10-05 — Implement and screen the descriptor-read remedy

Hausen approved implementing the proposed remedy after raising the area risk.
The runtime now keeps a candidate request address selected while idle and uses
the existing load enables to consume it. This passed the standalone simulations
before the descriptor-read experiments were synthesized.

The read experiment initially used eight preserved 16-bit read slices. It passed
simulation, but preserving the entire read blocks retained 64 descriptor bits
that the original top-level synthesis discarded as unused. The implementation
was refined to preserve only the decoder boundaries. Both 16-bit and 32-bit
variants passed the RTL benches, and the four 32-bit slices were selected for
their smaller mapped logic count. The storage, one logical read port, descriptor
ABI, same-edge actions, and existing rearm schedule remain unchanged.

In a consistent full-top Yosys/ABC simple-gate comparison excluding scope
metadata, the final candidate maps to 27,713 cells versus 28,423 for the original
sources, about 2.50% fewer. Both have 5,831 pre-ABC register bits. The pre-ABC
generic count increases, and the ordinary unflattened local gate reports 39,810
hierarchy cells; these figures describe different gate mixes/pipelines rather
than physical area. All measured alternatives are recorded in `decisions.md`.
The absence of the IHP PDK and OpenROAD prevents a local routed area/timing claim.

The final local verification passed 30 host tests, five Phase 6 demos, seven RTL
benches, the Phase 4 smoke test, lint, synthesis, and the new topology/proof gate.
The loader test now covers 512 word writes and 64 full-row reads across the entire
memory. The topology check confirms four separate decoders with distinct select
nets and maximum select fanout 32, including after ABC mapping. A SAT proof checks
the new combinational slice against the original indexed read for all addresses
and arbitrary data; simulation covers uninitialized-memory behavior. Cocotb was
unavailable, so that optional suite was skipped.

No workflow was altered or pushed, and the existing precheck was left running.
The next step is an exact-commit hosted physical comparison of the implemented
candidate. Area, utilization, slow setup closure, and final electrical/signoff
checks remain unverified for this RTL; Phase 7 is still open.

## 2026-10-06 — Local routed screen validates the descriptor remedy

The descriptor-read candidate completed a matched local OpenROAD placement,
CTS, hold-repair, and global-route screen using the IHP standard-cell libraries
and the retained 20 ns SDC. The candidate finished global routing with setup
WNS `+2.83 ns`, TNS `0 ns`, and hold slack `+0.04 ns`; the baseline finished at
setup WNS `-0.70 ns`, TNS `-6.03 ns`, and hold slack `+0.01 ns`. Candidate
post-hold area was `717,388 µm²` versus `690,697 µm²` for the baseline, so the
timing gain carries a measured local area increase. Both screens report a
global-routing congestion warning.

This is comparative evidence, not a replacement for the hosted flow: the local
screen uses a different OpenROAD/LibreLane container and stops after global
routing without detailed-route extraction, final SPEF STA, PDN, antenna, Magic
DRC, LVS, or KLayout DRC. The exact-commit hosted workflow must be run on the
committed RTL before Phase 7 can close.

The implementation and proof gates pass: full `scripts/local-verify.sh`, the
descriptor topology/SAT gate, standalone selector tests, Verilator strict lint,
and generic synthesis. The next action is to checkpoint the focused RTL/test
change and dispatch the manual GDS workflow for that exact commit.

## 2026-10-06 — Hosted run rejects four-bank replication; screen two-bank candidate

The exact hosted GDS workflow for commit `934ea8b33cee80192481affa9ea672b5c9c76739`
completed GDS and gate-level simulation successfully. Its retained slow-corner
metrics are WNS `-7.04375 ns`, TNS `-647.88482 ns`, and `280` setup violations;
hold has zero violations. The worst path starts at
`input_frontend.loaded_bank/_098_/Q`. This is a physical regression from the
prior exact commit, so the four-selector candidate is rejected despite its
positive matched local screen.

The follow-up candidate shares the eight early decoders in two banks, each
feeding two 32-bit slices. Full local verification passes, and the matched
global-route screen reports WNS `+0.65 ns`, TNS `0 ns`, hold `+0.03 ns`, and
`702,469 µm²` area at `78%` utilization. The screen still warns about routing
congestion and is not signoff evidence. Commit and hosted rerun this two-bank
candidate before making any Phase 7 closure claim; precheck for `37435108709`
remains separate and was still running when these metrics were reported.

## 2026-10-07 — Keep production unchanged while evaluating independent reads

The exact hosted run for `dc2287144c0042ecdfc21a243ac17d616a9dcac0` completed
successfully at the workflow level, but its final slow-corner report rejected
the current shared-read production candidate: WNS was `-6.7110816581 ns`, TNS
was `-1086.7175058528 ns`, and there were `281` setup violations. Hold was
clean, as were the final DRC, LVS, antenna, and power-grid checks. The critical
routed path shows `select_request_1` at `15.292 ns`, followed by the shared
selector/read network and an endpoint arrival at `27.560 ns`.

The isolated `/tmp/chimaera-read-diagnosis.xclGdS` prototype was rechecked. Its
simulation passed all 128 decision patterns, and the Yosys SAT miter proved
reload-data equivalence. The mapped read-cone comparison is `48,092 → 81,278
µm²`, or `+33,185 µm²`, which remains screening evidence because it does not
include the integrated runtime or routing. Production RTL remains unchanged.
The next candidate checkpoint is a full runtime integration and local gate
before any commit or hosted physical run; Phase 7 remains open.

## 2026-10-07 — Complete the isolated two-read runtime gate

The independent-read candidate under `experiments/two_read_runtime/` now has a
full local gate. `bash experiments/two_read_runtime/local-verify.sh` passed all
30 host tests, all five Phase 6 demos against the candidate source root, the
candidate loader/host/fault benches, the per-context selector bench, the full
runtime bench, the production-vs-candidate runtime miter, the Phase 4 smoke
test, strict Verilator lint, Yosys synthesis, topology checks, and the SAT
read-equivalence proof. The production Phase 6 demo replay also remained green
after the replay generator learned the candidate's two-bus interface.

The runtime miter compares outputs and internal pending/active/cell/shift state
on every cycle for 260 cycles. Its deterministic directed plus saturated
stimulus recorded `54` simultaneous fires, `54` deferred reloads, `160`
timeout fires, `205` true and `64` false branch fires, `106` dynamic-selector
fires, and `244` saturated-run cycles. This proves behavioral equivalence for
the exercised runtime state and action/rearm cases; it is not a formal proof
over all sequential traces.

The candidate netlist retains four context selector banks, four early decoders
per bank, 128 distinct row-select nets, and maximum row-select fanout `64`.
All candidate address inputs are register-driven, the selector module has no
storage, the SAT miter proves both private 128-bit buses equal the corresponding
production context read for arbitrary decisions and descriptor data, and the
topology check confirms cross-context arbitration is absent from the loader.
The remaining arbitration is still structurally present only in the runtime's
`service_0`/`select_request_1` to `load_0`/`load_1` path. No routed report was
available to quantify whether that path is the next physical bottleneck.

Using one identical full-top Yosys proc/opt/memory-map/techmap/flatten plus
ABC(simple) and `stat` flow, production maps to `32,633` generic cells and the
candidate to `40,369`, a `+7,736` / `+23.71%` screening increase. These are
generic mapped-cell counts, not IHP area, utilization, slack, congestion, or
signoff evidence. Production RTL and workflow files remain unchanged; nothing
was committed or pushed. The candidate is functionally locally proven but is
not adopted and still requires an exact-commit hosted physical comparison.

## 2026-10-07 — Build the private reads from the production source manifest

Inspection of `GDS_logs_231c021` showed that the last push never changed the
GDS-selected RTL: its source snapshot, final netlist, and final metrics are
byte-identical to `dc22871`. It repeats the slow setup failure of `-6.711 ns`
WNS, `-1086.718 ns` TNS, and 281 violations. The independent-read candidate
was committed only under `experiments/`; the build continued to consume `src/`.

Hausen requested the work needed to fix the issue. The loader, host interface,
runtime, and top under `src/` now connect two private combinational descriptor
buses over the same shared memory and write port. Each bus uses only its own
context's successor decisions; arbitration remains on reload enables. The
20 ns clock, 32 x 128-bit loader ABI, same-edge actions, and pending-first rearm
schedule retain their behavior. The architecture documentation now describes
the actual topology.

Production verification passes 30 host tests, all five Phase 6 demos, ten
standalone benches, Phase 4 smoke, strict lint, synthesis, topology inspection,
and the two-bus universal SAT proof. The original bounded-rearm bench remains,
and the 260-cycle runtime comparison now uses a frozen shared-read reference
so adopting the candidate cannot change both sides of that comparison. The
new context selector bench also checks isolation of selected and unselected
unknown memory rows. Six Cocotb UART/I2C/SPI pin-level tests pass at 20 ns.

A matched local IHP screen reaches global routing at setup `+2.20 ns`, TNS
`0`, hold `+0.04 ns`, area `737374 µm²`, and `82%` utilization. The retained
shared-read screen had `+0.65 ns` setup and `702469 µm²` area. Congestion remains.
These are comparative screens with different tool versions and flow steps from
hosted signoff. Detailed-route/extracted timing and an additional screen using
the hosted AREA 0 synthesis settings are running under
`/tmp/chimaera-two-read-pnr.Od9KEg/`; Phase 7 remains open. The next remote run
must use the production source fix and be checked by commit identity and final
metrics. No workflow or clock configuration was changed.

The production source change and local gates are committed as `7d6e04c`.
The additional `AREA 0` map reports `567788.1300 µm²` and passes the mapped
topology checks. Functional gate-level simulation with the fixed-PDK IHP cell
models passes the top-level serial load, commit/resume, event-action, and
timeout bench at 20 ns, without delay annotation. This map reaches CTS/hold
repair at `724978 µm²`, `81%` utilization, setup `+3.97 ns`, hold `+0.10 ns`,
and setup TNS `0`; its global routing remains in progress. The first map's
detailed route is also still running. The local containers and evidence are
retained at the path above. Hosted verification awaits explicit push approval
under `agent-docs/AGENTS.md` §9. No push has been made.

## 2026-10-08 — Hybrid shared-final-bus candidate

The current private-read implementation improves local logical timing by
removing arbitration from each descriptor data tree, but its four context
selectors and duplicated 128-bit read buses raise the local screen to about
`737374 µm²` and `82%` utilization. The exact hosted `dc22871` report shows why
that tradeoff matters: the shared-read path has slow setup WNS
`-6.7110816581 ns`, TNS `-1086.7175058528 ns`, 281 violations, and a routed
critical path through loaded input synchronization, event/rearm logic,
`select_request_1`, shared row/data selection, and a reaction action endpoint.
The private-read hosted attempt timed out before yielding a routed report.

The selected candidate changes `src/chimaera_program_loader.v` to use two local
`chimaera_context_selector` instances, one per context, followed by one shallow
final row mux controlled by `descriptor_select_1` and one shared 128-bit read
tree. `src/chimaera_program_runtime.v` exports the existing pending-first winner
as that final-row control; `src/chimaera_host_interface.v` and `src/project.v`
carry it to the loader. The result is duplicated only into the existing 256-bit
runtime interface, so the runtime's fixed same-edge load behavior is preserved.
The input frontend's three CDC banks and the reaction-cell fire/timeout/rearm
semantics were not changed. The arbitration Boolean equations were not changed.

The full generic top screen reports `40419` hierarchy cells for the candidate,
versus `49388` for the private-read baseline, a reduction of `18.16%`. A
one-selector-per-context/private-bus intermediate measured `48452` cells and
row-select fanout `126`, so it was rejected in favor of the shared final bus.
`test/descriptor_hybrid_read_equiv.v` proves the hybrid shared read against the
original selector for all candidate/decision/descriptor values on one 32-bit
slice; the production generate repeats that wiring for all four slices.

`bash scripts/local-verify.sh` passes after the final source and checker edits.
Native IHP synthesis/P&R cannot run in this workspace because `ihp-sg13cmos5l`
is not installed. Therefore this entry records no candidate IHP area,
utilization, WNS/TNS, hold, fanout/slew, congestion, detailed-route, DRC, LVS,
antenna, or tile-fit result. The candidate remains pending exact hosted
commit-identity validation; no commit or push was made.

## 2026-10-08 — Trace 39c1395 SS failure and precompute branches

The latest artifact really contains the hybrid shared-final-bus source despite
its private-read commit subject. FF/TT setup passes, but SS is `-7.130902 ns`
with 283 violations. An exact PDK-library/netlist/SDC/SPEF replay reproduces the
worst path. All failing paths launch from synchronized input bit 7; the sample
feeds mutation comparisons and corruption XORs before byte-branch selection,
then the descriptor bus. This identifies a specific upstream serial cone to
remove instead of another speculative loader rewrite.

The zero-valued resizer layer RC table was investigated as a possible cause.
Primary OpenROAD code and a controlled reroute show that zero overrides fall
back to the technology LEF; explicit equal RC values do not change the result.
Those overrides were removed. The local global-route estimate remains much
more optimistic than extracted SS, so the candidate must reach extraction.

The execution engine now computes both sampled-bit branch outcomes before the
live sample arrives. A retained dual-output predicate per context avoids the
four parameterized modules rejected by the first local mapped-cell checker.
The final form passes synthesis and mapped topology checks. A universal branch
miter and frozen pre-change execution reference guard functional behavior. The
local gate passes 30 host tests, five demos, standalone benches, runtime miter,
smoke, strict lint, generic synthesis, and both formal/topology checks. A
functional-only mapped IHP simulation passes load, commit/resume, event action,
and timeout without delay annotation. Optional Cocotb was not run.

A matched local baseline measures a `1.60%` mapped-area increase and no new
registers. Local routing/extraction runs in
`/tmp/chimaera-ss-fix.JiNkH8/runs/branch-lookahead-v2/` with exact artifact timing
libraries, LEFs, extraction rules, and the 6x4 floorplan, but an older
LibreLane/OpenROAD version. It is screening, not exact hosted signoff. The
production configuration now reports and checks SS instead of allowing a
typical-only setup gate. Final extracted results are pending; no push was made.

### 2026-10-09 — Functional checkpoint while detailed routing runs

The local flow's intermediate STA script reports only its first corner even
when multiple libraries are loaded. SS is now first in the production PNR
corner list, with the final setup checker still covering every corner. An
actual checker regression accepts the baseline's 283 SS failures under the old
typical-only setting and rejects them under the new override.

The frozen-engine change also required one compile-list addition in the isolated
private-read runner. Its full tests, runtime miter, lint, synthesis, topology,
SAT, and flat generic ABC screen pass. The existing descriptor miter referenced
by the production gate was untracked; the checkpoint includes it unchanged so
verification does not depend on a missing file after checkout.

Detailed routing is still running. Post-GRT area is `694027.96 um2`, core
utilization `76.9077%`; repair saw estimated setup `-1.914 ns` at 21 endpoints
and reached `+0.114 ns` with two upsizes, one buffer, and one pin swap before
rerouting. Two intermediate FF hold violations remain (`-0.0216684 ns`).
Neither setup nor hold is claimed closed until extraction. No push was made.

## 2026-10-09 — Restore frontend alignment and require physical signoff

The completed branch-lookahead screen does not close timing: extracted SS
setup is -6.309755 ns with TNS -599.086280 ns and 300 violations; FF hold is
-0.047645 ns with four violations. FF/TT setup and TT/SS hold pass. There are
89 SS slew violations, 21 TT slew violations and ten capacitance violations
at every corner. Standard-cell area is 694344 um2 at 76.9426% utilization;
routing DRC and antenna counts are zero, but the screen omitted full signoff.

An uncommitted input pipeline also failed the existing frontend alignment
test on reset and added a cycle to loaded/execution observations. It was backed
up under `/tmp/chimaera-status-backup/` and replaced with the committed aligned
two-flop frontend. The full functional gate passes again: 30 host tests, five
demos, standalone benches, runtime comparison, smoke, lint, synthesis and SAT.

The local and production configurations now require all-corner slew and
capacitance checks as well as setup, and explicitly enable Magic DRC, KLayout
DRC and LVS. Actual LibreLane checker methods reject the failing extracted
metrics and accept clean metrics under both configurations. `RUN_LVS` is the
supported LVS flag; the removed `RUN_NETGEN_LVS` edit was not that flag.

The worst extracted path now starts at synchronized input bit 2, with heavy
loads on the rising-edge detector and the final descriptor read reduction.
An isolated repair reads those extracted loads, makes cell sizing/pin-swap
changes and inserts electrical/hold buffers without adding registers. Before
rerouting, area is 695478 um2, about 0.16% above the input route. Functional
mapped simulation passes load, commit/resume, event action and timeout. The
checked-in `scripts/repair-extracted.tcl` reproduces the trial's netlist hash.

The first restart retained old signal wiring and incorrectly reduced GRT
resources. That run was stopped; the corrected script removes regular wires
while retaining the power grid before a fresh route. The separate corrected
screen is `/tmp/chimaera-ss-fix.JiNkH8/runs/extracted-repair-v2/`. Its final
extraction and exact hosted validation remain required. See
`agent-docs/EXTRACTED_REPAIR.md` for the evidence and reproducible procedure.

## 2026-10-09 — Finish setup repair, pursue remaining physical gates

The fresh `extracted-repair-v2` route confirms that the major SS setup failure
is repaired: SS worst slack is +0.273237 ns, with FF/TT/SS setup WNS/TNS and
violation counts all zero. FF still has two hold failures (-0.036307 ns WNS,
-0.049251 ns TNS), SS has 22 slew failures, and each corner has five
capacitance failures. Standard-cell area is 696071 um2 at 77.1341%
utilization; the 902417 um2 instance metric includes fillers. The run omitted
final DRC/LVS and timing/electrical checker stages, so Phase 7 remains open.

The remaining hold endpoints are two loaded shift-register inputs. Six logic
drivers account for the SS slew failures and five buffer outputs exceed
0.300000 pF, with a maximum measured load of 0.329483 pF. Applying the existing
repair script to this fresh extraction resizes 11 cells and inserts 17
electrical buffers plus 30 hold buffers. Pre-route area is 696733 um2
(+0.095%), with no added sequential state or effective constraint change.
The repaired mapped netlist passes serial load, commit, resume, event action
and timeout.

The first restart's JSON-looking CLI list overrides were parsed as literal
strings. That run was stopped during global routing. A corrected JSON
overlay verifies actual `["*"]` corner coverage in `resolved.json` and enables
Magic DRC, KLayout DRC and LVS. Fresh routing/full signoff runs in
`/tmp/chimaera-ss-fix.JiNkH8/runs/extracted-closure-v3-all/`, without a final
stage limit. The only skipped repair is the estimate-based post-GRT timing
repair. Final extraction and physical checker results are pending.

An artifact audit now reports PASS, FAIL or INCOMPLETE from final per-corner
metrics, completed physical stages, checker coverage, footprint and output
views. Its first checks correctly reject the previous run's hold/electrical
violations and missing DRC/LVS, and flag the stopped restart as incomplete.

## 2026-10-09 — Save a rollback point before the next timing change

V3's detailed route and fresh extraction completed with SS setup at
-0.038121 ns (one failure), clean hold across FF/TT/SS, 15 SS slew failures,
and FF/TT/SS capacitance counts 4/3/3. Area is 697169 um2 at 77.2557%
utilization, with zero routed DRC and antenna counts. Magic streamout was
stopped before full physical signoff because timing/electrical gates already
fail. No subsequent layout repair has been applied.

Before further changes, Hausen requested a commit to make rollback possible.
The complete physical experiment and matched PDK are archived on the workspace
filesystem, outside volatile `/tmp`; `tar --diff` confirms the backup matches
the originals. Both v2's +0.273237 ns SS setup result and v3's clean hold result
are retained. The checkpoint records all-corner metrics, tool identity, hashes
and restoration instructions in `agent-docs/PHYSICAL_CHECKPOINT_2026-10-09.md`.
The existing uncommitted evidence documentation and audit helper are included
in the Git checkpoint; the 783 MB physical archive remains local and ignored.

## 2026-10-09 — Resume timing repair from the preserved route

After checkpoint `4d7433e`, the remaining SS setup gate is strengthened and
eight BUF-4 cells isolate weak-driver wires and partition long cap loads.
The repair script rejects mismatched target masters and receiver nets. Its
first trial exposed an unavailable NAND3-2 and OpenROAD's generated buffer
name suffixes; both are handled in the accepted script. The original v3
route is preserved, and only the accepted `closure-v4c` candidate is routed.

The ECO adds 121 um2 before routing (+0.0174%) and retains 5795 flip-flops
and the effective SDC. A connectivity/library-function check confirms the
47252 existing non-filler cells are logically unchanged after collapsing
the eight identity buffers. Mapped serial load, commit/resume, event action
and timeout pass using the matched functional cell/UDP models.

Fresh routing, RCX and all-corner STA run in `extracted-closure-v4c`, stopping
before streamout. An extracted-only audit rejects failures before spending
time on GDS; full DRC/LVS and final GDS remain mandatory afterward. No
timing/electrical closure is claimed from the provisional ECO reports.

## 2026-10-09 — V4c finishes with a different limiting path

The reroute completed, but SS worst setup regressed from -0.038121 to
-0.224404 ns, with two failures instead of one. All-corner hold passes;
SS slew rises to 27 and FF/TT/SS capacitance counts are 9/8/8. Area is
697715 um2. Route DRC, antenna and critical connectivity remain clean.
The extracted audit rejects the result, and full GDS/DRC/LVS remains pending.

The target NAND2B gate's recorded delay improves by about 0.706 ns, while
the worst endpoint changes to `_54830_`; the old worst endpoint now has
+0.405237 ns on its reported maximum path. This explains why a useful local
gate change still fails to close the whole design. The next investigation
returns to v2's +0.273237 ns setup baseline, isolating its two FF hold
endpoints and electrical loads while examining how to preserve unaffected
routes. No next physical run has started, and the checkpoint is intact.

## 2026-10-09 — Start the hold repair with incremental routing

The installed LibreLane ECO step supports locking existing placements and
incremental rerouting after endpoint buffer insertion. Starting from the
preserved v2 pre-filler route, it adds two delay cells on the failing shift
register data inputs. Preparation moves zero original cells and changes
only the two original data nets. Connectivity/library-function checks and
mapped top-level simulation pass, with all 5795 flip-flops retained.

The candidate is now being detailed-routed and re-extracted as
`v2-hold-eco-route`. Separately, the measured v2 driver/load coordinates
define an electrical ECO script for the next experiment. That script uses
six nearby output buffers and five selected load-group partitions; it is
not yet applied. Final extracted timing decides whether the two-delay
candidate preserves the original setup margin.

The hold-only result passes all-corner setup and hold after extraction,
preserving SS margin at +0.273740 ns. FF hold is +0.011746 ns, so later
electrical edits must not consume this small remaining margin. Ten original
routes changed after DRC repair, and zero original placements changed.
The next isolated candidate adds eleven buffers to the measured electrical
loads while locking all original cells. Preparation and connectivity checks
pass; simulation and fresh routing/extraction decide whether it is accepted.

## 2026-10-09 — Reach all-corner timing and electrical closure locally

The eleven-buffer electrical ECO passes fresh extraction. SS setup retains
+0.265928 ns margin and FF hold is +0.012662 ns; FF/TT/SS setup/hold TNS
and violation counts, slew counts and cap counts are all zero. Area is
696263 um2 at 77.1554% utilization. No existing placement changed; 44
original routes changed during the incremental route and DRC repair.

The final ODB also passes read-only VPWR/VGND connectivity checks and
matches the 6x4 die bounds. A SHA-256-bound probe resolves the missing
resumed-run physical metrics, and the extracted-only audit passes. Supplying
a different route's probe is correctly rejected. The successful route and
probe are archived outside /tmp alongside the earlier checkpoints.

Full signoff continues as `v2-closure-signoff`, resuming at IR-drop analysis
and currently exporting GDS through Magic. This is a local saved-route
physical closure result. Full DRC/LVS, exact hosted validation and automatic
integration into the ordinary RTL-to-GDS flow are still pending.

## 2026-10-09 — Start RTL reproduction through the standard Tiny Tapeout build

Hausen stopped the long `v2-closure-signoff` Magic streamout. Its partial files
remain preserved; full GDS/DRC/LVS never completed. After comparing the RTL and
custom-ECO approaches, Hausen authorized the RTL-first route while retaining the
Tiny Tapeout template. The prior passing extraction is still the rollback
reference, not evidence that a fresh project build closes timing.

The first candidate keeps each reaction cell's event comparison in a separate
combinational hierarchy boundary. It retains every event equation and adds no
state or latency. The actual baseline routed edge net has four immediate loads
and large wire capacitance; final physical measurements will determine whether
the boundary localizes its consumers enough to help.

Local verification with Cocotb required passes all host tests, demos, RTL
benches, runtime equivalence, lint and synthesis checks. A new universal SAT
proof covers arbitrary pin/mask/value inputs and all sixteen event kinds;
the topology gate confirms four combinational matchers. Generic count remains
41475. The six Cocotb tests also pass; the existing XML substring check falsely
reported `failures="0"` as an error and was corrected to detect failure/error
elements. The functional log is
`/tmp/chimaera-event-match.qdezvn/functional.log`.

Preparation for the clean physical run uses the official TT support-tools
checkout `d66cf179e7bc4d296362ab7e2e3b344dc3c4f665` in the temporary evidence
directory and LibreLane 3.1.0.dev3, the hosted version. The production GDS
workflow, top-level pins, clock, ABI and tile footprint are unchanged. Routed
timing/electrical and complete signoff results remain pending.

## 2026-10-10 — Verify same-cycle loaded-input fanout partition

The fresh RTL candidate keeps the input-bank first synchronizer shared and adds
two parallel registered second-stage views for the loaded reaction cells. The
contract monitor continues to use the original view. All three views capture
the same `sync_meta` value on the same clock edge, and each view has aligned
previous-sample and rising/falling-edge registers; no pipeline stage or clock
constraint was changed.

`scripts/local-verify.sh` completed successfully after updating the runtime
instantiations, replay generator, and equivalence testbench. The run passed all
host/compiler tests, Phase 6 demos, input-front-end and program-runtime benches,
260-cycle runtime equivalence, top-level serial/event/timeout tests, Phase 4
smoke, Verilator lint, Yosys generic synthesis, topology, branch, and event
checks. A focused Yosys synthesis also retained both view register banks and
reported zero structural problems.

`scripts/local-harden.sh` remains unrun locally because the IHP SG13C5L PDK and
native LibreLane/OpenROAD/KLayout/Magic tools are unavailable in this workspace.
The next gate is the exact hosted GDS workflow, which must report fresh
per-corner setup/hold, slew/capacitance, DRC, LVS, and final artifact evidence.

## 2026-10-11 — Hosted result invalidated the first loaded-view implementation

The exact hosted GDS run for `13d38b9` was not timing-clean. It completed the
physical flow and signoff artifacts, but slow-corner post-route setup failed at
WNS `-5.904806 ns`, TNS `-199.942141 ns`, and 160 violations; hold, DRC, LVS,
antenna, and power-grid checks were clean. The mapped netlist proved that the
in-bank duplicate view registers were reduced to buffers, so that candidate did
not implement the claimed physical partition.

The replacement candidate uses one shared loaded first-stage sampler and three
separate preserved consumer-bank instances. Local verification passes, and the
generic synthesized hierarchy contains distinct `loaded_bank`,
`loaded_cell0_bank`, and `loaded_cell1_bank` modules with their own second-stage
registers. A fresh exact hosted GDS run is required; no timing improvement is
claimed until its final per-corner reports are available.

## 2026-10-11 — GDS log triage: VSRC warning is not the fatal error

The supplied `9801429` tail lists all three corners but does not include the
deferred-checker label. The retained full `13d38b9` log shows the same
`VSRC_LOC_FILES` warning followed by successful VPWR/VGND connectivity and a
zero power-grid violation metric. The same run's final deferred error names
setup, maximum-slew, and maximum-capacitance violations; its ABC driving-cell
messages occur during synthesis and do not stop the flow.

Therefore the next GDS repair must be driven by the `9801429` setup/slew/cap
metrics and violating endpoints. Adding a guessed source-location file or
relaxing the checker corners would hide the physical failure rather than fix
it. No RTL/config change is accepted from this triage alone.

## 2026-10-11 — Restore physical repair freedom at input-bank boundaries

The next candidate keeps `keep_hierarchy` and the state-register preservation
attributes, but removes `dont_touch` from the input-bank instances. This keeps
the three loaded consumer banks structurally distinct while allowing the
physical flow to add repair buffers or resize cells at their fanout paths.
`scripts/local-verify.sh` passes, and the generic netlist retains distinct
`loaded_bank`, `loaded_cell0_bank`, and `loaded_cell1_bank` instances. A hosted
GDS run is required to determine whether the change closes the actual
per-corner setup/slew/capacitance violations.

## 2026-10-11 — Remove cross-context arbitration from descriptor reads

The supplied `GDS_logs_aaf1073` artifact reaches IR-drop and Magic DRC with
clean PDN/connectivity evidence, but stops on deferred timing/electrical
checks. Its slow corner reports setup WNS `-3.213945 ns`, TNS
`-82.823692 ns`, 76 setup violations, 396 maximum-slew violations, and six
maximum-capacitance violations. The worst setup path starts at
`input_frontend.loaded_cell0_bank` and ends in loaded runtime control through
the event-matcher and descriptor/rearm cone. The repeated VSRC warning is not
the cause: the same artifact reports zero power-grid violations and IR-drop
below `0.03%`.

The production loader therefore replaces the hybrid shared final descriptor
bus with two private 128-bit context read buses. Each bus retains two local
selector banks, while the shared 32 × 128-bit descriptor storage and write
port remain unchanged. Runtime arbitration still grants at most one reload
per edge and the pending-first schedule is unchanged; only the descriptor data
path is no longer selected by the cross-context grant. The local gate passes
host/compiler tests, RTL benches, runtime equivalence, lint, generic Yosys,
and topology/SAT checks. The duplicated read logic may increase area, so an
exact hosted GDS rerun must decide whether this is a viable physical repair.

## 2026-10-14 — Diagnose local CMOS5L routing bottleneck

Local hardening uses Tiny Tapeout support-tools commit
`d66cf179e7bc4d296362ab7e2e3b344dc3c4f665` on `ihp-sg13cmos5l`, LibreLane
`3.1.0.dev3`, CIEL `2.6.1`, KLayout `0.29.12`, and a fresh IHP PDK at
`2bbec755dc67ca3db0261c3d6163e15735d66710`. The generated 6x4 template is
`1289.28 x 710.64 um`, with the existing 20 ns clock. The preceding session
reported passing local host/compiler, RTL, equivalence, lint, generic synthesis,
and topology screening; those results do not establish physical signoff.

The first preserved run used `openroad -threads None`. A clean rerun with
12 OpenROAD, STA, and KLayout DRC threads reached detailed routing, but its
first pass remained at 10%. Before stopping it, the live process had run for
about 74 minutes, with approximately 1050% cumulative CPU and 100% instantaneous
container CPU. The log alone did not prove a deadlock. Its post-GRT report
showed 16,435 overflow units: Metal2 456, Metal3 15,401, and Metal4 578.
Metal3 demand was 101.00% of capacity. The earlier run also overloaded Metal3.
Placement area was 583,273 um^2 (64.63% utilization), rising to 739,976 um^2
(82.00%) after repair. Post-CTS repair inserted 6,300 hold buffers.

With user authorization, the specific hardening container was stopped and
the entire run retained at `runs/wokwi-drt12-preserved-20261014`; the first
run remains at `runs/wokwi-stalled-20261013-drt`. Neither has final evidence.
A fresh official-flow run in `runs/wokwi` tests a 15% Metal3 resource reservation
and rejects global-route overflow before detailed routing. Deprecated IO/PDN
names were replaced with schema-verified equivalents. The new resolved config
retains the 6x4 footprint, 20 ns clock, all-corner checkers, and 12-thread settings.
RTL and timing margins are unchanged. The run reached synthesis; improvement
is not yet measured. Phase 7 remains open pending routed extraction, final
all-corner setup/hold and electrical checks, DRC/LVS, GDS, and precheck.

## 2026-10-14 — Remove inherited Metal3 capacity reduction

The 15% trial stopped at global routing with 312 overflow units (Metal2 6,
Metal3 301, Metal4 5). Investigation corrected the earlier explanation:
the original zero-valued per-layer entries still produced an effective 30%
global reduction. The 15% Metal3 setting increased available resources
relative to that baseline rather than reserving additional tracks.
The resource tables show Metal3 capacity 194,422 in the original run and
243,370 in the 15% trial, versus 296,058 original physical resources.

A controlled reroute of the identical post-CTS ODB cleared the global
adjustment, retained 30% reductions on Metal2/Metal4, and applied zero to
Metal3. All layers then had zero overflow after five extra iterations;
global routing took 10 seconds and wirelength was 3,510,756 um.
Metal3 demand was 200,629 of 296,058 resources (67.77%). No extra metal
layers, geometry, RTL, clock, or repair margins were changed. The post-CTS
cell area is 740,701.58 um^2, utilization 82.08%.

The production config now explicitly sets `GRT_ADJUSTMENT` to zero and
`GRT_LAYER_ADJUSTMENTS` to `[0.3, 0.3, 0, 0.3, 0.3]`. The strict congestion
gate remains enabled. The official LibreLane Classic flow was resumed from
`runs/wokwi/38-openroad-stamidpnr-2/state_out.json` in the separate
`src/runs/m3-capacity` directory. It reproduced the zero-overflow result
without `-allow_congestion` and advanced to antenna repair. The failed trial
and its upstream checkpoint remain untouched in `runs/wokwi`.
Final routed timing, electrical checks, DRC/LVS, GDS, and precheck remain pending.

## 2026-10-14 — Restore local tools after interrupted routing

The user stopped the Metal3-capacity run and requested a restart. Live checks
confirmed that no hardening containers remained. The preserved detailed-routing
log had reached 20% of iteration zero with zero intermediate violations; no
completed routed checkpoint or final signoff exists. The former
`/tmp/chimaera-ttsetup` environment and PDK were missing, so the same pinned
LibreLane 3.1.0.dev3, CIEL 2.6.1, KLayout 0.29.12, and PDK revision are being
restored under ignored `.local-cmos5l/` storage in the repository.

The restart uses the completed `src/runs/m3-capacity/06-openroad-stamidpnr-3`
state and a separate `runs/cmos5l-restart-20261014` directory. The source state
SHA256 is `1abb895346257c88e1e41340c4bc693110cc35aeae1e546c1b3c2fa152c76c99`;
its post-GRT ODB SHA256 is
`33c3962516a04f3ccda40e84de0b19f45294e537f43cc67c2aa8d0ccc2c4cb34`.
The 6x4 footprint, 20 ns clock, Metal3 capacity correction, and 12-thread
settings are retained. CPU package temperature before restart was 49 C,
with a sensor-reported critical threshold of 100 C. Routed extraction,
fresh all-corner timing/electrical checks, DRC/LVS, and packaging remain pending.

Restoration completed and the restart entered `01-openroad-detailedrouting`.
The resolved config confirms the fixed die, 20 ns clock, 12-thread settings,
all three PNR corners, and enabled physical/electrical signoff gates. Live
OpenROAD used approximately 989% CPU during initialization. Session 56764
holds the background job; `.local-cmos5l/restart.log` records its output.
The first launch stopped before routing because the explicit output directory
needed to exist; the launcher now creates that new directory before starting.

## 2026-10-15 — Preserve stalled routing and recover missing diagnostics

At 14:13:27 IST, container `0952882f2f79` was already absent. Checks at
14:13:38 IST confirmed no active LibreLane/OpenROAD process, so no stop signal
was necessary. The exact termination time and cause are unknown. The stdout
log last changed at 12:59:46.975061788 IST and ended at 30% of iteration 60,
still with four Metal2 shorts. Iteration 56 had already spent 2:36:55 without
reducing those four shorts. These counts are intermediate detailed-routing
violations, not final DRC evidence.

The entire original directory and log remain in place, with an additional
archive and identity/hash record in `.local-cmos5l/preserved-20261015/`.
Inspection found no saved routed ODB, DEF, DRC report, iteration snapshot,
or completed output state: snapshots and periodic reports were disabled.
The logs contain counts but no violating coordinates or net names. A targeted
rip-up cannot yet be selected. Inspect the input geometry, then replay the
identical official-flow checkpoint with snapshots and per-iteration DRC
reports in a separate diagnostic run to recover the missing geometry.

The 6x4 die, 20 ns constraint, RTL, Metal2-through-Metal4 routing, and all
signoff gates remain unchanged. Phase 7 remains open: routed extraction,
fresh all-corner setup/hold/slew/cap, DRC, LVS, GDS, and Tiny Tapeout precheck
are still required. No commit or push was performed.

The pinned OpenROAD input-geometry check completed with zero violations;
this is a diagnostic on the unrouted checkpoint, not foundry DRC. At
14:16:45 IST, detached replay `runs/cmos5l-shorts-diagnostic-20261015` started
in container `bb64263379fe`. The resolved config comparison shows exactly
three changes: enable ODB snapshots, save DRC reports every iteration, and
cap the diagnostic at iteration 55. The original reached four shorts at
iteration 54; the cap avoids the already unproductive iteration 56. All
physical/electrical gates remain enabled, so remaining shorts will still
fail the normal DRC checker. OpenROAD is verified active with 12 threads.
The replay may take many hours to reproduce the missing geometry; inspect
its saved reports and snapshots before selecting a repair. The launcher
writes exit status and finish time beside its log in `.local-cmos5l/`.

At 19:18:29 IST the replay was stopped during stubborn-tile iteration 36,
40% complete. It had saved snapshots through `drt_iter35.odb` but remained
at 79 violations (44 Metal2 shorts, 30 Metal2 spacing, 4 Metal3 spacing,
and 1 Metal3 short). This diagnostic diverged from the original four-short
run and is not a candidate route. Preserve the snapshots for offline
inspection; do not infer an RTL cause or change capacity from this replay.

## 2026-10-15 — Start controlled Metal2 guide-capacity trial

Offline inspection of the saved replay recovered several unrelated Metal2
short pairs, including `_16886_`/`net1448` near (1075.68, 253.68),
`net911`/`net14037` near (528.00, 221.30), and signal/clock conflicts
involving `clknet_0_clk` near (325.8, 316.5). These coordinates describe the
divergent replay, not the original four shorts. They do not prove a common
RTL topology or distinguish local congestion from via or guide conflicts.
The pinned OpenROAD command check after loading `drt_iter35.odb` found
`set_nets_to_route` but no `remove_routes` or `remove_route` command; the
attempted command-based targeted rip-up approach therefore remains unavailable.

At 19:55:09 IST a separate official LibreLane Classic trial was launched in
`runs/cmos5l-m2-reserve40-20261015`, rerunning global routing from the unchanged
saved post-GRT checkpoint. Its one routing-policy change reserves 40% instead
of 30% of Metal2 guide capacity: `[0.3, 0.4, 0, 0.3, 0.3]`. This tests whether
leaving more local Metal2 room improves detailed routing; it is a hypothesis,
not a diagnosis or an accepted production change. ODB snapshots and per-iteration
DRC reports are enabled. The original detailed-routing iteration limit is kept.

Container `ce3ee9e46c68` started global routing with the strict congestion gate.
Its resource table reports Metal2 141,763 available tracks/resources, Metal3
296,058, and Metal4 156,558. The production config remains unchanged, as do the
6x4 die, 20 ns clock, routing-layer range, repair settings, and all signoff gates.
The trial manifest records checkpoint and configuration hashes; stdout and exit
status are recorded under `.local-cmos5l/cmos5l-m2-reserve40-20261015.*`.
Measure global overflow first, then detailed-route convergence and extracted
all-corner timing/electrical results. Phase 7 remains open pending DRC, LVS,
GDS, and Tiny Tapeout precheck as well. No commit or push was performed.

The trial passed global routing in 16 seconds with zero overflow on every
layer. Demand/resources were Metal2 103,621/141,763 (73.09%), Metal3
202,037/296,058 (68.24%), and Metal4 49,726/156,558 (31.76%); wirelength
was 3,528,727 um and cell area 742,029.72 um^2. It advanced to antenna repair.
The resolved config comparison confirms exactly the Metal2 reservation change
and two diagnostic-output changes. Production config SHA256 remains
`46f5234857a31fdc45f306e8c22bd81f98f0b4cda1003d88e04cf4991428deca`.
Zero global overflow does not demonstrate detailed-route or signoff closure.

## 2026-10-16 — Stop Metal2 reserve trial at agreed cutoff

At 01:45:48 IST (`2026-10-15T20:15:48Z`) the launcher recorded termination
of container `ce3ee9e46c68`, exit 137, following an explicit Docker stop with
a 15-second grace period. The container is no longer running. This was an
operator stop at the user's agreed cutoff, not a reported routing success
or a diagnosed out-of-memory failure. Immediately beforehand OpenROAD was
active at approximately 777% CPU; activity did not establish convergence.

Completed iterations 42, 43, 44, and 45 each reported 81 violations. The
interrupted stubborn-tile iteration 46 last reported 10% complete, still 81,
after 13 minutes 31 seconds; that log update was at 01:35:31 IST. The final
completed breakdown was 27 Metal2 spacing, 46 Metal2 shorts, and 8 Metal4
shorts. These are intermediate router markers, not final DRC evidence.

The complete 3.5 GB run remains at `runs/cmos5l-m2-reserve40-20261015`,
including snapshots `drt_iter0.odb` through `drt_iter45.odb` and iteration
reports. The launcher log, finish timestamp, and exit status remain under
`.local-cmos5l/cmos5l-m2-reserve40-20261015.*`. No evidence was deleted.
SHA256 identities at stop:

- Log: `66891724b962ce70f76f4ca983ac0b80f3b8af546202ed10f04f5fac4efec49b`.
- `drt_iter45.odb`: `cacfcb9e1aa53934041fbf201d7a5b7222d56d7be3c74ef92b3578fcfc86e5dd`.
- `tt_um_chimaera.drc-45.rpt`: `61b4c5bafd8e54ea0dea28fa40d5fef96c2a987ecc1a5374e5d41adc63e061dd`.

Initial report inspection identifies Metal2 `net1457`/`clknet_0_clk` near
(956.55, 198.66), `net3091`/`clknet_0_clk` near (947.515, 448.13), and
`_11941_`/`VGND` near (916.8, 555.66). Seven of the eight Metal4 short
markers lie around x=240.86–242.50, y=288.82–295.86, involving `net966`,
`net14411`, `net360`, `net3042`, and `net396`; the eighth involves
`net789`/`net1287` near (948.48, 261.56). Duplicate markers need not
represent distinct physical conflicts. Inspect the saved geometry and
net connectivity before selecting a repair; these reports alone do not
distinguish congestion, via geometry, guide limitations, or an RTL cause.

The 40% reservation trial has not demonstrated an improvement over the
original four-short run. Production config SHA256 remains
`46f5234857a31fdc45f306e8c22bd81f98f0b4cda1003d88e04cf4991428deca`.
Strict 6x4 geometry and the 20 ns clock remain unchanged. No final extracted
all-corner setup/hold/slew/cap, DRC, LVS, GDS, or Tiny Tapeout precheck
result exists for this trial. Phase 7 remains open; no commit or push.

## 2026-10-16 — Diagnose saved geometry and start selective signal reroute

Read-only OpenDB decoding of `drt_iter45.odb` maps the 81 saved markers to
64 nets. Wire rectangles were reconstructed from decoded layer/rule widths
and square endcaps; technology-via enclosures use exact boxes. This identifies
local overlapping signal wires, signal-via enclosures crossing clock wires,
and one signal/power-via conflict. At (916.8, 555.66), `_11941_` has a Metal2
wire at x=916.70–916.90 crossing the VGND via-stack Metal2 enclosures at
x=916.06–917.90, y=555.515–555.805. The stack uses
`via1_2_2100_440_1_5_410_410` and `via2_3_2100_440_1_5_410_410`.
The small Metal4 cluster contains crossing horizontal/vertical signal routes;
nearby route guides exist. This is evidence of concrete physical conflicts,
not proof that guides or total Metal2 capacity alone caused them. No common
RTL topology has been demonstrated. Detailed diagnostic geometry is retained
in `.local-cmos5l/route-conflicts-20261016.json` with its analysis script.

A fresh `drt::check_drc` of the same snapshot returned 80 markers: all 46
Metal2 shorts, all 8 Metal4 shorts, and 26 Metal2 spacing markers. It additionally
names `host_interface.mutation_config_1\\[61\\]` in a spacing marker near
(658.585, 614.67); counts and marker source sets therefore differ slightly
from the iteration report. Both reports are preserved. Their union defines
the repair selection rather than discarding the newly observed net.

Although the pinned Tcl interface lacks `remove_routes`, its public
`odb.dbWire.destroy` API supports removal of a specific net's routing.
Inspection of the exact OpenROAD commit `dcf36133a369abc8f3c5e5738cd4d82e4903c0e0`
shows existing-wire import and incremental initial-routing handling in
`src/drt/src/io/io.cpp` and `src/drt/src/dr/FlexDR_init.cpp`. This justified a
separately validated selective rip-up, rather than unsupported wire-coordinate
editing. The preparation script creates a new database copy and removes only
the 63 signal routes in the union of the reports; `VGND` and `clknet_0_clk`
are retained. Every marker names at least one selected signal net.

Before/after and saved-ODB round-trip assertions verified identical logical
connectivity, instance master/location/orientation/status, all route guides,
special-route geometry, and every unselected raw wire opcode/data sequence.
The prepared ODB SHA256 is
`f01930d509368573f61fda046355230f74899736e6d5a839b9879ced250b9a89`.
The per-net removed-route hashes and invariant hashes are recorded in
`runs/cmos5l-targeted-ripup-20261016/TRIAL-MANIFEST.json`. Removal deliberately
leaves those nets physically unrouted; it is preparation, not a repair result.

At 01:53:35 IST, detached official LibreLane Classic continuation started in
`runs/cmos5l-targeted-ripup-20261016` from `OpenROAD.DetailedRouting`, with
container `ae9a1acdaff4`. It uses exactly the prior capacity trial's resolved
configuration, original 64-iteration detailed-route limit, and normal antenna
repair and downstream signoff stages. The copied input state points at the
prepared ODB/DEF; its matching netlist and 20 ns SDC are retained. Other routes
are retained as input, but the full router may subsequently repair nearby
routes. Logs, exit status, and finish time use the same persistent launcher
pattern under `.local-cmos5l/cmos5l-targeted-ripup-20261016.*`.

The launch log confirms 51,555 components, 50,863 nets, unchanged die area,
and pin-access initialization. No route-closure result exists yet. Production
`src/config.json`, RTL, 6x4 size, 20 ns clock, all-corner setup/hold/slew/cap,
DRC, LVS, extraction, GDS, and precheck acceptance requirements are unchanged.
Phase 7 remains open. No commit or push was performed.

The final geometry classification accounts for every short marker: 37 have
wire intersections, 16 involve signal-via enclosures, and one involves the
VGND via stack. This classification uses the reconstruction limitations above
and is not an independent foundry-rule check. The resolved configuration of
the new trial compares equal on every key to the capacity trial. Source ODB
and production-config hashes were rechecked unchanged after preparation.
Pinned source references for the import behavior are
[OpenROAD io.cpp](https://github.com/The-OpenROAD-Project/OpenROAD/blob/dcf36133a369abc8f3c5e5738cd4d82e4903c0e0/src/drt/src/io/io.cpp#L658)
and [FlexDR_init.cpp](https://github.com/The-OpenROAD-Project/OpenROAD/blob/dcf36133a369abc8f3c5e5738cd4d82e4903c0e0/src/drt/src/dr/FlexDR_init.cpp#L269).

The new run completed pin access and track assignment, then entered
detailed-routing optimization iteration 0. Early tile progress is not a
completed iteration or proof that all selected nets have been reconnected.
Leave this trial in the background and inspect completed-iteration convergence
before making any further routing-policy change.

## 2026-10-16 — Stop selective reroute after the bounded checkpoint

The user called out the elapsed 11:45 IST checkpoint. At 12:29:27 IST,
container `ae9a1acdaff4` was still active. Completed routing counts had fallen
from 48 to 22 to 21, with iterations 40–42 ending at 21. Iteration 43 reached
70% after 01:13:09 with 19 intermediate violations. This is slow continuing
improvement, not evidence of a dead process or an unchanged-count stall.
The bounded trial was nevertheless stopped rather than extending the wait.

`docker stop --time 15 ae9a1acdaff4` completed; the launcher recorded
2026-10-16T12:30:15+05:30 and exit 137. This exit follows the operator stop
and does not establish an OOM failure. Preserve the entire run and log.
The latest saved database is `01-openroad-detailedrouting/drt_iter42.odb`
within `runs/cmos5l-targeted-ripup-20261016`, SHA256
`899a4d57a4e22fc53cee7ccd1b33187a3dc4e5c9fc9106e0b3818eff14bd8425`.
Its matching `drt-run-1/tt_um_chimaera.drc-42.rpt` SHA256 is
`b8c899fa9d14fbcec306f05e0b7fce18a8aa3dc9c9e200deedff35d91de52af2`.
The saved completed state contains 21 markers (3 Metal2 spacing, 16 Metal2
shorts, 1 Metal3 short, 1 Metal4 short); the in-memory count of 19 is not a
saved completed result. Inspect this saved state before another repair trial.
No evidence was deleted. Extracted all-corner setup/hold, electrical checks,
final DRC/LVS, GDS, and precheck remain open. The 6x4 template and 20 ns
constraint remain mandatory. No RTL/config change, commit, or push occurred
as part of this stop.

## 2026-10-16 — Resolve routing-pass history and reroute a 15-net cover

Full-log inspection corrected an omission in the earlier status reports:
the first detailed-route invocation actually completed at zero markers in
iteration 53, after 06:11:28 total routing elapsed time. Its complete database
is preserved at `runs/cmos5l-targeted-ripup-20261016/01-openroad-detailedrouting/drt-run-0/tt_um_chimaera.odb`,
SHA256 `8097653593018a25c3d307d41e24cd7f547a20c35811753f0dc1650d81d777a1`.
The normal flow then reported 71 antenna-net and 76 antenna-pin violations,
inserted 84 diodes, and invoked detailed routing again. That second invocation
started with 14,498 markers and was the invocation stopped at the checkpoint.
Thus the trial reached router-zero before antenna repair, but never completed
the post-antenna route or final signoff. Earlier statements that no zero-routing
result existed were incomplete; zero here is still not independent final DRC.

Read-only geometry analysis of saved post-antenna iteration 42 accounts for
all 18 shorts: 14 wire/wire intersections and four markers involving a
signal-via enclosure. Three of those four are the `net1457`/`clknet_0_clk`
Via1_XY conflict near (956.55, 198.9); the fourth is `net819`/`net15220`
near (871.2, 349.36). Wire reconstruction retains the documented square-endcap
approximation. The pinned router's independent `drt::check_drc` returns 24
markers: the same 18 shorts plus six spacing markers, including two markers
on `_22789_` and one on `net12245` absent from the iteration report. Both
reports are used, rather than treating 21 as exhaustive. Evidence is in
`.local-cmos5l/targeted42-geometry.json` and `targeted42-fresh.drc`; fresh-report
SHA256 is `ca690e7a8d6f7a2e31cabcae92f224886c035cb917782bf89688a0e9d65c9327`.

The next isolated trial removes an exact minimum-cardinality cover of the
union's eligible signal routes: 15 nets, with ties resolved by total raw-wire
opcode count. Every marker loses at least one participating signal route;
clock and power routes are excluded. Selected nets are `_09691_`, `_10149_`,
`_22789_`, `net12245`, `net14358`, `net1457`, `net15220`, `net2022`,
`net2413`, `net422`, `net454`, `net4843`, `net4985`, `net646`, and `net800`.
This is a smaller repair footprint than removing both endpoints everywhere.
The assertions prove source topology, placement, guides, special routes and
all unselected wire encodings identical before/after preparation and on reload.
Comparison against the original prepared database confirms exactly 84 added
instances, all `sg13cmos5l_antennanp`; every added diode is retained along with
all previously existing instances. No claim is made that diode insertion
alone caused every remaining conflict or that this trial must converge.

New run: `runs/cmos5l-postantenna-cover-20261016`. Prepared ODB SHA256:
`3ff829e640e6c0e2d5adc6fa061638a5978b16d2ee5c2aea1b7d5443d0197b0b`.
Its `TRIAL-MANIFEST.json` records invariant and per-route hashes. Resolved
configuration equals the prior trial on every key, including antenna repair,
all-corner checks and the experimental 40% Metal2 reservation. Production
configuration remains unchanged; no new capacity policy is introduced.

The first launch at 13:00:23 IST failed before routing because the diagnostic
container had created root-owned trial files. Its startup log/exit/finish
files were preserved with `.startup-failed` names. Ownership was corrected
only on the newly generated trial directory and diagnostic artifacts.
At 13:01:13.964459 IST the official detached LibreLane continuation launched
successfully, container `be127686bb0f`, and entered pin access. Log:
`.local-cmos5l/cmos5l-postantenna-cover-20261016.log`. Preparation/checking
containers used the cached pinned image with networking disabled; no internet
lookup or download was used. The actual continuation uses the official wrapper.

The initial state's inherited netlist/metrics precede diode insertion and are
not fresh extracted evidence. The official stage reads the prepared ODB and
writes updated views on completion. Require those new netlists, extraction,
all-corner setup/hold/slew/cap, antenna checks, DRC/LVS, GDS and Tiny Tapeout
precheck before acceptance. Phase 7 remains open at 6x4 and 20 ns. RTL and
production config were not modified; no commit or push was performed.

## 2026-10-16 — Stop the one-short trial at the agreed checkpoint

The 15-net cover trial reduced routing markers to one in iteration 48.
Iterations 49–52 each completed with that one Metal2 short. At 16:21:47 IST,
past the 16:15 checkpoint, iteration 53 had reached 90% after 42:02 elapsed
with the same count. Container `be127686bb0f` was stopped with a 15-second
grace period. The launcher recorded 2026-10-16T16:22:10+05:30 and exit 137,
following the operator stop. Preserve the entire trial and its evidence.

Latest saved snapshot: `runs/cmos5l-postantenna-cover-20261016/01-openroad-detailedrouting/drt_iter52.odb`,
SHA256 `70e8351bc2e19d132767069aab39b6d05a86385f5195ee27fc52dfd921416931`.
Matching `drt-run-0/tt_um_chimaera.drc-52.rpt` SHA256:
`cff0ffa5463ba792ee3887e487046d0d04403e4dd5d63f39541d080cf360245b`.
The saved marker is `_10146_` against `_10149_` on Metal2, bbox
(257.180,254.210)–(257.380,254.245) micrometres. Read-only analysis using
the pinned local image finds an `_10146_` wire intersecting the `_10149_`
Via1_YY enclosure. Geometry evidence is retained in
`.local-cmos5l/postantenna52-geometry.json`; wire reconstruction uses the
previously documented endcap approximation. This localizes the next physical
investigation to the wire/via conflict; it does not establish a final DRC
result or an RTL cause. No further trial has been started at this checkpoint.
Keep 6x4, 20 ns and all antenna/extracted timing/electrical/DRC/LVS/GDS/precheck
requirements. No RTL/config changes, commit, push, or evidence deletion.

## 2026-10-16 — Reroute only the wire side of the final short

Fresh `drt::check_drc` on post-antenna iteration 52 reproduces exactly the
single saved marker, byte-for-byte report SHA256
`cff0ffa5463ba792ee3887e487046d0d04403e4dd5d63f39541d080cf360245b`.
The `_10146_` Metal2 wire occupies y=254.210–254.410 micrometres near the
marker; the `_10149_` Via1_YY Metal2 enclosure reaches y=254.245, a 35 nm
overlap. Both nets have two cell terminals and existing guides. `_10146_`
connects `_36372_/Y` to `_36375_/B`; `_10149_` connects `_36375_/Y` to
`_36376_/C`. The shared cell is `sg13cmos5l_nand4_1`. Transformed Metal1 pin
rectangles were inspected using `ITerm.getGeometries`; the overlap is in
routing geometry, not proof of incompatible cell pins or RTL topology.
The previous minimum cover selected `_10149_`, not `_10146_`, at preparation.

Prepare the opposite repair: remove only `_10146_`'s whole signal route from
a copy of iteration 52. Retain `_10149_` and every other net's exact wire
encoding as input. Assertions verified unchanged topology, instance placement,
route guides, special routes, all retained antenna diodes, and all unselected
wire encodings both before/after and on ODB reload. Removing one wire is
preparation only; the official router must reconnect it and may alter nearby
routes. No manual segment/via displacement, pin change, or capacity change.

New trial `runs/cmos5l-single-wire-20261016` launched at
2026-10-16T18:25:37.611555+05:30. Prepared ODB SHA256:
`551f628e48998074932ad02f13e9650ef1fc48bd71f2c3ec81c593583ae4501e`.
The manifest records source and invariant hashes and the single removed wire.
Log is `.local-cmos5l/cmos5l-single-wire-20261016.log`; detached launcher
PID 656957. Configuration is exactly equal to the prior trial, including
64 routing iterations, enabled antenna repair, 6x4, 20 ns and all signoff
gates. Production config and source snapshot hashes were rechecked unchanged.
No internet access was needed for the diagnostic containers; the cached pinned
image and PDK were used. No RTL/config edit, commit, push, or deletion occurred.
Require completed routing and antenna checks, then fresh extracted all-corner
setup/hold/electrical checks, DRC/LVS, GDS and precheck. Phase 7 stays open.

## 2026-10-16 — Single-net repair clears routing; eight antenna repairs follow

At 19:35:41 IST, inspection of the entire single-wire trial log confirmed
that the first routing invocation completed at zero markers (after counts
1, 3, repeated 1, then 0). The subsequent normal antenna check reported
eight net and eight pin violations. Official antenna repair inserted eight
additional diodes and started a second routing invocation. This distinction
is necessary: the single-short repair did reach router-zero, but the stage
has not completed its post-antenna obligations.

The second invocation's completed marker counts fell from 2,390 to 866,
846, 667, 534, 437, 358, 306, 288, 279, 229, 186 and 140. Iteration 13 was
active at 40% with 140 at the observed log tail; container `df9c41349999`
remained running. The 140-marker breakdown is 28 Metal2 spacing, two Metal3
spacing, one Metal4 spacing, 67 Metal2 shorts, 33 Metal3 shorts and nine
Metal4 shorts. Continue the currently converging invocation in the background;
these intermediate counts are not final DRC. All 6x4/20 ns constraints and
antenna/extracted timing/electrical/DRC/LVS/GDS/precheck gates remain in force.
No additional trial, RTL/config edit, commit, push, or deletion was performed.

## 2026-10-16 — Route and antenna closure; extracted failures measured

At 22:15 IST the official single-wire continuation had advanced beyond
detailed routing. Following the initial zero-marker route it performed three
antenna repair rounds, inserting 8, then 1, then 4 diodes (13 total in this
trial). Each round rerouted; the final invocation completed at zero markers.
`Checker.TrDRC` passed, and the separate `OpenROAD.CheckAntennas-1` log reports
zero net and zero pin antenna violations. RC extraction and fresh post-PnR
STA completed for all three corners. Magic and KLayout GDS streamouts exist.
Magic DRC was active at observation; final DRC/LVS/precheck are still pending.

Fresh `12-openroad-stapostpnr/summary.rpt` measures the following at 20 ns:

| Corner | Setup worst slack ns | Setup TNS ns | Setup violations | Hold worst slack ns | Hold violations | Slew violations | Cap violations |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Fast | 11.063831 | 0 | 0 | -0.014600 | 1 | 0 | 14 |
| Slow | -1.658124 | -7.441296 | 16 | 0.557382 | 0 | 290 | 12 |
| Typical | 6.516529 | 0 | 0 | 0.191831 | 0 | 34 | 13 |

These are measured extracted failures, not inherited pre-route metrics.
The slow worst path starts and ends at `_59410_`, with launch Q on
`loaded_runtime.active_control_0[32]` and logic through
`loaded_runtime.execution_engine.branch_lookahead_0`. The fast failing hold
path is `_59344_` to `_59349_`, launching
`host_interface.program_loader.expected_word[2]`. These path identities are
initial diagnosis only, not proof that an RTL ECO is necessary. Preserve
the routed ODB/netlist/SDC/SPEF/GDS and complete the ongoing physical checks
before selecting a repair. The run cannot pass the required timing/electrical
gates in this measured state. 6x4 and 20 ns remain fixed; no timing relaxation,
pipeline workaround, RTL/config edit, commit, or push occurred.

At 22:36 IST, Magic DRC remained active: process elapsed 3,119 seconds,
CPU time 51:47, 99.6% CPU, runnable state. The report file is still empty,
so no DRC result can be claimed. Continue this check rather than infer a
stall from its quiet log. Extracted path inspection found repeated slow
setup paths through both `branch_lookahead_0/_500_/Y` and
`branch_lookahead_1/_500_/Y` (`sg13cmos5l_a221oi_1`), with approximately
0.10 pF load, 2.0 ns slew and 1.7 ns cell delay. The matched library has
no stronger A221OI master; it does provide NOR3_2 and BUF_2/4/8/16.
Buffer isolation/load partitioning is therefore a physical-repair candidate
for those A221OI outputs, rather than assuming they can simply be upsized.
This is not yet a selected or tested ECO. Slow electrical reports also
identify specific over-capacitance drivers such as `fanout4971/X`
(0.375201 pF against 0.300000 pF) and `fanout5005/X`
(0.365579 pF against 0.300000 pF). Existing historical repair scripts were
read for reusable validation patterns only; their old instance lists and
hard-coded RC values were not applied to this run. Physical checks continue;
no new layout or RTL mutation was made during this diagnosis.

## 2026-10-17 — Completed single-wire trial: physical checks pass, timing fails

At 00:23 IST, inspected the completed run rather than continuing to wait.
`.local-cmos5l/cmos5l-single-wire-20261016.finished-at` records completion
at **2026-10-16T23:12:38+05:30**, with exit code **2**. The flow completed
all 80 stages and wrote `runs/cmos5l-single-wire-20261016/final/`.
Final metrics report zero routing, Magic DRC and KLayout DRC errors,
zero antenna net/pin violations, and zero LVS errors/device/net/property
differences. GDS and extracted timing artifacts are present. The
manufacturability report passes antenna, LVS and DRC.

This is not signoff: the deferred setup/hold/slew/cap checkers failed.
Final extracted metrics retain slow setup WNS -1.658124 ns (16 violations),
fast hold WNS -0.014600 ns (one violation), slew counts FF/SS/TT 0/290/34,
and cap counts 14/12/13. Tiny Tapeout precheck has not been established.
Waiting on this completed run cannot improve these measured failures.
Next work is to preserve the completed routed baseline and develop a
separate targeted physical timing/electrical repair trial from its actual
extracted drivers and loads, then repeat all required checks. Keep 6x4,
20 ns, RTL behavior and all checking constraints unchanged. No commit,
push, deletion or new layout mutation was performed in this status check.

## 2026-10-17 — Archive routed baseline and launch measured-net load isolation

Reverified the completed single-wire run's final reports and its exit-2
completion. A diagnostic OpenROAD replay using its exact final ODB, SDC,
nominal SPEF and matched three-corner libraries reproduced setup/hold worst
slacks exactly: fast 11.063831/-0.014600 ns, slow -1.658124/0.557382 ns,
typical 6.516529/0.191831 ns. The extracted-only signoff auditor returns
measured FAIL. Phase 7 remains open.

Archived final ODB/netlists/DEF/SDC/SPEF/GDS, extracted and physical reports,
resolved config, production config, RTL snapshot, dirty-tree patch, PDK models
and technology rules in
`.local-cmos5l/preserved-20261017-single-wire/routed-baseline.tar.gz`.
All 1,291 archived files were read back and hash-verified. Archive SHA256 is
`61fb92d8ed8414ed848696551ff1b7343156e2bf6fc151fddfd7e8456658063f`.
The same directory contains file hashes, restore instructions, image identity,
PDK provenance and measured tool versions. Container KLayout is 0.30.9;
the host Python KLayout package is 0.29.12. LibreLane is 3.1.0.dev3,
OpenROAD is dcf36133a369abc8f3c5e5738cd4d82e4903c0e0, and PDK SOURCES
confirms 2bbec755dc67ca3db0261c3d6163e15735d66710.

Mapped electrical violators to 62 actual signal nets. Beyond the two
branch-lookahead A221OI loads, the worst path contains `_35950_/Y`, a
NOR4_1 driving 0.215612 pF through 1,122.44 um of routed wire. It contributes
4.285561 ns cell delay and 5.509247 ns output slew; the sink is `_35951_/B`.
The other context includes a similar long NOR4 net `_10131_`. The fast
hold path ends on the dedicated `_01706_` net from `_35040_/Y` to `_59349_/D`.
These are physical-load repair targets, not evidence requiring an RTL change.

Prepared 91 BUF_4 insertions and one DLYGATE4SD1_1 on 67 selected nets:
62 electrical-violating nets, four branch-lookahead A221OI/NAND4 critical
output nets, and the dedicated hold endpoint. Over-capacitance nets are
partitioned by actual sink positions; weak slew drivers are isolated by
buffers. Both added cell types implement X=A in all three matched libraries.
Existing hold cells are retained. No NOR3 sizing or RTL change is included.

Preparation exposed two implementation issues, preserved in separate
directories: OpenDB Python wrappers require unique-name comparison, and
removing only fill_1/fill_2 leaves 9,992 decap fillers occupying placement
space. Bounded detailed-placement attempts with locked originals failed;
neither those attempts nor exploratory row packing launched a flow.
The final preparation instead merges adjacent physical-only filler/decap
footprints, removes 176 selected decaps, and places the 92 added cells there.
Every original signal cell stays at its original placement/orientation/master.
Independent verification proves original connectivity modulo the added
noninverting cells, exact unchanged raw wires on 50,798 unselected nets and
unchanged special routes. `check_placement -verbose` passes. The official
fill-insertion stage will refill remaining gaps before final physical checks.

At **2026-10-17T00:39:26.499861+05:30**, launched detached official trial
`runs/cmos5l-load-isolation-decap-slots-20261017`; launcher PID 813522.
Persistent log:
`.local-cmos5l/cmos5l-load-isolation-decap-slots-20261017.log`.
Its manifest and copied preparation scripts preserve the selected changes,
placements, verification and hashes. Configuration is JSON-identical to the
single-wire resolved config: 6x4, exact die, 20 ns, Metal2–Metal4, 12 threads,
experimental Metal2 reservation 0.4 and all timing/electrical/physical gates.
Production `src/config.json` is unchanged. Start from official global routing;
skip only `OpenROAD.ResizerTimingPostGRT` so estimated optimization does not
undo this controlled ECO. Routing, antenna repair, RCX, all-corner extracted
STA, IR-drop reporting, Magic/KLayout DRC, LVS and GDS stages remain enabled.
An isolated unchanged pinned Tiny Tapeout precheck is queued after the flow,
with explicit GDS hash, dependency versions and reports in the trial directory.
No passing repaired timing or signoff result exists yet. No commit, push,
constraint relaxation, original evidence deletion or phase advance occurred.

At **00:40:58 IST**, the trial stopped in `OpenROAD.GlobalRouting` with
GRT-0116 after 50 extra iterations. Only 159 nets were routed (67 changed
original nets plus 92 added output nets); existing raw wires consumed routing
resources. Residual overflow was Metal2 36, Metal3 458, Metal4 31, total
525. No detailed routing, fresh RCX/STA, GDS or physical signoff was reached.
The queued precheck wrapper refused to run because final GDS does not exist;
its exit 1 is an unmet prerequisite, not a measured precheck violation.
The failed trial and completion record are preserved. Diagnose exact global
congestion regions before selecting any neighbouring route release; do not
relax `GRT_ALLOW_CONGESTION=false` or timing constraints to bypass the failure.

## 2026-10-17 — Release measured congestion neighbours in a separate ECO trial

Reproduced the failed ECO GRT with the official I/O/library/constraint Tcl
environment and the same 12 threads: exact overflow again 36/458/31,
total 525. Its geometric report contains 519 markers summing to 525 overflow
units. An earlier typical-only diagnostic gave a different route; only the
official-environment reproduction is used for route selection. Reports are
preserved under the failed trial's `congestion-diagnostic-official/` directory.

Mapped those 7.2 um gcells to the retained directional wire geometry:
Metal3 for horizontal regions, Metal2/Metal4 for vertical regions. There
are 4,081 candidate signal nets. Weighted greedy coverage selected 200
retained nets covering every marker's overflow plus one neighbouring net
of margin. This is an evidence-based routing experiment, not a proof of
zero congestion or a globally minimal net set. Selected route length is
69,545.135 um. Clock and special power routes are excluded. The marker
report SHA256 is
`285584947fecf426f0151e8b77078f1c34ada4735df51af8ba61bcac73fed5e9`.

Prepared `runs/cmos5l-load-isolation-neighbours-20261017` from the verified
ECO candidate, releasing only those additional 200 raw routes. The same
91 buffers, one hold-delay cell, 176 removed decaps, all original signal-cell
placement and topology remain unchanged. Independent verification again
passes; 267 original nets are selected and 50,598 other original raw wire
encodings plus special routes remain exact. Placement validation passes.
The configuration remains identical to the baseline's actual resolved JSON,
including 6x4, exact die, 20 ns and all checking enables; production config
remains unchanged.

Launched the separate official-flow continuation at
**2026-10-17T00:48:25.243992+05:30**, launcher PID **818855**; log
`.local-cmos5l/cmos5l-load-isolation-neighbours-20261017.log`.
It starts at GRT, skips only post-GRT timing optimization, and retains
official routing/antenna repair, extraction, all-corner STA, DRC/LVS/GDS
and queued isolated precheck. A missing GDS is now explicitly recorded as
precheck INCOMPLETE rather than treated as a measured precheck failure.
No repaired extracted result or physical signoff has been established.
No commit, push, RTL change, constraint relaxation or evidence deletion.

At **00:50:26 IST**, the neighbouring-route trial also stopped at official
GRT, exit 2. After 50 extra iterations on 359 nets, residual overflow was
Metal2 95, Metal3 1,378 and Metal4 143: total **1,616**, worse than the
first ECO trial's 525. Precheck is explicitly not run (no final GDS).
This trial did not reach detailed routing, extraction or any repaired
timing measurement. Both failed partial-route trials remain preserved.

The next preparation retains the identical 92-cell ECO and original
signal-cell placement but releases the signal network for official global
routing rather than continuing to select small neighbouring subsets.
The two measured failures justify reconsidering the fixed-route restriction;
they do not prove timing closure or guarantee that a full signal reroute
will route cleanly. Preserve the entire clock tree by tracing from `clk`
through actual clock buffers/inverters, retaining existing clock antenna
diodes, and checking every sequential CLK endpoint. Preserve power special
routes. This is a new script against the verified current baseline, not an
unchanged application of the historical broad-route repair scripts.

## 2026-10-17 — Launch same ECO with full signal reroute and preserved clock tree

Prepared and independently verified
`runs/cmos5l-load-isolation-signal-reroute-20261017` from the original
verified 92-cell ECO candidate. Released 50,311 remaining signal raw routes,
retained all 458 traced clock-tree routes and power special routes, and
checked that all 5,827 sequential CLK endpoints belong to the retained tree.
Existing clock antenna diodes and dummy clock loads are retained. There
are 50,378 selected original nets including the first ECO's 67 modified
nets. The other 487 original route-hash entries, including unconnected
entries and the clock tree, remain identical to the routed baseline.
Signal-cell masters, placement/orientation/status and connectivity modulo
the 92 inserted noninverting cells pass the same independent verification;
zero original signal cells moved. `check_placement -verbose` passes again.

Launched at **2026-10-17T00:54:10.189524+05:30**, launcher PID **822033**;
persistent log
`.local-cmos5l/cmos5l-load-isolation-signal-reroute-20261017.log`.
The separate run preserves exact released-route hashes, traced clock nets,
baseline archive reference, original-cell records and copied preparation
scripts. It retains the exact baseline trial config, 6x4 die, 20 ns,
all-corner checking and all physical checkers. Only post-GRT timing
optimization is skipped to preserve the controlled ECO; routing and antenna
repair remain official. Runner continues through final checks and isolated
Tiny Tapeout precheck, or records an explicit failure/incomplete outcome.
This longer reroute runs in the background. Timing benefit, final routing,
physical signoff and precheck remain unmeasured. Phase 7 stays open.
Production config and RTL are unchanged; no commit, push or evidence deletion.

## 2026-10-18 — Verify reported accidental stop against durable run evidence

The signal-reroute trial has no active OpenROAD/LibreLane process. Its
completion record shows a tool failure at **2026-10-17T01:01:27+05:30**,
flow exit 2, rather than an unfinished background job. Global routing
completed with zero overflow on every layer (50,470 routed nets). Detailed
routing then failed in its initial optimization iteration with `DRT-1231`
pin-access errors, including `_45529_/A1` and branch-lookahead-0 `_591_/A1`.
The log contains 51 distinct affected pins. No repaired extracted timing,
final GDS or precheck result exists; precheck explicitly did not run.

The archived routed baseline and the completed pre-DRT state remain intact.
Do not restart this unchanged trial or overwrite it. Diagnose the failed
pin access against the saved antenna-repaired ODB before selecting a
separate physical repair trial. Phase 7 remains open; no commit or push.

## 2026-10-18 — Resume the ECO from clean global-route guides

Read-only comparison found that 46 of the 51 failed pins are A1 pins on
`sg13cmos5l_a22oi_1`; all 51 retain the baseline placement and pin geometry.
The failed DRT invocation reported zero pins without access during its
pin-access generation, then emitted `DRT-1231` in the first routing iteration.
Saved preferred access points exist for every failed pin. This does not
justify blindly moving cells or changing RTL.

The intervening pre-DRT antenna repair provides a more specific lead. The
zero-overflow GRT checkpoint has no signal raw wires and retains 458 clock
raw routes. `repair_antennas` then warns `GRT-0121` that its routing source
is detailed routing, inserts 124 diodes and four jumpers, and leaves raw
wire encodings on 42,231 signal nets before the official detailed router
has run. The pin-access errors occur after this mixed-route-state operation.
This is a causal hypothesis to test, not yet a proven router fix.

Prepared `runs/cmos5l-load-isolation-grt-to-drt-20261018` using exact copies
of the completed GRT checkpoint. Verified topology, every instance's master,
placement/orientation/status, all 458 clock route encodings and power special
routes against the independently verified ECO preparation. All 5,827 clock
sinks remain present; there are zero raw signal wires in the new input.
ODB SHA256 is
`41fcc17bb3a1bef5a095b14e957a4b817993366b973e2adf206ca1e93a5290bc`.
No further cell or connectivity change is made. All prior artifacts remain.

Launched detached at **2026-10-18T22:04:40.238618+05:30**, launcher PID
**55092**, log `.local-cmos5l/cmos5l-load-isolation-grt-to-drt-20261018.log`.
The official pinned flow starts at `OpenROAD.DetailedRouting`; no subsequent
stage is skipped. The pre-DRT antenna mutations are excluded by selecting
the earlier checkpoint. Official post-DRT antenna checks and up to three
repair rounds remain enabled, followed by extraction, all-corner STA,
electrical checks, full DRC/LVS/GDS and isolated Tiny Tapeout precheck.
Exact baseline resolved configuration, 6x4 die and 20 ns remain unchanged;
experimental 40% Metal2 reservation remains trial-only. Phase 7 is open.
There is no repaired timing/signoff claim and no commit or push.

At the bounded startup reassessment, OpenROAD PID **55524** has completed
pin access and track assignment and is active in DRT optimization iteration
0. The persistent log contains no `DRT-1231` messages so far. At elapsed
3m23s it reports about 1,005% CPU and 2,448,300 KiB RSS. No iteration has
yet completed, so the suspected failure mechanism is not declared solved.
The detached runner continues through the queued official downstream
checks and isolated precheck, or writes explicit completion/failure evidence.

## 2026-10-19 — Verify completed ECO continuation and preserve its limits

The `runs/cmos5l-load-isolation-grt-to-drt-20261018` continuation is complete;
it is not an active job. `COMPLETION.json` records flow exit 2 at
2026-10-19T13:09:47.632537+05:30 after all 31 continuation steps generated
`final/`, and the isolated precheck ran with exit 0. The exact final GDS hash is
`b98ac0b8b74691571704d811b3205423b1c85b26f85b0ae0d20f6337173a27ad`.

Fresh inspection of `final/metrics.json`, the all-corner STA summary and the
corner checks confirms zero setup and hold violations at fast, slow and typical
corners. Worst setup slack is 11.0993937183/0.7791438826/7.9457696005 ns and
worst hold slack is 0.0218828295/0.5948361971/0.2381795939 ns
(fast/slow/typical). Routing DRC, antenna, Magic/KLayout DRC, illegal overlap,
LVS, GDS generation and every listed Tiny Tapeout precheck item pass. The
result is a passing setup/hold and physical/precheck artifact **with the 92-cell
physical ECO**, not an unchanged RTL rebuild.

The same fresh evidence leaves four max-cap violations in every corner; the
slow corner also has 25 max-slew violations. The detailed checks report has
428 max-fanout violations per corner, primarily the protected clock tree, and
the deferred flow failure names max slew/max capacitance. There are 369 raw
unannotated drivers but zero filtered unannotated nets in each corner, so this
is not being treated as extraction incompleteness. Phase 7 remains open: the
current implementation is preserved as a promising but electrically
unfinished baseline, and no commit or push was made. The next step is measured
connectivity/parasitic diagnosis before any new ECO.

## 2026-10-19 — Diagnose the residual extracted nets before selecting a repair

The pinned-flow report and exact final SPEF were parsed read-only against the
final netlist and DEF. A fresh official OpenROAD/STA replay was not possible in
this continuation container because `docker`, `openroad` and `sta` are absent;
the existing official report is therefore retained as the authoritative timing
measurement, while the new diagnosis records that replay gap explicitly.

The four current max-cap drivers are `fanout4867/X`, `fanout4908/X`,
`fanout5005/X` and `fanout513/X`, all `sg13cmos5l_buf_1` outputs with the
matched 0.300 pF limit. Their slow extracted caps are 0.335588, 0.324089,
0.354047 and 0.336695 pF respectively. Their exact sink groups, antenna-cell
counts, locations, DEF wire lengths, SPEF wire capacitance/resistance and
per-corner library pin capacitances are in
`.local-cmos5l/extracted-diagnosis-20261019-v2/diagnosis.json`. The baseline
comparison shows the ECO changed topology and routing materially: for example,
`net513` rose from 0.192518 pF SPEF total capacitance to 0.325768 pF, while
`net5005` stayed near its baseline total (0.343412 to 0.342671 pF) but now has
three `eco_load_*` sinks. This points to actual distributed loading/routing and
cell-limit interaction, not an RTL functional cause or a generic extraction
failure.

The 25 slow-corner max-slew pins collapse to only **four** actual nets:
`_06642_`, `_15404_`, `_22175_` and `_24175_`. The groups have 3, 3, 10 and 9
reported pins respectively, with driver masters `nor2b_1`, `nor4_1`, `nand2_1`
and `nand2_1`; the JSON includes sink grouping, locations, SPEF parasitics,
corner input capacitances and available timing-path participation. The
slow-corner max slew still reaches 2.630991 ns against 2.507400 ns.

The separate fanout audit found 428 violations in every corner: 392 clock-tree
instances and 36 signal/ECO instances by naming classification. Every report
row uses limit 8, while the resolved SDC and Liberty defaults expose a 10-versus-
8 constraint interaction; this constraint interaction is recorded, not silently
dismissed. Clock examples remain protected and no clock-tree repair was
attempted. The local signoff auditor was run in extracted-only and full modes;
both exit 1 for measured slew/cap failures and report missing
`design__power_grid_violation__count`/`design__die__bbox` provenance metrics,
with full mode additionally noting the deferred max-slew/max-cap checker stages.

No new physical trial was launched: the evidence justifies investigating legal
`BUF_2`/`BUF_4` sizing or placement/wire partitioning on the measured drivers,
but the official OpenROAD environment is unavailable here. Phase 7 stays open;
the October 19 archive remains the rollback point, and no RTL, production
configuration, commit or push changed.

## 2026-10-19 — Bound the submission-reproducibility question

Read-only inspection of the pinned official `ihp-cmos5l` action, local
`tt-support-tools` implementation and Tiny Tapeout submission/local-hardening
guides confirms that the hosted workflow builds `runs/wokwi` from checked-out
RTL/configuration, then creates `tt_submission` from that run. Its precheck and
gate-level jobs download that generated artifact. Nothing in the inspected
workflow consumes `runs/cmos5l-load-isolation-grt-to-drt-20261018` or an
externally prepared ODB/GDS.

The exact local GDS is therefore locally precheck-compatible but not yet shown
to be reproducible through the existing hosted action or accepted as a custom
artifact. `submission-compatibility-20261019.md` records the evidence and the
three concrete options without contacting Tiny Tapeout or changing workflow
configuration. The standard hosted RTL path remains distinct from the exact
local ECO path; neither is called final submission closure.

## 2026-10-19 — Resume with local checks and confirm the physical-tool boundary

The next-step environment check found no `rtk`, `tt/tt_tool.py`, Docker runtime,
OpenROAD, STA, Magic or KLayout. The generic host tools needed by the repository's
dependency-free verification were also absent, so Debian `iverilog`, Verilator and
Yosys packages were installed in the container only; no repository source or
production configuration was changed.

With those generic tools present, the host compiler suite (30 tests), all five
Phase 6 demos, the standalone RTL benches through `program_runtime_tb`, the Phase
5 top-level bench, the Phase 4 smoke bench, generic Yosys synthesis and the three
topology/equivalence checks pass. The complete `bash scripts/local-verify.sh`
still stops at the runtime-equivalence miter because Debian Icarus 11.0 aborts in
`vvp` with its internal `vthread.cc:900` `of_AND` assertion; this is a simulator
abort, not a reported RTL mismatch. Verilator 5.006 also rejects the repository's
`WIDTHTRUNC` lint pragma as an unknown warning code, so strict Verilator lint was
not claimed.

No physical repair was launched. The latest archived ECO remains the rollback
point, and the next real hardening step still requires the pinned official Docker/
LibreLane/OpenROAD/STA environment before any new ECO or signoff claim.

## 2026-10-19 — Prepare a small residual electrical sizing trial on the original host

The current host again exposes the original pinned Docker/LibreLane tools.
The existing October 18/19 archive verifies successfully, so preservation and
diagnosis are reused rather than repeated. A fresh read-only extracted replay
with the matching OpenROAD version reproduces all six baseline setup/hold
slacks exactly. The four cap drivers and four slew drivers all have stronger
matched library variants. Replacing these eight masters in memory clears
the reported slew/cap failures on the old wires without changing the reported
worst setup/hold slack; this is a sizing screen, not fresh physical closure.

The new separate `runs/cmos5l-residual-sizing-20261019` preparation changes
only those eight driver masters and their legal local placements. It removes
13 overlapping physical-only filler/decap instances and clears 21 signal
routes connected to changed pins. The largest target displacement is 15.66 um.
All other cell attributes/connectivity, clock and unselected signal wire
encodings, route guides and power special routes pass invariant comparisons
before and after ODB serialization. The official placement check passes and
fresh powered/unpowered netlists contain the intended masters. Preparation
initially stopped before writing a trial due to Python wrapper-object identity;
comparing instance names fixed the slot accounting, with the source untouched.

The next trial uses the exact previous resolved configuration, keeps the
dedicated hold protection, 6x4 and 20 ns, starts at official detailed routing,
and retains its antenna repair and every later verification stage. All input
STA/signoff metrics and extracted views are excluded so they cannot masquerade
as new results. Electrical acceptance, the max-fanout audit, submission
reproducibility and Phase 7 remain open. No commit or push.

The residual-sizing trial launched detached at 23:01:52 IST (PID 4126892)
and reached detailed-routing pin access. Its runner queues the complete
downstream flow and isolated precheck, followed by a durable completion
record. No new routed electrical result is claimed at this startup checkpoint.

## 2026-10-20 — Complete residual electrical repair and preserve the passing result

`cmos5l-residual-sizing-20261019` completed at 01:18:28 IST with flow and
isolated Tiny Tapeout precheck exit codes both zero. Fresh extracted setup/hold
slacks are fast +11.099394/+0.024949 ns, slow +0.780616/+0.597973 ns and
typical +7.946536/+0.241320 ns. Every corner has zero setup, hold, slew and
cap violations. Routing, antenna, Magic/KLayout DRC and LVS report zero errors;
final GDS is generated. These results include the physical ECO at 20 ns and 6x4.

The user authorized preservation and disk cleanup. The preservation job writes
`.local-cmos5l/preserved-20261020-residual-sizing`, with the final views,
reports, preparation scripts, configuration, provenance, per-file hashes and
restore instructions. Router snapshot directories are compressed individually;
every tar member is hash-verified before its expanded directory is removed.
Final views, reports, prior evidence and working-tree changes remain preserved.
`COMPACTION.json` records completed replacements and reclaimed bytes.

The standalone audit still lacks power-grid-count and die-bbox schema evidence;
this was not established to be only a packaging issue. The separate max-fanout
classification and hosted submission reproducibility also remain open. Phase 7
is not declared complete. No commit or push.

Preservation and compaction completed successfully: 661 passing-result archive
members were verified (archive SHA256
`e40b6a6cb0cc1628587daeb5846057a1c7a6c21d4c08297b3e7bae2a0a82347d`).
Thirteen router snapshot directories and four sets of loose iteration ODBs
were replaced by verified lossless archives, reclaiming 25,417,392,012 bytes
(23.67 GiB) before the new 417 MiB preservation archive overhead. Filesystem
free space increased from approximately 46 GiB to 69 GiB. Expanded final
artifacts and reports remain present. Restore instructions and both compaction
inventories are in the new preservation directory.

## 2026-10-20 — Recheck submission lineage, fanout applicability and audit boundary

The preserved residual-sizing boundary was reverified: the completion record
still reports flow exit 0 and precheck exit 0, the archive SHA-256 remains
`e40b6a6cb0cc1628587daeb5846057a1c7a6c21d4c08297b3e7bae2a0a82347d`, and no
physical job is active. The repository remains intentionally dirty; no reset,
commit or push was performed.

Read-only inspection of the pinned `ihp-cmos5l` action, `tt-support-tools`
`project.py`, and current Tiny Tapeout local-hardening/submission guides confirms
that the supported route is source-driven: checkout -> pinned GDS action ->
`runs/wokwi/final` -> official `tt_submission` -> portal revision. The action
recreates `runs/wokwi`, and `create_tt_submission()` has no local ODB/GDS input.
The exact post-synthesis ECO therefore remains locally preserved but not
established as a supported hosted artifact. `submission-compatibility-20261019.md`
now records the recommendation and the concrete local verification helpers;
the remote workflow was not changed.

The current residual run's three `checks.rpt` files were parsed directly. All
corners have the identical 428-row set at report limit 8: 392 generated CTS
clock rows, 11 physical-ECO signal rows, and 25 regular signal rows. The
resolved SDC records max fanout 10 while the matched Liberty default is 8, so
the classification is **APPLICABLE_UNRESOLVED**, not suppressed and not a pass.
No clock tree or constraint was modified.

The final DEF independently records the required die rectangle, and the IR-drop
report says both VPWR and VGND shapes are connected with low measured drops, but
the final run has no fresh `design__power_grid_violation__count` or
`design__die__bbox` metric. The new pinned-image read-only probe was prepared
and dry-run checked, then attempted; it could not execute because this
continuation container has no Docker daemon (`docker` exit 125). The standalone
physical auditor therefore correctly remains INCOMPLETE for those two metrics.
No new costly physical trial was launched.

## 2026-10-20 — Close grid evidence and prepare a source-driven repair candidate

This host has Docker server 29.6.2 and the exact pinned LibreLane image. The
previous environment limitation is superseded. Rechecked the residual run's
0/0 completion record and the preserved archive SHA256; both match. A read-only
OpenROAD probe of the final ODB confirms the fixed die bounds and connected
VPWR/VGND with zero grid errors, without changing its hash
`e06c967255735b3d506523d54af13b8f2c4cecfdab98976d0223029c13cd7d7e`.
The supplement and retained transcript/provenance are in
`.local-cmos5l/grid-probe-residual-20261020-recorded.json` and its `.evidence`
directory. With this bound supplement, the unchanged standalone auditor returns
PASS. Negative checks confirm that absent evidence still yields INCOMPLETE and
a mismatched ODB hash yields FAIL; results are in
`.local-cmos5l/audit-verification-20261020.json`.

Pinned OpenDB independently maps the current fanout findings to 392 CLOCK nets
and 36 SIGNAL nets (11 ECO, 25 other). The hash-bound classification is in
`.local-cmos5l/fanout-applicability-20261020-odb.json`. Exact pinned OpenSTA
source explains why Liberty's limit 8 remains tighter than SDC 10. Exact pinned
OpenROAD source excludes clocks from ordinary signal repair; that is not a
waiver of the STA clock findings. All 428 findings remain applicable/unresolved.

Investigation identified a smaller source-driven candidate than translating
the physical ECO into RTL: enable the existing official
`RUN_POST_GRT_DESIGN_REPAIR` stage, currently disabled in the baseline. The
stage repairs signal fanout/slew/cap with global-route parasitics and its default
10% slew/cap margins, legalizes, and reroutes globally before later timing and
antenna steps. This is an experiment, not proof of final closure or exact-GDS
reproduction. It does not repair the CTS findings automatically.

`scripts/prepare-submission-rebuild.py` now prepares a separate source snapshot,
regenerates user/merged config using pinned tt-support-tools, and validates the
Classic configuration inside the pinned image without running steps. The first
preparation lacked the venv PATH for `yowasp-yosys`; fixed the wrapper and kept
the failed directory. Separate v2/v3 preparations pass. The v3 review bundle
retains production routing reservations (Metal2 0.3), 6x4 and 20 ns; its sole
proposed production-option change is post-GRT design repair. No RTL changed.

The bundle also contains `gds.workflow-proposal.yaml`, proposing the exact
current official action commit, supported tools-ref pin, LibreLane version and
verified image override. The actual `.github/workflows/gds.yaml` was not edited.
Official action/tool branch heads and the exact action's pinned PDK installer
were checked live. The supported route still rebuilds from source and packages
`runs/wokwi/final`; exact archived ECO acceptance is unestablished.

`submission-compatibility-20261019.md` records the candidate, evidence, limits
and required next-run proof. A future approved run must use a separate real
source checkout, start at RTL, retain all checks, and produce a coherent official
artifact. No costly physical run, production-config edit, workflow edit, contact,
commit or push occurred. Phase 7 and submission readiness remain open.

## 2026-10-20 — Launch the approved source-driven repair experiment

Hausen approved running the prepared one-option experiment. Created a separate
local clone under
`.local-cmos5l/submission-source-repair-run-20261020/project`, copied the live
tracked inputs with per-file hashes, and enabled only official post-GRT design
repair. The production configuration, workflows, completed runs and preserved
archives remain unchanged; no commit or push was made.

Fresh verification passes 30 host/compiler tests, all five Phase 6 demos,
standalone RTL benches, Phase 4 smoke, lint, generic synthesis, and descriptor,
branch and event topology/equivalence checks. Pinned Icarus 13.0 internally
aborted on the runtime-equivalence miter; the unchanged miter passes with native
Verilator 5.046 for 260 cycles, including 54 simultaneous/deferred events and
160 timeout fires. Both results and source hashes are retained. Cocotb and the
new physical netlist's GL test remain separate; neither is implied by this gate.

The first physical CLI attempt found that `--force-run-dir` requires its empty
directory to exist and exited before synthesis. Corrected the wrapper, retained
that failure, and launched the official pinned Classic flow from RTL at
13:57:49 IST (launcher 279980, runner 279981). It reached Yosys synthesis. The
job is detached; `STATUS.json`, `runner-v3.log` and `rtl-to-grt-v3.log` are in
the trial directory. Original launcher scripts and failed logs remain present.

The job stops at the final pre-DRT mid-PNR STA checkpoint, runs separate official
all-corner estimated screens, and checks signal/clock fanout using the checkpoint
ODB. It advances into detailed routing only if all estimated setup/hold slacks
are nonnegative, slew/cap counts are zero, and signal fanout is clear. Otherwise
it stops with evidence for diagnosis. The 392 historical clock findings are not
waived. If it advances, all downstream extraction and physical checks remain
enabled, followed by isolated precheck and grid/audit checks. No estimated
checkpoint is called signoff, and Phase 7/submission readiness remain open.

## 2026-10-20 — Source-driven trial stops at the fanout checkpoint

The fresh source-driven flow reached its pre-detailed-routing checkpoint with
exit 0. All three diagnostic STA steps completed, but the wrapper failed when
serializing LibreLane Decimal metrics. Recovered the already-written official
state files with a separate helper; no synthesis, placement or STA rerun was
needed. The original failure log remains intact.

Estimated setup/hold worst slacks are fast 11.1515/0.082339 ns, slow
4.03881/0.622125 ns and typical 9.80324/0.280391 ns. Setup/hold violation counts
and TNS, slew and capacitance violation counts are zero in each diagnostic
corner. These are intermediate estimates, not fresh extracted signoff.

Pinned OpenDB classification finds 416 fanout findings per corner: 392 clock
and 24 signal, with signal fanouts 9–13 against limit 8. The agreed signal-fanout
gate therefore fails. Detailed routing was not launched. The one-option
post-GRT repair candidate is insufficient for this gate; the original passing
ECO remains preserved and production configuration remains unchanged. Next
work must trace the 24 signal nets through repair and subsequent timing steps
before proposing another physical change. Clock applicability remains open.

## 2026-10-20 — Trace diode-driven fanout and test official stage insertion

Read the saved ODBs with pinned OpenROAD. All 24 reported signal nets have at
most eight loads through stage 42; stage 43 antenna repair adds 77 diode pins
across them, producing fanouts 9–13. Subsequent timing repair preserves those
connections. The separate 392 clock findings originate at CTS: BUF8 drivers
with 11–18 sinks, no diode sinks, and unchanged connectivity thereafter.

Verified a supported source integration mechanism: Tiny Tapeout preserves
`meta.substituting_steps` through config generation, and the pinned LibreLane CLI
can insert an existing official step after antenna repair. Extended
`scripts/prepare-submission-rebuild.py` with `--post-antenna-repair` and validated
the resulting 81-step flow, preserving all 80 existing steps in order. Also
excluded ignored historical netlists from review-bundle source copies. The
review bundle contains the 14 declared RTL files. No production config or actual
workflow changed.

Ran two separately stored, 600-second-bounded checkpoint diagnostics, without
detailed routing. Extra official design repair inserts 29 buffers in 26 nets
and clears signal fanout, but the following antenna check reports 103 nets and
114 pins (parent checkpoint had one net/pin). One extra official antenna-repair
pass adds 138 diodes, clears antenna findings, and reintroduces 16 signal-fanout
findings per corner. All diagnostic corners retain nonnegative estimated
setup/hold slack, zero TNS/violations and zero slew/cap findings. Neither
diagnostic is extracted signoff or a full source rebuild.

The evidence and reviewable configuration mechanism are recorded in
`submission-repair-diagnosis-20261020.md`. Both diagnostic jobs completed; no
full rebuild is running. Repeating alternating repairs blindly is not a
solution. Simultaneous antenna/signal-fanout closure and a separate measured CTS
investigation are needed before another full RTL-to-GDS run. Reran the unchanged
physical auditor on the preserved ECO with the grid supplement: PASS. Its
fanout and source/submission boundaries remain open. No commit, push or
submission; Phase 7 is not declared complete.

## 2026-10-20 — Screen measured CTS and coupled-repair hypotheses

Continued the authorized local investigation with two separate, detached,
600-second-bounded checkpoint diagnostics. No full RTL-to-GDS run or detailed
routing is launched by either helper.

At 17:02:44 IST, launched
`.local-cmos5l/submission-cts8-screen-20261020`, changing only the supported
`CTS_SINK_CLUSTERING_SIZE` to 8 on the saved stage-34 pre-CTS checkpoint. The
parent functional input/log hashes are reverified before running official CTS,
post-CTS timing repair and three estimated corner screens. The CTS report
initially shows maximum fanout eight. Its post-CTS instance area is 645709 µm²
versus 637408 µm² for the parent CTS checkpoint; downstream timing repair and
final report classification are still required to assess it. Production clocks,
constraints and configuration remain unchanged.

At 17:04:23 IST, launched
`.local-cmos5l/submission-coupled-repair-screen-20261020`, starting from the saved
16-signal-finding, antenna-clean diagnostic checkpoint. It allows at most three
additional rounds of official design repair, timing repair, antenna repair and
all-corner estimated checks. Each round binds report pins to actual ODB net
types. It stops at simultaneous closure, a nondecreasing signal residual,
timing/electrical failure, an antenna residual, or the three-round bound. This
tests whether the measured 24-to-16 improvement continues; it does not assume
that alternating repairs converge.

Each new directory contains copied launch scripts and their hashes, durable
logs, a status file and initial-state provenance. Both use the pinned image as
user 1000:1000, with parent evidence mounted read-only. No RTL, production
configuration, remote workflow, preserved archive, commit or push changed.

## 2026-10-20 — CTS screens pass; coupled repair reaches its stopping rule

Cluster size eight reduces the 392 clock findings to four internal branches,
each with 16 loads. Its all-corner placement-estimated timing/electrical checks
pass, with post-CTS-timing cell area 749369 µm². A separate test adds supported
100 µm buffer spacing; all three reports then have zero fanout findings, zero
setup/hold violations/TNS and zero slew/cap findings. Placement is legal. Cell
area is 752397 µm² versus the original 740872 µm², about 1.56% higher. Fast,
slow and typical setup/hold slacks are 11.1749/0.0981269,
4.61867/0.59181 and 10.1721/0.27646 ns. These remain pre-routing estimates.

The paired signal/antenna experiment records residuals 16 → 10 → 11 per corner,
with antenna and estimated timing/electrical checks passing. It stops after
round two because the residual grows. It does not use the third allowed round
or launch detailed routing. Repeating that sequence is not justified as a
closing source configuration.

Prepared and pinned-validated the CTS configuration review bundle using the
extended `scripts/prepare-submission-rebuild.py`. Launched a new bounded
checkpoint continuation in `.local-cmos5l/submission-cts8-grt-screen-20261020`:
the exact official CLI carries the CTS candidate through GlobalRouting to
STAMidPNR-3, followed by fresh antenna and independent corner screens. It must
measure whether routing/antenna stages preserve the zero-clock-fanout result.
This is not a fresh RTL rebuild or a final extracted result; no DRT is enabled.

Also verified the pinned image's official declarative ECO buffer/diode steps and
their documented config-level integration. They can express individual-pin
buffer/diode insertions, but do not reproduce arbitrary load grouping, sizing,
or the archived ECO automatically. No targeted ECO list was applied. Updated
`submission-repair-diagnosis-20261020.md` with metrics, evidence and limits.
Production config/workflows and preserved results remain intact. No commit,
push or submission; Phase 7 remains open.

## 2026-10-20 — Verify completed CTS-to-GRT result and stale antenna boundary

The bounded CTS candidate continuation finished at 17:15:37 IST, exit 0. Pinned
OpenDB classification confirms zero clock findings throughout the saved GRT
stages, but 21 signal-fanout findings per corner after antenna insertion. Fresh
post-timing antenna checking reports 102 net/108 pin violations. Estimated
fast/slow/typical setup/hold slacks are 11.1324/0.0908803,
4.01823/0.619508 and 9.79454/0.276734 ns; setup/hold counts/TNS, slew and cap
remain zero. Cell area is 753856 µm², utilization 0.835374. These are GRT
estimates, not extracted signoff or a new source-to-GDS pass.

Read-only checkpoint lineage proves that all 21 signal nets are compliant
before antenna insertion and receive diode loads that raise their fanout to
9–15. Their connectivity remains unchanged through timing repair. The antenna
step checks clean, but the next timing step reruns global routing and inherits
that zero metric. A fresh check of its actual output ODB finds the 102/108
residual. This identifies why checking only the saved metric would hide a gate.

Recorded classification and lineage in the completed trial, and updated
`submission-repair-diagnosis-20261020.md`. The next justified work is a finite
pin-specific signal/diode repair proposal, evaluated with simultaneous fresh
antenna and fanout checks after rerouting. No new physical run was started;
production config/workflow hashes remain unchanged. The preserved passing run
still records flow/precheck exit zero. Phase 7/submission readiness remain open;
no commit, push or submission.

## 2026-10-20 — Custom GDS package after Jane Street approval

Hausen supplied Jane Street's acceptance of local GDS with matching LEF/Verilog,
build evidence and a passing Tiny Tapeout precheck, then requested implementation.
The current CMOS5L action branch already contains custom_gds and the associated
precheck/GL PDK installer, although the analog template points at the older PDK.
This supersedes the earlier need for hosted RTL reproduction solely for routing
the submission.

Prepared `submission/` with exact preserved GDS/LEF/netlists, physical stub, SDC,
full compressed stage reports, original ECO scripts, archived-source snapshots
and tool/PDK provenance. The physical auditor re-passed with the hash-bound grid
supplement. Package checks validate every payload hash, fixed die/clock, and
LEF/stub/netlist interfaces. The workflow now packages those files through the
pinned official custom GDS action while retaining precheck and GL. A readiness
job fails on unresolved fanout; artifact upload alone cannot mark it ready.

The first isolated GL attempt lacked cocotb. After setting up a separate test
environment, the pinned IHP timing models produced unknowns because Icarus does
not drive their timing-check delayed signals. Generated a separate zero-delay
model copy, preserving PDK originals, and all six UART/I2C/SPI tests passed on
the matching packaged netlist. The final log/XML and model/input hashes are
retained in the package. Fresh unchanged Tiny Tapeout precheck is running on
copied package artifacts in `.local-cmos5l/custom-gds-validation-20261020`.

Fanout repair remains separate. BUF_4 and BUF_2 placement plans bounded at 50 um
stopped in a dense edge region. A BUF_2 plan bounded at 100 um placed 955 buffers
in former physical-only filler/decap space, retaining existing logic placements.
Connectivity modulo buffers and unselected raw-wire hashes passed; all structural
loads are at most eight. Official placement checking passed. The first timing
wrapper hit a LibreLane State path-type error; a fresh v2 wrapper corrects that
and runs all-corner estimated timing. The candidate has no routing/extraction or
signoff claim and does not replace the preserved GDS. Phase 7 remains open; no
push or portal submission occurred.


## 2026-10-20 — Fanout repair routing boundary

The 955-buffer split passed placement and estimated all-corner checks but failed incremental GRT (1,717 overflow). A 616-buffer clock-clone ECO with strong upper drivers and four measured D-pin delays also passed those estimates but failed incremental GRT (1,355 overflow). A separate fresh-route diagnostic on the same placement routed all 51,548 nets with zero overflow at unchanged reservations. The corrected read-only recheck proves all non-wire source invariants and GRT invariants; it finds two fast hold violations and 77 antenna nets, with zero all-corner fanout/slew/cap findings. Original failing wrapper logs are retained. Added two measured endpoint delay cells and started a bounded official GRT/antenna-repair/fresh-check screen. No detailed routing or package promotion yet. See submission-repair-diagnosis-20261020.md for exact paths and numbers. The original GDS remains untouched; Phase 7 is open.


## 2026-10-20 — Package precheck passed; physical ECO remains separate

The copied exact-GDS Tiny Tapeout precheck completed at 21:17:03 IST, exit 0. Collected its unchanged full reports and input hashes. All 277 payload hashes and staged byte identities pass. Local commits 5cc11e2 (Icarus functional model) and ee3a34f (preserved custom GDS package/workflow) retain the explicit 428-fanout readiness block. Nothing pushed or submitted. Original build lineage is preserved independently of the packaging commits.

Further isolated physical screens: two measured delay cells clear fresh-route hold, and antenna repair clears antenna but adds 16 signal-fanout findings. A targeted logic-load split reduces that to 14 after rerouting/antenna. An invariant check exposes original-cell movement during official antenna legalization; connectivity and masters remain unchanged, final placement is legal, and movements are recorded rather than claiming fixed placement. The pinned antenna-repair contract requires fillers removed first; subsequent experiments remove only physical fillers/decaps before antenna repair and retain standard post-DRT FillInsertion. That correction produces seven fanout findings and five small fast hold violations, with zero antenna nets. A further candidate adds 21 spatial signal buffers (groups at most four, leaving diode headroom) and five measured D-pin delay cells, with original cells unchanged by the manual ECO. The bounded headroom screen and its gate-aware continuation use new directories and stop at failed checks. No candidate replaces the preserved package on estimates.


## 2026-10-20 — Simultaneous routed-estimate closure before DRT

The headroom-only reroute worsened seven fanout findings to ten, so that sequence stopped. Restarted incremental routing failed; its no-change restoration control itself reported 3,661 overflow despite exit zero. Do not infer clean routing from inherited metrics or command completion. A new bounded in-process diagnostic keeps fresh GRT, antenna repair and fanout edits in one OpenROAD process. It repairs ten findings with 20 spatial buffers in one iteration, preserving source logical connectivity modulo buffers. Both explicit final congestion reports are zero, with no tool errors. Independent placement/invariants, fresh antenna and three-corner STA pass. Estimated fast/slow/typical setup/hold slacks are 11.193/0.0140806, 3.8794/0.455775 and 9.6804/0.169770 ns; all setup/hold counts/TNS and fanout/slew/cap counts are zero. Source ODB SHA is bc251c02a962f3693dfd6159e06fe75c0758e3e216e8a550e93a5edfb6aad3b3.

The gated continuation verifies actual GRT log overflow, all fresh checks, exact checkpoint identity and unchanged clock/die/reservations before DRT. Its first CLI invocation rejects a missing --force-run-dir directory before physical execution. The v2 launcher exclusively creates each new directory and then starts the official pinned flow from DetailedRouting through fresh RCX/STA. Job: .local-cmos5l/custom-gds-coupled-signoff-job-v2-20261020. No estimates replace submission/ or claim final signoff. The preserved package remains unchanged.


## 2026-10-20 — Detached verification and guarded package completion

Detailed routing is running with 12 threads; its first pass reports 20 percent complete with zero violations so far, which is not final DRC closure. The existing original package still passes its 277 hashes, exact-GDS precheck and six GL tests. The detached physical continuation stops at the first failed extracted/signoff/precheck/GL gate. A separate guarded finisher waits for that complete result, prepares a new package with full actual ECO lineage, requires strict readiness and byte identity, preserves the original package in Git history and a local backup, then commits only the verified package and its packaging helpers. It never pushes or submits. A failed-job negative test stops before promotion and leaves submission/ unchanged. The worker also stops if the package, tools or index change while work runs. Active finisher status: .local-cmos5l/custom-gds-coupled-package-job-20261020/STATUS.json. Active physical status: .local-cmos5l/custom-gds-coupled-signoff-job-v2-20261020/STATUS.json. Full candidate verification and packaging remain pending.

## 2026-10-21 — Conservative repository cleanup

At Hausen's request, cleaned only repository-local disposable files before further
work. Archived and read-back SHA256-verified 146 intermediate ODB/DEF/SPEF/SDF/GDS/
Magic views from four explicitly inactive historical trees, then removed their
expanded copies. Removed 55 generated Python-bytecode/simulator-build files.
Net logical space reclaimed is 2,564,544,914 bytes (about 2.39 GiB), after retaining
the recovery archives. The audit and restore instructions are in
`.local-cmos5l/cleanup-20261021/`. One root-owned historical checkpoint needed a
narrowly mounted existing tool container to remove only its 51 verified copies.

The original submission package, residual-sizing run/final views, previous recovery
archives, all reports/logs/configurations, source changes, ECO scripts, PDK and
pinned environments remain intact. Both original GDS copies and the preserved
passing-result archive matched their recorded hashes before cleanup. A host-level
process check found the repair still active; the earlier stopped-process conclusion
came from a restricted process view and was incorrect. Its current run and routing
snapshots were excluded from cleanup. No new physical run, package promotion, push
or submission was initiated by this cleanup.

## 2026-10-22 — Fanout-repair routing plateau

At 10:09 IST, the retry3 OpenROAD process remained active after about 34 hours,
using approximately eight CPU cores. Completed routing iterations 56 and 57
produced byte-identical reports with 972 findings: 720 shorts and 252 spacing
violations, predominantly on Metal2. Iteration 58 had reached 90 percent after
6 hours 38 minutes without reducing the count. This is an observed routing
plateau, not evidence of successful closure or a dead process. Only 47 findings
explicitly name ECO nets; that naming alone does not establish the root cause.
No fresh extracted timing or final signoff result exists for this candidate.
The next engineering step is diagnosis of recurring net geometry from preserved
reports/checkpoints before another routing experiment. The original submission
package remains unchanged, and the applicability of its fanout findings still
requires Tiny Tapeout/IHP disposition. No process was stopped or restarted.

## 2026-10-22 — Trace the plateau to actual route geometry

Refreshed host/container evidence: retry3 remains active at about 34 hours
23 minutes and roughly 7.8 cores, with the log still at iteration 58 and 972
findings. Preserved hash-verified copies of checkpoints 56/57, reports and run
inputs before experimenting. Decoded nearby geometry is unchanged at all 972
reported locations. An independent local DRC check reproduces the first four
Metal2 shorts between net1199 and net1421. These are routed wires created after
the GRT input, rather than inherited fixed signal wires.

Two detached, bounded one-jog diagnostics lift a 0.96 um net1199 segment to
Metal3 with different via orientations. Both remove the four original markers
but introduce new landing-spacing failures and a short to the occupied net761
Metal3 track; both are rejected. The local count changes from 9 to 10 and 8,
respectively, illustrating why a smaller count alone is insufficient. A bounded
obstacle search supports investigating those three nets together, but does not
prove a legal correction or explain every remaining cluster. Exact geometry,
hashes, rejected scripts/results and the proposed local repair scope are in
submission-routing-diagnosis-20261022.md and its referenced evidence directories.

The old packaging plan still targets v2. Host-visible inspection finds no live
finisher; its waiting status is stale, while retry3's continuation remains live.
Original package verification again passes 277 hashes; strict readiness still
fails on 428 fanout findings per corner. Original GDS and recovery archive hashes
match. Actual Tiny Tapeout/IHP fanout disposition remains unresolved and is not
established by the local gate. No active flow was stopped/restarted, and no
package promotion, push, submission or external message occurred. A proven local
patch and fresh complete candidate signoff remain outstanding.

## 2026-10-22 — Bound the local repair and trace occupied corridors

Iteration 58 finished with the same 972 routing findings and a byte-identical
DRC report to 56/57; its distinct ODB and report were preserved with verified
hashes. Retry3 remains live in iteration 59. The host/container snapshot confirms
the original worker and continuation, with no duplicate flow or packaging
finisher. The job stdout log is fresher than the buffered step log.

Correcting the geometry decoder added 11 missing patch-wire rectangles to the
local index (599 shapes). Independent DRC from the earlier two bridge edits is
unaffected, but the initial geometric screens used an incomplete obstacle set.
With the three crossing nets removed, the corrected x=552.000 µm cross section
has just one Metal3 slot (center y=102.050–102.070 µm) and no Metal4 slot.
Full decoding of net1178 traces its Metal4 barrier from y=76.020 to 115.080 µm;
the previously apparent end at 109.620 µm was a segment junction.

The bounded three-net, four-net neighbor, five-net, Metal4-blocker and two
northward-extension searches found no complete jointly reconnected patch.
Ignoring either net628 or net1368 freed paths for the original three, but the
removed neighbor could not also be reconnected by the tested orders. No route
was deleted to hide that problem. These finite, sequential geometric screens
are not proofs of unroutability or substitutes for native DRC/connectivity.
No changed ODB or physical candidate was produced by these searches.

The measured corridors now bound the next native-worker or explicit-patch
investigation; repeating full routing or automatically expanding the region
has no new justification. Evidence and limitations are in
submission-routing-diagnosis-20261022.md and the local diagnostic SUMMARY.json.
The original package again passes 277 hashes, while require-ready correctly
fails on unresolved fanout/disposition. Packaging still points to old v2, not
retry3. RTL, 6×4, 20 ns and the submission fallback were preserved. Phase 7
replacement signoff and Phase 8 acceptance remain incomplete.

## 2026-10-22 — Check the native replay prerequisite

At 2026-10-22T11:33:05.853840+05:30, the original router remained live after35h30m. Iteration59's
intermediate count reached971 at40%; this is not a completed physical result.
Inspection of the pinned native worker command confirms that it needs a
captured worker directory and dump context, which are absent from the inspected
active/preserved directories. A worker replay cannot yet be treated as ready
just because an ODB checkpoint exists. Establish bounded capture first; keep
the original submission package intact and its fanout acceptance unresolved.
No extra routing flow, package promotion or external message was performed.

## 2026-10-22 — Confirm native routing progress independently

The existing router completed iteration 59 at 960 findings, down from 972,
and entered iteration 60. Checkpoint/report copies and hashes were preserved.
The exact report delta has 13 removed markers and one added marker. Read-only
checkpoint comparison found unchanged instances and confirmed the first
crossing's net1199/net1421 raw wires are unchanged, with nine markers retained.

Independent native DRC confirms a different decoder crossing improved from
four shorts to zero local findings through coordinated rerouting and a Metal4
span. The added marker describes an existing net154/net921 short, confirmed
independently in both checkpoints; a narrower overlapping marker increases
the row count without proving a new physical crossing. Do not rollback just
to reduce that count. Preserve the current run and use the genuine repair as
a diagnostic reference. Evidence is in the routing diagnosis report and
.local-cmos5l/drc-iteration59-delta-20261022. No new full route or ODB edit was
performed, and replacement signoff/submission acceptance remain incomplete.


## 2026-10-23 — Preserve routing progress and verify its bound

Preserved checkpoint 63 and reports 59–63 with verified hashes. Completed routing
counts fell 960 → 937 → 919 → 902 → 870. Independent local checks on checkpoint 63
find the earlier native repair still clean and the first stubborn cluster still
at nine findings. The live pass is iteration 64 (70%, provisional 853), about
48 hours into the job. The pinned script confirms a 64-iteration limit per pass,
with possible additional passes during antenna repair. No new route or physical
patch was launched. See submission-routing-diagnosis-20261022.md and the preserved
iteration63 evidence. Next inspect the completed pass and antenna transition;
no candidate signoff or promotion is established. The original GDS remains intact.


## 2026-10-25 — Retry3 ends with measured failure

The four-day retry3 attempt finished and exited 2 on 1,563 routing DRC findings.
Its first pass reached 843, but two antenna repairs/reroutes increased findings
to 1,289 and then 1,563 while antenna fell to zero. Fresh extraction shows setup
passing at FF/TT/SS; FF hold is -0.007974 ns (two violations, TNS -0.014585 ns),
SS has 43 slew findings, capacitance counts are 6/5/5 for FF/TT/SS and fanout is
four per corner. These are diagnostic metrics on invalid routing, not signoff.
No GDS or signoff/precheck was generated for retry3.

Preserved the three pass boundaries and terminal ODB/netlists/SDC/SPEF/checks with
verified hashes. Independent native checking confirms a new 5 nm Metal2 overlap
between net2519 and the _04533_ via enclosure after antenna rerouting. A separate,
detached one-net restoration changed only net2519, preserved instances/connections,
and removed that short; native findings over the net's full route box nevertheless
rose 6 to 19 because surrounding routes changed. Rejected it. No new full flow or
promotion was launched. The completed result is submission-retry3-result-20261025.md.
Original package verification still passes all 277 hashes, fixed 6x4/20 ns and its
recorded precheck; original fanout acceptance remains unresolved. Next work must
validate a specific interacting geometry repair before another hardening attempt.


## 2026-10-25 — Reconcile retained DRC markers with actual final geometry

An exact-geometry guard stopped a planned local jog edit before mutation: the
reported crossing's historical jog was absent from the final ODB. Fresh native
checks find zero findings at both that crossing and the original first cluster.
Full-die checks in fresh processes find 270 markers on both the router's final ODB
and the post-fill ODB used for timing, with identical marker multisets. Pass 0
checks at 841. Actual native routing therefore improved 841 to 270 across antenna
passes; the retained flow reports' increase from 843 to 1,563 did not establish
worsening overall geometry. This corrects the preceding interpretation while
preserving the intermediate pass-1 new-short evidence and failed rollback result.

The fresh final list has 203 shorts and 67 spacing markers. Of the old final
report's exact entries, 1,301 are absent in the fresh list, while eight fresh
entries were absent from the report. These remain real DRC failures, and the
extracted electrical/hold failures remain. No metric, checker or gate was changed.
Evidence and next obligations are in submission-retry3-fresh-drc-20261025.md.
An isolated bridge test targets a real seven-marker Metal2 crossing on net800,
with source/shape/instance/connection invariants and native checks over its full
route area. No new full routing flow was started; the original package is intact.


### Fresh-crossing bridge outcomes

Both bounded net800 layer-lift tests completed and were rejected. The same-track
Metal3 bridge hits net795 and violates via spacing to net1445. Moving it down one
420nm Metal3 track hits _06937_ and violates via spacing to net729. Each removes
seven original markers but adds three (126 to 122 in the complete net route box).
All unrelated wire/shape/instance/connection invariants pass. Preserved both tests
and hashes; no extracted/signoff run was started for either. Next measure actual
local layer and landing occupancy before choosing a coupled detour. The final
unmodified retry3 baseline remains 270 fresh native findings plus its measured
hold/electrical failures; no manual patch is validated or promoted.


## 2026-10-25 — Source-pin correction removes 13 fresh markers

Mapped the actual routed, pin and obstruction geometry around the seven-marker
net800 crossing. The word net's continuous Metal1 source pin Q provides a local
connection between lower and upper branches without lifting net800 into occupied
Metal3. In an isolated copy, retained the lower source via, removed six Metal2
fragments, shortened the upper fragment and added one Via1_XY wholly within the
existing source pin and Metal2 wire footprint. Only the word-net wire changes;
all unrelated wire geometry, cells, placement and terminal connections match.

Native DRC across the entire affected route box falls 29 to 16, and fresh full-die
DRC confirms 270 to 257: the same 13 markers removed, zero added. These include
seven net800 shorts and five shorts plus one spacing marker to net1445. A guarded
target-net geometry graph retains one component containing all four terminals;
fresh native antenna reports zero nets/pins. This establishes a bounded native
repair checkpoint, not extracted timing, full-design LVS or a qualified GDS.
Scripts, artifacts, checks and hashes are preserved in
.local-cmos5l/drc-pin-access-20261025/; details are in
submission-retry3-pin-access-20261025.md.

Read-only maps of the next five-marker crossing and a separate word[869]
crossing show their obvious Metal3 corridors occupied. No trial ODB was made for
either. Do not blindly sweep tracks or rerun the completed retry3 flow. Continue
from measured geometry and retain the original 270-marker baseline alongside
this candidate's 257-marker list. No full hardening/extraction, replacement GDS
or promotion occurred; the candidate still fails Phase 7. The original package
verifies all 277 hashes, and original fanout acceptance remains unresolved.


## 2026-10-25 — Two more bounded repairs reach 242 native findings

Expanded the blocked _03296_/net1337 diagnosis to include special power wires.
A 2.1um VPWR Metal4 strap and net1225 obstruct the apparent Metal4 escape; a finite
read-only route model found no complete local correction, including the proposed
net16359 coupling. This is not a proof that repair is impossible. Preserved that
diagnosis without an ODB edit and mapped nearby current markers with power included.

Straightening four 5nm jogs on net795 changes only that wire and removes eight
native markers with none added: complete route-box DRC is 83 to 75 and full-die
DRC is 257 to 249. Only 250nm² of metal is newly occupied, with 4050nm² removed.
All nine terminals remain geometrically connected, antenna is zero nets/pins,
and unrelated wires/cells/placement/connections match. One net729 short remains.

A separate same-cell B2/Y cluster needs a coupled pin-access correction. Moving
B1's access and using the vacated location for Y clears two shorts/five spacing
markers, but the initial via stack adds a minimum-area violation and is rejected.
An independent variant from the unchanged 249-marker input adds a measured-clear
0.1491um² Metal2 landing against the 0.144um² rule. Its entire affected-route box
checks 25 to 18, and full-die native DRC confirms 249 to 242, seven removed and zero
added. Only the two intended wires change; both retain all terminals in one
component and native antenna remains zero. No Metal1 route, placement, RTL or
constraints change. Details and exact candidate hashes are in
submission-retry3-local-repairs-20261025.md.

The preserved chain is 270 to 257 to 249 to 242, with 28 exact markers removed
and none added cumulatively. This is a native repair checkpoint, not extracted
signoff or a replacement GDS. Current _22723_ interactions are the next mapped
diagnosis target. Phase 7 still fails at 242 native findings; fresh all-corner
timing/electrical and full physical/GDS/precheck qualification remain required.
No completed run was restarted or package promoted. Original fanout acceptance
remains unresolved independently of these candidate repairs.

## 2026-10-26 — Bounded B1 spacing correction; short-count boundary

Continued from the hash-verified 242-marker checkpoint after confirming no running
hardening container. A map including power wires identified a 50 nm Metal2 jog and
an unsuitable landing on _22723_, between _51216_/Y and _51217_/B1. Removing three
jog fragments, extending the retained column and moving Via1_YY 55 nm within the
existing B1 Metal1 pin as Via1_YX provides at least 235 nm Metal2 clearance against
the 210 nm rule. Only _22723_ changes; unrelated routing, instances, placement and
terminal connections remain unchanged. The target retains both terminals and four
vias in one component; fresh native antenna reports zero violating nets/pins.

Fresh full-route native DRC gives 16 to 6, and full-die checking confirms 242 to 232,
with identical ten-marker removals and no additions. Eight removed markers are the
targeted spacing findings. Two are short markers at an unchanged net1337 crossing;
two short markers remain there, so no physical short repair is claimed. The
checker-internal reason for this multiplicity change is unproven. Exact geometry
and claim-boundary evidence is preserved with the candidate. The native chain now
has 38 exact marker removals from 270. These are not independent defect counts.

A read-only bounded corridor search finds no route around the remaining crossing;
this is not an impossibility proof. A leftward net1337 B2 Metal1 shortcut would
hit the existing _41676_/Y pin and was rejected before any mutation. Details,
candidate hash and audit command are in submission-retry3-spacing-20261026.md.
Phase 7 remains incomplete at 232 native markers, with fresh extracted timing and
complete signoff outstanding. Fixed 6x4/20 ns and all prior work/fallback artifacts
are preserved. The original package verifier again passed 277 hashes; original
fanout acceptance remains unresolved. No full flow, package promotion, RTL or
constraint change, submission, push or external message occurred.

## 2026-10-26 — Coupled accesses clear the remaining _22723_ crossing

The earlier no-path model held neighboring accesses fixed. A fresh map of the
232-marker ODB instead identifies a measured three-net correction: move net13997's
A2 access right, shift net1337's B2 via slightly left and change its orientation,
then route _22723_ through the opened Metal2 corridor. Two via Metal1 landings
extend beyond their original pin rectangles while retaining pin overlap; no cell
geometry or placement changes. Exact proposal guards pass before mutation.

Fresh checking of all three complete old/new routes gives 92 to 90 markers, and
full-die checking confirms 232 to 230, the same two target shorts removed and none
added. The crossing geometry actually changes and no marker names _22723_. All
three nets retain their terminal sets and via counts in one component; native
antenna reports zero violating nets/pins. Unrelated wires and all cell/connection
invariants pass. This clears the crossing that remained after the spacing repair,
without reinterpreting that earlier marker multiplicity change as a physical fix.

The candidate and audit are recorded in submission-retry3-coupled-crossing-20261026.md.
Phase 7 remains incomplete at 230 native markers. Fresh extraction and complete
physical/GDS/precheck qualification remain required; no full flow was restarted.
Fixed 6x4/20 ns, RTL, constraints, dirty work and the original package are preserved.
Original fanout acceptance remains unresolved. No promotion or external action.

## 2026-10-26 — Preserve the next _15096_ diagnosis without a blind trial

Mapped the current 230-marker ODB around _15096_/net1445: 994 regular shapes and
three special-wire shapes. This group has one short/five spacing markers against
net1445 and two short markers against _15097_. A direct Metal3 bridge hits net3873;
an immediate Metal4 lift encounters occupied net785, ECO and net589 columns. The
bounded measured fixed-neighbor route model finds no path, which does not prove
impossibility. No track sweep, ODB edit or further candidate was produced. Exact
evidence is in .local-cmos5l/drc-15096-map-20261026/ and the continuation section of
submission-retry3-coupled-crossing-20261026.md. The verified checkpoint remains
230 native markers; Phase 7 and fresh extracted/full signoff remain unmet.

## 2026-10-26 — Measured jog and notch corrections reduce native DRC to 217

Read-only _15011_ mapping rejects the direct Y-access Metal2 and C-access Metal3
proposals against measured net11832/ECO occupancy; no ODB edit was made there.
The _15096_ pin reinspection identifies _41706_/B and /C as the two input nets;
its fixed-neighbor no-path result remains bounded, not an impossibility proof.

Mapped nineteen fresh same-net-marker windows from the 230-marker checkpoint,
including 812 regular and eleven special-wire shapes. Three independent trials
preserve the same 230-marker source. The first reaches 219 markers but adds one
selector spacing marker and is explicitly rejected. An exact selector notch fill
reaches 218 with twelve removed and none added; its net2114 loop cleanup is
ineffective. The preferred independent trial retains net2114's original segments
and fills its measured 5 by 175 nm notch. Fresh full-die native checking confirms
230 to 217, thirteen exact markers removed and none added. Against original270,
53 markers are removed and none added; these are marker counts, not defect counts.

Only seven intended wires change. Original vias/RECT paths, unrelated wires and
all cell/placement/connection invariants pass. Every target retains its terminals
and via count in one geometric component; native antenna reports zero violating
nets/pins. The current fresh repair list and exact candidate hash are recorded in
submission-retry3-small-jogs-20261026.md. All three variants, explicit rejection,
scripts, reports, execution records and hash audits are retained.

Phase 7 remains incomplete at 217 native markers. No new extraction, complete
physical signoff, GDS or precheck qualifies this candidate. Fixed 6x4/20 ns, RTL,
constraints, original package and dirty work are preserved. The original package
verifier passes 277 hashes; original fanout acceptance remains unresolved. No
full-flow restart, package promotion, push, submission or external message.

## 2026-10-26 — Distinguish real notches from covered marker regions

Mapped the exact 217-marker checkpoint's seven remaining nonclock same-net
spacing markers: 477 regular and six special-wire shapes. A guarded `_07614_`
RECT fills a measured 115 by 420 nm notch with 475 nm foreign clearance. A decoder
jog trim initially adds a new minimum-area finding and is explicitly rejected.
A measured 40 nm area extension restores 144,575 nm² against the pinned
144,000 nm² rule, with 280 nm clearance, in an independent source217 variant.
Fresh full-die
native checking gives 217 to 213: 4 exact markers removed and none added.
Only these two wires change; original vias/patches, all unrelated wires and every
cell/placement/connection remain unchanged. Both target nets retain their
terminals/vias in one component; native antenna remains zero nets/pins.

Some same-net marker regions are already wholly covered by their own net's metal
union. An independent diagnostic adds two redundant covered RECTs to net1433 and
net2651 with exactly zero metal-union delta. Its fresh result is 217 to
217 (0 removed,
0 added), recorded as DIAGNOSTIC_MARKERS_UNCHANGED.
This is representation evidence, not a claimed physical repair or defect waiver;
its ODB is not the next physical checkpoint. Exact scripts, hashes, reports and
qualification boundaries are in submission-retry3-remaining-notches-20261026.md.

Phase 7 remains incomplete at 213 native markers; no fresh extraction or complete
physical/GDS/precheck qualification exists. Fixed 6x4/20 ns, RTL, constraints and
the passing original package are preserved. The original verifier passes 277
hashes, with original fanout acceptance unresolved. No full flow, promotion or
external action occurred. Continue from the physical candidate's fresh report.

## 2026-10-26 — Preserve occupied-corridor diagnosis at the 213-marker checkpoint

Mapped three fresh Metal4 crossing clusters, fifteen exact short markers, with
1,432 regular and seven special-wire shapes. Straight Metal3 bands are occupied;
three finite fixed-neighbor searches find no path in their bounded windows.
This is not an impossibility proof. The old event_match bridge remains blocked
and was not repeated. Pass0 local Metal3 corridors for net652/net1313 are now
occupied by net1904/net10859. No old whole wire was restored. A specific source-
via extension for net1313 also fails measured net680/net495 clearance before
mutation; net459's y179.480 jog is not a terminating endpoint for a simple detour.

Mapped two further current Metal3 access clusters with 493 regular shapes.
Four guarded bridge patterns fail foreign route/landing clearance: net13691 is
blocked by net3439 or net1881; _18825_ by net1092/net2127, the ECO Metal4 route and
net863 landing geometry. No ODB candidate or native repair test was produced.
Exact maps, bounded requests, rejections and hashes are preserved in
submission-retry3-congested-clusters-20261026.md.

The verified checkpoint remains 213 native markers, with Phase 7 and fresh
extracted/full signoff unmet. Next work needs a complete coupled physical plan
or another demonstrated clear access. Fixed 6x4/20 ns, RTL, constraints, original
package, source ODBs and all dirty work are preserved. Original fanout acceptance
remains unresolved. No full flow, promotion, push, submission or external message.

## 2026-10-26 — Current native spacing and coupled access corrections

Continued from exact213 after verifying its hashes, retained audits, original
277-hash package and live host/container state. Read-only occupancy mapping and
guarded area/clearance screens led to the accepted native chain 213 → 211 → 208 → 207.
Every accepted full-die check removed exact markers with zero additions; current
count is 207. The bounded changes align net1014's source
Via2, shift net2588's jog, and include blocking accesses in the _15065_/_15066_
and net1357/_18389_ spacing plans. Target continuity, antenna and unrelated
geometry/placement/connections pass. Mapper errors and rejected proposals remain
preserved. A net129/net14211 Metal3 shortcut is blocked by net1131/ECO589 and is
not mutated. See [submission-retry3-current-spacing-20261026.md](submission-retry3-current-spacing-20261026.md) for exact artifacts, hashes and boundaries.

All 191 prior dirty files, original fallback and recovery evidence remain;
only chronology is appended here and in decisions.md. Fixed 6×4/20 ns and RTL
are unchanged. Phase 7 remains incomplete: the latest native ODB still needs DRC
closure and fresh extraction/all-corner electrical/timing, complete DRC/LVS,
GDS and precheck. Original fanout applicability/acceptance remains unresolved.
No full flow, package promotion, cleanup, commit, push or submission occurred.


## 2026-10-26 — Native source-pin2412 correction to 206 markers

Continued from the exact207 ODB after verifying hashes, the prior evidence audit
and live host/Docker state. A measured net2412 source-pin access move removes the
15nm landing overlap with _15095_: Via1 moves 180nm upward and YY to XX, retaining
a 250x30nm overlap with _33018_/B. Added foreign M1/M2 clearance is 205/210nm;
the landing extends 180nm above the pin and still requires complete GDS signoff.
The isolated full-die native result is 207 -> 206, one short removed and zero
added. All other wires/instances/connections and original RECTs are unchanged;
all nine target terminals and 47 vias remain connected; native antenna is clean.

A next M3-crossing direct M4 bridge on net4999 is blocked by a ground stripe.
A distinct coupled net4999/_18437_ escape is blocked by net631, net1315 and
_22335_, and is rejected before mutation. The accepted206 checkpoint, exact
hashes, geometry proofs and remaining gates are recorded in
submission-retry3-source-pin2412-20261026.md and the isolated local evidence.
All 192 preexisting dirty files and previous evidence remain preserved; original
fallback verifier passes277 hashes, fixed6x4/20ns. Phase7 remains incomplete:
183 short and23 spacing markers remain and the candidate has no fresh extracted
FF/TT/SS, complete LVS/DRC, final GDS or precheck. Original fanout acceptance is
unresolved. No RTL/constraint change, cleanup, full flow, commit, push or promotion.

## 2026-10-26 — Existing-buffer fanout ECO passes a bounded physical check

The user explicitly asked us to assume fanout is not accepted, so zero max-fanout
findings is now a required working acceptance gate. This does not establish a new
external acceptance rule or demonstrate malfunction. The original GDS/package is
preserved, but its 428 findings per corner block acceptance under this assumption.

Starting from the exact206 ODB, expanded access mapping and four coupled layer-lift
plans found no clear DRC correction before mutation. A fanout topology audit instead
identified a useful existing branch: the cfg_status_word[31] ECO buffer drove only
two antenna diodes. Moving _30788_/B onto that branch reduces the parent's input
count from nine to eight without adding a cell. The Via1 and original RECT are
physically preserved on the buffered net, and a computed Metal2 area extension
keeps its new island at148900nm2 against144000nm2 minimum. An initial SWIG identity
guard failed before mutation; that attempt and its correction are retained.

The independent candidate passes fresh full-die native DRC comparison with exactly
the same206 markers, zero additions/removals, target continuity, unrelated geometry
and placement/connection invariants, and zero native antenna findings. Fresh
FF/TT/SS fanout-only checks with unchanged SDC and pinned Liberty improve4->3 per
corner. This is not fresh extracted timing or complete signoff. A complete direct
net4896 transfer plan is blocked by net5009/Metal3 and net3186/Metal2 and was rejected
before mutation. Remaining fanout targets are _31434_/Y, fanout4896/X and fanout4979/X.

The report is submission-retry3-fanout-existing-buffer-20261026.md; the separate
bounded variant is .local-cmos5l/fanout-cfg31-existing-buffer-20261026/candidate.odb.
The source206 and all193 preexisting dirty files remain preserved. Phase7 remains
incomplete:206 native markers, three fanout findings per corner, fresh extraction
and all complete signoff/GDS/precheck obligations remain. No package promotion,
full-flow restart, RTL change, constraint relaxation, push, submission or cleanup.


## 2026-10-27 — Two bounded fanout redistributions retain exact206

Verified the named source hashes, previous audit and live host/Docker state.
Two separate, sequential physical ECOs reduce fresh FF/TT/SS fanout-only findings
3->2->1 while retaining the exact206 native marker multiset, with zero additions
or removals, target continuity, minimum area and zero native antenna findings.
net4896 transfers a complete four-load branch to its existing spare BUF-2 output
(9->5, child2->6); fanout4979 transfers a two-load branch, retaining its diode,
to its equivalent upstream signal (9->7, upstream4->6). All unrelated wires,
placements, masters and connections remain unchanged. No new cell or RTL change.

The earlier three-load net4896 candidate is rejected: continuity exposed a fourth
retained load disconnected by the proposed cut, despite unchanged native DRC.
The correct four-load candidate starts from the unchanged original source.
All failed candidates, scripts, clearance rejections and diagnoses are preserved.
The final _06779_ target remains9/8; two complete inverter-pair plans encounter
fixed routing and are rejected before mutation. A finite wider placement map
finds no buffer-sized adjacent filler gap, not an impossibility proof.

The report is submission-retry3-fanout-redistribution-20261027.md. Latest bounded
ODB: .local-cmos5l/fanout-net4979-upstream-20261027/candidate.odb. All194 initial
dirty files, historical evidence, source206, fallback and recovery remain; the
chronology is append-only. All27 detached checks/maps completed, with no active
physical run at final inspection. Original verifier passes277 hashes; readiness
still fails. Phase7 remains incomplete: one fanout finding/corner,206 native
markers, fresh extraction and every complete-signoff/GDS/precheck gate remain.
No cleanup, full-flow restart, constraint relaxation, footprint change, packaging,
promotion, commit, push, submission or external message occurred.


## 2026-10-27 — Zero-fanout bounded physical checkpoint

The final _06779_ fanout finding is removed with two pinned INV-1 cells composing an identity buffer. They replace four filler instances within exactly the same10.8864 square microns; fixed6x4/20ns, RTL and constraints remain unchanged. The _48602_/A branch and ANTENNA_823/A move together, parent9->8, intermediate1, child2. A whole-die filler inventory and exact western occupancy preceded mutation. Earlier access plans and an exhausted250000-node intermediate search are retained; the larger obstacle-derived visibility search found complete corridors.

The first zero-fanout candidate is rejected: native206->207, one new Metal2 self-spacing marker at the child Via2 overhang. An independently rebuilt revision adds actual2150nm2 metal union to fill its5nm notch. Fresh full-die native comparison then retains the exact206 markers with zero additions/removals, while fresh FF/TT/SS fanout-only checks give1->0 each. Target continuity, minimum area, native antenna, placement, Boolean identity and VPWR/VGND connectivity pass. Only the intended root wire, two new nets/cells, four removed fillers and two transferred original terminals change. All other geometry, placement and connections remain.

Latest candidate: .local-cmos5l/fanout-06779-west-identity-notch-20261027/candidate.odb, SHA25697c7edb4d1bb70ab83023517c7df7ab977396aec9e1908a408b15bbbbfbaaaf0. Native report SHA2564d6cebfc07aae96c6749d274e07ba12613d1e86bd1d23c21b02f9116161d7dd4. The zero-fanout acceptance gate remains the users working requirement, not external rule evidence or a malfunction diagnosis. No SPEF or extracted setup/hold/slew/cap qualification exists for this candidate.

Read-only continuation maps the _03296_/net1337 crossing from that exact candidate. Two complete fixed-neighbor detours exhaust finite preferred-direction visibility frontiers,83/468 nodes; neither is an impossibility proof and no further ODB is made. A coupled blocker correction or demonstrated complete alternative is next. All26 detached pinned network-disabled jobs finish successfully. Original277-hash fallback and recovery remain preserved; --require-ready still fails on the original428 fanout findings per corner. The195 preexisting dirty files remain, chronology append-only. Full report: submission-retry3-zero-fanout-20261027.md. Phase7 remains incomplete at206 native markers; nothing is promoted or packaged.


## 2026-10-27 — Retain zero fanout while reducing native markers to 204

Continued from the audited exact206 zero-fanout ODB after rechecking live host
and Docker state. A fresh map finds a real 50 by 45 nm clock-jog gap; net1433 and
net2651's covered-marker diagnostics are retained without repeating them. One
Metal2 RECT fills the clock gap with exactly 2,250 nm2 added union, zero removed
metal and at least 375 nm mapped foreign clearance. The entire original clock
wire opcode prefix remains intact. Independent readback retains all unrelated
wires, special wires, cells, placement, connections and block ports.

Fresh full-die native DRC gives 206 to 204: two exact spacing markers removed,
zero added. The cumulative original270 comparison removes 66 and adds none.
Fresh FF/TT/SS fanout-only checks remain zero for both baseline and candidate;
the SDC and library limits are unchanged and no SPEF is read. Clock continuity
retains all nine terminals and 51 vias in one component. Native antenna,
placement and read-only VPWR/VGND checks pass. Nine detached pinned jobs exit0;
afterward host and Docker checks show no active physical run.

The checkpoint, hashes, exact patch, reports and qualification limits are in
submission-retry3-clock-notch-20261027.md. All196 preexisting dirty files and
historical evidence remain, with append-only chronology. The original fallback
verifier passes277 hashes. No RTL, constraints, 6x4 footprint or 20 ns clock
change; no cleanup or external action. Phase7 remains incomplete:204 native
markers plus fresh extraction, timing/electrical, full DRC/LVS, GDS, precheck and
functional qualification remain. Continue from exact204; the retained crossing
screens are unchanged and need a complete coupled alternative before mutation.


## 2026-10-27 — Preserve exact204 while screening complete coupled corrections

Revalidated the exact204 zero-fanout audit and live host/Docker state. Mapped
net129/net14211 plus blockers from that exact ODB, preserving1,118 regular and90
special shapes. Two complete branch searches exhaust their finite preferred-
direction frontiers. Allowing both Manhattan directions still exhausts net129's
frontier; removing only the selected net1131 dogleg in a coupled model also fails
on the first route, so its blocker replacement is not reached. No partial plan
is accepted and no unchanged earlier crossing search or direct bridge is repeated.

Mapped a second cluster with1,064 regular and3 special shapes, including B/C pin
access and the D/18433 blockers. A measured B/D column shift would remove the
B/C overlap, but D's new access leaves only60/65 nm to18433, below210 nm. A
three-net extension shifting18433 left then leaves125/130 nm to net2073 and75/120
nm to net475. Both complete proposals are rejected by the geometry guard before
ODB mutation. Exact path plans, column bounds and blocker pins are retained.
These local screens do not prove physical impossibility or remove native markers.

The accepted source remains204 native markers and retained three-corner zero
fanout. No new repair ODB, STA, native report, extraction or GDS is made. Ten
pinned detached network-disabled jobs exit0; final host/Docker checks are idle.
All197 preexisting dirty files and historical evidence remain, with append-only
chronology. Details and next obligations are in
submission-retry3-coupled-screens-20261027.md. Phase7 remains incomplete; fixed
6x4/20ns, RTL, constraints and fallback/recovery remain unchanged. Next work needs
complete additional blocker routes, a different mapped topology, or another
cluster. No cleanup, commit, push, submission or external message occurs.


## 2026-10-27 — Exact204 GDS cross-check confirms a physical crossing

The user questioned whether removing every native marker was necessary, then authorized a final-layout cross-check. The exact zero-fanout/204-marker ODB was exported without geometry changes in `.local-cmos5l/native204-layout-crosscheck-20261027/`, using the pinned network-disabled image, original fixed6×4 footprint and 20ns SDC. KLayout stream-out found all LEF/GDS cell matches. Its DRC completed with16 spacing findings:14 Metal2 and2 Metal3. All16 spatially coincide with native marker boxes, but the counts are not interchangeable and spatial association is not rule equivalence.

A separate read-only GDS query confirms the net129/net14211 Metal2 route overlap at (265.820,295.100)–(266.020,295.300)µm: both full named route rectangles survive export, with a200×200nm conductive intersection and zero missing GDS area. This is one real physical short, not a complete LVS result or proof about every native marker. The assumption that every fresh native marker must reach zero was not established as an external Tiny Tapeout requirement; the user's explicit zero-fanout working policy remains unchanged.

At this checkpoint Magic DRC is still active, and the detached worker queues GDS-based Magic extraction and Netgen LVS against a newly exported powered netlist. No routing mutation or timing qualification occurs. Inspect actual live state and worker STATUS.json before continuing; never duplicate the run. The active checkpoint report is `submission-retry3-layout-crosscheck-20261027.md`. All198 prior dirty files, fallback/recovery and historical manifests remain, with append-only chronology. Original package verification passes277 hashes; it retains428 fanout findings in each corner and is not accepted under the user's working policy. Phase7 remains incomplete. No cleanup, commit, push or submission occurred.


## 2026-10-27 — Resume missing diagnostics after laptop shutdown

The user reported that the laptop turned off. Actual Docker/host checks found no active physical run. The original diagnostic container exited255 at11:41:18UTC; its last disk status still said Magic.DRC, but the report was empty and no completed state existed. Export, exact ODB/GDS hashes, KLayout16 result, confirmed crossing and the historical checkpoint audit survived. Original container and all58 original evidence files were preserved without overwriting status or treating the empty report as a pass. The cause of shutdown was not diagnosed.

Recovery uses a new directory `.local-cmos5l/native204-powerloss-recovery-20261027/` and pinned network-disabled container, preserving199 preexisting dirty files, fixed6×4 footprint and20ns constraints. It reuses completed export/KLayout evidence and restarts only the interrupted Magic DRC while running GDS extraction/Netgen LVS independently, so DRC cannot indefinitely delay connectivity results. Both Magic tasks are active at this checkpoint; LVS follows extraction. `submission-retry3-powerloss-recovery-20261027.md` documents live-state verification, exact hashes, preservation and continuation. No RTL or routing changes, promotion, cleanup, commit, push or submission occurred. Phase7 remains incomplete.

Before sealing the recovery checkpoint, GDS extraction and Netgen LVS finished independently of Magic DRC. LVS fails:52,847 devices on each side,51,909 layout nets versus52,017 reference nets,108 net difference and109 aggregate errors. Both net129/net14211 appear in unmatched reference-net listings. Counts are checker metrics, not independent physical defects. Extraction's zero illegal-overlap metric does not waive the connectivity failure. `LVS-RESULT.json` binds completed reports, extracted SPICE and metrics to the exact GDS/powered netlist. Magic DRC remains active. The fallback verifier again passes277 hashes; no candidate is promoted.


## 2026-10-27 — Native-short graph matches the LVS net deficit

Following the user's continuation/status request, actual Docker/process checks found recovery Magic DRC still running and the LVS failure already complete. A read-only correlation of the exact native report and LVS JSON finds183 short markers,112 distinct net pairs,178 affected nets and70 connected graph components. The predicted net reduction178−70=108 exactly matches the measured LVS deficit52,017−51,909=108. All178 native-short net names exactly match the178 LVS bad-reference-net names after Verilog escape/whitespace normalization. This strongly supports connectivity repair without treating markers as independent defect counts or claiming individual extracted-net partition matching.

`submission-retry3-lvs-short-correlation-20261027.md` records the evidence and next sequence: map a small two-net group with surrounding blockers, screen a complete replacement before an isolated edit, preserve zero fanout/no added native findings, and check LVS improvement before later extracted timing. net1051/net10891 near(855.36,360.00)µm is an investigation target, not an approved feasible route. No repeated blocked screen, new physical job, ODB or GDS is made here. All200 preexisting dirty files and historical audits remain. Magic DRC continues separately; Phase7 remains incomplete.

## 2026-10-28 — Completed Magic recovery and bounded short-route investigation

Fresh Docker/state inspection establishes that recovery completed at16:21:06UTC on October27: Magic reports34 spacing findings; GDS-based LVS remains failed with108 fewer layout nets. This session maps complete net1051/net10891 and net147/net345 paths/terminals plus surrounding regular and special obstacles. Five complete connection screens exhaust finite conservative visibility models, including a different net1051 antenna-branch attachment; none is an impossibility proof. Removing the crossed sections disconnects original terminals. A further complete net630 M3-to-M4 lift passes its M3 pad screen but intersects a fixed VPWR strap, so it is rejected before any ODB write. The79-marker two-net shape census finds no overlapping RECT patches. All maps, scripts, rejected proposals and execution metadata are preserved. Exact204/zero-fanout source remains unchanged; no candidate is promoted and Phase7 stays incomplete. Next work requires mapped coupled blocker corrections or a demonstrated different complete topology. See submission-retry3-bounded-short-repair-20261028.md and the three new mapping directories.

## 2026-10-28 — Coupled short repair reaches an unpromoted200-marker checkpoint

Mapped complete net114/net179 blockers around net1051/net10891. The first isolated trial was rejected for Metal1 transit outside the inherited Metal2–Metal4 signal range and independently for native204→206 with three added findings. Four subsequent complete M2–M4 coupled screens failed; a read-only116-path deletion census found five connectivity-safe deletions that left the physical overlap unchanged, so none was accepted. All attempts and the rejected ODB remain preserved.

A new net1313/net2538 Metal4 crossing map exposed net10859's blocking M3 access. A complete coupled replacement changes only net1313 and net10859, retaining all original terminals, unrelated wires, cells, placement, connections, ports and special wires. Fresh whole-die native DRC improves204→200 with four exact short markers removed and zero added. FF/TT/SS fanout stays zero; target continuity, minimum-area, native antenna, placement and read-only VPWR/VGND checks pass. Exact GDS shows the intended M4 breaks; KLayout remains16 with zero added findings; GDS-extracted LVS improves the net deficit108→107 and removes exactly net1313/net2538 from the bad-reference set. LVS still fails, with179 native short markers/21 spacing and no extracted timing qualification. Fixed6×4/20ns and all preexisting dirty work remain preserved. Phase7 remains incomplete; no promotion. See submission-retry3-coupled-short-repair-20261028.md for hashes, evidence, rejected experiments and remaining gates.

## 2026-10-31 — Three-branch short repair reaches an unpromoted197-marker checkpoint

Fresh live-state inspection finds no active run and the exact200 checkpoint's preservation audit passes. Snapshot203 dirty files and extend the chronology audit chain before work. Twenty-one complete replacement proposals remain incomplete, including mapped fixed-neighbor and coupled M4 corrections and a small M2 crossing. Preserve all partial paths without ODB mutation; finite frontier exhaustion does not prove impossibility. A read-only small-blocker census initially fails on exact escaped net spelling, then succeeds with the established normalization and identifies the net454/net4985 crossing's two-terminal blocker `_03423_`.

Its initial coupled correction cannot reconnect the blocker. Complete mapping instead exposes a three-branch net454 reattachment to its existing trunk that leaves net4985 and `_03423_` untouched. Two independent guards reject preliminary via landings before mutation; the final route uses an M4 lower detour and reuses an existing tail via. Only net454 changes, all original terminals/vias and unrelated raw geometry/cells/connections remain, and exact metal union increases3.713225µm² within the same6×4 footprint and20ns constraints.

Fresh native DRC improves200→197 with three exact M4 short markers removed and zero added; baseline/candidate FF/TT/SS fanout stays zero. Connectivity, per-layer area, native antenna, placement and read-only power-grid checks pass. Exact GDS contains all37 proposed shapes and three empty separating break regions. KLayout remains the exact same16 findings. GDS-extracted LVS improves its net deficit107→106 and removes exactly net454/net4985 from the bad-reference set, but still fails. All174 remaining native-short net names match the174 LVS bad-reference names; graph rank106 matches the deficit. These are aggregate associations, not separate defect counts. All30 execution containers/logs and203 preexisting dirty files remain preserved. No extracted timing or fresh Magic DRC qualification, promotion, cleanup, push or submission occurs. Phase7 stays incomplete. See submission-retry3-three-branch-short-repair-20261031.md and pick the next complete mapped repair from the new correlation.

## 2026-10-31 — Exact197 retained-access and coupled repair screens

The latest preservation audit passed and actual Docker/process inspection found no active physical run. A new session snapshot preserved all204 preexisting dirty files and both chronology prefixes before work. Sixteen complete correction proposals were screened from the unchanged exact197 source: net459/net652 alternatives, net13691/net3439 reattachments, the small _18807_/_18816_ pair, _15010_ with _18347_ or _15009_, _10023_, and net2209 with _23340_. Every proposal remained incomplete; first-net paths in coupled attempts were retained but never accepted or written to an ODB.

Investigation exposed an omission in the inherited visibility model: many retained target junction and via-center coordinates were absent. A revised model includes them without weakening clearance or the M2–M4 limit. Its fixed-neighbor net2209 search reached the2,000,000-node bound. A further component-based search offered seven and22 exact attachment points and exhausted its finite frontier after1,205,723 expansions. Neither result proves physical impossibility.

A separate exact-GDS query confirmed34,300nm2 of net16508/net2209 Metal2 overlap at(749.660,198.515)–(749.800,198.760)um, entirely on the retained net16508 terminal Via1 landing. Changing only net16508's horizontal path cannot repair that short; a new topology must separate net2209 paths43/44 while preserving the terminal via. No new ODB/GDS exists and no candidate qualification is claimed. All27 pinned network-disabled execution containers stopped with exit0 and remain retained with full logs. See submission-retry3-retained-access-screens-20261031.md and .local-cmos5l/drc-459-652-map-20261031/. The exact197/zero-fanout checkpoint remains unpromoted, its LVS still fails, and Phase7 remains incomplete.


### 2026-10-31 — Exact197 blocker-frontier and retained-trunk screens

Continued from the retained-access screen report after live-state verification and
a passing prior audit. Snapshotted all 205 actual dirty files and both chronology
prefixes in `.local-cmos5l/drc-23340-blocker-frontier-20261031/` before edits.
Mapped complete neighboring routes, terminals, pins/vias, transformed obstructions
and regular/special geometry around net2209/_23340_, then traced net7542's blocked
access. Screened seven distinct three/four-net complete corrections involving
net7542, net1246, net1336 or net12872. Reserving the earlier net2209 route let
_23340_ reconnect, but net12872 still failed. No partial correction was accepted.
Also mapped the remaining net147/net345 component and screened a complete net345
replacement, a net147 trunk notch with both original tails retained, and a coupled
_07848_ M3-access replacement. All ten corrections remained incomplete; three
frontier diagnostics are observations rather than impossibility proofs.

No new ODB/GDS was written. Exact197 ODB/native report/GDS/powered-netlist hashes
remain unchanged. The 14 session directories and 18 stopped, pinned,
network-disabled execution containers/logs are retained. The audit preserves the
205 preexisting dirty files and historical manifest chain; this new root report
makes 206 dirty files. Full evidence and read-only audit command are in
`submission-retry3-blocker-frontier-screens-20261031.md`. No new native/fanout,
layout or timing qualification was claimed. Fixed6x4/20ns and the fallback remain
preserved. No promotion; Phase7 remains incomplete.


## 2026-10-31 — M3-jog and M2-access repair screens

Verified no live containers, reran the latest preservation audit, and snapshotted
all 206 actual dirty files plus chronology prefixes before edits in
`.local-cmos5l/drc-582-630-map-20261031/`. Selected the remaining net582/net630
group directly from exact197 correlation. Complete route/terminal/obstruction and
regular/special maps exposed net498, neighboring via caps and the inherited VPWR
M4 strap. Independent exact-GDS geometry proof confirms their40000nm2 conductive
M3 overlap. Three direct jog proposals were rejected by independent clearances;
complete access and coupled net498 corrections also failed to reconnect.

The opposite net582 trunk correction retained both original tails. Fixed-end and
component attachment searches reached their node limits. A reverse weighted
search also reached its expansion bound; a closed-set version uniquely exhausted
1170086 nodes in the finite graph. These are bounded negative results, not
physical impossibility proofs. Two previously untried groups, net1582/net1834 and
net621/net708, were fully mapped; direct M3 spans failed guards and complete span
searches exhausted their finite frontiers. Fourteen screens total include search
variants of shared physical hypotheses; none produced a complete guarded proposal.

No new ODB/GDS or qualification was produced. Exact197 ODB/native report/GDS and
powered netlist remain byte-identical, with recorded zero fanout and failing LVS.
The session retains16 directories and19 stopped pinned/no-network containers,
including five expected clearance-assertion exits. All206 preexisting dirty files
and the historical audit chain are preserved. This root report makes207 dirty
files; chronology remains append-only. See
`submission-retry3-m3-jog-and-m2-access-screens-20261031.md` for exact hashes,
rejections, logs and read-only audit. Fixed6x4/20ns, RTL and constraints remain
unchanged. No promotion; Phase7 physical and extracted timing closure remain unmet.


## 2026-10-31 — Two-branch M3 short repair reaches bounded native195

Verified live state, reran the preceding audit, and snapshotted207 actual dirty
files plus chronology prefixes. The untried-net census mapped106 affected nets,
105 fully decoded; unsupported clock junctions stayed outside the edit set.
All5735 primitive/coupled proposals, three coupled component searches and17 direct
component searches remain preserved as negative bounded evidence. A different
complete topology removed both _18383_ M3 crossing branches(paths4/11), rejoined
the retained components through one new Via3 and existing M4, and retained a520nm
original tail to satisfy the unchanged layer-area guard. The initial minimum-area
rejection and wrapper errors are preserved. Only _18383_ changed; all original
vias/terminals and unrelated geometry survived serialization/readback. Metal
union increases0.0782um2; cells, fixed6x4 footprint, RTL and20ns constraints remain
unchanged.

Fresh native197->195 removes two exact M3 short markers with zero additions;
cumulative270->195 removes75 markers, zero added. Six fresh FF/TT/SS fanout checks
are zero; native antenna, placement and read-only baseline/candidate power pass.
Exact GDS contains the six proposed shapes and two empty separating M3 breaks.
KLayout16->16 adds no semantic edge pairs. GDS-extracted LVS
still fails, but deficit106->105 and errors107->106 improve; only _18383_
leaves the bad-reference set; net1293 remains paired with _17050_ elsewhere. All173
remaining affected names exactly match native short names, with68 groups predicting the observed105 deficit. These are aggregate
correlations, not independent defect counts or individual extracted partitions.

The candidate is `.local-cmos5l/drc-18383-two-branch-20261031/`, ODB SHA256
`0320bb132383fcd12a82d540a97e5c3b3f252a61fff85871b7f5f687e5c1064f`. Exact197 and all earlier evidence remain immutable.
All17 new pinned/no-network containers are stopped and retained, full logs sealed,
all207 preexisting dirty files preserved and chronology append-only. This report
makes208 dirty files. No promotion; no fresh Magic DRC or extracted timing for195.
Phase7 remains incomplete. See `submission-retry3-two-branch-short-repair-20261031.md` and the new session audit for exact GDS
hashes, retained failures, measurements and remaining closure gates.


## 2026-10-31 — Exact197 complete multiple-path correction screens

Reconciled the supplied handoff with later preserved reports and verified no physical worker was active. The later untried-primitive preservation audit passes, including its unpromoted195 checkpoint. The direct older09232 audit detects the expected later chronology append; historical snapshots and finalized hashes remain unchanged. Snapshotted the actual208 dirty files and both current chronology prefixes in `.local-cmos5l/drc-multibranch-components-20261031/` before new edits. Continued from exact197 as explicitly requested, preserving195 and all other evidence.

Prepared seven distinct complete multiple-path corrections from existing exact-source full target/obstacle maps and CORRELATION.json, excluding previously recorded removal sets and the already-repaired18383 topology. Original vias and terminals remain fixed. Two preparation schema exclusions and a nested wrapper path error occurred before routing; every version/error is retained. The corrected detached pinned-image worker screens complete reconnections on M2–M4 with the inherited clearances and independent connectivity/area/cut-spacing guards. No new ODB, extracted timing or promotion is yet claimed. Fixed6×4/20ns and zero-fanout working policy remain unchanged. Phase7 remains incomplete.


## 2026-10-31 — net3873 short removed with exact-GDS LVS improvement

The complete session searches24 distinct route corrections from exact197, with full174-net mapping. Twenty-three finite searches remain incomplete; net3873 reaches a complete corridor whose retained upper M3 cap initially fails minimum area. A measured475nm west stub restores144000nm² without relaxing the guard. The first ODB is rejected:197→206, one intended short removed but ten same-net M2 findings added around tiny staircase jogs. That ODB and every failed screen/log remain preserved. A new exact197 experiment replaces the tiny jogs with three mapped orthogonal spans and passes nine independent shape guards. Only net3873 changes; all original vias/terminals and unrelated geometry are retained. Exact metal union grows0.9469µm²; cell area,6×4 and20ns stay fixed.

Corrected native DRC passes197→196 with zero additions; cumulative270→196 removes74 exact markers. Six fresh baseline/candidate fanout checks are zero. Antenna, placement and read-only power connectivity pass. Exact GDS contains all nine new shapes and two empty M3 break regions. KLayout16 is unchanged; actual GDS-extracted LVS improves deficit106→105 and removes only _18430_ from the bad-reference set, while net3873 remains paired with net729. All173 native-short names exactly match173 remaining LVS bad-reference names in aggregate. LVS still fails; no Magic DRC or extracted timing qualification is claimed. The later preexisting195 branch is preserved separately; this196 branch honors the requested197 source. No combined194 result is claimed.

Evidence and final preservation audit are in `.local-cmos5l/drc-multibranch-components-20261031/REPORT.md` and `audit-repair.py`; candidate is `.local-cmos5l/drc-3873-orthogonal-20261031/`. All208 initial dirty files and historical manifests are retained, and chronology is append-only. Ten detached containers/logs are retained and stopped. No promotion, cleanup, RTL/constraint change, commit, push, submission or external message. Phase7 remains incomplete.

## 2026-10-31 — Combine the two independently qualified Metal3 repairs

From preserved exact197, a new isolated experiment combines the complete `_18383_` and net3873 corrections. The prior195 and196 branches remain unchanged. Actual live census found no running containers; all208 dirty files and chronology prefixes were snapshotted, then the latest full preservation audit and recovery supplement passed through an explicit historical chronology adapter. An initial preparation assertion compared whole map metadata (different target/extent fields) and stopped without writing a candidate; its rejection is retained. The corrected preparation verifies the same exact source path/hash, unions both regular/special obstacle maps and checks both final targets together before mutation.

All15 materialized shapes clear foreign geometry, including the other corrected net; all original11 terminals and every via remain, with one new Via3_XY and one Via2_XX. Exact area/continuity/new-cut-spacing/mapped-bounds guards pass. Only the two target raw wires change; serialization/readback preserves all unrelated wire, instance, placement, connection, port and special geometry. Fixed6x4/20ns and byte-identical configuration/SDC remain. Exact metal union increases1.025100um2 without cell/footprint changes.

Fresh native197→194 removes the expected three Metal3 short markers with zero additions, cumulative270→194. All six baseline/candidate FF/TT/SS fanout-only checks are zero; native antenna, placement and read-only VPWR/VGND checks pass. Actual exact ODB→GDS export contains all15 proposed shapes, four empty separating M3 boxes, and zero same-layer overlap for both complete named pairs. KLayout16→16 has zero semantic edge-pair additions/removals. GDS-based Magic extraction (abstract=false) feeds actual Netgen LVS: layout nets51911→51913 against reference52017; deficit106→104 and aggregate errors107→105. LVS still fails. Only `_18383_` and `_18430_` leave the bad-reference set, with zero added names. All172 native-short net names exactly match172 LVS bad-reference names;68 graph components predict deficit104. This is aggregate correlation, not individual layout partitions or independent defect counts.

Evidence and exact hashes: `.local-cmos5l/drc-18383-3873-combined-20261031/REPORT.md`. Two detached physical workers are stopped/retained with full logs and a separate detached final preservation audit is recorded by AUDIT.json. No promotion; Phase7 incomplete. No fresh Magic DRC or SPEF/extracted20ns FF/TT/SS timing/electrical, final functional checks or exact-GDS precheck exists for194. Remaining real shorts/LVS require further complete mapped repairs. Zero fanout remains the user's local working policy, not external acceptance evidence or proof of malfunction.

## 2026-10-31 — Area-aware net1170/net1348 coupled short repair

Preserved exact194 and208 actual dirty files/current chronology before work; live checks avoided duplicated workers. Fresh complete maps and27 route searches plus two complete orthogonal variants led to a guarded two-net correction. Every failed finite corridor, minimum-area rejection, two preparation/transport errors and the first rejected375-marker ODB remain preserved. The latter removed the target short but added182 same-net M4 spacing findings; replacing its staircase with two orthogonal legs passed fresh native194→193 with zero additions. Only net1170/net1348 change; every original via/all16 terminals and unrelated geometry remain. Two new Via3 vias;24 guarded shapes; minimum area/continuity/cut-spacing/mapped bounds pass. Exact metal union+0.820400um2, fixed6x4/20ns/configuration/SDC unchanged.

All six fresh FF/TT/SS fanout-only checks are zero; antenna/placement/read-only power pass. Exact exported GDS contains all24 proposed shapes, removes original conductive branch metal and has zero named-pair same-layer overlap. KLayout16→16 with zero semantic additions/removals. Actual GDS-extracted Netgen LVS remains FAIL but deficit104→103/errors105→104; only net1170 leaves the bad-reference set172→171, zero added names. Native172 short markers form107 pairs/171 affected nets/68 components, exactly matching171 LVS bad-reference names and deficit103 in aggregate. Cumulative original270→193 removes77 exact markers, zero added.

Evidence/hashes: `.local-cmos5l/drc-native194-coupled-frontier-20261031/REPORT.md`; candidate: `.local-cmos5l/drc-1170-1348-orthogonal-xfirst-20261031/`. All17 physical workers stopped/retained with full logs; a separate detached final preservation audit follows evidence sealing. User zero-fanout policy is local working acceptance, not new external acceptance evidence. No fresh Magic DRC or extracted timing/functional/precheck qualification; no promotion. Phase7 incomplete.


## 2026-10-31 — Complete net1370/net1461 correction reaches bounded native192

Verified the actual193 source, latest preservation audit/supplemental seals and live state, then snapshotted209 actual dirty files and exact chronology prefixes. Fresh full-route maps and19 complete-correction searches produced18 finite failures and one guarded net1370/net1461 corridor. Preserved all failures, three map-expanded hypotheses and five unexecuted prepared proposals. The complete corridor's50x75nm staircase was never written to ODB; two orthogonal variants passed all guards, and lower-area yfirst alone was built. Only net1370/net1461 change, all13 terminals/original vias remain, two Via2_XX are added and metal union increases0.217800um2. Fixed6x4/20ns/configuration/SDC and all unrelated geometry remain identical.

Fresh native193→192 and cumulative270→192 add zero findings; six fresh FF/TT/SS fanout checks remain zero, antenna/placement/read-only power pass. Exact GDS contains12 proposed shapes and removes conductive branch metal, with zero complete named net1370/_22721_ overlap. KLayout16 remains identical. Actual GDS-extracted Netgen LVS remains FAIL but deficit103→102/errors104→103; only net1370/_22721_ leave the bad-reference set171→169. All169 native-short names exactly match169 LVS bad-reference names;67 components predict102 deficit in aggregate. Counts are not independent physical defects.

Evidence and exact hashes: `.local-cmos5l/drc-native193-connectivity-20261031/REPORT.md`; candidate: `.local-cmos5l/drc-1370-1461-orthogonal-yfirst-20261031/`. All12 physical/auxiliary containers are stopped/retained with full logs; a separate detached final preservation audit follows evidence sealing. No promotion; no fresh Magic DRC/extracted timing/functional/precheck qualification. Zero fanout is local working policy, not external acceptance evidence. Phase7 remains incomplete. Continue only after final audit PASS, preserving193 and every earlier checkpoint; refresh192 geometry before unexecuted frontier reuse.


## 2026-10-31 — Preserve root-user audit failure; version the read-only final audit

The first exact192 final preservation audit exits1 because its container ran as root and Git status exits128. A separate retained probe confirms Git's dubious-ownership guard; the earlier passing audit used repository owner1000:1000. All physical checks and the620-file evidence seal remain unchanged. Preserve the failed AUDIT.json, log, empty prior-audit placeholder and both stopped containers. A new detached audit uses1000:1000 with optional Git locks disabled, without changing Git configuration, status output or historical files/hashes. Exact before-addendum snapshots satisfy historical chronology hashes; the versioned audit independently checks actual209 dirty paths and current chronology prefixes. See `.local-cmos5l/drc-native193-connectivity-20261031/REPORT-AUDIT-ADDENDUM.md` and AUDIT-v2.json. No physical checks are rerun; no promotion, Phase7 incomplete.


## 2026-10-31 — Preserve the historical-loader audit failure and use explicit text loading

The second exact192 audit passed Git ownership/status under1000:1000, then failed a historical chronology hash because the compile hook accepted str while runpy supplied bytes. Both exact before snapshots independently match the prior193 seal; physical results/evidence are unchanged. Preserve AUDIT-v2.json/log/container and empty placeholder. The v3 historical adapter explicitly reads the single named prior audit as text, substitutes only exact historical snapshot hash reads, and independently checks actual209 dirty paths/current chronology. See `.local-cmos5l/drc-native193-connectivity-20261031/REPORT-AUDIT-v3-ADDENDUM.md`, AUDIT-v3.json and CURRENT-CHECKPOINT-v3.json. No physical checks rerun, no old seal edits, no promotion; Phase7 incomplete.

## 2026-10-31 — Exact192 expanded-access and jointly freed screens

Continued from the actual exact192 ODB after rerunning its latest preservation audit, verifying620+46 sealed evidence files and snapshotting the actual209 dirty paths/current chronology. Thirteen complete-correction searches failed in finite models: five previously unexecuted proposals refreshed from192, two expanded three-net U orders, two expanded single-net reattachments, two jointly freed two-net orders and two new jointly freed three-net orders. Expanded mapping includes existing181.020/234.360/236.460/238.140um via access. Tentative routes can reconnect net764/net1348 but the tested complete three-net correction then fails at net1170; the saved net764 route occupies its removed M4 branch corridor. No partial correction reached an ODB, and native192/LVS deficit102 remain unchanged. Finite exhaustion is not impossibility. Three preparation failures and one pre-routing worker failure were retained and transparently recovered with versioned helpers; all eight containers are stopped and retained. See `.local-cmos5l/drc-native192-frontier-20261031/REPORT.md`, ATTEMPTS.json and final audit/seals. A future repair needs genuinely different mapped topology or another small connectivity group, not a repeat of these13 screens. No promotion; Phase7 remains incomplete.

## 2026-10-31 — Exact192 blocker diagnosis and seventeen complete-route screens

Reran the latest preservation audit, verified prior seals and snapshotted the actual209 dirty paths/current chronology before new edits. Fresh complete maps cover20/24 east-side nets and two four-net regions. Direct net1170 M3 reattachment crosses15 foreign nets. Net764 row exchanges require complete net2022/net6465 replacements; additional mapped `_05692_`/net1834 branches and a guarded orthogonal five-net topology still cannot reconnect every component. A separate net1089/net11845 row exchange and both three-net orders additionally freeing net363 also fail. The pinned PDK explicitly uses Euclidean metal/cut distance; six synthetic calibration cases pass with all numeric spacing rules unchanged. Six calibrated-model requests, including fresh exact192 hypotheses225/233, also fail. All17 actual requests remain incomplete finite searches, not impossibility proofs. No ODB/GDS or new physical qualification is created. All17 containers are stopped/retained; the initial wrong-component preparation assertion and its empty directory remain preserved. Exact192 remains native192, inherited zero-fanout/KLayout16, LVS FAIL/deficit102. See `.local-cmos5l/drc-native192-blocker-diagnosis-20261031/REPORT.md`, ATTEMPTS.json, calibration and final audit/seals. No promotion; Phase7 incomplete.


## 2026-10-31 — Alternate exact192 connectivity groups and portal blockers

Continued from the sealed blocker-diagnosis session after fresh live-state/audit/hash verification and full copies of209 dirty files. Fresh six-net and28-net complete maps investigate net376/net388 and net13691/net1858. Actual exact192 GDS confirms40000nm2 conductive overlap in each group. Ten new complete-correction searches remain incomplete; two full manual four-net alternatives fail foreign clearance before mutation. Opposite-wire/component topologies, full net1114 M3 branch replacement, net1858's prescribed M2 bridge with net3439/net2588 coupling, and the final four-net net2127 reattachment all remain unaccepted. The first eastern landing preparation's175nm reader-word clearance failure and its versioned correction are preserved. Conditional complete prescribed routes do not establish the remaining blocker reconnection; finite failures do not prove impossibility.

No new ODB/GDS or physical qualification, and no promotion. Exact192 remains native192, inherited zero fanout/KLayout16 and failed actual-GDS LVS deficit102; fixed6x4/20ns and all52 configuration/PDK/library inputs unchanged. All ten stopped pinned containers, dirty contents, raw requests/partial routes/manual rejections and historical seals remain preserved. See `.local-cmos5l/drc-native192-alternate-groups-20261031/REPORT.md`, ATTEMPTS.json and the separately sealed final audit. Next work must use a different complete topology or first map full endpoint blockers net1892/net1059/net4896/reader.words[138] if revisiting the left group. Final extracted timing/electrical, layout/functional/precheck gates remain outstanding; Phase7 incomplete.


## 2026-11-01 — Exact192 complete-trunk and blocker topology screens

Verified the latest audit and432+9 seals, inspected actual live state and copied all209 dirty files plus chronology prefixes. Preserved initial nested-Docker snapshot completion and host finalizer-construction failures; neither overwrote prior evidence. Fresh8+5+5 full-net maps cover14 distinct nets around four other small crossing groups; exact192 GDS confirms positive conductive overlaps in all four. Five complete-correction searches remain incomplete: two net610/_07181_ reservations with different retained tails, the opposite entire net13262 M4 trunk, and two jointly freed trunk orders. Each joint order reconnects only its first net. No partial correction becomes an ODB/GDS; finite exhaustion is not impossibility.

Fixed-blocker diagnosis identifies net454/net4231/net729/net2466 for full mapping if this corridor is revisited; a lower net1442 alternative meets retained net2565/net517 via geometry. Every original via is retained in actual requests; old via-removal experiments remain preserved. Source/fallback and52 config/PDK/library hashes, calibrated Euclidean and conservative wide-metal guards remain unchanged. All eight new containers/logs are stopped and retained. See `.local-cmos5l/drc-native192-new-topology-20261101/REPORT.md`, ATTEMPTS.json and final audit/seals. Exact192 remains unpromoted/native192, inherited zero fanout/KLayout16 and LVS FAIL deficit102. No new signoff qualification; Phase7 incomplete.


## 2026-11-01 — Exact192 small Metal2 groups and complete endpoint branches

Verified the latest preservation audit and378+9 seals, inspected live state, and copied all209 dirty files/current chronology. Fresh eight-net and six-net maps cover10 distinct nets across four other small Metal2 crossing groups. Actual exact192 GDS confirms four positive40000nm2 named overlaps. Thirteen complete-correction searches remain incomplete: whole `_05326_`/net6491/net16126 branches, opposite net356/net718/net1900 branches, two local target/blocker reservations, the expanded complete-ECO-endpoint request, the opposite whole net800 M2pin branch, the orthogonal net16126-reserved complete net800 branch and both three-net net800/ECO/net16126 orders. Two complete manual orthogonal alternatives fail fixed foreign clearance before ODB. All original vias/terminals remain in every actual request, and all partial routes are preserved. Finite failure is not impossibility.

The saved net16126 partial has63 conflicts with original net800 and four added same-net edge pairs, and is rejected unchanged. A prescribed orthogonal first turn passes reservation connectivity/foreign/same-net/exact area checks with the full net800 branch freed, but the complete two-net correction still fails net800 reconnection. Both local orthogonal variants and the initial in-memory preparation NameError are preserved; no ODB mutation. The newly complete net3540/ECO blocker maps support conditional connected net356/net800 reservations but do not establish final blocker reconnection. A different net356 M2 endpoint bypass identifies net2058; a short M4 alternative meets net391/net884/net871/net896/net1892, requiring full maps before any proposed changes. No ODB/GDS, new native/fanout/signoff qualification or promotion. Exact192/native192, inherited zero fanout/KLayout16 and actual-GDS LVS FAIL deficit102 remain unchanged, as do fixed6x4/20ns/source/config/fallback. All fourteen new containers/logs stopped and retained. See `.local-cmos5l/drc-native192-small-groups-20261101/REPORT.md`, ATTEMPTS.json and final audit/seals. Phase7 remains incomplete.


## 2026-11-02 — Exact192 word832 endpoint and portal correction screens

Preserved all209 actual dirty files and517+8 preceding small-groups seals, including fresh post-interruption read-only audit PASS. Schema-aware273-basis history finds the old word8323/6 failure plus64 adjacent-layer/eight same-layer primitives; old net129/net14211 complete screens remain excluded. Failed/interrupted history queries, logs and unexecuted preparation drafts are retained. Four fresh complete maps contain2/3/6/7 entries across seven distinct nets with original routes/terminals/vias, regular/special geometry and transformed obstructions. Actual exact192 GDS proves21450nm2 word832/net13005 Metal2 overlap including the fixed net13005 Via1 enclosure.

The broader word832 dogleg cut1/2/3/5/6 exhausts214175 finite nodes. A complete M2 bypass is blocked by net1476's original Via1. The9136-site retained-portal diagnosis identifies M3 escape blockers; three prescribed M3/M4 variants fail fixed foreign geometry. A new complete word832 reservation on M4x727.225um passes mapped foreign/cut/bounds/connectivity, exact144000nm2 minimum area and zero added independent same-net edge pairs after freeing entire net14449 M3branch2 and net763 M4trunk49. Both complete blocker reconnection orders remain incomplete. All partial routes and all eight stopped retained physical containers/logs are preserved. Finite failure is not impossibility; a reservation is not a complete correction.

No ODB/GDS, fresh native/fanout/signoff qualification or promotion. Exact192/native192, inherited zero fanout/KLayout16 and actual-GDS LVS FAIL deficit102 remain unchanged, with fixed6x4/20ns/source/config/fallback intact. See `.local-cmos5l/drc-native192-word832-20261101/REPORT.md`, ATTEMPTS.json and final audit/seals. Phase7 remains incomplete.


## 2026-11-02 — Exact192 opposite whole-branch crossing screens

After the retained word832 worker completed, sealed its three incomplete requests and verified395+17 evidence hashes and AUDIT-v2 PASS, preserving the original schema-count audit failure. Fresh _17050_/net1293 maps cover full routes/terminals/vias and regular/special/transformed obstruction geometry. Actual exact192 GDS proves40000nm2 Metal2 overlap. Bound273+3 history has no matching complete target request but32 adjacent-layer/four same-layer _17050_ path6 primitives already failed. Two new complete component requests free _17050_ M2branch1..7 and opposite net1293 M2bend86/87/88; both remain incomplete. Finite failures are not impossibility proofs.

Preserve209 actual dirty files, all old seals/checkpoints/failed runs/empty placeholders/fallback, all three stopped retained new containers and full logs. No ODB/GDS or new native/fanout/signoff qualification; exact192/native192, inherited zero fanout/KLayout16 and actual LVS FAIL deficit102 unchanged. Fixed6x4/20ns/RTL/constraints unchanged. See `.local-cmos5l/drc-native192-pair17050-20261102/REPORT.md`, actual ATTEMPTS.json and final audit/seals. No promotion; Phase7 incomplete.


## 2026-11-02 — Complete coupled crossing orders

Both complete coupled _17050_/net1293 orders remain without a guarded correction. Jointly freed _17050_ M2paths1..7 and net1293 M2paths86/87/88, retaining every original via/terminal. All partials/logs remain evidence only; finite failure is not impossibility. Exact192/native192, inherited zero fanout/KLayout16 and actual LVS FAIL deficit102 remain unchanged; no ODB/GDS or promotion. Fixed6x4/20ns/RTL/constraints and209 dirty files preserved. See `.local-cmos5l/drc-native192-coupled17050-20261102/REPORT.md` and ATTEMPTS.json. Phase7 incomplete.


## 2026-11-02 — Exact192 opposite small-branch screens

Preserved all209 actual dirty paths and the latest coupled17050 chain, then mapped exact192 net1180/net2137, net621/net708, and net1287/net3434/net598 groups with complete routes, original vias/terminals and local geometry. The net1287/net3434/net598 targets had no name matches in the bound273-basis history index; that exclusion applies only to the indexed files.

Six different complete route requests were screened: net1180 path105, net2137 paths46/47/48, net621 path68, net708 paths89/90/91, net598 path76, and net3434 path13. All six finite models exhausted without replacement paths. This is not an impossibility proof. Preparation failures and recoveries, partial directories, full worker logs and Docker inspections are retained. No ODB/GDS was created and no candidate was promoted.

Exact192 remains native192 (171 shorts and21 spacing markers), inherited KLayout16 and actual extracted LVS FAIL deficit102. Inherited zero-fanout FF/TT/SS checks, antenna, placement and read-only power are not fresh candidate evidence. No fresh native/KLayout/LVS/fanout/signoff qualification was run. Preserve fixed6x4/20ns, all numeric constraints, original fallback, and all old seals. See `.local-cmos5l/drc-native192-m4-pair1180-2137-20261102/REPORT.md`, ATTEMPTS.json and audit/seals. Phase7 remains incomplete.


## 2026-11-03 — Exact192 `_15096_` / `_15097_` / net1445 crossing screens

Preserved the exact192 ODB as the immutable source and verified all209 pre-existing dirty paths, source/config/fallback hashes and preceding seals before appending this record. Fresh complete maps cover `_15096_`, `_15097_`, and net1445 with2534 regular shapes, five special shapes, all57 original vias, and all10 terminals. Exact192 GDS confirms two named Metal2 overlaps with zero missing GDS area: `_15096_`/`_15097_` at21750nm2 and `_15096_`/net1445 at40000nm2.

Four complete route searches exhausted their finite models without a guarded correction: `_15096_` path16 local, path16 in wider bounds, complete paths5–8 branch bypass, and paths15–17 bypass around the retained `_15097_` Via1. The paired paths7+16 helper stopped before graph search because its original start attachment failed the conservative foreign-clearance predicate. Preserve its exit1, tracebacks, capture-retry artifacts, and empty placeholders. These outcomes are bounded search results, not impossibility proofs. No candidate route, ODB, GDS, or promotion resulted.

No new native, KLayout, extracted LVS, fanout, antenna, placement, power, timing/electrical, functional, or exact-GDS precheck qualification exists for this batch. Exact192 remains native192 (171 shorts and21 spacing), inherited KLayout16 and actual extracted LVS FAIL deficit102. The inherited zero-fanout FF/TT/SS checks are not fresh candidate evidence; zero max-fanout remains the local user policy, not external acceptance evidence or proof of malfunction. Fixed6x4/20ns, numeric rules, RTL/constraints, fallback and all earlier seals remain unchanged. See `.local-cmos5l/drc-native192-net15096-15097-1445-20261102/REPORT.md`, ATTEMPTS.json and the final audit/seals. Phase7 remains incomplete.


## 2026-11-03 — Exact192 three-net crossing search

A fresh complete map of `_18995_`, `_22766_`, and `net2480` traced three 40,000 nm² Metal2 overlaps in the immutable exact192 ODB to `_18995_` path 2, `_22766_` path 5, and `net2480` paths 50/51. The exact192 GDS contains all three overlaps. The map retained all 49 original vias and 13 terminals.

Four bounded searches exhausted their finite models without a complete corridor: an `_18995_` path 2 local replacement; a coupled path 2/path 5 request in the same local window; the coupled request over the full mapped region; and the full-map request with Via1/Metal1 routing enabled. Each coupled order stopped at `_18995_` path 2, so `_22766_` path 5 was not reached. These are finite-model results, not proofs of physical impossibility. No partial route was applied; no ODB or GDS was created.

The source remains native192 (171 shorts, 21 spacing), KLayout16, and actual exact-GDS LVS FAIL with net deficit102. No fresh candidate qualification occurred. The 6x4 footprint, 20 ns clock, spacing rules, zero-max-fanout local policy, and no-promotion boundary remain unchanged. After preserving this chronology, continue with a different small exact192 connectivity group and keep Phase 7 open.


## 2026-11-04 — Exact192 word869/net14563 crossing screens

The fresh exact192 map and exact-source GDS proof confirmed a 40,000 nm² Metal2 overlap between `host_interface.program_loader.context_read[0].read_slice[3].reader.words[869]` and `net14563`. Seven bounded searches were retained. The two word869 path6 searches exhausted their finite M2–M4 and M1–M4 models at 90,170 states; the net14563 path21 M2–M4 search exhausted at 1,945,997. Its M1–M4 variant reached the explicit 2,000,001-node limit, which is not frontier exhaustion. In the coupled path6-first request, word869 returned its original straight crossing branch after path21 was freed, then net14563 exhausted at 1,945,997. The keepout orders stopped at net14563 exhaustion or word869 exhaustion before reaching the second request. No partial route became an ODB.

All seven finite/limited outcomes, status correction/review, partial corridor, logs, receipts, and nine stopped execution containers remain preserved. The exact192 ODB/GDS, fixed6x4 footprint,20ns clock,RTL, constraints, fallback and pre-session dirty paths are unchanged. The source remains native192 (171 shorts+21 spacing), KLayout16 and extracted LVS FAIL with net deficit102; no fresh candidate qualification occurred. Zero max-fanout remains the user's local working policy, not external acceptance evidence or proof of malfunction. Refresh bounded target history after sealing and choose a different exact192 group. Phase7 remains incomplete.


## 2026-11-04 — Exact192 _06627_/net6245 bounded physical repair

Fresh exact192 mapping and exact-source GDS geometry confirmed a 40,000 nm2 Metal2 overlap between _06627_ and net6245. Two complete net6245 path3 routes were rejected: the direct reconnection added two same-net spacing and two notch observations around a new Via2; the existing-M3-anchor route left a 60,900 nm2 Metal2 component below the fixed 144,000 nm2 minimum. A third complete route added a prespecified support segment contained within the removed source path, passed the independent foreign, connectivity, cut, area and same-net guards, and changed only net6245 path3 in a new isolated candidate. All four original net6245 vias and both terminals remain; unrelated wires, placement, connections, special wires, die and 20 ns clock are unchanged.

The candidate's fresh whole-die native result is 192 to 191 with zero added markers. Six fresh baseline/candidate FF/TT/SS fanout-only checks have zero findings under the user's local policy. Target continuity, antenna, placement and read-only power checks pass. The exact candidate ODB was exported to GDS; KLayout remains 16 with zero added or removed semantic findings. Actual GDS-based extraction improves the LVS net deficit 102 to 101 and errors 103 to 102, but Netgen still reports mismatched netlists. The candidate ODB SHA256 is 442e08489b1eef3ee502542586623e0e2b933c97d774bb3a778799ce3b8f4dd0 and exact candidate GDS SHA256 is b2b55d08e0cbff2e9d8452539aa0206729c0b65ce3e8defd03fcba3a0dd004f7. It remains unpromoted; exact192 stays the immutable source for the next bounded repair.

All route and helper failures, corrected workers, 13 retained container receipts/logs, 209 pre-session dirty paths, predecessor seals and the exact chronology snapshots remain preserved. After sealing and reviewing chronology, refresh bounded route-request history and select a different small exact192 connectivity group. Extracted timing/electrical, final physical closure, functional checks and exact-GDS precheck remain outstanding. Phase 7 remains incomplete.

## 2026-11-04 — Exact192 _10023_/word773 bounded repair investigation

After sealing the `_06627_`/net6245 session, bounded history selected exact192 correlation component 10: `_10023_` and `host_interface.program_loader.context_read[0].read_slice[3].reader.words[773]`. The exact map normalized both names, mapped all routes, original vias, terminals, pins, obstructions, and regular/special geometry, and found no unsupported route opcodes. Exact source GDS geometry contains a 40,000 nm² Metal2 overlap at `[525500, 287180, 525700, 287380]` nm. This establishes geometric overlap and source-GDS metal presence, not extracted per-net partition identity.

The proposed south U bypass for `_10023_` path 3 was rejected from the exact map before routing because its west leg overlaps `_08049_` Metal2 by 40,000 DBU². A full 33×33 µm diagnostic-window graph then attempted to replace only `_10023_` path 3 between its exact endpoints, retaining the two original vias and both terminals. The M2–M4 finite model exhausted after 75,344 expansions on a `[6393, 5583, 4]` grid in 4.297 seconds. This is finite-model exhaustion, not proof that no physical route exists. No proposal, candidate ODB, or candidate GDS was created; exact192 and the fallback remained unchanged. No candidate-specific DRC, KLayout, fanout, antenna, placement, power, LVS, timing, or precheck gates were run. Phase 7 remains incomplete.

The separate exact192 word773 path13 graphs also exhausted their bounded local and full-window models, and earlier manual bypasses were rejected by mapped blockers. Those results do not establish physical impossibility. Next work needs a materially different complete topology with all endpoint, via, terminal, spacing, area, native/KLayout, LVS, and fanout gates evaluated before any candidate can be accepted.
## 2026-11-04 — Exact192 _10023_/word773 coupled A-variant/B-acceptance search

A genuine new topology class replaced both prior single-net attempts: a bounded coupled search removes `_10023_` path 3 AND word773 path 13 jointly and re-routes `_10023_` from its exact endpoints with the other net's retained geometry unchanged, then re-checks word773 with every A corridor materialized as a foreign net (`_10023_VARIANT_USED` becomes a foreign name on the next variant). A confined baseline with both removed-path shapes accepted and their vias removed stayed pinned to the exact192 source ODB SHA256 `a69bb982...74da`. The five fresh map product wrappers stayed byte-identical to the sealed map, and the coupled basis, preparation audit, route request and history were written before launch; the full launch receipts include ROUTE-LAUNCH-INTENT SHA256 `28006e34b043401b7e36c0b79a9c093c755daa8f0f10568036b769d005aa3955`.

Three launch generations ran in network-none, `1000:1000`, 4 CPU/12G physical workers on the pinned image digest. Launch 1 crashed at the first variant-k penalty step (`route-coupled.py` line 298: `dict() got multiple values for 'net'`) because penalty shapes were built from an already net-tagged list; launch 2 fixed that but crashed at the terminal assertion (`assert ss and ts` len 0/0 for A start `[524160, 287280]` at variant 1) because every variant corridor's incident shapes span the corridor's own terminal gates, so once a variant corridor is materialized as a penalty the next variant's start/end nodes filter out empty under `valid()`. That is a structural property of the penalty model, not a data defect; the correction is a per-request terminal-gate exemption (a request's own terminals stay usable as route origins/targets; penalty shapes still block every real edge and via move). Both failures are preserved as `ROUTE-CRASH-LOG-01/02.txt` and `PROGRESS-CRASH-01/02.json` in the coupled directory, with the corrected `route-coupled.py` SHA256 `41231840916397763a3b59dbb6cb040eca8d689849758e22082562bd1f9cb3c2`.

Launch 3 (`chimaera-native192-g10023-word773-coupled-search-v3-20261104`, container `3d39fe4b...`, exit 0) produced the honest bounded result in 8.004 seconds wall time. Variant 0 found only one fresh A corridor (367 expansions, `CORRIDOR_FOUND_PENDING_INDEPENDENT_CHECK`, 5930 foreign shapes) before penalties; its B pass exhausted the M2–M4 frontier (61,227 unique expansions, equal to the sealed word773 full-window count, 5903 foreign shapes including that A corridor as foreign geometry — per the determinism crosscheck in `ROUTE-EXECUTION.json` this equality is consistent with the corridor lying outside the B-reachable region but is not by itself a state-equivalence proof) and so rejected the pair. Variant 1 then collapsed the A-variant frontier to a single expansion (terminal gates covered by penalty blocks with all outgoing edges blocked by the materialized variant-0 corridor) and triggered the `A_VARIANT_SEARCH_TERMINAL_FRONTIER_EXHAUSTED` label. Rationale recorded in `ROUTE-EXECUTION.json` and per-variant in `JOINT-CORRIDORS.json`.

The absolute budget was 40 variants × ≤2,000,000 expansions per pass; variant 0's pair rejection is a real coupled-search finding, NOT an impossibility proof. No corridor was accepted, no proposal created, no candidate ODB or candidate GDS written, no KLayout run, no native DRC change, no promotion. `candidate_odb_or_gds_created` is false in every record; Phase 7 remains incomplete.
## 2026-11-05 — Exact192 _15078_/net566 bounded coupled pair search (component 16)

After sealing the `_10023_`/word773 coupled session, the bounded target history was refreshed from `POST-SEAL-TARGET-HISTORY-v4.json` (SHA256 `980cc8ff…7822`) and selected the lowest-index two-net group never selected as a complete group and not co-mentioned: component 16, `_15078_` and `net566`, a single Metal2 short marker at `[847580, 162440, 847780, 162640]` nm. A fresh 33×33 µm map worker (`chimaera-native192-15078-566-map-v3-20261105`, exit 0) mapped 5,999 occupancy shapes, 94 special shapes and both targets after two preserved launch crashes (`MAP-CRASH-1.log`: missing `SOURCE-REQUEST-v2.json`; `MAP-CRASH-2-RECEIPT.json`: pre-seeded `INPUT.json` violating the map's own freshness guard — copy preserved, file removed, map regenerated byte-equal script set). The short resolves to `_15078_` path 3 (horizontal bridge `(847200,162540)→(848160,162540)` where the dip floor crosses `net566`) and `net566` path 72 (vertical `(847680,162120)→(847680,165060)`), each exactly one via-free Metal2 segment under the segment-cover rule, with 4 and 46 original vias and 2 and 6 terminals retained.

The same bounded coupled A-variant/B-acceptance model (adapted worker `route-pair.py` SHA256 `1d0641a1…249e`, um design unchanged except net names and spans, terminal-gate exemption retained) ran in `chimaera-native192-15078-566-pair-search-20261105` (container `e7630447…84d9`, exit 0, grid ≈6360×5700×4, wall 15.8 s). Variant 0 found one A corridor (188 expansions) whose downstream B pass (net566 with the A corridor as foreign geometry) exhausted the frontier at 185,099 expansions — pair rejected; variant 1 then collapsed the A frontier to a single expansion and triggered `A_VARIANT_SEARCH_TERMINAL_FRONTIER_EXHAUSTED`. Result recorded honestly in `ROUTE-EXECUTION.json` and `JOINT-CORRIDORS.json` (full SHA256 values in the session audit).

`BOUNDED_COUPLED_INCOMPLETE_NO_MUTATION`: no pair found, no proposal, no candidate ODB or candidate GDS created, no KLayout, no native DRC change, no promotion. Phase 7 remains incomplete. Finite-model exhaustion is not an impossibility proof; the next-session candidate would be either another untried group (component 18 next per index order) or a smaller/different bounded box for this pair.

## 2026-11-06 — Exact192 _17024_/net1438 bounded coupled pair search (component 18)

After sealing the component 16 session, the bounded target history was refreshed into `POST-SEAL-TARGET-HISTORY-v5.json` (SHA256 `a9b28ecdfcb7d227b9b7df92df45c7d2e66e9986c4fd97e0b671cd301b0b33c7`), which records the two sealed coupled outcomes (component 10 and component 16) and re-selects from the remaining groups. The selection rule is now explicit: the lowest-index two-net group with exactly one short marker that was never selected as a complete group, never requested together, and never co-mentioned in retained chronology. Component 18 (`_17024_`, `net1438`; one Metal2 short marker at `[881180, 218300, 881380, 218500]` nm) is selected. The multi-marker groups at indices 4, 8, 32 and 35 are deferred as larger scope in `TARGET-GROUP-SELECTION.json` (that deferral is a scope statement, not a feasibility judgment), and the remaining single-marker queue is 25, 45, 47. A fresh map worker (`chimaera-native192-17024-1438-map-20261106`, container `29b7054354639ea989e51a3dfc4888ea1924e6ba89b115bc3688a584afe26f16`, exit 0) mapped 5771 occupancy shapes, 94 special shapes and both targets inside the 33×33 µm window `[864780, 201900, 897780, 234900]`.

The short again resolves to an orthogonal Metal2 crossing: `_17024_` path 5 is a vertical segment `(881280,217980)→(881280,221550)` (one via-free M2 shape, 754,000 nm², 4 original vias, 2 terminals in 11 paths) and `net1438` path 88 is a horizontal segment `(880800,218400)→(881760,218400)` (one via-free M2 shape, 232,000 nm², 58 original vias, 8 terminals in 171 paths), crossing at `(881280,218400)`. `TARGET-TOPOLOGY.json` records the point spans and the exact single-shape containment; the coupled basis preparation then passed with both removed shapes area-asserted (`PREPARATION-AUDIT.json`: 5771 obstacles, 94 special, vias 4+58, terminals 2+8).

The adapted bounded coupled worker (`route-pair.py` SHA256 `902bc2a4e597e253a90a6713ed99908127e9279715c823f8ef531998754263a1`) ran in `chimaera-native192-17024-1438-pair-search-20261106` (container `f9bc86b9f6463e96567d20be7e1013631339c3ef132afc482adf347e317716e5`, exit 0, grid ≈6371×5690×4, wall 97.8 s). Variant 0 found one A corridor for `_17024_` (598 expansions, cost 3570) and then exhausted the B pass for `net1438` with that corridor materialized as foreign geometry at 1,202,942 expansions — pair rejected. Variant 1 then collapsed the A frontier to a single expansion and triggered `A_VARIANT_SEARCH_TERMINAL_FRONTIER_EXHAUSTED`.

`BOUNDED_COUPLED_INCOMPLETE_NO_MUTATION`: no pair found, no proposal, no candidate ODB or candidate GDS created, no KLayout, no native DRC change, no promotion. Phase 7 remains incomplete. Finite-model exhaustion is not an impossibility proof; untried topologies for this group include single-net replacement of either path alone and a smaller or differently centred route box.

## 2026-11-10 — Exact192 _20457_/net13878 bounded coupled pair search (component 25)

Rotating past component 18 sealed its own bounded outcome into `POST-SEAL-TARGET-HISTORY-v6.json` (SHA256 `98523432c9998c5afe042c5469f047dddd1fc1fc3e1e2d7884e33b45b48ee6c2`), so the selection rule now sees three sealed coupled results (components 10, 16, 18). The next single-marker group is taken as before: component 25 (`_20457_`, `net13878`; one Metal2 short marker at `[851420, 167060, 851620, 167260]` nm), with the two Metal4 groups 45 and 47 now the only remaining single-marker candidates and the multi-marker groups 4, 8, 32, 35 still deferred for scope only. The fresh map worker (`chimaera-native192-20457-13878-map-20261106`, container `f40cf3789f007dbb387c1ade9a43b21a0b7ecbe1d215e60e76a6b8eeee88c741`, exit 0) mapped 5801 occupancy shapes and 200 special shapes in the 33×33 µm window `[835020, 150660, 868020, 183660]`.

The short is again an orthogonal Metal2 crossing: `_20457_` path 1 is a vertical via-free segment `(851520,165800)→(851520,169050)` (690,000 nm², 8 vias and 2 terminals in 23 paths) and `net13878` path 4 is a horizontal via-free segment `(850560,167160)→(852480,167160)` (424,000 nm², 6 vias and 3 terminals in 22 paths), crossing at `(851520,167160)`. Both removed shapes are single mapped segments with area exactly equal to their point-span covers (690,000 and 424,000 nm²), asserted in `PREPARATION-AUDIT.json` before any search.

The adapted bounded coupled worker (`route-pair.py` SHA256 `8e05f3081303ac2dc289f3256e4088b071b073770a541922f6ec6246f45d8613`) ran in `chimaera-native192-20457-13878-pair-search-20261106` (container `c949ef5d9c53a51086e9f0a93b87ab60a24f272572b574c1f91cf8cdb54056c0`, exit 0, grid 6376×5697×4, wall 32.7 s). Variant 0 found an A corridor for `_20457_` (547 expansions, cost 3250), then the `net13878` pass with that corridor materialized as foreign geometry exhausted the finite frontier at 521,389 expansions. Variant 1 collapsed the A frontier to a single expansion and triggered `A_VARIANT_SEARCH_TERMINAL_FRONTIER_EXHAUSTED`.

`BOUNDED_COUPLED_INCOMPLETE_NO_MUTATION`: no pair, no proposal, no candidate ODB or GDS, no KLayout, no native DRC change, no promotion, Phase 7 incomplete. This is the fourth consecutive single-marker group with the same signature (one A corridor, then B frontier exhaustion), which is now itself evidence about the model rather than about these specific shorts: the joint-removal topology plus penalty escalation exhausts the B pass in every case tried. Finite exhaustion remains no impossibility proof, and no gate ran because no complete pair existed to screen.


Chronology note: this session's directory and container labels carry the `20261106` suffix inherited from the predecessor template; the artifacts were actually produced on 2026-11-10 and the entries are dated accordingly. Artifact names are left unchanged so the recorded launch commands match what really ran.

## 2026-11-10 — Exact192 net1294/net1488 try: coupled model not representable, single-net bounded (component 45)

With component 25 sealed into `POST-SEAL-TARGET-HISTORY-v7.json` (SHA256 `dea5cf8f1bc5de190b7178a37a1b78e3930faa4312a941b1a2fa8907e5a9a3c0`), the rotation reaches its first Metal4 single-marker group: component 45 (`net1294`, `net1488`; marker `[890780, 199900, 890980, 200100]` nm). The fresh map worker (`chimaera-native192-1294-1488-map-20261110`, container `5aafe4ffdf0587a89b60bef01510c530fc912d251edfbdb05fe0c9d95429ceb1`, exit 0) mapped 5429 shapes and 9 special shapes in the window `[874380, 183500, 907380, 216500]`.

The short is again an orthogonal crossing at `(890880, 200000)`, but the two shorting shapes are not comparable in scope. `net1488` path 90 is a 1,640 nm Metal4 wire `(890400,200000)→(891840,200000)`, wholly inside the window. `net1294` path 88 is a 40,500 nm Metal4 trunk at `x=890880, y 188600..228900` whose upper end lies 12,500 dbu *outside* the mapped window. A joint removal therefore cannot be reconnected inside the basis at all: the coupled model is **not representable** for this group, and no window enlargement was attempted (that would be a different, larger scope). This is recorded in `coupled/ROUTER-BASIS-SINGLE.json` rather than reported as a coupled negative.

The honest in-window scope is a single-net replacement of `net1488` path 90 alone, keeping the whole trunk as foreign geometry — which also tests whether the four identical coupled outcomes (components 10, 16, 18, 25) are a topology artifact. The basis removed exactly one Metal4 shape (328,000 nm² span equality asserted), retained all 46 net1488 vias and 7 terminals and all 57 net1294 vias, and searched one corridor between the exact Metal4 endpoints under the same 210/220/240/600 nm rules.

Attempt 1, a 3.2×5 µm box around the crossing (`chimaera-native192-1294-1488-single-search-20261110`, container `bfe59bd2bdea87893326aea2ec9f2c19db318be05946f9b15794cd88f0f46dc8`, exit 0): frontier exhausted at 16705 expansions in 0.7 s, no corridor. A read-only pocket diagnosis showed why: only 339 of 235936 Metal3 grid nodes are legal (0.14%), and none of 400 sampled Metal4 points had any legal via, so the wire had nowhere to duck under the trunk. That box was arbitrary, so attempt 2 widened it to 4.3×32 µm, covering effectively the whole mapped window height (`chimaera-native192-1294-1488-single-wide-search-20261110`, container `bbec3ada3a156189c9475ea6d37c2cef902ea1cff21ad65e9d253e6bee888fef`, exit 0): frontier exhausted at 276286 expansions in 11.7 s, still no corridor, with 7386 of 3102516 Metal3 nodes legal (0.24%) and again 400/400 Metal4 probes without a viable via.

`BOUNDED_SINGLE_INCOMPLETE_NO_MUTATION`: no corridor, no candidate ODB or GDS, no KLayout, no native DRC change, no promotion, Phase 7 incomplete. The failure mode here is different from the coupled sessions — not a second-pass exhaustion after a successful first pass, but Metal3 saturation that closes the only layer-change route across the trunk. Finite exhaustion over a bounded window remains no impossibility proof, and no acceptance gate ran because there was nothing to screen. The remaining single-marker group is 47 (`net1336`/`net1487`, also Metal4), likely the same class.

## 2026-11-10 — Correction: component 45's "no viable via" probe was vacuous

While building the component-47 screen I re-used the same probe and found that `coupled/POCKET-DIAGNOSIS.json` (and its wide variant) assembled via names from the family `Via4_XX/XY/YX/YY`. This M1–M4 stack has **no Via4 at all**, so the name list was empty, no via was ever tested, and every probe point was counted as "no viable via". The sentence in the component-45 entry above — "400/400 Metal4 probes without a viable via" — is therefore wrong, and I should not have quoted it as evidence.

Re-running the same enumeration with the correct `Via3` family: vias **are** available, at 9 legal points in the narrow box and 196 in the wide box. What is still true, and is the actual mechanism, is that **no legal Metal3 component spans both sides of the retained trunk** in either box (`m3_components_touching_both_sides = 0`). So a duck-under cannot be stitched together even where vias exist.

What survives untouched: the searches themselves used the correct `Via3` family for layer changes, so the 16,705 / 276,286-expansion exhaustion and the disconnected result stand; the valid-Metal3 counts (339, 7,386) came from geometry clears, not via naming; and the headline `BOUNDED_SINGLE_INCOMPLETE_NO_MUTATION` with no corridor is unchanged. The mechanism description is corrected from "Metal3 saturation / no via" to "Metal3 fragmentation — no passage across the trunk".

Records: `coupled/CORRECTION-via-probe.json` supersedes the `no_viable_via_in_probes` check. The sealed `SESSION-AUDIT.json` was left byte-identical rather than rewritten, because rewriting a receipt's hash set to hide a bad check is exactly the failure this process exists to prevent. Rule adopted: a probe that assembles names from a layer family must assert the set is non-empty and every name exists in the occupancy map — `all()` over an empty set must never read as a pass.

## 2026-11-10 — Exact192 net1336/net1487 pre-screen (component 47): duck-under closed, pair still open

Mapping group 47 (`net1336`, `net1487`; marker `[748220, 197620, 748420, 197820]` nm) with `chimaera-native192-1336-1487-map-20261110` (container `9aa440c0514adaa41f51e908db5b08f2eb9b18ff008634c70e40a82f23989f91`, exit 0) gave 5,944 shapes and 115 special shapes in the window `[731820, 181220, 764820, 214220]`. The topology is the same class as 45: `net1487` path 57 is a 21,640 nm vertical Metal4 trunk and `net1336` path 81 is a 2,880 nm horizontal Metal4 wire crossing it at `(748320, 197720)`. Unlike 45, **both** shorting shapes lie wholly inside the window, so the joint-removal pair model is representable for this group.

Per the agreed plan this was a screen only, with no corridor search. Basis (`screen/prepare-screen.py`, PASS): only `net1336` path 81 removed (616,000 nm² span equality asserted), trunk retained as foreign geometry, 66/47 vias and 9/9 terminals retained. Two screens enumerated the correct `Via3` family at every legal Metal3 node and asked whether any legal Metal3 component spans both sides of the trunk.

Results: Metal3 is 1.23% legal in the 3.9×6.4 µm box (5,314 nodes) and 0.48% on the coarse full-height box (3,441 nodes). Vias are available (211 and 173 viable points), so the area-support rule is not what closes the route. In both boxes **no Metal3 component touches both sides of the trunk** (`0` for each), so there is no passage to stitch a duck-under through. The wide screen subsamples y by 4, and a coarser grid can only add connectivity, so the negative also holds on the fine grid; Metal3 adjacency is index-based and therefore over-connects, which makes the negative conservative in the safe direction.

`SCREEN_NEGATIVE_DUCK_UNDER`: a single-net corridor search here is predicted to exhaust without a corridor, so none was launched. This is a prediction, not an observed exhaustion, and it does **not** close group 47 — the joint pair model is representable and untested, and reconnecting both nets allows moves the screen does not model. Nothing was promoted, no candidate exists, no acceptance gate ran, and Phase 7 remains incomplete.

## 2026-11-10 — Exact192 component 47 joint Metal4 pair bounded search

The exact192 source and group-47 map were revalidated against their pinned hashes. Both shorting shapes fit inside the unchanged 33×33 µm window `[731820,181220,764820,214220]`: `net1336` path 81 is the 2,880 nm horizontal Metal4 wire, and `net1487` path 57 is the 21,640 nm vertical Metal4 trunk. The map has 5,944 regular shapes; the paired search removes only those two shapes and retains the other 5,942 regular shapes, all 115 special shapes, all 113 original vias and all 18 terminals. Independent preparation checks passed; the full-window endpoints and bounds remain inside the fixed diagnostic window.

The pinned worker ran once in `chimaera-native192-1336-1487-pair-search-20261110` (container `239b3ee01ea6dc8a637470ebaba2dce2af42ae9450f0e5c5cc45a31e52ed1858`, network none, user 1000:1000, 4 CPU, 12 GiB), exited 0 without restart or OOM, and spent 16.285 seconds in the search. Variant 0 found a `net1336` A corridor after 556 expansions (cost 2,880); the downstream `net1487` pass, with that A corridor materialized as foreign geometry, exhausted its finite frontier after 180,984 expansions in 15.937 seconds. Variant 1 then exhausted the `net1336` A frontier after one expansion. The terminal label is `A_VARIANT_SEARCH_TERMINAL_FRONTIER_EXHAUSTED_IN_FINITE_MODEL_NOT_IMPOSSIBILITY_PROOF`; this is a bounded result, not a physical impossibility proof.

No complete pair was found. The inherited worker did not persist the rejected variant-0 A path geometry, so that path cannot be independently inspected; this limitation is recorded in `ROUTE-RESULT-REVIEW.json`, and the exited container was not replayed. An initial host log-redirection attempt failed and left an empty file named `ROUTE-CRASH-LOG-01.txt`; it was a capture failure, not a container crash. The full timestamped container log and separate capture-failure receipt are preserved.

No candidate ODB or GDS was created, no route was applied, and no candidate acceptance gate ran. Exact192, the fallback GDS, the fixed 6×4 footprint, and the 20 ns clock remain unchanged. Phase 7 remains incomplete.

## 2026-11-10 — Exact192 component 45 joint Metal4 pair in expanded 60 µm window

The prior 33×33 µm component-45 pair model was correctly marked not representable because net1294 path 88's vertical Metal4 trunk extended outside that box. This session used a fresh 60,000-dbu square centered at marker `(890880, 200000)`, `[860880,170000,920880,230000]`, solely for this diagnostic search. The immutable exact192 ODB remains the source; the fixed 6×4 footprint and 20 ns clock were unchanged.

The successful map covers 18,152 regular and 692 special shapes. Pair preparation removes exactly net1488 path 90, bbox `[890300,199900,891940,200100]` (328,000 dbu²), and net1294 path 88, bbox `[890780,188500,890980,229000]` (8,100,000 dbu²). Both fit wholly inside the box. The remaining model has 18,150 regular and all 692 special shapes; all 103 original vias and 14 terminals are retained. The preparation audit passed 12 explicit checks, including non-empty complete Via2 and Via3 families.

The pinned worker ran once in `chimaera-native192-1294-1488-pair-60um-20261110` (container `eba78b54db993c672ff0d4592a89c8f096e5d65942d9a3d5c2c54a4aea744b72`; network none, user 1000:1000, 4 CPU, 12 GiB) and exited 0 without OOM or restart. Variant 0 found a net1488 A corridor after 288 expansions (0.356 s); the net1294 B search then exhausted its finite frontier after 895,370 expansions (55.263 s). Variant 1's net1488 A frontier exhausted after one expansion (0.316 s). Total worker wall time was 56.151 s. The terminal label is `A_VARIANT_SEARCH_TERMINAL_FRONTIER_EXHAUSTED_IN_FINITE_MODEL_NOT_IMPOSSIBILITY_PROOF`; this is a bounded finite-model result, not physical impossibility.

The inherited worker does not persist the rejected variant-0 A corridor geometry, so that path cannot be independently inspected from this run. The exited container was not replayed. Initial map/setup and local script failures are preserved as separate receipts; the failed map container was not restarted, and the successful map v2 and pair search each ran once.

No complete pair, candidate ODB/GDS, or source mutation resulted. Native/KLayout DRC, exact spacing, area, fanout, antenna, placement, power, ODB→GDS and extracted LVS gates did not run because there is no complete candidate. No promotion occurred; Phase 7 remains incomplete.
## 2026-11-10 — Exact192 component 4 joint Metal2 pair in the 33 µm window

The selected exact192 component contains two Metal2 short-marker records for `_07217_` and `host_interface.program_loader.context_read[0].read_slice[2].reader.words[867]`. The 33,000-dbu square centered at `(731005,334110)` is `[714505,317610,747505,350610]`. Both complete shorting paths, their endpoints, the original vias and terminals fit inside the box. The immutable exact192 ODB remains the source; the 6×4 footprint and 20 ns clock are unchanged.

The map contains 5,763 regular and 94 special shapes. The paired basis removes `_07217_` path 4 (Metal2, 241,000 dbu²) and `words[867]` path 4 (Metal2, 328,000 dbu²), retaining all other geometry, all 94 special shapes, 11 original vias and 6 terminals. The preparation audit passed 12 explicit checks, including complete non-empty Via2 and Via3 families and containment of both removals.

The first pinned pair worker ran once in `chimaera-native192-comp4-pair-33um-20261110` and exited 0 without OOM or restart. Variant 0 found an `_07217_` A corridor after 196 expansions; the `words[867]` B pass reached its 2,000,000 expansion cap at 2,000,001 closed states after 157.299 seconds. This was a search-limit result, not frontier exhaustion. The worker wall time was 158.148 seconds. A distinct extended run used the same geometry and guards with only the per-pass cap increased to 8,000,000; it ran once in `chimaera-native192-comp4-pair-33um-8m-20261110` and exited cleanly. Its `words[867]` B pass exhausted the finite frontier after 3,219,146 expansions in 253.457 seconds; variant 1 then exhausted the `_07217_` A frontier after one expansion. Total wall time was 254.468 seconds. The first A path geometry and materialized shape were preserved. This is finite-model exhaustion, not a physical impossibility proof.

No complete pair or candidate ODB/GDS was created, and no acceptance gate ran. No route was applied, no promotion occurred, and Phase 7 remains incomplete. **Next decision recommended:** revise the 33 µm search-window convention for future rotations. That box excluded component 45's coupled removal, while this component 4 search exhausted only its finite graph. A wider window would be a new diagnostic convention requiring fresh target-history derivation; neither result establishes physical impossibility.
## 2026-11-11 — Exact192 component 8: containment-derived window and bounded Metal4 pair search

After verifying the sealed component-4 session, the immutable exact192 ODB/GDS, the config, the fallback and the 209 dirty paths, this session replaced the fixed 33 µm diagnostic window with a rule-derived one. The rule, recorded in `WINDOW-RULE.json` before any map, is: base = union(33,000-dbu square centred on the marker union, both complete shorting path bboxes, every via enclosure carried on those paths); window = base + 3,000 dbu. The lowest-index untouched v11 group is component 8 (`_09232_`/`net447`, two Metal4 short markers at `[518780,279700,518980,279900]`).

A read-only probe resolved `_09232_` path 2 (960 nm horizontal Metal4, 232,000 dbu²) and net447 path 153 (26,140 nm vertical Metal4 trunk, 5,268,000 dbu²), both via-free, crossing at `(518880,279800)`. net447 spans `309,015..980,305 × 183,815..314,725` dbu, so containing every via and terminal of both nets is infeasible; the window therefore contains the complete removals, their endpoints and on-path vias, and inventories the off-window net447 vias (267 of 276 via boxes) and terminal geometries (18 of 19) that it does not model. The derived window is `[499380,258460,538380,299300]`, 39,000 × 40,840 dbu, a strict superset of the legacy square.

The map container `chimaera-native192-comp8-map-adaptive-20261111` exited 0 and covers 8,436 regular and 244 special shapes; both target paths match exactly and all 98 original vias and 11 terminals are retained. The joint basis removes only the two path shapes (8,436 → 8,434 regular, 244 special retained) and passed 13 preparation checks.

One pinned paired search, container `chimaera-native192-comp8-pair-adaptive-20261111` (network none, user `1000:1000`, 4 CPUs, 12 GiB), exited 0 without OOM or restart in 12.349 s. Variant 0 found an `_09232_` A corridor after 193 expansions (cost 960); the net447 B pass then closed its entire reachable finite frontier at 349,820 expansions in 12.086 s. Variant 1 exhausted the `_09232_` A frontier after one expansion. The terminal label is `A_VARIANT_SEARCH_TERMINAL_FRONTIER_EXHAUSTED_IN_FINITE_MODEL_NOT_IMPOSSIBILITY_PROOF`. No pair, no candidate ODB/GDS, no source mutation and no promotion resulted, and no acceptance gate ran. The inherited worker did not persist the rejected A corridor geometry, so it cannot be inspected from this run.

Two preparation failures and their corrected v2 runs are preserved: a probe assertion that rejected a legitimate via-only path, and a survey lookup that used canonicalized names against escaped ODB net names. Exact192 remains native192 (171 shorts, 21 spacing), inherited KLayout16 and extracted LVS FAIL deficit102; the 6×4 footprint, 20 ns clock, RTL, constraints and fallback are unchanged, as are the 207 other pre-existing dirty files. Phase 7 remains incomplete. The untouched groups are now 32 and 35; literal full-net containment would need 92–110 µm windows for both, so a next session must either formalize a scoped containment rule or use a topology that does not require reconnecting a 26–110 µm span.
## 2026-11-11 — Exact192 component 8: single-net cap-bridge topology

The prior session's hypothesis was that whole-path removal was what made net447 unroutable. This session tested the opposite: keep every shape, remove only the small piece that actually shorts.

A read-only probe over the inherited component-8 occupancy derived a 620-dbu cap. `_09232_` path 2 is a 1,160-dbu Metal4 horizontal at `[518300,279700,519460,279900]`; net447 path 153 is the 26,140-dbu vertical trunk. Removing the sub-span of the trunk that comes within 210 dbu of the horizontal, `[279490,280110]`, leaves two long tails (3,606,000 and 1,538,000 dbu²) whose new ends are `(518880,279390)` and `(518880,280210)` — an 820-dbu bridge. No via or cut lies inside the cap, and `_09232_` is not edited at all.

The probe failed once and the receipt is preserved: one check had a sign error, and another tested bridge-node clearance against every layer, whereas the model bins obstacles by layer and queries only the routing layer's bin. Probe v2 corrected both and passed 12 checks. The derived worker also failed once before any launch, because it still loaded the sealed joint-pair basis and a variant limit that no longer exists; derivation v1 is preserved unused and v2 rewrote those three lines.

The single pinned search, container `chimaera-native192-comp8-capbridge-20261111` (network none, user `1000:1000`, 4 CPUs, 12 GiB), exited 0 without OOM or restart in 2.155 s. net447's bridge pass closed its **entire** reachable frontier at 31,168 expansions in 1.53 s. Result `BOUNDED_SINGLE_NET_INCOMPLETE_NO_MUTATION`; no corridor, no pair, no candidate, no acceptance gate.

A geometry review explains the exhaustion rather than leaving it as a search artifact. Across the whole cap band the only Metal4 channels beside the untouched horizontal are 270 dbu (VGND plate to `_09232_`) and 280 dbu (`_09232_` to the next wall chain), both below the 620 dbu a 200-dbu wire needs with 210-dbu clearance. The trunk column itself is free 279,390 dbu below and 13,170 dbu above, and exactly one foreign shape spans the band on that column: the shorting horizontal. Metal3 offers no channel containing the trunk axis anywhere in the box, matching component 45's corrected "Metal3 fragmentation" mechanism, so the model's four straight 144,000-dbu² support stubs cannot host a layer change.

The bounded conclusion is that this marker is not locally repairable in the Manhattan model, at either length scale: the 26-µm whole-path detour and the 820-dbu cap bridge both exhaust. That is a finite-model result and not a physical-impossibility proof, and the model's Metal3 area support is restricted to four straight stubs, so an L- or T-shaped 144,000-dbu² landing remains untested. Exact192 is unchanged (171 shorts, 21 spacing; KLayout16; LVS deficit102), the 6×4 footprint and 20 ns clock are unchanged, and 209 dirty paths remain with only `flow.md` and `decisions.md` modified. Phase 7 stays incomplete; nothing was promoted, submitted or committed.

### 2026-11-11 — exact192 component 8, third topology class: L/T Metal3 landing

Session `drc-native192-comp8-capbridge-lt-20261111` reopened the same sealed component 8 pair (`_09232_` untouched and blocking, net447 the cap-bridge net, 620-dbu cap, 820-dbu bridge) to test the one relaxation the sealed review named: a Metal3 area support shaped as an L or a T instead of a straight stub.

- Landing-shape probe (`LT-FEASIBILITY-PROBE.json`): the Via3 cell fixes its Metal3 pad at 290x210 or 210x290 (60900 dbu2), so 83100 dbu2 must come from an extension. Across the whole cap box the number of pad-legal positions on the trunk column is 0: NO_LEGAL_VIA3_PAD_ANYWHERE_ON_TRUNK_COLUMN.
- Guard audit (`cap/LT-GUARD-AUDIT.json`): the sealed single-stub rule credited a 465-dbu stem with 93,000 dbu2 of new area, but its true union area is only 128100 dbu2. Exact union area needs 545 dbu along the 290-dbu pad axis and 525 along the 210-dbu axis, so the derived rule is a strict strengthening of the sealed one.
- Guard validation (`cap/LT-GUARD-CONSISTENCY.json`): the derived block, execd against independent brute-force geometry, returned 52 legal minimal landings across 252 calls, justified 200 rejections by per-class maximal-area monotonicity, and produced the exact 525-dbu minimal stem on an empty field.
- Defects caught before launch and preserved: headroom was clamped to zero for obstacles lying behind the stub direction, and the stub rectangle was assembled as [x0,x1,y0,y1]. A third defect, a guard audit with no result field, killed the first container run, preserved as `LT-SEARCH-CRASH-RECEIPT-01.json` together with its exited container.
- Search r2 in container `chimaera-native192-comp8-capbridge-lt-r2-20261111` (pinned image, network none, 4 CPU, 12 GiB, user 1000:1000): exit 0, 3.564 s wall, 2.907636600999467 s search, result `BOUNDED_LT_LANDING_INCOMPLETE_NO_MUTATION`, `FRONTIER_EXHAUSTED_IN_FINITE_MODEL_NOT_IMPOSSIBILITY_PROOF`.
- The run closed exactly 31168 nodes, identical to the sealed straight-stub run on the identical grid and pool. A deterministic search that admitted one extra legal via would have expanded at least one more node, so the relaxation admitted none anywhere reachable. Review: `LT_LANDING_RELAXATION_CHANGES_NOTHING_AT_COMPONENT_8`.
- One chronology append was rolled back to the exact session snapshot because shell quoting expanded its inline code spans; the mangled copy is preserved under `chronology/` and the rollback receipt records both hashes. The entry below is the clean re-append.
- No candidate ODB or GDS was created, no acceptance gate ran, and nothing was promoted. Phase 7 remains incomplete.

## 2026-11-11 - exact192 marker families (analysis only)

Host-only analysis of the preserved exact192 artifacts under `.local-cmos5l/drc-native192-marker-families-20261111/`, no container and no layout written: `scripts/extract-markers.py` (DRC report plus routed DEF), `scripts/local-occupancy.py` (free corridor on Metal2/3/4), `scripts/classify.py` (grouping and report). Inputs are `candidate-whole-die.drc`, `tt_um_chimaera.def` and `sg13cmos5l_tech.lef` from the sealed orthogonal-yfirst run; hashes are in `SESSION-AUDIT.json`.

- The 192 markers are 108 distinct physical defects (1.78x redundancy): 48 net pairs carry more than one marker, the worst six. One long coincident run reports as 3-5 markers, e.g. markers 126-130 on Metal4 with one 136000-dbu2 overlap.
- Layer and mechanism families: Metal2 Short 132 (125 LOCAL_TOUCH, 7 SAME_TRACK_RUN), Metal4 Short 32 (23 LOCAL_TOUCH, 9 SAME_TRACK_RUN), Metal2 Spacing 18 (16 TOUCH, 2 NEAR_GE_100), Metal3 Short 7 LOCAL_TOUCH, Metal3 Spacing 2 TOUCH, Metal4 Spacing 1 NEAR_GE_100. Nine families; the top three hold 85.4%.
- Adding orientation, corridor class and binding layer gives 24 families covering 96.9%, the largest holding 107 of 192. No AREA_OVERLAP marker survives: median short overlap is 40000 dbu2, one 200x200 track contact.
- The binding layer is Metal3 for 166 of 192 markers, Metal4 for 14 and Metal2 for 12; only 2 markers are bound by their own layer. Median binding escape is 440 dbu and 49 markers sit below 400 dbu. This is the measured reason component 8 repairs fail while the marker layer looks open: the capped layer is not where the marker is drawn.
- A parser defect was found and fixed mid-session: relative RECT patches were read as path points, which fabricated die-spanning rectangles and 74 phantom AREA_OVERLAP markers. All 67776 four-value parens in this DEF follow the literal token RECT, so the fix is exact; the first script is preserved as `scripts/superseded-cluster-markers.py`.
- Validation: reconstructed short geometry intersects the marker box for 171/171 shorts and covers at least half the box for 171/171; 171/171 marker nets resolved; no rectangle exceeds 200 um in any dimension; the DEF contains no diagonal point syntax, so the recorded 45-degree-jog escape does not appear in this artifact.
- Bounded claim only: this ranks where room exists and says nothing about repairability. No candidate ODB or GDS, no gate, no promotion, no commit. Phase 7 remains incomplete.

## 2026-11-11 - binding-shape attribution (analysis only)

New session `.local-cmos5l/drc-native192-binding-shapes-20261111/`, host-only, no container, no layout opened or written. `scripts/attribute-binding.py` re-derives the sealed corridor from the occupancy windows and asserts equality with the sealed binding_layer and binding_escape for all 192 markers before recording which rectangles set each escape; `scripts/analyze-binding.py` turns that into union coverage, escape quantisation against the DEF track grid, and the spatial spread of the 108 defects.

- The constraint is one obstacle per defect, not a few shared shapes. 258 pinning shapes on 199 nets cover 108 defects; no shape clears more than 3 defects (2.8%), 239 of 258 pin exactly one. The 10 best shapes clear 16.7% and the 50 best 34.3%. Every defect has at least two pinning shapes (282 pins, mean 2.61, max 9).
- 206 of 258 pins are wire edges - long parallel neighbour wires, median pinned length 6500 dbu - and 52 are short stubs; none is an area block. Defect-weighted that is 230 vs 52, so deleting stubs cannot reach most of the list.
- Escape quantisation explains the repeated 440 dbu: DEF tracks are 420 dbu on Metal3 and 480 on Metal2/4, wire width is 200, so one track channel is 220 per side. 105 of 192 markers sit at exactly 440, both adjacent Metal3 tracks occupied; a further 21 sit at 20 dbu with 10 per side, fully boxed.
- The defects are spatially one band of the die, x 265820-926500 and y 106420-414420 dbu (661 x 308 um), collapsing to 13 clusters at a 20 um chaining radius (largest 43 markers) and 6 at 50 um (largest 111).
- Consequence recorded, not acted on: the smallest clearable unit is a Metal3 track span, so freeing the marker layer cannot move the list and per-marker repair cannot scale. A block-level Metal3 re-route is the only instrument matching the structure of the constraint. Nothing was re-routed, no candidate was made, no gate ran, Phase 7 stays incomplete.
- Three defects in this session's own scripts were found and fixed: a single-side gap compared against a summed escape (13 shapes across 14 markers), coverage summed instead of unioned (>100%), and two stale report statements. Each is recorded in SESSION-AUDIT.json with how it was caught.

## 2026-11-11 - track sizing of the binding wall, and a correction to yesterday's wording

New session `.local-cmos5l/drc-native192-track-vacancy-20261111/`, host-only, no container, no layout opened or written. `scripts/track-map.py` maps every binding-layer pin onto the DEF Metal2/3/4 track grids and groups the wall by track; `scripts/analyze-tracks.py` tests the escape identity, measures track-level compression, and records the correction below.

- The track reading is confirmed geometrically, not just by arithmetic. 398 of 469 pins (84.9%) have their centre exactly on a DEF track and none is edge-aligned; Metal3 is 361 of 378, Metal2 only 6 of 58. 116 of 157 two-sided markers are bracketed by walls on tracks t-1 and t+1 - the walls sit two indices apart because the marker itself occupies the track between them, and no pair of walls sits on directly adjacent tracks.
- The escape identity is `escape = 2*pitch - wall_width - marker_width`, which holds for 113 of 116 bracketed markers; the 3 exceptions each have a wall whose centre is off the track grid. This is why 440 recurs on Metal3: 840 - 200 - 200.
- Correction to the sealed binding-shape session: its report says "105 of 192 markers sit at exactly 440 dbu ... 220 dbu per side". 105 is correct across all binding layers but only 102 are Metal3, and only 57 of those split 220/220. The other 45 are offset inside their own track and split unevenly (245/195, 260/180, ...) while summing to 440, because the identity is independent of the marker's offset. The sealed conclusion is unaffected and now geometrically confirmed; the sealed bytes are untouched and the correction is recorded in this session's SESSION-AUDIT.json under `supersedes`.
- Track grouping does not create leverage. 191 tracks carry all 469 pins; the largest single track pins 5 of 108 defect groups (4.6%); covering every defect takes 190 of the 191. Track-level coverage curve: 10 tracks 25.0%, 25 tracks 40.7%, 50 tracks 56.5%, 100 tracks 70.4%, 191 tracks 100%.
- Cost of the instrument that does match the structure: 195 nets (under 0.5% of the 51,679 routed nets) across 191 tracks and 209 span fragments. Marker footprints total 46.8 um, median 200 dbu - these locate where a track must be free and are explicitly not a reroute length or area estimate.
- Nothing was re-routed, no candidate was made, no gate ran; Phase 7 stays incomplete.
- Defects in this session's own tooling, all fixed and recorded: a draft loop referencing a helper before definition; the identity initially omitting the wall width (reporting 0 of 116); marker intervals described as reroute length; and a "one-sided markers" statement that evaluated to 0.

## 2026-11-11 - rule-deck cross-check of the escape clusters (analysis only)

New session `.local-cmos5l/drc-native192-escape-vs-rules-20261111/`, host-only, no container, no layout opened, no DRC executed. `scripts/classify-escapes.py` tests every sealed escape for exact equality against the deck's Mn.a/b/d/e/g/i/j/k and Vn.a/b/b1 numbers and against the track formula; `scripts/report-rules.py` adds the slack comparison against Mn.b.

- The track reading survives the rule check. **No spacing rule in `sg13cmos5l_tech_default.json` equals 440 dbu**, so the largest cluster cannot be a spacing requirement, and 101 of the 102 Metal3 markers at 440 have their escape predicted by `2*pitch - wall_width - marker_width`.
- 131 of 192 escapes are track-predicted, 11 match a spacing minimum exactly (5 rule-only at 210 = Mn.b; 6 at 350 = Mn.j that are also track-predicted because those markers are 290 dbu wide, 840-200-290 = 350), and 56 match neither. The unexplained set is reported as unexplained rather than rounded onto either model.
- Mn.b (0.21 um, 210 dbu) is the governing same-layer rule for 200-dbu wires. On the 440 cluster, 129 of 227 pinned sides sit at 220 dbu, exactly 10 dbu above the minimum - the neighbours are legal and cannot be nudged closer to make room, which is what makes the corridor real rather than an artefact.
- Mn.e (0.24) and Mn.f (0.60) were NOT evaluated and cannot be dismissed: 17 of 469 pinning rectangles exceed Mn.e's 390-dbu width threshold and two are 23265 dbu (23 um) wide, past Mn.f's 10 um threshold. On those sides the requirement is 240 or 600 dbu, not 210. This is the largest hole in the pass and is recorded as such.
- Nothing was re-routed, no candidate was made, no gate ran; Phase 7 stays incomplete.
- Defects in this session's own tooling, all fixed and recorded: the nested rule table silently yielding zero rules; a TRACKS field-index bug; a "genuine spacing violations" claim the marker-box distance cannot support; the incorrect claim that Mn.e/Mn.f cannot fire; and an audit assert that double-counted the totals key.

## 2026-11-11 - Mn.e / Mn.f resolved: they govern nothing here (analysis only)

New session `.local-cmos5l/drc-native192-mne-mnf-20261111/`, host-only, no container, no layout written, no DRC. Read the actual predicate in `5_17_metaln.drc` instead of paraphrasing it: both augmented rules are implemented as `met_lay.sized(-Mn_e_w/2).sized(+Mn_e_w/2)` followed by `sep(..., projection_limits(Mn_e_cr + 0.001))`. The opening is isotropic, so a shape survives only if BOTH dimensions reach 390 dbu.

- Result: **0 of 469 pinned sides satisfy Mn.e, 0 satisfy Mn.f.** The largest `min(dx, dy)` over all 469 pinning rectangles is exactly 200 dbu, and a merged-layer KLayout probe (all sealed shapes opened per layer) gives opened area 0 on Metal2, Metal3 and Metal4 for both the 0.39 um and the 10.0 um opening.
- Therefore Mn.b = 210 dbu is the governing same-layer space on all 469 sides, and the prior session's slack conclusion stands: the 129 sides at 220 dbu are 10 dbu above the minimum, legal and immovable closer.
- Reversal of record: the prior session's "largest hole" - 17 pinning rects above 390 dbu, two at 23265 dbu (23 um) - is **retracted**. Those 17 are all 200 dbu thick in the dimension the opening removes; the 23265-dbu ones are long wires (23265 x 200 = 23.3 um x 0.2 um) whose parallel run is only 80 dbu, below the 1000-dbu gate regardless. The one-dimensional width test was the mistake.
- Tooling defect fixed in-session: an f-string nesting the same quote character (Python 3.11 SyntaxError) in the report generator.
- Nothing re-routed, no candidate, no gate; Phase 7 stays incomplete.

## 2026-11-11 - the escape identity is n*pitch, not 2*pitch (analysis only)

New session `.local-cmos5l/drc-native192-track-law-general-20261111/`, host-only, no container, no layout written, no DRC. The sealed identity fixed n=2 and a 200-dbu wall, which is why 131 markers were explained and 56 were not.

- Generalised law: `escape = n*pitch - (t_lo + t_hi)/2 - marker_width`, where t_lo/t_hi are the chosen walls' own thicknesses and n is the number of track intervals between their tracks. Verified on **176 of 192** markers in whole dbu, with the wall track indices differing by exactly n as a separate geometric check: n=1 for 33, n=2 for 131, n=3 for 12.
- The remaining **16** markers have at least one wall whose centre is off the track grid; they are listed by index with both wall residuals and are the only corridors the grid does not set. Zero markers are one-sided and zero are on-grid with a non-integer n.
- The 56 the rule session called "neither" reconcile exactly: 28 at n=1, 12 at n=3, 16 off-grid walls (28+12+16=56). Its 125 "track-only" plus 6 "both" is exactly the 131 at n=2.
- Reversals of record: the 5 markers at escape 210 are NOT at the Mn.b rule minimum - they carry a 10-dbu-wide marker, `1*420 - 200 - 10 = 210`; and the 6 at 350 are `2*420 - 200 - 290`, Mn.j only by arithmetic accident. The earlier "rule-only" class is retracted; those numbers are grid arithmetic.
- Repair consequence: the corridor is the maximum the grid allows (220 dbu per side against Mn.b's 210, i.e. 10 dbu of slack). Freeing a marker needs a change of n or an off-grid move, not local spacing tuning.
- No candidate, no gate; Phase 7 stays incomplete.

## 2026-11-11 - provenance of the Mn.e/Mn.f closure (bookkeeping, no new analysis)

Recording that the two Mn.e/Mn.f sessions were not one discovery. `drc-native192-mne-mnf-resolution-20261116-r2` (file mtime older by name is misleading; it predates today's work) already established that no pinning rectangle is wider than 200 dbu transversely and that the 17 "wide" spans, including the 23265-dbu ones, are long 200-dbu-thick wires - so the 240/600-dbu inference was already falsified there, and its result is PARTIAL, not sealed.

What today's `drc-native192-mne-mnf-20261111` adds is the step r2 explicitly left open: a merged-layer KLayout opening probe over the 258 sealed pinning shapes, which returns zero opened area on Metal2/Metal3/Metal4 at both the 0.39 um and 10.0 um openings, plus a per-side predicate evaluation giving 0 of 469 sides satisfying Mn.e or Mn.f. That converts r2's "not resolved by the pin list alone" into "resolved within the sealed shape set", which is still narrower than "resolved for the full layout".

The sealed session was not edited in place; the provenance is recorded in `.local-cmos5l/drc-native192-mne-mnf-provenance-20261111/PROVENANCE.json` and here.

## 2026-11-26 - the exact192 markers are crossings, not corridors (analysis only)

Started the repair screen and had to reframe the problem. Parsing the routed DEF (`tt_um_chimaera.def`, 51,679 nets, 1,034,348 segments) and resolving every marker in `candidate-whole-die.drc` to its two named nets shows the 192 markers are **171 `Short` + 21 `Metal Spacing`**, and that all **171 Shorts are genuine same-layer overlaps inside the marker bbox** (171/171, zero unresolved). Example: net129's Metal2 vertical at x=265920 crosses net14211's Metal2 horizontal at y=295200, and the marker bbox is exactly the 200x200 crossing square. Layers: Metal2 132, Metal3 7, Metal4 32; the 32 Metal4 crossings have no routable layer above.

The 21 spacing markers are the other family: parallel same-layer edges. `_15011_` and `net12845` run Metal2 horizontals at y=115920 and y=116130, a **10-dbu gap against Mn.b=210**.

A conservative layer-hop screen (200-dbu wire, Via1 landing, 210 clearance all round) puts a legal hop at **2 of 171** crossings and blocks 169; 32 of those have no layer above.

Consequence for the sealed chain: the escape identity `n*pitch - (t_lo+t_hi)/2 - marker` still describes where the two nets' Metal3 walls sit and its 176/192 fit stands, but the deck flags an M2/M3/M4 `Short`, so corridor escape is not the mechanism, and "grid-maximal corridors" is not why local repair fails. A crossing cannot be repaired by moving parallel wires apart at all.

Withdrawn in this session: an off-grid metric that read 25.5% overall. The 480/420 `TRACKS` grid does not describe Metal2 horizontals (residues 0/60/120/180/300/420) and via points were emitted as degenerate segments, so `GRID-PROVENANCE.json` is marked `withdrawn_as_evidence`. Host-only, read-only: no DRC, no layout written, no container, nothing promoted.

## 2026-11-26 - rip-up probe in the pinned image: wires yes, selective routing no

After sealing the crossing screen, tested the repair instrument in the pinned LibreLane image (network none, user 1000:1000, 4 cpus, 12 GiB) through `openroad -python`. Rip-up works: 149 of the 169 defect nets had their wires destroyed (`odb.dbWire.destroy`, 51,650 -> 51,501 nets with wires) and 3,672 guides destroyed, and `write_db`/`write_guides` succeed. The re-route does not: **global routing reports "Routed nets: 0" with zero demand on every layer**, both when the wires are destroyed before `global_route -start_incremental` and after it, and with and without `set_nets_to_route` (which exists, signature "set_nets_to_route net_names", but had no observable effect). 20 of the 169 target nets still fail name resolution in odb.

No candidate exists. The probe output `ripup-grt.odb` is a DB with 149 nets deliberately unrouted and is marked in `STATUS.json` as never to be promoted, streamed out, or DRC'd as a candidate. No DRC was run, nothing committed or pushed.

## 2026-11-27 - full rip-up and re-route tested: 4072 markers, worse than the 192 candidate

Found the reason selective re-routing did nothing: **`global_route` skips any net that already has a wire**, so on the intact candidate it saw only 29 stub nets (max degree 1) and reported "Routed nets: 0". Ripping up all 51,650 signal wires and re-running global routing routes them in 6.1 s with 0 overflow and 63.18% usage. Detailed routing is the expensive half: with `droute_end_iter 5` the violation count runs 64,240 -> 53,011 -> 51,720 -> 27,454 -> 19,784 -> 15,226, and the PDK deck on the streamed GDS returns **4,072 markers** (M2.b 3060, M3.b 934, M2.a 48, M4.b 21, M3.a 4, V2.b 2, metal2 off-grid 2, V3.a 1) against the candidate's **192**. Planar re-routing from scratch is therefore 21x worse than the existing route at the available effort; the old route carries many repair iterations that this budget does not reproduce.

Also confirmed in this image: `set_nets_to_route` has no observable effect (0 nets routed in both edit orders), `unset_net_route`/`delete_routing` do not exist (rip-up goes through `odb.dbWire.destroy`), and **there is no net-selective detailed router** - `detailed_route` always re-routes the whole block, so "repair only these 169 nets" cannot be expressed with these tools.

Session `.local-cmos5l/reroute-fullgrt-drt-20261126/`, seal `SEALED_FULL_REROUTE_TESTED_WORSE_THAN_CANDIDATE_ANALYSIS_ONLY_NO_PROMOTION`, 24 artifacts. No candidate produced, no promotion, gate list NOT_RUN, nothing committed or pushed.

## 2026-11-27 - detailed-route effort envelope (`drt-effort-envelope-20261127`)

Session `.local-cmos5l/drt-effort-envelope-20261127/`, seal
`SEALED_DRT_EFFORT_ENVELOPE_EXHAUSTED_ANALYSIS_ONLY_NO_MUTATION`. Analysis only: no database,
netlist, DEF, GDS or configuration was written; the 192-marker candidate is unchanged.

The last open routing-effort option was to keep the production detailed route optimising past
its iteration cap, because violations were still falling when it stopped. The preserved log
`drc-iteration63-delta-20261022/latest-log.snapshot` answers this without new routing:

- 64 iteration points, 71,210 -> 870 violations; the last 8 iterations are 972, 972, 972, 960,
  937, 919, 902, 870, and iteration 17 re-spikes from 3,838 to 9,239, so the curve is not monotone.
- The completed tail iterations cost 2.57, 2.57, 2.44, 2.50, 2.49 h of wall clock at 4 CPUs
  (mean 2.51 h). Averaging every `DRT-0267` line instead is wrong: the log also records short
  probe passes and yields 0.73 h, which was rejected before sealing.
- Geometric fit on iterations 56-63 is 0.98429 per iteration (~1.6%): 282 iterations (~29.5 days
  of continuous 4-CPU time) to reach 10 violations, 427 (~44.8 days) to reach 1.
- The 870 iteration-63 markers (641 `Short`, 229 `Metal Spacing`) collapse to 458 distinct
  (kind, net-pair) sites; 216 net pairs are reported more than once at near-identical bboxes.

With this, all three routing-effort routes are closed: local hop repair (2 of 171 hops legal),
from-scratch re-route (4,072 PDK markers vs 192), and extended iteration (above). Global routing
shows 0 overflow at 63.18% usage, so the obstacle is local density, not wire capacity.

## 2026-11-27 - repository cleanup and density re-placement screen

Cleanup (user-directed): deleted 220 redundant build intermediates - 195 per-iteration
TritonRoute snapshots from `runs/cmos5l-coupled-retry3-20261020-extracted` (keeping only the
highest iteration per directory), `iteration-snapshots.tar.gz` archives, DRT run tarballs for the
three runs that already keep `final/` artifacts, superseded Magic extraction `.ext` copies, and
already-archived inactive intermediates. Measured reclaim 22 GiB (disk used 140G -> 118G,
available 59G -> 81G; repo tree 64G -> 41G). Kept: every git-tracked file, `.local-cmos5l/pdk`,
the reference 192-marker candidate (`drc-1370-1461-orthogonal-yfirst-20261031/candidate.odb`,
sha256 a69bb9825bd54c55...), the DRT effort-envelope evidence, and every run's `final/`
directory. Manifest: `.local-cmos5l/cleanup-20261127/DELETED.txt` (220 rows) and `SUMMARY.json`.
Four docker-created root-owned `.ext` copies could not be removed (0.55 GB) and are counted in the
manifest but not in the measured reclaim.

Density screen: new sealed session `.local-cmos5l/density-replacement-20261127/`, run directory
`runs/density50-20261127`. `density50.json` derives from the production `src/config_merged.json`
with syntax-only edits (integer flags to real booleans; `PDN_*`/`IO_PIN_*` to `FP_PDN_*`/`FP_IO_*`);
the single semantic change is `PL_TARGET_DENSITY_PCT` 70 -> 50, with `DRT_OPT_ITERS` pinned
explicitly at 64. The flow runs inside the pinned image
(`ghcr.io/librelane/librelane@sha256:d109140b8f17...`, OpenROAD `dcf36133a369...`) with the
existing recipe (`--network none --user 1000:1000 --cpus=4 --memory=12g`).

First measurement: global routing at density 50 finishes with 0 overflow at 57.56% total usage
(Metal2 70.14%, Metal3 67.39%, Metal4 26.19%) against 63.18% at density 70. Detailed routing is in
its 0th optimization iteration; observed per-iteration wall time is about 90 minutes at 4 CPUs, so
no marker count exists yet. No candidate has been produced and phase 7 remains incomplete.

---

## Compute envelope change during density-50 DRT (2026-11-28)

Observation 1 - the run was quota-bound, not work-bound. Container `laughing_chaplygin`
was created with the pinned recipe `--cpus=4` (NanoCpus 4e9) on a 12-core host. cgroup
accounting at 07:39Z read `usage_usec 69,722,678,042` (19.4 h of CPU) against
`throttled_usec 124,358,202,339` (34.5 h) over `nr_throttled 171,203` of `nr_periods`
177,952. OpenROAD was already configured `OPENROAD_THREADS 12`, so eight host cores sat
idle while the router waited on its quota.

Observation 2 - the 11:54:19 "elapsed time" logged for DRT optimization iteration 2 was
mostly host suspend, not compute. Kernel journal: `PM: suspend entry (s2idle)` at
02:19:35, `PM: suspend exit` at 13:03:05, i.e. ~10 h 43 m asleep. Net compute for that
iteration was ~1:11 against `cpu time = 04:38:19`, a 3.9x ratio on a 4-core quota, so the
router was saturating its cap the whole time it was awake.

Action: live `docker update --cpus=11 laughing_chaplygin` at 07:40Z. Memory left at 12 GiB
(DRT peak RSS observed 3,488 MB). No restart, no config change, no stage replayed, no
sealed session file edited.

Measured effect:
- cgroup `cpu.max` 400000/100000 -> 1100000/100000; steady utilization 4.0 -> 9.2..10.4 cores;
  throttled time over a 45 s window 220 ms, versus 34.5 h accumulated beforehand.
- DRT iteration 3 versus iteration 2 (same config, same router state, only the quota differs):
  10% checkpoint 03:28 vs 04:53, 40% checkpoint 12:48 vs 23:00 -> 1.80x at 40%, 3.3x versus
  iteration 1's 42:19 at the same checkpoint.
- All-core load moved the reported clock from ~3.66 GHz to ~1.80 GHz, so the 3.2x core-count
  headroom does not appear as 3.2x wall-clock gain; 1.8x is the measured coefficient.

Consequence for evidence: every wall-clock figure in this session before 07:40Z was taken at
a 4-core quota and is not directly comparable to anything after it. Violation counts are not
affected by thread count at fixed seed and fixed iteration index, but that claim is to be
re-checked when the run completes. The 2.51 h/iteration average in
`drt-effort-envelope-20261127/ENVELOPE.json` remains a 4-core number and is not a predictor
for the widened run.

Risk recorded: host suspend cost 10 h 43 m of wall clock. Detailed routing cannot resume from
mid-iteration, so every further suspend adds its full duration to completion.

---

## 2026-12-02 - The density lever is exhausted, and the two remaining artifacts fail
## complementary gates

Observation 1 - `PL_TARGET_DENSITY_PCT` cannot be used to buy routing slack on this design.
A run at 45 was launched against the density-50 predecessor on the theory that five points of
extra whitespace would give the post-DRT diode repair room to converge. It never tested the
theory: the placer refused both targets with `[GPL-0302] Target density 0.4500/0.5000 is too
low for the available free area` and clamped to uniform density 0.7300, because movable cell
area over free core area is about 0.73 on this fixed die. The result is a byte-identical
duplicate, not a data point:

- `39-openroad-globalrouting/tt_um_chimaera.odb`, 39,411,889 B, sha256 prefix `21836b35547d2863`
  in both runs.
- `43-openroad-resizertimingpostgrt/tt_um_chimaera.odb`, 40,031,175 B, prefix `468bef268ba70700`
  in both runs.
- Global routing identical as well: 364,842 final vias, 1,448,133 3D usage, 3,504,520 um of
  wirelength, 50,826 routed nets, and identical DRT iteration-0 partial counts
  (0/0/12775/12775/12775/27411 at 10..60%).

The session was killed rather than continued. Record: `.local-cmos5l/density45-20261202/`
(`density45.json`, `INPUT.json`, `MEASUREMENTS.json`, `flow.log`), status
`KILLED_NO_OP_DENSITY_CLAMPED_AT_0_73_DUPLICATE_OF_DENSITY50`. Any future proposal that spends
a run on the global-placement density target is a known no-op on this die.

Observation 2 - with that lever closed, the question became which existing artifact is closer to
the signoff gate list. Both were audited on the same pinned image with the same tools
(`.local-cmos5l/drt0-pdk-drc-20261202/MEASUREMENTS.json`, status
`AUDIT_COMPLETE_NO_CANDIDATE_PROMOTED`):

- Frozen density-50 `drt-run-0` database (`runs/density50-20261127/45-openroad-detailedrouting/
  drt-run-0/tt_um_chimaera.odb`, 67,637,949 B, prefix `ec48896a38daf6c2`): 4 route violations,
  all Metal2 shorts. LVS 3 net differences against its own step-43 `pnl.v`, both circuits
  51,481 devices. PDK deck 4,132 markers - 4,130 of them `NW.b`, which is a pre-fill artifact
  (the database carries 0 fill and 0 decap cells, and fill is what closes sub-0.62 um N-well
  gaps between neighbours; the same 4,130 are already present at step 43 before any routing),
  and 2 `M2.a`. Antenna 69 net / 73 pin.
- Candidate `a69bb982` (`.local-cmos5l/drc-1370-1461-orthogonal-yfirst-20261031/candidate.odb`):
  192 route violations (171 shorts, 21 Metal Spacing), PDK deck 16 (14 `M2.b`, 2 `M3.b`),
  LVS 102 net differences / 103 errors, antenna 0 net / 0 pin.

The two failures are different shapes, which is the finding: `drt-run-0` is 34x closer on the
connectivity measure that reflects its shorts but fails antenna; the candidate closes antenna and
is far from connectivity closure. The PDK deck cannot be used to rank them, because it does not
see shorts - the candidate's 171 shorts appear only as 14 `M2.b` markers - and the 4,130 `NW.b`
markers describe flow position, not a route defect. The streamout control was faithful:
re-streaming the candidate through this session's own `write_def` and `stream_out.py` reproduced
16 markers in the same two categories.

Consequence: neither artifact can be promoted, `audit-physical-signoff.py` cannot even be run on
either (both lack `final/metrics.json`), and the useful direction is not repair of a finished
layout but closing the antenna gate inside a run that also finishes routing.

---

## 2026-12-03 - Antenna gate moved inside the run: repair-only was disproved, two step
## defects were found, and the heuristic insertion run is routing

Observation 1 - the post-DRT repair path is not a fix, and this is now measured rather than
assumed. `repair_antennas sg13cmos5l_antennanp -diode_only` on the density-50 routed database
does clear antenna, 69 net / 73 pin to 0 / 0, with 79 diode cells, and adds no metal DRC and no
placement illegality. But the repaired layout then fails LVS top-level pin matching with +259
nets, while `drt-run-0` passes the same netgen pipeline, and its GDS carries about 4,400 fewer
routing polygons than the database it came from. The repair moves geometry it does not own.
Record: `.local-cmos5l/diode-only-antenna-20261202/MEASUREMENTS.json`, verdict
`SCREENED_NOT_A_CANDIDATE_NOT_VALIDATED_AS_FIX`. The antenna gate has to close before routing,
or not at all.

Observation 2 - two step-level defects block the in-flow path as shipped, and both are
work-aroundable by configuration on this PDK:

- `Odb.FuzzyDiodePlacement` does `DIODE_CELL.split("/")` and unpacks exactly two values. The PDK
  `config.tcl` sets `DIODE_CELL "sg13cmos5l_antennanp"`, which has no pin suffix, so the step
  dies with `ValueError: not enough values to unpack (expected 2, got 1)`. Setting
  `DIODE_CELL: sg13cmos5l_antennanp/A` fixes it: the LEF macro's pins are `VDD` (power), `VSS`
  (ground) and `A` (input signal), so `A` is the terminal to attach. Both `antenna_repair.tcl`
  and `drt.tcl` split the same string and take index 0, so they tolerate the suffix.
- `GPL_CELL_PADDING` / `DPL_CELL_PADDING` are halved per side (`cell_pad_value / 2` into
  `set_placement_padding -left/-right`), so they only bite at 2, i.e. one site each side, and
  truncate to no padding at 1. At 2, CTS legalization failed on 24 instances, and still on 3
  after widening `PL_MAX_DISPLACEMENT_X/Y`, all at core row ends (`_49977_` nor2 at 5.28/15.12
  um, `_58235__9560` tiehi at 1282.08/7.56 um) where a per-side pad has nowhere to go. Padding
  is therefore infeasible on this die and stays 0; the extra whitespace idea, like the density
  lever, does not exist here.

Observation 3 - because insertion cost had to be chosen before spending another multi-day run,
it was measured offline against the frozen pre-insertion database
(`runs/diode-heuristic-20261203d/39-openroad-globalrouting/tt_um_chimaera.odb`) with
`scripts/odbpy/diodes.py place`, and each probe was then legalized at the flow's default
500/100 um window with `check_placement`:

| threshold (um) | diodes | legalization |
| --- | --- | --- |
| 90 | 33,089 | FAIL, DPL-0036 on 3,095 instances |
| 200 | 17,097 | not run |
| 400 | 4,373 | pass, max move 77.5 um, HPWL +3% |
| 500 | 2,108 | pass, max move 71.8 um, HPWL +2% |
| 600 | 1,335 | pass |
| 700 | 765 | pass |
| 800 | 331 | pass |
| 1600 / 3200 | 15 / 15 | pass |

Insertion is per terminal of each qualifying net, so the 5,828-terminal clock and reset nets are
what make low thresholds explode; 400 was chosen for maximum verified coverage at +2.6% area with
legalization headroom, and `PL_MAX_DISPLACEMENT_X/Y` was left at 500/100 rather than widened, so
placement is perturbed as little as possible. Four attempts were rejected and recorded in
`.local-cmos5l/diode-heuristic-20261203/INPUT.json` (`rejected_attempts`): padding 2 (DPL-0036 on
24 instances), padding 1 (effectively zero, died on the `DIODE_CELL` bug), padding 2 with a wider
window (3 unlegalizable), and threshold 90 (33,089 diodes, DPL-0036 on 3,095).

Observation 4 - accepted run `runs/diode-heuristic-20261203e`, container
`chimaera-diode-heuristic-20261203e`, tag `diode-heuristic-20261203e`, config
`.local-cmos5l/diode-heuristic-20261203/diode-heuristic-e.json` (sha256 `e7dce71c55cd6670`),
launched 2026-12-03 15:05 IST. It is the authoritative density-50 config plus four keys:
`RUN_HEURISTIC_DIODE_INSERTION: true`, `DIODE_CELL: sg13cmos5l_antennanp/A`,
`HEURISTIC_ANTENNA_THRESHOLD: 400`, `DRT_ANTENNA_REPAIR_ITERS: 8`. Density, padding,
displacement and margins are at baseline. Progression:

- Global-routing-stage antenna check reported 170 net / 197 pin; the heuristic inserted 4,373
  diodes; detailed placement legalized 56,182 cells to 768,082.69 um2 total.
- `RepairAntennas` and `CheckAntennas` at steps 43/2 both reported 0 net / 0 pin. The antenna
  gate is closed inside the flow, before routing, without touching routed geometry.
- Step 44 ran post-GRT timing repair, step 46 `DetailedRouting` started, and at the time of
  writing iteration 0 is part-way through reporting 14,179 violations.

Congestion cost of the diodes, measured against the same checkpoint in the density-50 baseline:
iteration-0 at 30% was 12,775 there and 14,179 here, +11%, so 4,373 extra cells and +25% instance
count bought a small rather than a proportional congestion penalty. The baseline needed 48
iterations in `drt-run-0` alone, never converged below 500 violations in that run, and spent
3d17h across four DRT runs before the flow moved on. Nothing in this run is a closure yet: cell
density is 84% of core (768,083 of 916,312 um2) against 70% for the lineage that already ended
with 4 Metal2 shorts, and Magic DRC, RCX, extracted timing and every `Checker.*` step have never
run on any Chimaera artifact.

### 2026-12-03 - Run e was stopped inside detailed routing: antenna proven, routing unproven

Observation 1 - run `runs/diode-heuristic-20261203e` was stopped by user decision at 2026-12-03
23:11 IST, 3h00m into step 46 `DetailedRouting`, inside iteration 6 of `drt-run-0` (20% complete,
last completed iteration 13,505 violations). `docker stop` returned 0 and the container exited 137.
`46-openroad-detailedrouting/drt-run-0/` is empty: no ODB, no `state_out.json`, no `metrics.json`,
no GDS. The last usable database in the run is
`44-openroad-resizertimingpostgrt/tt_um_chimaera.odb`, 41,864,392 B, sha256 `24312fe81c17497a`
(prefix-4096 `fecc78c0e694b43b`), which holds the 4,373 diodes and global-routing guides but no
routed copper. 45 of 46 steps have `state_out.json`; the run produces no auditable artifact and
nothing is promoted.

Observation 2 - the routing trajectory, ours against the density-50 baseline at matched iteration
in `drt-run-0`: 65,118 vs 58,630 (iter 0); 53,438 vs 47,949; 51,556 vs 46,157; 24,362 vs 20,439;
17,123 vs 13,349; 13,505 vs 9,979 (iter 5). The absolute gap shrank from 6,488 to 3,526 but the
relative gap stayed near +35%, so the run was converging toward a worse floor, not merely starting
late. Per-iteration wall time was cheaper than the baseline (24-34 min at iterations 3-5, where the
baseline spent over an hour on iteration 3), so the stopping reason is the trajectory, not the
clock. The baseline is the relevant comparison because it did not converge either: `drt-run-0`
ended at 500 violations after 48 iterations and the flow spent 3d17h across four DRT runs to reach
4 Metal2 shorts.

Observation 3 - the stop was a budget decision, not an observed failure. No DRC, LVS, antenna,
RCX, STA or Magic result exists for this layout, and the iteration-count comparison above is a
progress proxy; the baseline's own run-0 never converged. What run e did establish, separately
from routing, is that heuristic insertion at 400 um closes the antenna gate before copper exists:
170 net / 197 pin at the global-routing stage became 0 net / 0 pin at steps 43/2 with 4,373
diodes, and detailed placement legalized 56,182 cells to 768,082.69 um2 with no illegality.

### 2026-12-04 - The flow already closed the antenna gate with 298 diodes, which reframes run e

Observation 1 - baseline `runs/density50-20261127/42-openroad-repairantennas/1-openroad-diodeinsertion`
inserts only 298 diodes and 12 jumpers to take the same 170 net / 197 pin global-routing antenna
check to 0/0 (170 -> 3 jumpers -> 264 diodes -> 23 -> 9 jumpers -> 31 diodes -> 3 -> 3 diodes), and
step 42/2 confirms 0 net / 0 pin. Run e inserted 4,373 diodes for that identical gate, a 14.7x
overshoot, and detailed routing then diverged to a ~35% relative gap against the same baseline at
matched iteration. Placement target density is not the difference: GPL-0302 clamps the requested
0.5000 to uniform 0.7300 in every run of this design, including the baseline, so the difference at
entry to detailed routing is the diode count alone.

Observation 2 - post-route antenna repair inside DRT does not persist in this image. Baseline
`drt-run-0` runs `repair_antennas` three times and its own check descends 69 -> 8 -> 1, inserting
79, then 8, then 1 diodes, but a read-only `check_antennas` on the saved
`drt-run-0/tt_um_chimaera.odb` still reports 69 net / 73 pin, and the cell census counts 298
antenna diodes - none of the 88 inserted by the repair loop. So the gate drt0 fails cannot be
closed after detailed routing by the flow itself, and the fix has to be pre-routing insertion in
sufficient quantity.

Observation 3 - the accepted configuration is `.local-cmos5l/diode-heuristic-600-20261204/diode-heuristic-600.json`
(sha256 `0586988ef8c8053c`): the density-50 base config plus `RUN_HEURISTIC_DIODE_INSERTION: true`,
`DIODE_CELL: sg13cmos5l_antennanp/A`, `HEURISTIC_ANTENNA_THRESHOLD: 600`, everything else at
baseline including `DRT_ANTENNA_REPAIR_ITERS: 3`. Threshold 600 is 1,335 diodes: above the only
known post-route-clean point (845 diodes in `candidate.odb`, sha256 `a69bb982`), 31% of run e's
count, and legalized in the offline probe with 0.3 um average and 68.7 um maximum displacement, no
DPL-0036. Run `runs/diode-heuristic-20261204f`, container `chimaera-diode-heuristic-20261204f`,
launched 2026-12-04 01:05 IST. In-flow result so far: 1,335 diodes inserted, detailed placement
0.3 um average displacement, `RepairAntennas` added 107 diodes and 8 jumpers, `CheckAntennas`
0 net / 0 pin, detailed routing started 01:19 IST.

Observation 4 - run f was stopped 2026-12-04 21:06 IST at DRT pass 1 iteration 59 with 226
violations, after three consecutive iterations returned exactly 226 and the last of them consumed
4h48m of wall clock (cpu 9h57m). The baseline sits at 16 violations at the same iteration and
reaches 4 at iteration 65. The measured per-pass floors of the baseline run, which is the only run
that got far enough to show the shape, are 4 -> 311 -> 445 -> >=500 across its four passes, with
the antenna repair between passes finding 69/73 then 8/8 then 1/1 and inserting 79 then 8 then 1
diodes. Reported as STOPPED_BY_USER_INSIDE_DETAILEDROUTING_NO_CANDIDATE.

Observation 5 - the post-route antenna repair has no workable mode, measured on the frozen
`drt-run-0` database (sha256 `ec48896a38daf6c2`). `repair_antennas sg13cmos5l_antennanp
-iterations 1 -ratio_margin 10 -jumper_only` inserts 0 jumpers and leaves 69 net / 73 pin
unchanged; diode-only repair (recorded in `.local-cmos5l/diode-only-antenna-20261202`) clears the
checker but fails LVS against its own ODB with 259 extra extracted nets and failed top-level pin
matching. Diode coverage of the failing nets is 6 of 69; the other 63 carry no pre-placed diode, so
pre-routing insertion at 298 to 4,373 diodes was always aimed at a different net set.

Observation 6 - all 73 failing antenna entries are one rule: cumulative Metal3 area ratio, required
200, actual 200.7 to 449.6, median 1.26x over. Taxing Metal3 (the only layer with full global
routing capacity in the accepted config, `GRT_LAYER_ADJUSTMENTS [0.3, 0.3, 0.0, 0.3, 0.3]`) was
screened with a bounded `OpenROAD.GlobalRouting` re-run from
`runs/density50-20261127/38-openroad-stamidpnr-2/state_out.json` and config sha256 `0a98b9f790df2210`:
baseline converges in 4 extra iterations and 22 s, the taxed variant had not converged after 46
extra iterations and 20 minutes and was stopped. Global routing here is within ~4 iterations of the
congestion edge, so capacity cannot be taken from Metal3. Records in
`.local-cmos5l/jumper-only-antenna-20261204/MEASUREMENTS.json`.

Observation 7 - adding the top metal changes the repair mechanism, not just the numbers. With
`RT_MAX_LAYER: TopMetal1` (the PDK default, which this project had narrowed to Metal4) and
`GRT_LAYER_ADJUSTMENTS` restored to the PDK default 0,0,0,0,0 (config sha256 `5e7c525b7be4214e`),
global routing converges in 2 extra iterations against the baseline's 4, and Metal3 length on the 63
unprotected failing nets falls 22.4% (median 7.0% per net, 50/63 improved) against the 21-26% those
nets need. The pre-DRT antenna repair then switched to jumpers: 104 jumpers for 70 nets followed by
21 diodes, then 25 jumpers for 16 nets and 5 diodes, then 3 jumpers for 1 net. The Metal4 baseline
closed the same gate with 12 jumpers and 298 diodes. Jumpers edit the existing wire, so they are the
only repair mechanism here that can be physically real. Bounded run
`runs/tm1-fullcap-20261204`, container `chimaera-tm1-20261204`, steps 01-06 complete, detailed
routing started 2026-12-04 17:30 IST. Records in
`.local-cmos5l/grt-m3capacity-20261204/INPUT.json`.

Observation 8 - the TopMetal1 run was stopped 2026-12-05 18:11 IST inside DRT pass 1 iteration 13
(`runs/tm1-fullcap-20261204`, container `chimaera-tm1-20261204` exited 137, log 133,710 B), and TM1
is now closed on both axes. Antenna: the step-04 repair loop did reach 0 net / 0 pin with 26 diodes
and 132 jumpers against the Metal4 baseline's 298 diodes, which is the win Observation 7 predicted.
Routing: at every equal pass-1 iteration the run is worse - 86,539/68,719/65,838/34,295/25,073/20,214/
17,139/15,475/13,915/11,752/8,032/5,748/4,770/4,048 against baseline's 58,630/47,949/46,157/20,439/
13,349/9,979/7,939/6,665/5,620/5,012/3,514/2,895/2,040/1,683 - and its per-iteration cost rises to
5-6 h CPU (373 min at iteration 13) and stays there, where baseline's falls to 41-48 min by the same
iteration. Compared on CPU time, not elapsed: the logged elapsed values are wall clock and one
baseline iteration reports 89 h of it because of host suspends. A run that is 1.5-2.4x worse per
iteration and does not get cheaper per iteration cannot reach the 65-iteration pass-1 floor that the
baseline itself then failed to hold (4 -> 311 -> 445 -> 500).

Observation 9 - the zero-jumper result survives removing the layer cap. Observation 5's jumper probes
called `set_routing_layers -signal Metal2-Metal4`, so they could be dismissed as having nowhere legal
to jump. Re-run on the same frozen database (sha256 `ec48896a38daf6c2`) with
`set_routing_layers -signal Metal2-TopMetal1 -clock Metal2-Metal4` and all of the empty top metal
available, `repair_antennas sg13cmos5l_antennanp -iterations 1 -ratio_margin 10 -jumper_only
-allow_congestion` still inserts 0 jumpers and leaves 69 net / 73 pin unchanged. This was the last
possible justification for paying TM1's routing cost and it does not exist. Also eliminated at no
cost: 0 of the 69 failing nets are clock nets, so moving the clock off Metal3 would help nothing.
Records in `.local-cmos5l/jumper-tm1-20261205/MEASUREMENTS.json`.

Observation 10 - the antenna gate is mostly a sizing problem, not a routing problem. The rule is
cumulative metal area over gate area, so the denominator is the one term no repair mechanism touches.
On the frozen `drt-run-0` database (sha256 `ec48896a38daf6c2`), swapping every load pin on the 69
failing nets to the next drive strength in the same family (`replace_cell`, `_1 -> _2`, `_2 -> _4`,
`_4 -> _8`, `_8 -> _16`) takes `check_antennas` from 69 net / 73 pin to 19 net / 19 pin - 50 nets and
54 pins cleared, 72-74% - without changing one wire. 287 load pins were candidates, 217 swapped, 70
refused because the PDK ships no larger drive strength for nand3, nand4, a22oi and similar complex
gates; those refusals are the 19 residual nets. Reading is a denominator measurement, not a legal
layout: the swapped masters are wider and their pins moved, so the probe ODB overlaps and its wiring
no longer meets its pins. It is not routed, signed off or extracted, and it does not measure the
cost of 217 larger loads on timing or area. Records in
`.local-cmos5l/gate-area-20261205/MEASUREMENTS.json`.

Observation 11 - the upsize survives the flow's own resizer, and the antenna repair now closes.
Observation 10 measured the denominator on a routed, already-illegal database. The test that matters
is whether the mechanism survives the flow that will own the candidate. The post-CTS-resizer
database (step 37 of `runs/density50-20261127`) was taken, the same 287/217 swap list applied with
`replace_cell`, placement re-legalized with `detailed_placement` (`PLACEMENT_RC 0`, 51,183 instances
before and after), and the result injected as the initial state of a new LibreLane run
(`-i state_39_upsized.json -F OpenROAD.GlobalRouting`, `density50.json`, run directory
`src/runs/upsized-issue1`). Steps 39 and 40 are the flow's own: `check_antennas` reports 169 net /
192 pin against the baseline's 170 net / 197 pin, and `repair_antennas` (240 diodes, 15 jumpers)
reaches **0 antenna violations** where the baseline ended its repair stage at 3. All 217 upsizes are
still present in the detailed-routing input database
(`05-openroad-resizertimingpostgrt`, KEPT 217 CHANGED 0), so the flow's resizer does not undo a
sizing fix - the one unknown between the probe and a candidate. The 70 unchanged instances are
exactly the cells with no larger variant. Detailed routing of this run is in flight; it is the gate
that failed at 69 net / 73 pin, and no result from it exists yet. Records in
`.local-cmos5l/gate-area-20261205/` (`upsize_legalize.tcl`, `02-legal.log`,
`check_upsize_survived.tcl`, `state_39_upsized.json`, `03-flow.log`).

Observation 12 - the sizing lever's price is measured, and it is small. Observation 11 left the cost of
217 larger loads unmeasured, which was the fair objection to the mechanism: clearing the antenna
denominator by upsizing gates could have bought violations with area and timing. On
`src/runs/upsized-issue1` it does not. Standard-cell area is 742,714 um2 against the baseline's
742,494 um2 at the same step (`06-openroad-stamidpnr-3` here, step 44 of `runs/density50-20261127`):
+220 um2, +0.030%, utilization 0.822784 -> 0.823027. Timing is bit-identical at all three corners -
`nom_slow_1p08V_125C` setup WNS -7.510824175195863 ns and TNS -1815.4234398507238 are the same two
numbers in both runs, and fast and typical stay at zero. The 217 upsizes touch no reported path. The
-7.51 ns slow-corner setup failure is therefore pre-existing, not a cost of this work: it is present
in the sealed baseline and has never been addressed. Diodes fall from 298 to 240 (antenna-cell area
1622.07 -> 1306.37 um2), which is where most of the area actually is. Detailed routing is still in
its first pass (iteration 42 of 64, 151 DRC violations against the baseline's 138 at the same
iteration, trajectories 285/193/160 against 223/173/144): routing DRC is marginally worse, inside the
run-to-run noise, and not the gate under test. The gate is DRT's own post-route `check_antennas`,
which found 69 net / 73 pin on the baseline's first pass and forced the diode-insert-and-reroute cycle
that then blew up to 311 and 445 DRC violations. The baseline's first pass took 514 CPU-hours; this
one has 4 cores and no result yet. Nothing here is signoff - one attempt, one corner set, no DRC, LVS
or extracted result from this run.

Observation 13 - the slow corner was never measured after step 12, and when it finally is, it passes.
Every step's metrics from `12-openroad-staprepnr` onward carry
`timing__setup__wns__corner:nom_slow_1p08V_125C = -7.510824175195863` and TNS
-1815.4234398507238 unchanged to sixteen digits for 33 consecutive steps, which is not a series of
measurements. The cause is in the flow: `librelane/scripts/openroad/sta/corner.tcl` defines the corner
dict and then `foreach {corner_name corner_object} [lln::get_corner_dict] { ... break }` - it analyzes
exactly one corner per process, the first, and `or_metrics_out.json` for `06-openroad-stamidpnr-3`
contains only `corner:nom_fast_1p32V_m40C` keys to prove it. So the -7.51 ns that looked like a
standing Phase 7 timing failure is step 12's pre-layout estimate, carried forward as a stored value.
Measured properly (`.local-cmos5l/slowcorner-20261206/sta_two_corners.tcl`, standalone OpenROAD on
`05-openroad-resizertimingpostgrt/tt_um_chimaera.odb` with both Liberty corners, the run's own SDC,
`set_propagated_clock` and `estimate_parasitics -global_routing`): fast-corner worst setup slack
11.143327 ns, which reproduces the flow's `timing__setup__ws__corner:nom_fast_1p32V_m40C = 11.1433`
exactly, and **slow-corner worst setup slack +4.022027 ns, MET**. The setup gate is not what is failing
this design. The pre-layout worst path explains why it looked bad: `rst_n` reaches a flip-flop through
`nand2_1` with fanout 469 and `inv_1` with fanout 331, 26.99 ns of arrival at slow corner with ideal
nets, which placement and CTS buffering resolves. Consequence for gating: `scripts/audit-physical-signoff.py`
reads `timing__{setup,hold}__ws/wns/tns/vio_count__corner:...` straight out of the flow's metrics, so a
candidate judged from `final/metrics.json` alone would be failed on a -7.51 ns number that no longer
describes the design, and equally could be passed on a stale value that hides a real one. Slow-corner
signoff has to come from an explicit all-corner STA of the final database, not from the flow's saved
corner fields. Separately observed and not examined: `design__max_fanout_violation__count` at fast
corner is 413 here against the baseline's 414 - pre-existing, untouched by this work, and not measured
by detailed routing at all.
## 2026-12-06 — Submission blocker isolated to max-fanout; fanout-closure build launched

Re-checked the submission package end to end before starting new work. `scripts/verify-custom-gds.py`
passes 277 hashes, the fixed 6x4/20 ns constraint, and the exact-GDS original precheck; the recorded
physical auditor passes on `runs/cmos5l-residual-sizing-20261019` with the hash-bound grid probe
(DRC, LVS, antenna, disconnected pins, power grid, three-corner setup/hold/slew/cap all clean);
`scripts/verify-submission-route.py` passes route and package identity. The single remaining red item
in the readiness definition is `design__max_fanout_violation__count` = 428 per corner.

Audited what the limit actually is. `default_max_fanout : 8;` is a **library-level** attribute at line
36 of every `sg13cmos5l_stdcell_*.lib`, not a per-cell one, and the resolved SDC sets
`set_max_fanout 10.0 [current_design]`. The pinned checker takes the tighter of the two, so the real
requirement is **8 pins on every net, clock nets included** — not 10. The packaged netlist has 5,827
`dfrbpq_1` flip-flops on 392 `clkbuf_leaf_*` nets (mean 14.9, max 18), so no resize can close this:
the clock tree needs roughly 730 leaves instead of 392. That is why the 217-cell gate-area upsizing in
`upsized-issue1` moves the count by one (414 to 413): it is an antenna lever, not a fanout lever.

Re-read the October fanout screens in this file rather than re-deriving them. `CTS_SINK_CLUSTERING_SIZE: 8`
alone leaves four clock branches at 16 loads; adding the supported `CTS_DISTANCE_BETWEEN_BUFFERS: 100`
gives **zero fanout findings at all three corners** with zero setup/hold/TNS/slew/cap violations
(`.local-cmos5l/custom-gds-fanout-timing-v2-20261020/SCREEN-RESULT.json`, 955 buffers, prepared ODB
sha256 `b6597edc...`, boundary `PLACEMENT_ESTIMATES_ONLY_NOT_ROUTED_OR_EXTRACTED`). The known frontier
of that candidate is routing: a fresh-route diagnostic routed all 51,548 nets with zero overflow but
found 2 fast hold violations and 77 antenna nets, and the stock antenna step adds diode loads that
push 21 signal nets back to fanout 9-15.

Launched `.local-cmos5l/fanout-cts8-20261206/config.json`: the unchanged density-50 production
configuration plus exactly those two supported CTS knobs (thread counts lowered to 6 so it can share
the host with the running detailed router). It stops at `OpenROAD.STAMidPNR-3`, before any detailed
routing, so the post-GRT fanout, fresh antenna and three-corner timing can be measured on the actual
database before days of routing are committed. Antenna on this netlist is to be closed by gate-area
upsizing (no added loads) rather than by diodes, which is what keeps fanout at zero. Nothing in
`submission/`, the production config, or `upsized-issue1` was changed; no commit, push or submission.
## 2026-12-06 — Clock fanout closed (414 to 0) with two supported knobs; route launched

Ran the staged build to `OpenROAD.STAMidPNR-3` (`src/runs/fanout-cts8-1`, 6 threads, ~50 min). Measured
on the database, not on the summary line: clock max-fanout findings are gone. `design__max_fanout` at the
flat fast-corner report fell from 414 in the sealed baseline to **21**, and `checks.rpt` shows all 21 rows
are signal nets at 9-12 pins (`_52655_/Y` 12, `_51146_/Y` 11, three nets at 10, seventeen at 9) — zero
clock nets, zero `clkbuf_leaf_*`. That is the two knobs doing exactly what the October screens promised.
Antenna before repair was 176 nets / 199 pins; the stock step cleared it with 268 diodes, which is what
created the 21 signal findings. Cell area 753,856 µm², utilization 0.835374, hold +0.09085 fast /
+0.017368 typ, setup r2r +4.01 fast / +4.71 slow.

Then ran the supported substitution that puts design repair immediately *after* antenna repair
(`.local-cmos5l/fanout-cts8-20261206/config-postrepair.json`,
`{"+OpenROAD.RepairAntennas": "OpenROAD.RepairDesignPostGRT"}`, resumed at `OpenROAD.RepairAntennas`
from the post-GRT-resized state, `src/runs/fanout-cts8-2`). Result on the measured database:
**max fanout 0**, max cap 0, antenna 0 net / 0 pin, 383 antenna cells, area 754,714 µm², utilization
0.836325, hold +0.057020 fast / +0.017368 typ, setup r2r +4.015238 fast / +4.714385 slow. Two estimated
fast-corner max-slew violations remain; a fresh read-only diagnostic on the final ODB did not reproduce
them (`report_check_types -max_slew -violators`, both analyses, "No paths found"), so they are carried as
an estimated-parasitic artifact to be judged after real extraction. This also re-confirms the stale
per-corner metric finding: the same run records fanout 1247 and slew 1176/1082 at slow and typical while
the register-to-register numbers are clean and only one flat `checks.rpt` exists, so those corner fields
are not measurements of this design.

Launched `src/runs/fanout-cts8-3` from that state at `OpenROAD.DetailedRouting` with the base config, to
run detailed routing and then RCX, STA, Magic/KLayout DRC, LVS and the checkers through to `final`. This
is the submission candidate: fanout-clean by construction rather than by ECO, antenna-clean, and
reproducible from `src/` with two supported CTS settings. Detailed routing is the same wall as before
(514 CPU-hours on the baseline), so this is a multi-day run, not a same-day result. `submission/`, the
production config and `upsized-issue1` remain untouched; no commit, push or submission.


Observation 14 - the detailed-routing stall was a stale-guide problem, and a fresh global route fixes it.
`src/runs/fanout-cts8-3` (launched 2026-12-06 14:56 from `fanout-cts8-2`'s `STAMidPNR-3` state) never
finished its 0th detailed-routing iteration. Its log stopped at `Completing 30% with 14197 violations`
after 14 minutes and wrote nothing more for 4 h 36 m, while the container stayed healthy throughout
(openroad PID 8, 12 threads, 2.8 GB RSS, 22 h CPU consumed, empty `error.log`). The comparable fresh
DRT in `upsized-issue1` completed its whole 0th iteration in 55 m 33 s with that same 30-40% chunk
taking 5 m 10 s, so this was not the ordinary multi-day cost of routing.

The netlist that run was routing had gained 268 antenna diodes in `fanout-cts8-1`'s `RepairAntennas` and
115 more in `fanout-cts8-2`, plus the CTS clock buffers, all after the last `OpenROAD.GlobalRouting`
(step 39 of `fanout-cts8-1`, 30 s). `fanout-cts8-2` resumed at `RepairAntennas` and `fanout-cts8-3`
resumed at `DetailedRouting`, so no global route ever saw that netlist. The test was to rerun global
routing on it: `src/runs/fanout-cts8-4` launched 2026-12-06 19:51 from the same post-antenna state with
`-F OpenROAD.GlobalRouting` and the base config, and its detailed routing passed the same 30% mark at
20:37 and finished the 0th optimization iteration in 35 m 49 s at 62,832 violations / 56,212 at 100%.
The stall is therefore a guide/netlist mismatch, not a property of the design.

`fanout-cts8-4` itself is not the candidate, and stopping it cost one hour rather than a submission.
With global routing rerun on the antenna-repaired netlist, `CheckAntennas` found 59 net / 62 pin
violating pins, `RepairAntennas` inserted 67 further diodes (383 -> 450 antenna cells) and the pass was
then clean, but those diodes land on buffer outputs that already drove 8 pins, so `STAMidPNR-3` reported
`max fanout violation count 12` - twelve clock-tree buffers at 9 pins, all `(VIOLATED)` against the
library limit of 8. The base Classic flow has no design repair between antenna insertion and detailed
routing; only the substituted `OpenROAD.RepairDesignPostGRT` step fixes it, and `fanout-cts8-4` was
launched without that substitution.

`src/runs/fanout-cts8-5` is the candidate. Launched 2026-12-06 20:13 from `fanout-cts8-2`'s
`STAMidPNR-3` state with `-F OpenROAD.GlobalRouting` and `config-postrepair.json` (density 50,
`CTS_SINK_CLUSTERING_SIZE 8`, `CTS_DISTANCE_BETWEEN_BUFFERS 100`, the `RepairAntennas ->
RepairDesignPostGRT` substitution), so it reruns global routing on the antenna-repaired netlist and
then repairs fanout after the diodes are placed. Its pre-route state is clean on every structural gate:
`05-openroad-repairdesignpostgrt-1` leaves 450 antenna cells, area 755,166 um2, utilization 0.836826,
and `07-openroad-stamidpnr-3/checks.rpt` reports `max fanout violation count 0`, `max slew violation
count 0`, `max cap violation count 0` with `antenna__violating__nets 0` / `pins 0` at step 04. Detailed
routing then ran 0th iteration in 35 m 49 s (62,832 -> 7,037 violations by the 8th iteration, 4 h wall
clock). This is the state the submission rests on: fanout closed by supported configuration rather than
post-route edits, on guides that match the netlist.

### 2026-12-08 - Observation 15: DRT pass 1 hit the iteration cap at 336 shorts; the antenna repair then restarted routing at 14,632

Observation 1 - `runs/fanout-cts8-5` detailed routing (step 08) completed its first pass at
2026-12-08 09:17 IST after **64 of 64 `DRT_OPT_ITERS` iterations**, cpu time 114:52:04 / elapsed
36:56:24, peak memory 2,935.19 MB. The final first-pass floor is **336 violations, not zero**.
Trajectory tail: 62,832 (iter 1) -> 24,046 (4) -> 7,037 (9) -> 2,401 (15) -> 944 (30) -> 548 (45)
-> 494 (47) -> 443 (53) -> 379 (58) -> 347 (62) -> 336 (63, 64). The last three iterations were
flat at 336, so the cap is not the only thing that stopped convergence.

Observation 2 - composition from `08-openroad-detailedrouting/tt_um_chimaera.drc` (336 entries,
1008 lines): **259 Short + 77 Metal Spacing**, all on Metal2 (262), Metal3 (44) and Metal4 (30),
with **191 distinct nets** involved and no single net above 14 entries. This is signal-net
congestion, not a clock-only or antenna-diode-only artifact: 0 clock leaves appear among the top
ten offenders and the clock appears only as `clknet_leaf_103_clk` with 6 entries.

Observation 3 - the in-step antenna loop then ran on the routed database:
`check_antennas` reported **53 net / 54 pin** violations that detailed routing itself created
(pre-route the same design was 0/0), `repair_antennas -ratio_margin 10` inserted **56 diodes**, and
a second `detailed_route -droute_end_iter 64` pass (`drt-run-1`) started from **14,632** violations,
falling to 7,144 (iter 2) and 6,522 (iter 3) in ~2 h of 6-thread routing. This reproduces the
documented pass-floor escalation (4 -> 311 -> 445 -> >=500 in the earlier lineage) on the new
netlist: post-route antenna repair costs a restart, not an increment.

Observation 4 - saved state: `drt-run-0/tt_um_chimaera.odb` (68,913,822 B) and
`drt-run-0/tt_um_chimaera.drc` (44,802 B) exist, so the 336-short first-pass database is auditable.
`drt-run-1/` is still empty and no `or_metrics_out.json` has been written. Nothing in this step is
a closure; the pass-2 floor has to beat 336 before it is an improvement, and only 0 closes the gate.

Observation 5 - cost note: pass 1 alone is the single largest step cost in this lineage at
36:56:24 wall / 114:52:04 cpu. A full pass 2 to its own 64-iteration cap would cost comparable
compute; the decision to spend it is separate from the measurement recorded here.

### 2026-12-08 - Pass 2 of `fanout-cts8-5` was stopped at 988: the fanout gate and the route gate are in conflict

Observation 1 - the trajectory, read straight from the log. Pass 2 started at 14,632 after the
pass-1 antenna repair (53 global-routing violations, 56 diodes inserted), fell to 7,144 in its
first iteration, and then flattened: 2,386 at the 12th, 1,154 at the 32nd, 1,025 around the 40th,
and 989/989/989/988 at the 47th through 50th. Pass 1 at the same iteration index was 470, and pass
1 reached 336 at the 62nd and held it through the 64th cap. Pass 2 is therefore 2.1x behind the
pass that already failed, and has been flat within 1 violation for four consecutive iterations.
Its floor is 700-900, not 0. The container `chimaera-fanout-cts8e` was stopped 2026-12-08 23:35 IST
at the 50th iteration of pass 2 (988 violations, log last flushed 19:23 IST, cpu 400% of a
6-thread allocation, RSS 2.83 GiB up to that point), after 14.3 h of wall clock in pass 2 against
pass 1's 36:56:24 wall / 114:52:04 cpu. Saved state: `drt-run-0/tt_um_chimaera.odb`
(68,913,822 B) and `drt-run-0/tt_um_chimaera.drc` (44,802 B); `drt-run-1/` is empty; no
`or_metrics_out.json` was written; the container is removed. This is a negative result, not a
closure.

Observation 2 - the mechanism is now identified exactly, and it is not a tuning problem. Every one
of the 428 fanout findings in `.local-cmos5l/fanout-applicability-20261020.json` is the same object:
a generated `clkbuf_leaf_*_clk/X` (`sg13cmos5l_buf_8`) driving 18 sinks against the Liberty default
limit of 8 (`fanout-connectivity-20261020.json` gives the same 428 rows with `signal_type: CLOCK`).
There are 5,827 sequential cells and 392 leaves in the packaged lineage, so a limit of 8 needs
roughly 730 leaves: about 340 additional clock buffers and roughly double the clock net count, paid
for out of routing capacity the core does not have. The price is measured on the two netlists:
the packaged database starts detailed routing at 471 violations and reaches 0 in seven iterations at
0.8255 utilisation, the CTS-8 netlist starts at 9,892 and needs more than 128 iterations to floor at
336 at 0.8368 over the same core. `CTS_SINK_CLUSTERING_SIZE: 8` did exactly what it was asked to do
(fanout 0, antenna 0/0) and the routing gate moved out of reach as a direct consequence.

Observation 3 - every lever that could have paid for the extra clock capacity was already measured
closed before this run: Metal3 capacity tax (Obs 6, no convergence after 46 iterations where baseline
needs 4), TopMetal1 (Obs 7 and 8, 1.5-2.4x worse at equal iteration and 5-6 h CPU per iteration),
density (clamped), post-route diode and jumper antenna repair (Obs 5 and 9). Combined with
Observation 2, this says fanout <= 8 and route DRC = 0 are not simultaneously reachable by
configuration on this netlist at this area. The only remaining lever is design-level, fewer clocked
leaves or a smaller clock tree, which sits outside the permitted change set (no RTL changes) and
needs an explicit decision. Nothing here closes Phase 7.

## 2026-12-09 - 8x4 scoping opened (G1 floorplan measurement)

The competition permits 8x4 tiles (~1.0 mm2); the shipped implementation uses 6x4. This
records the first measurement of what the unused area buys for the unresolved max-fanout
finding, done additively with no change to the packaged implementation.

Platform prerequisites were checked rather than assumed: `tt/tech/ihp-sg13cmos5l/def/
tt_block_8x4_pgvdd.def` already exists, `tile_sizes.yaml` already carries `8x4: "0 0
1724.16 710.64"`, and `tt/project.py:483 create_user_config()` derives both `DIE_AREA`
and `FP_DEF_TEMPLATE` from `info.yaml`'s `tiles`. The tile change is therefore one
upstream field, not a hand-built floorplan.

G1 ran `OpenROAD.Floorplan` only, through the pinned image, with a scoping config
(`scoping/8x4/config-8x4.json`) that copies `src/config_merged.json` and replaces only
`DIE_AREA` and `FP_DEF_TEMPLATE`, rebasing the `dir::` paths so nothing under `src/` is
touched. The 8x4 template applied cleanly: die bbox `0 0 1724.16 710.64`, die area
1,225,260 um2, core area 1,208,170 um2 against 902,417 um2 at 6x4 (+33.9%). The
packaged netlist's stdcell area of 744,929 um2 would sit at 0.6165 utilization instead
of 0.8255; the fanout-8 netlist at 0.8368 utilization at 6x4 would sit at 0.6251.
Core aspect ratio goes from 1.81 to 2.43, which is the new cost: the core is 34% wider
at unchanged height, so wires to the far columns get longer.

The mechanism this targets is congestion, not area: the extra ~380 clock buffers needed
for 8 sinks per leaf cost only ~9,000 um2 (380 x 23.6 um2, from `clock_buffer` area
13,491.9 over 572 instances in the packaged metrics), about 1% of the design. The
measured evidence for congestion is in the failed attempt's own configuration:
`fanout-cts8-5` requested `PL_TARGET_DENSITY_PCT = 50` and achieved 0.8368, because a
fixed 6x4 die could not deliver the spreading the placer was asked for. At 8x4 a 50-65%
target is physically reachable, so the placer gets the room it asked for. That is why
this is a different experiment from the two already measured dead, not a rerun.

Scope recorded in `scoping/8x4/SCOPE.md`: gates G2 (post-CTS all-corner STA, ~30 min,
kill if slow-corner setup slack falls under 0.2 ns against the +0.7806 ns baseline),
G3 (DRT to 0 without repeated antenna reroute), G4 (full signoff and precheck), with
the measured 3.72 h full-flow cost and the 170 min Magic DRC step as the real budget.
Two decisions were deferred rather than taken: no edit to `info.yaml`, `src/`, or
`submission/`, and no parameterisation of the five 6x4 guard scripts in place, because
those scripts are part of the argument that the shipped package is valid.

Baseline re-verified after G1, unchanged: `submission/MANIFEST.json`
78bd2bf09f0e2a69..., GDS ff87a5a21c3f39ea..., `verify-custom-gds.py` PASS on 277 package
hashes, and `git status` clean for `submission/`, `info.yaml`, `src/user_config.json`
and `src/config_merged.json`. Scoping lives on branch `scoping-8x4` at ee3a34f,
uncommitted.

### 2026-12-10 - 8x4 G2 and G3: routing closes at 0 DRC where 6x4 held 336, and the fanout count falls 428 -> ~60

Observation 1 - G2, post-CTS all-corner STA. The Classic flow's mid-PNR STA step reports only one
corner per invocation, so the kill criterion was measured by driving the same `OpenROAD.STAMidPNR`
step once per corner, the way `scripts/screen-post-route-eco.py` already does:
`scoping/8x4/checks/all-corner-sta.py`, run on both the 8x4 state and the `fanout-cts8-1` post-CTS
state. Both are the fanout-8 tree (`CTS_SINK_CLUSTERING_SIZE = 8`), so the only difference is the
die. 8x4: slow +4.31194 setup / +0.587958 hold, typ +9.96703 / +0.274073, fast +11.2547 / +0.100196,
worst setup skew 0.476914. 6x4 control: slow +4.61867 / +0.59181, typ +10.1721 / +0.27646. Zero
setup/hold/slew/cap/fanout violations in both at this stage. The wider die costs **0.307 ns of
slow-corner setup at post-CTS**, well inside the 0.2 ns kill threshold that was set against the
+0.7806 ns signoff baseline.

Observation 2 - the mechanism behind the 6x4 fanout-8 failure is now measured, not inferred. At the
same stage the two builds carry essentially the same repair cost: 6x4 post-CTS resizer inserts
11,729 timing-repair buffers / 143,588 um2 and lands at 0.8368 utilization; 8x4 inserts 11,565 /
141,806 um2 and lands at **0.6189**. The fanout-8 netlist needs ~142,000 um2 of repair buffers
either way - the extra area does not reduce the netlist, it just gives it room. That is why 8x4 is
a different experiment rather than a rerun.

Observation 3 - G2/GRT headroom. Global routing demand is the same absolute amount in both builds
(8x4 358,786 vs 6x4 357,871) spread over a 33.9% larger grid: total usage **43.91% vs 58.50%**,
Metal2 60.61% vs 70.84%, Metal4 16.37% vs 27.64%, zero overflow on every layer in both. Total
wirelength is 3,490,444 um against 3,549,621 um, i.e. 1.7% *shorter*, so the spreading did not buy
routing at the price of wire.

Observation 4 - G3, detailed routing: **0 violations**, `route__drc_errors = 0`, and the step's
`tt_um_chimaera.drc` report is 0 B with an empty-item `drc.xml`. Four `detailed_route` passes ran
(the antenna loop restarts each time): 143 -> 40 -> 27 -> 0, then 76 -> ... -> 0, then 172 -> ... ->
0, then 402 -> 141 -> ... -> 2 -> 0. The restart escalation that made 6x4 unclosable
(4 -> 311 -> 445 -> >=500) does not occur: the worst restart peak was 402 and every pass converged.
Route wirelength 2,687,064 um, 365,722 vias, step runtime **5:47:52**.

Observation 5 - extracted-parasitic signoff STA, same measurement as the packaged package
(`OpenROAD.RCX` then `OpenROAD.STAPostPNR`, `scoping/8x4/checks/extracted-sta.py`), against the
6x4 package's `12-openroad-stapostpnr`:

| corner | 6x4 setup / hold | 8x4 setup / hold |
|---|---|---|
| slow 1p08V 125C | +0.7806 / +0.5980 | **+0.4010 / +0.6210** |
| typ 1p20V 25C | +7.9465 / +0.2413 | +7.7554 / +0.2918 |
| fast 1p32V m40C | +11.0994 / +0.0249 | +11.1592 / +0.1034 |

Zero setup and zero hold violations at all three corners. Slow-corner setup margin is halved
(+0.4010 vs +0.7806) but the +0.2 ns kill criterion is met, and hold at the fast corner improves
from +0.0249 to +0.1034.

Observation 6 - the fanout finding moves from 428 to 58/59/62. Counted the same way the package's
428 was counted, from the signoff `checks.rpt` max-fanout section of each corner: slow 58, typ 59,
fast 62. This is a 7x reduction and **not a closure**. Three new defect classes appear on the wide
die that the 6x4 package does not have: 287 max-slew violators at the slow corner (0 at typ and
fast), and 14/15/18 max-cap violators across the corners (package: 0 and 0).

Observation 7 - confound to state plainly: this build ran `PL_TARGET_DENSITY_PCT = 60`, the
midpoint of the 50-65 window the scoping set as reachable at 8x4, while the packaged 6x4 used 70.
Some of the timing and slew degradation is the density choice rather than the die width, so 60 vs
70 is an open variable, not a settled one.

Observation 8 - not yet run for 8x4: `Checker.TrDRC`, fill insertion, the antenna checkers,
Magic/KLayout DRC, LVS and the Tiny Tapeout precheck. The 0 DRC above is the router's own report,
not a signoff pass. Nothing here was packaged, and `submission/` is untouched (verified: MANIFEST
`78bd2bf0...` and GDS `ff87a5a2...` unchanged, verifier chain still PASS).

Observation 9 - cost: 10-11 min from synthesis to global routing (resume re-runs the flow from lint
into new step numbers rather than reusing the earlier steps), 5:47:52 for detailed routing, ~2 min
for RCX + three-corner signoff STA. A G4 pass adds the measured ~3.72 h of 6x4 signoff, dominated by
`19-magic-drc` at 170 min.

## 2026-12-10 — 8x4 G3 follow-up: density is inert, the electrical repair is cheap

Second entry for the day. Three measurements, one of them a negative result that closes an
open variable rather than a failure to report.

**1. `PL_TARGET_DENSITY_PCT` 70 does not change this design.** `scoping/8x4/config-g2-d70.json`
is the density-60 config with that one key set to 70. It reached `OpenROAD.GlobalRouting`
(`scoping/8x4/runs/g2-d70/39-openroad-globalrouting`) in 12 minutes and reported
`design__instance__utilization` 0.6192 against the density-60 build's 0.6189, with **identical**
electrical counts per corner: 1176 slow slew, 1082 typ slew, 1247 slow fanout, 12 slow cap. At
8x4 the placer never approaches either target, so the target is a non-binding upper bound and
the 60-vs-70 question posed in `SCOPE.md` §10a has no answer to give. The run was stopped after
global routing rather than spending another ~6 h on detailed routing for a netlist whose defect
counts are already known to be unchanged. Nothing was learned about route DRC at density 70, and
that is the limit of this entry: it is a statement about electrical counts, not routability.

GRT wirelength did move: 3,365,899 µm against 3,490,444 µm at density 60, a 3.6% reduction.
Placement therefore differs slightly between the two runs even though the utilisation cap never
binds, so the two builds are not byte-identical anywhere past global placement.

**2. The 8x4 build fails the flow's own electrical gates.** The counts above are the metrics that
`Checker.MaxSlewViolations` and `Checker.MaxCapViolations` consume, and both are configured with
`MAX_SLEW_VIOLATION_CORNERS = ["*"]` / `MAX_CAP_VIOLATION_CORNERS = ["*"]` in the inherited
config. A full flow run of this build would stop at those checkers. The packaged 6x4 run passes
them at 0 slew / 0 cap, and it survives 428 fanout rows only because `MAX_FANOUT_VIOLATION_CORNERS`
is empty by default. That asymmetry, not the fanout count, is the real difference between the two
builds: fanout is unenforced for both, slew and cap are enforced and only 8x4 violates them.

**3. A repair pass clears almost all of it.** `scoping/8x4/checks/repair-screen.tcl`
(evidence `scoping/8x4/runs/repair-screen/report.{before,r1,r2,r3}`) reads the routed ODB plus the
extracted SPEF, tightens `set_max_transition` / `set_max_capacitance` **only** on pins that are
already violating (60% / 70% of their own reported limit in round 1, 80% of the observed value in
later rounds), and runs `repair_design -max_utilization 85`. No constraint is loosened and no
other pin is given a new limit.

| | before | after round 1 | after rounds 2-3 |
|---|---:|---:|---:|
| max fanout, per corner | 44 / 44 / 44 | 0 | 0 |
| max slew, slow | 287 | 27 | 27 |
| max cap, slow / typ / fast | 14 / 15 / 18 | 3 / 4 / 4 | 3 / 4 / 4 |
| design area (µm²) | 749,510 | 749,910 | 749,910 |

Round 1 inserted 46 buffers in 61 nets and resized 18 instances for +400 µm². Rounds 2 and 3
tightened the same 27 slew / 11 cap pins and changed nothing: `repair_design` declines, so the
residual has no further upsizing or buffering available. The residual is marginal - the worst
remaining slew is 2.7338 ns against a 2.5074 ns limit, and most of the rest are within 0.02 ns of
it, with the cap pins in the same shape.

This is a **screen, not a measurement**. Newly inserted cells have no extracted parasitics, so
their RC is the `set_wire_rc` estimate, and the repaired database was never routed. The numbers
say a repair exists and is small; they do not say the repaired design routes at 0 DRC, extracts to
the same slack, or signs off clean. Those are reroute + re-extraction + full G4 work.

**Corrections carried into the docs.** The signoff fanout count for this build is **44 at every
corner**, not the 58/59/62 recorded earlier today - the earlier figure came from counting raw
`(VIOLATED)` lines instead of the `max fanout violation count` summary lines, and the summary is
authoritative. `scoping/8x4/SCOPE.md` §10a now carries the corrected number and points here, and
`decisions.md` carries an appended correction of the packaged 428-row description (388 clock
leaves at fanout 10-18 plus 40 non-leaf rows, not "428 clock-leaf rows at fanout 18").

**What this changes in the plan.** Density is no longer an open variable. G4 remains unstarted,
and the argument for starting it weakened rather than strengthened: the repair screen shows the
8x4 build needs an ECO that the Classic flow does not provide (there is no post-route resizer step
between `DetailedRouting` and signoff in 3.1.0.dev3, only `RCX` -> `STAPostPNR`), so a clean 8x4
signoff is a code change plus a reroute, not a config rerun. The 6x4 package in `submission/` is
untouched: `submission/MANIFEST.json` 78bd2bf09f0e..., GDS ff87a5a21c3f..., zero dirty files.

## 2026-12-11 — 8×4 residual closure attempt: probe, ECO, reroute

Branch `submission-8x4` (commit `4f299a4`), pinned image, PDK under
`/work/.local-cmos5l/pdk`. Everything below is scoping output under
`scoping/8x4/runs/`; `submission/` is untouched.

### Evidence that came first

| Script | Output | Result |
|---|---|---|
| `checks/repair-probe2.tcl` | `runs/repair-probe2/` | one `repair_design -slew_margin 0.5 -cap_margin 0.2`: 466 → 26 violating rows, fanout 0 |
| `checks/residual-classify.tcl` | stdout | survivors are logic nets (`nand2_1`/`nand3_1`) and CTS clock buffers |
| `checks/residual-classify2.tcl` | stdout | survivor nets carry 1–2 loads after splitting — the SPEF was stale |
| `checks/eco-close.tcl` | `runs/eco-close/` | first ECO: cap fixed, slew 53 → 12, buffers placed at the load end |
| `checks/eco-close2.tcl` | `runs/eco-close2/` | midpoint placement, six rounds, stuck at 12 — stale-SPEF trap |
| `checks/eco-close3.tcl` | `runs/eco-close3/` | single pass, but placement-estimated parasitics are useless: 1,690 pseudo-violations |
| `checks/eco-close5.tcl` | `runs/eco-close5/` | final ECO: 8 upsizes + 8 midpoint splits, `tt_um_chimaera.eco.odb`, 750,057 µm² |

Why the screen stalled, in one line: `repair_design` clears what it can (fanout,
most slew), the survivors are nets it will not split and clock nets it cannot
touch, and the cap limit is a library-wide 0.3 pF that upsizing does not raise.

### Reroute invocation

State injection rather than a full rebuild: the ECO database replaces the `odb`
(and `sdc`) of the routed step's saved state, and the flow restarts at detailed
routing, continuing through TrDRC, fill, RCX, signoff STA, Magic/KLayout DRC, LVS
and the prechecks.

```
python3 - <<'PY'
import json
d = json.load(open("scoping/8x4/runs/g2-fanout8/84-openroad-detailedrouting/state_out.json"))
d["odb"] = "/work/scoping/8x4/runs/eco-close5/tt_um_chimaera.eco.odb"
d["sdc"] = "/work/scoping/8x4/runs/eco-close5/tt_um_chimaera.eco.sdc"
d.pop("def", None)
json.dump(d, open("scoping/8x4/runs/eco-close5/eco-state.json", "w"), indent=2)
PY

docker run -d --rm --name chimaera-g4-eco --network none --user 1000:1000 \
  --cpus=10 --memory=16g -v "$PWD":/work -w /work \
  ghcr.io/librelane/librelane@sha256:d109140b8f17fc54f4fca998beb8124f4949404ec52e339eebd2250854a18b5a \
  librelane --pdk-root /work/.local-cmos5l/pdk --pdk ihp-sg13cmos5l --manual-pdk \
  --design-dir /work/scoping/8x4 /work/scoping/8x4/config-g2-fanout8.json \
  --run-tag g4-eco -j 10 -F OpenROAD.DetailedRouting \
  -i /work/scoping/8x4/runs/eco-close5/eco-state.json
```

Measured open items at the time of writing: the reroute was in track assignment;
no DRC, extraction or signoff number exists for it yet, and the 8×4 package still
has no G4 evidence.

## 2026-12-12 — 8×4 G4 attempt 1 (`g4-repair`) and attempt 2 (`g4-eco3`)

### Attempt 1 — rebuild the tail with the post-GRT design repair enabled

```
docker run -d --rm --name chimaera-g4-repair --network none --user 1000:1000 \
  --cpus=10 --memory=16g -v "$PWD":/work -w /work \
  ghcr.io/librelane/librelane@sha256:d109140b8f17fc54f4fca998beb8124f4949404ec52e339eebd2250854a18b5a \
  librelane --pdk-root /work/.local-cmos5l/pdk --pdk ihp-sg13cmos5l --manual-pdk \
  --design-dir /work/scoping/8x4 /work/scoping/8x4/config-g2-fanout8.json \
  --run-tag g4-repair -j 10 -F OpenROAD.GlobalRouting \
  -i /work/scoping/8x4/runs/g4-repair-state.json \
  -c RUN_POST_GRT_DESIGN_REPAIR=true \
  -c GRT_DESIGN_REPAIR_MAX_SLEW_PCT=30 -c GRT_DESIGN_REPAIR_MAX_CAP_PCT=20
```

State came from `g2-fanout8/77-openroad-stamidpnr-2/state_out.json`. Step runtimes:
global route 00:00:26, post-GRT design repair 00:00:53, detailed routing 05:44:16,
Magic DRC 02:12:12, KLayout DRC 00:13:50, LVS 00:00:22, signoff STA 00:00:42.

Result: route DRC 0, Magic DRC 0, KLayout DRC 0, LVS 0, setup 0, hold 0, but
slew 0/0/307 and cap 27/26/23, fanout 47, one antenna-violating net. The
`Checker.MaxSlewViolations` and `Checker.MaxCapViolations` steps ran and did not
pass; the flow still wrote `final/`.

### Attempt 2 — repair on real parasitics before routing (`g4-eco3`)

`runs/g4-eco` is kept as the recorded negative for rerouting a routed database
(181k violations at iteration 0). Attempt 2 instead repairs the wireless
database `g4-repair/06-openroad-resizertimingpostgrt` using the extracted SPEF
from `g4-repair/18-openroad-rcx`:

```
openroad -exit -threads 10 -no_splash scoping/8x4/checks/eco-pre-route2.tcl
openroad -exit -threads 10 -no_splash scoping/8x4/checks/eco-pre-route3.tcl
```

`eco-pre-route2`: 1,464 violating rows → 12 after
`repair_design -slew_margin 30 -cap_margin 20` (49 resized, 14 buffers in 52
nets) → 8 rows after one split. `eco-pre-route3`: splits the three input nets of
`_30837_` (nand3_1, no stronger cell, inputs driven by a22oi_1). Output
`runs/eco-pre-route3/tt_um_chimaera.eco.odb`, 749,048 µm².

Reroute launched from `OpenROAD.GlobalRouting` with the same `-c` overrides and
state `runs/eco-pre-route3/eco-state.json`, run tag `g4-eco3`. At the time of
writing it was in antenna repair; no DRC, extraction or signoff number exists for
it yet.

### Attempt 2 finished (`g4-eco3`)

`g4-eco3` completed. Runtimes: global routing 00:00:26, detailed routing
03:28:58, Magic DRC 02:09:31, KLayout DRC 00:13:40, RCX 00:00:17. Routing DRC 0
(44 iterations), Magic DRC 0, KLayout DRC 0, LVS 0, hold 0, max slew
0/0/0 (fast/typ/slow), max cap 1/0/0, max fanout 38, setup 26 violations at the
slow corner (WNS -1.9525 ns, TNS -29.758 ns). Files in
`scoping/8x4/runs/g4-eco3/final/`.

The setup regression comes from two inserted buffers placed at
(1716480, 703080) and (1718880, 703080) instead of the requested midpoint
(1334160, 156870) of their net: see `decisions.md`, "Result of attempt 2".

### Attempt 3 — ECO with hand placement (`g4-eco4`)

```
docker run --rm -v "$PWD":/work -w /work <image> openroad -exit -threads 10 \
  -no_splash scoping/8x4/checks/eco-pre-route4.tcl
```

`eco-pre-route4.tcl`: reads `g4-repair/06-openroad-resizertimingpostgrt` and the
`g4-repair/18-openroad-rcx` SPEF, runs `repair_design -slew_margin 30 -cap_margin
20`, splits `_06370_`, then places all 15 new instances by its own legal-site
search (mean origin of the connected cells as the target, two sites of clearance).
Baseline 75 overlapping pairs, 35 after placement, 0 that involve a new cell.
`report.estimate` after global routing and estimated parasitics: 0 violating pins.
Output `runs/eco-pre-route4/tt_um_chimaera.eco.odb` and `.eco.sdc`.

Reroute launched as `chimaera-g4-eco4` from `OpenROAD.GlobalRouting` with
`-i runs/eco-pre-route4/eco-state.json` and
`-c RUN_POST_GRT_DESIGN_REPAIR=false`. At the time of writing it was in antenna
repair. No DRC, extraction or signoff number exists for it yet.

## 2026-12-14 — 8x4 packaged and gated locally

`g4-eco4` finished at 07:46 with every electrical and physical gate clean except
42 fanout rows per corner. Steps taken after that:

- `scoping/8x4/checks/classify-fanout.tcl` (read-only, ODB only) parsed the
  slow-corner fanout table and printed each row with its master, driver net and
  ODB signal type: 42 SIGNAL, 0 CLOCK, 0 POWER/GROUND; fanout 9-14; 5 rows above
  the SDC limit of 10. Raw output in `scoping/8x4/runs/eco4-fanout-classify.log`.
- `info.yaml` tiles changed from "6x4" to "8x4". `info.yaml` drives the precheck
  template, so this was required before the precheck could be meaningful.
- `scoping/8x4/checks/run-precheck.py` ran the unchanged pinned precheck on the
  exact final GDS with the isolated KLayout wrapper. First attempt read the old
  `info.yaml` and picked `tt_block_6x4_pgvdd.def`; it was killed at 16 minutes
  and rerun. Second attempt picked `tt_block_8x4_pgvdd.def`, spent 2 h 18 m in
  the DRC connectivity step, and passed: 9/9 checks, exit 0, GDS
  `d74d16310e5186ff…`. Both `tt_block_8x4_pgvdd.def` and the 8x4 tile entry
  exist in the pinned tools, so nothing was hand-made for this.
- Gate simulation on the shipped netlist in `scoping/8x4/runs/gl-test-eco4`:
  TESTS=6 PASS=6 FAIL=0 SKIP=0.
- `audit-physical-signoff.py` on `g4-eco4`: PASS on recorded gates, after its die
  check was changed from the fixed 6x4 box to a declared allocation.
- `scoping/8x4/checks/build-8x4-package.py` assembled 247 hashed files, then
  `verify-custom-gds.py --package … --require-ready` passed. The package was
  moved into `submission/`; the 6x4 package moved to
  `scoping/8x4/submission-6x4-retired/`.
- `verify-submission-route.py` also passes with tiles 8x4 against the pinned
  tile table.

Open, unchanged by this: hosted workflow not run, portal acceptance not
submitted, and the 42 signal-net fanout rows still exist.

## 2026-12-14 21:4x — attempt 6: ECO on the g5 signoff view, reroute launched

Input: `runs/g5-fanout-split/final/odb` and `final/sdc`, the first 8x4 signoff view
whose DRC, LVS, antenna, setup, hold and slew checks are all clean.

g5 numbers (`final/metrics.json`): fanout 27 per corner, cap 1 per corner, slew 0,
setup ws +0.384329 ns, hold ws +0.105354 ns, `design__violations` 0, LVS error 0.

ECO script `scoping/8x4/checks/eco-pre-route6.tcl` (copy of the attempt 5 script,
two edits: input paths, and cap rows can now trigger a buffer as well as fanout
rows). Log `runs/eco-pre-route6.log`:

```
ECO_FANOUT_ROWS_BEFORE 81
ECO_APPLIED split=27 failed=0
ECO_PLACE_SUMMARY far=22 moved=27 unmoved=0 travel_over_44um=2
ECO_NEW_OVERLAPS 0
ECO_DONE
```

81 rows = 27 nets x 3 corners, so the split covers every remaining fanout net. All
27 buffers reached a legal site; none was left unplaced; no new instance overlaps
another. `net4890` is among the 27, so its cap row is addressed by the same buffer.

State for the resume: `runs/eco-pre-route6/eco-state.json` (odb and sdc from
`eco-pre-route6`; downstream entries point at the g5 steps so no stale g4 file is
read).

Flow: container `chimaera-g6`, tag `g6-fanout-split2`, started 21:42, resumed with
`-F OpenROAD.GlobalRouting`, `-c RUN_POST_GRT_DESIGN_REPAIR=false`, same config
`config-g2-fanout8.json`. First steps 02-04 ran, so the resume took.

Note: `report.estimate` is 0 bytes again after `estimate_parasitics
-global_routing`, so there is no pre-route electrical screen. The first electrical
numbers come from step 18 after the reroute.

## 2026-12-14 22:10 — g6 checked early, gate armed

`g6-fanout-split2` resumed from `eco-pre-route6/eco-state.json` at 21:42 and
reached `07-openroad-detailedrouting` at 21:45. Detailed routing is the long
step: it took 4 h 22 m on `g5`, so the expected end is about 02:00-03:00 IST on
15 December, not 05:00-06:00 as first stated.

Early signals are the same or slightly better than `g5`: the first routing pass
reports 8193 violations at 30 % against 8441 for `g5`, CPU use went from 1 core
to 10 cores when the parallel phase started, and memory is 2.6 GB of 16 GB.

The ECO itself was checked before the run: 27 nets split, 27 buffers placed,
0 new overlaps, no clock, reset or power net in the split list, no net split
twice. 22 of the 27 buffers were moved from their first site because the block
is full; 2 moved more than 44 um (worst 59.04 um). That is the one real risk in
this attempt, and only STA can price it.

`scoping/8x4/checks/gate-run.py` decides accept or reject from the final
reports. `wait-and-gate.sh` is running now (pid 126205) and will run that gate
when the container exits, into `scoping/8x4/runs/g6-gate.log`.

## 2026-12-15: `g6-fanout-split2` finished; gate says FAIL

The flow ran GlobalRouting through ReportManufacturability with no error. All
clear lines are in `flow.log` (route DRC, Magic DRC, KLayout DRC, LVS, antenna,
power grid, setup, hold, slew, cap). Max fanout is 17 per corner; die area is
1225260 um^2, same as g4-eco4. The `chimaera-g6` container is gone.

The watcher (pid 126205) failed early: it could not open the log path before the
directory existed and exited. The gate was run by hand instead and wrote
`scoping/8x4/runs/g6-fanout-split2/gate-result.json`.

Gate result: FAIL. Setup slow corner 0.446292 -> 0.375319 ns (-71 ps) and setup
typ corner 7.802777 -> 7.751211 ns (-52 ps), both worse than the 25 ps limit.
Fanout record also differs (17 vs 42 in the record) but in the safe direction.
Cap, slew, DRC, LVS, antenna, power grid are clean. Shipped package stays at
g4-eco4.


## 2026-12-15: g6 gate PASS after user acceptance; finish chain armed

User accepted the g6 setup drop (all slacks still positive). `gate-run.py` was
changed to take `--accept-setup-drop=<reason>` and to treat a fanout record as
an upper bound. With that, `g6-fanout-split2` passes: setup slow +0.375319 ns
(-71 ps vs g4-eco4), typ +7.751211 ns (-52 ps), fast +11.153438 ns (-7 ps); hold
+0.109792 / +0.297869 / +0.620771 ns; fanout 17 per corner; cap, slew, DRC, LVS,
antenna and power grid clean. g4-eco4 still passes the same script.

Done so far: gate sim on the g6 netlist in `scoping/8x4/runs/gl-test-g6` passes
6/6; fanout classification on the g6 ODB is 17 signal rows, 0 clock, 2 rows
above SDC 10; precheck is running in `scoping/8x4/runs/g6-precheck` (about 2 h
on the g4 run). `scoping/8x4/checks/finish-g6.sh` runs in the background. It
waits for the precheck, builds the candidate package, runs the two verifier
scripts and the physical audit, then swaps `submission/`. Log:
`scoping/8x4/runs/g6-finish.log`.

## 2026-12-16 — g6-fanout-split2 swap complete

- Precheck g6 GDS exit_code 0 (finished_at 2026-12-16T00:09:03+05:30).
- finish-g6.sh: build done; candidate verified; swap submission/ -> scoping/8x4/submission-g4-eco4-retired; candidate -> submission; re-verify PASS; verify-submission-route PASS; SWAP_DONE 2026-12-16T00:09:25+05:30; GDS_SHA e84e68b5a5cdfcdaea75087a650585cbe8a3edbde9c412c232bc22dd14235914; FILES 249.
- Manifest fanout status ACCEPTED_BY_ORGANIZER; disposition counts 17 per corner; old GDS archived at scoping/8x4/submission-g4-eco4-retired with sha256 d74d16310e5186ffd51c2233455402e23f747d718c12070252f668909a5e5642.
- Local commit, hosted workflow and portal submission still open.

## 2026-12-17 — Tracing the remaining g6 fanout rows before attempt 7

The current g6 GDS SHA-256 is `e84e68b5a5cdfcdaea75087a650585cbe8a3edbde9c412c232bc22dd14235914`.
The 249-file verifier, recorded physical audit and custom route check passed again.
The pinned classifier reproduced 17 SIGNAL, zero CLOCK and two above ten.
All three extracted reports give the same pins and counts.

The first read-only probe used a dbITerm method unavailable in this build. Its
short log is retained. The corrected `scoping/8x4/checks/trace-g6-fanout.tcl`
compares names. In `scoping/8x4/runs/g7-investigation/`, `odb-steps-v2.log`
contains every driver and sink, master and cell centre in DBU. `compare.py`
checked all nine snapshots and wrote the per-driver counts and hashes in
`comparison.txt`. All 27 g6 splits stayed intact. The 17 new findings came
from diode insertion, five at global route and twelve during detailed routing.
The timing resizer reversed none. No design was changed by this investigation.

## 2026-12-17 — Attempt 7 launched from g6 at 22:24 IST

`runs/eco-pre-route7.log` under `scoping/8x4/` shows 51 initial rows, 17
splits, 17 locally placed buffers, zero failed operations, zero overlaps and
`ECO_DONE`. The independent check in `runs/g7-investigation/make-state.py`
matched every original load to exactly one of the two branches and compared
the SDC commands. Only a generated date comment changed. The new ODB SHA-256 is
`8c3675130c2d3a86e2c84af08cf2ed3f291aacd6e1742f0277b107c636e26f4d`.
The g6 step 37 state supplied the previous views and metrics. No old DEF,
GDS or SPEF was passed into global routing. The resulting state SHA-256 is
`0c9034811e69e542b387b03be44771aa5a1aaade8d1546cbed543f970e9def2a`.

`chimaera-g7` resumed at OpenROAD.GlobalRouting with the pinned image,
manual PDK, `config-g2-fanout8.json`, 10 CPUs, 16 GiB and
`RUN_POST_GRT_DESIGN_REPAIR=false`. The resolved config matches g6 and step
01 read the exact new state. Global routing reached zero overflow at 44.44%
usage. Steps 02–04 ran and 19 diodes plus seven jumpers cleared the global
antenna check. Three previously clean nets gained five diode pins. Step 06
reports `_53640_/Y` at 11 and `_52394_/Y` and `fanout441/X` at nine.
None is an original g6 offender. The pre-route estimates include missing
route warnings as on g6. Only fresh extraction can establish the final result.

Step 07 started. The detached watcher was live after one minute, waiting
on container 8619938ff8bb. It captures exit status and the initial unmodified
gate in `runs/g7-investigation/`. It cannot accept a regression or swap a package.

## 2026-12-18 — The host powered off during g7 detailed routing

After the user requested continuation, Docker showed that `chimaera-g7`
exited one second before the shutdown journal ended. The last reported
count was 5,354 in the first detailed routing pass. The watcher had been
waiting for that same container when the machine powered off. There is
no complete path from this partial pass to signoff. The original work tree
and launch, log and exit evidence are retained in `scoping/8x4/runs/` under
`g7-fanout-split3` and `g7-investigation`. Both the frozen baseline and
pre-route hash lists verified after reboot.

The candidate builder previously reused g6's classifier and setup exception.
It now checks the selected run's three tables, classification, gate and simulated
netlist and reports zero findings as PASS. The old builder is preserved in the
investigation directory. Both real predecessor classifications and synthetic
empty, missing and inconsistent table cases were checked. No package was built
or exchanged. The shipped g6 and its organiser decision remain in place.

## 2026-12-18 — Replay antenna insertion and launch the isolated recovery

The user chose to apply the same hand-placed splits to newly violating
signal nets after each antenna repair. In `runs/g7b-investigation/grt-v1`,
three splits on the saved g7 step 05 database left 51,311 of 51,311 eligible
nets with guides. In `drt-v1`, a replay of g6 after its first routing pass
found 44 antenna nets and 47 pins, added 54 diodes and split the 17 fanout
drivers. All 51,308 eligible nets had guides. Only 51,154 were wired at that
point. This was a test of the ECO inputs to detailed routing.

The first launcher exited 2 before starting a flow because the CLI had
captured its list of flows before registration. The failed launcher and log
are retained. The corrected launcher registers ClassicFanout first. At
11:59:10 IST, container 2a43d216edba started a fresh GlobalRouting resume
with the same state, configuration, manual PDK, 10 CPUs and 16 GiB limit.
`runs/g7b-recovery/` contains the exact launch, hashes and watcher. Host
suspend from 11:59:27 to 17:40:30 accounts for the long step 02 wall time.
Steps 02–04 ran, and step 05 reproduced the interrupted g7 ODB SHA-256
`5679a9a5887c17ea16b80c4c20d063c0c1a535e9f52c946ebde2f09592c3742e`.
Before detailed routing pass zero, the new step split the three measured
signal nets. The saved step 07 script SHA-256 is
`c3c064c1ec4e39ae5c1ea7678fd6863ef0932e7a75fe0c76e5fbb889cd7a5cbe`.
The watcher was live after resume. No extracted result yet.

## 2026-12-19 — g7b detailed routing and extracted STA

In `scoping/8x4/runs/g7b-fanout-antenna`, step 04 added 19 diodes. In
step 07 the four ordinary detailed routing passes started with 3, 12, 1
and 0 newly overloaded signal nets. Each received one hand-placed buffer.
The first three passes exposed 42, 6 and 1 antenna nets and the associated
repairs added 43, 6 and 1 diodes respectively. Each pass ended at zero
route DRC with an empty DRC file. Step 07 took 08:08:38.150. Step 09
reported zero antenna nets and pins. The comparison in
`runs/g7b-recovery/drt-connectivity.log` covers 51,351 regular nets,
33 added buffers and 69 new diodes relative to g6. Matching the split
lists against each three-corner report found no extra splits.

Step 18 extracted STA at 20 ns gave the following worst slacks. Every
`checks.rpt` reported zero max fanout, max capacitance and max slew rows.

| Corner | Setup ns | Hold ns | Setup change vs g4-eco4 ps | Setup change vs g6 ps |
|---|---:|---:|---:|---:|
| nom_fast_1p32V_m40C | +11.150736 | +0.108370 | −9.422 | −2.702 |
| nom_typ_1p20V_25C | +7.741781 | +0.296468 | −60.997 | −9.431 |
| nom_slow_1p08V_125C | +0.354099 | +0.624576 | −92.193 | −21.220 |

Step 21 GDS SHA-256 is
`3d62948f0333127f6fd4181c2861421ef62a48ae3f3c03d089a4b8815d2266d0`.
At 02:11 IST Magic DRC was running. No final gate or package decision yet.

## 2026-12-18 — Resume after the step 18 report and record timing approval

The host clock moved back across midnight on resumption. The Docker
timestamps and previous entries are left intact. The same Magic process
was active, with elapsed time growing past 80 minutes. The g7b watcher
remained live. The user approved the two reported slow and typical setup
drops against g4-eco4 provided all other checks pass. No swap was approved.

The extracted path review in `runs/g7b-recovery/path-comparison.log`
matches the full precision worst slacks in the three STA metric sets to
their individual reports. The worst slow setup path still goes from
`_59447_` to `_60024_`. Its data arrival moved 25.759 ps later than g6
and its required time moved 4.539 ps later. The path takes a different
branch in the existing lookahead logic. None of the 33 added buffers is
on the worst reported setup or hold path at any corner.

## 2026-12-18 — g7b flow exit, gate, simulation and fresh precheck

Container 2a43d216edba exited 0 without an OOM at 22:53 IST on the
resumed host clock. Step 25 recorded a negative elapsed time across the
clock discontinuity. Leave that file intact and disregard its duration.
Magic reported completion with zero errors. The flow and final metrics
also cleared KLayout and route DRC, LVS, illegal overlaps, disconnected
critical pins, power grid, antenna nets and pins, setup, hold, max slew
and max capacitance. `design__violations` is zero.

The read-only final ODB classifier gave `FANOUT_TOTAL 0` and
`FANOUT_OVER_SDC10 0`. The three extracted reports agree. The final
DEF comparison preserved every g6 regular net endpoint after collapsing
the 33 logged splits and excluding only the 69 added diode inputs.
The final ODB SHA-256 is
`926f531af4ba166bab65fcad001af9e0e2a13d8232422677ed55ddd08faa3d03`.

The watcher preserved the original two-failure gate against g4-eco4.
`runs/g7b-recovery/finish-g7b.py` checked the final slacks and original
failures against the user's approval and ran the independent physical
audit. The approved gate then passed with no warnings. An isolated
`runs/gl-test-g7b-fanout-antenna` job ran six gate tests. All passed
with no skips, failures or errors in the log or XML. The simulation
input and final netlist share SHA-256
`f9acfa0a7c8ac63775f6286666d7fcd111a41fe6b7ad3b5dae3d0ba4dd505dbe`.

At 22:53:38 IST the pinned precheck started under the 3.11 environment
in fresh `runs/g7b-fanout-antenna-precheck`. The recorded GDS SHA-256 is
`3d62948f0333127f6fd4181c2861421ef62a48ae3f3c03d089a4b8815d2266d0`.
A local wrapper bounds KLayout to ten CPUs and 16 GiB with no network.
The finisher stops before any swap.

## 2026-12-19 — Exact-GDS precheck and candidate verification

The host suspended at 23:40 IST on 18 December and resumed at 14:35 IST
on 19 December. The precheck resumed in the same process. Its recorded
elapsed time includes the suspension. At 15:10:06 IST the fresh
`g7b-fanout-antenna-precheck` returned 0. Its provenance matches GDS
SHA-256 `3d62948f0333127f6fd4181c2861421ef62a48ae3f3c03d089a4b8815d2266d0`.
All nine XML cases passed without skips.

The finisher built a new candidate and stopped at CANDIDATE_VERIFIED
at 15:10:16 IST after the readiness check and physical audit passed.
The subsequent shell process lookup for the finished watchers returned
no match. The direct logs and candidate verification are in
`scoping/8x4/runs/g7b-recovery/`. The candidate manifest SHA-256 is
`e1e212565f1a3b7ed69042b63bc1fc74d8f3f562dc2d9bd7fd78220fd52a9247`.
Its 278 file hashes passed. All 275 copied payloads matched their inputs
after decompression where applicable. The 19 precheck script hashes
matched the pinned tools. The gate receipt, extracted reports, classifier,
manifest and organiser record agree on zero findings. A temporary
repository view used the unchanged route verifier with the new candidate
and actual workflow, tile table and configuration. This check passed.
The installed g6 also passed its integrity and route checks at this point.

## 2026-12-19 — g7b installed and reverified

After the separate user approval, checked the frozen inputs, candidate
readiness and physical audit once more. At 15:12 IST moved `submission/`
to `scoping/8x4/submission-g6-fanout-split2-retired/` and moved
`scoping/8x4/submission-g7b-fanout-antenna-candidate/` to `submission/`.
The installed package passed `scripts/verify-custom-gds.py --require-ready`
with 278 hashes and zero fanout rows per corner. The physical signoff
audit of `scoping/8x4/runs/g7b-fanout-antenna` and
`scripts/verify-submission-route.py` also returned 0. The archived g6
passed its 249-hash readiness check. All 251 g6 files and all 280 g7b
files, including the two READMEs and manifests, matched their respective
pre-move bytes. The g6 GDS remains
`e84e68b5a5cdfcdaea75087a650585cbe8a3edbde9c412c232bc22dd14235914`.

`scoping/8x4/runs/g7b-recovery/swap.log` records the checks. The original
input hashes were rechecked with the two g6 package paths mapped to their
archive. The installed RTL and info snapshots match the working tree.
No changes to RTL, user or merged config, `info.yaml` or the verifiers.
The local 17-row task is complete. Git, hosted workflow and portal
actions remain outside this approval.

## 2026-12-19 — Check what the programmable demos show at the pins

During a review of public protocol emulator projects, the 30 host tests,
five Phase 6 demo groups and three Yosys block equivalence checks passed
again. The checks cover descriptor reads, branch lookahead and event matching.
The demo runner replays synchronized inputs against the runtime RTL. The
existing six zero-delay gate tests exercise the fallback paths.

A separate replay of the SPI firewall example covered 0x03, 0x02, 0x20 and
0x9f. The four 21-cycle drive and enable traces were identical even though
the reference model classified the commands differently. Both branches
release MISO. The local replay script and 84 samples are in
`scoping/8x4/runs/peer-review-20261219/firewall_check.py` and
`firewall_trace.csv` in the same directory. To demonstrate enforcement,
a future test would need an observable downstream effect after serial
loading. This review left the RTL, examples and g7b package unchanged.

## 2026-12-19 — Recovered the 8×4 checkpoints

The initial 4f299a4 tree and outstanding files were backed up before staging.
Checked the 279 previous package files against Git, plus g4 (249 files), g6
(251) and installed g7b (280). Their package commits are ee3a34f, 34b4037,
f103901 and f2eed99. The selected investigation sources and receipts in
`scoping/8x4/provenance` are copies from the original working directories.
They document the executed flow and depend on those original run paths.
The packaging script snapshot saved on December 17 is identified as such.

Local readiness, physical audit and submission route all passed on g7b.
The recorded precheck and six functional simulations predate this push.
A fresh hosted check and owner submission remain separate steps.

## 2026-12-19 — Verified the archive and refreshed baseline tests

The first publication created only the requested branch. The local fetch
configuration originally covered only cmos5l, so the default branch was
fetched explicitly before comparing history. The 127 tracked removals
match their checkpoint blobs and the archive. The inventory verifies 39,221
entries including directories. One root-owned stale run tree could only be
copied and verified. Its protected original remains ignored. Representative
restores of a directory and a single-document tree passed. The working
directory is about 4.3 GiB. Package, physical and route checks still pass.

A clean checkpoint run passed 30 host tests, five runtime demo groups, the
standalone benches, smoke, lint and three Yosys block checks. The generic
hierarchy reported 50,540 cells before flattening. Cocotb passed all six
fallback tests on RTL and the functional g7b netlist, with zero skips.

## 2026-12-19 — A second port makes a command decision visible

The fallback tests passed six of six at RTL and again at zero delay from the clean checkpoint. Thirty host tests, five replay groups, standalone benches, smoke, lint, synthesis and the three local equivalence checks also passed. The new harness samples only the wrapper, checks status and rejects a short host word, a displaced descriptor word and a bad CRC. The same instance changes from a four-clock pulse to an I2C responder without reset.

The first command regenerator stretched the first high clock to seven ticks. The marker's reload collided with the serializer. Shortening the marker timeout to two ticks restored six high and six low. An external peer now sees eight downstream clock edges for 03 and none for the denied examples or the seven-bit abort. The RTL sweep passed all 256 byte values. The existing identity application needs a host restart after a partial opcode. That constraint stays visible.

The seven initial pin experiments passed at RTL and on the manifest-matched netlist in separate jobs. A 23-cycle pixel high was rejected. Repeating seed 1234 repeated the flags, beef changed them, and a three-clock high tripped the four-clock contract. The expanded suite adds a sweep and replaces the accelerated I2C stimulus with 100 and 400 kHz. All eight passed at RTL. The expanded gate runs and hosted verification are tracked separately. All 280 files, source inventories, local verifiers and the retained physical audit still agree with the starting package.

## 2026-12-19 — Eight pin experiments and a reproducible review path

The expanded gate I2C test passed. Its companion sweep process stopped with exit 143 partway through and no XML. A fresh isolated run completed all 256 commands with exactly one forwarded 03. Comparing the eight completed netlist cases with RTL found byte-identical stimuli, samples and reports across 308,639 clocks including host activity. No partial case counted. All 33 host tests include the three new threshold tests.

The first push at c93359ad7fb6a0ebe78f86ce3668a4a226a30aea produced GDS run 50460751294. Its downloaded custom artifact matched the full revision, PDK and all three file hashes. An intentionally different 40-digit revision failed the new check. At the time of writing the hosted precheck is pending. This records an artifact check only.

The overview, programming guide, competition and physical reports, test matrix, demo and owner checklist now link to the evidence. Local link and anchor checks passed. The compiler commands generated CA08, 26A1 and 9388 for pulse, guard and fault. The preflight demo passed. The Tiny Tapeout docs check passed. Typst initially lacked a network dependency, then rendered the datasheet with the pinned template. All five SVGs were rendered and inspected. All 280 files and both generated configuration files still match their initial digests. Final validation uses a fresh checkout, then exact revision receipts outside Git.

## 2026-12-20 — Follow a program from the compiler to the pins

We moved all 17 programs into the compiler package and grouped them by how a reader can use them. The programming guide now starts with a pulse under `basics/`. The verification guide follows it through the serial loader into a pin test. The design history moved under `agent-docs/`. All 519 files in the retained g7b run matched the inventory made before the move.

The updated commands passed 33 host tests, five replay groups, ten standalone RTL benches and three equivalence checks. The six fallback cases passed at RTL and on zero-delay gates. The digest file from the companion lab also lists two lab-only experiments, so we checked the eight cases named by the branch report. The stimuli, sampled pins and reports agreed between RTL and gates across 308,639 clocks. Each output digest matched the tagged capture. The command sweep passed only 03 and blocked the other 255 bytes.

The datasheet rendered with the new example path. The recorded physical audit passed and all 280 submission files matched the frozen inventory. The next check is to bind both published artifacts and the hosted results to the full revision of this layout change. Those receipts stay outside the checkout.

## 2026-12-20 — Check the renamed compiler from a fresh process

The compiler also writes imports into each generated replay. The host test now invokes the documented module, writes the pulse program outside the checkout and runs its replay in an isolated Python process. The pulse, guard and fault examples produced exactly the same loader files and host objects as before the move.

All 33 host tests, five replay groups and eight RTL pin cases passed. The stimuli and sampled values matched the previous gate traces over 308,639 clocks. We reran reload and fault injection on the g7b netlist and checked all 51,075 clocks in those two cases. Hosted results for this change are tracked separately by revision.

## 2026-12-20 — Invalidate failed builds and check autonomous paths

We exported e101c57 and reproduced the stale binary, spin and random replay failures. The first two became regressions. All 35 host tests passed, including an interrupted write and successful recovery. The guard still needs the extra clocks spent in comparison rows.

## 2026-12-20 — Budget a reload for every comparison

The fixed input prefix 7e50d4659edbc53cc3f3be fires compare row 15 alongside the marker. Both now see one LFSR advance and the marker stays enabled through cycle 10. The independent chain peer saw no response at gap one, then a response at sample 10 for gap two. All 38 host tests, five runtime groups and the original eight RTL pin tests passed. Sensor clock resolution is still pending.

## 2026-12-20 — Make the g7b upper pulse threshold explicit

An independent sequence with one low between pulses caught a second discrepancy at sample 21. Correcting the model gave releases at 16, 21 and 31. The standalone scoreboard also passed long highs, 260 one-clock violations, saturation and first timestamp. All 40 host tests passed. Baseline gate and RTL probes matched across 70,821 clocks and the six phase grids.

## 2026-12-20 — Confirm the image before reconnecting peers

Across 20 offsets the 40/60, 50/50 and 60/40 ns grids produced 20, 10 and zero correct words respectively at both levels. The interactive RTL master loaded at 500 ns halves, reloaded at 80 ns, injected bad order, short frames, CRC and duplicate COMMIT and recovered. Host tests also interrupted COMMIT. The gate repeat is part of final verification.

## 2026-12-20 — Observe both I²C wires and qualify UART starts

On the updated RTL simulation 256 sensor writes produced 512 ACKs and 256 free STOPs. Only 84 passed the separate address sweep. For 84 5A SDA released at +4 and +2. UART accepted starts 26 through 50, rejected 1 through 25 and answered only 53 in the clean sweep. Intact 53 worked at 48 through 52 clocks per bit. These are digital trials at one phase.

## 2026-12-20 — Stop driving after a truncated identity read

All 33 ending positions and phases released in at most 30 clocks and the next 9F returned EF each time. The 256-opcode trial observed only that reply. The other SPI program still forwards 03 on a long 03 FF selection and a split prefix with just five idle clocks. The tested 31/32/33 and 111/112/113 neighborhoods passed. Keep the advertised 32 and 112 budgets.

## 2026-12-20 — Expose the serial right shift

The public bridge compiled to exactly 14 rows and 117 frames with CRC 91FA and binary SHA-256 477da613f8ac74428a80a1c3fae9453367a2066586bf132fb4d4ad35affb8551. All 44 host tests passed, including deferred delivery in context 1 and invalid output combinations. Generated bridge replay passed. Next came an independent pin sweep.

## 2026-12-20 — Observe the unmodified command while changing the response

The 201,267-clock RTL input and output files matched the independent raw program capture byte for byte. The decoder rejected a damaged data center. A 20-row two-context image marked all 16 A5 bytes in a 22-transfer stream. Thirteen emerged as 25 and three stayed A5. Every symbol lasted 50 clocks. The gate comparison will include all four repeated load prefixes.

## 2026-12-20 — Bring the companion lab into the main pin suite

The ZIP verifier passed. Fresh RTL reproduced the original keyboard and jitter reports and both output streams exactly. Two requests were inhibited and two 1C frames decoded. The command study covered 512 transfers and 49 low/high pairs. The damaged parity, short clock and flipped downstream bit were rejected.

## 2026-12-20 — Bind decoded reports to raw simulation files

All 30 generated replays across 22 files passed. Twenty RTL cases accounted for 1,046,638 clocks. The extra four sweeps account for 1,637,749 more. Six unchanged cases matched both original stimulus and output. UART added two rows and identity added eight. The four original plots regenerated unchanged. The four new plots were rendered for inspection.

## 2026-12-20 — Run the paired suites on independent CI workers

All four exact group commands and scripts/check-pins.py passed locally at RTL. The 20-case run and separate 4-case sweep match the tracked manifests. Gate jobs are being checked separately.

## 2026-12-20 — Check the current inputs before copying a frozen layout

48 host tests pass, including changed and extra RTL negatives, metadata, clock, workflow and source config drift. Both workflows passed actionlint. The retained g7b read-only audit passed with worst setup +0.354099 ns and hold +0.108370 ns, from the recorded extracted corners.

## 2026-12-20 — Close the malformed-option and waveform reporting gaps

Reproduced the stale binary with an invalid binding. Extended same-prefix regressions through binding, frequency, threshold and seed errors. 48 host tests and all 30 generated replays passed.

## 2026-12-20 — Require complete hosted precheck receipts

Both retained nine-check reports passed. Downloaded e101c57 shuttle XML and Markdown passed all ten. Both e101c57 uploads matched all three views, commit, run URL and PDK. Swapping the URL, inserting an XML skip, omitting the tenth case or editing the Markdown failed. Downloaded historical GL and RTL fallback reports have all six cases each. Historical loaded JSON matches the older eight-case report at both levels.

## 2026-12-20 — Align the programming contract, pinout and datasheet with g7b

Ran all programming guide shell blocks. The bridge and intervention loader hashes matched. Checked pulse snapshots, row 4 and the 91A5807F mutation record. Pinned d66cf179 tools passed --ihp --check-docs and produced two pages with Typst 0.13.1 in a disposable checkout. Reviewed the rendered pinout. All 20 pin cases now match RTL and g7b over 1,046,638 aligned clocks, plus 120 external SPI timings and recovery. Gate-derived plots match all eight SVGs.

## 2026-12-20 — Explain the scope and provenance of each result

Recomputed each group from the tracked JSON. The aligned 20-case results and raw files match the gate runs. Repeated the 278-file verifier and route checks. Nine original plus ten shuttle precheck names are checked separately by route.

## 2026-12-20 — Lead the entry with data-dependent behavior and its failure boundary

Ran the README command with all three RTL cases passing and validated 251 local paths and anchors. Cross-checked the 22-byte counts and the throughput denominator against the raw capture and report. Jane Street and Tiny Tapeout criteria checked on 20 December. The separate shuttle route pins ttihp27a at 715292c and support tools at a329b99.

## 2026-12-20 — Keep the minimum SCL contract active in the short replay

A fresh checkout passed 49 host cases, five runtime groups, 11 benches, smoke, lint, synthesis, the three SAT checks and 6/6 bootstrap cases at each level. The new replay then passed both width controls. Ran the added bootstrap CI command with only three downloaded models. The clean Python environment reproduced 30 generated tests, all 20 RTL reports and four sweeps. An additional 30,720 synchronized samples matched the implementation. An independent decoder found one load per bridge run, exactly 256 bytes and 48 marker clocks in the intervention. The paired results support the local candidate. Review the exact published revision and both remote prechecks after authorization.

## 2026-12-23 | Separate current instructions from archived results

The downloaded v2 lab rebuilt eight plots and the viewer. A separate pin decoder found 256 conversions and 48 high marker samples. The 20 fresh RTL cases matched the downloaded functional gate files over 1,046,638 aligned clocks. The two sample firmware comments changed without altering behavior. Recompiled the documented snippets, replayed all 30 generated programs and ran 49 host tests. The published shuttle XML and Markdown agree on ten checks. Both legacy KLayout jobs ran out of time and left only pin-label XML. All three custom uploads matched the package. The retained extracted run and 278-file package passed their read-only checks.

## 2026-12-23 | Use the two identical replies as the first experiment

Ran the shuttle example in a clean clone. It checked the exact workflow, XML, Markdown, source receipt, metadata and physical views. The release ZIP and browser download matched and offline Chrome exercised all 278 transactions, corruption and restoration at desktop and checked the narrow layouts. The three serial gate simulations passed again. Rendered the datasheet with the pinned support tools and Typst 0.13.1, then adjusted the pulse instructions to keep COMMIT intact.

## 2026-12-23 | Draw the film from checked samples and the routed layout

Ran `video/evidence.py` on the fresh v2 download. Its loader decode found 118 frames in the bridge and 170 in the intervention capture. Reassembly of all four gate batches matched the continuous bridge stream. A fresh three-case functional gate run and the host phase sweep also matched. In a copy of transfer 2, the +77 center changed 04 to 05. The source file stayed unchanged.

The first speech pass pronounced hexadecimal A as I. Corrected the spoken spelling and checked both the individual takes and final audio. Rebalanced the caption breaks, matched the highlighted SPI position to the UART cursor, and made the one-sample edit visible. FFmpeg decoded all 2,632 frames at 1920 × 1080 and 30 fps. Compared decoded audio against 27 source takes, inspected the cue frames and cuts and measured −16.1 LUFS and −1.7 dB true peak. No upload or physical rebuild.

## 2026-12-23 | Explain the route check's tile-table dependency

A disposable clone reproduced the missing-table traceback. Tested the new diagnostic with no tile file, then supplied an incorrect 8 × 4 entry in a temporary fixture. Both failed. The d66cf179 tile table passed, including comparisons of all three published GDS, LEF and Verilog sets with their exact run URLs and commit IDs.

## 2026-12-23 | Distinguish the two A5 trials from the two 25 replies

The clean clone reproduced all 27 preview frames, subtitle timings, speech mix, routing and thumbnail with the saved takes. Its serial RTL files matched both the release and the fresh serial gate simulations. The clone also passed the 49 host tests and 30 replays. Checked the plot's final data bit, compared the historical compiler and RTL inventory digests and resolved 340 local links and anchors in 30 Markdown files. All 32 distinct external Markdown targets returned HTTP 200 after redirects.
