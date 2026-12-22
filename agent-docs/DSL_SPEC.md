# Chimaera language reference

Each `protocol` defines one context. Two protocols can share inputs.
Compile with [`--hardware`](../docs/programming.md) to require a loader
image. Parsing, static checking and packing are separate steps. For
example, a counter comparison with 16 parses but cannot fit a four-bit
comparator. The manifest includes the lowering diagnostic when a host
build succeeds without a loader.

## 1. Source conventions

Write one statement per line. Use `//` for comments. Declare pins before
states. Integer literals can be decimal or hexadecimal. Use simple names
for pins, states and variables. The [parser](../compiler/parser.py) and
[hardware backend](../compiler/backend.py) specify the exact syntax and
encoding limits. [Example programs](../compiler/examples/) run in the
generated replay suite.

## 2. Top-level structure

A file needs at least one protocol. The other two blocks are optional.

```
protocol <name> { ... }                  // required: at least one per file
mutation <name> for <protocol> { ... }   // optional: attaches to a protocol
contract <name> for <protocol> { ... }   // optional: attaches to a protocol
```

Attach faults and monitors by protocol name. The first protocol is
context 0. The second is context 1.

## 3. `protocol` blocks

### 3.1 Pin declarations

```
protocol i2c_sensor {
    pin sda open_drain
    pin scl input
```

- `pin <role_name> <mode>` declares a role. Bind each role at compile
  time with an option such as `--bind 'i2c_sensor.sda=uio[4]'`.
- Modes are `input`, `output` (push-pull), `open_drain` and
  `bidirectional`. Drive and release actions control output enable.
  Use a distinct pin per role in a context. Across contexts, at most
  one role on a given pin may be anything other than `input`.
  Serial shift-out requires a push-pull `output`.
- The compiler must statically verify, per `SPEC.md` §13, that no two
  simultaneously-active contexts declare conflicting ownership of the same
  physical pin, and that no pin declared `open_drain` is ever driven high by any
  state or mutation.

### 3.2 States

```
    state address {
        on rise(scl) {
            sample sda into address_shift
            count bits
        }

        when bits == 8 && address_shift == 0x48 -> ack
        when bits == 8                            -> ignore
        within 100us else                         -> idle
    }
```

- `state <name> { ... }` defines one reaction-cell state. The first state in a
  protocol block is its entry state. Other transitions otherwise use state names, not
  source order.
- Use the following statements inside a state.
  - `on <event> { <actions> }` sets the one event for the state.
    Choose `rise(pin)`, `fall(pin)` or `level(pin, value)` with value
    0 or 1. A rise or fall can also have a level guard.
  - `sample pin into variable` shifts the byte left and inserts the
    current pin sample at bit 0.
  - `shift_out <sampled_variable> to <pin>` sends the current low bit on
    a push-pull output, enable it, then right shift with zero fill. One
    sampled byte per context. No other pin action, reset or sampling on
    this row. On a normal reload the dynamic value comes from the previous
    firing's updated byte. On a pending reload it comes from the saved
    current byte. The output changes only when this row fires. See the
    [bridge](../compiler/examples/loaded/bridge.chi).
  - `count name` increments the four-bit counter.
  - `reset name` clears a sampled variable or counter. Put resets before
    samples and increments. An unknown name is a compile error.
  - `drive pin low`, `drive pin high` and `release pin` set the pin
    action. `drive pin release` also works. An input cannot drive.
    An open-drain pin can only drive low or release.
  - `goto <next_state>` sets the default successor. Without a default,
    the state repeats on a branch miss. `on rise(pin) -> next` is a
    shorthand for a single event successor.
  - `when <condition> -> <next_state>` tests a condition after
    the state's actions. For hardware, compare the sampled byte or
    counter to integer literals using `==` and combine terms with
    `&&`. Each predicate after the first takes an extra row. A guard
    after a rise or fall instead tests pin levels on that edge.
  - `within <duration> else -> <next_state>` sets a timeout. Use
    `N cycles`, `N us` or `N ns`. The compiler rounds physical time
    up to whole clocks at the configured frequency. The result must
    fit 1 through 65,535. This unit conversion applies to timeouts.
    Use integer cycle counts for mutations and assertions.
- A state may omit `within` when it sleeps on an external edge. An idle protocol
  is allowed to wait forever without consuming execution bandwidth. A state with
  neither an external event nor a timeout is rejected. A level-sensitive path is
  also rejected if it can cycle forever while the level remains asserted. This
  distinguishes an intentionally unbounded *sleep* from the unbounded busy loop
  forbidden by `SPEC.md` §13.
- Actions stored in a state are the predecoded actions committed when that state
  fires. If it fires by timeout, the same safety-checked action is committed before
  following the timeout successor. Use a separate state when event and timeout
  paths require different pin actions.

### 3.3 Example: small I2C ACK program

```
protocol i2c_sensor {
    pin sda open_drain
    pin scl input

    state idle {
        on fall(sda) when scl == 1 {
            reset address_shift
            reset bits
            goto address
        }
    }

    state address {
        on rise(scl) {
            sample sda into address_shift
            count bits
        }
        when bits == 8 && address_shift == 0x84 -> ack_low
        when bits == 8                            -> ignore
        within 100us else                         -> idle
    }

    state ack_low {
        on fall(scl) {
            drive sda low
            goto ack_release
        }
    }

    state ack_release {
        on fall(scl) {
            release sda
            goto idle
        }
    }

    state ignore {
        on rise(scl) -> idle
    }
}
```

