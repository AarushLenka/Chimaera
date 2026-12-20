# PIN_MAP.md — Tiny Tapeout Pin Assignment

This document must always match the actual RTL top-level port list exactly. If
they ever diverge, that is a bug — fix the divergence in the same work session it's
found, per `AGENTS.md` §8, and log why the divergence happened in `decisions.md`.

## 1. Tiny Tapeout standard wrapper (fixed by the platform, not by us)

Every Tiny Tapeout project gets exactly:

- 8 dedicated inputs (`ui_in[7:0]`)
- 8 dedicated outputs (`uo_out[7:0]`)
- 8 bidirectional pins (`uio_in[7:0]` / `uio_out[7:0]` / `uio_oe[7:0]`)

The checked [wrapper](../src/project.v) uses these ports, `clk`,
active-low `rst_n` and `ena`. Isolate peers before selection or reset.

## 2. Current allocation

Individual UIO assignments below describe the reset programs. BEGIN
transfers ownership to the loader. The [loaded bindings](../docs/programming.md)
replace every UIO role, including pins reserved in the bootstrap programs.
The UI and UO assignments stay fixed.

| Pin group | Assignment | Notes |
|---|---|---|
| `uio[3:0]` | Port A (Device A side) | UART baseline: `uio[0]` RX and `uio[1]` TX; `uio[3:2]` released/input. |
| `uio[7:4]` | Port B (Device B side) | I2C and SPI Phase 4 endpoint pins. |
| `ui_in[1:0]` | Legacy Port B selector | Used while the bootstrap path owns the pins. `00` I2C, `01` SPI, `10`/`11` disabled. |
| `ui_in[2]` | Host configuration CS | Active low. An incomplete 32-bit transaction is rejected. |
| `ui_in[3]` | Host configuration SCLK | Mode 0, MSB first, default 1 MHz. At 50 MHz allow ≥80 ns per phase and ≥120 ns for CS setup, hold and idle. |
| `ui_in[4]` | Host configuration MOSI | Carries 32-bit command frames. |
| `ui_in[7:5]` | Reserved host inputs | Must not be relied on by loaded programs. |
| `uo_out[0]` | Host MISO / received-byte bit 0 | MISO while configuration CS is active; legacy received-byte bit 0 otherwise. |
| `uo_out[6:1]` | Last received protocol byte bits `6:1` | Legacy Phase 4 observation output. |
| `uo_out[7]` | Contract-violation trigger while a loaded path is active; received-byte bit 7 in legacy fallback | Sticky timing-contract trigger is visible without moving configuration pins. |
| `uio[0]` | Port A UART RX | Input only. |
| `uio[1]` | Port A UART TX | Push-pull output, idle high. |
| `uio[3:2]` | Port A reserved | Released/input. |
| `uio[4]` | Port B I2C SDA / SPI SCLK | I2C input/open-drain; SPI input. |
| `uio[5]` | Port B I2C SCL / SPI MOSI | I2C input/open-drain; SPI input. |
| `uio[6]` | Port B reserved in I2C / SPI MISO | Push-pull output only in SPI while CS is low. |
| `uio[7]` | Port B reserved in I2C / SPI CS | SPI input, active low. |

## 3. Loaded ownership

A valid image or load in progress selects the loaded path. During loading
and while a valid image is halted, all UIO enables are low. A duplicate
COMMIT after success can invalidate the loaded image outside a load and
restore bootstrap UIO 1 high. HALT alone leaves that drive intact.
Isolate through reset and reconfiguration, start over at BEGIN and check
running status before reconnecting. See the [trusted host](../compiler/loader.py).

Loaded roles span all eight pins. In the [bridge](../compiler/examples/loaded/bridge.chi),
UIO 7/4/5 receive CS, SCLK and MOSI. UIO 1 drives TX. The second context
in the intervention image observes those same inputs and marks A5 on
UIO 3. Use a pull-down on the marker when released. The I²C and PS/2
images require pull-ups. Consult the [binding table](../docs/programming.md)
for each image before connecting a peer.

## 4. Open-drain vs. push-pull — must match `ARCHITECTURE.md` §4

Any pin used for I2C, or for any protocol/mode explicitly configured as open-drain
in a DSL program, must go through the open-drain output control path described in
`ARCHITECTURE.md` §4, which makes driving-high structurally impossible in that
mode. Do not implement open-drain behavior as "push-pull logic that just happens
to not drive high in current test cases" — it must be a structural property of the
pin's output stage configuration, enforced in hardware, because this is also a
compiler-checked static safety property (`SPEC.md` §13) and the two must agree by
construction, not by testing coincidence.

## 5. Status of this document

The wrapper names and widths in §1 have been verified against the checked-out
Tiny Tapeout template. The UART and Port B fallback assignments and the Phase 5
configuration pins in §2 match the current RTL. The loader command encoding is
documented in the [programming guide](../docs/programming.md). The
original proposal is historical. No loaded trace command is available.
