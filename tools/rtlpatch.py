"""Patch libil2cpp.so (arm64) of Angry Birds 2 26.8.1 so Hebrew reads right to left.

  rtlpatch.py <libil2cpp.so> <out.so> <bidi_arm64>

bidi_arm64 is the Go program in ../rtl built with
  GOOS=linux GOARCH=arm64 go build -gcflags=-B -o bidi_arm64 .
Its reorder functions are copied into the body of ArabicCultureStringAdapter,
which only runs for a language the game does not ship. Two hooks use them:
  * NGUIText.Print: the last stop of every NGUI label, after line wrapping.
    Gets the string in visual order.
  * TMP_Text.set_text / SetText: turns on TextMeshPro's own right-to-left
    layout and keeps numbers and Latin words readable inside it.
Three more hooks copy the text of speech bubbles and banners to a spare area
after the library's .bss, where ../android reads it aloud.
Every address is checked against the original instructions first.
"""
import struct
import sys

PRINT, PRINT_INSN = 0x9C93B28, 0xD10603FF          # sub sp, sp, #0x180
TMP_SITES = {"set_text": 0x9EBA368, "SetText1": 0x9EBF12C, "SetText2": 0x9EBF1B4}
TMP_INSN = 0xF81E0FFE                              # str x30, [sp, #-0x20]!
SET_RTL = 0x9EBA424                                # TMP_Text.set_isRightToLeftText
ALLOC = 0x8C5BF68                                  # String.FastAllocateString
CAVE, CAVE_END = 0x9104470, 0x91061F8              # ProcessSegment .. FlushLtrRun
BRK, SP, XZR = 0xD4200000, 31, 31
SPEECH = 0xB395900                                 # after .bss, inside its last page; also in Speaker.java
SPEAK = {"JumpIn": (0x4FC709C, 0x6DB933ED, 1), "ReloadText": (0x4FC72FC, 0xA9BF4FFE, 1),       # GUIAdvisorAnimator
         "Banner": (0x492BAB8, 0xA9BE57FE, 2)}     # GUIFlairBanner.PrepareMessage: (address, first instruction, kind)
FUNCS = ("tagEnd", "tagKind", "pair", "ltrRuns", "visual", "Bidi")


class Elf:
    def __init__(self, data):
        self.b = data
        off, = struct.unpack_from("<Q", data, 32)
        n, = struct.unpack_from("<H", data, 56)
        self.seg = [s for s in (struct.unpack_from("<IIQQQQQQ", data, off + 56 * i) for i in range(n)) if s[0] == 1]

    def off(self, va):
        for s in self.seg:
            if s[3] <= va < s[3] + s[5]:
                return va - s[3] + s[2]
        raise ValueError(hex(va))

    def word(self, va):
        return struct.unpack_from("<I", self.b, self.off(va))[0]

    def put(self, va, data):
        o = self.off(va)
        self.b[o:o + len(data)] = data


def go_code(path):
    """Machine code of the reorder functions and the offset of Bidi in it."""
    b = open(path, "rb").read()
    e = Elf(b)
    shoff, = struct.unpack_from("<Q", b, 40)
    shn, = struct.unpack_from("<H", b, 60)
    sh = [struct.unpack_from("<IIQQQQIIQQ", b, shoff + 64 * i) for i in range(shn)]
    sym = {}
    for s in sh:
        if s[1] == 2:
            names = sh[s[6]][4]
            for o in range(s[4], s[4] + s[5], 24):
                nm, _, _, _, val, size = struct.unpack_from("<IBBHQQ", b, o)
                name = b[names + nm:b.index(b"\0", names + nm)].decode()
                if name.startswith("main."):
                    sym[name[5:]] = (val, size)
    lo = min(sym[f][0] for f in FUNCS)
    hi = max(sum(sym[f]) for f in FUNCS)
    assert all(not lo <= v < hi for k, (v, _) in sym.items() if k not in FUNCS), "foreign code in between"
    code = b[e.off(lo):e.off(lo) + hi - lo]
    for i in range(0, len(code), 4):               # must be position independent
        w, = struct.unpack_from("<I", code, i)
        assert w & 0x1F000000 != 0x10000000, "adr/adrp in reorder code"
        assert w & 0x3B000000 != 0x18000000, "literal load in reorder code"
        if w >> 26 in (0x25, 0x05):
            d = ((w & 0x3FFFFFF) ^ 0x2000000) - 0x2000000
            assert 0 <= i + 4 * d < len(code), "call out of reorder code"
        assert w & 0x0E000000 != 0x0C000000 and w & 0x3C000000 != 0x3C000000, "vector code"
    return code, sym["Bidi"][0] - lo


