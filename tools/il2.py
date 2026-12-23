"""Minimal reader for IL2CPP metadata v39 + arm64 libil2cpp.so: lists methods with addresses."""
import struct, sys
SEC = {"lit":0,"litdata":1,"string":2,"methods":5,"parameters":10,"fields":11,"typedefs":19,"images":20}

def load(meta, so):
    m = open(meta, "rb").read()
    h = struct.unpack_from("<95I", m, 0)
    assert h[0] == 0xFAB11BAF and h[1] == 39
    sec = {k: h[2+3*i:5+3*i] for k, i in SEC.items()}
    so_b = open(so, "rb").read()
    def s(i):
        o = sec["string"][0] + i
        return m[o:m.index(b"\0", o)].decode("utf8", "replace")
    # ELF: segments and relative relocations
    phoff, = struct.unpack_from("<Q", so_b, 32); phn, = struct.unpack_from("<H", so_b, 56)
    segs, dyn = [], {}
    for i in range(phn):
        t, fl, off, va, pa, fs, ms, al = struct.unpack_from("<IIQQQQQQ", so_b, phoff+56*i)
        if t == 1: segs.append((va, off, fs))
        if t == 2:
            for j in range(0, fs, 16):
                a, b = struct.unpack_from("<QQ", so_b, off+j); dyn.setdefault(a, b)
    def off(va):
        for v, o, f in segs:
            if v <= va < v+f: return va-v+o
    rel = {}
    if 7 in dyn:
        o = off(dyn[7])
        for r, info, add in struct.iter_unpack("<QQq", so_b[o:o+dyn[8]]):
            if info & 0xffffffff == 1027: rel[r] = add
    def ptr(va):
        return rel.get(va) or struct.unpack_from("<Q", so_b, off(va))[0]
    byval = {}
    for r, a in rel.items(): byval.setdefault(a, []).append(r)
    types = []
    o, sz, n = sec["typedefs"]
    for i in range(n):
        f = struct.unpack_from("<5iHI8i8HII", m, o+82*i)
        types.append(dict(name=s(f[0]), ns=s(f[1]), byval=f[2], decl=f[3], parent=f[4], fstart=f[7], mstart=f[8], mcount=f[15], fcount=f[17]))
    mo = sec["methods"][0]
    out = []
    io, isz, ic = sec["images"]
    for i in range(ic):
        raw = m[io+36*i:io+36*i+36]
        nm = s(struct.unpack_from("<i", raw)[0])
        ts, tc = struct.unpack_from("<HI", raw, 8)
        base = None
        p = -1
        while base is None:
            p = so_b.find(b"\0"+nm.encode()+b"\0", p+1)
            if p < 0: break
            va = next((v+p+1-o2 for v, o2, f in segs if o2 <= p+1 < o2+f), None)
            for r in byval.get(va, []):
                cnt = struct.unpack_from("<Q", so_b, off(r+8))[0]
                q = rel.get(r+16, 0)
                if 0 < cnt < 200000 and q and off(q) is not None and off(q+8*cnt-8) is not None: base = (q, cnt); break
        for ti in range(ts, ts+tc):
            t = types[ti]
            for mi in range(t["mstart"], t["mstart"]+t["mcount"]):
                name, dt, ret, rt, ps, gc, tok, fl, ifl, slot, pc = struct.unpack_from("<iHiIiHI4H", m, mo+32*mi)
                a = 0
                rid = tok & 0xffffff
                if base and base[1] >= rid > 0: a = rel.get(base[0]+8*(rid-1), 0)
                pn = [s(struct.unpack_from("<i", m, sec["parameters"][0]+12*(ps+k))[0]) for k in range(pc)]
                out.append((a, nm, (t["ns"]+"." if t["ns"] else "")+t["name"], s(name), pn))
    return m, so_b, sec, types, out, off

if __name__ == "__main__":
    *_, out, off = load(sys.argv[1], sys.argv[2])
    with open(sys.argv[3], "w", encoding="utf8") as f:
        for a, im, t, n, p in out: f.write(f"{a:#x}\t{im}\t{t}\t{n}({', '.join(p)})\n")
    print(len(out), sum(1 for x in out if x[0]))
