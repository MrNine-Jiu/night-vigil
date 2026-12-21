#!/usr/bin/env python3
"""Download and assemble the Night Vigil Blender project using Python 3.9+."""
import argparse
import hashlib
from http.client import IncompleteRead
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import sys
import tempfile
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
import zipfile


BASE = Path(__file__).resolve().parent
MANIFEST = json.loads((BASE / "manifest.json").read_text(encoding="utf-8"))
RELEASE = MANIFEST["release"]
ASSETS = {entry["id"]: entry for entry in MANIFEST["assets"]}
URL = "https://github.com/MrNine-Jiu/night-vigil/releases/download"
CHUNK = 1024 * 1024


def file_hash(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for data in iter(lambda: stream.read(CHUNK), b""):
            h.update(data)
    return h.hexdigest()


def valid(path, item):
    return (path.is_file() and path.stat().st_size == item["bytes"]
            and file_hash(path) == item["sha256"])


def destination(folder, key):
    """Only allow files inside the selected project, without symlink parents."""
    name = PurePosixPath(key)
    if not name.parts or name.is_absolute() or ".." in name.parts or "\\" in key or ":" in key:
        raise ValueError(f"Unsafe path: {key}")
    path = folder.joinpath(*name.parts)
    if not path.resolve().is_relative_to(folder):
        raise ValueError(f"Outside output directory: {key}")
    test = path
    while test != folder:
        if test.is_symlink():
            raise ValueError(f"Symlink in destination: {test}")
        test = test.parent
    return path


def transfer(asset, partial):
    """Resume an interrupted GitHub download when the server offers byte ranges."""
    name = asset["name"]
    total = asset["bytes"]
    if not re.fullmatch(r"[a-zA-Z0-9._-]+", name) or not re.fullmatch(r"v\d+\.\d+\.\d+", RELEASE):
        raise ValueError("Unexpected release filename or version")
    if partial.is_symlink():
        raise ValueError(f"Invalid temporary file: {partial}")
    for trial in range(5):
        pos = partial.stat().st_size if partial.exists() else 0
        if pos == total and valid(partial, asset):
            return
        if pos >= total:
            pos = 0
        req = Request(f"{URL}/{RELEASE}/{name}", headers={"User-Agent": "NightVigil-Download/1.0"})
        if pos:
            req.add_header("Range", f"bytes={pos}-")
        try:
            with urlopen(req, timeout=150) as response:
                if response.status == 200:
                    pos = 0
                elif response.status != 206 or not response.headers.get("Content-Range", "").startswith(f"bytes {pos}-"):
                    raise ValueError(f"Unexpected response for {name}")
                last = time.monotonic()
                with partial.open("ab" if pos else "wb") as output:
                    while True:
                        data = response.read(CHUNK)
                        if not data:
                            break
                        pos += len(data)
                        if pos > total:
                            raise ValueError(f"Wrong size for {name}")
                        output.write(data)
                        if time.monotonic() - last >= 4:
                            print(f"  {pos / total:6.1%}  {name}", flush=True)
                            last = time.monotonic()
            if valid(partial, asset):
                return
            if partial.stat().st_size == total:
                raise ValueError(f"SHA-256 mismatch: {name}")
        except HTTPError as err:
            if err.code not in (408, 429, 500, 502, 503, 504) or trial == 4:
                raise
        except (URLError, TimeoutError, ConnectionError, IncompleteRead) as err:
            if trial == 4:
                raise
            print(f"  Retry after {type(err).__name__}", flush=True)
        if trial < 4:
            time.sleep(2 ** trial)
    raise ValueError(f"Incomplete download: {name}")


def copy_checked(stream, dest, item):
    """An interrupted extraction never leaves an incomplete project file."""
    with tempfile.TemporaryDirectory(prefix=".extract-", dir=dest.parent) as folder:
        work = Path(folder) / "verified"
        with work.open("xb") as target:
            shutil.copyfileobj(stream, target, CHUNK)
        if not valid(work, item):
            raise ValueError(f"Checksum mismatch: {dest}")
        if dest.exists():
            raise FileExistsError(dest)
        work.rename(dest)


def unpack(archive, asset, paths):
    with zipfile.ZipFile(archive) as z:
        if sorted(z.namelist()) != sorted(asset["files"]):
            raise ValueError(f"Archive manifest mismatch: {asset['name']}")
        for key, path in paths.items():
            item = asset["files"][key]
            # The public edition ships its own guide, shot list and screening page.
            if "edition" in item:
                path.parent.mkdir(parents=True, exist_ok=True)
                with destination(BASE, item["edition"]).open("rb") as stream:
                    copy_checked(stream, path, item)
                continue
            if z.getinfo(key).file_size != item["bytes"]:
                raise ValueError(f"Size mismatch: {key}")
            path.parent.mkdir(parents=True, exist_ok=True)
            with z.open(key) as source:
                copy_checked(source, path, item)


def restore(asset, root, local, verify_only):
    files = asset["files"]
    paths = {}
    for key, item in files.items():
        dest = destination(root, key)
        if dest.exists():
            if not valid(dest, item):
                raise ValueError(f"Existing file differs, left untouched: {dest}")
        elif verify_only:
            raise ValueError(f"Missing file: {dest}")
        else:
            paths[key] = dest
    if not paths:
        return
    if local:
        source = local / asset["name"]
        if not valid(source, asset):
            raise ValueError(f"Local asset is missing or differs: {source}")
    else:
        source = destination(root, ".download-" + asset["name"] + ".part")
        transfer(asset, source)
    if asset["name"].endswith(".zip"):
        unpack(source, asset, paths)
        if not local:
            source.unlink()
    else:
        if len(paths) != 1 or next(iter(files.values()))["sha256"] != asset["sha256"]:
            raise ValueError("Invalid standalone file manifest")
        dest = next(iter(paths.values()))
        dest.parent.mkdir(parents=True, exist_ok=True)
        if local:
            with source.open("rb") as src:
                copy_checked(src, dest, next(iter(files.values())))
        else:
            if dest.exists():
                raise FileExistsError(dest)
            source.rename(dest)



def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=BASE / "Night-Vigil", help="Output folder")
    parser.add_argument("--only", choices=ASSETS, nargs="+", help="Download selected assets only")
    parser.add_argument("--list", action="store_true", help="List asset names and sizes")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--local", type=Path, help="Restore from release files downloaded separately")
    modes.add_argument("--verify", action="store_true", help="Check an existing project without downloading")
    args = parser.parse_args()
    selected = [ASSETS[k] for k in dict.fromkeys(args.only or ASSETS)]
    if args.list:
        for asset in selected:
            print(f"{asset['id']:9s} {asset['bytes'] / 2**20:8.1f} MiB  {asset['name']}")
        return
    root = args.output.resolve()
    if root == BASE or root == Path(root.anchor):
        parser.error("Choose a dedicated output folder")
    if not args.verify:
        root.mkdir(parents=True, exist_ok=True)
    count = 0
    for n, asset in enumerate(selected, 1):
        print(f"[{n}/{len(selected)}] {asset['name']}", flush=True)
        restore(asset, root, args.local, args.verify)
        count += len(asset["files"])
    print(f"Verified {count} files in {root}")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, zipfile.BadZipFile) as exc:
        sys.exit(f"Night Vigil: {exc}")
