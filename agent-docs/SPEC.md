# Chimaera functional specification

## 1. One-sentence description

A programmable protocol transducer with two event-driven contexts,
deterministic fault injection, runtime timing checks and a statically
checked host language.

**Scope at g7b.** The implementation is frozen. The feature lists and
demo goals below describe the original design targets. Use the
[verification matrix](../docs/verification.md) for demonstrated subsets.
Simulation covers selected programs. No fabrication or portal acceptance
is implied. Separate block equivalence checks cover selector, lookahead
and event logic. The compiler has conditional scheduling assumptions.

## 2. Competition constraints (hard limits)

- The design uses 32 Tiny Tapeout tiles (8 × 4), 1724.16 × 710.64 µm.
  See the [disposition](../submission/evidence/organizer-disposition.json).
- **Deadline:** January 18, 2027.
- [Jane Street](https://blog.janestreet.com/protocol-emulator-asic-competition/)
  puts the most weight on reprogramming after fabrication. The write-up,
  demonstrated protocols, architecture and verification also matter.
- **Pin budget (standard Tiny Tapeout wrapper):** 8 dedicated inputs, 8 dedicated
  outputs, 8 bidirectional pins. Exact assignment is in `PIN_MAP.md` and must be
  kept in sync with it.
- Jane Street's own stated advice: synthesize and run full place-and-route early.
  A design that looks fine after synthesis can still fail routing or timing. This
  project's phase ordering (see `IMPLEMENTATION.md`) is built around taking that
  advice seriously.

## 3. Reaction and rearm

For an **armed** row the ordinary pin action commits on the synchronized
matching edge. Event wins over timeout. An intentional fault can change,
delay or suppress the action and the timing monitor can mask the enables.
In top-level digital tests the raw input is sampled two edges before the
corresponding action. The asynchronous pin has phase uncertainty.

One reload can be granted per edge. A pending row goes first. Every
additional comparison row needs a separate fire. A disarmed context can
lose an event. See [the timing contract](../docs/programming.md) and
[boundary tests](../test/host/test_packed.py).

## 4. Why use reaction cells?

The design problem is to respond on a particular input edge while leaving
the next action programmable. A general instruction loop would have to
budget cycles between detecting the event and executing a pin write.
Chimaera keeps the write in the armed row. This spends storage on wide
masks and puts contention on the next reload. The bootstrap programs
supply fixed endpoints for reset tests. The [loaded path](ARCHITECTURE.md)
supplies both programmable contexts.

## 5. Original v1 targets

- Two reaction cells sharing one execution engine (see `ARCHITECTURE.md` §§2 and 3).
- Protocol support: **UART, I2C, SPI**.
- Bidirectional transducer modes (§7 below): endpoint, transparent proxy,
  translation, rewrite, protocol firewall.
- Deterministic, seeded fault injection (§8).
- Runtime timing-contract assertions (§9).
- The protocol DSL, its compiler, and static safety checks (§13, full grammar in
  `DSL_SPEC.md`).
- Host-side capture → compile → replay tooling (§10), with
  all inference on the host.
- Five end-to-end demonstrations. Section 11 records the narrower scope reached in simulation.

## 6. What's explicitly NOT in v1 (stretch only, after v1 passes place-and-route)

- USB, CAN and Ethernet would require digital framing plus an
  external electrical transceiver/PHY. **Never claim full electrical-layer
  compliance from GPIO alone.**
- SMT-based program synthesis (using a solver to find the
  shortest correct microprogram for a target waveform contract). Interesting
  future direction, out of scope for this deadline.
- More than two reaction cells.
- Any on-chip machine learning or autonomous protocol inference.

If synthesis/place-and-route pressure forces cuts, cut from this list's *later*
entries first, but the entire list is expendable before touching §5.

## 7. Proposed transducer modes

Two logical sides, Device A and Device B, each connected through a logical "port"
(exact pin mapping in `PIN_MAP.md`). The four-bidirectional-pins-per-side split is
the reference allocation, not a hard requirement if `PIN_MAP.md` specifies
otherwise.

| Mode | Behavior |
|---|---|
| **Endpoint** | Chip acts as one side of the protocol itself (e.g. an I2C sensor, SPI peripheral, UART device). |
| **Transparent proxy** | Forwards all traffic between A and B unchanged, while recording it to the trace buffer. |
| **Translation** | Converts one protocol/parameter to another while forwarding, e.g. UART baud rate conversion, UART-to-SPI, polarity/bit-order changes. |
| **Rewrite** | Forwards traffic but deliberately modifies specific fields, e.g. replacing an SPI flash JEDEC ID, patching one register value, hiding a debug register. |
| **Firewall** | Forwards traffic selectively by allowing or blocking specific transaction types, addresses, or commands (e.g. allow SPI flash reads but block writes/erases). Can disconnect/release all outputs on a policy violation. |

These were application targets. The host loads a program (§12).
There is no mode selector for a transparent proxy or a firewall.

## 8. Deterministic fault injection goals

The original proposal included transaction counters, jitter, pulse
shortening and CRC corruption. On g7b the mutation table can test a
sampled byte for equality. Flip and delay records also accept a draw
threshold. Use the [implemented forms](DSL_SPEC.md) and test the
result at the pins. In particular, an expired hold does not guarantee
release of an open-drain wire.

For replay, retain the loader bytes, seed, threshold, reset
schedule and sampled inputs. The shared LFSR advances on any cycle with a
fire, including simultaneous activity in two contexts.

## 9. Runtime protocol contracts (timing assertions)

The monitor can check stability, pulse widths, an event deadline or
a forbidden level alongside a running program.

The original proposal called for four responses to a violation.
1. Raise a trigger output.
2. Freeze the trace buffer.
3. Record which contract was violated and when.
4. Release all actively driven pins (fail safe, not fail driving).

...while continuing to operate and incrementing a violation counter (a violation
is recorded, not fatal to the chip's operation).

In g7b, the monitor RTL has a four-entry circular
trace through the first violation. Only the trigger and compact counter
status are exposed. There is no serial trace readout or post-trigger
window. Release lasts a clock per violation and the trigger persists
until chip reset. The upper-width monitor is strict. It reports one
clock after the Nth high even on a fall. Inclusive maxima are host-only.

## 10. Original capture and replay goal (partial)

Current captures come from external simulation. The internal trace has no
serial readout. Treat the following as the original proposal.

1. On-chip: record `(delta_time, changed_pin_mask, new_pin_values)` into a small
   trace buffer, using variable-length/run-length encoding so idle gaps cost little
   storage.
2. Host tool: reconstruct the waveform, detect repeated subsequences, estimate
   likely symbol durations, convert repeated behavior into states/loops, emit
   executable DSL/microcode, and allow the user to parameterize specific fields
   (e.g. "this byte is a variable, not a constant").
3. Optional replay variants: original timing, half/double speed, fixed jitter,
   reproduced measured jitter, one deliberately malformed pulse.

**Hard constraint:** all inference/compilation stays on the host. The host supplies a compiled program. Section 13
sets out the actual checks.

## 11. Demonstration scope

The [current demo](../docs/demo.md) converts arbitrary individual SPI
bytes to UART. A second program injects deterministic faults and marks
selected input bytes independently. Both require a complete selection
and space for the reply. Also demonstrated after layout are a JTAG
IDCODE scan, a pixel pattern and PS/2 framing.

The I²C sensor example covers a bounded address plus one data write.
There is no storage readback or supported stretching. The SPI identity
image answers one command on dedicated MISO. The separate guard regenerates
a framed byte. Transparent flash proxying, arbitrary streaming and
fabricated-chip results remain outside the evidence.

## 12. Host configuration interface

A serial link controls halt, resume, descriptor writes, context entries,
open-drain modes, seed, mutation and contract records. Every select
returns a pre-command status word. The [programming guide](../docs/programming.md)
gives the exact format. The hardware has no timestamped start command.
Isolate peers through reset and all ownership changes. Begin a fresh load
on error. Never retry COMMIT by itself. The default host clock is 1 MHz.
At 50 MHz require at least 80 ns for each phase and 120 ns for each CS
setup, hold and inter-frame idle interval.

## 13. Compiler checks and limits

The compiler checks role ownership, electrical modes, named successors,
duration encodings and reserved pins. The hardware subset is stackless,
uses at most two contexts and 32 packed rows and exposes no mailbox.
Require `--hardware` for deployment. The loader checks descriptor CRC16,
row order and structural bounds. The host is trusted for the auxiliary
records, bindings and pin modes.

Conditional level-only cycles are conservatively rejected. A possible
timer-driven cycle leaves progress unknown. A path through k physical
rows needs up to k clocks to the next source state in one context, or
2k with two. This excludes further waits. A manifest supplies local
bounds and leaves end-to-end protocol timing unproved. Each application
has a [separate peer contract](../docs/verification.md).

## 14. What to explicitly avoid (design anti-goals)

These were deliberately rejected during initial design (see `SPEC.md` §4) and
must not be reintroduced without a new, explicitly logged decision in
`decisions.md`.

- A miniature RISC-V or similar general CPU with GPIO instructions.
- Separate fixed UART/SPI/I2C hardware blocks behind a mux.
- A near-direct RP2040 PIO recreation.
- Multiple complete 32-bit processors.
- A large barrel shifter or multiplier.
- Large on-chip packet buffers.
- Autonomous on-chip AI/ML protocol recognition.
- Attempting to support many protocols before the first successful
  place-and-route of the core.
- Claiming complete USB/CAN/Ethernet physical-layer compliance without the
  required external electrical interface.

## 15. Relationship to the other spec documents

- [Architecture](ARCHITECTURE.md) maps the design to the RTL.
- [Pin map](PIN_MAP.md) identifies the bootstrap and loaded interfaces.
- [Language reference](DSL_SPEC.md) covers programs, faults and monitors.
