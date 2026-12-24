"""Offline installer. Manifest paths are compared to closed lists, never used as destinations."""
from pathlib import Path
import argparse, hashlib, json, os, re, shutil, stat, struct, subprocess, sys, tempfile

HERE=Path(__file__).resolve().parent
PATCH=['build.py','atlas.py','si_items.py.inc','lucia_scenes.py','lucia_scenes.json','si_eyes.py','LICENSE']
CORE=['vodka-si.exe','SiFace.asi','Si.character']+['importer/'+n for n in PATCH]
VOICE=['bank.json','bank.svm']+[f'part{i:03}.pack' for i in range(29)]
ZDD=['build.py','atlas.py','wardrobe.py','install.py','lucia_scenes.py','lucia_scenes.json','si_eyes.py']
CHAR='mods/Custom Characters'
CHAR_SHA='b4fceb89179900acdfda9120f2b45e614e0a738b40049b31e1bc5965526de2c0'
SLOTS={'core':CORE,'voice':VOICE}
def need(ok,reason):
    if not ok: raise ValueError(reason)
def sha(p):
    with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def plain(p):
    p=Path(os.path.abspath(p))
    for q in (p,*p.parents):
        try: info=q.lstat()
        except FileNotFoundError: continue
        need(not getattr(info,'st_file_attributes',0)&stat.FILE_ATTRIBUTE_REPARSE_POINT and not q.is_symlink(),'Link refused: '+str(q))
    return p
def read(p):
    return json.loads(plain(p).read_text('utf-8-sig'))
def digest(data):
    return hashlib.sha256(data).hexdigest()
def check_bank(folder):
    b=read(folder/'bank.json')
    idx=folder/'bank.svm'
    need(b['format']=='SIBANK03' and len(b['parts'])==29 and b['excluded']==0 and b['sha256']==sha(idx),'Invalid Priority01 metadata')
    with idx.open('rb') as f:
        fmt,count,rows=struct.unpack('<8sII',f.read(16))
        need(fmt==b'SIBANK03' and count==29 and 0<rows==b['records']<=6000000
             and idx.stat().st_size==16+count*8+rows*21,'Invalid SIBANK03 index')
        for i,part in enumerate(b['parts']):
            p=folder/VOICE[2+i]
            size,n=struct.unpack('<II',f.read(8))
            need(part['file']==p.name and p.stat().st_size==size==part['size'] and sha(p)==part['sha256'],'Wrong shard '+p.name)
            with p.open('rb') as source:
                need(source.read(12)==b'SIVOICE2'+struct.pack('<I',n),'Shard header '+p.name)

def verify(folder,group):
    folder=plain(folder)
    expected=SLOTS[group]
    lines=plain(folder/(group+'.sha256')).read_text('utf-8-sig').splitlines()
    hashes={}
    for line in lines:
        pair=re.fullmatch(r'([a-fA-F0-9]{64})  (.+)',line)
        need(pair and pair[2] in expected and pair[2] not in hashes,'Unexpected or duplicate checksum entry')
        hashes[pair[2]]=pair[1].lower()
    need(set(hashes)==set(expected),'Incomplete '+group+' manifest')
    for n in expected:
        p=plain(folder/n)
        need(p.is_file() and sha(p)==hashes[n],'Missing or damaged '+n)
    if group=='voice':
        need({p.name for p in folder.glob('*.pack')}==set(VOICE[2:]),'Unexpected shard set')
        check_bank(folder)
    else:
        need(hashes['Si.character']==CHAR_SHA,'Wrong SiFace04 character')
        for n in CORE[:2]:
            need(b'si_face_v4' in (folder/n).read_bytes(), 'Wrong build '+n)
    return hashes

def zdd_path(app):
    spec=read(app/CHAR/'loader/importer.json')
    places=plain(spec['places'])
    need(places.is_file() and places.parts[-3:]==('tools','characters','places.py'),'Invalid VicePeds importer path')
    vod=spec.get('env',{}).get('CHARACTERSWAP_VODKA')
    need(not vod or plain(vod)==app,'VicePeds points at another installation')
    root=places.parents[2]
    for n in ['tools/data/names.txt','tools/data/kits.json','importer/data/skeleton_female.json','external/vicerpf/target/release/vicerpf.exe']:
        need(plain(root/n).is_file(),'Missing Importer prerequisite: '+n)
    return plain(root/'tools/zdd')
