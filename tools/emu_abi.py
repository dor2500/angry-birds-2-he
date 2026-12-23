"""Test copy only: the x86 emulator's ARM translator lacks SEVL/WFE; replace them by NOP. Usage: emu_abi.py in.apk out.apk [libil2cpp.so]"""
import sys, zipfile, struct
src, dst = sys.argv[1:3]
over = open(sys.argv[3], "rb").read() if len(sys.argv) > 3 else None
def fix(b):
    b = bytearray(b); n = 0
    for w in (0xD50320BF, 0xD503205F):
        k = struct.pack("<I", w); p = b.find(k)
        while p >= 0:
            if p % 4 == 0: b[p:p+4] = struct.pack("<I", 0xD503201F); n += 1
            p = b.find(k, p+4 if p % 4 == 0 else p+1)
    return bytes(b), n
with zipfile.ZipFile(src) as zi, zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED, compresslevel=1) as zo:
    for i in zi.infolist():
        if i.filename.startswith("META-INF/") or i.filename.endswith("usym.so"): continue
        d = zi.read(i)
        if i.filename.endswith("libil2cpp.so") and over: d = over
        if i.filename.endswith(".so"):
            d, n = fix(d)
            if n: print(i.filename, n)
        zo.writestr(i.filename, d)
