"""Add Hebrew letters from Rubik (OFL) to one of the game's fonts, in memory."""
import io
import math
import os
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.pens.ttGlyphPen import TTGlyphPen

RUBIK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fonts", "Rubik.ttf")
CHARS = [*range(0x5D0, 0x5EB), 0x5BE, 0x5F3, 0x5F4, 0x20AA]
EXTRA = [ord(c) for c in "…–—’“”•©%+#&*/=<>[]{}|~^_@\\"]   # added only where the game's font lacks them
_cache = {}


def rubik(weight):
    if weight not in _cache:
        _cache[weight] = instantiateVariableFont(TTFont(RUBIK), {"wght": weight})
    return _cache[weight]


def add_hebrew(data, weight=900, height=0.88, slant=0):
    """height: letter height relative to the font's capitals; slant in degrees."""
    f = TTFont(io.BytesIO(data))
    src = rubik(weight)
    have, scm = f.getBestCmap(), src.getBestCmap()
    todo = [c for c in CHARS + EXTRA if c not in have and c in scm]
    if not todo:
        return data
    gs, sgs = f.getGlyphSet(), src.getGlyphSet()
    from fontTools.pens.boundsPen import BoundsPen
    def top(g, n):
        p = BoundsPen(g); g[n].draw(p); return p.bounds[3]
    k = top(gs, have[ord("H")]) * height / top(sgs, scm[0x5D4])
    shear = math.tan(math.radians(slant))
    order = list(f.getGlyphOrder())
    cff = "CFF " in f
    if cff:
        td = f["CFF "].cff.topDictIndex[0]
        cs, priv = td.CharStrings, td.Private
        nominal, default = getattr(priv, "nominalWidthX", 0), getattr(priv, "defaultWidthX", 0)
    new = {}
    for c in todo:
        name = "heb%04X" % c
        w = round(src["hmtx"][scm[c]][0] * k)
        rec = DecomposingRecordingPen(sgs); sgs[scm[c]].draw(rec)
        if cff:
            pen = T2CharStringPen(w - nominal if w != default else None, None)
            rec.replay(TransformPen(pen, (k, 0, shear * k, k, 0, 0)))
            ch = pen.getCharString(priv, td.GlobalSubrs)
            cs.charStringsIndex.append(ch)
            cs.charStrings[name] = len(cs.charStringsIndex) - 1
            if name not in td.charset:
                td.charset.append(name)
            bp = BoundsPen(None); rec.replay(TransformPen(bp, (k, 0, shear * k, k, 0, 0)))
            lsb = round(bp.bounds[0]) if bp.bounds else 0
        else:
            pen = TTGlyphPen(None)
            rec.replay(TransformPen(pen, (k, 0, shear * k, k, 0, 0)))
            g = pen.glyph(); g.recalcBounds(None)
            f["glyf"].glyphs[name] = g
            lsb = getattr(g, "xMin", 0)
            if "gvar" in f:
                f["gvar"].variations[name] = []
        f["hmtx"].metrics[name] = (w, lsb)
        if "vmtx" in f:
            f["vmtx"].metrics[name] = (f["head"].unitsPerEm, 0)
        order.append(name); new[c] = name
    f.setGlyphOrder(order)
    if not cff:
        f["glyf"].setGlyphOrder(order)
    f["maxp"].numGlyphs = len(order)
    for t in f["cmap"].tables:
        if t.isUnicode() and t.format in (4, 12):
            t.cmap.update({c: n for c, n in new.items()})
    for t in ("HVAR", "DSIG", "hdmx", "VDMX", "LTSH"):
        if t in f:
            del f[t]
    if f["post"].formatType == 2.0:
        f["post"].formatType = 3.0
    out = io.BytesIO(); f.save(out)
    back = TTFont(io.BytesIO(out.getvalue()))       # re-read: every glyph must draw
    cm, g = back.getBestCmap(), back.getGlyphSet()
    for c in new:
        p = BoundsPen(g); g[cm[c]].draw(p)
        assert p.bounds, hex(c)
    for c in have:
        assert cm[c] == have[c] or cff or c in cm, hex(c)
    return out.getvalue()