def layout(app,z,group):
    if group=='voice': return {n:app/'SiVoice'/n for n in VOICE}
    return {'vodka-si.exe':app/'vodka-si.exe','SiFace.asi':app/'mods/SiFace.asi',
            'Si.character':app/CHAR/'Si.character',**{n:z/n for n in ZDD}}
def current(p):
    return sha(p) if plain(p).exists() else None

def write_record(folder,record):
    with tempfile.NamedTemporaryFile(mode='w',encoding='utf8',dir=folder,prefix='state.',suffix='.tmp',delete=False) as f:
        tmp=Path(f.name)
        try:
            json.dump(record,f,indent=2)
            f.flush()
            os.fsync(f.fileno())
            f.close()
            os.replace(tmp,folder/'state.json')
        finally: tmp.unlink(missing_ok=True)

def volume_anchor(p):
    p=plain(p)
    while not p.exists() and p!=p.parent: p=p.parent
    return p

def check_space(app,paths,sources,entries):
    volumes={}
    def add(target,size):
        anc=volume_anchor(target)
        key=os.path.splitdrive(str(anc))[0].upper() or str(anc)
        prev_anc,prev_bytes=volumes.get(key,(anc,0))
        volumes[key]=(prev_anc,prev_bytes+size)
    for name,path in paths.items():
        src=sources[name]
        add(path,len(src) if isinstance(src,bytes) else src.stat().st_size)
        if entries[name]['old'] is not None:
            add(app,path.stat().st_size)
    for key,(anc,needed) in volumes.items():
        need(shutil.disk_usage(anc).free>needed+8*1024*1024,'Insufficient free space on '+(key or str(anc)))

def install(app,z,group,payload,dry):
    folder=plain(app/('.si-'+group))
    need(not folder.exists(),'Existing installation or recovery data: '+str(folder))
    hashes=verify(payload,group)
    paths=layout(app,z,group)
    sources={n:payload/n for n in SLOTS[group]}
    if group=='core':
        for n in ['VicePeds.asi','ViceHook.dll','CustomCharacters.dll','vicerpf_mods.dll']:
            need(plain(app/'mods'/n).is_file(),'Missing dependency '+n)
        src=payload/'importer'
        sys.path.insert(0,str(HERE))
        import patch_importer
        patches=patch_importer.plan(z,src)
        sources.update(patches)
        hashes.update({name:digest(b) for name,b in patches.items()})
    else:
        need(plain(app/'vodka-si.exe').is_file() or dry,'Install core first')
    entries={}
    for name,path in paths.items():
        old=current(path)
        need(old is None or name in ZDD[:4],'Existing file, refusing overwrite: '+str(path))
        entries[name]={'old':old,'new':hashes[name]}
    record={'schema':1,'group':group,'root':str(app),'zdd':str(z),'files':entries,'phase':'prepared'}
    check_space(app,paths,sources,entries)
    print(group,'verified:',len(paths),'targets')
    if dry: return
    folder.mkdir()
    try:
        for name,path in paths.items():
            if entries[name]['old']:
                backup=folder/(name+'.orig')
                shutil.copy2(path,backup)
                need(sha(backup)==entries[name]['old'],'Backup changed '+name)
        write_record(folder,record)
        for name,path in paths.items():
            plain(path.parent).mkdir(parents=True,exist_ok=True)
            old=entries[name]['old']
            with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as output:
                tmp=Path(output.name)
                try:
                    src=sources[name]
                    if isinstance(src,bytes): output.write(src)
                    else:
                        with src.open('rb') as f: shutil.copyfileobj(f,output)
                    output.close()
                    need(sha(tmp)==entries[name]['new'] and current(path)==old,'File changed while installing '+name)
                    if old is None: os.rename(tmp,path)  # Windows fails if destination now exists
                    else: os.replace(tmp,path)
                finally: tmp.unlink(missing_ok=True)
        record['phase']='installed'
        write_record(folder,record)
    except BaseException:
        if (folder/'state.json').is_file(): uninstall(app,z,group,False,recovery=True)
        else:
            for n in paths: (folder/(n+'.orig')).unlink(missing_ok=True)
            (folder/'state.new').unlink(missing_ok=True)
            folder.rmdir()
        raise

