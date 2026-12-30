"""Merge a verified standalone Si build and the optional DualRC02 files. Python 3.11+."""
from pathlib import Path
import json,sys,hashlib,zipfile,argparse
ROOT=Path(__file__).resolve().parents[2]
DUAL=ROOT/'dual'
sys.path.insert(0,str(ROOT/'installer/dual'))
import manage as m
WRAPPERS=['installer/si_importer.py','installer/Install-Dual.ps1','installer/Uninstall-Dual.ps1','installer/dual/manage.py','installer/dual/patch_importer.py','installer/dual/pair.py']
DOCS=['README.md','README_zh-CN.md','BUILD.md','CHANGELOG.md','CREDITS.md','THIRD_PARTY_NOTICES.md','docs/FAQ.md','docs/RELEASE.md','docs/DUAL.md']
VERSION='v1.0.3'
def package(solo,build,admin,dest):
    import runtime
    snap=DUAL/'snapshot'
    face,fp=runtime.verify_inputs(snap)
    for n,src in runtime.OVERLAY.items():
        m.need(m.sha(DUAL/'source'/src)==m.sha(build/'vodka'/n),'Stale dual overlay '+src)
    gpu=build/'vodka/crates/larp-gpu/src'
    m.need((gpu/'male.bin').read_bytes()==face and (gpu/'fp.bin').read_bytes()==(snap/'si-fp.bin').read_bytes()+fp,'Geometry drift')
    m.need(m.sha(gpu/'si.bin')==runtime.SI_INPUTS['si.bin'],'Wrong Si face')
    import pair
    blobs=json.loads((build/'built.json').read_bytes())
    m.need(set(blobs)==set(m.CORE[:6])-{'Si.character','AdminF.character'},'Build files')
    binary={n:build/n for n in blobs}
    for n,h in blobs.items():m.need(m.sha(binary[n])==h,n)
    binary.update({'importer/'+n:DUAL/'importer'/n for n in m.PATCH})
    checks={k:m.sha(p) for k,p in binary.items()}
    checks.update({'AdminF.character':m.CHAR_SHA,'Si.character':'b4fceb89179900acdfda9120f2b45e614e0a738b40049b31e1bc5965526de2c0'})
    manifest=''.join(h+'  '+n+'\n' for n,h in sorted(checks.items()))
    with zipfile.ZipFile(admin) as z:
        m.need(hashlib.sha256(z.read('payload/core/AdminF.character')).hexdigest()==m.CHAR_SHA,'Wrong AdminF')
    cross={n:ROOT/n for n in WRAPPERS+DOCS}
    src={**cross}
    for n in ['scripts/extend.py','scripts/runtime.py','scripts/runtime-inputs.json',
              *['source/'+n for n in runtime.OVERLAY.values()],
              'source/si-face/SiFace.cpp','source/endmin-face/HeadCam.cpp','source/endmin-face/Endmin.cpp','source/endmin-face/indices.h',
              *['importer/'+n for n in m.PATCH],
              *['snapshot/'+n for n in ['adminf-table.json','fp-table.json','si.bin','si-fp.bin']],
              *['snapshot/vodka/'+n for n in json.loads((DUAL/'scripts/runtime-inputs.json').read_bytes())]]:
        src['dual/'+n]=DUAL/n
    core={**cross,**{'payload/dual/'+n:p for n,p in binary.items()}}
    dest.mkdir(parents=True,exist_ok=False)
    for kind,files in [('Core',core),('Source',src)]:
        name=f'Si-{kind}-{VERSION}.zip'
        with zipfile.ZipFile(solo/name) as orig,zipfile.ZipFile(dest/name,'x',zipfile.ZIP_DEFLATED,compresslevel=6) as result:
            m.need(not any(n.startswith(('dual/','payload/dual/','installer/dual/')) for n in orig.namelist()),'Expected standalone base')
            for n in orig.namelist():
                if n not in files:result.writestr(n,orig.read(n))
            for n,p in sorted(files.items()):result.write(p,n)
            if kind=='Core':
                m.need(hashlib.sha256(orig.read('payload/core/Si.character')).hexdigest()==checks['Si.character'],'Wrong Si')
                result.writestr('payload/dual/core.sha256',manifest)
        with zipfile.ZipFile(dest/name) as z:m.need(not z.testzip() and len(z.namelist())==len(set(z.namelist())),'Archive integrity')
        print(name,(dest/name).stat().st_size)
    (dest/'SHA256SUMS.txt').write_text(''.join(m.sha(p)+'  '+p.name+'\n' for p in sorted(dest.glob('*.zip'))),encoding='ascii')
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    for name in ('solo','build','admin','dest'):ap.add_argument(name,type=Path)
    package(**vars(ap.parse_args()))
