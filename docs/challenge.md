# Post-freeze challenge record · 19 December 2026

Recorded before the new programs. The candidate set was chosen with knowledge
of the architecture. This is a reproducible exercise, not a blind trial.
At [the starting checkpoint](https://github.com/AarushLenka/Chimaera/tree/f3c4a30d566fefe19d237ffa57c6de05be5a4503)
none of these four protocols had an application in the project. The last
compiler change was `13d38b9602498b0a988e0cbc49bbe1a333b9932d`.

| Input | SHA-256 |
| --- | --- |
| Installed g7b GDS | `3d62948f0333127f6fd4181c2861421ef62a48ae3f3c03d089a4b8815d2266d0` |
| Gate netlist | `f9acfa0a7c8ac63775f6286666d7fcd111a41fe6b7ad3b5dae3d0ba4dd505dbe` |
| RTL inventory | `c2f3125bb759fefa4c3518f7d346cf2398641377fd5aebe0be335b6e8ad4b5d1` |
| Compiler inventory before extensions | `dacb8277baeea02c1f9b8d58198ac9f69c14243440320975ae75d8cb7dc0b67a` |

Reproduce the inventory digests from the checkpoint root on Linux.

```sh
git ls-files 'src/*.v' | xargs sha256sum | sha256sum
git ls-files 'chimaera/*.py' | xargs sha256sum | sha256sum
```

Use the two low bits of the frozen GDS digest as zero-based indices into
two lists, in the order shown. The final byte is `d0`, selecting index 0
twice. This splits the task between clocked and pulse-width signaling.

1. **JTAG, PS/2**. Implement a bounded JTAG controller sequence. Reset the
   peer with at least five high TMS clocks, enter Shift-DR, scan a synthetic
   32-bit IDCODE LSB first, then update and return to idle. Decode the full
   scan externally and make the chip distinguish a matching final byte from
   a one-bit error. A held start input, TCK, TMS, TDI, TDO and match pin fit
   six GPIOs. Use at least four system clocks per half-period. See the
   [AMD TAP state diagram and edge rules](https://docs.amd.com/r/en-US/am011-versal-acap-trm/JTAG-Controller-Interface-Pins)
   and [Microchip IDCODE behavior](https://onlinedocs.microchip.com/oxy/GUID-74F8229E-4C43-4FA0-BE7D-1AA303C6F8A4-en-US-6/GUID-DDB2F7BA-CACF-467E-B6B9-524DB1185C29.html).
2. **WS2812B, Wiegand**. Transmit one 24-bit GRB pixel, MSB first, including
   both symbol widths and a low latch interval exceeding 280 µs. Use one
   request and one output. An independent pulse decoder must reject a
   malformed width. Use the [Worldsemi V5/W timing table, pp. 3–4](https://www.world-semi.com/web/userfiles/productfile/WS2812B_V5WDatasheet_V6.1_EN.pdf).
   This is a digital waveform test. A physical LED needs a suitable supply
   and a compatible level interface.

PS/2 and Wiegand lost the draw. NEC's 9 ms leader exceeds a single 16-bit
timer at 50 MHz. A full 1-Wire memory device needs storage and data handling
beyond the chosen scope. Neither is claimed impossible.

Each image must fit 32 shared descriptors after lowering, an 8-bit shift
register and a 4-bit counter per context. Try the existing compiler first.
Require a valid loader CRC/status, independent pin checks with configuration
idle, synchronized model comparison, top-level RTL and zero-delay g7b. Count
a missing or skipped test as incomplete. Record host extensions separately.
