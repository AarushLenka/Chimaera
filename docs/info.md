## How it works

Chimaera is a programmable protocol transducer. A host installs a table of
events, deadlines, pin actions and successors. Two contexts can react to
the same input edge. The host can then stop clocking the configuration port.
Applications include a UART responder, an I2C address target, a JTAG scan
controller and a one-byte SPI command gate.

Use a 50 MHz system clock. With the project selected, hold active-low reset
through eight rising edges. Keep configuration CS high and SCLK low. Wait
six clocks after reset. The pinout table describes the reset programs.

- Before loading, UIO 0 and 1 are UART RX and TX with 16 clocks per bit,
  8N1. UI 1 and 0 select port B. With 00, UIO 4 and 5 are SDA and SCL for
  address 0x42. With 01, UIO 4 through 7 are SCLK, MOSI, MISO and active-low
  CS for a mode-0 target returning 0x3C. With 10 or 11 port B is disabled.
- UI 2, 3 and 4 are active-low configuration CS, SCLK and MOSI. Leave UI 5
  through 7 low. UO 0 returns status while configuration is selected. Outside
  configuration the legacy receive byte appears on UO. In loaded mode UO 7
  instead reports a sticky timing violation. The other legacy bits do not
  report loaded data.
- BEGIN takes over all eight UIO pins. Loading and halt release them. The
  compiled bindings define their roles after resume. An open-drain output
  can only sink or release.

## How to test

Use `python3 scripts/pin-tests.py --case reconfigure` from the repository
with Python 3.11, pytest and Icarus Verilog. It first rejects malformed
loads, then programs a pulse generator and an I2C responder without reset.

To reproduce the pulse, use the compiler at 50000000 Hz on
`compiler/examples/basics/loader_pulse.chi`. Bind `loader_pulse.request` to `uio[0]`
and `loader_pulse.response` to `uio[1]`. Send the 84 bytes of the loader
file as 21 separate 32-bit frames, most significant bit first. Keep SCLK
below 12.5 MHz. Start at 1 MHz, idle low, sample on rising edges, change on
falling edges and allow at least five system clocks around CS boundaries.

The sequence is BEGIN, sixteen descriptor words, context, pin modes,
COMMIT (0xE040CA08) and RESUME (0x30000001). Status is captured at the
start of each frame. During RESUME expect bits 31 and 30 high, error bits
29 and 28 clear, two rows and CRC 0xCA08. Wait with request low and CS
high. Raise request for twelve clocks. The simulated response rises two
clock samples later and stays high for four clocks. To load a different
image, quiesce the peer and begin again.

## External hardware

Simulation needs no board. For bench use, provide a clock, a serial host,
compatible logic levels, common ground and an independent peer or logic
analyzer. Isolate peer drivers during reset and ownership changes. Use
external pull-ups for open-drain buses. Respect the program's event spacing.
The SPI gate requires separate buses, a downstream select pull-up and a gap
between commands. It does not forward addresses, data or replies.
