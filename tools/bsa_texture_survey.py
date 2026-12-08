#!/usr/bin/env python3
"""Report DDS dimensions inside Fallout 3 / New Vegas BSA (v104) archives without extracting them.

usage: bsa_texture_survey.py ARCHIVE.bsa [...]
"""
import collections
import struct
import sys
import zlib


def dds_dims(head):
    if len(head) < 32 or head[:4] != b"DDS ":
        return None
    height, width = struct.unpack_from("<II", head, 12)
    return width, height


def survey(path, hist, sizes):
    with open(path, "rb") as f:
        magic, version, folder_off, flags, folders, files, folder_names_len, file_names_len, _ftype = \
            struct.unpack("<4sIIIIIIIi", f.read(36))
        if magic != b"BSA\0" or version != 104:
            raise SystemExit(f"{path}: not a v104 BSA")
        compressed_default = bool(flags & 0x4)
        embed_names = bool(flags & 0x100)
        f.seek(folder_off)
        counts = [struct.unpack("<QII", f.read(16))[1] for _ in range(folders)]
        records = []
        for count in counts:
            name_len = f.read(1)[0]
            f.seek(name_len, 1)  # folder name (bstring with null)
            for _ in range(count):
                _hash, size, offset = struct.unpack("<QII", f.read(16))
                records.append((size, offset))
        for size, offset in records:
            compressed = compressed_default ^ bool(size & 0x40000000)
            size &= 0x3FFFFFFF
            f.seek(offset)
            if embed_names:
                skip = f.read(1)[0]
                f.seek(skip, 1)
                size -= skip + 1
            if compressed:
                f.seek(4, 1)  # original size
                head = zlib.decompressobj().decompress(f.read(min(size - 4, 4096)), 128)
            else:
                head = f.read(128)
            dims = dds_dims(head)
            if dims:
                side = max(dims)
                hist[side] += 1
                sizes[side] += size


def main():
    hist, sizes = collections.Counter(), collections.Counter()
    for path in sys.argv[1:]:
        survey(path, hist, sizes)
    total = sum(hist.values())
    print(f"{total} textures")
    for side in sorted(hist):
        print(f"{side:5d} px: {hist[side]:6d} ({100 * hist[side] / total:4.1f}%)  {sizes[side] / 1e9:5.2f} GB in archive")


if __name__ == "__main__":
    main()
