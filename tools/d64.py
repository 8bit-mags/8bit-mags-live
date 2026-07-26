#!/usr/bin/env python3
"""Read-only D64/D81 disk image utilities: list directory, extract PRG files.

Usage:
  python d64.py list  <image>
  python d64.py get   <image> <filename> <out.prg>
"""
import sys

# --- D64 (1541) geometry ---
D64_SECTORS = [0, 21,21,21,21,21,21,21,21,21,21,21,21,21,21,21,21,21,
                  19,19,19,19,19,19,19,
                  18,18,18,18,18,18,
                  17,17,17,17,17]  # tracks 1..35 (index 0 unused)

def d64_offset(track, sector):
    return (sum(D64_SECTORS[1:track]) + sector) * 256

# --- D81 (1581) geometry: 80 tracks x 40 sectors ---
def d81_offset(track, sector):
    return ((track - 1) * 40 + sector) * 256

def geometry(data):
    if len(data) in (174848, 175531):          # d64 (with/without error info)
        return d64_offset, (18, 1), (18, 0)    # dir chain start, BAM
    if len(data) == 819200:                    # d81
        return d81_offset, (40, 3), (40, 0)
    raise SystemExit(f"unrecognized image size {len(data)}")

PETSCII_MAP = {}
def petscii_to_ascii(b):
    if 0x41 <= b <= 0x5A: return chr(b + 32)   # unshifted letters -> lower
    if 0xC1 <= b <= 0xDA: return chr(b - 128)  # shifted letters -> upper
    if 0x20 <= b <= 0x5F: return chr(b)
    return '?'

def petname(raw):
    return ''.join(petscii_to_ascii(b) for b in raw.rstrip(b'\xa0'))

FILETYPES = ['DEL', 'SEQ', 'PRG', 'USR', 'REL']

def read_dir(data):
    off, dir_ts, _ = geometry(data)
    track, sector = dir_ts
    entries = []
    seen = set()
    while track != 0 and (track, sector) not in seen:
        seen.add((track, sector))
        base = off(track, sector)
        nt, ns = data[base], data[base + 1]
        for i in range(8):
            e = base + i * 32
            ftype = data[e + 2]
            if ftype == 0:
                continue
            t, s = data[e + 3], data[e + 4]
            name = petname(data[e + 5:e + 21])
            blocks = data[e + 30] + 256 * data[e + 31]
            entries.append({'name': name, 'type': FILETYPES[ftype & 7] if (ftype & 7) < 5 else '???',
                            'track': t, 'sector': s, 'blocks': blocks})
        track, sector = nt, ns
    return entries

def extract(data, entry):
    off, _, _ = geometry(data)
    t, s = entry['track'], entry['sector']
    out = bytearray()
    seen = set()
    while t != 0 and (t, s) not in seen:
        seen.add((t, s))
        base = off(t, s)
        nt, ns = data[base], data[base + 1]
        if nt == 0:
            out += data[base + 2: base + 2 + ns - 1]
        else:
            out += data[base + 2: base + 256]
        t, s = nt, ns
    return bytes(out)

def main():
    cmd = sys.argv[1]
    data = open(sys.argv[2], 'rb').read()
    entries = read_dir(data)
    if cmd == 'list':
        for e in entries:
            print(f"{e['blocks']:4d}  {e['type']}  {e['name']}")
    elif cmd == 'get':
        want = sys.argv[3].lower()
        match = next((e for e in entries if e['name'].lower() == want), None)
        if not match:
            raise SystemExit(f"not found: {want}")
        blob = extract(data, match)
        open(sys.argv[4], 'wb').write(blob)
        load = blob[0] + 256 * blob[1]
        print(f"extracted {match['name']} -> {sys.argv[4]} ({len(blob)} bytes, load addr ${load:04x})")

if __name__ == '__main__':
    main()
