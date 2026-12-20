# Chimaera · A protocol as a sequence of timed decisions

**Jane Street Protocol Emulator ASIC Competition · Aarush Lenka**

Consider a test fixture between a controller and a peripheral. One test
needs a reply after the last bit of a command. Another needs the same
exchange with one bit corrupted, or a command suppressed entirely. In all
three, the reply deadline belongs to the peripheral bus. Waiting for a
host round trip can change the very failure being investigated.

Chimaera moves that decision into a loaded state. The host declares an
event, an optional deadline, what to do to the pins and how to choose the
next state. Once armed, the hardware can answer with the host clock stopped.
The useful measure of programmability is what a new program can make a
second device observe after the layout is fixed.

[Try the experiment](demo.md) · [Load an image](programming.md) ·
[Read the tests](verification.md) · [Follow the layout](physical.md)

## An observable intervention

SPI exposes an easy mistake. Releasing the reply wire cannot retract a
command already delivered to the other device. In the original
[classifier](../compiler/examples/replay/spi_firewall.chi), the paths for `03`,
`02`, `20` and `9F` all release MISO. The [replay](../scripts/replay-demos.py)
checks the internal decision. All four 21-cycle output traces have zero
drive and enable. That test remains useful for branch behavior.

The new [guard](../compiler/examples/loaded/guard.chi) puts the downstream device
on **separate wires**. Capture eight bits while upstream select is low.
If the value is `03`, wait for upstream deselection, then assert a second
select and emit the allowed byte from scratch. Every other complete byte
leaves the second bus idle. Context 1 marks the end of the incoming
transaction, including a partial one.

![Actual guard output for admitted and denied commands](plots/guard.svg)

The two cases have the same upstream timing. The observer on the second
bus sees `00000011` on eight rising edges for the admitted case. For `02`
there is neither selection nor a clock pulse. The [complete sweep](pin-results.json)
tests all possible one-byte inputs with this framing. It cannot establish
behavior for arbitrary streaming traffic. There is no space here for
general buffering, address parsing or a read data path. A host must leave
a gap between commands.

A timing error made the second context particularly instructive. In an
early version the first generated clock high lasted **seven** cycles.
The observer's timeout asked for a new row just as the serializer needed
one. The first edge was on time, but the following state armed late.
Changing the observer timeout from four to two clocks restored six clocks
high and six low. The [peer](../test/pins/loaded.py) checks every half-bit.
A byte-only comparison would have missed this failure.

## What happens on an edge

![Loaded architecture with two private descriptor read paths and a common reload arbiter](architecture.svg)

1. The [input front end](../src/chimaera_input_frontend.v) synchronizes
   UIO and supplies aligned levels and edges. The digital tests place an
   input before a rising system edge and observe an armed response two
   sampled edges later. An asynchronous change has phase uncertainty.
2. A [reaction cell](../src/chimaera_reaction_cell.v) holds a match,
   countdown and predecoded value and enable masks. When armed it acts
   on the matching edge, or on expiry if no event matches. An intentional
   mutation can delay or suppress the action.
3. The [execution logic](../src/chimaera_generic_execution_engine.v)
   maintains one byte and one four-bit counter per context. It can
   sample, count and branch on the updated values. It evaluates both
   possible sampled-bit outcomes ahead of selection. Timeout chooses
   the third successor. There is no instruction fetch loop between the
   match and its ordinary output action.
4. Both contexts can fire together. There are two private 128-bit read
   paths into one 32-row store. Each resolves a local candidate from
   true, false, timeout and pending. The [arbiter](../src/chimaera_program_runtime.v)
   grants one reload per edge. Pending work wins over a new request.
   Context 0 wins a fresh tie. With two requesters an unserved successor
   gets the next edge. Software must budget for rearm and any extra
   comparison rows. An edge arriving while disarmed can be lost.

The [128-bit encoding](programming.md) spends most of the row on masks,
deadlines and immediate actions. This makes direct pin response cheap in
cycles but costs 4,096 bits of descriptor storage and wide read networks.
Sharing the reload grant saves hardware at the cost illustrated by the
stretched clock. The [physical work](physical.md) shows why the fanout and
placement of these and other control paths mattered.

## What can change without layout work

