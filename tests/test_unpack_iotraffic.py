import hashlib
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import unpack_iotraffic as unpack


class ArchiveTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.archive = self.folder / "pcaps.zip"
        self.output = self.folder / "captures"
        self.other = self.folder / "other.zip"
        self.other.write_bytes(b"unrelated")
        self.name = "Demo_020000000001.pcap"
        with ZipFile(self.archive, "x") as package:
            package.writestr("pcaps/" + self.name, b"sample" * 20)
            package.writestr("pcaps/Other_020000000002.pcapng", b"second" * 20)
        self.plan = {"archive": {"bytes": self.archive.stat().st_size, "sha256": unpack.digest(self.archive),
                                  "pcap_count": 2},
                     "device_id_sha256": {"Demo": hashlib.sha256(bytes.fromhex("020000000001")).hexdigest()}}
        self.enterContext(patch.object(unpack, "RAW", self.output))
        self.enterContext(patch.object(unpack, "load_plan", return_value=self.plan))

    def test_removes_only_the_verified_zip_after_all_members_are_saved(self):
        unpack.unpack(self.archive, remove_verified_zip=True)
        self.assertFalse(self.archive.exists())
        self.assertEqual(self.other.read_bytes(), b"unrelated")
        self.assertEqual((self.output / self.name).read_bytes(), b"sample" * 20)
        self.assertEqual((self.output / "Other_020000000002.pcapng").read_bytes(), b"second" * 20)

    def test_missing_or_corrupted_archive_kept(self):
        for bad in [{"pcap_count": 3}, {"sha256": "0" * 64}]:
            with patch.dict(self.plan["archive"], bad), self.assertRaises(ValueError):
                unpack.unpack(self.archive, remove_verified_zip=True)
            self.assertTrue(self.archive.is_file())
            self.assertFalse(self.output.exists())

    def test_copy_failure_preserves_zip_and_existing_output_is_never_replaced(self):
        with patch.object(unpack, "digest", side_effect=[self.plan["archive"]["sha256"], "bad"]), \
                self.assertRaises(ValueError):
            unpack.unpack(self.archive, remove_verified_zip=True)
        self.assertTrue(self.archive.exists())
        self.assertFalse(self.output.exists())
        unpack.unpack(self.archive)
        with self.assertRaises(FileExistsError):
            unpack.unpack(self.archive, remove_verified_zip=True)
        self.assertTrue(self.archive.is_file())
