# Programming Chimaera

A program is one or two reaction contexts sharing at most 32 rows. Bind
roles to UIO pins at compile time. The compiler produces a host object,
a manifest and, for the hardware subset, a binary loader stream. The host
can leave the configuration link idle once the contexts are running.

## First load

From the project root, use a fresh output directory. Only the standard
library is required to compile. The [test environment](verification.md)
adds a simulator and protocol peers.

```sh
out=$(mktemp -d)
python3 -m compiler compiler/examples/basics/loader_pulse.chi \
  --clock-hz 50000000 \
  --bind 'loader_pulse.request=uio[0]' \
  --bind 'loader_pulse.response=uio[1]' \
  --output "$out/pulse"
cat "$out/pulse.manifest.json"
python3 - "$out/pulse.loader.bin" <<'PY'
import binascii, pathlib, struct, sys
blob = pathlib.Path(sys.argv[1]).read_bytes()
frames = [word for word, in struct.iter_unpack(">I", blob)]
data = b"".join((word & 65535).to_bytes(2, "big") for word in frames if word >> 28 == 1)
assert len(frames) == 21 and frames[0] == 0
assert binascii.crc_hqx(data, 0xffff) == 0xca08
assert frames[-2:] == [0xe040ca08, 0x30000001]
print(" ".join(f"{word:08x}" for word in frames))
PY
python3 scripts/pin-tests.py --case reconfigure
```

Check `chip_loadable` and `loader_stream_available` on **this** compilation.
Some constructs stop at a host object. Use fresh prefixes to avoid reusing
an older loader file. The `.chobj`, state graph, waveform notes and randomized
test are development artifacts. Only `.loader.bin` goes on the wire. Its
SHA-256 is listed per binding and seed in [pin-results.json](pin-results.json).
The host object's CRC32 and the descriptor CRC16 cover different data.

The first program counts requests, drives the response high on a rising edge
and low on a fall or a four-clock timeout. In the bench the input first goes
high at sample 6 and stays high through 17. Output is high at samples 8–11.
The next program uses open-drain UIO 4 to acknowledge the write address 0x42.
No reset separates the two loads.

## Connect the host

Use `clk` at 50 MHz and `ena` high. Hold `rst_n` low for eight rising edges
with CS high, SCLK low and peer drivers isolated. Wait six clocks after
release. Before BEGIN the bootstrap UART can drive UIO 1, and port B is
selected by UI 1:0. Use pull-ups where released lines must idle high.
Keep peer outputs isolated until their roles agree with the running image.
The [pinout](../agent-docs/PIN_MAP.md) and [wrapper](../src/project.v)
describe both ownership modes.

| Pin | Function |
| --- | --- |
| UI 2 | Active-low host CS, independent of any application CS |
| UI 3, UI 4 | Host SCLK and MOSI. Leave UI 7:5 low |
| UO 0 | MISO while the synchronized host select is active, legacy receive bit 0 otherwise |
| UO 6:1 | Legacy receive bits, including during loaded operation |
| UO 7 | Legacy bit 7 before BEGIN, sticky contract trigger on the loaded path |
| UIO 7:0 | Role bindings below, output enables active high |

Use one 32-bit word per CS interval, MSB first. SCLK idles low. Present
MOSI before each rising edge and change it on falling edges. Sample MISO on
rises. The device shifts transmit data on synchronized falls. Allow time
for synchronization. Start with 1 MHz and five or more system clocks between
select and clock boundaries. Stay strictly below `clk/4`. In the synchronous
digital test, SCLK has two clocks high and three low (10 MHz). The bench
uses four setup clocks before bits, another low clock for MOSI, then five
clocks of deselection. This phase-aligned simulation provides no board-level
setup or hold guarantee.

The [sampler](../src/chimaera_config_spi.v) captures status on synchronized
CS assertion. Each returned word describes the state **before** its command.
A short final word raises a framing error visible in the next snapshot.
A complete word strobes at bit 32, so trailing bits cannot undo it.

## Wire format

Each field below is unsigned. Clear all unused bits.

| Bits | Field |
| --- | --- |
| 31:28 | Opcode |
| 27 | Context 0 or 1 |
| 26:22 | Row address, auxiliary slot, or row count minus one |
| 21:19 | Word index |
| 18:16 | Reserved zero |
| 15:0 | Payload |

| Hex opcode | Effect and order |
| --- | --- |
| 0 BEGIN | Halt, invalidate, release pins, clear tables and load error, restart count and CRC |
| 1 WRITE_DESCRIPTOR | Increasing rows from zero, eight words each. Word 0 carries descriptor bits 15:0. Within every word send the high byte first |
| 2 SET_CONTEXT | Payload bit 5 enables, bits 4:0 give the entry row. Context 0 must be enabled |
| 5 SET_FAULT_SEED | Optional nonzero 16-bit seed, default 1 |
| 6 WRITE_MUTATION, 7 WRITE_CONTRACT | Per context, slots 0–3 in each table. Word 0 carries the **upper** half of the 32-bit record, word 1 the lower half |
| 4 SET_PIN_MODES | Payload 7:0 is the open-drain mask. A one forces the output value low whenever enabled |
| E COMMIT | Address is total rows minus one. Payload is CRC16. A good load is valid and still halted |
| 3 CONTROL | Payload 1 resumes a valid image. Payload 0 halts and releases. A halt followed by resume restarts at the entries |

