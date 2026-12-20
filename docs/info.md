## How it works

Chimaera executes up to 32 programmable rows in two event-driven
contexts. Each can wait for a pin event or timeout, change outputs,
sample a byte, count and branch. Both can fire together. One successor
loads per clock. Missed edges are not queued.

Use 50 MHz. Isolate peer drivers before selection or reset. Keep host CS
high and SCLK low. With the project selected, assert active-low reset for
eight rising edges, release and wait six clocks. Reload after power loss.

- Bootstrap UIO 0 and 1 are UART RX and TX, 8N1, 16 clocks per bit.
  UI 1:0 selects port B. With 00, UIO 4 and 5 are SDA and SCL at address
  0x42. With 01, UIO 4 through 7 are SCLK, MOSI, MISO and active-low CS
  for a mode-0 target returning 0x3C. With 10 or 11 port B is disabled.
- UI 2, 3 and 4 are active-low host CS, SCLK and MOSI. Keep UI 5 through
  7 low. UO shows the bootstrap receive byte with two overrides. UO 0
  returns host MISO while selected. UO 7 reports a sticky contract
  violation on the loaded path. A violation masks enables for one clock.
- BEGIN releases UIO for loading. The compiled image defines all eight
  roles after resume. A duplicate COMMIT can return ownership to bootstrap
  and drive UIO 1 high even after HALT. Keep peers isolated until verified.

## How to test

With Python 3.11, pytest and Icarus, run the following command.

```sh
python3 scripts/pin-tests.py --case bridge
```

The bridge accepts one
mode-0 SPI byte MSB first on UIO 7/4/5 (CS/SCLK/MOSI). UIO 1 starts
sending that byte LSB first two clock samples after deselection. Each
8N1 symbol takes 50 clocks. Use 5 to 12 clocks per SPI half-period,
525 to 584 clocks deselected and complete frames. Restart after truncation.

Run `python3 scripts/host-spi.py` to load the two-row pulse example and
exercise recovery. Use one 32-bit MSB-first word per host CS, mode 0.
Default to 1 MHz. Allow at least 80 ns high and low, and at least 120 ns
each for CS setup, hold and idle. Change MOSI on falls and sample MISO
on rises. Status describes the state before each command.

For the pulse, use BEGIN, 16 descriptor words, context, modes and COMMIT
(0xE040CA08). Inspect with HALT, expecting 0xC0B28210. Send RESUME twice,
expecting 0xC0B28210 then 0x80B28210. With request low, reconnect compatible
peers. Raise UIO 0 for twelve clocks. UIO 1 rises two samples later for
four clocks. On any error isolate, investigate and restart at BEGIN.
Never retry COMMIT alone. Reset clears a sticky trigger.

## External hardware

Simulation needs no board. For bench use provide a clock, serial host,
independent peer isolation, compatible levels and a common ground.
Use external pull-ups on open-drain buses and dedicated MISO for the
loaded SPI identity image. The programming guide lists each binding.
