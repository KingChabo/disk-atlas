#!/usr/bin/env python3
"""Disk Atlas - see what fills your disk as a zoomable treemap.

Scans one drive, then writes a single self-contained HTML report and opens it
in your browser. Nothing is uploaded anywhere; the report stays on your machine.

    python3 scan.py                 # scan your system drive
    python3 scan.py ~/              # scan only your home folder
    python3 scan.py D:\\ --no-open   # scan drive D: on Windows, don't open the browser
    python3 scan.py / --json scan.json   # also save the raw scan data

Only the Python standard library is used (Python 3.8+).
"""
import argparse
import json
import os
import platform
import shutil
import stat
import sys
import time
import webbrowser

HERE = os.path.dirname(os.path.abspath(__file__))
IS_WIN = os.name == "nt"


def default_root():
    if IS_WIN:
        return os.environ.get("SystemDrive", "C:") + "\\"
    if platform.system() == "Darwin" and os.path.isdir("/System/Volumes/Data"):
        return "/System/Volumes/Data"  # where user data lives on modern macOS
    return "/"


class Scanner:
    def __init__(self, root, one_fs=True):
        self.root = root
        self.dev = os.stat(root).st_dev
        self.one_fs = one_fs and not IS_WIN
        self.seen = set()
        self.denied = 0
        self.files = 0
        self.last = time.time()

    def usage(self, st):
        # real allocated size where the OS tells us, otherwise the file length
        blocks = getattr(st, "st_blocks", None)
        return blocks * 512 if blocks is not None else st.st_size

    def progress(self, path):
        now = time.time()
        if now - self.last > 0.5:
            self.last = now
            short = path if len(path) < 60 else "…" + path[-59:]
            sys.stderr.write(f"\r  {self.files:>10,} files  {short:<60}")
            sys.stderr.flush()

    def walk(self, path):
        """Return a node dict {n, s, f, c} for a directory."""
        size, files, kids, denied = 0, 0, [], False
        try:
            it = os.scandir(path)
        except OSError:
            self.denied += 1
            return 0, 0, [], True
        self.progress(path)
        with it:
            for e in it:
                try:
                    if e.is_symlink() or (hasattr(e, "is_junction") and e.is_junction()):
                        continue
                    st = e.stat(follow_symlinks=False)
                except OSError:
                    continue
                if stat.S_ISDIR(st.st_mode):
                    if self.one_fs and st.st_dev != self.dev:
                        continue  # another drive or a virtual filesystem mounted here
                    s, f, k, d = self.walk(e.path)
                    s += self.usage(st)
                    node = {"n": e.name, "s": s, "f": f, "c": k}
                    if d:
                        node["x"] = 1
                    kids.append(node)
                    size += s
                    files += f
                elif stat.S_ISREG(st.st_mode):
                    if st.st_nlink > 1 and st.st_ino:
                        key = (st.st_dev, st.st_ino)
                        if key in self.seen:
                            continue  # hard link already counted
                        self.seen.add(key)
                    b = self.usage(st)
                    self.files += 1
                    files += 1
                    size += b
                    kids.append({"n": e.name, "s": b, "file": 1})
        return size, files, kids, denied


def prune(node, minsize):
    """Fold everything smaller than minsize into one 'N small items' node per folder."""
    kids = node.get("c")
    if kids is None:
        return
    keep, rest, restn = [], 0, 0
    for k in kids:
        if k["s"] >= minsize:
            prune(k, minsize)
            keep.append(k)
        else:
            rest += k["s"]
            restn += 1
    keep.sort(key=lambda k: -k["s"])
    if rest > 0:
        keep.append({"n": f"{restn} small items", "s": rest, "other": 1})
    if keep:
        node["c"] = keep
    else:
        del node["c"]


def human(b):
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if b < 1000:
            return f"{b:.1f} {unit}"
        b /= 1000
    return f"{b:.1f} PB"


def main():
    ap = argparse.ArgumentParser(description="Scan a drive and open a zoomable treemap of what fills it.")
    ap.add_argument("root", nargs="?", default=default_root(), help="folder or drive to scan (default: your system drive)")
    ap.add_argument("-o", "--out", default="disk-atlas-report.html", help="report file to write (default: %(default)s)")
    ap.add_argument("--json", metavar="FILE", help="also save the raw scan data as JSON (can be opened in index.html)")
    ap.add_argument("--min-share", type=float, default=0.0005,
                    help="group items smaller than this share of the total (default: %(default)s = 0.05%%)")
    ap.add_argument("--cross-mounts", action="store_true", help="also follow other drives mounted inside the folder")
    ap.add_argument("--no-open", action="store_true", help="don't open the report in the browser")
    args = ap.parse_args()

    root = os.path.abspath(os.path.expanduser(args.root))
    if not os.path.isdir(root):
        sys.exit(f"Not a folder: {root}")
    sys.setrecursionlimit(20000)

    print(f"Scanning {root} …", flush=True)
    t0 = time.time()
    sc = Scanner(root, one_fs=not args.cross_mounts)
    s, f, k, _ = sc.walk(root)
    sys.stderr.write("\r" + " " * 80 + "\r")
    tree = {"n": root, "s": s, "f": f, "c": k}
    prune(tree, max(s * args.min_share, 1))

    du = shutil.disk_usage(root)
    is_admin = (os.getuid() == 0) if hasattr(os, "getuid") else False
    data = {
        "meta": {
            "root": root,
            "sep": os.sep,
            "scanned": time.strftime("%Y-%m-%d %H:%M"),
            "seconds": round(time.time() - t0, 1),
            "deniedDirs": sc.denied,
            "diskTotal": du.total,
            "diskFree": du.free,
            "asUser": not is_admin,
            "minShare": args.min_share,
        },
        "tree": tree,
    }
    blob = json.dumps(data, separators=(",", ":"))

    if args.json:
        with open(args.json, "w", encoding="utf-8") as fh:
            fh.write(blob)

    with open(os.path.join(HERE, "index.html"), encoding="utf-8") as fh:
        page = fh.read()
    safe = blob.replace("</", "<\\/")  # keep folder names from closing the script tag
    page = page.replace("<!--ATLAS_DATA-->", f"<script>window.ATLAS_DATA = {safe};</script>", 1)
    out = os.path.abspath(args.out)
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(page)

    print(f"Scanned {human(s)} in {f:,} files ({data['meta']['seconds']} s).")
    if sc.denied:
        print(f"{sc.denied} folders could not be read. Run as admin/root to include them.")
    print(f"Report: {out}")
    if not args.no_open:
        webbrowser.open("file://" + out.replace(os.sep, "/") if not IS_WIN else out)


if __name__ == "__main__":
    main()
