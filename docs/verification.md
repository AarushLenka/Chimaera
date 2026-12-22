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
For the exact published experiments, insert
`git switch --detach 62c9b2f105563785811ab80da77e68c8e35d438e`
after changing directories. Otherwise these commands test the branch tip.
Use a fresh directory each time. The gate pass is much slower than RTL.

```sh
git clone --single-branch -b submission-8x4 https://github.com/AarushLenka/Chimaera.git
cd Chimaera
git rev-parse HEAD
work=$(mktemp -d)
python3.11 -m venv "$work/env"
. "$work/env/bin/activate"
python3 -m pip install -r test/requirements.txt
python3 scripts/generated-replays.py
python3 scripts/pin-tests.py --out "$work/rtl" --jobs 4
python3 scripts/check-pins.py "$work/rtl"
cmp docs/pin-results.json "$work/rtl/results.json"
python3 scripts/pin-tests.py --rtl-sweeps --out "$work/sweeps" --jobs 3
python3 scripts/check-pins.py "$work/sweeps" --rtl-sweeps
cmp docs/sweep-results.json "$work/sweeps/results.json"
python3 scripts/host-spi.py > "$work/rtl/host.log"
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
python3 scripts/check-pins.py "$work/rtl" "$work/gl"
python3 scripts/host-spi.py --gates > "$work/gl/host.log"
cmp "$work/rtl/host.log" "$work/gl/host.log"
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

Each [pin test](../test/pins/) uses a separate [top-level bench](../test/pins/pins_tb.v).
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

For an offline check, download the [v2 capture kit](https://github.com/AarushLenka/Chimaera/releases/download/g7b-lab-v2/Chimaera-lab.zip).
Extract it and run `python3 -B verify.py` inside `Chimaera-lab`. Python
3.11 suffices. This checks the recorded files and rebuilds the plots and
viewer. It runs no simulations. Compare the ZIP digest against
[SHA256SUMS](https://github.com/AarushLenka/Chimaera/releases/download/g7b-lab-v2/SHA256SUMS)
before extraction.

The [runner](../scripts/pin-tests.py) requires the expected test identity
in each XML and no failures, errors or skips. The [compact report](pin-results.json)
records bindings, program hashes, seeds, row counts, status reads and decoded
results. Each image's `source` is relative to [compiler/examples/](../compiler/examples/).
The [raw hash inventory](pin-hashes.json) covers **both** files.
[check-pins.py](../scripts/check-pins.py) checks membership, size in clocks,
hashes, decoded results and direct byte equality between levels. Keep
the fresh raw files and JUnit XML in `$work`. Use `--case NAME` to
isolate a case or `--group serial` for one CI group.

| Paired group | Cases | Aligned clocks including configuration |
| --- | ---: | ---: |
| loaded | 8 | 322,159 |
| controls | 7 | 192,731 |
| serial | 3 | 267,255 |
| lab | 2 | 264,493 |
| **Total** | **20** | **1,046,638** |

The [older eight-case run](https://github.com/AarushLenka/Chimaera/tree/e101c5730101d531f33d7cc597575fc13d7b3039)
had 308,639 clocks. Two extra UART rows added 16 serial frames
(2,704 clocks). Eight SPI identity rows added 64 (10,816 clocks).
The other six cases retained their raw traces. The
[original lab](https://github.com/AarushLenka/Chimaera/releases/tag/g7b-lab-v1)
based on `6f17d9f9053f28504d945f3d437dd1906c0ea7a9` already included the
older eight in its 573,132 clocks. Only its two additional cases count here.

## Follow one byte

[bridge.py](../test/pins/bridge.py) shuffles all 256 bytes with seed 777.
The observer reconstructs each incoming byte from MOSI at selected rises,
reads UART at bit centers and also checks the complete TX vector, idle
levels, enables, trigger and quiescent host. Inverting one data center in
a copy must fail. CS and clock form the input framing. Only that stimulus
and the pin observations enter the decoder.

![First two bytes at identical UART offsets](plots/bridge.svg)

The continuous RTL stream runs for 201,267 clocks. The loader stream has
117 words. The test sends one more RESUME to check status. The prefix
is 14 reset/settling clocks, 118 transactions of 169 clocks each and 12
idle clocks. Each of four gate
simulations loads the same image once and takes a contiguous 64-byte
batch. Each uses the same 19,968-clock prefix including reset, serial
traffic, repeated status check and idle. All four prefix outputs must
agree. Concatenate the first prefix and the four bodies before comparison.
The three extra prefixes remain in `test_bridge/batch*/` and are excluded
from the aligned total. No host frames occur between application bytes.
Use one complete byte per CS with 5 to 12 clocks per half-period and a
525 to 584-clock gap. The negative trials show why.

| Case | Observation at both levels | Boundary |
| --- | --- | --- |
| `bridge` | C7 04 74 98 83 21 3A BA … become the same UART bytes. Start at CS rise +2, 50 clocks per symbol, 8N1 | One register, no queue |
| `overlap` | Seven bits 0000001 then 80 produce 03 despite 550 idle clocks. A6 sent during a 53 reply is lost. A later 42 works | Restart on incomplete input. Wait for the whole reply |
| `intervene` | 22 bytes at six clocks per half and 550 idle. Mark all 16 A5 inputs, change 13 to 25, leave three intact. All six other bytes unchanged | Threshold 127, seed 1234, this firing history |
| `keyboard` | [PS/2](../compiler/examples/loaded/keyboard.chi) inhibits two requests while clock or data is low. Two idle requests produce 1C with odd parity. 1,750 clocks per half, open drain. Reject inverted parity and a 1,499-clock low | Device-to-host only. No host commands or mid-frame inhibition test |
| `jitter` | [Four seeded batches](../test/pins/lab.py) contain 128 allowed, 256 denied, 128 partial frames. 106 distinct complete bytes, 49 interior width pairs, nine transition classes. Reject one corrupted data cell | 4 to 10 clocks per phase, 32 to 100 clocks idle after partial, 112 to 148 after full. Finite sample |

![Independent mark and altered output](plots/intervene.svg)

![Two independent open-drain signals form one PS/2 frame](plots/keyboard.svg)

![Regenerated output with variable SPI input widths](plots/jitter.svg)

## Claim-to-test matrix

| Case and source | Stimulus, independent rule and result at RTL and zero delay | Boundary |
| --- | --- | --- |
| `reconfigure` · [pulse](../compiler/examples/basics/loader_pulse.chi) and [I²C](../compiler/examples/basics/i2c_ack.chi) | A 16-bit partial frame sets framing error. Word 1 before 0 sets load error. A bad commit CRC keeps outputs released through attempted resume. Then a valid pulse lasts four clocks. Reload without reset. At 100 and 400 kHz check resolved SDA for the entire ninth high, ACK 42, NACK 43, no active high, release after ACK | Write address only, no sensor data phase |
| `identity` · [SPI](../compiler/examples/replay/spi_flash_rewrite.chi) | 9F → EF, 9E released, four-bit abort and explicit restart. Check every bit interval. MISO starts three samples after command bit eight falls and releases at CS rise +2 on a normal transfer | Dedicated MISO. Use six clocks per half, at least 40 idle |
| `uart` · [8N1](../compiler/examples/loaded/uart.chi) | Present 52, then 53 with low stop, then valid 53. TX stays high until 527 clocks after the valid start. Decode centers of 50-clock symbols and check every sample of the A6 reply | Fixed response at 1 Mbaud. See start controls below |
| `guard` · [two contexts](../compiler/examples/loaded/guard.chi) | 02, 20, 9F, 07 and a seven-bit abort leave the second bus idle. 03, 02, 03 demonstrate recovery. Decode output clock, select, data and marker enables | One full byte per select or a timed partial abort |
| `sweep` · [same image](../compiler/examples/loaded/guard.chi) | Send 00 through FF. Decode exactly one 03 downstream. All 255 others have no select or clock | Exhaustive across bytes at one spacing only |
| `scan` · [JTAG](../compiler/examples/loaded/scan.chi) | Follow TAP transitions on 43 rises spaced 16 clocks apart. Shift 32 bits LSB first. Decode 1BA00477, 1AA00477, 1BA00475. Match outputs are high, low, high | One synthetic IDCODE-selected peer. Only bits 31:24 are compared on chip |
| `pixel` · [GRB](../compiler/examples/loaded/pixel.chi) | Decode 24 pulse widths, 62 clocks per bit, highs of 32, 16 and 32 clocks by group. Decode FF00FF. Trailing low 15,547 clocks. Reject a 23-clock high | One V5/W waveform, digital timing only |
| `fault` · [probe](../compiler/examples/loaded/fault.chi) | Independent bit-array oracle, 16 flags per seed. Repeated 1234 matches every sample, BEEF changes flags. Short probe trips at sample 173, flag enable drops for one tick, status low nibble 9 | One threshold, one contract and this event history |

### Controls and exhaustive RTL sweeps

These seven [regressions](../test/pins/firmware.py) and
[packed timing tests](../test/pins/loaded.py) run at **both** levels.

| Case | Stimulus and result |
| --- | --- |
| `sensor` | [One write](../compiler/examples/replay/i2c_sensor.chi) at 400 and 100 kHz. Resolve both lines with pull-ups. 86 and 85 get no ACK. 84 5A gets two, SDA releases at falling edge +4 and +2. Require actual SCL high periods, no active high and free STOP |
| `stuck` | Reintroduce the old SCL hold without release, seed ACE1. Eighth high lasts 3 of 60 requested samples. ACK sees 0 of 60. Clock still low after 500 released ticks. The normal image retains delay alone |
| `start` | Accept low starts 26, 49 and 50. Reject 1, 24 and 25 with data fixed at +50. Of intact 53 requests at 45 to 55 clocks per bit, 48 to 52 reply. Reject low stop and recover |
| `aborts` | 33 command and reply truncation points including full selection and both phases. Maximum observed MISO release +30 clocks, all 33 retries good. The old response held OE through a 500-clock observation |
| `gaps` | 03 FF under one select emits 03. A partial 0000001 followed by 80 after 5 clocks emits 03. After 31, 32 and 33 it stays blocked. Two complete 03 commands pass at 111, 112 and 113 idle clocks |
| `spacing` | [Two predicates](../compiler/examples/basics/chain.chi) miss the next fall at gap 1, respond at samples 10 and 11 for gaps 2 and 3. With contention, runtime replay catches gap 3 under a conservative bound of 4 |
| `width` | [Strict threshold](../compiler/examples/basics/width.chi) trips at width 4 and 5, passes 3. Check release samples 16, 21, 31. The standalone scoreboard also tests saturation and consecutive pulses |

The four [RTL-only sweeps](sweep-results.json) add **1,637,749 clocks**.
`address_all` acknowledges only 84 of all address/direction bytes.
`sensor_all` sends 256 data bytes to 42 for 512 ACKs and 256 free STOPs.
Data 84 also matches the delay comparison. There is no readback or
clock stretching claim. `identity_all` finds one EF reply in 256 commands.
`uart_all` tests all clean bytes (only 53 replies), low widths 1 to 50
(26 to 50 reply), intact bit periods 45 to 55, bad stop and recovery.
These tests cover the stated patterns, without a general noise guarantee.

### Sample MISO at the external edge

[host-spi.py](../scripts/host-spi.py) uses a separate [interactive master](../test/pins/external_host.v).
It installs the pulse at 1 MHz and reloads at 80/80 ns. For each pair it
reads halted status at 20 CS offsets from 0.5 to 19.5 ns relative to a
system falling edge, with 120 ns setup and hold margins. The external
rises see `C0B28210` or stale `E0594108`. The aligned pin suite separately
checks external and post-system-edge samples. The low phase must accommodate
the synchronized fall. These counts are deterministic, with no field
probability or pad timing interpretation.

| High / low (ns) | Correct at RTL and gates | Use |
| --- | ---: | --- |
| 40 / 60 | 20/20 | Aligned suite duty cycle |
| 50 / 50 | 10/20 | Marginal |
| 60 / 40 | 0/20 | Stale |
| 60 / 60 | 20/20 | Characterization |
| 80 / 80 | 20/20 | Conservative lower limit |
| 500 / 500 | 20/20 | Default |

The external master truncates a word, violates ordering, corrupts the first
commit, repeats a successful COMMIT, checks bootstrap takeover and
restarts from BEGIN under isolation. Follow the [host sequence](programming.md).

### Timing contracts and negative controls

**SPI.** Use six system clocks per half-period, a low idle clock and
120 idle clocks between commands. The downstream CS needs a pull-up
while the guard awaits its first upstream selection. Count from the raw
upstream CS rising sample. The second select is low on [2, 104). The
eight rising samples are 8, 20, 32, 44, 56, 68, 80 and 92. Data is stable
for both halves of each symbol. The guard actively drives CS high again
at 104. The marker drives high for samples 2 to 4 on complete bytes and
2 to 3 after the tested abort. The abort is recovered by timeout. Sending
more clocks, overlapping commands or aborting the downstream sequence is
outside the supported contract. Keep at least **32 clocks** idle
after a partial and **112** after a full selection. A pass just below
those limits for one input pair does not establish a smaller general gap.

![Admitted and denied transfers aligned at CS rise](plots/guard.svg)

**JTAG.** Raise start for 720 clocks, then lower it for 24. The peer
places TDO according to the expected falling TCK schedule. The decoder
checks the actual edge schedule, TMS transitions, TDI low, 32 shifts and
return to Run-Test/Idle with TCK parked high. A fixed peer schedule is
sufficient because any departure in TCK fails the test.

![IDCODE high-byte match and mismatch](plots/scan.svg)

**Pixel.** Hold start high for 32,000 clocks. The decoder accepts high
intervals of 11 to 19 or 29 to 50 clocks and inter-bit lows of 29 to 50 clocks.
The reset gaps must exceed 14,000 clocks. The [preselected references](challenge.md)
define these windows. Replace clocks 23 to 31 of the first high with low in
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
| Host | [49 tests](../test/host/) via `python3 -m unittest discover -s test/host` | Compiler, object round trip, rejection cases, model, threshold boundaries and generated replays |
| Runtime replay | [Five demo groups](../scripts/replay-demos.py) | Generated RTL replay versus model, including sensor, translation, mutation and classification. Inputs are already synchronized |
| Standalone | [Eleven benches](../test/Makefile) plus [smoke](../test/rtl/smoke_phase4.v) | Includes the [top-level pulse](../test/rtl/phase5_loader_top_tb.v), invalid targets, loader, descriptor and 260-cycle runtime comparison |
| Structural and formal | [Local verification](../scripts/local-verify.sh) | Verilator lint, Yosys synthesis and three combinational equivalence checks, detailed below |
| Reset endpoints | [Six cocotb tests](../test/test.py) on RTL and g7b | UART echo and false start, I²C data and rejection, SPI reply and CS abort in fallback mode |
| Loaded pins | [Twenty cases](../test/pins/) on RTL and g7b | External serial load, peers, negative tests and synchronized model comparison |
| Physical | [Extracted analysis](physical.md) | Selected process, voltage and temperature corners, nominal parasitics and signoff checks |

The address-only runtime replay keeps the four-clock minimum SCL high
contract enabled. A one-clock high masks the first ACK action. At the
four-clock boundary the ACK stays enabled through the whole ninth high.
These inputs arrive at the synchronized runtime. The pin tests separately
resolve both wires with feedback.

The SAT checks cover [private descriptor selection](../scripts/check_descriptor_read.py)
for arbitrary rows and decisions, [lookahead branch predicates](../scripts/check_branch_lookahead.py)
for both sample values and four mutations, and [event matching](../scripts/check_event_matcher.py)
for arbitrary pins, masks and all 16 matcher kinds. Structural checks
inspect the synthesized topology. This is block equivalence. No proof
here establishes full-chip sequential equivalence.

The [software model](../compiler/model.py) checks enabled outputs, masked
values and trigger across each application window with a two-edge input
offset. The packed model follows actual rows, modulo-16 count,
8-bit shifts, delayed reload and shared random state. The separate source
model makes atomic branch decisions. The [generated suite](../scripts/generated-replays.py)
uses the public hardware CLI for 30 combinations across 22 sources.
Each drives 256 randomized synchronized samples. A separate test pins
guard seed 3171346073 and its former cycle-10 failure even if a CRC
changes. Out-of-frame samples test implementation parity. Legal peer
transactions and deliberate corruptions check protocol semantics.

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
python3 scripts/check_snapshot.py --receipt "$work/g7b.json"
python3 scripts/verify-custom-gds.py --require-ready
python3 scripts/verify-submission-route.py
```

