#!/usr/bin/env python3
"""Stream a (solid) 7z texture pack and report DDS dimension/format stats without extracting.

usage: dds_survey.py ARCHIVE.7z OUT.tsv
Writes one TSV row per file: path, size, width, height, mips, fourcc, bitcount, cubemap.
"""
import struct
import sys

import py7zr
from py7zr.io import Py7zIO, WriterFactory

HDR = 148  # 'DDS ' + 124-byte header + 20-byte DX10 extension


class HeadIO(Py7zIO):
    def __init__(self, name):
        self.name, self.head, self.length = name, bytearray(), 0

    def write(self, s):
        if len(self.head) < HDR:
            self.head += s[: HDR - len(self.head)]
        self.length += len(s)
        return len(s)

    def read(self, size=None): return b""
    def seek(self, offset, whence=0): return 0
    def flush(self): pass
    def size(self): return self.length


class HeadFactory(WriterFactory):
    def __init__(self): self.items = []

    def create(self, filename):
        io = HeadIO(filename)
        self.items.append(io)
        return io


def parse(h):
    if len(h) < 128 or h[:4] != b"DDS ":
        return None
    height, width = struct.unpack_from("<II", h, 12)
    mips = struct.unpack_from("<I", h, 28)[0]
    pf_flags, fourcc, bits = struct.unpack_from("<I4sI", h, 80)
    caps2 = struct.unpack_from("<I", h, 112)[0]
    fcc = fourcc.decode("latin1") if pf_flags & 0x4 else "RGB%d" % bits
    return width, height, max(mips, 1), fcc, bits, bool(caps2 & 0x200)


def main(archive, out):
    factory = HeadFactory()
    with py7zr.SevenZipFile(archive, "r") as z:
        z.extractall(factory=factory)
    with open(out, "w") as f:
        for it in factory.items:
            p = parse(bytes(it.head)) if it.name.lower().endswith(".dds") else None
            row = [it.name, it.length] + (list(p) if p else ["", "", "", "", "", ""])
            f.write("\t".join(map(str, row)) + "\n")
    print("files:", len(factory.items))


if __name__ == "__main__":
    main(*sys.argv[1:])
