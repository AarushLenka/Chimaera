# Programming Chimaera

A program is one or two reaction contexts sharing at most 32 rows. Bind
roles to UIO pins at compile time. The compiler produces a host object,
a manifest and, for the hardware subset, a binary loader stream. The host
can leave the configuration link idle once the contexts are running.

## Send the byte that just arrived

The [bridge](../compiler/examples/loaded/bridge.chi) samples eight MOSI
bits into `payload`, most significant first. Rising CS starts the UART
frame. Every 50 clocks, `shift_out payload to tx` emits the low bit and
shifts right, filling with zero. The source repeats this action eight
times, then drives the stop bit high. Build both the ordinary converter
and its [two-context variant](../compiler/examples/loaded/intervene.chi).

```sh
out=$(mktemp -d)
set -- --hardware --clock-hz 50000000 --bind 'bridge.cs=uio[7]' \
  --bind 'bridge.sclk=uio[4]' --bind 'bridge.mosi=uio[5]' --bind 'bridge.tx=uio[1]'
python3 -m compiler compiler/examples/loaded/bridge.chi "$@" --output "$out/bridge"
python3 -m compiler compiler/examples/loaded/intervene.chi "$@" \
  --bind 'witness.cs=uio[7]' --bind 'witness.sclk=uio[4]' \
  --bind 'witness.mosi=uio[5]' --bind 'witness.mark=uio[3]' \
  --fault-seed 0x1234 --fault-threshold 127 --output "$out/inject"
sha256sum "$out"/*.loader.bin
```

The bridge uses 14 rows. Its 117 frames are BEGIN, 112 descriptor
writes, context 0, pin modes, COMMIT and RESUME. The [pin bench](../test/pins/link.py)
repeats RESUME to read running status, so the capture has **118**
frames. The [installer](../compiler/loader.py) also inserts a HALT
before the first RESUME to verify COMMIT while isolated.

