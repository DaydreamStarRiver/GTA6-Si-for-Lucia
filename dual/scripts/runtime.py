"""Build the local VODKA 0.9.0 dual runtime with both face drivers and HeadCam. Python 3.11+."""
import argparse
import hashlib
import json
import os
import shutil
import struct
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OVERLAY = {
    "crates/larp-gpu/src/si.rs":"larp-gpu/si.rs",
    "apps/larp/agility.def": "vodka/agility.def",
    "apps/larp/src/main.rs": "vodka/main.rs",
    "crates/larp-gpu/src/framewarp.rs": "vodka/framewarp.rs",
    "crates/larp-gpu/src/pieces.rs": "vodka/pieces.rs",
    "crates/larp-gpu/src/male.rs": "larp-gpu/male.rs",
    "crates/larp-gpu/src/fp.rs": "larp-gpu/fp.rs",
}
MALE_TABLE = "crates/larp-gpu/src/male.bin"
FP_TABLE = "crates/larp-gpu/src/fp.bin"
MALE_SHA = "d184ca4c5b92bd023c5306919e362871543b458363a7b313ced6d669f1a75807"
FP_SHA = "b6f6857912b852970bd36f9fd888789c55f308f94f2e7ea11dba968554cbe561"
EXPECTED_SIZES = (1823400, 777008, 1177744, 1177744)


