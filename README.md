# Chimaera

Chimaera is a programmable protocol emulator for the Jane Street ASIC
competition. One context can change a byte while the other marks the
original input with a pulse on a separate pin. Both run at 50 MHz with the
host configuration port idle.

A [14-row program](compiler/examples/loaded/bridge.chi) converted **all 256
SPI byte values to UART** in simulation. The first two were `C7` and `04`.
The starts line up two clocks after chip select rises. The first data
bits differ 50 clocks later.

![Captured SPI bytes C7 and 04 aligned at deselection, with their UART replies](docs/plots/bridge.svg)

[Open the offline pin lab](https://github.com/AarushLenka/Chimaera/releases/download/g7b-lab-v2/Chimaera-pin-lab.html) ·
[One-minute demo](docs/demo.md) · [Film sources](video/README.md) ·
[Five-minute overview](#how-one-layout-runs-different-programs) ·
[Engineering report](docs/report.md) ·
[Programming](docs/programming.md) · [Verification](docs/verification.md) ·
[Physical design](docs/physical.md)

## Which 25 was injected?

Download the HTML lab and open it locally. Choose **Fault + witness**.
Compare `A5 → 25` with `25 → 25`. Both replies look identical on UART.
Only the first has a three-clock pulse on UIO 3.

In this [second program](compiler/examples/loaded/intervene.chi), one
context can flip bit 7 while another reads the original SPI wires with
its own shift register. Of 22 inputs, all 16 original A5 bytes produced
a marker. The seeded fault changed 13 of them. Even the three unchanged
A5 bytes produced a pulse. The marker identifies the input, so checking
whether a fault took effect requires looking at TX as well.

The plot below compares **two A5 inputs**. Line up the last data bit of
the two replies. Only the lower trace sends a zero there.

![Both A5s trigger the marker. Bit 7 changes in the lower TX trace.](docs/plots/intervene.svg)

## Reproduce the serial tests

From the repository root with Python 3.11, pytest and Icarus Verilog,
run the following [three RTL cases](test/pins/bridge.py).

```sh
python3 scripts/pin-tests.py --group serial
```

Look for `"distinct": 256`, `"changed": 13` and `"lost": "a6"`. The last
result comes from sending A6 while the previous reply was still on TX.
There is no queue. Send one complete mode-0 byte per selection and
leave time for the 1 Mbaud 8N1 reply. A partial input can carry into
the next transaction. [Restart after truncation](docs/programming.md#recover-an-uncertain-load).

The [v2 release](https://github.com/AarushLenka/Chimaera/releases/tag/g7b-lab-v2)
includes the raw recordings, checksums and a self-contained verifier.
For a fresh run at both levels, follow the [setup guide](docs/verification.md).

## How one layout runs different programs

![The table holds up to 32 rows. Two contexts react to inputs and share one reload grant.](docs/architecture.svg)

The host loads a table of up to 32 reactions over SPI. Each 128-bit
row describes what to wait for, what to drive and which row to arm
next. Each context has an eight-bit shift register and a four-bit
counter. Both can act on the same clock. Only one gets a new row on
that edge. The other can miss an edge while it waits. That distinction
once turned a six-clock SPI high into [seven](docs/report.md#why-the-second-bus-matters).

The bridge uses this row to send the low bit of the byte it just received.
The compiler learned to emit serial mode 2 after routing. Both the RTL
and the layout already contained the datapath.

```text
state bit0 {
    shift_out payload to tx
    within 50 cycles else -> bit1
}
```

Start with the [two-row pulse](compiler/examples/basics/loader_pulse.chi)
to learn the compiler. The [reconfiguration test](test/pins/loaded.py)
replaces it with an I²C target without reset. The [post-layout challenge](docs/challenge.md)
records how the JTAG and pixel exercises were selected.

| Loaded program | What the simulated peer saw |
| --- | --- |
| [SPI command gate](compiler/examples/loaded/guard.chi) | Regenerated 03 on a separate bus. Blocked the other 255 complete bytes at one spacing. [Framing limits](docs/verification.md#timing-contracts-and-negative-controls) apply. |
| [SPI identity](compiler/examples/replay/spi_flash_rewrite.chi) | One EF reply to 9F. Keep MISO dedicated and allow 40 idle clocks after abort. |
| [UART](compiler/examples/loaded/uart.chi) | 53 elicited A6 at 1 Mbaud. Wrong data and a low stop produced silence. |
| [I²C write](compiler/examples/replay/i2c_sensor.chi) | Two ACKs and a free bus at STOP for 84 5A at 100 and 400 kHz. No readback or stretching. |
| [PS/2](compiler/examples/loaded/keyboard.chi) | Two inhibited requests followed by two 1C make codes. |
| [JTAG](compiler/examples/loaded/scan.chi) | A 32-bit IDCODE scan of one synthetic peer. The chip compares only the final byte. |
| [WS2812B V5/W](compiler/examples/loaded/pixel.chi) | One GRB pattern, FF 00 FF, with 320 and 640 ns highs. |
| [Timing fault](compiler/examples/loaded/fault.chi) | A short pulse set UO 7 and masked the output enables for one clock. |

## Evidence for g7b

The [published revision](https://github.com/AarushLenka/Chimaera/tree/62c9b2f105563785811ab80da77e68c8e35d438e)
passed the [ttihp27a shuttle precheck](https://github.com/AarushLenka/Chimaera/actions/runs/50622784313)
with ten checks. Two [legacy prechecks](docs/physical.md#hosted-precheck)
timed out during KLayout. Their readiness jobs were skipped.

- [Twenty paired cases](docs/pin-results.json) agree across 1,046,638 aligned
  RTL and zero-delay gate samples, including configuration. The [four
  RTL sweeps](docs/sweep-results.json) are separate.
- The [8 × 4 IHP CMOS5L layout](submission/gds/tt_um_chimaera.gds) measures
  1724.16 × 710.64 µm. At 50 MHz the [extracted analysis](submission/evidence/gate-result.json)
  gives worst setup of +0.354099 ns and worst hold of +0.108370 ns across
  three nominal-RC corners. There are no silicon measurements.
- [Package](submission/README.md) · [Manifest](submission/MANIFEST.json) ·
  [Pin hashes](docs/pin-hashes.json) · [Datasheet](docs/info.md) ·
  [AI assistance](docs/report.md#development-and-ai-assistance)

## Repository guide

[RTL](src/) · [Compiler](compiler/) · [Examples](compiler/examples/) ·
[Tests](test/) · [Scripts](scripts/) · [Design records](agent-docs/) ·
[License](LICENSE)
