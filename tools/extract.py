import zipfile,sys,os
src,out=sys.argv[1:3]
for apk,pre in(("base.apk",("assets/bin/","AndroidManifest.xml","resources.arsc")),("split_UnityDataAssetPack.apk",("assets/",)),("split_config.arm64_v8a.apk",("lib/arm64-v8a/libil2cpp.so",))):
    d=os.path.join(out,apk[:-4])
    with zipfile.ZipFile(os.path.join(src,apk)) as z:
        for n in z.namelist():
            if n.startswith(pre): z.extract(n,d)
