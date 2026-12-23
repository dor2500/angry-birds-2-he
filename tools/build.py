"""Build the Hebrew APKs from your own copy of the game.

  build.py <folder with the game's split APKs> <work folder> [--so-patch file.py ...]

Reads:  base.apk, split_UnityDataAssetPack.apk, split_config.arm64_v8a.apk
Writes: <work>/out/<same names>, unsigned. Sign them with your own key.
"""
import argparse
import csv
import glob
import importlib.util
import io
import json
import os
import re
import subprocess
import sys
import zipfile

import UnityPy

import bmfont
import hebfont
import manifest
import rtlpatch
try:
    import characters
except ImportError:
    characters = None

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
LOCA = 24                                     # "Localization" CSV in sharedassets0.assets
FONTS = {("sharedassets0.assets", 25): 8, ("sharedassets2.assets", 42): 0,      # (file, id): slant
         ("resources.assets", 9987): 0, ("resources.assets", 9988): 8, ("resources.assets", 9989): 0,
         ("resources.assets", 9991): 8, ("resources.assets", 9992): 8, ("resources.assets", 9993): 0,
         ("resources.assets", 9994): 8, ("resources.assets", 9996): 0}
WEIGHT = {9992: 600, 9993: 600}
STATUS, EN, PROOF = 2, 5, 6                              # CSV columns


def translations():
    he = {}
    for f in glob.glob(os.path.join(ROOT, "translations", "he_*.txt")):
        for line in open(f, encoding="utf-8"):
            if line.strip():
                k, _, v = line.rstrip("\n").partition("|")
                he[int(k)] = v.replace("⏎", "\n")
    return he


def translate_csv(text):
    """Strings are numbered by first appearance, so no game text is needed here."""
    he, ids = translations(), {}
    rows = list(csv.reader(io.StringIO(text, newline="")))
    n = 0
    for r in rows[1:]:
        if r[STATUS] == "Removed" or not re.search("[A-Za-z]", r[EN]):
            continue
        i = ids.setdefault(r[EN], len(ids))
        r[EN] = he[i]
        if r[PROOF].strip():
            r[PROOF] = he[i]
        n += 1
    assert len(ids) == len(he), (len(ids), len(he), "another game version?")
    out = io.StringIO(newline="")
    csv.writer(out, lineterminator="\n").writerows(rows)
    print(f"  {n} rows translated")
    return out.getvalue()


def patch_bundle(src, dst, edit=None):
    env = UnityPy.load(src)
    for o in env.objects:
        key = (o.assets_file.name, o.path_id)
        if o.type.name == "Font" and key in FONTS:
            f = o.read()
            d = hebfont.add_hebrew(bytes(f.m_FontData), WEIGHT.get(o.path_id, 900), slant=FONTS[key])
            f.m_FontData = list(d) if isinstance(f.m_FontData, list) else d
            f.save(); print("  font", f.m_Name)
        elif o.type.name == "TextAsset" and key == ("sharedassets0.assets", LOCA):
            t = o.read(); assert t.m_Name == "Localization"
            t.m_Script = translate_csv(t.m_Script); t.save()
    if edit:
        edit(env)
    open(dst, "wb").write(env.file.save(packer="original"))


def rezip(src_apk, dst_apk, replace, extra=()):
    with zipfile.ZipFile(src_apk) as zi, zipfile.ZipFile(dst_apk, "w") as zo:
        for info in zi.infolist():
            n = info.filename
            if n.startswith("META-INF/") and n.upper().endswith((".SF", ".RSA", ".EC", ".DSA", "MANIFEST.MF")):
                continue
            z = zipfile.ZipInfo(n, date_time=info.date_time)
            z.compress_type, z.external_attr = info.compress_type, info.external_attr
            zo.writestr(z, open(replace[n], "rb").read() if n in replace else zi.read(n), compresslevel=5)
        for n, path in extra:
            assert n not in zi.namelist(), n
            zo.write(path, n)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("game"); ap.add_argument("work")
    ap.add_argument("--so-patch", action="append", default=[], help="python file with patch(bytes) -> bytes")
    ap.add_argument("--only", default="base,data,lib")
    a = ap.parse_args()
    tmp, out = os.path.join(a.work, "tmp"), os.path.join(a.work, "out")
    os.makedirs(tmp, exist_ok=True); os.makedirs(out, exist_ok=True)

    def take(apk, name):
        p = os.path.join(tmp, os.path.basename(name) + ".orig")
        if not os.path.exists(p):
            with zipfile.ZipFile(os.path.join(a.game, apk)) as z:
                open(p, "wb").write(z.read(name))
        return p, p[:-5]

    if "base" in a.only:
        n = "assets/bin/Data/data.unity3d"
        s, d = take("base.apk", n); print("base"); patch_bundle(s, d)
        ms, m = take("base.apk", "AndroidManifest.xml")
        open(m, "wb").write(manifest.patch(open(ms, "rb").read()))
        rezip(os.path.join(a.game, "base.apk"), os.path.join(out, "base.apk"), {n: d, "AndroidManifest.xml": m},
              [("classes8.dex", os.path.join(ROOT, "android", "classes.dex"))])
    if "data" in a.only:
        n, apk = "assets/bin/Data/datapack.unity3d", "split_UnityDataAssetPack.apk"
        s, d = take(apk, n); print("data")

        def edit(env):
            bmfont.apply(env)
            if characters:
                characters.apply(env)
        patch_bundle(s, d, edit)
        rezip(os.path.join(a.game, apk), os.path.join(out, apk), {n: d})
    if "lib" in a.only:
        n, apk = "lib/arm64-v8a/libil2cpp.so", "split_config.arm64_v8a.apk"
        s, d = take(apk, n); print("lib")
        bidi = os.path.join(tmp, "bidi_arm64")
        subprocess.run(["go", "build", "-gcflags=-B", "-o", os.path.abspath(bidi), "."], check=True,
                       cwd=os.path.join(ROOT, "rtl"), env={**os.environ, "GOOS": "linux", "GOARCH": "arm64"})
        so, _ = rtlpatch.patch(open(s, "rb").read(), bidi)
        for p in a.so_patch:
            spec = importlib.util.spec_from_file_location("sopatch", p); m = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(m); so = m.patch(so)
        open(d, "wb").write(so)
        rezip(os.path.join(a.game, apk), os.path.join(out, apk), {n: d})
    print("done ->", out)


if __name__ == "__main__":
    main()
