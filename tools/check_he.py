"""Check translations: missing/duplicate ids, placeholders, \\n markers, tags, untranslated."""
import sys, json, re, glob, os
sys.stdout.reconfigure(encoding='utf-8')
here=os.path.dirname(os.path.abspath(__file__))
en=json.load(open(sys.argv[1],encoding='utf-8'))
he={};bad=0
for f in sorted(glob.glob(os.path.join(here,'..','translations','he_*.txt'))):
    for n,l in enumerate(open(f,encoding='utf-8').read().split('\n'),1):
        if not l: continue
        k,s,v=l.partition('|')
        if not s or not k.isdigit(): print('FORMAT',f,n,l);bad+=1;continue
        if int(k) in he: print('DUP',k);bad+=1
        he[int(k)]=v
miss=[i for i in range(len(en)) if i not in he]
print(len(en),'strings',len(he),'translated','missing',miss[:40])
def sig(p,s): return sorted(re.findall(p,s))
cnt={}
for i,e in enumerate(en):
    if i not in he: continue
    h=he[i].replace('⏎','\n'); 
    for name,p in (('PH',r'\{[^}\]]*[}\]]'),('NL',r'\\n'),('RNL','\n'),('TAG',r'<[^>]+>|\[[0-9a-fA-F]{6}\]|\[-\]')):
        a,b=sig(p,e),sig(p,h)
        if a!=b:
            cnt[name]=cnt.get(name,0)+1; print(name,i,repr(e)[:110],'=>',repr(h)[:110])
    if not re.search('[א-ת]',h) and re.search('[A-Za-z]{3}',e): cnt['NOHEB']=cnt.get('NOHEB',0)+1; print('NOHEB',i,repr(e)[:70],'=>',repr(h)[:50])
print(cnt,'format/dup',bad)
