from dataclasses import replace
from pathlib import Path
import unittest

from compiler import compile_source
from compiler.loader import LoadError, install, transactions


class Port:
    def __init__(self, image, bad_at=None):
        self.isolated = False
        self.plan = iter(transactions(image))
        self.sent = []
        self.bad_at = bad_at

    def isolate(self, enabled):
        self.isolated = enabled

    def transfer(self, word):
        assert self.isolated
        expected, status = next(self.plan)
        assert word == expected
        self.sent.append(word)
        if self.bad_at == len(self.sent):
            raise TimeoutError()
        return status or 0


class LoaderTests(unittest.TestCase):
    def test_lost_commit_and_corrupt_stream(self):
        image = compile_source(Path("compiler/examples/loaded/fault.chi").read_text(),
                               clock_hz=50_000_000, fault_seed=123,
                               bindings={"fault.probe": "uio0", "fault.flag": "uio1"}).packed_program
        port = Port(image, len(image.loader_frames) - 1)
        with self.assertRaises(TimeoutError):
            install(port, image)
        self.assertTrue(port.isolated)
        self.assertEqual(port.sent[-1], image.loader_frames[-2])
        port.plan = iter(transactions(image))
        install(port, image)
        self.assertEqual(port.sent[len(image.loader_frames)-1], 0)
        self.assertFalse(port.isolated)
        for bad in (replace(image, loader_frames=image.loader_frames[:-1]),
                    replace(image, context_entries=(32,)), replace(image, crc16=image.crc16 ^ 1)):
            port = Port(image)
            with self.assertRaises(LoadError):
                install(port, bad)
            self.assertTrue(port.isolated)
            self.assertFalse(port.sent)
