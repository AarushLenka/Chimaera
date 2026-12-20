# Chimaera

**A protocol emulator you program at the pins.** Give Chimaera a table of
events, deadlines and pin actions. Stop the configuration clock. The chip
can now answer a UART frame, scan a JTAG device, send a pixel, or decide
whether a command should appear on a second bus.

[Competition report](docs/report.md) · [Programming guide](docs/programming.md) ·
[Verification](docs/verification.md) · [Physical design](docs/physical.md) ·
[One-minute demo](docs/demo.md) · [Datasheet](docs/info.md)

## Try the two-port SPI gate

One context samples an upstream byte. Another marks the end of the transfer.
The downstream device has its **own select, clock and data pins**. In a
sweep of all 256 byte values at one fixed rate and spacing, only `0x03`
produced a downstream command. A seven-bit prefix also left that bus idle.
This experiment covers one-byte mode-0 commands. It has no address, payload
or return path.

![Timing from the pin test. After upstream CS rises, 03 selects the second bus and clocks 00000011. With 02 the second bus stays idle.](docs/plots/guard.svg)

From a checkout of [submission-8x4](https://github.com/AarushLenka/Chimaera/tree/submission-8x4)
with Python 3.11 and Icarus Verilog on PATH, run the two tests at top-level RTL.

```sh
python3 -m venv /tmp/chimaera-demo
. /tmp/chimaera-demo/bin/activate
python3 -m pip install -r test/requirements.txt
python3 scripts/pin-tests.py --case guard --case sweep
```

The runner compiles [guard.chi](examples/loaded/guard.chi), sends real serial
frames, checks status, then prints decoded transfers and the trace directory.
Look for `"blocked": 255` and `"forwarded": ["03"]`. The
[gate instructions](docs/verification.md) run the same observer on the
netlist shipped with the layout.

## How it works

![The compiler programs 32 rows. Two reaction contexts share reload service, while the monitor can release outputs.](docs/architecture.svg)

Each row can wait for an edge or a deadline, change pin values and enables,
sample a bit, and choose the next row. This [complete example](examples/phase5/loader_pulse.chi)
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

## What changed after layout

The [challenge record](docs/challenge.md) fixes the draw, references and
success criteria before firmware. Both selections used the existing compiler.

| Program | What the external checker observes |
| --- | --- |
| [JTAG](examples/loaded/scan.chi) | 43 TCK rises, 32 IDCODE bits, return to idle, high-byte match and mismatch |
| [WS2812B V5/W](examples/loaded/pixel.chi) | GRB `FF 00 FF`, 320/640 ns digital highs, 310.94 µs trailing low at 50 MHz |
| [UART](examples/loaded/uart.chi) | 1 Mbaud 8N1, `53` → `A6`, silence on wrong data or a bad stop |
| [SPI identity](examples/phase6/spi_flash_rewrite.chi) | `9F` → one `EF` byte, high impedance on `9E` |
| [Fault and monitor](examples/loaded/fault.chi) | Repeated seed gives identical flags. A short pulse sets UO 7 and releases output enables for one clock |

## Silicon and evidence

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

[License](LICENSE) · [Decision log](agent-docs/decisions.md) · [Development log](agent-docs/flow.md)