## 4. `mutation` blocks (fault injection, per `SPEC.md` §8)

```
mutation delayed_ack for i2c_sensor {
    when address_shift == 0x84
    delay next action by 3 cycles
}
```

- `mutation <name> for <protocol> { when <condition> <effect> }` attaches a conditional
  modification to a named protocol's normal behavior.
- Hardware conditions compare the sampled byte for equality to one
  eight-bit literal. A persistent match can affect successive firings.
  See [auxiliary fields](../docs/programming.md).
- The hardware implements these effects.
  - `delay next action by <N> cycles`
  - `nack` / `drop byte` suppress the pin action on that firing.
    The program still advances. Firmware determines the effect on a bus.
  - `flip bits <mask> in <variable>`
  - `hold <pin> low for <N> cycles` requires a separate release action
  - `duplicate edge on <pin>` repeats a masked action. Writing the same level twice need not create a second physical edge.
  - `release <pin> after <N> extra cycles`
- Reproduction requires the complete image, reset history and input trace.
  The shared LFSR advances once per firing clock. The low-byte threshold
  gates flip and delay. Explicitly release held open-drain lines. A
  bounded hold counter alone cannot establish bus progress.

## 5. `contract` blocks (runtime timing assertions, per `SPEC.md` §9)

```
contract valid_i2c for i2c_sensor {
    assert high_width(scl) >= 4 cycles
}
```

- `contract <name> for <protocol> { assert ... }` attaches one or more temporal assertions to a
  named protocol.
- The monitor implements these assertions.
  - `assert stable(<pin>) while <pin> == <0|1>`. Exceptions are rejected.
  - `assert high_width(<pin>) >= N cycles` checks a falling edge.
    `< N cycles` reports on the clock after the Nth consecutive high,
    even on a fall. N ranges from 1 through 65535. Inclusive `<=` is
    host-only and detects the first additional high sample.
  - `assert <event_a> within N cycles after <event_b>` uses `rise(pin)` or `fall(pin)` for each event. The source arms the timer. A new source restarts it. A target on one of the next N clocks clears it.
  - `assert not (<pin> == <0|1>)`
- A violation sets a sticky trigger and masks both contexts' output
  enables for that clock. Only compact status is externally readable.
  See [monitor limits](ARCHITECTURE.md#8-contractassertion-checker).

## 6. Compiler output

### Source and packed behavior

The [source model](../compiler/model.py) treats multiple predicates as one decision. The packed
model follows helper descriptors, modulo-16 counts, byte shifts and the
pending reload. A timeout chooses its own successor. A matching event
wins a simultaneous timeout.

The compiler emits a deterministic `chimaera-host-ir-v1` object, proof manifest,
Graphviz state diagram, textual event/action expectation, and fixed-seed randomized
reference-model test. A CRC-validating host-object reader and two-context reference
model consume the same IR. For chip-loadable sources, the generated randomized
test also replays its synchronized input and edge trace against the Icarus runtime
and compares both context outputs cycle by cycle. Focused RTL tests continue to
cover serial loading and asynchronous input synchronization.

When a source contains only features supported by the accepted v1 descriptor ABI
and separate Phase 6 record tables,
the compiler also emits `.loader.bin` and marks the manifest
`chip_loadable: true`. The backend lowers conditions through helper descriptors,
enforces the 32-descriptor post-lowering limit, and emits the exact loader format
in the [programming guide](../docs/programming.md). The Phase 6 mutation slice lowers `flip bits <mask>
in <sampled_variable>`, `delay next action by <N> cycles`, `nack`, `drop byte`,
`hold <pin> low for <N> cycles`, `duplicate edge on <pin>`, and `release <pin>
after <N> extra cycles` when their condition is an equality against that same
sampled variable and the payload fits one byte. The seed and four-record-per-
context fault table travel in separate loader frames. Supported timing-contract
assertions also lower into four compact records per context and are evaluated by
the runtime monitor. Pattern events, seeded
`random_bits` conditions, and per-state bidirectional direction changes are
likewise still outstanding.
Use `--hardware` to require lowering. The manifest bounds service per row
and separately from a source firing to each immediate source successor.
A chain of k predicates can take k reloads and up to 2k clocks with
contention. Protocol waits remain application-specific. Any level-only
cycle is conservatively rejected, and possible timer-driven cycles withhold
the progress proof. Only the packed model executes comparison clocks.

## 7. Limits

One context has a byte shifter and a modulo-16 counter. A second
variable name cannot allocate another register. There are no calls,
stack, general arithmetic, mailbox or queue. The compiler accepts at
most 128 source states across the file. The chip holds 32 packed rows
including helper comparisons. Contracts and mutations each have four
slots per context. All parsing and checking run on the host.

Generate stimulus explicitly. The project has pin capture and replay
tests. Automatic synthesis of programs from captured traffic remains a
design goal.
