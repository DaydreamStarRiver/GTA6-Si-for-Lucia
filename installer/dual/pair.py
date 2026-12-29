import argparse
from contextlib import contextmanager
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import manage


# Only these complete release archives may supply the model. The extracted
# character is checked again against the dual payload manifest.
ADMINF_ARCHIVES = frozenset({
    "a5db18ddc8711f4d0e912edbeb8abc3b5d2c6abf985907efc0ed0a572e69e228",  # v1.0.0-beta.1
    "d106b4ac7bd3793b3b592491f56c6272a5d0cd68dfd28f716af07e82442a6d5f",  # v1.0.0-beta.2
})


def extract_model(archive, name, dest):
    member = "payload/core/" + name
    with zipfile.ZipFile(archive) as z:
        entries = [i for i in z.infolist() if i.filename == member]
        manage.need(len(entries) == 1, "Missing or duplicate " + member)
        info = entries[0]
        manage.need(0 < info.file_size <= 64 * 1024**2, "Invalid character size")
        with z.open(info) as src, dest.open("xb") as out:
            shutil.copyfileobj(src, out)
        manage.need(dest.stat().st_size == info.file_size, "Incomplete " + member)


@contextmanager
def assemble(admin):
    source = HERE.parents[1] / "payload/dual"
    si = HERE.parents[1] / "payload/core/Si.character"
    manage.need(manage.sha(manage.plain(si)) == "b4fceb89179900acdfda9120f2b45e614e0a738b40049b31e1bc5965526de2c0", "Wrong Si Core model")
    manage.need(manage.sha(manage.plain(admin)) in ADMINF_ARCHIVES,
                "Use the unmodified AdminF Core v1.0.0-beta.1 or v1.0.0-beta.2 ZIP from the official release")
    manage.need(shutil.disk_usage(tempfile.gettempdir()).free > 128*1024**2, "Free 128 MiB in TEMP first")
    with tempfile.TemporaryDirectory(prefix="dual-import-") as tmp:
        core = Path(tmp) / "core"
        (core / "importer").mkdir(parents=True)
        for name in [*manage.CORE, "core.sha256"]:
            if name == "AdminF.character":
                extract_model(admin, name, core / name)
            elif name == "Si.character":
                shutil.copyfile(si, core / name)
            else:
                shutil.copyfile(source / name, core / name)
        manage.verify(core)
        yield core


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--admin", type=Path, required=True)
    p.add_argument("--app", type=Path)
    p.add_argument("--dry", action="store_true")
    args = p.parse_args()
    with assemble(args.admin) as core:
        print("Both model hashes and dual payload verified.", flush=True)
        if args.app:
            cmd = [sys.executable, "-I", "-B", str(HERE / "manage.py"),
                   "install", "--app", str(args.app), "--payload", str(core.parent)]
            return subprocess.call(cmd + (["--dry"] if args.dry else []))
        print("No App supplied. Verification only.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, RuntimeError, ValueError, zipfile.BadZipFile) as exc:
        sys.exit("Dual import: " + str(exc))
