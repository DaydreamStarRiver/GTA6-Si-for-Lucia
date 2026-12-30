"""Windows RC tests. Only synthetic fixtures in fresh temporary directories."""
import hashlib, json, os, shutil, struct, sys, tempfile, unittest
from collections import namedtuple
from pathlib import Path
from unittest.mock import patch

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'installer'))
import manage as m
import patch_importer as pi

DiskUsage=namedtuple('usage','total used free')

def put(p,data):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_bytes(data)

def sign(p,files,manifest='voice.sha256'):
    (p/manifest).write_text(''.join(m.sha(p/n)+'  '+n+'\n' for n in files),encoding='utf8')

def fixture(p):
    parts=[]
    block=struct.pack('<8sI',b'SIVOICE2',1)+struct.pack('<HHHHI',0,8,0,0,1)+bytes(8)
    for n in m.VOICE[2:]:
        put(p/n,block)
        parts.append(dict(file=n,size=len(block),sha256=m.sha(p/n)))
    put(p/'bank.svm',struct.pack('<8sII',b'SIBANK03',29,1)+struct.pack('<II',len(block),1)*29+bytes(21))
    put(p/'bank.json',json.dumps(dict(parts=parts,sha256=m.sha(p/'bank.svm'),format='SIBANK03',records=1,excluded=0)).encode())
    sign(p,m.VOICE)

SYNTH_ZDD={
    'build.py':b'# stock build\n',
    'atlas.py':b'# stock atlas\n',
    'wardrobe.py':(
        b'CARRIER = "default"\n'
        b'def hide_target(xml_text, kits_json, shared, carrier=CARRIER, target="jason"):\n'
        b'    if worn.search(names.get(at, "")):\n'
        b'        return True\n'
        b'    return False\n'
        b'if __name__ == "__main__":\n'
        b'    pass\n'
    ),
    'install.py':b'PROCS = ("vodka.exe", "game_scarlett_master.exe")\n',
}

def core_fixture(app,zdd,payload):
    put(app/'vodka.exe',b'stock-vodka')
    for dep in ['VicePeds.asi','ViceHook.dll','CustomCharacters.dll','vicerpf_mods.dll']:
        put(app/'mods'/dep,b'dep')
    imp_root=zdd.parents[1]
    places=imp_root/'tools/characters/places.py'
    put(places,b'# places\n')
    for req in ['tools/data/names.txt','tools/data/kits.json','importer/data/skeleton_female.json','external/vicerpf/target/release/vicerpf.exe']:
        put(imp_root/req,b'req')
    put(app/m.CHAR/'loader/importer.json',json.dumps({'places':str(places),'env':{'CHARACTERSWAP_VODKA':str(app)}}).encode())
    for name,data in SYNTH_ZDD.items():
        put(zdd/name,data)
    put(payload/'vodka-si.exe',b'PE\0\0si_face_v4 runtime')
    put(payload/'SiFace.asi',b'PE\0\0si_face_v4 plugin')
    put(payload/'Si.character',b'synthetic-si-character-v4')
    (payload/'importer').mkdir(parents=True,exist_ok=True)
    for name in m.PATCH:
        shutil.copy2(root/'source/lucia-scenes'/name,payload/'importer'/name)
    sign(payload,m.CORE,'core.sha256')
    bases={name:[m.digest(data)] for name,data in SYNTH_ZDD.items()}
    return m.sha(payload/'Si.character'),bases

