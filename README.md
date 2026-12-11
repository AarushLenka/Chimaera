![](../../workflows/gds/badge.svg) ![](../../workflows/docs/badge.svg) ![](../../workflows/test/badge.svg) ![](../../workflows/fpga/badge.svg)

# Tiny Tapeout Verilog Project Template

- [Read the documentation for project](docs/info.md)

## What is Tiny Tapeout?

Tiny Tapeout is an educational project that aims to make it easier and cheaper than ever to get your digital and analog designs manufactured on a real chip.

To learn more and get started, visit https://tinytapeout.com.

## Set up your Verilog project

1. Add your Verilog files to the `src` folder.
2. Edit the [info.yaml](info.yaml) and update information about your project, paying special attention to the `source_files` and `top_module` properties. If you are upgrading an existing Tiny Tapeout project, check out our [online info.yaml migration tool](https://tinytapeout.github.io/tt-yaml-upgrade-tool/).
3. Edit [docs/info.md](docs/info.md) and add a description of your project.
4. Adapt the testbench to your design. See [test/README.md](test/README.md) for more information.

The GitHub GDS action packages the locally hardened ECO implementation using
Tiny Tapeout's custom GDS action. The [submission package](submission/README.md)
contains the GDS, matching LEF and Verilog, ECO scripts, tool/PDK versions and
verification reports. Fanout closure and final submission validation remain open.

## Local verification and hardening

Run the fast local gate before committing RTL or host-tool changes:

```sh
bash scripts/local-verify.sh
```

This runs the dependency-free host tests, standalone RTL benches, Phase 4 smoke
simulation, Verilator lint, and generic Yosys synthesis. If a cocotb environment
is available, include it explicitly with `RUN_COCOTB=1 bash scripts/local-verify.sh`.

The local LibreLane entry point is:

```sh
bash scripts/local-harden.sh
```

It follows Tiny Tapeout's CMOS5L local-hardening flow: `tt-support-tools` must
be checked out at `tt/` on branch `ihp-sg13cmos5l`, the selected Python
environment must contain LibreLane `3.1.0.dev3`, Docker must be available, and
`PDK_ROOT` must contain a fresh PDK installed with:

```sh
export PDK_ROOT=/tmp/chimaera-ttsetup/pdk
bash scripts/install-cmos5l-pdk.sh
export TT_PYTHON=/tmp/chimaera-ttsetup/venv/bin/python
bash scripts/local-harden.sh
```

The wrapper regenerates `src/user_config.json` from `info.yaml`, which keeps
the hardening template at the fixed 6x4 / 24-tile allocation. The checked-in
`src/config.json` enables all-corner timing, slew/capacitance, Magic DRC,
KLayout DRC, and LVS checks; generated `runs/` output remains untracked. The
GitHub GDS workflow checks and packages the preserved custom GDS separately;
running this local RTL flow does not recreate the physical ECO automatically.

## Enable GitHub actions to build the results page

- [Enabling GitHub Pages](https://tinytapeout.com/faq/#my-github-action-is-failing-on-the-pages-part)

## Resources

- [FAQ](https://tinytapeout.com/faq/)
- [Digital design lessons](https://tinytapeout.com/digital_design/)
- [Learn how semiconductors work](https://tinytapeout.com/siliwiz/)
- [Join the community](https://tinytapeout.com/discord)
- [Build your design locally](https://www.tinytapeout.com/guides/local-hardening/)

## What next?

- [Submit your design to the next shuttle](https://app.tinytapeout.com/).
- Edit [this README](README.md) and explain your design, how it works, and how to test it.
- Share your project on your social network of choice:
  - LinkedIn [#tinytapeout](https://www.linkedin.com/search/results/content/?keywords=%23tinytapeout) [@TinyTapeout](https://www.linkedin.com/company/100708654/)
  - Mastodon [#tinytapeout](https://chaos.social/tags/tinytapeout) [@matthewvenn](https://chaos.social/@matthewvenn)
  - X (formerly Twitter) [#tinytapeout](https://twitter.com/hashtag/tinytapeout) [@tinytapeout](https://twitter.com/tinytapeout)
  - Bluesky [@tinytapeout.com](https://bsky.app/profile/tinytapeout.com)

## Phase 5 DSL compiler checkpoint

The dependency-free host compiler can parse a protocol, resolve physical-time
durations, run the initial proof checks, emit a deterministic host object and
manifest, and execute the result in a cycle-step reference model. Compile the
checked-in sample with:

```sh
python3 -m chimaera examples/phase5/pulse_ack.chi \
  --clock-hz 50000000 \
  --bind 'pulse_ack.request=uio[0]' \
  --bind 'pulse_ack.response=uio[1]'
```

This emits `.chobj`, `.manifest.json`, `.states.dot`, `.wave.txt`, and
`.random_test.py` artifacts. Its Phase 6 high-width contract is also lowered into
the separate contract table and remains replayable through the loaded runtime.

The protocol-only example exercises the accepted 32 × 128-bit chip backend:

```sh
python3 -m chimaera examples/phase5/loader_pulse.chi \
  --clock-hz 50000000 \
  --bind 'loader_pulse.request=uio[0]' \
  --bind 'loader_pulse.response=uio[1]'
```

It additionally emits an 84-byte `.loader.bin`: 21 MSB-first 32-bit frames for
two descriptors, pin modes, CRC-checked commit, and resume. The checked-in RTL
accepts this stream on `ui_in[2]` (active-low CS), `ui_in[3]` (SCLK below
12.5 MHz), and `ui_in[4]` (MOSI), with MISO on `uo_out[0]` while selected.

The Phase 6 fault path preserves the descriptor format and adds separate
seed/mutation/contract frames. Compile a source containing a supported
sampled-variable mutation with `--fault-seed 0xACE1`; the emitted loader stream
includes the non-zero LFSR seed and the four-slot-per-context mutation table.
Sampled-value flips, bounded action delays, NACK/drop, pin holds,
duplicate/late edges, and the supported timing contracts are implemented and
covered by host-model and RTL replay tests.

Run the host-toolchain checks without third-party Python packages:

```sh
python3 -m unittest discover -s phase5_tests -v
```
