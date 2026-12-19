# Chimaera

Chimaera loads timed protocol state machines through a serial port. Two
contexts can act on the same clock edge. The [8×4 g7b package](submission/README.md)
holds the 50 MHz CMOS5L implementation, its ECO history and three-corner
signoff, including zero fanout findings at the library limit of eight.

## Reproduce the local checks

Use Python 3.11+, Icarus Verilog, Make, Verilator and Yosys. For the route
check, put the pinned support tools in an empty `tt/` directory.

```sh
git clone https://github.com/TinyTapeout/tt-support-tools.git tt
git -C tt checkout --detach d66cf179e7bc4d296362ab7e2e3b344dc3c4f665
python3 scripts/verify-custom-gds.py --require-ready
python3 scripts/verify-submission-route.py
bash scripts/local-verify.sh
```

See the [datasheet](docs/info.md), [test instructions](test/README.md)
and [engineering checkpoints](scoping/8x4/README.md).