class VoiceInstall(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='Si RC Voice ')
        self.addCleanup(self.tmp.cleanup)
        self.app=Path(self.tmp.name)/'App'
        put(self.app/'vodka.exe',b'original')
        put(self.app/'vodka-si.exe',b'runtime')
        self.p=Path(self.tmp.name)/'payload/voice'
        fixture(self.p)
    def install(self):
        m.install(self.app,None,'voice',self.p,False)
    def test_complete(self):
        self.install()
        extra=self.app/'SiVoice/keep.me'
        put(extra,b'my settings')
        m.uninstall(self.app,None,'voice',False)
        self.assertEqual(extra.read_bytes(),b'my settings')
        self.assertEqual((self.app/'vodka.exe').read_bytes(),b'original')
    def test_dry_partial(self):
        for n in m.VOICE[3:]: (self.p/n).unlink()
        sign(self.p,m.VOICE[:3])
        with self.assertRaises(ValueError):m.install(self.app,None,'voice',self.p,True)
        self.assertFalse((self.app/'SiVoice').exists())
    def test_tamper(self):
        put(self.p/'part028.pack',b'broken')
        with self.assertRaises(ValueError):self.install()
    def test_invalid_index(self):
        put(self.p/'bank.svm',b'SIBANK03')
        sign(self.p,m.VOICE)
        with self.assertRaises(ValueError):self.install()
    def test_traversal(self):
        with (self.p/'voice.sha256').open('a') as f: f.write('0'*64+'  ../other\n')
        with self.assertRaises(ValueError):self.install()
    def test_missing_manifest(self):
        (self.p/'voice.sha256').unlink()
        with self.assertRaises(FileNotFoundError):self.install()
    def test_duplicate(self):
        sign(self.p,m.VOICE+['bank.svm'])
        with self.assertRaises(ValueError):self.install()
    def test_refuse_user_files(self):
        f=self.app/'SiVoice/part024.pack'
        put(f,b'keep')
        with self.assertRaises(ValueError):self.install()
        self.assertEqual(f.read_bytes(),b'keep')
        self.assertFalse((self.app/'.si-voice').exists())
    def test_rollback(self):
        orig=os.rename
        def fail(a,b):
            if Path(b).name=='part002.pack': raise OSError('injected write failure')
            return orig(a,b)
        with patch.object(os,'rename',fail):
            with self.assertRaisesRegex(OSError,'injected'):self.install()
        self.assertFalse((self.app/'.si-voice').exists())
        self.assertFalse(list((self.app/'SiVoice').iterdir()))
    def test_modified(self):
        self.install()
        put(self.app/'SiVoice/part013.pack',b'external')
        with self.assertRaises(ValueError):m.uninstall(self.app,None,'voice',False)
        self.assertTrue((self.app/'SiVoice/part028.pack').exists())

