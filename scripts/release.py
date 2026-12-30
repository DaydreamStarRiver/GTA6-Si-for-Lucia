"""Build the Core and Source archives. Explicit enumerations only. Public archives never include the private bank."""
from pathlib import Path
import argparse,hashlib,json,re,sys,zipfile
import runtime
ROOT=runtime.ROOT
VERSION='v1.0.3'
sys.path.insert(0,str(ROOT/'installer'))
import manage as m

READMES=['README.md','README_zh-CN.md']
PREVIEWS=['media/preview-outfit.jpg','media/preview-face.jpg']
DOCS=READMES+PREVIEWS+['BUILD.md','CHANGELOG.md','CREDITS.md','THIRD_PARTY_NOTICES.md',
                      'LICENSE','docs/FAQ.md','docs/RELEASE.md']
TOOLS=['Check-Si.cmd','installer/Check-SiPath.ps1']+['installer/'+n for n in ['si_importer.py','manage.py','patch_importer.py','Install-SiMod.ps1','Uninstall-SiMod.ps1',
                                'Toggle-SiVoice.ps1','Verify-Checksums.ps1']]
def hashes(files):
    return ''.join(m.sha(p)+'  '+n+'\n' for n,p in sorted(files.items()))

def archive(dest,files):
    with zipfile.ZipFile(dest,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as out:
        for name,p in sorted(files.items()):
            if isinstance(p,str): out.writestr(name,p)
            else: out.write(p,name)
    with zipfile.ZipFile(dest) as f:
        m.need(f.testzip() is None,'ZIP CRC failure')
        for name in READMES:
            refs=re.findall(r'!\[[^\]]*\]\(([^)]+)\)',f.read(name).decode('utf-8'))
            for ref in refs:
                if not ref.startswith(('http://','https://')):
                    m.need(ref in f.namelist() and f.getinfo(ref).file_size>0,
                           f'{name} references missing or empty image: {ref}')
    print(dest.name,dest.stat().st_size)

def pack(build,model,snapshot,dest):
    expected=json.loads((build/'built.json').read_text())
    m.need(set(expected)==set(m.CORE[:2]) and all(m.sha(build/n)==h for n,h in expected.items()),'Rebuild the binaries first')
    m.need(m.sha(model)=='b4fceb89179900acdfda9120f2b45e614e0a738b40049b31e1bc5965526de2c0','Unexpected character')
    files=json.loads((ROOT/'scripts/runtime-inputs.json').read_text())
    for n,h in files.items():
        m.need(m.sha(snapshot/'vodka'/n)==h and m.sha(build/'vodka'/n)==h if n not in
               ['crates/larp-core/src/policy.rs','crates/larp-gpu/build.rs'] else m.sha(snapshot/'vodka'/n)==h,'Source mismatch '+n)
    for dst,src in runtime.OVERLAY.items():
        m.need(m.sha(ROOT/'source'/src)==m.sha(build/'vodka'/dst),'Stale overlay '+src)
    m.need(json.loads((snapshot/'face-table.json').read_text())==json.loads(json.dumps(runtime.face_data((build/'vodka'/runtime.TABLE).read_bytes()))),'Face mismatch')
    core={n:build/n for n in expected}
    core.update({'Si.character':model,**{'importer/'+n:ROOT/'source/lucia-scenes'/n for n in m.PATCH}})
    docs={n:ROOT/n for n in DOCS+TOOLS}
    src=dict(docs)
    for n in ['scripts/runtime.py','scripts/runtime-inputs.json','scripts/character.py','scripts/release.py','scripts/Make-ReleaseZips.ps1',
              'source/si-face/SiFace.cpp','source/voice-tools/bank.py','tests/test_install.py',
              *['source/'+s for s in runtime.OVERLAY.values()],*['source/lucia-scenes/'+s for s in m.PATCH]]:
        src[n]=ROOT/n
    for n in files: src['snapshot/vodka/'+n]=snapshot/'vodka'/n
    src['snapshot/face-table.json']=snapshot/'face-table.json'
    dest.mkdir(parents=True,exist_ok=False)
    archive(dest/f'Si-Source-{VERSION}.zip',src)
    archive(dest/f'Si-Core-{VERSION}.zip',{**docs,**{'payload/core/'+n:p for n,p in core.items()},
                                             'payload/core/core.sha256':hashes(core)})
    (dest/'SHA256SUMS.txt').write_text(hashes({p.name:p for p in dest.glob('*.zip')}),encoding='ascii')

def private_manifest(folder):
    m.check_bank(folder)
    return hashes({n:folder/n for n in m.VOICE})

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ['build','model','snapshot','dest']:p.add_argument(name,type=Path)
    pack(**vars(p.parse_args()))
