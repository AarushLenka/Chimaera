# Chimaera verification entry points

Run commands from the repository root. The [verification guide](../docs/verification.md)
covers dependencies, commands, expected results, negative tests and limits.

- [host/](host/) tests the compiler and reference model. Run
  `python3 -m unittest discover -s test/host -v`.
- [test.py](test.py) and [tb.v](tb.v) exercise six reset-time fallback
  cases under cocotb. [Makefile](Makefile) selects RTL or the g7b netlist.
- `make -C test rtl` runs eleven standalone [RTL benches](rtl/). The
  [260-cycle comparison](rtl/runtime_equivalence_tb.sv) uses the preserved
  single-read [reference](reference/) for simulation only.
- [formal/](formal/) contains the Yosys equivalence harnesses. The local
  verification script checks descriptor selection, branch lookahead and
  event matching.
- `RUN_COCOTB=1 bash scripts/local-verify.sh` runs the host tests, five
  replay groups, standalone benches, smoke, lint, generic synthesis, three
  block proofs and the six fallback tests at RTL.
- `python3 scripts/pin-tests.py` runs 20 cases through the simulated top-level
  pins. Use `--group serial` for the bridge, intervention and overlap tests,
  `--group loaded` for the first eight cases, `--group controls` for seven
  boundary tests or `--group lab` for PS/2 and SPI jitter. Run `--rtl-sweeps`
  separately for four exhaustive stimulus sets. Use `--gates` with the verified IHP models
  for zero-delay netlist simulation. Choose a fresh `--out` directory.
  The runner checks XML identities and rejects errors, failures or skips.
- [pin-plots.py](../scripts/pin-plots.py) draws eight waveforms from a complete paired-suite run. The
  [recorded results](../docs/pin-results.json) include the exact loader hashes.

The simulation-only reference, stimuli and IHP model aliases are excluded
from the production source list.
