#!/usr/bin/env python3
"""Append vanilla BSA textures larger than a cap to an Android mod ZIP, trimmed to that cap.

usage: add_vanilla_capped.py PACK.zip --cap 512 ARCHIVE.bsa [ARCHIVE.bsa ...]

Together with repack_textures.py this makes a "full" cap: no texture in the game exceeds --cap.
Textures already in the ZIP (the HD pack's replacements) are left alone, as are textures at or
below the cap and anything trim_dds can't trim safely (no mips, cubemaps, uncompressed formats).
"""
import argparse
import os
import struct
import sys
import zipfile
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from repack_textures import trim_dds  # noqa: E402


def bsa_files(path):
    """Yield (relative_path, read_fn) for each file in a Fallout 3 / New Vegas v104 BSA."""
    f = open(path, "rb")
    magic, version, folder_off, flags, folders, _files, _fnl, file_names_len, _ftype = \
        struct.unpack("<4sIIIIIIIi", f.read(36))
    if magic != b"BSA\0" or version != 104:
        raise SystemExit(f"{path}: not a v104 BSA")
    if not flags & 0x1 or not flags & 0x2:
        raise SystemExit(f"{path}: archive lacks directory or file names")
    compressed_default, embed_names = bool(flags & 0x4), bool(flags & 0x100)
    f.seek(folder_off)
    counts = [struct.unpack("<QII", f.read(16))[1] for _ in range(folders)]
    entries = []
    for count in counts:
        folder = f.read(f.read(1)[0]).rstrip(b"\0").decode("latin1").replace("\\", "/")
        for _ in range(count):
            _hash, size, offset = struct.unpack("<QII", f.read(16))
            entries.append((folder, size, offset))
    names = f.read(file_names_len).split(b"\0")

    def reader(size, offset):
        def read():
            compressed = compressed_default ^ bool(size & 0x40000000)
            length = size & 0x3FFFFFFF
            f.seek(offset)
            if embed_names:
                skip = f.read(1)[0]
                f.seek(skip, 1)
                length -= skip + 1
            if compressed:
                f.seek(4, 1)
                return zlib.decompress(f.read(length - 4))
            return f.read(length)
        return read

    for (folder, size, offset), name in zip(entries, names):
        yield folder + "/" + name.decode("latin1"), reader(size, offset)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("zip")
    ap.add_argument("bsas", nargs="+")
    ap.add_argument("--cap", type=int, required=True)
    args = ap.parse_args()
    added = considered = 0
    with zipfile.ZipFile(args.zip, "a", zipfile.ZIP_DEFLATED, compresslevel=6, allowZip64=True) as out:
        present = {n.lower() for n in out.namelist()}
        for bsa in args.bsas:
            for rel, read in bsa_files(bsa):
                lower = rel.lower()
                if not lower.endswith(".dds") or lower in present:
                    continue
                considered += 1
                data, dropped = trim_dds(read(), args.cap)
                if dropped:
                    out.writestr(rel, data)
                    present.add(lower)
                    added += 1
    print(f"{args.zip}: {considered} vanilla textures not in the pack, {added} trimmed to {args.cap} and added")


if __name__ == "__main__":
    main()
