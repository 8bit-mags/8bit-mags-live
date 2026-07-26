# 8bit-mags-live
*1980s home computing magazine programs brought back to life in your browser*

![cover](media/cover.png) ![prog](media/prog.png) ![run](media/run.png)

This project runs programs from 1980s 8-bit home computing magazines live in your browser (live site coming soon). Browse a magazine, click the play button at any program listing, and the program runs right inside the magazine page.

This initial version is a proof of concept, demonstrating only the February 1986 issue of COMPUTE! magazine.  Other issues can be added, see below.

## PROGRESS
- [x] C64 progs, one COMPUTE! issue (proof of concept)
- [ ] CBM progs, all available COMPUTE! issues
- [ ] Atari progs, all available COMPUTE! issues
- [ ] Apple progs, all available COMPUTE! issues
- [ ] CBM, Atari, Apple progs, other 8-bit magazines
- [ ] All progs in one thumbnail gallery page

## BUILD
Requirements:
- Python 3
- Magazine PDF in pdfs/ (e.g. Compute_Issue_069_1986_Feb.pdf).  Obtain mags from [archive.org](https://archive.org/details/compute-magazine).

Build one magazine issue:
```
python tools/build.py compute-069
```
This renders the magazine pages to web/mags/compute-069/*.jpg (150 dpi JPEGs) and produces the program artifacts in web/programs/ (extracted PRGs, and zip bundles of untouched d64 + autostart M3U for disk-dependent programs).

Build all magazine issues:
```
python tools/build.py --all
```

## RUN
From the repo root:
```
python -m http.server 8137
```
Then:
- Open `http://localhost:8137/web/index.html?page=50` in a browser.
- Click ▶ RUN
- Click in the emulator screen and play (tested with basic keyboard input so far).
- Right-click toggles the emulator menu bar, Esc dismisses it.
- ⤢ toggles between maximized and the in-page screen.
- ✕ returns to the magazine.

## HOW IT WORKS

Three main pieces are brought together:
1. **Magazine archive** — Scanned issue PDFs are pre-rendered once to per-page JPEGs (`web/mags/<issue-id>/`) so the reader pages instantly and visitors never download a large PDF (the archive.org approach).
2. **Source code archive** — Programs come from the original companion disk images (`src/<magazine>/*.d64`, `*.d81`). Self-contained programs are extracted into `web/programs/` as PRGs. Programs that load overlays or write files at runtime (`"run"` entries in the manifest) instead ship as a zip of the untouched disk image plus an M3U playlist using vice-libretro's direct-PRG syntax (`disk.d64:program name`) — the emulator mounts an in-memory copy of the original disk and autostarts the named program; disk writes hit the copy, never the archive.
3. **8-bit Emulators** — Stock [EmulatorJS](https://emulatorjs.org) / libretro cores, vendored into `web/vendor/emulatorjs/` so the site is fully self-contained — no CDN or network needed at runtime (`vice_x64` for the C64; to add VIC-20, PET, Plus/4, Atari 800 etc., drop their `<core>-wasm.data` + report into `vendor/emulatorjs/cores/`). Then `web/run.html` hosts the emulator in an iframe, so the reader can spawn and tear down machines freely.

The connective tissue between these three pieces is a per-magazine issue **JSON manifest** (`web/manifests/<issue-id>.json`):
- Maps magazine page numbers to scan pages (`pageOffset`)
- Declares each program's info: system emulator needed, disk image and filename it comes from, and printed listing anchor point

These tools compile the magazine issues into JPEGs and extract the code for emulation:
- `tools/build.py` — Render issue pages, build program artifacts.
- `tools/find_listings.py` — Locate listing starts via the scan's OCR text layer: fuzzy-matches COMPUTE!'s boilerplate blurbs (incl. the MLX-format variant) and emits manifest-ready anchors (found all 13 listing starts, with the 5 C64 programs wired up).
- `tools/d64.py` — Read-only d64/d81 directory list + extract.  Similar to [DirMaster](https://style64.org/dirmaster).
- `tools/detok.py`— Detokenizes a Commodore BASIC PRG so you can check a disk file against the printed listing (verified the disk's MessageMaker matches the printed listing line for line).

Two bits of HTML then run the show:
1. **Reader (`web/index.html`)**
- Pages through pre-rendered JPEGs (web/mags/<issue>/) of the PDF instead of the PDF itself.  This is the archive.org-style approach, with instant page turns and no big, slow PDF downloads.
- Places a ▶ RUN button at each listing's anchor point.
- Programs open maximized (START_MAXIMIZED flag; shrinkable to a smaller screen via the ⤢ toggle).
- Emulator screen is sized to an exact device-pixel multiple of the C64 framebuffer (384x272) so emulated pixels stay uniform at fractional OS scaling (e.g. Windows 125%).

2. **Emulator host (`web/run.html`)**
- All stock EmulatorJS 4.2.3 + libretro vice_x64, vendored locally, configured not patched:
    - Direct Keyboard Input on (raw keys to the C64, not retropad).
    - Uses vice_aspect_ratio "raw" for square pixels (integer scaling).
    - Menu bar hidden while embedded; right-click toggles it, Esc dismisses it (captured so it never reaches the C64 as RUN/STOP).
    - Programs run two ways:
        - Self-contained (BASIC listing): PRG extracted from the d64.
        - Disk-dependent (ML listing): A zip of the d64 plus an M3U using vice-libretro's direct-PRG syntax ("disk.d64:program name") — the core mounts an in-memory copy and autostarts the named program; writes hit the copy, never the archive.

## ADDING A MAGAZINE ISSUE

1. Drop the issue PDF in `pdfs/` and the companion disk image in `src/<magazine>/`.
2. Write `web/manifests/<issue-id>.json` (copy `compute-069.json` as a template).
   List directory contents of a disk with `python tools/d64.py list src/compute/<disk>`.
3. `python tools/build.py <issue-id>` — renders pages (auto-downloads Poppler PDF renderer into  `tools/.cache` on first use) and extracts the programs.
4. Find where each listing starts: `python tools/find_listings.py <pdf> --offset N` scans the scan's OCR text layer for listing-start marker phrases (COMPUTE!'s boilerplate blurb by default; pass `--marker` for other magazines) and prints ready-to-paste manifest `anchors`.  To place an anchor by hand, open the reader with `&debug=1` and shift+click the spot —  the anchor JSON is logged to the console.


## CREDITS

- Magazine archive: [Archive.org](https://archive.org/details/compute-magazine)
- Emulator for browsers: [EmulatorJS](https://github.com/EmulatorJS/EmulatorJS)
- PDF renderer: [Poppler](https://poppler.freedesktop.org/)
- Ideas-to-code: [Claude Fable 5](https://claude.ai)