Expect 278 hashed payloads, 280 files including README and manifest.
An owner with the original run can additionally run
`python3 scripts/audit-physical-signoff.py agent-docs/physical/runs/g7b-fanout-antenna`.
The [physical guide](physical.md) explains the dependency.

The [pinned workflow](../.github/workflows/gds.yaml) packages g7b and
runs precheck, fallback gates, readiness and the viewer. Both publication
routes verify the [live snapshot](../scripts/check_snapshot.py) and
write a `g7b-provenance` artifact for that checkout. The separate
[shuttle workflow](../.github/workflows/shuttle.yaml) uses the
[ttihp27a release](https://github.com/TinyTapeout/tt-gds-action/tree/715292c32fb10dbb8efe8e4378e66828e6977c05)
and its precheck on the same three files. Its precheck requests the
`e73adb4045731ddec21634146d536380057f6a26` PDK build. The original
physical run uses `2bbec755dc67ca3db0261c3d6163e15735d66710`.
Both custom actions name their artifact `tt_submission`, so identify the
run before downloading. [Test CI](../.github/workflows/test.yaml) requires the six named
bootstrap tests on RTL and the packaged netlist in addition to the
paired loaded-program checks. [Docs CI](../.github/workflows/docs.yaml)
renders the [datasheet](info.md). To inspect a local PDF in a disposable
clone, use the pinned `tt/` checkout above with Typst 0.13.1 on PATH.
Keep its Python dependencies separate from the simulation environment.

```sh
python3.11 -m venv "$work/docs"
"$work/docs/bin/python" -m pip install -r tt/requirements.txt
"$work/docs/bin/python" tt/tt_tool.py --ihp --check-docs --create-pdf
pdfinfo datasheet.pdf
```

The preview uses the template's default project number. It does not assign
a shuttle slot. See the [receipt check below](#verify-a-hosted-revision)
for the exact revision check. At [62c9b2f](https://github.com/AarushLenka/Chimaera/releases/tag/g7b-lab-v2)
the [shuttle](https://github.com/AarushLenka/Chimaera/actions/runs/50622784313)
passed all ten checks. The two legacy prechecks timed out during KLayout.
The [physical guide](physical.md#hosted-precheck) explains the two routes.

## Verify a hosted revision

Run from a clean checkout of the published commit after setting up
`tt/` above. Use Bash and an authenticated GitHub CLI while artifacts
are retained. Select the branch run for that commit. In particular,
the v2 tag has its own tests and legacy GDS run, but only the branch
runs the shuttle workflow.

```sh
set -euo pipefail
repo=AarushLenka/Chimaera
sha=$(git rev-parse HEAD)
receipts=$(mktemp -d)
python3 scripts/check_snapshot.py --receipt "$receipts/g7b.json"
gh run list -R "$repo" --commit "$sha" --event push --json headSha,name,conclusion,url
id=$(gh run list -R "$repo" --branch submission-8x4 --commit "$sha" \
  --event push --workflow shuttle.yaml --limit 1 --json databaseId --jq '.[0].databaseId')
test "$(gh run view -R "$repo" "$id" --json headSha --jq .headSha)" = "$sha"
gh run view -R "$repo" "$id" --exit-status
for name in tt_submission precheck_reports g7b-provenance; do
  gh run download -R "$repo" "$id" -n "$name" -D "$receipts/$name"
done
cmp "$receipts/g7b.json" "$receipts/g7b-provenance/g7b.json"
for name in info.yaml LICENSE docs/info.md; do
  cmp "$name" "$receipts/tt_submission/$name"
done
python3 scripts/check_precheck.py shuttle "$receipts/precheck_reports"
python3 scripts/verify-submission-route.py \
  --workflow-url "https://github.com/$repo/actions/runs/$id" \
  --submission-dir "$receipts/tt_submission/tt_submission" --expected-commit "$sha"
```

Review each legacy run separately. Check the same source receipt,
metadata and three views using its own run URL. Only count a legacy
precheck if `python3 scripts/check_precheck.py gds REPORT_DIRECTORY`
finds all nine checks passing in both reports. A missing report leaves
that run unresolved. For expired uploads use the [release record](physical.md#hosted-precheck)
to identify the historical digests. A fresh comparison requires the files.
