"""Prepare a source snapshot or rebuild it in an empty output directory. Python 3.11+."""
import argparse, hashlib, json, os, shutil, struct, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OVERLAY = {
    'apps/larp/agility.def':'vodka/agility.def',
    'apps/larp/src/main.rs':'vodka/main.rs',
    'crates/larp-gpu/src/pieces.rs':'vodka/pieces.rs',
    'crates/larp-gpu/src/si.rs':'larp-gpu/si.rs',
    **{'crates/larp-opus/src/'+n:'larp-opus/'+n for n in ('lib.rs','si_bank.rs','si_voice.rs')},
    'crates/larp-opus/examples/voice_replay.rs':'larp-opus/voice_replay.rs'
}
TABLE = 'crates/larp-gpu/src/si.bin'
def sha(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def check(ok, why):
    if not ok:
        raise ValueError(why)

def face_data(data):
    pos = 0
    out = []
    for budget in (2061488,877804,1419812,1419812):
        vertices,start,n = struct.unpack_from('<III',data,pos)
        pos += 12
        check(0 < n <= vertices and start+8*vertices <= budget, 'invalid face mesh')
        stream = data[pos:pos+8*vertices]
        pos += len(stream)
        rows = list(struct.iter_unpack('<I12f',data[pos:pos+n*52]))
        check(len(rows)==n and sorted(set(r[0] for r in rows))==[r[0] for r in rows]
              and rows[-1][0]<vertices, 'bad morph rows')
        pos += n*52
        out.append(dict(offset=start,stream=stream.hex(),deltas=rows))
    check(pos==len(data),'unexpected face data')
    return out

def prepare(base, table, dest):
    dest.mkdir(parents=True, exist_ok=False)
    files = json.loads((ROOT/'scripts/runtime-inputs.json').read_text())
    for name,digest in files.items():
        orig = base/name
        check(sha(orig)==digest,'unexpected baseline: '+name)
        to = dest/'vodka'/name
        to.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(orig,to)
    check(sha(table)=='30b3d5150ac2868ca3bcba9259330cf22b653421af7938449f2725255e5b0923','wrong SiFace04 input')
    (dest/'face-table.json').write_text(json.dumps(face_data(table.read_bytes()),allow_nan=False),encoding='ascii')
    print('Source snapshot:',len(files),'base files, 4 face streams')

def run_build(snapshot, sdk, out, offline, jobs):
    out.mkdir(parents=True,exist_ok=False)
    tree = out/'vodka'
    shutil.copytree(snapshot/'vodka',tree)
    for dst,src in OVERLAY.items():
        (tree/dst).parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(ROOT/'source'/src,tree/dst)
    # Resolve the workspace marker at runtime. Never compile the maintainer's absolute
    # checkout into the shipping EXE. Keep the ancestor check on each destination.
    policy=tree/'crates/larp-core/src/policy.rs'
    text=policy.read_text(encoding='utf8')
    old='Path::new(env!("CARGO_MANIFEST_DIR")).join("..").join("..")'
    check(text.count(old)==1, 'policy drift')
    policy.write_text(text.replace(old, """std::env::current_exe().ok().and_then(|exe| {
        exe.ancestors().find(|p| p.join(ROOT_MARKER).is_file()).map(Path::to_path_buf)
    }).unwrap_or_default()""").replace('// crates/larp-core -> workspace root','// Discover a checkout around this executable, if present.'), encoding='utf8')
    with (tree/TABLE).open('xb') as f:
        for mesh in json.loads((snapshot/'face-table.json').read_text('ascii')):
            stream = bytes.fromhex(mesh['stream'])
            rows = mesh['deltas']
            f.write(struct.pack('<III',len(stream)//8,mesh['offset'],len(rows)))
            f.write(stream)
            for row in rows:
                f.write(struct.pack('<I12f',*row))
    check(sha(tree/TABLE)=='30b3d5150ac2868ca3bcba9259330cf22b653421af7938449f2725255e5b0923','face table mismatch')
    env = os.environ.copy()
    home = Path(env.get('CARGO_HOME',Path.home()/'.cargo')).resolve()
    maps = [(home,'/cargo'),(out,'/build'),(ROOT,'/si'),(Path.home(),'/user')]
    flags = ['--remap-path-prefix='+str(p)+'='+s for p,s in reversed(maps)]
    env.update(CARGO_ENCODED_RUSTFLAGS='\x1f'.join(flags),CARGO_TARGET_DIR=str(out/'target'),
        VODKA_BUILD_ID='e71f45ab-SiFace04-RC1',CARGO_PROFILE_RELEASE_DEBUG='0',
        CARGO_PROFILE_RELEASE_STRIP='symbols', CARGO_PROFILE_RELEASE_CODEGEN_UNITS='16',
        CARGO_PROFILE_RELEASE_LTO='off',CFLAGS=' '.join('-ffile-prefix-map='+str(p)+'='+s for p,s in maps if ' ' not in str(p)))
    env['CXXFLAGS']=env['CFLAGS']
    # Link the MinGW support libraries into this executable only, without
    # replacing the player's or launcher's copies of any DLLs.
    gpu=tree/'crates/larp-gpu/build.rs'
    s=gpu.read_text('utf8')
    check(s.count('.cpp(true)')==1,'GPU build drift')
    s=s.replace('.cpp(true)', '.cpp(true).cpp_link_stdlib(None)')
    gpu.write_text(s.replace('build.compile("larp_d3d12ma");', """build.compile("larp_d3d12ma");
    for lib in ["stdc++","winpthread"] {
        let out = std::process::Command::new("g++").arg(format!("-print-file-name=lib{lib}.a")).output().unwrap();
        let full = String::from_utf8(out.stdout).unwrap();
        let dir = std::path::Path::new(full.trim()).parent().unwrap();
        println!("cargo:rustc-link-search=native={}",dir.display());
        println!("cargo:rustc-link-lib=static={lib}");
    }"""),encoding="utf8")
    face = out/'SiFace.asi'
    subprocess.run(['g++','-std=c++20','-O2','-shared','-s','-static','-static-libgcc','-static-libstdc++',
        '-I',sdk/'inc',ROOT/'source/si-face/SiFace.cpp',sdk/'lib/ViceHook.lib','-o',face],check=True,env=env)
    subprocess.run(['cargo','build','--release','--locked','-p','larp','--bin','vodka','-j',str(jobs)]
        +(['--offline'] if offline else []),cwd=tree,env=env,check=True)
    runtime = out/'vodka-si.exe'
    shutil.copyfile(out/'target/release/vodka.exe',runtime)
    for p in (face,runtime):
        data=p.read_bytes().lower()
        for path in [home,out,ROOT,Path.home(),sdk]:
            for sep in ('/','\\'):
                needle=str(path).lower().replace('\\',sep)
                for enc in ('utf8','utf-16-le'):
                    check(needle.encode(enc) not in data,'build path remains in '+p.name)
        print(p.name,sha(p))
    (out/'built.json').write_text(json.dumps({p.name:sha(p) for p in (face,runtime)}))

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    sub=parser.add_subparsers(dest='mode', required=True)
    prep=sub.add_parser('prepare')
    for arg in ['base','table','dest']: prep.add_argument(arg,type=Path)
    build=sub.add_parser('build')
    for arg in ['snapshot','sdk','out']: build.add_argument(arg,type=Path)
    build.add_argument('--offline',action='store_true')
    build.add_argument('-j',dest='jobs',type=int,default=8)
    args=vars(parser.parse_args())
    mode=args.pop('mode')
    (prepare if mode=='prepare' else run_build)(**{k:v.resolve() if isinstance(v,Path) else v for k,v in args.items()})

