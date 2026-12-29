"""Offline installer for Dual Characters.

Manifest paths are compared against closed lists and never used directly as destinations.
"""
from pathlib import Path
import argparse
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
PATCH = ["build.py","atlas.py","si_items.py.inc","lucia_scenes.py","lucia_scenes.json","si_eyes.py","endmin_scenes.py","jason_rules.json","LICENSE"]
CORE = ["vodka-dual.exe","SiFace.asi","Si.character","Endmin.asi","HeadCam.asi","AdminF.character"] + ["importer/"+n for n in PATCH]
ZDD_PATCHED = ("build.py","install.py","atlas.py","wardrobe.py")
ZDD_ADDED = ("lucia_scenes.py","lucia_scenes.json","si_eyes.py","endmin_scenes.py","jason_rules.json")
ZDD = list(ZDD_PATCHED + ZDD_ADDED)
CHAR = "mods/Custom Characters"
CHAR_SHA = "7f4090e665fe5ed38845b3ffa3fe26839a9dff097a02877c3c4075b1e81eda6f"
STATE_DIR = ".dual-core"


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def sha(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def plain(p):
    p = Path(os.path.abspath(p))
    for q in (p, *p.parents):
        try:
            info = q.lstat()
        except FileNotFoundError:
            continue
        need(
            not getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT and not q.is_symlink(),
            "Link refused: " + str(q),
        )
    return p


def read(p):
    return json.loads(plain(p).read_text("utf-8-sig"))


def digest(data):
    return hashlib.sha256(data).hexdigest()


def verify(folder):
    folder = plain(folder)
    lines = plain(folder / "core.sha256").read_text("utf-8-sig").splitlines()
    hashes = {}
    for line in lines:
        pair = re.fullmatch(r"([a-fA-F0-9]{64})  (.+)", line)
        need(pair and pair[2] in CORE and pair[2] not in hashes, "Unexpected or duplicate checksum entry")
        hashes[pair[2]] = pair[1].lower()
    need(set(hashes) == set(CORE), "Incomplete core manifest")
    for n in CORE:
        p = plain(folder / n)
        need(p.is_file() and sha(p) == hashes[n], "Missing or damaged " + n)
    need(hashes["AdminF.character"] == CHAR_SHA, "Wrong AdminF.character")
    rt_bytes = (folder / "vodka-dual.exe").read_bytes()
    need(b"lab_male16" in rt_bytes and b"lab_fp_v2" in rt_bytes, "Wrong build vodka-dual.exe")
    need(b"lab_male16" in (folder / "Endmin.asi").read_bytes(), "Wrong build Endmin.asi")
    need(b"lab_fp_v2" in (folder / "HeadCam.asi").read_bytes(), "Wrong build HeadCam.asi")
    need(hashes["Si.character"]=="b4fceb89179900acdfda9120f2b45e614e0a738b40049b31e1bc5965526de2c0","Wrong Si.character")
    need(b"si_face_v4" in rt_bytes and b"si_face_v4" in (folder/"SiFace.asi").read_bytes(), "Wrong Si runtime")
    need(b"b2676aa6-Dual-103" in rt_bytes, "Wrong dual build")
    return hashes


def zdd_path(app):
    spec = read(app / CHAR / "loader/importer.json")
    places = plain(spec["places"])
    need(places.is_file() and places.parts[-3:] == ("tools", "characters", "places.py"), "Invalid VicePeds importer path")
    vod = spec.get("env", {}).get("CHARACTERSWAP_VODKA")
    need(not vod or plain(vod) == app, "VicePeds points at another installation")
    root = places.parents[2]
    for n in [
        "tools/data/names.txt",
        "tools/data/kits.json",
        "importer/data/skeleton_male.json",
        "importer/data/skeleton_female.json",
        "external/vicerpf/target/release/vicerpf.exe",
    ]:
        need(plain(root / n).is_file(), "Missing Importer prerequisite: " + n)
    return plain(root / "tools/zdd")


def layout(app, z):
    return {
        "vodka-dual.exe": app / "vodka-dual.exe",
        "SiFace.asi": app / "mods/SiFace.asi",
        "Si.character": app / CHAR / "Si.character",
        "Endmin.asi": app / "mods/Endmin.asi",
        "HeadCam.asi": app / "mods/HeadCam.asi",
        "AdminF.character": app / CHAR / "AdminF.character",
        **{n: z / n for n in ZDD},
    }


def current(p):
    return sha(p) if plain(p).exists() else None


def write_record(folder, record):
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf8", dir=folder, prefix="state.", suffix=".tmp", delete=False) as f:
        tmp = Path(f.name)
        try:
            json.dump(record, f, indent=2)
            f.flush()
            os.fsync(f.fileno())
            f.close()
            os.replace(tmp, folder / "state.json")
        finally:
            tmp.unlink(missing_ok=True)


def volume_anchor(p):
    p = plain(p)
    while not p.exists() and p != p.parent:
        p = p.parent
    return p


def check_space(app, paths, sources, entries):
    volumes = {}

    def add(target, size):
        anc = volume_anchor(target)
        key = os.path.splitdrive(str(anc))[0].upper() or str(anc)
        prev_anc, prev_bytes = volumes.get(key, (anc, 0))
        volumes[key] = (prev_anc, prev_bytes + size)

    for name, path in paths.items():
        src = sources[name]
        add(path, len(src) if isinstance(src, bytes) else src.stat().st_size)
        if entries[name]["old"] is not None:
            add(app, path.stat().st_size)
    for key, (anc, needed) in volumes.items():
        need(shutil.disk_usage(anc).free > needed + 8 * 1024 * 1024, "Insufficient free space on " + (key or str(anc)))


def install(app, z, payload, dry):
    folder = plain(app / STATE_DIR)
    need(not folder.exists(), "Existing installation or recovery data: " + str(folder))
    for name in (".si-core",".endmin-core"):
        need(not plain(app/name).exists(), "Uninstall standalone mod using its own installer first")
    for old in ("vodka-AdminF.exe","vodka-endmin.exe","vodka-si.exe","mods/Custom Characters/Endmin.character"):
        need(not plain(app/old).exists(), "Remove conflicting character files before installing Dual: " + old)
    hashes = verify(payload)
    paths = layout(app, z)
    sources = {n: payload / n for n in CORE}
    for n in ["VicePeds.asi", "ViceHook.dll", "CustomCharacters.dll", "vicerpf_mods.dll"]:
        need(plain(app / "mods" / n).is_file(), "Missing dependency " + n)
    src = payload / "importer"
    sys.path.insert(0, str(HERE))
    import patch_importer

    patches = patch_importer.plan(z, src)
    sources.update(patches)
    hashes.update({name: digest(b) for name, b in patches.items()})

    entries = {}
    for name, path in paths.items():
        old = current(path)
        need(old is None or name in ZDD_PATCHED, "Existing file, refusing overwrite: " + str(path))
        entries[name] = {"old": old, "new": hashes[name]}
    record = {"schema": 1, "group": "core", "root": str(app), "zdd": str(z), "files": entries, "phase": "prepared"}
    check_space(app, paths, sources, entries)
    print("core verified:", len(paths), "targets")
    if dry:
        return
    folder.mkdir()
    try:
        for name, path in paths.items():
            if entries[name]["old"]:
                backup = folder / (name + ".orig")
                shutil.copy2(path, backup)
                need(sha(backup) == entries[name]["old"], "Backup changed " + name)
        write_record(folder, record)
        for name, path in paths.items():
            plain(path.parent).mkdir(parents=True, exist_ok=True)
            old = entries[name]["old"]
            with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as output:
                tmp = Path(output.name)
                try:
                    s = sources[name]
                    if isinstance(s, bytes):
                        output.write(s)
                    else:
                        with s.open("rb") as f:
                            shutil.copyfileobj(f, output)
                    output.close()
                    need(sha(tmp) == entries[name]["new"] and current(path) == old, "File changed while installing " + name)
                    if old is None:
                        os.rename(tmp, path)
                    else:
                        os.replace(tmp, path)
                finally:
                    tmp.unlink(missing_ok=True)
        record["phase"] = "installed"
        write_record(folder, record)
    except BaseException:
        if (folder / "state.json").is_file():
            uninstall(app, z, False, recovery=True)
        else:
            for n in paths:
                (folder / (n + ".orig")).unlink(missing_ok=True)
            folder.rmdir()
        raise


def uninstall(app, z, dry, recovery=False):
    folder = plain(app / STATE_DIR)
    record = read(folder / "state.json")
    paths = layout(app, z)
    need(
        record["schema"] == 1
        and record["group"] == "core"
        and Path(record["root"]) == app
        and record["zdd"] == str(z)
        and set(record["files"]) == set(paths),
        "Invalid installation record or importer moved",
    )
    if not recovery:
        require_restored(app, z, "lucia", "si", record["files"]["Si.character"]["new"])
        require_restored(app, z, "jason", "adminf", record["files"]["AdminF.character"]["new"])
    for name, path in paths.items():
        old = record["files"][name]["old"]
        cur = current(path)
        need(cur in (old, record["files"][name]["new"]), "Externally changed. Nothing removed: " + str(path))
        if cur != old and old is not None:
            need(name in ZDD_PATCHED and current(folder / (name + ".orig")) == old, "Backup missing or modified " + name)
    if dry:
        return
    for name, path in reversed(list(paths.items())):
        entry = record["files"][name]
        if current(path) == entry["old"]:
            continue
        need(current(path) == entry["new"], "Concurrent modification " + name)
        if entry["old"]:
            with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
                tmp = Path(f.name)
            try:
                shutil.copy2(folder / (name + ".orig"), tmp)
                need(sha(tmp) == entry["old"], "Backup changed " + name)
                os.replace(tmp, path)
            finally:
                tmp.unlink(missing_ok=True)
        else:
            path.unlink()
    record["phase"] = "cleaning"
    write_record(folder, record)
    for name in paths:
        if record["files"][name]["old"]:
            (folder / (name + ".orig")).unlink(missing_ok=True)
    (folder / "state.json").unlink(missing_ok=True)
    if not any(folder.iterdir()):
        folder.rmdir()
    print("Restored core")


from contextlib import contextmanager

def work_dir(app, z):
    spec = read(app / CHAR / "loader/importer.json")
    raw = spec.get("env", {}).get("CHARACTERSWAP_WORK") or os.environ.get("CHARACTERSWAP_WORK")
    work = Path(raw) if raw else z.parents[1] / "work/installer"
    need(work.is_absolute(), "Importer work directory must be absolute")
    return plain(work)

@contextmanager
def importer_lock(app, z, dry):
    """Use the same byte as VicePeds places.py and install.py, including during rollback."""
    import msvcrt
    work = work_dir(app, z)
    lock = plain(work / "lock")
    if dry and not lock.exists():
        yield
        return
    if not dry:
        work.mkdir(parents=True, exist_ok=True)
    with lock.open("r+b" if dry else "a+b") as stream:
        stream.seek(0, os.SEEK_END)
        try:
            msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError as exc:
            raise ValueError("VicePeds Importer busy. Wait for the character rebuild to finish.") from exc
        try:
            yield
        finally:
            msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)

