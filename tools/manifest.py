"""manifest.py : small edits in a binary AndroidManifest.xml.

* the Application class becomes abhebrew.App (android/)
* two entries of the package list the game may see (other Rovio games) become the Google and Samsung
  voice engines, because Android hides them from an app that does not list them
Strings are only replaced by shorter ones, in place, so nothing else moves.
"""
import struct

EDITS = {"androidx.multidex.MultiDexApplication": "abhebrew.App",
         "com.rovio.angrybirdstransformers": "com.google.android.tts", "com.rovio.smalltownmurders": "com.samsung.SMT"}


def patch(xml):
    b = bytearray(xml); left = dict(EDITS); p = 8
    t, hs, size, count, styles, flags, start, _ = struct.unpack_from("<HHIIIIII", b, p)
    assert t == 1, "string pool expected"
    for off in struct.unpack_from(f"<{count}I", b, p + hs):
        q = p + start + off
        if flags & 0x100:                              # utf-8: length in characters, length in bytes, text, 0
            if b[q] & 0x80 or b[q + 1] & 0x80: continue
            n, a, enc = b[q + 1], q + 2, "utf-8"
        else:
            n = struct.unpack_from("<H", b, q)[0]
            if n & 0x8000: continue
            n, a, enc = 2 * n, q + 2, "utf-16-le"
        new = left.pop(b[a:a + n].decode(enc, "replace"), None)
        if new is None: continue
        d = new.encode(enc); assert len(d) <= n
        b[a:a + n] = d + bytes(n - len(d))
        if flags & 0x100: b[q] = b[q + 1] = len(d)
        else: struct.pack_into("<H", b, q, len(new))
    assert not left, left
    return bytes(b)