def sha(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def check(ok, why):
    if not ok:
        raise ValueError(why)


def parse_male(data):
    pos = 0
    out = []
    for expected_size in EXPECTED_SIZES:
        size, vertices, start, n = struct.unpack_from("<4I", data, pos)
        pos += 16
        check(size == expected_size and 0 < n <= vertices and start + 8 * vertices <= size, "invalid male morph record")
        stream = data[pos : pos + 8 * vertices]
        pos += len(stream)
        rows = list(struct.iter_unpack("<I48f", data[pos : pos + n * 196]))
        check(
            len(rows) == n
            and sorted(set(r[0] for r in rows)) == [r[0] for r in rows]
            and rows[-1][0] < vertices,
            "invalid male morph rows",
        )
        pos += n * 196
        out.append(dict(size=size, offset=start, stream=stream.hex(), deltas=rows))
    check(pos == len(data), "unexpected trailing bytes in male.bin")
    return out


def encode_male(records):
    out = bytearray()
    for rec in records:
        stream = bytes.fromhex(rec["stream"])
        rows = rec["deltas"]
        out.extend(struct.pack("<4I", rec["size"], len(stream) // 8, rec["offset"], len(rows)))
        out.extend(stream)
        for row in rows:
            out.extend(struct.pack("<I48f", *row))
    return bytes(out)


def parse_fp(data):
    pos = 0
    out = []
    while pos < len(data):
        actor, n, at, m = struct.unpack_from("<4I", data, pos)
        pos += 16
        check(actor == 2 and at + m <= n, "invalid fp record")
        orig = data[pos : pos + n]
        pos += n
        clipped = data[pos : pos + m]
        pos += m
        bare = data[pos : pos + m]
        pos += m
        out.append(dict(actor=actor, at=at, orig=orig.hex(), clipped=clipped.hex(), bare=bare.hex()))
    check(len(out) == 4 and pos == len(data), "unexpected fp.bin layout")
    return out


def encode_fp(records):
    out = bytearray()
    for rec in records:
        orig = bytes.fromhex(rec["orig"])
        clipped = bytes.fromhex(rec["clipped"])
        bare = bytes.fromhex(rec["bare"])
        check(len(clipped) == len(bare), "fp clipped/bare length mismatch")
        out.extend(struct.pack("<4I", rec["actor"], len(orig), rec["at"], len(clipped)))
        out.extend(orig)
        out.extend(clipped)
        out.extend(bare)
    return bytes(out)


SI_INPUTS = {
    "si.bin": "30b3d5150ac2868ca3bcba9259330cf22b653421af7938449f2725255e5b0923",
    "si-fp.bin": "fa5718ac888e13cb970ef768eb2013e3b4afba35bc5fb03ca116b8e4e3243a8a",
}


def verify_inputs(snapshot):
    for name, digest in SI_INPUTS.items():
        check(sha(snapshot / name) == digest, "wrong input: " + name)
    files = json.loads((ROOT / "scripts/runtime-inputs.json").read_text("utf8"))
    for name, digest in files.items():
        check(sha(snapshot / "vodka" / name) == digest, "unexpected baseline: " + name)
    male = encode_male(json.loads((snapshot / "adminf-table.json").read_text("ascii")))
    fp = encode_fp(json.loads((snapshot / "fp-table.json").read_text("ascii")))
    check(hashlib.sha256(male).hexdigest() == MALE_SHA, "male morph stream mismatch")
    check(hashlib.sha256(fp).hexdigest() == FP_SHA, "male FP table mismatch")
    return male, fp


def prepare(base, male_table, fp_table, si_tables, dest):
    for name, digest in SI_INPUTS.items():
        check(sha(si_tables / name) == digest, "wrong input: " + name)
    dest.mkdir(parents=True, exist_ok=False)
    for name in SI_INPUTS:
        shutil.copyfile(si_tables / name, dest / name)
    files = json.loads((ROOT / "scripts/runtime-inputs.json").read_text("utf8"))
    for name, digest in files.items():
        orig = base / name
        check(sha(orig) == digest, "unexpected baseline: " + name)
        to = dest / "vodka" / name
        to.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(orig, to)
    check(sha(male_table) == MALE_SHA, "wrong male.bin input")
    check(sha(fp_table) == FP_SHA, "wrong fp.bin input")
    (dest / "adminf-table.json").write_text(
        json.dumps(parse_male(male_table.read_bytes()), allow_nan=False), encoding="ascii"
    )
    (dest / "fp-table.json").write_text(
        json.dumps(parse_fp(fp_table.read_bytes()), allow_nan=False), encoding="ascii"
    )
    print("Source snapshot:", len(files), "base files, 4 AdminF morph streams, 4 AdminF FP profiles")


def run_build(snapshot, sdk, out, offline, jobs):
    male_bytes, fp_bytes = verify_inputs(snapshot)
    out.mkdir(parents=True, exist_ok=False)
    tree = out / "vodka"
    shutil.copytree(snapshot / "vodka", tree)
    for dst, src in OVERLAY.items():
        (tree / dst).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / "source" / src, tree / dst)

    # Resolve the workspace marker at runtime so no maintainer checkout path enters the binary.
    policy = tree / "crates/larp-core/src/policy.rs"
    text = policy.read_text(encoding="utf8")
    old = 'Path::new(env!("CARGO_MANIFEST_DIR")).join("..").join("..")'
    check(text.count(old) == 1, "policy drift")
    policy.write_text(
        text.replace(
            old,
            """std::env::current_exe().ok().and_then(|exe| {
        exe.ancestors().find(|p| p.join(ROOT_MARKER).is_file()).map(Path::to_path_buf)
    }).unwrap_or_default()""",
        ).replace("// crates/larp-core -> workspace root", "// Discover a checkout around this executable, if present."),
        encoding="utf8",
    )

    (tree / MALE_TABLE).write_bytes(male_bytes)
    (tree / FP_TABLE).write_bytes(fp_bytes)
    check(sha(tree / MALE_TABLE) == MALE_SHA, "male.bin rebuild digest mismatch")
    check(sha(tree / FP_TABLE) == FP_SHA, "fp.bin rebuild digest mismatch")

    (tree / 'crates/larp-gpu/src/si.bin').write_bytes((snapshot/'si.bin').read_bytes())
    (tree / FP_TABLE).write_bytes((snapshot/'si-fp.bin').read_bytes()+fp_bytes)
    env = os.environ.copy()
    home = Path(env.get("CARGO_HOME", Path.home() / ".cargo")).resolve()
    maps = [(home, "/cargo"), (out, "/build"), (ROOT, "/endmin"), (Path.home(), "/user")]
    flags = ["--remap-path-prefix=" + str(p) + "=" + s for p, s in reversed(maps)]
    env.update(
        CARGO_ENCODED_RUSTFLAGS="\x1f".join(flags),
        CARGO_TARGET_DIR=str(out / "target"),
        VODKA_BUILD_ID="e71f45ab-DualRC02",
        CARGO_PROFILE_RELEASE_DEBUG="0",
        CARGO_PROFILE_RELEASE_STRIP="symbols",
        CARGO_PROFILE_RELEASE_CODEGEN_UNITS="16",
        CARGO_PROFILE_RELEASE_LTO="off",
        CFLAGS=" ".join("-ffile-prefix-map=" + str(p) + "=" + s for p, s in maps if " " not in str(p)),
    )
    env["CXXFLAGS"] = env["CFLAGS"]

    # Statically link MinGW C++ and winpthread libraries into this executable only.
    gpu = tree / "crates/larp-gpu/build.rs"
    s = gpu.read_text("utf8")
    check(s.count(".cpp(true)") == 1, "GPU build drift")
    s = s.replace(".cpp(true)", ".cpp(true).cpp_link_stdlib(None)")
    gpu.write_text(
        s.replace(
            'build.compile("larp_d3d12ma");',
            """build.compile("larp_d3d12ma");
    for lib in ["stdc++","winpthread"] {
        let out = std::process::Command::new("g++").arg(format!("-print-file-name=lib{lib}.a")).output().unwrap();
        let full = String::from_utf8(out.stdout).unwrap();
        let dir = std::path::Path::new(full.trim()).parent().unwrap();
        println!("cargo:rustc-link-search=native={}",dir.display());
        println!("cargo:rustc-link-lib=static={lib}");
    }""",
        ),
        encoding="utf8",
    )

    endmin_asi = out / "Endmin.asi"
    headcam_asi = out / "HeadCam.asi"
    si_asi=out/"SiFace.asi"
    for cpp, dst in (
        (ROOT / "source/si-face/SiFace.cpp", si_asi),
        (ROOT / "source/endmin-face/Endmin.cpp", endmin_asi),
        (ROOT / "source/endmin-face/HeadCam.cpp", headcam_asi),
    ):
        subprocess.run(
            [
                "g++", "-std=c++20", "-O2", "-shared", "-s", "-static",
                "-static-libgcc", "-static-libstdc++",
                "-I", str(sdk / "inc"),
                "-I", str(ROOT / "source/endmin-face"),
                str(cpp),
                str(sdk / "lib/ViceHook.lib"),
                "-o", str(dst),
            ],
            check=True,
            env=env,
        )

    subprocess.run(
        ["cargo", "build", "--release", "--locked", "-p", "larp", "--bin", "vodka", "-j", str(jobs)]
        + (["--offline"] if offline else []),
        cwd=tree,
        env=env,
        check=True,
    )
    runtime = out / "vodka-dual.exe"
    shutil.copyfile(out / "target/release/vodka.exe", runtime)

    outputs = (runtime, endmin_asi, headcam_asi, si_asi)
    for p in outputs:
        data = p.read_bytes().lower()
        for path in (home, out, ROOT, Path.home(), sdk):
            for sep in ("/", "\\"):
                needle = str(path).lower().replace("\\", sep)
                for enc in ("utf8", "utf-16-le"):
                    check(needle.encode(enc) not in data, "build path remains in " + p.name)
        print(p.name, sha(p))
    (out / "built.json").write_text(json.dumps({p.name: sha(p) for p in outputs}, indent=2), encoding="ascii")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="mode", required=True)
    prep = sub.add_parser("prepare")
    for arg in ("base", "male_table", "fp_table", "si_tables", "dest"):
        prep.add_argument(arg, type=Path)
    build = sub.add_parser("build")
    for arg in ("snapshot", "sdk", "out"):
        build.add_argument(arg, type=Path)
    build.add_argument("--offline", action="store_true")
    build.add_argument("-j", dest="jobs", type=int, default=8)
    args = vars(parser.parse_args())
    mode = args.pop("mode")
    (prepare if mode == "prepare" else run_build)(**{k: v.resolve() if isinstance(v, Path) else v for k, v in args.items()})