class Asm:
    def __init__(self, base):
        self.base, self.items, self.labels = base, [], {}

    def label(self, n): self.labels[n] = self.base + 4 * len(self.items)
    def w(self, *words): self.items += words
    def rel(self, kind, target, reg=0): self.items.append((kind, target, reg))

    def assemble(self):
        out = []
        for i, it in enumerate(self.items):
            if not isinstance(it, int):
                kind, t, reg = it
                off = ((self.labels[t] if isinstance(t, str) else t) - self.base - 4 * i) // 4
                it = {"b": 0x14000000 | off & 0x3FFFFFF, "bl": 0x94000000 | off & 0x3FFFFFF,
                      "cbz": 0xB4000000 | (off & 0x7FFFF) << 5 | reg, "cbzw": 0x34000000 | (off & 0x7FFFF) << 5 | reg,
                      "b.lo": 0x54000003 | (off & 0x7FFFF) << 5, "b.hs": 0x54000002 | (off & 0x7FFFF) << 5}[kind]
            out.append(it)
        return b"".join(struct.pack("<I", x) for x in out)


def stp(a, b, off): return 0xA9000000 | ((off // 8) & 0x7F) << 15 | b << 10 | SP << 5 | a
def ldp(a, b, off): return 0xA9400000 | ((off // 8) & 0x7F) << 15 | b << 10 | SP << 5 | a
def push(n): return 0xA9800000 | ((-n // 8) & 0x7F) << 15 | 30 << 10 | SP << 5 | 29      # stp x29,x30,[sp,#-n]!
def pop(n): return 0xA8C00000 | ((n // 8) & 0x7F) << 15 | 30 << 10 | SP << 5 | 29
def str_x(t, off): return 0xF9000000 | (off // 8) << 10 | SP << 5 | t
def ldr_x(t, off): return 0xF9400000 | (off // 8) << 10 | SP << 5 | t
def mov(d, m): return 0xAA0003E0 | m << 16 | d
def movz(d, imm): return 0x52800000 | imm << 5 | d
def add(d, n, imm): return 0x91000000 | imm << 10 | n << 5 | d
DMB = 0xD5033BBF                                   # dmb ish
def str_w(t, n, off): return 0xB9000000 | (off // 4) << 10 | n << 5 | t
def ldr_w(t, n, off): return 0xB9400000 | (off // 4) << 10 | n << 5 | t


def build(code, bidi):
    a = Asm(CAVE + len(code))
    # fix(x0 = string, x1 = mode) -> x0: the same string, or a reordered copy if it has Hebrew
    a.label("fix")
    a.w(push(0x90))
    for i, r in enumerate((19, 21, 23, 25, 27)):
        a.w(stp(r, r + 1, 0x10 + 16 * i))
    a.w(stp(0, 1, 0x60))
    a.rel("cbz", "same", 0)
    a.w(ldr_w(8, 0, 0x10), add(9, 0, 0x14))
    a.label("scan")
    a.rel("cbzw", "same", 8)
    a.w(0x78402400 | 9 << 5 | 10,                  # ldrh w10, [x9], #2
        0x51000400 | 8 << 5 | 8,                   # sub w8, w8, #1
        0x51000000 | 0x5D0 << 10 | 10 << 5 | 10,   # sub w10, w10, #0x5d0
        0x7100001F | 0x1B << 10 | 10 << 5)         # cmp w10, #0x1b
    a.rel("b.lo", "hebrew")
    a.rel("b", "scan")
    a.label("hebrew")
    a.w(ldr_w(0, 0, 0x10), mov(1, XZR)); a.rel("bl", ALLOC); a.w(str_x(0, 0x70))
    a.w(ldr_x(0, 0x60), ldr_w(0, 0, 0x10), mov(1, XZR)); a.rel("bl", ALLOC); a.w(str_x(0, 0x78))
    a.w(ldr_x(0, 0x70), add(0, 0, 0x14), ldr_x(8, 0x60), add(1, 8, 0x14), ldr_x(2, 0x78), add(2, 2, 0x14),
        ldr_w(3, 8, 0x10), ldr_x(4, 0x68))
    a.w(0xD1000000 | 0x40 << 10 | SP << 5 | SP)    # Go callees spill their arguments into the caller's frame
    a.rel("bl", CAVE + bidi)
    a.w(add(SP, SP, 0x40))
    a.w(ldr_x(0, 0x70)); a.rel("b", "out")
    a.label("same")
    a.w(ldr_x(0, 0x60))
    a.label("out")
    for i, r in enumerate((19, 21, 23, 25, 27)):
        a.w(ldp(r, r + 1, 0x10 + 16 * i))
    a.w(pop(0x90), 0xD65F03C0)

    a.label("Print")
    a.w(push(0x30), stp(1, 2, 0x10), stp(3, 4, 0x20), movz(1, 1)); a.rel("bl", "fix")
    a.w(ldp(1, 2, 0x10), ldp(3, 4, 0x20), pop(0x30), PRINT_INSN); a.rel("b", PRINT + 4)

    a.label("tmp")                                 # x0 = label, x1 = text -> same, fixed
    a.w(push(0x30), stp(0, 1, 0x10), stp(2, 3, 0x20), mov(0, 1), movz(1, 0)); a.rel("bl", "fix")
    a.w(ldr_x(8, 0x18), str_x(0, 0x18), 0xEB00001F | 8 << 16 | 0 << 5,   # cmp x0, x8
        0x1A9F07E1, ldr_x(0, 0x10), mov(2, XZR))   # cset w1, ne
    a.rel("bl", SET_RTL)
    a.w(ldp(0, 1, 0x10), ldp(2, 3, 0x20), pop(0x30), 0xD65F03C0)
    for name, va in TMP_SITES.items():
        a.label(name)
        a.w(push(0x10)); a.rel("bl", "tmp"); a.w(pop(0x10), TMP_INSN); a.rel("b", va + 4)
    for name, (va, insn, kind) in SPEAK.items():   # x1 = text; only x9-x15 are touched
        a.label(name)
        a.rel("cbz", name + ".end", 1)
        a.w(ldr_w(9, 1, 0x10), 0x51000400 | 9 << 5 | 10,           # w10 = length - 1
            0x7100001F | 800 << 10 | 10 << 5)                      # cmp w10, #800
        a.rel("b.hs", name + ".end")
        pc = a.base + 4 * len(a.items); page = (SPEECH >> 12) - (pc >> 12)
        a.w(0x90000000 | (page & 3) << 29 | (page >> 2 & 0x7FFFF) << 5 | 11, add(11, 11, SPEECH & 0xFFF),   # adrp + add
            ldr_w(12, 11, 0), 0x11000400 | 12 << 5 | 12, str_w(12, 11, 0), DMB,    # sequence becomes odd
            movz(13, kind), str_w(13, 11, 4), str_w(9, 11, 8), add(14, 11, 12), add(15, 1, 0x14))
        a.label(name + ".copy")
        a.w(0x78402400 | 15 << 5 | 13, 0x78002400 | 14 << 5 | 13,  # ldrh w13, [x15], #2 ; strh w13, [x14], #2
            0x51000400 | 9 << 5 | 9)
        a.rel("cbzw", name + ".done", 9); a.rel("b", name + ".copy")
        a.label(name + ".done")
        a.w(DMB, 0x11000400 | 12 << 5 | 12, str_w(12, 11, 0))      # even again: ready
        a.label(name + ".end")
        a.w(insn); a.rel("b", va + 4)
    return a.assemble(), a.labels


def patch(so, bidi_path):
    e = Elf(bytearray(so))
    assert e.word(PRINT) == PRINT_INSN, "NGUIText.Print moved"
    for va in TMP_SITES.values():
        assert e.word(va) == TMP_INSN, "TMP_Text moved"
    for name, (va, insn, _) in SPEAK.items():
        assert e.word(va) == insn, name + " moved"
    bss = max(s[3] + s[6] for s in e.seg)
    assert bss <= SPEECH and SPEECH + 12 + 1600 <= -(-bss // 4096) * 4096, "no spare room after .bss"
    code, bidi = go_code(bidi_path)
    hooks, labels = build(code, bidi)
    blob = code + hooks
    room = CAVE_END - CAVE
    assert len(blob) <= room, (len(blob), room)
    e.put(CAVE, blob + struct.pack("<I", BRK) * ((room - len(blob)) // 4))
    for va, lab in [(PRINT, "Print")] + [(v, k) for k, v in TMP_SITES.items()] + [(v[0], k) for k, v in SPEAK.items()]:
        e.put(va, struct.pack("<I", 0x14000000 | (labels[lab] - va) // 4 & 0x3FFFFFF))
    return bytes(e.b), labels


if __name__ == "__main__":
    so, labels = patch(open(sys.argv[1], "rb").read(), sys.argv[3])
    open(sys.argv[2], "wb").write(so)
    print("patched", {k: hex(v) for k, v in labels.items() if k in ("fix", "Print", *TMP_SITES)})
