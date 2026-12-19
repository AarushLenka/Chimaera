"""Protocol checks deliberately use raw pin observations, never DUT state."""
import os
from pathlib import Path

import pytest

from link import Link, RESUME


@pytest.fixture
def chip(request):
    work = Path(os.environ["CHIMAERA_WORK"]) / request.node.name
    work.mkdir()
    return Link(work)


def roles(name, **pins):
    return {f"{name}.{key}": value for key, value in pins.items()}


def test_reconfigure(chip):
    # A truncated host frame is flagged on the next transaction.
    chip.frame(0xdead, bits=16)
    chip.frame(0, expected=0x10000000, mask=0x10000000)
    chip.frame(0x10080001)  # word one before word zero
    chip.frame(0, expected=0x20000000, mask=0x20000000)
    pulse = "phase5/loader_pulse.chi"
    pins = roles("loader_pulse", request=0, response=1)
    chip.load(pulse, pins, corrupt=True)
    chip.load(pulse, pins)
    chip.play("pulse", [0]*6 + [1]*12 + [0]*8)
    chip.frame(0x30000000)
    chip.frame(0, expected=0xc0000000, mask=0xf0000000)
    chip.load("phase5/i2c_ack.chi", roles("i2c_ack", sda=4, scl=5), idle=48)
    # Open-drain I²C master. A released SDA reads high unless the device sinks it.
    bus = [48]*10
    windows = []
    for address in (0x43, 0x42):
        bus.extend([32]*8)
        for n in reversed(range(8)):
            sda = ((address * 2 >> n) & 1) << 4
            bus.extend([sda]*8 + [sda | 32]*8)
        bus.extend([16]*8)
        windows.append(len(bus))
        bus.extend([48]*8 + [0]*8 + [32]*8 + [48]*10)
    chip.play("ack", bus)
    traces = chip.execute()
    pulse_trace = traces["pulse"]
    assert [i for i,s in enumerate(pulse_trace) if s.driven] == [8, 9, 10, 11]
    assert all(s.oe == 2 for s in pulse_trace[8:])
    ack = traces["ack"]
    assert all(s.oe in (0,16) and not s.driven for s in ack)
    for start, nack in zip(windows, (True, False)):
        assert all(bool(s.bus & 16) == nack and s.oe == (0 if nack else 16)
                   for s in ack[start:start+8])
    assert not ack[-1].oe
    chip.report(rejections=["short frame", "word order", "bad CRC"], pulse_cycles=4,
                first_active_sample=8, i2c={"0x43":"NACK","0x42":"ACK"}, reset_between=False)