def require_restored(app, z, who, character, expected):
    reason = "Restore original " + who.title() + " in VicePeds and wait for rebuild first"
    work = work_dir(app, z)
    root = app / CHAR

    def check_file(name):
        if not name:
            return
        need(isinstance(name, str) and name == Path(name).name and ":" not in name
             and name.lower().endswith(".character"), reason)
        need(name.casefold() != character + ".character", reason)
        path = plain(root / name)
        need(path.is_file() and sha(path) != expected, reason)
        with path.open("rb") as stream:
            header = stream.read(16)
            size = int.from_bytes(header[12:16], "little")
            need(header[:8] == b"GTA6CHAR" and 0 < size <= 4*1024*1024, reason)
            meta = json.loads(stream.read(size))
            need(str(meta.get("id", "")).casefold() != character, reason)

    for n in ("places.txt", "places-built.txt"):
        f = plain(root / "loader" / n)
        if f.exists():
            for line in f.read_text("utf-8-sig").splitlines():
                parts = line.strip().split(None, 1)
                if len(parts) == 2 and parts[0].lower() == who:
                    check_file(parts[1])
    f = plain(work / "places.json")
    if f.exists():
        mark = read(f).get(who)
        if mark:
            need(isinstance(mark, dict) and mark.get("file"), reason)
            check_file(mark["file"])
    f = plain(work / "installed.json")
    if f.exists():
        active = read(f).get("installed") or {}
        slot = (active.get("slots") or {}).get(who) or {}
        # The source copy survives even if the user renames/deletes a .character.
        label = str(slot.get("name", "")).casefold()
        need(label != character and not label.startswith(character + " (own proportions)"), reason)
        src = slot.get("source")
        if src:
            need(Path(src).name == src and ":" not in src, reason)
            glb = plain(work / "sources" / src)
            if glb.is_file():
                with glb.open("rb") as stream:
                    need(who != "jason" or sha(glb) != "b5ef79eba7af07e6857445d1442dcdb3b0ab4b59c5c4a8cf8eb16fd3cfa6d762", reason)
                    header = stream.read(20)
                    size = int.from_bytes(header[12:16], "little")
                    need(header[:4] == b"glTF" and 0 < size <= 16*1024*1024, reason)
                    extras = json.loads(stream.read(size)).get("asset", {}).get("extras", {})
                    need(("SiFace04" if who == "lucia" else "EndminFace") not in extras, reason)

