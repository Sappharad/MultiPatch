"""Exercise the shipped CLI on synthetic files. Pass its executable as argv[1]."""
import hashlib
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib

CLI = Path(sys.argv.pop(1)).resolve()


def crc(data):
    return struct.pack("<I", zlib.crc32(data))


def apply_only_fixture(ext):
    # Change the first byte of abc to A. Each format stores an XOR edit.
    old, new = b"abc", b"Abc"
    if ext == "ups":
        record = b"UPS1\x83\x83\x80\x20\x00" + crc(old) + crc(new)
        return record + crc(record)
    header = b"NINJA2".ljust(2048, b"\0")
    file_record = b"\x01\x00\x00\x01\x03\x01\x03"
    hashes = hashlib.md5(old).digest() + hashlib.md5(new).digest()
    return header + file_record + hashes + b"\x02\x00\x01\x01\x20\x00"


class PatchTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dir = Path(temp.name)
        self.source = self.dir / "original.bin"
        self.modified = self.dir / "modified.bin"
        self.output = self.dir / "result.bin"
        data = bytes(range(256)) * 256
        self.source.write_bytes(data)
        self.modified.write_bytes(data[:29000] + bytes(reversed(range(256))) + data[29256:])

    def cli(self, *args, success=True):
        env = dict(os.environ, TMPDIR=str(self.dir) + "/")
        result = subprocess.run([CLI, *args], cwd=self.dir, env=env, capture_output=True, timeout=30)
        self.assertEqual(result.returncode == 0, success, result)
        return result

    def test_round_trips(self):
        for ext in ("ips", "bps", "ppf", "delta", "bsdiff"):
            with self.subTest(ext=ext):
                patch = self.dir / ("edit." + ext)
                self.cli("--create", self.source, self.modified, patch)
                self.cli("--apply", patch, self.source, self.output)
                self.assertEqual(self.output.read_bytes(), self.modified.read_bytes())
                self.output.unlink()

    def test_apply_only_formats(self):
        self.source.write_bytes(b"abc")
        for ext in ("ups", "rup"):
            with self.subTest(ext=ext):
                patch = self.dir / ("edit." + ext)
                patch.write_bytes(apply_only_fixture(ext))
                self.cli("--apply", patch, self.source, self.output)
                self.assertEqual(self.output.read_bytes(), b"Abc")
                self.output.unlink()


if __name__ == "__main__":
    unittest.main(verbosity=2)