def uninstall(app,z,group,dry,recovery=False):
    folder=plain(app/('.si-'+group))
    record=read(folder/'state.json')
    paths=layout(app,z,group)
    need(record['schema']==1 and record['group']==group and Path(record['root'])==app and record['zdd']==str(z)
         and set(record['files'])==set(paths),'Invalid installation record or importer moved')
    if group=='core' and not recovery:
        for n in ['places.txt','places-built.txt']:
            f=plain(app/CHAR/'loader'/n)
            if f.exists():
                need(not re.search(r'(?im)^lucia\s+si\.character\s*$',f.read_text('utf-8-sig')),'Restore original Lucia in VicePeds and wait for rebuild first')
    for name,path in paths.items():
        old=record['files'][name]['old']
        cur=current(path)
        need(cur in (old,record['files'][name]['new']),'Externally changed. Nothing removed: '+str(path))
        if cur!=old and old is not None:
            need(name in ZDD[:4] and current(folder/(name+'.orig'))==old,'Backup missing or modified '+name)
    if dry: return
    for name,path in reversed(list(paths.items())):
        entry=record['files'][name]
        if current(path)==entry['old']: continue
        need(current(path)==entry['new'],'Concurrent modification '+name)
        if entry['old']:
            with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f: tmp=Path(f.name)
            try:
                shutil.copy2(folder/(name+'.orig'),tmp)
                need(sha(tmp)==entry['old'],'Backup changed '+name)
                os.replace(tmp,path)
            finally: tmp.unlink(missing_ok=True)
        else: path.unlink()
    record['phase']='cleaning'
    write_record(folder,record)
    for name in paths:
        if record['files'][name]['old']: (folder/(name+'.orig')).unlink(missing_ok=True)
    (folder/'state.new').unlink(missing_ok=True)
    (folder/'state.json').unlink(missing_ok=True)
    if not any(folder.iterdir()): folder.rmdir()
    print('Restored',group)

def main():
    p=argparse.ArgumentParser()
    p.add_argument('action',choices=['install','uninstall','verify','check-installed-voice'])
    p.add_argument('--app',type=Path)
    p.add_argument('--payload',type=Path,default=HERE.parent/'payload')
    p.add_argument('--group',choices=['core','voice','auto'],default='auto')
    p.add_argument('--dry',action='store_true')
    a=p.parse_args()
    auto=a.group=='auto'
    if a.action=='verify':
        for group in (['core','voice'] if auto and (a.payload/'voice').exists() else ['core'] if auto else [a.group]):
            verify(a.payload/group,group)
        print('Checksums OK')
        return
    app=plain(a.app)
    need(plain(app/'vodka.exe').is_file(),'Specify the folder containing the original vodka.exe')
    if a.action=='check-installed-voice':
        bank=plain(app/'SiVoice')
        state=read(app/'.si-voice/state.json')
        need(state['phase']=='installed' and all(current(bank/n)==state['files'][n]['new'] for n in VOICE),'Incomplete local bank')
        check_bank(bank)
        return
    tasks=subprocess.check_output([str(Path(os.environ['SystemRoot'])/'System32/tasklist.exe'),'/fo','csv','/nh']).lower()
    need(b'"' in tasks and not re.search(rb'(?im)^"(vodka[^"]*|game_scarlett_master|customcharacters|vicepeds[^"]*)\.exe"',tasks),'Close the game, launcher and character builder')
    if a.action=='install':
        if a.group=='voice':
            need(plain(app/'vodka-si.exe').is_file() and plain(app/'.si-core/state.json').is_file(),'Core required')
        need(not any(a.payload.glob('*.pack')) and not (a.payload/'bank.svm').exists(),'Legacy mixed payload refused')
        groups=(['core','voice'] if (a.payload/'voice').exists() else ['core']) if auto else [a.group]
        z=zdd_path(app) if 'core' in groups else None
        for g in groups:
            install(app,z if g=='core' else None,g,a.payload/g,True)
        if not a.dry:
            done=[]
            try:
                for g in groups:
                    install(app,z if g=='core' else None,g,a.payload/g,False)
                    done.append(g)
            except BaseException:
                for g in reversed(done): uninstall(app,z if g=='core' else None,g,False,recovery=True)
                raise
    else:
        groups=[g for g in ['voice','core'] if (app/('.si-'+g)).exists()] if auto else [a.group]
        need(groups,'No Si installation records')
        z=zdd_path(app) if 'core' in groups else None
        for g in groups: uninstall(app,z if g=='core' else None,g,True)
        if not a.dry:
            for g in groups: uninstall(app,z if g=='core' else None,g,False)
    print('Dry run OK. No writes.' if a.dry else 'Done.')

if __name__=='__main__':
    try: main()
    except Exception as e:
        print('Si installer:',e,file=sys.stderr)
        sys.exit(1)