class CoreInstall(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='Si RC Core ')
        self.addCleanup(self.tmp.cleanup)
        base=Path(self.tmp.name)
        self.app=base/'App'
        self.zdd=base/'Importer/tools/zdd'
        self.p=base/'payload/core'
        self.char_sha,self.bases=core_fixture(self.app,self.zdd,self.p)
    def run_core(self,fn,*args,**kw):
        with patch.object(m,'CHAR_SHA',self.char_sha), patch.object(pi,'BASES',self.bases):
            return fn(*args,**kw)
    def test_missing_importer_gives_setup_steps_without_writes(self):
        config = self.app / m.CHAR / 'loader/importer.json'
        config.unlink()
        config.parent.rmdir()
        argv = ['manage.py', 'install', '--app', str(self.app), '--dry']
        with patch.object(sys, 'argv', argv), patch.object(m.subprocess, 'check_output', return_value=b'"idle.exe"'):
            with self.assertRaises(m.ImporterSetupError) as error:
                m.main()
        message = str(error.exception)
        for hint in ('Missing importer.json', 'python -m pip install pillow', 'VODKA folder', 'Found'):
            self.assertIn(hint, message)
        self.assertNotIn(str(self.app), message)
        self.assertFalse(config.parent.exists())
        self.assertFalse((self.app / '.si-core').exists())

    def test_importer_config_diagnostics(self):
        config = self.app / m.CHAR / 'loader/importer.json'
        original = json.loads(config.read_bytes())
        places = original['places']
        wrong = {'CHARACTERSWAP_VODKA': str(self.app.parent / 'Old VODKA')}
        for data, reason in [
            (b'{', 'Invalid JSON'),
            (b'\xff', 'Invalid JSON'),
            (b'[]', 'places path'),
            (b'{}', 'places path'),
            (json.dumps(dict(places=places, env=[])).encode(), 'Invalid env'),
            (json.dumps(dict(places=places, env=wrong)).encode(), 'another VODKA'),
            (json.dumps(dict(places=str(self.app / 'tools/characters/places.py'))).encode(), 'places.py'),
        ]:
            with self.subTest(reason=reason, data=data):
                config.write_bytes(data)
                with self.assertRaisesRegex(m.ImporterSetupError, reason):
                    m.zdd_path(self.app)
                self.assertEqual(config.read_bytes(), data)
        config.write_text(json.dumps(original), encoding='utf-8-sig')
        self.assertEqual(m.zdd_path(self.app), self.zdd.resolve())

    def test_continued_directory(self):
        stock=self.app/'vodka.exe'
        continued=self.app/'vodka-continued.exe'
        stock.rename(continued)
        argv=['manage.py','install','--app',str(self.app),'--payload',str(self.p.parent),'--group','core','--dry']
        with patch.object(sys,'argv',argv), patch.object(m.subprocess,'check_output',return_value=b'"idle.exe"'):
            self.run_core(m.main)
            self.assertFalse((self.app/'.si-core').exists())
            continued.rename(self.app/'vodka-continued-launcher.exe')
            with self.assertRaisesRegex(ValueError,'vodka-continued'):
                self.run_core(m.main)
    def test_preflight_rejects_other_installation_records(self):
        for name in (".dual-core", ".endmin-core"):
            with self.subTest(name=name):
                folder = self.app / name
                folder.mkdir()
                with self.assertRaisesRegex(ValueError, "Conflicting character installation"):
                    m.install(self.app, self.zdd, "core", self.p, True)
                folder.rmdir()

    def test_busy_importer_lock_and_release(self):
        import msvcrt
        spec=self.app/m.CHAR/'loader/importer.json'
        meta=json.loads(spec.read_bytes())
        root=self.app.parent/'work with spaces'
        meta['env']['CHARACTERSWAP_WORK']=str(root)
        spec.write_text(json.dumps(meta),encoding="utf8")
        with m.importer_lock(self.app,self.zdd,True):
            self.assertFalse(root.exists())
        root.mkdir()
        with (root/'lock').open('a') as other:
            msvcrt.locking(other.fileno(),msvcrt.LK_NBLCK,1)
            for dry in (True,False):
                with self.assertRaisesRegex(ValueError,'Importer busy'):
                    with m.importer_lock(self.app,self.zdd,dry):
                        self.fail('busy lock acquired')
        with m.importer_lock(self.app,self.zdd,False):
            with self.assertRaisesRegex(ValueError,'Importer busy'):
                with m.importer_lock(self.app,self.zdd,True):
                    self.fail('lost exclusive lock')
        with m.importer_lock(self.app,self.zdd,True):
            pass

    def test_renamed_and_repacked_character_blocks_uninstall(self):
        self.run_core(m.install,self.app,self.zdd,'core',self.p,False)
        root=self.app/m.CHAR
        alias=root/'Renamed model.character'
        original=root/'Si.character'
        put(alias,original.read_bytes())
        for place in ('places.txt','places-built.txt'):
            flag=root/'loader'/place
            put(flag,b'lucia\tRenamed model.character\r\n')
            with self.assertRaisesRegex(ValueError,'Restore original'):
                m.uninstall(self.app,self.zdd,'core',False)
            self.assertTrue(original.is_file())
            flag.unlink()
        meta=b'{"id":"Si"}'
        put(alias,b'GTA6CHAR'+bytes(4)+len(meta).to_bytes(4,"little")+meta)
        work=m.work_dir(self.app,self.zdd)
        put(work/'places.json',json.dumps({'lucia':{'file':alias.name}}).encode())
        with self.assertRaisesRegex(ValueError,'Restore original'):
            m.uninstall(self.app,self.zdd,'core',True)
        put(work/'places.json',b'{}')
        put(work/'installed.json',b'{"installed":{"slots":{"lucia":{"name":"Si (own proportions)"}}}}')
        with self.assertRaisesRegex(ValueError,'Restore original'):
            m.uninstall(self.app,self.zdd,'core',True)
        put(work/'installed.json',b'{"installed":null}')
        m.uninstall(self.app,self.zdd,'core',False)
        self.assertTrue(alias.exists())

    def test_core_dry_install_and_uninstall(self):
        self.assertEqual(m.zdd_path(self.app),self.zdd.resolve())
        self.run_core(m.install,self.app,self.zdd,'core',self.p,True)
        self.assertFalse((self.app/'vodka-si.exe').exists())
        self.assertFalse((self.app/'.si-core').exists())
        self.run_core(m.install,self.app,self.zdd,'core',self.p,False)
        self.assertEqual((self.app/'vodka.exe').read_bytes(),b'stock-vodka')
        self.assertTrue((self.app/'vodka-si.exe').is_file())
        self.assertTrue((self.app/'mods/SiFace.asi').is_file())
        self.assertTrue((self.app/m.CHAR/'Si.character').is_file())
        self.assertIn('vodka-continued.exe',(self.zdd/'install.py').read_text('utf8'))
        self.assertIn('vodka-si.exe',(self.zdd/'install.py').read_text('utf8'))
        self.assertIn('SI_ITEMS',(self.zdd/'wardrobe.py').read_text('utf8'))
        for helper in ('lucia_scenes.py','lucia_scenes.json','si_eyes.py'):
            self.assertTrue((self.zdd/helper).is_file())
        m.uninstall(self.app,self.zdd,'core',True)
        m.uninstall(self.app,self.zdd,'core',False)
        self.assertFalse((self.app/'vodka-si.exe').exists())
        self.assertFalse((self.app/'mods/SiFace.asi').exists())
        self.assertFalse((self.app/m.CHAR/'Si.character').exists())
        self.assertFalse((self.app/'.si-core').exists())
        for name,data in SYNTH_ZDD.items():
            self.assertEqual((self.zdd/name).read_bytes(),data)
        for helper in ('lucia_scenes.py','lucia_scenes.json','si_eyes.py'):
            self.assertFalse((self.zdd/helper).exists())
    def test_core_rejects_modified_importer(self):
        put(self.zdd/'wardrobe.py',b'# user custom edit\n')
        with self.assertRaisesRegex(ValueError,'Unsupported or modified VicePeds file'):
            self.run_core(m.install,self.app,self.zdd,'core',self.p,False)
        self.assertEqual((self.zdd/'wardrobe.py').read_bytes(),b'# user custom edit\n')
        self.assertFalse((self.app/'.si-core').exists())
        self.assertFalse((self.app/'vodka-si.exe').exists())
    def test_core_refuses_uninstall_while_si_assigned(self):
        self.run_core(m.install,self.app,self.zdd,'core',self.p,False)
        put(self.app/m.CHAR/'loader/places.txt',b'lucia Si.character\n')
        with self.assertRaisesRegex(ValueError,'Restore original Lucia'):
            m.uninstall(self.app,self.zdd,'core',False)
        self.assertTrue((self.app/'vodka-si.exe').is_file())
        put(self.app/m.CHAR/'loader/places.txt',b'')
        m.uninstall(self.app,self.zdd,'core',False)
        self.assertFalse((self.app/'.si-core').exists())
    def test_core_rollback_on_mid_install_failure(self):
        orig_replace=os.replace
        def fail_replace(a,b):
            if Path(b).name=='install.py': raise OSError('injected core replace failure')
            return orig_replace(a,b)
        with patch.object(os,'replace',fail_replace):
            with self.assertRaisesRegex(OSError,'injected core replace failure'):
                self.run_core(m.install,self.app,self.zdd,'core',self.p,False)
        self.assertFalse((self.app/'.si-core').exists())
        self.assertFalse((self.app/'vodka-si.exe').exists())
        for name,data in SYNTH_ZDD.items():
            self.assertEqual((self.zdd/name).read_bytes(),data)
    def test_core_uninstall_crash_during_backup_cleanup_recovers_and_reinstalls(self):
        self.run_core(m.install,self.app,self.zdd,'core',self.p,False)
        orig_unlink=Path.unlink
        removed_origs=[]
        def fail_second_backup(self_path,*args,**kw):
            if self_path.name.endswith('.orig'):
                if len(removed_origs)==1:
                    raise OSError('injected crash deleting second backup')
                removed_origs.append(self_path.name)
            return orig_unlink(self_path,*args,**kw)
        with patch.object(Path,'unlink',fail_second_backup):
            with self.assertRaisesRegex(OSError,'injected crash deleting second backup'):
                m.uninstall(self.app,self.zdd,'core',False)
        # All 4 Importer scripts are already restored, 1st backup is gone, state.json still exists
        for name,data in SYNTH_ZDD.items():
            self.assertEqual((self.zdd/name).read_bytes(),data)
        self.assertTrue((self.app/'.si-core/state.json').is_file())
        self.assertEqual(len(removed_origs),1)
        self.assertFalse((self.app/'.si-core'/removed_origs[0]).exists())
        # Retry uninstall must succeed cleanly, then reinstall must succeed
        m.uninstall(self.app,self.zdd,'core',False)
        self.assertFalse((self.app/'.si-core').exists())
        self.run_core(m.install,self.app,self.zdd,'core',self.p,False)
        self.assertTrue((self.app/'vodka-si.exe').is_file())
    def test_core_uninstall_still_blocks_missing_backup_when_file_not_restored(self):
        self.run_core(m.install,self.app,self.zdd,'core',self.p,False)
        (self.app/'.si-core/build.py.orig').unlink()
        with self.assertRaisesRegex(ValueError,'Backup missing or modified build.py'):
            m.uninstall(self.app,self.zdd,'core',False)
        self.assertTrue((self.app/'vodka-si.exe').is_file())
    def test_check_space_checks_each_distinct_volume(self):
        fake_paths={'vodka-si.exe':self.app/'vodka-si.exe','build.py':self.zdd/'build.py'}
        fake_sources={'vodka-si.exe':b'x'*1024,'build.py':b'y'*1024}
        fake_entries={'vodka-si.exe':{'old':None,'new':'a'},'build.py':{'old':'b','new':'c'}}
        def fake_splitdrive(s):
            return ('E:',s) if 'Importer' in s else ('D:',s)
        checked=[]
        def fake_usage(p):
            drv='E:' if 'Importer' in str(p) else 'D:'
            checked.append(drv)
            # Plenty of space on D:, insufficient on E: (Importer volume)
            return DiskUsage(10**11,0,10**10 if drv=='D:' else 1024)
        with patch.object(os.path,'splitdrive',fake_splitdrive), patch.object(shutil,'disk_usage',fake_usage):
            with self.assertRaisesRegex(ValueError,'Insufficient free space on E:'):
                m.check_space(self.app,fake_paths,fake_sources,fake_entries)
        self.assertEqual(set(checked),{'D:','E:'})

class EyeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sys.path.insert(0,str(root/'source/lucia-scenes'))
        import lucia_scenes
        cls.detach=staticmethod(lucia_scenes.isolate_lucia_eyes)
        cls.child=('        <Item type="_0xF795E8BA">\n'
                   '          <_0x65121749>0xDDE93772</_0x65121749>\n'
                   '          <_0x080EEC39>0xC850C527</_0x080EEC39>\n        </Item>\n')
    def test_isolated_actor(self):
        other=self.child.replace("DDE93772","12345678")
        self.assertEqual(self.detach(other+self.child),other+self.child.replace("C850C527","00000000"))
    def test_reject_duplicate_or_missing_parent(self):
        parent='          <_0x080EEC39>0xC850C527</_0x080EEC39>\n'
        self.assertIn(parent,self.child)
        for replacement in ('',parent*2,parent+parent.replace('C850C527','00000000')):
            with self.assertRaises(ValueError):
                self.detach(self.child.replace(parent,replacement))

    def test_reject_unknown_eye_graph(self):
        for invalid in ("",self.child*2,self.child.replace("C850C527","12345678"),self.child.replace("F795E8BA","A9D57751")):
            with self.assertRaises(ValueError):
                self.detach(invalid)

if __name__=='__main__': unittest.main(verbosity=2)
