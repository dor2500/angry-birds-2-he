import UnityPy,sys,collections,re
env=UnityPy.load(sys.argv[1])
c=collections.Counter()
for o in env.objects:
    c[o.type.name]+=1
    n=o.type.name
    if n in("TextAsset","Font"):
        d=o.read(); s=getattr(d,"m_Script",None); 
        print(n,o.assets_file.name,o.path_id,d.m_Name,o.byte_size, (s[:60].encode('utf8','replace') if n=="TextAsset" else ""))
    elif n=="MonoBehaviour":
        r=o.get_raw_data()
        nl=int.from_bytes(r[28:32],'little'); nm=r[32:32+nl][:60] if nl<200 else b''
        if o.byte_size>150000 or re.search(rb'SDF|I2Lang|[Ll]ocali[sz]ation|[Ff]allback',nm): print("MB",o.assets_file.name,o.path_id,nm,o.byte_size)
print(c.most_common(12))
