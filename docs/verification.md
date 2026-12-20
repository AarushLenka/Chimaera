# Verification guide

The most direct experiment starts at a DSL file and ends at the pins of
[tt_um_chimaera](../src/project.v). Run it twice, first at RTL and then
using the [published design input](../submission/nl/tt_um_chimaera.nl.v).
The netlist SHA-256 is
`f9acfa0a7c8ac63775f6286666d7fcd111a41fe6b7ad3b5dae3d0ba4dd505dbe`.

## From a clean checkout

Use Linux, Git, Python 3.11 with venv, curl, GNU Make, Icarus Verilog,
Verilator and Yosys. The local run used Icarus 12.0, Verilator 5.046,
Yosys 0.63, cocotb 2.0.1 and pytest 8.4.2. The quick pin tests only
need Python, pytest and Icarus. Keep the following commands in one shell.
Use a fresh directory each time. The gate pass is much slower than RTL.

```sh
git clone --single-branch -b submission-8x4 https://github.com/AarushLenka/Chimaera.git
cd Chimaera
git rev-parse HEAD
work=$(mktemp -d)
python3.11 -m venv "$work/env"
. "$work/env/bin/activate"
python3 -m pip install -r test/requirements.txt
python3 scripts/pin-tests.py --out "$work/rtl" --jobs 4
cmp docs/pin-results.json "$work/rtl/results.json"
```

