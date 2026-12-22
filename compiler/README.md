# Compiler and protocol programs

The Python package turns a `.chi` program into rows that the chip can load
through its serial port. From the repository root, compile the pulse example
with Python 3.11 or newer.

```sh
out=$(mktemp -d)
python3 -m compiler compiler/examples/basics/loader_pulse.chi \
  --hardware --clock-hz 50000000 \
  --bind 'loader_pulse.request=uio[0]' \
  --bind 'loader_pulse.response=uio[1]' \
  --output "$out/pulse"
wc -c "$out/pulse.loader.bin"
```

Run the package in place. Python's standard library suffices for compilation.
Check the exit status before using a file. `--hardware` fails if the
program cannot fit the chip. Without it a valid host object can still
lack a loader stream.

The binary contains 21 four-byte frames. From the same shell, run
`python3 "$out/pulse.random_test.py"` with Icarus Verilog installed to
replay 256 cycles against the RTL. The [programming guide](../docs/programming.md)
explains the 84 bytes, how to bind pins and how to check the loader response.

## Choose a program

| Directory | Start here | What to look for |
| --- | --- | --- |
| [basics/](examples/basics/) | [Pulse](examples/basics/loader_pulse.chi) and [I²C ACK](examples/basics/i2c_ack.chi) | The [reload test](../test/pins/loaded.py) switches between them without a reset. |
| [replay/](examples/replay/) | [SPI classifier](examples/replay/spi_firewall.chi) | The [replay script](../scripts/replay-demos.py) compares the reference model with the RTL runtime. Both branches release MISO. |
| [loaded/](examples/loaded/) | [Bridge](examples/loaded/bridge.chi) and [intervention](examples/loaded/intervene.chi) | The same `shift_out` operation sends a live byte in both programs. The second adds a conditional flip and a witness on UIO 3. |

Run `python3 scripts/pin-tests.py --group serial` with pytest and Icarus.
For the separate [command gate](examples/loaded/guard.chi), try
`--case guard --case sweep`. Only 03 reaches the downstream bus in
the complete-byte sweep. The [verification matrix](../docs/verification.md) identifies
which programs were exercised through the loader on both RTL and gates.

## Follow a compilation

The [parser](parser.py) builds a syntax tree. The [compiler](compiler.py)
checks ownership, durations and control flow. The [backend](backend.py)
assigns one row per state plus one helper per additional predicate. Use
the [language reference](../agent-docs/DSL_SPEC.md) for syntax. The
manifest gives local rearm bounds. Peer timing still needs a test.
The [reference model](model.py) and [RTL replay](rtl_replay.py) compare
behavior for the same synchronized inputs. The [host tests](../test/host/)
cover these steps and invalid programs.