CRC is MSB-first polynomial `0x1021`, initial `0xFFFF`, no final XOR.
Only WRITE_DESCRIPTOR payload bytes enter the CRC. It excludes metadata,
pin modes, seed and auxiliary tables. The [loader](../src/chimaera_program_loader.v)
also checks word order, row completion, count, enabled entries and highest
successor. Keep the host trusted. No check authenticates arbitrary frames
or reproduces every compiler ownership check in hardware.

| Returned bits | Meaning |
| --- | --- |
| 31, 30 | Program valid, halted |
| 29, 28 | Load error, framing error |
| 27:22, 21:6 | Completed row count, running CRC16 |
| 5:4 | Enabled contexts, bit 4 for context 0 |
| 3, 2:0 | Trigger OR any upper count bit, then the low three bits of the saturating violation counter |

For the pulse image expect `0x40800000 | (0xCA08 << 6) | 0x10` during
COMMIT. During RESUME expect the same value with bit 31 set. The
[pin driver](../test/pins/link.py) repeats RESUME once to check bit 30
cleared. There is no read-only opcode. Sending zero begins a new load.
On a bad CRC or invalid order, quiesce peers and start again at BEGIN.
Capture trigger information before reset. The monitor uses chip reset,
so reloading does not clear an earlier sticky violation. Reset restores
the bootstrap endpoints.

## Build another image

The [guard](../compiler/examples/loaded/guard.chi) shares its incoming CS between
two readers. Each output has exactly one owner. The independent marker
on UIO 3 can be observed with a pull-down when released.

```sh
out=$(mktemp -d)
python3 -m compiler compiler/examples/loaded/guard.chi --clock-hz 50000000 \
  --bind 'guard.cs=uio[7]' --bind 'guard.sclk=uio[4]' \
  --bind 'guard.mosi=uio[5]' --bind 'guard.clock=uio[0]' \
  --bind 'guard.data=uio[1]' --bind 'guard.select=uio[2]' \
  --bind 'observer.cs=uio[7]' --bind 'observer.mark=uio[3]' \
  --output "$out/guard"
python3 -m compiler compiler/examples/loaded/fault.chi --clock-hz 50000000 \
  --bind 'fault.probe=uio[0]' --bind 'fault.flag=uio[1]' \
  --fault-seed 0x1234 --fault-threshold 127 --output "$out/fault"
sha256sum "$out"/*.loader.bin
```

| Loaded image | UIO inputs | UIO outputs | Rows / frames / CRC16 |
| --- | --- | --- | --- |
| Pulse | 0 request | 1 response | 2 / 21 / CA08 |
| I²C | 5 SCL, 4 SDA | 4 open drain | 6 / 55 / E435 |
| Guard | 7 CS, 4 clock, 5 data | 0 clock, 1 data, 2 select, 3 mark | 16 / 134 / 26A1 |
| Identity | 7 CS, 4 clock, 5 data | 6 MISO | 14 / 117 / 0D5D |
| UART | 0 RX | 1 TX | 19 / 157 / D10F |
| Scan | 0 start, 1 TDO | 2 TCK, 3 TMS, 4 TDI, 5 match | 32 / 261 / 3C1A |
| Pixel | 0 start | 1 data | 16 / 133 / 1141 |
| Fault | 0 probe | 1 flag | 3 / 34 / 9388 |

All numbers use the bindings and seeds in the [results](pin-results.json).
Follow the [stimulus contracts](verification.md) before driving a peer.
In particular, hold start high through the entire scan or pixel and observe
the documented idle gap for SPI.

## Write a state

Declare roles first. A state can match a rise, fall, level, or an edge
qualified by a level. Use `within N cycles else -> state` for a timeout.
When both triggers coincide the event wins. Pin actions in a timed state
apply on firing, including timeout. Provide defaults for branches. Sampling
shifts left, so the first bit of an eight-bit sample ends up in bit 7.
An LSB-first input may require a bit-reversed comparison. One context has
one eight-bit shift register and one four-bit counter. Variable names do
not allocate more registers. Reset them deliberately between frames.

Check the **packed** row count. A chain of predicates can need additional
level-test rows and clocks. Keep events apart through the worst reload
collision and account for these extra rows. The manifest's scheduling
check is conditional. The [competition report](report.md) walks through
a real one-clock collision. Read the [parser](../compiler/parser.py),
[static checks](../compiler/compiler.py) and [packer](../compiler/backend.py)
for the accepted subset.

| Descriptor bits | Fields, low to high |
| --- | --- |
| 0–34 | Kind 0–2, event mask 3–10, value 11–18, qualifier mask 19–26, value 27–34 |
| 35–58 | 16-bit timeout, 8-bit sample mask |
| 59–90 | Four bytes for value mask, value, enable mask, enable value |
| 91–105 | Three five-bit successors for true, false and timeout |
| 106–119 | Count compare enable, four-bit count, shift compare enable, eight-bit literal |
| 120–127 | Count increment/reset, shift reset/load, two serial-mode bits, two unused bits |

Event codes 0 through 5 are none, rise, fall, level, rise with level and
fall with level. The serial field selects hold (0), sample left (1), or
the hardware's shift-right mode (2). Auxiliary mutation and contract
records live outside these rows. The optional threshold applies to flip
and delay predicates, inclusively from 0 to 255. Zero admits a draw of
zero. Omitting the option keeps the old always-admit threshold of 255.
