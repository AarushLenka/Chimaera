# Chimaera

**Load 14 rows, stop the host clock and send any byte over SPI.**
Chimaera sends that same byte over UART, reversing the wire order as it
goes. The first two inputs below are `C7` and `04`. The start bits line
up. The data changes with MOSI.

![Two captured SPI bytes, aligned at deselection, and their distinct UART responses](docs/plots/bridge.svg)

[Competition report](docs/report.md) · [One-minute demo](docs/demo.md) ·
[Programming guide](docs/programming.md) · [Verification](docs/verification.md) ·
[Physical design](docs/physical.md) · [Datasheet](docs/info.md)

## Try it

Run from the repository root with Python 3.11, pytest and Icarus Verilog.
[Setup and gate instructions](docs/verification.md) include the pinned
dependencies and clean-checkout commands.

```sh
python3 scripts/pin-tests.py --group serial
```

The runner compiles the [bridge](compiler/examples/loaded/bridge.chi),
clocks its loader through the host pins and prints the raw trace directory.
Look for `"distinct": 256` and `"rejected": "inverted data center"`.
The decoder reads both buses and rejects a damaged copy. All 256 shuffled
bytes passed in a single RTL run and in four independent batches on the
frozen zero-delay gate netlist.

At 50 MHz, use one mode-0 byte per select, 5–12 clocks per half and
525–584 clocks deselected. TX starts two samples after CS rises, at
1 Mbaud 8N1. There is no queue. The `overlap` case loses A6 during
a reply. A truncated byte can contaminate the next one. Restart on
incomplete input.

## Change a byte and witness the original

A [second load](compiler/examples/loaded/intervene.chi) adds a seeded
bit flip and an independent observer. Both contexts read the same wires.
One transmits the resulting byte and the other pulses UIO 3 whenever
the original was A5. In 22 transfers, all 16 A5 inputs were marked.
Thirteen became 25 and three passed unchanged. An ordinary 25 went
through without a mark. The test checks the entire bit stream and every
enable, including the one-clock reload collision.

![A5 becomes 25 while the second context marks the original](docs/plots/intervene.svg)

## How it works

![The compiler programs 32 rows. Two reaction contexts share reload service, while the monitor can release outputs.](docs/architecture.svg)

Each row can wait for an edge or a deadline, change pin values and enables,
sample a bit, and choose the next row. This [complete example](compiler/examples/basics/loader_pulse.chi)
uses two rows. A rising request produces a pulse capped at four clocks.

```text
protocol loader_pulse {
    pin request input
    pin response output
    state idle {
        on rise(request) {
            drive response high
            count requests
            goto wait_release
        }
    }
    state wait_release {
        on fall(request) {
            drive response low
            goto idle
        }
        within 4 cycles else -> idle
    }
}
```

See the [wire format and exact load](docs/programming.md). The
[reconfiguration test](test/pins/loaded.py) replaces this program with an
I²C address target without resetting the chip.

## Put a command gate between two buses

The [guard](compiler/examples/loaded/guard.chi) regenerates 03 on a
second select, clock and data bus. At one fixed spacing all other 255
bytes were blocked. A separate [jitter study](docs/plots/jitter.svg)
covers 512 transfers including 128 aborts.

![Regenerated clock and select for 03 and an idle output bus for 02](docs/plots/guard.svg)

This is a **framed, one-byte gate**. Allow at least 32 idle clocks after
a partial transfer and 112 after a full one. A long selection carrying
03 FF can emit 03. A seven-bit prefix and a five-clock gap can also
combine with the next byte. There is no address, payload or read path.

## What changed after layout

The [challenge record](docs/challenge.md) fixes the draw, references and
success criteria before firmware. Both selections used the existing compiler.

| Program | What the external checker observes |
| --- | --- |
| [JTAG](compiler/examples/loaded/scan.chi) | 43 TCK rises, 32 IDCODE bits, return to idle, high-byte match and mismatch |
| [WS2812B V5/W](compiler/examples/loaded/pixel.chi) | GRB `FF 00 FF`, 320/640 ns digital highs, 310.94 µs trailing low at 50 MHz |
| [UART](compiler/examples/loaded/uart.chi) | 1 Mbaud 8N1, `53` → `A6`, silence on wrong data or a bad stop |
| [SPI identity](compiler/examples/replay/spi_flash_rewrite.chi) | `9F` → one `EF` byte, high impedance on `9E`. Use dedicated MISO and 40 idle clocks for abort recovery |
| [I²C write](compiler/examples/replay/i2c_sensor.chi) | Two resolved ACKs and free STOP for 84 5A at 100 and 400 kHz, without stretching or readback |
| [PS/2](compiler/examples/loaded/keyboard.chi) | Two inhibited requests followed by two 1C make codes on open-drain pins |
| [Fault and monitor](compiler/examples/loaded/fault.chi) | Repeated seed gives identical flags. A short pulse sets UO 7 and releases output enables for one clock |

The [historical lab and narrated tour](https://github.com/AarushLenka/Chimaera/releases/tag/g7b-lab-v1)
use the older paths at `6f17d9f`. Reproduce its additional experiments
in this checkout with `python3 scripts/pin-tests.py --group lab`.

## Layout and evidence

Twenty paired simulations agree over **1,046,638 aligned clocks**.
Four [RTL sweeps](docs/sweep-results.json) add 1,637,749 clocks.
[Raw hashes](docs/pin-hashes.json) and [decoded results](docs/pin-results.json)
let you check a new run without trusting the plots.

**g7b · IHP SG13CMOS5L · 8 × 4 tiles · 1724.16 × 710.64 µm · 50 MHz**.
Extracted worst setup is **+0.354099 ns**, worst hold **+0.108370 ns**.
All three corners have zero fanout findings at eight loads.
[Signoff table](submission/evidence/gate-result.json) ·
[Sealed package](submission/README.md) · [Manifest](submission/MANIFEST.json) ·
[Program hashes and results](docs/pin-results.json) ·
[Actions by revision](https://github.com/AarushLenka/Chimaera/actions?query=branch%3Asubmission-8x4)

GDS SHA-256 is `3d62948f0333127f6fd4181c2861421ef62a48ae3f3c03d089a4b8815d2266d0`.
All protocol results here are simulations. The timing margins come from
extracted analysis. The package records its original local status. Check
the exact revision's runs for hosted results. Portal submission is separate.

## Repository guide

| Directory | What lives here |
| --- | --- |
| [src/](src/) | Verilog for the chip and its physical design configuration |
| [compiler/](compiler/) | Python compiler, reference model and [example programs](compiler/examples/) |
| [test/](test/) | Host tests, RTL benches, formal checks, pin tests and Tiny Tapeout simulation entry points |
| [scripts/](scripts/) | Commands that run simulations, draw waveforms and check the physical package |
| [submission/](submission/) | Frozen g7b layout, netlist, timing data and signoff evidence |
| [docs/](docs/) | Datasheet, programming guide, verification results and competition report |
| [agent-docs/](agent-docs/) | Design specifications, [decision log](agent-docs/decisions.md), [development log](agent-docs/flow.md) and [physical design history](agent-docs/physical/) |

[License](LICENSE)
