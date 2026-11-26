# Disk Atlas

**See what fills your disk.** Disk Atlas scans a drive and turns it into a zoomable, clickable treemap. Big rectangles are big folders, so the space hogs are easy to spot.

![Disk Atlas showing an example disk](screenshot.png)

**[▶ Try the live demo](https://kingchabo.github.io/disk-atlas/)** (made-up example data)

- **One small Python script.** It only uses the standard library, so there's nothing to install (Python 3.8+).
- **Works on Linux, macOS and Windows.**
- **Private.** The report is a single HTML file on your computer. Nothing is uploaded anywhere.
- **Zoom and drill down.** Scroll or pinch to zoom, drag to move around, and click a folder to open it.
- **"Biggest culprits" list.** It shows the folders where the space actually sits, even when they're buried deep, like a model cache or an old download.
- **Accurate sizes.** It counts real disk usage, counts hard links once and stays on one drive, so mounted drives and `/proc` don't inflate the numbers.
- **Light and dark theme.** The page follows your system setting.

## Quick start

1. **Download** the project: click **Code → Download ZIP** on GitHub and unzip it, or run:
   ```bash
   git clone https://github.com/KingChabo/disk-atlas.git
   cd disk-atlas
   ```
2. **Run the scan:**
   ```bash
   python3 scan.py
   ```
   On Windows, use `python scan.py` (or `py scan.py`).

The script scans your system drive, writes `disk-atlas-report.html` and opens it in your browser. A full drive usually takes between a few seconds and a few minutes.

### More examples

```bash
python3 scan.py ~                     # only your home folder (fast)
python3 scan.py /mnt/data             # another drive or folder
python3 scan.py D:\                   # drive D: on Windows
sudo python3 scan.py /                # include system folders your user can't read
python3 scan.py --no-open -o disk.html  # pick the file name, don't open the browser
python3 scan.py --json scan.json      # also save the raw data
```

| Option | What it does |
|---|---|
| `root` | Folder or drive to scan. The default is your system drive: `/`, `C:\`, or `/System/Volumes/Data` on macOS. |
| `-o, --out FILE` | Where to write the report (default `disk-atlas-report.html`). |
| `--json FILE` | Also save the scan as JSON. You can open that file later in `index.html`. |
| `--min-share N` | Group items smaller than this share of the total into a "small items" block (default `0.0005` = 0.05 %). Smaller values show more detail but make a bigger file. |
| `--cross-mounts` | Also scan other drives that are mounted inside the folder. |
| `--no-open` | Don't open the browser when the scan is done. |

## Using the map

| Action | How |
|---|---|
| Open a folder | Click its rectangle, or click it in the list on the right |
| Go back | Click a part of the path above the map, or **↑ Up one level** |
| Zoom | Mouse wheel, trackpad pinch, two-finger pinch on touch screens, the **− / +** buttons, or the `+` / `-` keys |
| Reset zoom | **Fit** button or the `0` key |
| Move around | Drag the map |
| Details | Hover over a rectangle to see the full path, size, share of the disk and number of files |
| Find the real space hogs | **Biggest culprits** tab |

Colors follow the top-level folders, so you always know which branch you're in. Striped blocks are the grouped "small items".

## How it works

`scan.py` walks the drive with `os.scandir` and adds up the allocated blocks of every file. It counts hard links once and skips symlinks, junctions and other mounted filesystems. It then folds tiny items together, so the result stays small even for drives with millions of files. Finally it puts that data into a copy of `index.html`, which draws the treemap in plain JavaScript with no libraries and no network access except for web fonts.

Want to share a scan, or look at one from another computer? Save it with `--json` and open it with the **Open scan file…** button in `index.html`, or drag the file onto the page.

## FAQ

**Why does the total differ from `df` or Explorer?**
File systems reserve space for themselves (journal, metadata, reserved blocks), and folders you can't read are missing from the scan. Run the scan as admin or root to include those folders.

**Is it safe to run with `sudo`?**
The script only reads folder listings and file sizes. It never opens, changes or deletes files.

**Does it delete anything?**
No. Disk Atlas only shows you where the space goes. Cleaning up is up to you.

## License

[MIT](LICENSE)