A [challenge record](challenge.md) preceded new firmware. The low two
bits of the frozen GDS digest selected one item from each of two short
lists. The lists were chosen with knowledge of the design. This was a
reproducible, nonblind exercise. Both selected applications ran with the
pre-extension compiler.

**A JTAG controller spends every row.** The [scan](../compiler/examples/loaded/scan.chi)
drives TMS high for five clocks, visits Run-Test/Idle, Select-DR, Capture-DR
and Shift-DR, shifts 32 bits, then exits through Update-DR to idle. The
peer has one IDCODE-selected device. A separate TAP decoder reconstructs
the complete word. The chip compares just the final eight bits. Changing
a lower byte while keeping that byte fixed is a positive control for this
boundary. All 32 descriptors are occupied. Extending this image to select
arbitrary instructions would require a different encoding strategy or a
second load.

![Last eight scan bits with two different synthetic IDCODE values](plots/scan.svg)

**A pixel spends time instead of rows.** The [pixel image](../compiler/examples/loaded/pixel.chi)
uses a counted group for each color. Its 16 rows produce GRB `FF 00 FF`
with 62 clocks per symbol. At the nominal system clock the two high
durations are 320 and 640 ns. The first interval pulls the line low
before data. The observed trailing low lasts 15,547 clocks. A decoder
rejects an otherwise identical capture with one high shortened to 460 ns.
This is one digital test pattern for the V5/W timing windows. It does
not establish voltage margins or LED behavior.

![Two pixel symbols and the rejected 460 ns control](plots/pixel.svg)

**Framing can cost more than a byte.** The [UART responder](../compiler/examples/loaded/uart.chi)
samples LSB-first data into a left shifter, checks the stop level, and
coalesces runs of equal transmit bits. It takes 19 rows to recognize
`53` and answer `A6`. The [SPI identity image](../compiler/examples/replay/spi_flash_rewrite.chi)
returns just one identity byte. These are loaded exchanges, distinct from
the hardwired bootstrap examples.

## Make a fault repeatable

An LFSR shared by the contexts advances once on a cycle in which either
fires. A seed alone therefore specifies a replay only with the same event
history. The host extension exposes the existing comparison byte for
flip and delay records. The draw is the XOR of the upper and lower LFSR
bytes. A draw at or below the threshold admits the effect. The old
default admits every draw.

For the [fault image](../compiler/examples/loaded/fault.chi), a rising probe samples
one. An admitted flip changes that bit to zero. The falling edge publishes
the decision on UIO 1. A separate bit-array recurrence predicts the flags.
With threshold 127 two runs at `1234` give `1010000111000001`. The same
pulses at `BEEF` give `1111011100000110`. These are deterministic test
vectors. No assumption of independent random errors is required.

A [monitor](../src/chimaera_contract_monitor.v) evaluates timing records in
parallel. Four clocks high meets the test contract. Three clocks sets a
sticky trigger and drops both contexts' enables for one clock. The
trigger and compact status are observable. Internal RTL trace storage
has no serial readout and can be optimized away. Do not rely on it as a
logic analyzer or treat one clock of release as permanent shutdown.

![Short pulse, one clock of output release and persistent trigger](plots/fault.svg)

## Where the checks end

The [compiler](../compiler/compiler.py) checks role ownership, open-drain
actions, control flow, durations and binding isolation. Lowering checks
representability. A manifest can report a conditional scheduling result.
The peer must actually satisfy the spacing assumptions. There is no
general proof of protocol conformance or arbitrary program safety.
[Verification](verification.md) separates host, model, block proofs, pin
tests and extracted analysis. The [implementation](physical.md) is a frozen
8 × 4 custom GDS. These results precede fabrication.

## Development and AI assistance

Aarush Lenka directed the project, set the freeze boundary and approved
the recorded setup trade and g7b installation. AI coding assistants
helped develop and debug the RTL and tools, investigate physical closure,
write firmware and tests, operate verification tools, organize the
evidence and draft this report. The independent decoders are separate
algorithms in the same project, without an independent human certification.
The evidence is the reproducible stimulus, pin samples, rejection controls,
SAT checks, signoff reports and published-file hashes. See the
[decision record](../agent-docs/decisions.md) and [engineering log](../agent-docs/flow.md).
