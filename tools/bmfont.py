"""Draw Hebrew letters into the game's NGUI bitmap fonts (UIFont + texture)."""
import io
import math
import struct

from PIL import Image, ImageFont, ImageDraw

import hebfont

# UIFont object in resources.assets: (weight, slant)
FONTS = {295078: (800, 0), 298530: (900, 8), 299059: (800, 8), 301164: (800, 8), 303812: (900, 8), 373281: (500, 0)}
SS = 4                                               # supersampling
PAD = 2


def parse(raw):
    p = 28
    n, = struct.unpack_from("<i", raw, p); p += 4 + ((n + 3) & ~3)
    mat, = struct.unpack_from("<q", raw, p + 4)
    head = p + 28                                    # size, base, width, height
    p = head + 16
    n, = struct.unpack_from("<i", raw, p); p += 4 + ((n + 3) & ~3)
    count_at = p
    n, = struct.unpack_from("<i", raw, p); p += 4
    glyphs = {}
    for _ in range(n):
        g = struct.unpack_from("<9i", raw, p); p += 36
        k, = struct.unpack_from("<i", raw, p); p += 4 + 4 * k
        glyphs[g[0]] = g[1:]
    return mat, head, count_at, p, glyphs


def draw(ch, ttf, px, slant):
    """-> alpha image, left bearing, rise above the baseline, advance (all in pixels)."""
    f = ImageFont.truetype(io.BytesIO(ttf), px * SS)
    x0, y0, x1, y1 = f.getbbox(ch, anchor="ls")
    t = math.tan(math.radians(slant))
    m = (PAD + 2) * SS
    left = min(x0, x0 - math.floor(t * y1)); right = max(x1, x1 - math.floor(t * y0)) + SS
    left = (left // SS) * SS - m; top = (y0 // SS) * SS - m
    w = -(-(right + m - left) // SS) * SS; h = -(-(y1 + m - top) // SS) * SS
    big = Image.new("L", (w, h)); ImageDraw.Draw(big).text((-left, -top), ch, 255, f, anchor="ls")
    # x_src = x + t * (y - baseline)
    big = big.transform((w, h), Image.AFFINE, (1, t, t * top, 0, 1, 0), Image.BICUBIC)
    im = big.resize((w // SS, h // SS), Image.LANCZOS)
    b = im.point(lambda v: 255 if v > 3 else 0).getbbox()
    b = (max(b[0] - PAD, 0), max(b[1] - PAD, 0), min(b[2] + PAD, im.width), min(b[3] + PAD, im.height))
    return im.crop(b), left // SS + b[0], -(top // SS + b[1]), round(f.getlength(ch) / SS)


def apply(env):
    objs = {(o.assets_file.name, o.path_id): o for o in env.objects}
    for pid, (weight, slant) in FONTS.items():
        o = objs[("resources.assets", pid)]
        raw = o.get_raw_data()
        mat, head, count_at, end, glyphs = parse(raw)
        size, base, tw, th = struct.unpack_from("<4i", raw, head)
        H = glyphs[ord("H")]
        cap = objs_cap(H, glyphs)
        baseline = H[5] + H[3] - cap[1]
        buf = io.BytesIO(); hebfont.rubik(weight).save(buf); ttf = buf.getvalue()
        probe = ImageFont.truetype(io.BytesIO(ttf), 1000).getbbox("ה", anchor="ls")
        px = round(cap[0] * 0.9 / (-probe[1] / 1000))
        todo = [c for c in hebfont.CHARS + hebfont.EXTRA if c not in glyphs]
        x = y = 0; row = 0; placed = []
        for c in todo:
            im, lsb, rise, adv = draw(chr(c), ttf, px, slant)
            if x + im.width > tw:
                x, y, row = 0, y + row, 0
            placed.append((c, im, x, y, lsb, rise, adv)); x += im.width; row = max(row, im.height)
        extra = -(-(y + row) // 32) * 32
        m = objs[("resources.assets", mat)].read_typetree()
        tid = dict(m["m_SavedProperties"]["m_TexEnvs"])["_MainTex"]["m_Texture"]["m_PathID"]
        tex = objs[("resources.assets", tid)].read()
        old = tex.image.convert("RGBA")
        assert old.size == (tw, th)
        new = Image.new("RGBA", (tw, th + extra), (255, 255, 255, 0)); new.paste(old, (0, 0))
        add = b""
        for c, im, gx, gy, lsb, rise, adv in placed:
            g = Image.new("RGBA", im.size, (255, 255, 255, 0)); g.putalpha(im); new.paste(g, (gx, th + gy))
            add += struct.pack("<10i", c, gx, th + gy, im.width, im.height, lsb, baseline - rise, adv, 15, 0)
        mips = tex.m_MipCount
        tex.set_image(new, target_format=4, mipmap_count=mips)          # RGBA32
        tex.m_Width, tex.m_Height, tex.m_MipCount = tw, th + extra, mips
        tex.save()
        raw = bytearray(raw)
        struct.pack_into("<i", raw, head + 12, th + extra)
        struct.pack_into("<i", raw, count_at, len(glyphs) + len(placed))
        raw[end:end] = add
        o.set_raw_data(bytes(raw))
        print(f"  bitmap font {tex.m_Name}: {len(placed)} letters, {px}px, +{extra} rows")


def objs_cap(H, glyphs):
    """(cap height, padding below the letter) - the italic sheets have a margin around each letter."""
    pad = PAD if H[4] < 0 else 0
    return H[3] - 2 * pad, pad
