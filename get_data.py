# -*- coding: utf-8 -*-
"""Download the data of «Drive your neighborhood» from the GitHub release, check it and unpack it.

The data does not fit in git, so it travels as .zip files in a release. SHA256SUMS.txt, next to this script,
names the files and gives their SHA-256. Each .zip is checked against it before it is unpacked, and it is
unpacked into this folder, where the world builders and the game look for it (mundo/, datos/, bajado/...).

    python get_data.py                      all the data: 3.2 GB to download, 4.0 GB on disk
    python get_data.py --only world         only what the game needs to drive: 765 MB, 793 MB on disk
    python get_data.py --list               the parts, and whether they are already unpacked here
    python get_data.py --from FOLDER_OR_URL take the .zip files from a local folder or from another web address
    python get_data.py --tag TAG            a given release instead of the latest one
    python get_data.py --keep-zips          keep the downloaded .zip files in .downloads/

The parts:
    world          mundo/ (the world built for the game) and datos/orto/ (the aerial photo of each tile)
    map-data       datos/: the map layers the world is built from
    downloads      bajado/: what was downloaded from each source, and its cleaned copies
    street-photos  miradas/bajado/ and miradas/laminas/: the photos taken at street level, and the strips made from them
    extras         coches/bajado/, coches/obra/, comprobar/, ojo/ and the pictures of the notes: not needed to drive or to build

Only the Python standard library is used. A broken download resumes where it stopped.
"""
import argparse
import hashlib
import os
import shutil
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile

RELEASES = "https://github.com/ShalafiCoren/drive-your-neighborhood/releases"

HERE = os.path.dirname(os.path.abspath(__file__))
SUMS = os.path.join(HERE, "SHA256SUMS.txt")
CHUNK = 1 << 20
STALL = 90                      # seconds without a byte before a download is retried
TRIES = 6


def say(*a):
    print(*a, flush=True)


def read_sums(path=SUMS):
    """{file name: sha256}, in the order of the file."""
    sums = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            digest, name = line.split(None, 1)
            sums[name.lstrip("*").strip()] = digest.lower()
    return sums


def short(name):
    """world.zip -> world; downloads-2.zip -> downloads."""
    base = name[:-4] if name.endswith(".zip") else name
    head, _, tail = base.rpartition("-")
    return head if head and tail.isdigit() else base


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(CHUNK), b""):
            h.update(b)
    return h.hexdigest()


def human(n):
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1000 or unit == "GB":
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1000


def base_url(source, tag):
    if source:
        return source.rstrip("/") + "/"
    return f"{RELEASES}/download/{tag}/" if tag else f"{RELEASES}/latest/download/"


def unpacked(mark, digest):
    """True if the marker says that this very .zip was unpacked here."""
    try:
        with open(mark, encoding="utf-8") as f:
            return f.read().strip() == digest
    except OSError:
        return False


def download(url, dest):
    """Downloads url to dest, resuming from dest + '.part'. Returns dest."""
    part = dest + ".part"
    for attempt in range(1, TRIES + 1):
        have = os.path.getsize(part) if os.path.exists(part) else 0
        req = urllib.request.Request(url, headers={"User-Agent": "drive-your-neighborhood-get-data"})
        if have:
            req.add_header("Range", f"bytes={have}-")
        try:
            with urllib.request.urlopen(req, timeout=STALL) as r:
                if have and r.status != 206:          # the server ignored the range: start again
                    have = 0
                total = have + int(r.headers.get("Content-Length") or 0)
                mode = "ab" if have else "wb"
                t0, last = time.time(), 0.0
                with open(part, mode) as f:
                    while True:
                        b = r.read(CHUNK)
                        if not b:
                            break
                        f.write(b)
                        have += len(b)
                        if time.time() - last > 5:
                            last = time.time()
                            pct = f"{100 * have / total:.0f} %" if total else human(have)
                            say(f"    {pct} at {human(have / max(time.time() - t0, 1e-3))}/s")
            if total and have < total:
                raise OSError(f"stopped at {have} of {total} bytes")
            os.replace(part, dest)
            return dest
        except urllib.error.HTTPError as e:
            if e.code == 416 and have:                 # already complete
                os.replace(part, dest)
                return dest
            if e.code in (403, 404):
                raise SystemExit(f"Not found: {url} (HTTP {e.code}). Is the release published, and does it have this file?")
            say(f"    try {attempt} of {TRIES} failed: HTTP {e.code}")
        except (OSError, urllib.error.URLError) as e:
            say(f"    try {attempt} of {TRIES} failed: {e}")
        time.sleep(min(60, 3 * attempt))
    raise SystemExit(f"Could not download {url} after {TRIES} tries.")


