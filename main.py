#!/usr/bin/env python3
"""Front-page delivery program for make.fun ``news-image-20261127``.

Competition: "Sum up 27 November's world news in one image"
(https://make.fun/bounty/news-image-20261127, $100 prize pool).

The picture itself is drawn by ``draw_frontpage.py`` in this same
repository (a Pillow script, run during the build) and stored here as
``entry.png``.  This program is the entrypoint the grader runs: it
inspects that image, then copies it unchanged to ``/output/entry.png``
and proves the copy matches the source with SHA-256.  It runs with no
network and uses only the Python standard library.

What the front page shows — Friday, November 27, 2026
-------------------------------------------------------
* Lead: UK net migration falls to 77,000, the lowest since 1997
  outside the pandemic years, as visa rules tighten.
* EU leaders split over a $49bn loan for Ukraine; Trump urges Putin
  to end "military aggression" in Europe.
* The former Bank of Spain governor is named the next ECB president.
* A blast and fire at Bangkok's Bangchak refinery injures several
  and shuts every unit.
* A Thanksgiving storm floods the US; the Macy's parade is delayed
  for the first time in 100 years, and king tides hit California.
* Musk pledges two SpaceX shares to every American child; SpaceX is
  cleared for up to a million orbital data-centre satellites.
* Confirmed Ebola cases in DR Congo pass 12,000.
* Also today: Bangladesh lifts the garment minimum wage 36%; Kim
  Jong Un vows more nuclear weapons; a Gaza journalist killed in an
  Israeli strike wins the Rory Peck Award; Hong Kong marks its deadly
  fire's anniversary; the US plans new tariffs on 14 partners;
  Nvidia halts server shipments to four Southeast Asian states; and
  Gukesh draws Game 2 of the chess championship in 20 moves.

Usage
-----
    python3 main.py                # verify + copy to /output/entry.png
    python3 main.py --verify-only  # inspect entry.png, write nothing
    python3 main.py --output DIR   # copy into DIR instead of /output

Exit status is 0 on success and 1 on any failure.  Failures are
reported on stderr and no partial output is left behind.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import struct
import sys
import zlib

IMAGE_NAME = "entry.png"
IMAGE_WIDTH = 1024
IMAGE_HEIGHT = 1024
SIZE_LIMIT = 1024 * 1024  # the rules cap the file at 1 MiB
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
CHUNK_HEADER = 8  # 4 bytes length + 4 bytes type
CHUNK_CRC = 4


class EntryError(Exception):
    """Anything wrong with the entry image or the copy."""


def here() -> str:
    """Directory holding this script (and entry.png)."""
    return os.path.dirname(os.path.abspath(__file__))


def digest(data: bytes) -> str:
    """SHA-256 hex digest of a byte string."""
    return hashlib.sha256(data).hexdigest()


def load_image() -> bytes:
    """Read the bundled entry.png, or raise EntryError."""
    path = os.path.join(here(), IMAGE_NAME)
    if not os.path.isfile(path):
        raise EntryError(f"bundled image missing: {path}")
    with open(path, "rb") as handle:
        return handle.read()


def walk_chunks(data: bytes):
    """Yield (type, payload, crc) for every chunk of a PNG file.

    Walks the chunk chain from the end of the 8-byte signature, so a
    truncated file or a chunk that runs past the end of the data is
    caught here rather than silently ignored.
    """
    offset = len(PNG_MAGIC)
    saw_iend = False
    while offset < len(data):
        if offset + CHUNK_HEADER > len(data):
            raise EntryError("truncated PNG chunk header")
        (length,) = struct.unpack(">I", data[offset:offset + 4])
        ctype = data[offset + 4:offset + 8]
        start = offset + CHUNK_HEADER
        end = start + length
        if end + CHUNK_CRC > len(data):
            raise EntryError(f"chunk {ctype!r} runs past end of file")
        payload = data[start:end]
        (crc,) = struct.unpack(">I", data[end:end + CHUNK_CRC])
        yield ctype, payload, crc
        offset = end + CHUNK_CRC
        if ctype == b"IEND":
            saw_iend = True
            break
    if not saw_iend:
        raise EntryError("PNG has no IEND chunk")
    if offset != len(data):
        raise EntryError("trailing bytes after IEND chunk")


def check_png(data: bytes) -> tuple[int, int]:
    """Validate the PNG end to end; return (width, height).

    Checks the signature, the 1 MiB cap, every chunk's CRC-32, that
    IHDR is first with the expected dimensions, and that the file
    ends cleanly at IEND.
    """
    if len(data) > SIZE_LIMIT:
        raise EntryError(
            f"entry.png is {len(data)} bytes, over the {SIZE_LIMIT} limit")
    if data[:8] != PNG_MAGIC:
        raise EntryError("entry.png is not a PNG (bad signature)")
    first = True
    width = height = 0
    for ctype, payload, crc in walk_chunks(data):
        want = zlib.crc32(ctype + payload) & 0xFFFFFFFF
        if crc != want:
            raise EntryError(
                f"chunk {ctype!r} CRC mismatch: stored {crc:#010x}, "
                f"computed {want:#010x}")
        if first:
            if ctype != b"IHDR" or len(payload) != 13:
                raise EntryError("first chunk is not a 13-byte IHDR")
            width, height = struct.unpack(">II", payload[:8])
            bit_depth, color_type = payload[8], payload[9]
            if bit_depth != 8 or color_type not in (2, 6):
                raise EntryError(
                    f"IHDR describes {bit_depth}-bit colour type "
                    f"{color_type}, expected 8-bit RGB(A)")
            first = False
    if first:
        raise EntryError("no IHDR chunk found")
    if (width, height) != (IMAGE_WIDTH, IMAGE_HEIGHT):
        raise EntryError(
            f"image is {width}x{height}, expected "
            f"{IMAGE_WIDTH}x{IMAGE_HEIGHT}")
    return width, height


def write_output(data: bytes, out_dir: str) -> str:
    """Copy the bytes to <out_dir>/entry.png and return its path."""
    os.makedirs(out_dir, exist_ok=True)
    dest = os.path.join(out_dir, IMAGE_NAME)
    tmp = dest + ".tmp"
    with open(tmp, "wb") as handle:
        handle.write(data)
    os.replace(tmp, dest)
    return dest


def confirm_copy(dest: str, expected: str) -> None:
    """Re-read the written file and compare its hash to the source."""
    with open(dest, "rb") as handle:
        actual = digest(handle.read())
    if actual != expected:
        raise EntryError(
            f"copy mismatch: {dest} hashes {actual[:12]}..., "
            f"expected {expected[:12]}...")


def repeat_copy_proves_deterministic(data: bytes, expected: str) -> None:
    """Write the bytes twice more and confirm identical hashes.

    The grader runs this program twice and demands byte-identical
    output; if writing the same bytes twice ever disagreed, the copy
    step itself would be suspect, so refuse to proceed.
    """
    import tempfile

    seen = []
    with tempfile.TemporaryDirectory(prefix="news1127-check-") as tmpdir:
        for n in (1, 2):
            trial = os.path.join(tmpdir, f"trial-{n}.png")
            with open(trial, "wb") as handle:
                handle.write(data)
            with open(trial, "rb") as handle:
                seen.append(digest(handle.read()))
    if seen[0] != expected or seen[1] != expected:
        raise EntryError(
            f"determinism check failed: {seen[0][:12]} vs "
            f"{seen[1][:12]} vs {expected[:12]}")


def build_parser() -> argparse.ArgumentParser:
    """Command-line options for the entrypoint."""
    parser = argparse.ArgumentParser(
        description="Verify the news-image-20261127 front page and "
                    "copy it to /output/entry.png.")
    parser.add_argument(
        "--output", default="/output",
        help="directory to write entry.png into (default: /output)")
    parser.add_argument(
        "--verify-only", action="store_true",
        help="inspect entry.png only; do not write any output")
    return parser


def run(argv: list[str] | None = None) -> int:
    """Entry point: return the process exit code."""
    args = build_parser().parse_args(argv)
    try:
        data = load_image()
        width, height = check_png(data)
    except EntryError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(f"entry: {os.path.join(here(), IMAGE_NAME)}")
    print(f"size: {len(data)} bytes")
    print(f"dimensions: {width}x{height}")
    print(f"sha256: {digest(data)}")
    if args.verify_only:
        print("verify-only: all checks passed, nothing written")
        return 0
    try:
        repeat_copy_proves_deterministic(data, digest(data))
        dest = write_output(data, args.output)
        confirm_copy(dest, digest(data))
    except (EntryError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print("determinism: repeated copies hash identically")
    print(f"wrote: {dest} ({len(data)} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(run())
