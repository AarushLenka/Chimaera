# A minute at the pins

Download the [offline pin lab](https://github.com/AarushLenka/Chimaera/releases/download/g7b-lab-v2/Chimaera-pin-lab.html)
and open the HTML file in a browser. It contains 278 recorded transfers
from the [v2 simulations](https://github.com/AarushLenka/Chimaera/releases/tag/g7b-lab-v2).
Each clock sample spans 20 ns. Zero is the rising edge of application CS.

## First 20 seconds

Under **Byte bridge**, start with C7 and step forward to 04. The SPI
master sent bit 7 first. The UART start bit begins at +2 in both cases.
Move the cursor to +52. TX now carries bit 0, high for C7 and low for 04.
Both transfers used the same [program](../compiler/examples/loaded/bridge.chi).

## Next 15 seconds

On 04, choose **Corrupt one TX sample**. The viewer inverts the center
of data bit 0 at +77. The edited copy decodes as 05, so the check fails.
Restore the sample. The original trace still decodes as 04.

## Last 25 seconds

Choose **Fault + witness** and compare the three shortcuts.

| SPI → UART | UIO 3 at +2 through +4 | What happened |
| --- | --- | --- |
| A5 → 25 | Driven high | The fault cleared bit 7 |
| A5 → A5 | Driven high | Both chances to flip missed |
| 25 → 25 | Released | The input was already 25 |

Advance the cursor to +5. The marker is released even as UART continues.
The [observer](../compiler/examples/loaded/intervene.chi) saw the original
MOSI stream. A pulse alone cannot establish whether the byte changed.

## Inside the film

[Which 25 was injected?](../video/README.md) maps the narrated film
to these samples and includes the editable source. The question marks
at the start hide the two inputs until both UART frames are visible.

## Run the experiment again

With [Python, pytest and Icarus](verification.md), run from the project root.

```sh
python3 scripts/pin-tests.py --group serial
```

This compiles both images, loads them through the simulated host port
and checks the raw pins. The bridge delivers all 256 byte values.
The intervention test marks 16 A5s and changes 13. The third case
sends A6 too early and loses it. A seven-bit prefix can also contaminate
the following selection. [Reinstall](programming.md#recover-an-uncertain-load)
after a partial byte.

The [verification guide](verification.md#follow-one-byte) explains the
four gate batches and the [report](report.md) explains the one-clock
reload collision. For another program, try `--case reconfigure` to
replace a pulse generator with an I²C target without reset.
