"""Negative controls touch only disposable copies of the live inputs."""
import shutil
import tempfile
import unittest
from pathlib import Path

from scripts.check_snapshot import check


ROOT = Path(__file__).resolve().parents[2]


class SnapshotTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        for name in ("src", ".github/workflows"):
            shutil.copytree(ROOT / name, self.root / name)
        shutil.copy(ROOT / "info.yaml", self.root)
        (self.root / "submission").symlink_to(ROOT / "submission", target_is_directory=True)

    def test_comment_only(self):
        path = self.root / "info.yaml"
        path.write_text("# reviewed allocation\n" + path.read_text())
        receipt = check(self.root)
        self.assertIsNone(receipt["build_source_commit"])
        self.assertEqual(len(receipt["rtl_sha256"]), 14)

    def test_changed_verilog(self):
        with (self.root / "src/project.v").open("a") as stream:
            stream.write("// edited\n")
        with self.assertRaisesRegex(ValueError, "project.v"):
            check(self.root)

    def test_extra_verilog(self):
        (self.root / "src/other.v").touch()
        with self.assertRaisesRegex(ValueError, "other.v"):
            check(self.root)

    def test_metadata_and_route(self):
        for path, old, new in (
            ("info.yaml", "50000000", "50000001"),
            ("info.yaml", "uio[5]", "uio[6]"),
            ("info.yaml", "8x4", "6x4"),
            ("src/config.json", "20,", "10,"),
            (".github/workflows/shuttle.yaml", "submission/nl/", "submission/stub/"),
            (".github/workflows/gds.yaml", "ihp-sg13cmos5l", "other"),
        ):
            with self.subTest(path=path, field=old):
                file = self.root / path
                original = file.read_text()
                self.assertIn(old, original)
                file.write_text(original.replace(old, new))
                with self.assertRaises(ValueError):
                    check(self.root)
                file.write_text(original)


class PrecheckTests(unittest.TestCase):
    def test_must_match_both_reports(self):
        from scripts.check_precheck import verify

        source = ROOT / "submission/evidence/package-precheck/reports"
        with tempfile.TemporaryDirectory() as directory:
            reports = Path(directory)
            for name in ("results.xml", "results.md"):
                shutil.copy(source / name, reports)
            verify(reports, "gds")
            with self.assertRaises(ValueError):
                verify(reports, "shuttle")
            xml = reports / "results.xml"
            xml.write_text(xml.read_text().replace("/>", "><skipped /></testcase>", 1))
            with self.assertRaises(ValueError):
                verify(reports, "gds")
            shutil.copy(source / "results.xml", reports)
            md = reports / "results.md"
            md.write_text(md.read_text().replace("✅", "❌", 1))
            with self.assertRaises(ValueError):
                verify(reports, "gds")