def main():
    p = argparse.ArgumentParser()
    p.add_argument("action", choices=["install", "uninstall", "verify"])
    p.add_argument("--app", type=Path)
    p.add_argument("--payload", type=Path, default=HERE.parent / "payload")
    p.add_argument("--dry", action="store_true")
    a = p.parse_args()
    if a.action == "verify":
        verify(a.payload / "core")
        print("Checksums OK")
        return
    app = plain(a.app)
    need(any(plain(app / exe).is_file() for exe in ("vodka.exe", "vodka-continued.exe")),
         "Specify the folder containing vodka.exe or vodka-continued.exe and mods")
    if a.action == "install" and not plain(app / "vodka-continued.exe").is_file():
        print("WARNING: Si v1.0.3 requires Continued 1.1.3 with matching shaders. For VODKA 0.9.0 use Si v1.0.2.")
    tasks = subprocess.check_output([str(Path(os.environ["SystemRoot"]) / "System32/tasklist.exe"), "/fo", "csv", "/nh"]).lower()
    need(
        b'"' in tasks and not re.search(rb'(?im)^"(vodka[^"]*|game_scarlett_master|customcharacters|vicepeds[^"]*)\.exe"', tasks),
        "Close the game, launcher and character builder",
    )
    z = zdd_path(app)
    with importer_lock(app, z, a.dry):
        if a.action == "install":
            install(app, z, a.payload / "core", True)
            if not a.dry:
                install(app, z, a.payload / "core", False)
        else:
            need((app / STATE_DIR).exists(), "No Dual installation record")
            uninstall(app, z, True)
            if not a.dry:
                uninstall(app, z, False)
    print("Dry run OK. No writes." if a.dry else "Done.")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print("Dual installer:", e, file=sys.stderr)
        sys.exit(1)
