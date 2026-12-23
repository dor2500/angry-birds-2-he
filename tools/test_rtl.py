"""Run the patched hooks in an ARM64 CPU emulator. test_rtl.py <patched.so>"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8")
from unicorn import *
from unicorn.arm64_const import *
import rtlpatch as R
so = open(sys.argv[1], "rb").read(); e = R.Elf(so)
X = [globals()[f"UC_ARM64_REG_X{i}"] for i in range(31)]
def target(va):
    w = e.word(va); d = ((w & 0x3FFFFFF) ^ 0x2000000) - 0x2000000; return va + 4 * d
def call(site, s, this=None):
    uc = Uc(UC_ARCH_ARM64, UC_MODE_ARM)
    for va in {x & ~0xFFFF for x in (R.CAVE, R.CAVE_END, R.PRINT, R.SET_RTL, R.ALLOC, 0x9EBF12C)}:
        uc.mem_map(va, 0x10000); o = e.off(va); uc.mem_write(va, so[o:o + 0x10000])
    uc.mem_map(0x10000000, 0x200000); uc.mem_map(0x20000000, 0x100000)
    data = s.encode("utf-16le"); src = 0x10000000
    uc.mem_write(src + 0x10, struct.pack("<I", len(data) // 2) + data)
    st = {"heap": 0x10010000, "rtl": None, "ret": None}
    def hook(uc, a, size, _):
        if a == R.ALLOC:
            n = uc.reg_read(UC_ARM64_REG_X0) & 0xFFFFFFFF; p = st["heap"]; st["heap"] += 0x20 + 2 * n & ~7
            st["heap"] += 8; uc.mem_write(p + 0x10, struct.pack("<I", n))
            for r in range(1, 19): uc.reg_write(X[r], 0xDEAD)        # caller-saved registers die
            uc.reg_write(UC_ARM64_REG_X0, p); uc.reg_write(UC_ARM64_REG_PC, uc.reg_read(UC_ARM64_REG_X30))
        elif a == R.SET_RTL:
            st["rtl"] = uc.reg_read(UC_ARM64_REG_X1) & 1, uc.reg_read(UC_ARM64_REG_X0)
            for r in range(0, 19): uc.reg_write(X[r], 0xDEAD)
            uc.reg_write(UC_ARM64_REG_PC, uc.reg_read(UC_ARM64_REG_X30))
        elif a == site + 4: uc.emu_stop()
    uc.hook_add(UC_HOOK_CODE, hook)
    regs = {i: 0x1000 + i for i in range(31)}; k = 0 if site == R.PRINT else 1
    regs[k] = src
    for i, v in regs.items(): uc.reg_write(X[i], v)
    uc.reg_write(UC_ARM64_REG_SP, 0x20080000)
    try: uc.emu_start(site, 0, count=2000000)
    except UcError: print("fault at", hex(uc.reg_read(UC_ARM64_REG_PC)), "lr", hex(uc.reg_read(UC_ARM64_REG_X30))); raise
    assert uc.reg_read(UC_ARM64_REG_PC) == site + 4, "did not return"
    keep = [i for i in (*range(0, 5 if k == 0 else 4), *range(19, 31)) if i != k]
    for i in keep: assert uc.reg_read(X[i]) == regs[i], f"x{i} lost"
    assert uc.reg_read(UC_ARM64_REG_SP) == 0x20080000 - (0x180 if k == 0 else 0x20), "sp"
    p = uc.reg_read(X[k]); n, = struct.unpack("<I", uc.mem_read(p + 0x10, 4))
    if k: assert st["rtl"][1] == regs[0]
    return bytes(uc.mem_read(p + 0x14, 2 * n)).decode("utf-16le"), st["rtl"] and st["rtl"][0], p == src
ok = 0
for s, w in [("שלב 12!", "!12 בלש"), ("Play 12", "Play 12"), ("", ""), ("זה [ff0000]אדום[-] כאן\n(שתי) Angry Birds 2", "ןאכ [ff0000]םודא[-] הז\nAngry Birds 2 (יתש)")]:
    g = call(R.PRINT, s); assert g[0] == w, (g, w); assert g[2] == (s == w); ok += 1
for va in R.TMP_SITES.values():
    for s, w, r in [("שלב 12!", "שלב 21!", 1), ("Play 12", "Play 12", 0), ("", "", 0), ("<b>אב</b> 34% (ג)", "<b>אב</b> %43 )ג(", 1)]:
        g = call(va, s); assert g[:2] == (w, r), (g, w, r); ok += 1
print("ok", ok)
