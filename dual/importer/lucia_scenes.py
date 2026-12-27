"""LuciaLab scene coverage, 1.0.2.1. Keep the item catalogue intact; edit only actor-owned outfit members."""
from pathlib import Path
import json,re,tempfile
RULES=json.loads(Path(__file__).with_name('lucia_scenes.json').read_text('utf8'))
OUTFIT=re.compile(r'(?ms)^        <Item type="_0x(F795E8BA|A9D57751)">\n          <_0x65121749>0x([A-F0-9]{8})</_0x65121749>.*?^        </Item>$')
MEMBER=re.compile(r'(<Item type="_0x67E54CB2">\s+<_0x65121749>0x)([A-F0-9]{8})(</_0x65121749>\s+<_0x3EADDCD7>)([^<]+)(</_0x3EADDCD7>)')
MAPS=('41ACF8EB','EAD733FC','D689B17F','9D1000D8')
def require(ok,reason):
    if not ok: raise ValueError("Lucia scene guard: "+reason)
def fields(m):
    return [re.findall('<_0x'+x+' hex="1">([0-9a-f]{16})<',m)[0] for x in MAPS]
def patch(text,carrier,local):
    seen=set()
    def one(m):
        ty,k=m.groups(); s=m[0]
        if k in RULES:
            require(ty=='A9D57751' and k not in seen,'outfit '+k)
            old,new=RULES[k]
            ids=[x[2] for x in MEMBER.finditer(s)]
            require(ids.count(old)==1 and new not in ids,'member '+k)
            def change(x):
                if x[2]!=old:return x[0]
                return x[1]+new+x[3]+'Base'+x[5]
            seen.add(k)
            return MEMBER.sub(change,s)
        # The standalone legacy set has no ordinary base outfit, so retain its two slots.
        if k in ('C28615A3','7C9DFC52','409EED4B'):
            head=k=='C28615A3'
            require(ty=='F795E8BA' and k not in seen,'legacy '+k)
            require(fields(s)[0]==('2e437e99dd8d3a1d' if head else '44c2641695663d66'),'variant '+k)
            for tag,val in zip(MAPS,['0'*16]*4 if head else carrier):
                s,n=re.subn('(<_0x'+tag+' hex="1">)[0-9a-f]{16}<',lambda x:x[1]+val+'<',s)
                require(n==1,'map '+k)
            seen.add(k)
        return s
    result=OUTFIT.sub(one,text)
    require(seen==set(RULES)|{'C28615A3','7C9DFC52','409EED4B'},'missing entries '+str(len(seen)))
    return result
def process(world,actor,shared=None):
    require(len(RULES)==110,'profile')
    want={'CFCE184C','DAF6AC13','D5C94F6B'}
    found={m[2]:m[0] for m in OUTFIT.finditer(world) if m[2] in want}
    require(set(found)==want,'missing wardrobe links')
    for k,p in [('DAF6AC13','CFCE184C'),('D5C94F6B','88A9469C')]:
        require('<_0x080EEC39>0x'+p+'<' in found[k],k+' is not redirected')
    if shared is not None:
        require(not shared.intersection(set(RULES)|{'C28615A3','7C9DFC52','409EED4B'}),'shared entry')
    carrier=fields(found['CFCE184C'])
    require(carrier[0]=='4b861486ffd95cba' and carrier[1]=='6bc24b5b3e710d12','missing custom images')
    return patch(world,carrier,False),patch(actor,carrier,True)
def isolate_lucia_eyes(actor):
    """Detach only the eye child in Lucia's own file. A second character uses the global child."""
    children=[m for m in OUTFIT.finditer(actor) if m[2]=='DDE93772']
    require(len(children)==1 and children[0][1]=='F795E8BA','unexpected Lucia eye child')
    child=children[0]
    parent='<_0x080EEC39>0xC850C527</_0x080EEC39>'
    require(child[0].count(parent)==1 and child[0].count('<_0x080EEC39>')==1,'unexpected Lucia eye parent')
    body=child[0].replace(parent,parent.replace('C850C527','00000000'))
    return actor[:child.start()]+body+actor[child.end():]

def integrate(v,mod,world,shared,outfits):
    entry=outfits+'/player_story000_00.zkit'
    with tempfile.TemporaryDirectory() as temp:
        v.run('convert','-o',temp,entry)
        actor=next(Path(temp).rglob('player_story000_00.zkit.xml')).read_text('utf8')
    world,actor=process(world,actor,shared)
    from si_eyes import eye_variant
    world,actor=eye_variant(world),isolate_lucia_eyes(eye_variant(actor))
    dest=Path(mod)/(entry+'.xml')
    require(not dest.with_suffix('').exists(),'conflicting raw actor file')
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_text(actor,encoding='utf8',newline='\n')
    print('LuciaLab: 107 extra outfits, 3 duplicate slots removed, legacy set remapped')
    return world
