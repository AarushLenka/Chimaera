# Compiler and protocol programs

The Python package turns a `.chi` program into rows that the chip can load
through its serial port. From the repository root, compile the pulse example
with Python 3.11 or newer.

```sh
out=$(mktemp -d)
python3 -m compiler compiler/examples/basics/loader_pulse.chi \
  --clock-hz 50000000 \
  --bind 'loader_pulse.request=uio[0]' \
  --bind 'loader_pulse.response=uio[1]' \
  --output "$out/pulse"
wc -c "$out/pulse.loader.bin"
```

The binary contains 21 four-byte frames. From the same shell, run
`python3 "$out/pulse.random_test.py"` with Icarus Verilog installed to
replay 256 cycles against the RTL. The [programming guide](../docs/programming.md)
explains the 84 bytes, how to bind pins and how to check the loader response.

## Choose a program

| Directory | Start here | What to look for |
| --- | --- | --- |
| [basics/](examples/basics/) | [Pulse](examples/basics/loader_pulse.chi) and [I²C ACK](examples/basics/i2c_ack.chi) | The [reload test](../test/pins/loaded.py) switches between them without a reset. |
| [replay/](examples/replay/) | [SPI classifier](examples/replay/spi_firewall.chi) | The [replay script](../scripts/replay-demos.py) compares the reference model with the RTL runtime. Both branches release MISO. |
| [loaded/](examples/loaded/) | [Two-port SPI gate](examples/loaded/guard.chi) | A separate downstream receiver sees an allowed command. Try the [pin tests](../test/README.md) to observe what happens to the other 255 bytes. |

The folders group examples by purpose. Some programs appear in more than
one experiment. The [verification matrix](../docs/verification.md) identifies
which programs were exercised through the loader on both RTL and gates.

## Follow a compilation

The [parser](parser.py) builds a syntax tree. The [compiler](compiler.py)
checks roles and timing, and the [backend](backend.py) packs the rows.
The [reference model](model.py) and [RTL replay](rtl_replay.py) compare
behavior for the same synchronized inputs. The [host tests](../test/host/)
cover these steps and invalid programs.
