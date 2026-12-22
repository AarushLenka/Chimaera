## How it works

Chimaera runs one or two programs from a shared table of 32 rows.
A row waits for a pin event or timeout, then can drive pins, sample
a bit, count and branch. Both contexts can act together. Only one
loads a new row each clock. An edge during reload can be lost.

Use a 50 MHz clock. Isolate peers before selection, reset or loading.
Keep host CS high and SCLK low. Select the project, hold reset low for
eight rising clocks, then release it and wait six clocks. Reload after
power loss or reset.

- At reset UIO 0 and 1 are UART RX and TX, 8N1, 16 clocks per bit.
  UI 1:0 selects port B. With 00, UIO 4 and 5 are SDA and SCL for
  writes to 0x42. With 01, UIO 4 through 7 are SCLK, MOSI, MISO and
  active-low CS for a mode-0 target replying 0x3C. Other settings
  disable port B.
- UI 2, 3 and 4 carry active-low host CS, SCLK and MOSI. Tie UI 5
  through 7 low. UO shows the bootstrap receive byte except that UO 0
  returns MISO during host selection and UO 7 shows a sticky trigger on
  the loaded path. Each violation masks enables for one clock.
- BEGIN releases all UIO pins. After RESUME the loaded image sets
  their roles. A duplicate COMMIT can restore bootstrap TX high even
  after HALT. Keep peers isolated until status confirms the image.

## How to test

With Python 3.11, pytest and Icarus, run this RTL simulation.

```sh
python3 scripts/pin-tests.py --group serial
```

Send one mode-0 byte MSB first on UIO 7/4/5 (CS/SCLK/MOSI).
In the bridge test UIO 1 starts a 1 Mbaud 8N1 reply two samples after
CS rises, LSB first. Use 5 to 12 clocks per SPI half and 525 to 584 clocks idle.
There is no queue. Reinstall after truncation.

The intervention image can change A5 to 25. UIO 3 drives high for
three clocks on an original A5, even if the byte passes unchanged.
An original 25 leaves UIO 3 released.

Run `python3 scripts/host-spi.py` for the pulse and recovery tests.
Use 32-bit mode-0 host words, MSB first, one per CS. Default to 1 MHz.
Allow at least 80 ns per phase and 120 ns each for CS setup, hold and
idle. Change MOSI on falls and sample MISO on rises. Status precedes
each command.

Load the pulse with BEGIN, 16 descriptor words, context and modes.
Send `COMMIT` (0xE040CA08), then HALT for 0xC0B28210. RESUME twice
should return 0xC0B28210 then 0x80B28210. With UIO 0 low, reconnect
compatible peers. Raise UIO 0 for twelve clocks. UIO 1 rises two samples
later for four clocks. On error, isolate and start over at BEGIN.
Never retry COMMIT alone. Reset clears a sticky trigger.

## External hardware

For bench use provide a clock, serial host, common ground, compatible
levels and independent isolation. Use pull-ups on open-drain lines,
a pull-down on the marker and dedicated MISO for loaded SPI identity.
See the programming guide for bindings and loader words.
