"""Trusted g7b host. A transport clocks one 32-bit, MSB-first mode-0 frame."""
from binascii import crc_hqx
from typing import Protocol

from .backend import PackedProgram

HALT = 0x30000000
RESUME = HALT | 1


class Transport(Protocol):
    def isolate(self, enabled: bool) -> None:
        """Disconnect peer drivers, independently of chip output enable."""

    def transfer(self, word: int) -> int:
        """Return MISO sampled at external SCLK rises, before word acts."""


class LoadError(Exception):
    """Keep peers isolated. After resolving the cause, restart the entire load."""


def transactions(image: PackedProgram):
    """Yield command and required pre-command status for a compiler image."""
    frames = image.loader_frames
    count = len(image.descriptors)
    if not 1 <= count <= 32 or not 1 <= len(image.context_entries) <= 2:
        raise LoadError("invalid row or context count")
    if not frames or frames[0] != 0:
        raise LoadError("missing BEGIN")
    yield 0, None  # discard only the snapshot from the previous load
    rows, crc, enables = 0, 0xffff, 0

    def halted():
        return 0x40000000 | rows << 22 | crc << 6 | enables << 4

    for index, row in enumerate(image.descriptors):
        for part in range(8):
            data = row >> (16 * part) & 65535
            word = 0x10000000 | index << 22 | part << 19 | data
            yield word, halted()
            crc = crc_hqx(data.to_bytes(2, "big"), crc)
        rows += 1
    for context, entry in enumerate(image.context_entries):
        if not 0 <= entry < rows:
            raise LoadError("invalid context entry")
        yield 0x20000020 | context << 27 | entry, halted()
        enables |= 1 << context
    if image.fault_seed != 1 or any(image.mutation_config):
        yield 0x50000000 | image.fault_seed, halted()
    for op, table in ((6, image.mutation_config), (7, image.contract_config)):
        for context, records in enumerate(table):
            for slot in range(4):
                record = records >> (32 * slot) & 0xffffffff
                if record:
                    base = op << 28 | context << 27 | slot << 22
                    yield base | record >> 16, halted()
                    yield base | 1 << 19 | (record & 65535), halted()
    yield 0x40000000 | image.open_drain_mask, halted()
    if crc != image.crc16:
        raise LoadError("descriptor CRC mismatch")
    yield 0xe0000000 | (rows - 1) << 22 | crc, halted()
    # Snapshot at HALT must show COMMIT succeeded before we even send RESUME.
    yield HALT, 0x80000000 | halted()
    yield RESUME, 0x80000000 | halted()
    yield RESUME, 0x80000000 | (halted() & ~0x40000000)


def install(port: Transport, image: PackedProgram) -> int:
    """One attempt. Transport errors propagate with the peer switch still open."""
    port.isolate(True)
    plan = list(transactions(image))
    if tuple(w for w, _ in plan[:-3]) + (RESUME,) != image.loader_frames:
        raise LoadError("loader stream differs from ordered compiler image")
    for index, (word, expected) in enumerate(plan):
        status = port.transfer(word)
        if expected is not None and status != expected:
            raise LoadError(f"snapshot {index}: {status:08x}, expected {expected:08x}. "
                            "Check errors and sticky monitor, restart at BEGIN")
    port.isolate(False)
    return status
