# Chimaera | Programmable reactions at the pins

**Jane Street Protocol Emulator ASIC Competition · Aarush Lenka**

A UART log shows two identical replies, both `25`. One came from a
controller sending `25` over SPI. The other started as `A5`. A test
fixture needs a way to tell the two apart even when it caused the error
itself. Chimaera runs one program to convert the byte and inject a
fault, and a second context to mark what arrived on the wire.

The design starts with a constraint. When an input edge arrives, the
output action must already be ready. Each context holds one *reaction*,
a condition, timer and pin update packed into a programmable row. An
armed context can execute that update on the synchronized edge itself.
Choosing the next reaction can take longer. That trade makes the two
replies possible and explains a [timing failure](#why-the-second-bus-matters)
that a byte decoder missed.

## First, send every byte unchanged

The control experiment uses just one context. Feed it `C7`, then `04`,
leaving time for a reply. SPI presents the most significant bit first.
UART starts at the other end. A single [14-row program](../compiler/examples/loaded/bridge.chi)
handled all 256 byte values after the layout was frozen. The host
configuration pins stayed idle throughout the transfers.

![The UART start stays put while the eight data bits change](plots/bridge.svg)

[Try it](demo.md) · [Read a descriptor](programming.md) ·
[Reproduce the evidence](verification.md) · [Follow the layout](physical.md)

```sh
python3 scripts/pin-tests.py --group serial
```

With Python 3.11, pytest and Icarus this runs the RTL demonstration.
The compiler produces 117 host frames. The [pin test](../test/pins/link.py)
sends those frames plus a repeated RESUME to read status. It then
leaves the host link idle. Eight incoming rising edges shift MOSI
into a register. Two sampled clocks after CS rises, TX goes low for
the start bit. The next row waits 50 clocks before sending bit 0.

```text
state bit0 {
    shift_out payload to tx
    within 50 cycles else -> bit1
}
```

The [routed runtime](../src/chimaera_program_runtime.v) already had a
third serial mode. The old compiler used only hold and sample. Setting
bits 125:124 to 2 lets the next pin action take its value from the low
bit of the live byte. When that action fires the register shifts right.
Adding `shift_out` to the language required settling which value to
use when both contexts request a row together.
On an immediate reload it is the updated byte. On a deferred reload
it is the stored byte. A [two-context regression](../test/host/test_serial.py)
makes the second context wait, then transmit the bit it just sampled.

The comparison starts at the pins. Reconstruct the input from selected
clock rises. Find TX exactly two samples after deselection. Read all
ten UART symbols at their centers, then check every clock, including
the idle intervals. Invert one center sample in a copy and require a
decoding failure. The RTL run lasted **201,267 clocks**. Four gate
runs each took 64 consecutive bytes with the same load. After aligning
the repeated setup intervals, every input and output sample agreed.

The UART side sets the pace. Each 8N1 frame takes 10 µs at 50 MHz.
With 5 to 12 clocks per SPI half and 525 to 584 clocks between selections,
the shuffled run delivered about 70,600 bytes/s. Divide 256 by
181,299 application clocks at 50 MHz, including the final idle gap.
That is a rate for this stimulus. There is no FIFO. Sending A6 during
a 53 reply loses A6. Sending seven bits `0000001` and then selecting
again for `80` produces `03` even after a long idle. The capture state
is still waiting for bit eight. A peer must send complete frames and
[restart the program](programming.md#recover-an-uncertain-load) after truncation.

## Tell a real 25 from an injected one

The [second
image](../compiler/examples/loaded/intervene.chi) spends 20 rows.
Context 0 receives and serializes as before. A mutation can flip
bit 7 of A5. Context 1 reads the same input pins with its own shifter,
recognizes A5 and drives a marker. It never reads the altered byte.

![Input, independent marker and TX on the same time base](plots/intervene.svg)

| SPI input | Count | UART output | Marker |
| --- | ---: | --- | --- |
| A5 with admitted flip | 13 | 25 | High for three clocks |
| A5 with missed draws | 3 | A5 | High for three clocks |
| Original 25 | 1 | 25 | Released |
| 42, 5A and FF | 5 | Unchanged | Released |

Open the [pin lab](demo.md). Transfers 2 and 5 produce the two identical
replies. Only transfer 2 drives UIO 3 high at offsets +2, +3 and +4.
Transfer 15 shows why the marker needs careful interpretation. It goes
high even though TX still sends A5. Look at both outputs to distinguish
an attempted fault from a successful one.

With seed `0x1234` and threshold 127 the fault changed every A5 in the
first eleven transactions. Continuing that exact history produced
three unaltered A5 replies. A missed draw on bit eight leaves A5
available for a second test at the start action. The independent
[oracle](../test/pins/bridge.py) counts the observer's comparison
firings and models the generator as an array of bits. Two simultaneous
firings advance it once. At deselection both contexts act immediately.
The observer then waits one grant before its two-clock timer starts.
That accounts for all three marker samples without stretching TX.

## Why the second bus matters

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
general buffering, address parsing or a read data path. Allow 32 idle clocks after a partial selection and
112 after a full one. A long selection carrying 03 FF still emits 03.
The prefix 0000001 and a five-clock gap before 80 can also produce 03.
The [seeded trials](plots/jitter.svg) cover 128 allowed, 256 denied
and 128 partial selections within their specified gaps.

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
coalesces runs of equal transmit bits. It takes 21 rows to recognize
`53` and answer `A6`. The [SPI identity image](../compiler/examples/replay/spi_flash_rewrite.chi)
returns one EF identity byte for 9F. Returning to idle after an interrupted
reply cost eight extra rows. Timeout fires the same action as a matched
edge, so each falling-edge wait needed a separate drive row to avoid
driving another bit on expiry. The first bit now arrives three clocks
after the fall. The worst release observed across 33 truncation points
was 30 clocks. Keep MISO dedicated and allow 40 idle clocks.

**The peer can hide a stuck bus.** A replay that supplied every
requested I²C rise hid a clock held low by the target. With wired-low
feedback the ACK had zero high samples and the line stayed low through
500 more released clocks. Removing the hold and keeping the delay gave
512 ACKs and 256 free STOPs over all data bytes at RTL. The example
covers one bounded write. The loaded UART also needed its own test.
A one-clock start glitch used to elicit a reply. A midpoint check now
rejects widths 1 to 25 at the original data timing. The bootstrap UART
has separate logic and tests.

**A keyboard needs both open-drain lines.** The [PS/2 transmitter](../compiler/examples/loaded/keyboard.chi)
uses 26 rows. Holding either wire low inhibits a request. Two subsequent
requests produce 1C with 35 µs clock halves. Inverting parity or shortening
a low interval to 1,499 clocks makes the decoder reject the frame.
The [original lab](https://github.com/AarushLenka/Chimaera/releases/tag/g7b-lab-v1)
preserves the earlier study. Both added experiments run directly from
this tree.

![Data changes during high phases of the generated PS/2 clock](plots/keyboard.svg)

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

## What a comparison row costs

A guard test failed on the eleventh synchronized sample. The model
had already released the marker. The chip still drove it. A source
branch had become two physical rows, and the second row took the
reload slot the model had given to the marker. A smaller example
showed the consequence directly. With one clock between a rise and
fall the source model caught both, but RTL and gates missed the fall.
With two clocks both worked. We kept the failing vector, gave the
[packed model](../compiler/model.py) the actual comparison rows and
kept the separate source and external checks. A chain of k comparisons
can require 2k clocks with contention. The compiler reports local gaps
and withholds a general protocol timing proof.

## What had to close physically

The [g7b layout](physical.md) uses 8 × 4 tiles. Splitting a net
to reduce fanout can make timing worse if its buffer lands far from
the loads. One early placement missed slow setup by 1.9525 ns.
Even after placement improved, antenna repair added diode inputs to
drivers that had just passed the load check. Putting the check after
each repair left zero fanout findings at eight loads. Across the three
extracted nominal-RC corners at 20 ns, worst setup was +0.354099 ns
and worst hold +0.108370 ns. A zero-delay simulation cannot provide
those numbers.

## Where the checks end

The [compiler](../compiler/compiler.py) checks pin ownership, open-drain
actions, control flow and durations. A role name does not allocate a
register. The hardware target fits one byte and one counter per context. Lowering checks
representability. A manifest can report a conditional scheduling result.
The peer must actually satisfy the spacing assumptions.
The host must isolate peers during reset and loading. A duplicate COMMIT
can restore a driven bootstrap TX even after HALT. Use the
[verified recovery sequence](programming.md). The monitor's upper
width rule is strict. It reports on the clock following high sample N,
even on a fall. Inclusive upper limits remain host-only. There is no
general proof of protocol conformance or arbitrary program safety.
[Verification](verification.md) separates host, model, block proofs, pin
tests and extracted analysis. The [implementation](physical.md) is a frozen
8 × 4 custom GDS. These results precede fabrication.

## What another program can change

A different command table, a new edge sequence or another serial bit
order can fit the existing layout if the program fits in 32 rows and
the peer respects the rearm gaps. The first two examples after routing
used the original toolchain. The bridge needed a new language operation
for a datapath already present. These are two ways to extend the same
ASIC after fabrication.

More rows, a second simultaneous reload grant or a receive FIFO would
change the hardware. So would a guarantee that malformed host traffic
can never restore a bootstrap driver. A field deployment would also
need a board test of clocking, pull-ups and peer isolation. The
[release](https://github.com/AarushLenka/Chimaera/releases/tag/g7b-lab-v2)
contains the digital evidence and [shuttle results](physical.md#hosted-precheck).

## Development and AI assistance

Aarush Lenka directed the project, set the freeze boundary and approved
the recorded setup trade and g7b installation. AI coding assistants
helped develop and debug the RTL and tools, investigate physical closure,
write firmware and tests, operate verification tools, organize the
evidence and draft this report. They also helped build the offline
viewer and render the demonstration from recorded pin samples. The
voice-over uses local text-to-speech. The independent decoders are separate
algorithms in the same project, without an independent human certification.
The evidence is the reproducible stimulus, pin samples, rejection controls,
SAT checks, signoff reports and published-file hashes. See the
[decision record](../agent-docs/decisions.md) and [engineering log](../agent-docs/flow.md).