For functional simulation the runner can fetch just three IHP files from
the [pinned source](https://github.com/IHP-GmbH/IHP-Open-PDK/tree/2bbec755dc67ca3db0261c3d6163e15735d66710).
It refuses to replace an existing PDK and verifies all three hashes. That
small installation is only for simulation. If using an existing full
installation, point `PDK_ROOT` at the parent of `ihp-sg13cmos5l` and omit
`--fetch-models`. The [full installer](../scripts/install-cmos5l-pdk.sh)
also requires a fresh root.

```sh
export PDK_ROOT="$work/pdk" PDK=ihp-sg13cmos5l
python3 scripts/pin-tests.py --gates --fetch-models --out "$work/gl" --jobs 3
cmp "$work/rtl/results.json" "$work/gl/results.json"
for f in "$work"/rtl/test_*/pins.out; do
  cmp "$f" "$work/gl/$(basename "$(dirname "$f")")/pins.out"
done
python3 scripts/pin-plots.py "$work/gl" "$work/plots"
diff -ru docs/plots "$work/plots"
```

Run the existing suite separately. This uses the same model preparation
as the new tests. In a fresh checkout the copied Verilog is an ignored
test input. The source under `submission/` stays read-only.

```sh
RUN_COCOTB=1 bash scripts/local-verify.sh
cp submission/nl/tt_um_chimaera.nl.v test/gate_level_netlist.v
make -C test GATES=yes
python3 scripts/check-cocotb.py test/results.xml
```

### How to read a run

Each [pin test](../test/pins/loaded.py) uses a separate [top-level bench](../test/pins/pins_tb.v).
The [serial host](../test/pins/link.py) compiles an image, writes configuration
bits, recomputes the transmitted descriptor CRC with `binascii.crc_hqx`,
and reconstructs MISO. It checks status on commit, resume and a repeated
resume. It checks released enables while loading and host-idle UI `04`
during the protocol window. No hierarchy access, forced state or direct
memory writes are required.

Each `pins.in` line is reset level, UI, peer levels and open-drain mask in
hex. Each `pins.out` line gives UI, bus sampled immediately before the
rising edge, UO, UIO value and UIO enable sampled one simulation nanosecond
after it. To observe a driven high, AND value with enable. The bench resolves
an external pull-up against the device's low drive on open-drain pins.
Push-pull responses are observed separately from the stimulus bus.

The [runner](../scripts/pin-tests.py) requires the expected test identity
in each XML and no failures, errors or skips. The [compact report](pin-results.json)
records bindings, program hashes, seeds, row counts, status reads and decoded
results. Each image's `source` is relative to [compiler/examples/](../compiler/examples/).
Across the eight runs the two implementations produced identical
pin traces over **308,639 clocks** including host traffic. Each assertion is
scoped to its input sequence. Use `--case NAME` to isolate a case.

## Claim-to-test matrix

| Case and source | Stimulus, independent rule and result at RTL and zero delay | Boundary |
| --- | --- | --- |
| `reconfigure` · [pulse](../compiler/examples/basics/loader_pulse.chi) and [I²C](../compiler/examples/basics/i2c_ack.chi) | A 16-bit partial frame sets framing error. Word 1 before 0 sets load error. A bad commit CRC keeps outputs released through attempted resume. Then a valid pulse lasts four clocks. Reload without reset. At 100 and 400 kHz check resolved SDA for the entire ninth high, ACK 42, NACK 43, no active high, release after ACK | Write address only, no sensor data phase |
| `identity` · [SPI](../compiler/examples/replay/spi_flash_rewrite.chi) | Mode 0, MSB first. Sample eight rising edges after 9F to decode EF. Check MISO enable from the first response bit through two clocks after CS rises. 9E stays released. Abort after four command bits, halt/resume and retry | One identity byte. Partial commands need host recovery. An interrupted response can retain drive until halt |
| `uart` · [8N1](../compiler/examples/loaded/uart.chi) | Present 52, then 53 with low stop, then valid 53. TX stays high until 527 clocks after the valid start. Decode centers of 50-clock symbols and check every sample of the A6 reply | Fixed 1 Mbaud, idle-high input, no drift or noise sweep |
| `guard` · [two contexts](../compiler/examples/loaded/guard.chi) | 02, 20, 9F, 07 and a seven-bit abort leave the second bus idle. 03, 02, 03 demonstrate recovery. Decode output clock, select, data and marker enables | One full byte per select or a timed partial abort |
| `sweep` · [same image](../compiler/examples/loaded/guard.chi) | Send 00 through FF. Decode exactly one 03 downstream. All 255 others have no select or clock | Exhaustive across bytes at one spacing only |
| `scan` · [JTAG](../compiler/examples/loaded/scan.chi) | Follow TAP transitions on 43 rises spaced 16 clocks apart. Shift 32 bits LSB first. Decode 1BA00477, 1AA00477, 1BA00475. Match outputs are high, low, high | One synthetic IDCODE-selected peer. Only bits 31:24 are compared on chip |
| `pixel` · [GRB](../compiler/examples/loaded/pixel.chi) | Decode 24 pulse widths, 62 clocks per bit, highs of 32, 16 and 32 clocks by group. Decode FF00FF. Trailing low 15,547 clocks. Reject a 23-clock high | One V5/W waveform, digital timing only |
| `fault` · [probe](../compiler/examples/loaded/fault.chi) | Independent bit-array oracle, 16 flags per seed. Repeated 1234 matches every sample, BEEF changes flags. Short probe trips at sample 173, flag enable drops for one tick, status low nibble 9 | One threshold, one contract and this event history |

### Timing contracts and negative controls

**SPI.** Use six system clocks per half-period, a low idle clock and
120 idle clocks between commands. The downstream CS needs a pull-up
while the guard awaits its first upstream selection. Count from the raw
upstream CS rising sample. The second select is low on [2, 104). The
eight rising samples are 8, 20, 32, 44, 56, 68, 80 and 92. Data is stable
for both halves of each symbol. The guard actively drives CS high again
at 104. The marker drives high for samples 2–4 on complete bytes and
2–3 after the tested abort. The abort is recovered by timeout. Sending
more clocks, overlapping commands or aborting the downstream sequence is
outside the tested contract.

![Admitted and denied transfers aligned at CS rise](plots/guard.svg)

**JTAG.** Raise start for 720 clocks, then lower it for 24. The peer
places TDO according to the expected falling TCK schedule. The decoder
checks the actual edge schedule, TMS transitions, TDI low, 32 shifts and
return to Run-Test/Idle with TCK parked high. A fixed peer schedule is
sufficient because any departure in TCK fails the test.

![IDCODE high-byte match and mismatch](plots/scan.svg)

**Pixel.** Hold start high for 32,000 clocks. The decoder accepts high
intervals of 11–19 or 29–50 clocks and inter-bit lows of 29–50 clocks.
The reset gaps must exceed 14,000 clocks. The [preselected references](challenge.md)
define these windows. Replace clocks 23–31 of the first high with low in
a copy. The decoder raises `illegal high 23`. The diagram illustrates the
same mutation on a green-to-red boundary.

![Observed and deliberately shortened symbols](plots/pixel.svg)

**Fault.** For threshold 127 the top bit of the byte XOR must be zero.
The oracle compares stages 7 and 15 before each rise and advances the
16-stage array twice per completed pulse using taps 15, 13, 12 and 10.
The last three-clock pulse violates a minimum of four. The monitor keeps
its trigger high as the output re-enables on the next clock.

![Failing width on the different-seed trial](plots/fault.svg)

## How much each level proves

| Level | Entry point and recorded outcome | Scope |
| --- | --- | --- |
| Host | [33 tests](../test/host/) via `python3 -m unittest discover -s test/host` | Compiler, object round trip, rejection cases, model, threshold boundaries and generated replays |
| Runtime replay | [Five demo groups](../scripts/replay-demos.py) | Generated RTL replay versus model, including sensor, translation, mutation and classification. Inputs are already synchronized |
| Standalone | [Ten benches](../test/Makefile) plus [smoke](../test/rtl/smoke_phase4.v) | Includes the [top-level pulse](../test/rtl/phase5_loader_top_tb.v), invalid targets, loader, descriptor and 260-cycle runtime comparison |
| Structural and formal | [Local verification](../scripts/local-verify.sh) | Verilator lint, Yosys synthesis and three combinational equivalence checks, detailed below |
| Reset endpoints | [Six cocotb tests](../test/test.py) on RTL and g7b | UART echo and false start, I²C data and rejection, SPI reply and CS abort in fallback mode |
| Loaded pins | [Eight cases](../test/pins/loaded.py) on RTL and g7b | External serial load, peers, negative tests and synchronized model comparison |
| Physical | [Extracted analysis](physical.md) | Selected process, voltage and temperature corners, nominal parasitics and signoff checks |

The SAT checks cover [private descriptor selection](../scripts/check_descriptor_read.py)
for arbitrary rows and decisions, [lookahead branch predicates](../scripts/check_branch_lookahead.py)
for both sample values and four mutations, and [event matching](../scripts/check_event_matcher.py)
for arbitrary pins, masks and all 16 matcher kinds. Structural checks
inspect the synthesized topology. This is block equivalence. No proof
here establishes full-chip sequential equivalence.

The [software model](../compiler/model.py) checks enabled outputs, masked
values and trigger across each application window with a two-edge input
offset. Host variables can be wider than physical registers and the model
does not express every extra branch row. Use bounded programs, reset
counters explicitly and check the waveform against an external peer.
The [IHP model adapter](../scripts/prepare-ihp-functional-model.py) gives
Icarus zero-delay aliases for delayed inputs while retaining the gates
and UDPs. There is no SDF, analog bus model or metastability simulation.

## Package and publication

The route check needs the pinned support tools in the ignored `tt/`
directory. From a fresh checkout without that directory, run the following.

```sh
git init -q tt
git -C tt fetch --depth 1 https://github.com/TinyTapeout/tt-support-tools.git d66cf179e7bc4d296362ab7e2e3b344dc3c4f665
git -C tt checkout --detach FETCH_HEAD
sha256sum submission/gds/tt_um_chimaera.gds
python3 scripts/verify-custom-gds.py --require-ready
python3 scripts/verify-submission-route.py
```

Expect 278 hashed payloads, 280 files including README and manifest.
An owner with the original run can additionally run
`python3 scripts/audit-physical-signoff.py agent-docs/physical/runs/g7b-fanout-antenna`.
The [physical guide](physical.md) explains the dependency.

The [pinned workflow](../.github/workflows/gds.yaml) packages g7b and
runs precheck, fallback gates, readiness and the viewer. The separate
[shuttle workflow](../.github/workflows/shuttle.yaml) uses the
[ttihp27a release](https://github.com/TinyTapeout/tt-gds-action/tree/715292c32fb10dbb8efe8e4378e66828e6977c05)
and its precheck on the same three files. Its precheck requests the
`e73adb4045731ddec21634146d536380057f6a26` PDK build. The original
physical run uses `2bbec755dc67ca3db0261c3d6163e15735d66710`.
Both custom actions name their artifact `tt_submission`, so identify the
run before downloading. [Test CI](../.github/workflows/test.yaml) keeps
the fallback and loaded reports separate. [Docs CI](../.github/workflows/docs.yaml)
renders the [datasheet](info.md). See the [owner checklist](demo.md)
for the exact revision check.
