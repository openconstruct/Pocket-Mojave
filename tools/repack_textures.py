#!/usr/bin/env python3
"""Convert a 7z texture pack into an Android mod ZIP, capping DDS textures at a maximum size.

usage: repack_textures.py ARCHIVE.7z OUT.zip --cap 1024 --name "Charge 2X (1024)"

Textures larger than --cap lose their top mip levels: the remaining levels are the pack author's
own downsampled mips, so no re-encoding happens. Files without mips, cubemaps and anything the
script can't verify are copied unchanged. A single wrapper folder in the archive is stripped so
that textures/ and meshes/ sit at the ZIP root, and androidmod.txt carries the pack's name.
"""
import argparse
import struct
import sys
import threading
import zipfile

import py7zr
from py7zr.io import Py7zIO, WriterFactory

BLOCK = {b"DXT1": 8, b"DXT3": 16, b"DXT5": 16}
ASSET_ROOTS = {"textures", "meshes", "sound", "music", "menus", "video", "shaders", "lodsettings", "distantlod"}


def level_size(w, h, block):
    return max(1, (w + 3) // 4) * max(1, (h + 3) // 4) * block


def trim_dds(data, cap):
    """Return (new_bytes, levels_dropped). Leaves the file unchanged when it can't be trimmed safely."""
    if len(data) < 128 or data[:4] != b"DDS ":
        return data, 0
    height, width, _linear, _depth, mips = struct.unpack_from("<IIIII", data, 12)
    pf_flags, fourcc = struct.unpack_from("<I4s", data, 80)
    caps2 = struct.unpack_from("<I", data, 112)[0]
    block = BLOCK.get(fourcc) if pf_flags & 0x4 else None
    if block is None or caps2 & 0x200 or caps2 & 0x200000 or mips <= 1 or max(width, height) <= cap:
        return data, 0
    sizes, w, h = [], width, height
    for _ in range(mips):
        sizes.append(level_size(w, h, block))
        w, h = max(1, w // 2), max(1, h // 2)
    if sum(sizes) != len(data) - 128:  # unexpected layout (array, padding): don't touch
        return data, 0
    drop, w, h = 0, width, height
    while max(w, h) > cap and mips - drop > 1:
        w, h, drop = max(1, w // 2), max(1, h // 2), drop + 1
    header = bytearray(data[:128])
    struct.pack_into("<IIII", header, 12, h, w, sizes[drop], 0)
    struct.pack_into("<I", header, 28, mips - drop)
    struct.pack_into("<I", header, 8, struct.unpack_from("<I", header, 8)[0] | 0x80000)  # DDSD_LINEARSIZE
    return bytes(header) + data[128 + sum(sizes[:drop]):], drop


class BufIO(Py7zIO):
    def __init__(self, name, expected, factory):
        self.name, self.expected, self.factory, self.buf, self.done = name, expected, factory, bytearray(), False

    def write(self, s):
        self.buf += s
        if len(self.buf) >= self.expected:
            self.factory.finish(self)
        return len(s)

    def read(self, size=None): return b""
    def seek(self, offset, whence=0): return 0
    def flush(self): pass
    def size(self): return len(self.buf)


class RepackFactory(WriterFactory):
    """py7zr decompresses solid blocks on several threads at once, so writers are interleaved.
    Each file is finished once it holds the byte count listed in the archive; ZIP writes are serialized."""

    def __init__(self, out, cap, sizes):
        self.out, self.cap, self.sizes, self.total = out, cap, sizes, len(sizes)
        self.lock = threading.Lock()
        self.open, self.count, self.trimmed, self.skipped, self.short = [], 0, 0, [], []
        self.bytes_in = self.bytes_out = 0

    def create(self, filename):
        item = BufIO(filename, self.sizes.get(filename, 0), self)
        with self.lock:
            self.open.append(item)
        return item

    def finish_remaining(self):
        """Write anything not completed by size (empty files); flag any that came up short."""
        for item in list(self.open):
            if len(item.buf) != item.expected:
                self.short.append((item.name, len(item.buf), item.expected))
            self.finish(item)

    def finish(self, item):
        with self.lock:
            if item.done:
                return
            item.done = True
            self.open.remove(item)
            self._write(item)

    def _write(self, item):
        parts = item.name.replace("\\", "/").split("/")
        while parts and parts[0].lower() not in ASSET_ROOTS:
            parts = parts[1:]
        if len(parts) < 2:
            self.skipped.append(item.name)
            return
        data = bytes(item.buf)
        if parts[-1].lower().endswith(".dds"):
            data, dropped = trim_dds(data, self.cap)
            self.trimmed += dropped > 0
        self.out.writestr("/".join(parts), data)
        self.count += 1
        self.bytes_in += len(item.buf)
        self.bytes_out += len(data)
        if self.count % 500 == 0:
            print(f"{self.count}/{self.total} files, {self.bytes_out / 1e9:.2f} GB written", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("archive")
    ap.add_argument("output")
    ap.add_argument("--cap", type=int, required=True)
    ap.add_argument("--name", required=True)
    args = ap.parse_args()
    with py7zr.SevenZipFile(args.archive, "r") as z:
        sizes = {f.filename: f.uncompressed for f in z.list() if not f.is_directory}
    with zipfile.ZipFile(args.output, "x", zipfile.ZIP_DEFLATED, compresslevel=6, allowZip64=True) as out:
        out.writestr("androidmod.txt", f"name={args.name}\n")
        factory = RepackFactory(out, args.cap, sizes)
        with py7zr.SevenZipFile(args.archive, "r") as z:
            z.extractall(factory=factory)
        factory.finish_remaining()
    print(f"done: {factory.count}/{factory.total} files, {factory.trimmed} textures trimmed, "
          f"{factory.bytes_in / 1e9:.2f} GB -> {factory.bytes_out / 1e9:.2f} GB uncompressed")
    if factory.skipped:
        print("skipped (outside asset folders):", factory.skipped[:20], file=sys.stderr)
    if factory.short or factory.count + len(factory.skipped) != factory.total:
        sys.exit(f"INCOMPLETE: {factory.short[:10]} - delete {args.output}")


if __name__ == "__main__":
    main()