The first loader hashes to
`477da613f8ac74428a80a1c3fae9453367a2066586bf132fb4d4ad35affb8551`.
Use one complete mode-0 byte per select, starting with CS high and
SCLK low. The [pin test](../test/pins/bridge.py) leaves one extra low
half-period at each end of the selection. Use 5 to 12 clocks per half and
525 to 584 clocks deselected as tested. The UART frame starts at raw
deselection +2 and occupies 500 clocks at 50 MHz. There is no queue.
If CS rises before bit eight, waiting longer cannot clear the partial
byte. Isolate the peer, restore idle levels and reinstall from BEGIN
using the [recovery procedure](#recover-an-uncertain-load).

## First load

From the project root, use a fresh output directory. Only the standard
library is required to compile. The [test environment](verification.md)
adds a simulator and protocol peers.

```sh
out=$(mktemp -d)
python3 -m compiler compiler/examples/basics/loader_pulse.chi \
  --hardware --clock-hz 50000000 \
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

Require a zero exit from `--hardware`. Once it has parsed the command line and checked the destination, the
CLI removes previous outputs before compiling and publishes the loader
last. A usage error such as a missing required option can occur earlier. Keep one prefix per build,
especially with concurrent writers. Without the flag a host-only build
can succeed with `chip_loadable` and `loader_stream_available` false and
a `lowering_error`. The host object carries a CRC32 of the IR. The
hardware accepts only the loader words. Compare the loader SHA-256 with
the [binding and seed record](pin-results.json).

The first program counts requests, drives the response high on a rising edge
and low on a fall or a four-clock timeout. In the bench the input first goes
high at sample 6 and stays high through 17. Output is high at samples 8 through 11.
The next program uses open-drain UIO 4 to acknowledge the write address 0x42.
No reset separates the two loads.

## Connect the host

**Isolate peer drivers before applying power, reset, selection changes
or reconfiguration.** Use an independent switch or equivalent means.
Select the project with `ena` high, `clk` at 50 MHz, host CS high and
SCLK low. Hold `rst_n` low for eight rising edges, release and wait six
more. Before BEGIN the bootstrap UART can drive UIO 1 and UI 1:0 selects
port B. Use pull-ups on released lines that must idle high. Supply safe
idle levels to inputs during loading and verification. Reload after power
loss or reset. The [pinout](../agent-docs/PIN_MAP.md) and [wrapper](../src/project.v)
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
for synchronization. Use **1 MHz** by default (500 ns high, 500 ns low).
Our conservative host convention at 50 MHz requires both phases at least
80 ns, CS setup before the first low phase at least 120 ns, CS hold after
the last fall at least 120 ns and at least 120 ns deselected between words.
The legacy `clk/4` ceiling alone gives insufficient low-time margin. The
aligned 10 MHz regression uses 40 ns high and 60 ns low. With the same
period and 40 ns low the master samples an old bit before the synchronized
fall advances MISO. See the [phase grid](verification.md) for digital tests.
Allow additional margin for actual pads and interconnect.

The [sampler](../src/chimaera_config_spi.v) captures status on synchronized
CS assertion. Each returned word describes the state **before** its command.
A short final word raises a framing error visible in the next snapshot.
CS assertion captures that flag and clears it for the new word.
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
| 0 BEGIN | Halt, invalidate, release UIO, clear auxiliary records, entries, modes and load error, reset seed, count and CRC. Old descriptor bits remain until overwritten |
| 1 WRITE_DESCRIPTOR | Increasing rows from zero, eight words each. Word 0 carries descriptor bits 15:0. Within every word send the high byte first |
| 2 SET_CONTEXT | Payload bit 5 enables, bits 4:0 give the entry row. Context 0 must be enabled |
| 5 SET_FAULT_SEED | Optional nonzero 16-bit seed, default 1 |
| 6 WRITE_MUTATION, 7 WRITE_CONTRACT | Per context, slots 0 through 3 in each table. Word 0 carries the **upper** half of the 32-bit record, word 1 the lower half |
| 4 SET_PIN_MODES | Payload 7:0 is the open-drain mask. A one forces the output value low whenever enabled |
| E COMMIT | Address is total rows minus one. Payload is CRC16. A good load is valid and still halted |
| 3 CONTROL | Payload 1 resumes a valid image. Payload 0 releases the loaded runtime. Halt then resume restarts at the entries. Bootstrap is outside this control |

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

### Recover an uncertain load

There is no read-only command. Zero is BEGIN. The [trusted installer](../compiler/loader.py)
takes a compiler image and a transport. `port.isolate(True)` must disconnect
the peers independently of the chip. `port.transfer(word)` must clock one
32-bit frame and return the external rising-edge samples. Run the interactive
Icarus transport with `python3 scripts/host-spi.py`. For another transport
pass the result of `compile_source` as follows.

```python
from compiler.loader import install

status = install(port, compilation.packed_program)
```

The installer reconstructs the stream and checks **each** pre-command
snapshot after BEGIN. It adds HALT before RESUME to inspect the commit,
then repeats RESUME to verify running status. Keep peers disconnected on
an exception. The installer calls `isolate(False)` on success, so arrange idle levels
and compatible wiring before calling it. The simulator models the switch as a host interlock and
checks physical output enables separately. Below is one pulse recovery
with a clean monitor. All numbers are hexadecimal.

| Command on MOSI | MISO at start | Interpretation and next action |
| --- | --- | --- |
| `00000000` | previous state | Discard this snapshot only. Start from row zero |
| Sixteen descriptor writes | first `403FFFC0` | Halted, CRC starts at FFFF. Check each running count and CRC |
| Context then pin modes | `40B28200` then `40B28210` | Two rows, CRC CA08, enable context 0 |
| Corrupt `E040CA09` | `40B28210` | Command has yet to act |
| `30000000` | `60B28210` | CRC rejected during load. Remain isolated |
| `00000000` | previous error | Clear load error. Repeat all writes, context and modes |
| `E040CA08` | `40B28210` | Send COMMIT once |
| `30000000` | `C0B28210` | Valid and halted, no error |
| `30000001` | `C0B28210` | Resume |
| `30000001` | `80B28210` | Running. Reconnect only compatible peers |

**Never retry COMMIT alone.** A successful commit, duplicate commit,
HALT and BEGIN produced enable masks `00 → 02 → 02 → 00`. The duplicate
invalidates the image outside a load, returning the pin mux to bootstrap.
UIO 1 can drive high even following HALT. This chip cannot guarantee
high impedance on malformed traffic. Start a new install from BEGIN on
framing, ordering, CRC or transport uncertainty. If a sticky trigger or
counter remains, record it and reset under isolation before reloading.
BEGIN alone does not reset the monitor.

## Build another image

The [guard](../compiler/examples/loaded/guard.chi) shares its incoming CS between
two readers. Each output has exactly one owner. The independent marker
on UIO 3 can be observed with a pull-down when released.

```sh
out=$(mktemp -d)
python3 -m compiler compiler/examples/loaded/guard.chi --hardware --clock-hz 50000000 \
  --bind 'guard.cs=uio[7]' --bind 'guard.sclk=uio[4]' \
  --bind 'guard.mosi=uio[5]' --bind 'guard.clock=uio[0]' \
  --bind 'guard.data=uio[1]' --bind 'guard.select=uio[2]' \
  --bind 'observer.cs=uio[7]' --bind 'observer.mark=uio[3]' \
  --output "$out/guard"
python3 -m compiler compiler/examples/loaded/fault.chi --hardware --clock-hz 50000000 \
  --bind 'fault.probe=uio[0]' --bind 'fault.flag=uio[1]' \
  --fault-seed 0x1234 --fault-threshold 127 --output "$out/fault"
sha256sum "$out"/*.loader.bin
```

| Loaded image | UIO inputs | UIO outputs | Rows / frames / CRC16 |
| --- | --- | --- | --- |
| Pulse | 0 request | 1 response | 2 / 21 / CA08 |
| I²C | 5 SCL, 4 SDA | 4 open drain | 6 / 55 / E435 |
| Guard | 7 CS, 4 clock, 5 data | 0 clock, 1 data, 2 select, 3 mark | 16 / 134 / 26A1 |
| I²C write, seed ACE1 | 5 SCL, 4 SDA | 4 open drain, 5 released | 10 / 88 / 7C1C |
| Identity | 7 CS, 4 clock, 5 data | 6 MISO | 22 / 181 / 1BF3 |
| UART | 0 RX | 1 TX | 21 / 173 / 8DD7 |
| Bridge | 7 CS, 4 clock, 5 data | 1 TX | 14 / 117 / 91FA |
| Intervention | 7 CS, 4 clock, 5 data | 1 TX, 3 mark | 20 / 169 / B559 |
| PS/2 | 0 request, 1 clock, 2 data | 1 and 2 open drain | 26 / 213 / 5BA7 |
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
apply on firing, including timeout. Conditions on a loadable branch compare the counter or
byte with integer literals for equality. Join terms with `&&`.
The first matching branch wins. If none match and there is no
`goto`, the state repeats. Sampling
shifts left, so the first bit of an eight-bit sample ends up in bit 7.
An LSB-first input may require a bit-reversed comparison. One context has
one eight-bit shift register and one four-bit counter. Variable names do
not allocate more registers. Reset them deliberately between frames.

Check `packed_state_descriptors`. Each additional predicate can require
a comparison row. A sequence of k firings costs at most k clocks in one
context or 2k with contention to arm the next source state. The per-row
rearm field counts the firing edge. `source_successor_paths` gives the gap
to the next eligible synchronized event for each immediate path. The
legacy `minimum_safe_inter_event_spacing_cycles` is the maximum of those
bounds. `end_to_end_protocol_spacing_cycles` remains unknown. A protocol
may require an entire UART reply before another selection.

An ordinary armed action commits on the matching synchronized edge.
`+1cy` counts that edge inclusively. The v1 IR nominal field excludes
synchronization, mutations and monitor masking. The two-sample external
response in the bench includes synchronization. A pending reload can miss
an edge. A second predicate missed a fall one clock later and accepted it
two clocks later. See the [regression](../test/host/test_packed.py).

| Descriptor bits | Fields, low to high |
| --- | --- |
| 0 to 34 | Kind 0 to 2, event mask 3 to 10, value 11 to 18, qualifier mask 19 to 26, value 27 to 34 |
| 35 to 58 | 16-bit timeout, 8-bit sample mask |
| 59 to 90 | Four bytes for value mask, value, enable mask, enable value |
| 91 to 105 | Three five-bit successors for true, false and timeout |
| 106 to 119 | Count compare enable, four-bit count, shift compare enable, eight-bit literal |
| 120 to 127 | Count increment/reset, shift reset/load, two serial-mode bits, two unused bits |

Event codes 0 through 5 are none, rise, fall, level, rise with level and
fall with level. Modes 0, 1 and 2 select hold, sample left and send right.
For `shift_out` use a variable named by a `sample` in this context and one exclusively
owned push-pull output. The compiler checks its name. You must arrange
for a sample on the path that reaches it. Counting is allowed. Combining it with another
pin action, sample or reset is rejected.

### Decode a live row

Row 4 (`bit0`) in the ordinary bridge is
`200000a0001010001000019000000000`. The transmitted payload words are
`0000 0000 0190 1000 1000 0010 00A0 2000`. Bits 125:124 select 2,
the timeout is 50, timeout successor is 5, and the value mask and both
enable fields select UIO 1 (`02`). The static value is zero. On immediate
reload either context takes the previous firing's updated low bit.
A deferred reload uses the stored byte. Firing drives that preselected
bit and shifts the register. Thus C7 emits a one at CS rise +52, while
04 emits a zero at the same offset. The eight data rows keep the same
timing for any byte.

### Decode auxiliary records

Each context has four mutation and four contract slots outside the 32
rows. Write high half first. Unused slots are zero. Neither table, seed,
modes nor entries are protected by the descriptor CRC. Preserve the
complete stream and its hash.

| Bits | Mutation | Contract |
| --- | --- | --- |
| 31 | Enable | Enable |
| 30:28 | 1 flip, 2 delay, 3 NACK, 4 drop, 5 hold low, 6 duplicate, 7 late release | 1 stable, 2 minimum high, 3 strict upper high, 4 event within, 5 forbidden level |
| 27:24 | 1 for byte equality | Pin A (target) |
| 23:16 | Compare updated shifter with this byte | Pin B in 23:20, A and B edge codes in 19:18 and 17:16. Rise 1, fall 2. Level tests use 19:18 for the level |
| 15:0 | Payload in 15:8, selector in 7:0 | Clock bound, zero when unused |

For flip and delay the selector is an inclusive threshold on the XOR
of the two LFSR bytes. Zero admits a zero draw. The default 255 admits
all. The other effects use a zero upper selector and low three pin bits
where applicable. NACK and drop suppress actions. A hold needs an
explicit release path. `91A5807F` flips bit 7 on a qualifying A5 with
threshold 127. A missed draw can be retried on another firing while the
comparison still matches. The LFSR advances once per firing clock across
both contexts, including helper rows.

`B0000004` is `high_width(request) < 4 cycles` on UIO 0. At the clock
after the fourth consecutive high the monitor reports even if the pin has
just fallen. Strict bounds run from 1 to 65,535. Inclusive `<=` is host-only and
tests for the next high sample. Raising the encoded bound by one would
move the report edge and overflow at 65535. Minimum `>=` checks on the
fall. The monitor reports at most one record per clock, in slot order
across context 0 then context 1. Each report masks both contexts'
enables for one clock and leaves a sticky trigger. Repeated reports
can extend the release. See the [width scoreboard](../test/rtl/width_tb.v).