def safe_members(z, dest):
    """The members of the zip, with their final paths; stops if one would land outside dest."""
    root = os.path.realpath(dest)
    out = []
    for info in z.infolist():
        name = info.filename
        if name.endswith("/"):
            continue
        if name.startswith(("/", "\\")) or ":" in name or "\\" in name or any(p in ("", ".", "..") for p in name.split("/")):
            raise SystemExit(f"Refusing a strange path in the zip: {name!r}")
        target = os.path.realpath(os.path.join(root, *name.split("/")))
        if not target.startswith(root + os.sep):
            raise SystemExit(f"Refusing a path outside the folder: {name!r}")
        out.append((info, target))
    return out


def long_path(p):
    """On Windows a path of 260 characters or more fails unless it carries the \\\\?\\ prefix. Some file names in
    downloads.zip are long, so a folder deep inside the user's profile is enough to reach it."""
    if os.name == "nt" and len(p) >= 240 and not p.startswith("\\\\?\\"):
        return "\\\\?\\" + os.path.abspath(p)
    return p


def unpack(zpath, dest):
    with zipfile.ZipFile(zpath) as z:
        members = safe_members(z, dest)
        need = sum(i.file_size for i, _ in members)
        free = shutil.disk_usage(dest).free
        if need > free:
            raise SystemExit(f"Not enough disk: {os.path.basename(zpath)} needs {human(need)} and there are {human(free)} free.")
        for info, target in members:
            os.makedirs(long_path(os.path.dirname(target)), exist_ok=True)
            tmp = long_path(target + ".part")
            with z.open(info) as src, open(tmp, "wb") as dst:      # zipfile checks the CRC of each member as it reads
                shutil.copyfileobj(src, dst, CHUNK)
            os.replace(tmp, long_path(target))
        return len(members), need


def main():
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    a.add_argument("--only", help="comma-separated parts: " + ", ".join(dict.fromkeys(short(n) for n in read_sums())))
    a.add_argument("--from", dest="source", help="a local folder or a web address with the .zip files")
    a.add_argument("--tag", help="the release tag (default: the latest release)")
    a.add_argument("--dest", default=HERE, help="where to unpack (default: this folder)")
    a.add_argument("--keep-zips", action="store_true", help="keep the downloaded .zip files in DEST/.downloads")
    a.add_argument("--list", action="store_true", help="only list the parts and whether they are already unpacked")
    o = a.parse_args()

    sums = read_sums()
    want = list(sums)
    if o.only:
        keys = {k.strip() for k in o.only.split(",") if k.strip()}
        unknown = keys - {short(n) for n in sums}
        if unknown:
            raise SystemExit("Unknown part(s): " + ", ".join(sorted(unknown)))
        want = [n for n in sums if short(n) in keys]
    dest = os.path.abspath(o.dest)
    os.makedirs(dest, exist_ok=True)
    done_dir = os.path.join(dest, ".downloads")
    if o.list:
        for n in want:
            say(f"  {n:20s} {'unpacked' if unpacked(os.path.join(done_dir, n + '.unpacked'), sums[n]) else 'not here'}")
        return 0

    local = bool(o.source) and urllib.parse.urlparse(o.source).scheme not in ("http", "https", "file")
    url = None if local else base_url(o.source, o.tag)
    os.makedirs(done_dir, exist_ok=True)
    t0 = time.time()
    for n in want:
        mark = os.path.join(done_dir, n + ".unpacked")
        if unpacked(mark, sums[n]):
            say(f"{n}: already unpacked")
            continue
        if local:
            zpath = os.path.join(o.source, n)
            if not os.path.isfile(zpath):
                raise SystemExit(f"{n} is not in {o.source}")
        else:
            zpath = os.path.join(done_dir, n)
            if not (os.path.isfile(zpath) and sha256(zpath) == sums[n]):
                say(f"{n}: downloading")
                download(url + urllib.parse.quote(n), zpath)
        say(f"{n}: checking")
        got = sha256(zpath)
        if got != sums[n]:
            if not local:
                os.remove(zpath)
            raise SystemExit(f"{n}: SHA-256 does not match (expected {sums[n]}, got {got}). Run it again to download it anew.")
        say(f"{n}: unpacking")
        files, size = unpack(zpath, dest)
        with open(mark, "w", encoding="utf-8") as f:
            f.write(sums[n])
        say(f"{n}: {files} files, {human(size)}")
        if not local and not o.keep_zips:
            os.remove(zpath)
    say(f"Done in {time.time() - t0:.0f} s. The data is in {dest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
