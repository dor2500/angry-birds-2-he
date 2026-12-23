"""Disassemble methods with call names. dis.py methods.tsv lib.so addr [count]"""
import sys, struct, re
from capstone import *
M = {}
for l in open(sys.argv[1], encoding="utf8"):
    a, im, t, n = l.rstrip("\n").split("\t"); a = int(a, 16)
    if a: M.setdefault(a, t + "::" + n)
b = open(sys.argv[2], "rb").read()
phoff, = struct.unpack_from("<Q", b, 32); phn, = struct.unpack_from("<H", b, 56)
segs = [struct.unpack_from("<IIQQQQQQ", b, phoff+56*i) for i in range(phn)]
def off(v):
    for s in segs:
        if s[0] == 1 and s[3] <= v < s[3]+s[5]: return v-s[3]+s[2]
md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
for arg in sys.argv[3:]:
    a, _, c = arg.partition(":"); a = int(a, 16); c = int(c or 60)
    print("==", hex(a), M.get(a)); o = off(a)
    for i in md.disasm(b[o:o+4*c], a):
        x = ""
        m = re.search(r"#(0x[0-9a-f]+)$", i.op_str)
        if m and i.mnemonic in ("bl", "b"): x = M.get(int(m[1], 16), "")
        if i.address != a and i.address in M: print("-- next", M[i.address]); break
        print(f"{i.address:x} {i.mnemonic} {i.op_str}  {x}")
