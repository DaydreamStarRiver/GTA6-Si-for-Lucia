"""Exact known upstream files only. Compute replacement bytes without touching the importer."""
from pathlib import Path
import hashlib

BASES = {
    'build.py': ['c8407507fbd5378f85d9bb6c868e8344e83b4099e8ff1fc3fd3b40c0655ab31a'],
    'atlas.py': ['c0d6fd5fcfaeaddf5dd9863a88962ead39a37f13eb857c011578451900e0e7d7'],
    'wardrobe.py':['2bcfebb9ccf7d16c3fe8bc655d2a21d0dd59ca193c9a013eb2fa67ee4e860897',
                   '0b2b5aaaf8572bd98a616a35991ac33170baca8a715266986fce199874d48f21'],
    'install.py':['507e5b72388d9ef994a3f375c2bfee25083e0751d77d18cbe6cda67ecba7ecd3',
                  '2f566d8d8d290fed47afe0f92e5aa3e5c88979208d01bda408b1e82b5458a08c']
}
def replace(s,a,b):
    if s.count(a)!=1: raise ValueError('unexpected VicePeds source: '+a)
    return s.replace(a,b)

def plan(zdd,src):
    out={}
    for name,allowed in BASES.items():
        data=(zdd/name).read_text(encoding='utf-8-sig')
        digest=hashlib.sha256((data.rstrip()+'\n').encode() if name=='wardrobe.py' else data.encode()).hexdigest()
        if digest not in allowed and hashlib.sha256(data.encode()).hexdigest() not in allowed:
            raise ValueError('Unsupported or modified VicePeds file: '+name+' '+digest)
        if name=='wardrobe.py':
            data=replace(data,'def hide_target(xml_text, kits_json, shared, carrier=CARRIER, target="jason"):',
                         'def hide_target(xml_text, kits_json, shared, carrier=CARRIER, target="jason", si=False):')
            data=replace(data,'if worn.search(names.get(at, "")):',
                'if worn.search(names.get(at, "")) or (si and target == "lucia" and kid in SI_ITEMS and names.get(at) == SI_ITEMS[kid]):')
            data=replace(data,'if __name__ == "__main__":',(src/'si_items.py.inc').read_text('utf8')+'\n\nif __name__ == "__main__":')
        elif name=='install.py':
            data=replace(data,'("vodka.exe", "game_scarlett_master.exe")','("vodka.exe", "vodka-continued.exe", "vodka-dual.exe", "game_scarlett_master.exe")')
        else:
            data=(src/name).read_text('utf8')
        out[name]=data.encode()
    for name in ('lucia_scenes.json','lucia_scenes.py','si_eyes.py','endmin_scenes.py','jason_rules.json'):
        out[name]=(src/name).read_bytes()
    for name,b in out.items():
        if name.endswith('.py'): compile(b,name,'exec')
    return out
