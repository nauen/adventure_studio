from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile, ZipInfo

from compare_studio_export_archives import compare


def write(path, second=b"room", voice=b"voice", year=1980):
    with ZipFile(path, "w") as archive:
        for name, payload in (("tentacle.000", b"index"), ("tentacle.001", second),
                              ("tentacle.sou", voice)):
            archive.writestr(ZipInfo(name, (year, 1, 1, 0, 0, 0)), payload)
    return path


class ReproducibleStudioExport(unittest.TestCase):
    def test_detects_member_mismatch_separately_from_metadata(self):
        with TemporaryDirectory() as work:
            a = write(Path(work) / "first.zip")
            b = Path(work) / "second.zip"
            digest, files = compare(a, write(b))
            self.assertEqual(len(digest), 64)
            self.assertEqual(set(files), {"tentacle.000", "tentacle.001", "tentacle.sou"})
            for kwargs, expected in (({"voice": b"other"}, "tentacle.sou"),
                                     ({"second": b"other"}, "tentacle.001"),
                                     ({"year": 1981}, "metadata differs"),
                                     ({"second": b""}, "linked game file is empty")):
                with self.subTest(kwargs=kwargs), self.assertRaisesRegex(ValueError, expected):
                    compare(a, write(b, **kwargs))
