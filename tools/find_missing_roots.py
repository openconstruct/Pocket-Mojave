#!/usr/bin/env python3
"""Find function entry points that the recompiler's analysis missed.

usage: find_missing_roots.py FalloutNV.exe TABLE_C OUT.txt

Scans .data/.rdata for 32-bit values pointing into .text at 16-byte-aligned addresses
right after padding or a return (how MSVC lays out functions), skipping addresses already
translated (listed in a previous build's generated/table.c). Each candidate is then
disassembled with Capstone and kept only if it decodes as ordinary user-mode code that
reaches a return or jump before running into padding: MSVC also places data tables in
.text, and those decode as garbage (I/O, privileged or invalid instructions).
"""
import re
import struct
import sys

import capstone

BAD_MNEMONICS = {
    "in", "out", "insb", "insw", "insd", "outsb", "outsw", "outsd", "hlt", "cli", "sti",
    "into", "iretd", "iret", "bound", "arpl", "les", "lds", "lgdt", "lidt", "lldt", "ltr",
    "sgdt", "sidt", "sldt", "str", "lmsw", "smsw", "clts", "invd", "wbinvd", "rdmsr", "wrmsr",
    "salc", "aaa", "aas", "aad", "aam", "daa", "das", "retf", "lcall", "ljmp", "icebp", "int1",
}
TERMINATORS = {"ret", "jmp"}


def sections(binary):
    pe = struct.unpack_from("<I", binary, 0x3C)[0]
    base = struct.unpack_from("<I", binary, pe + 52)[0]
    count = struct.unpack_from("<H", binary, pe + 6)[0]
    optional = struct.unpack_from("<H", binary, pe + 20)[0]
    result = {}
    for i in range(count):
        o = pe + 24 + optional + 40 * i
        name = binary[o:o + 8].rstrip(b"\0").decode("latin1")
        vsize, va, rsize, raw = struct.unpack_from("<IIII", binary, o + 8)
        result[name] = (base + va, vsize, raw, rsize)
    return result


def looks_like_code(md, binary, text, address, limit=400):
    tva, _tvs, traw, trs = text
    offset = traw + address - tva
    window = binary[offset:min(offset + 4096, traw + trs)]
    count = 0
    zero_adds = 0
    for insn in md.disasm(window, address):
        count += 1
        if insn.mnemonic in BAD_MNEMONICS:
            return False
        if insn.mnemonic == "int" and insn.op_str != "3":
            return False
        if insn.mnemonic == "int3":  # ran into padding before any terminator
            return False
        if insn.bytes == b"\x00\x00":  # 'add byte ptr [eax], al': zero-filled data
            zero_adds += 1
            if zero_adds >= 2:
                return False
        if insn.mnemonic in TERMINATORS:
            return True
        if count >= limit:
            return True
    return False  # undecodable bytes stopped the sweep


def main(exe, table_c, out):
    binary = open(exe, "rb").read()
    translated = {int(x, 16) for x in re.findall(r"\bg_([0-9a-fA-F]{6,8})\b", open(table_c).read())}
    secs = sections(binary)
    text = secs[".text"]
    tva, tvs, traw, _ = text

    def aligned_after_padding(p):
        o = traw + p - tva
        if p % 16:
            return False
        prev = binary[o - 1]
        return (prev in (0xCC, 0xC3) or (binary[o - 3] == 0xC2 and prev == 0)) and binary[o] not in (0xCC, 0x00)

    candidates = set()
    for name, (va, vs, raw, rs) in secs.items():
        if name == ".text" or name.startswith((".rsrc", ".reloc")):
            continue
        for off in range(raw, raw + rs - 3, 4):
            p = struct.unpack_from("<I", binary, off)[0]
            if tva <= p < tva + tvs and p not in translated and aligned_after_padding(p):
                candidates.add(p)
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    kept = sorted(p for p in candidates if looks_like_code(md, binary, text, p))
    with open(out, "w") as f:
        f.write("# Function pointers in data sections missed by analysis (find_missing_roots.py)\n")
        f.writelines("0x%X\n" % p for p in kept)
    print(f"{len(translated)} translated; {len(candidates)} aligned candidates; {len(kept)} decode as code -> {out}")


if __name__ == "__main__":
    main(*sys.argv[1:])
