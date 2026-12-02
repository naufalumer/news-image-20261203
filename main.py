#!/usr/bin/env python3
"""news-image-20261203: copy the entry image to the output directory.

The entry image (entry.png, 1024x1024, drawn by render.py with PIL from
the verified news facts in NEWS_FACTS.md) ships in this repository. This
program validates the PNG chunk chain, then copies it byte-for-byte to
$MAKEFUN_OUTPUT_DIR/entry.png (default /output/entry.png) and reads it
back to prove the copy is identical. No network, no model call, fully
deterministic: the same input bytes always produce the same output bytes.
"""
import hashlib
import os
import struct
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "entry.png")


def validate_png(data):
    """Validate the PNG chunk chain; raise ValueError on any defect."""
    if len(data) < 8 or data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not a PNG file (bad signature)")
    pos = 8
    seen_ihdr = False
    seen_iend = False
    while pos < len(data):
        if pos + 8 > len(data):
            raise ValueError("truncated chunk header at offset %d" % pos)
        length, ctype = struct.unpack(">I4s", data[pos:pos + 8])
        end = pos + 8 + length + 4
        if end > len(data):
            raise ValueError("truncated %s chunk at offset %d" % (ctype, pos))
        chunk = data[pos + 4:end - 4]
        stored_crc, = struct.unpack(">I", data[end - 4:end])
        actual_crc = zlib.crc32(chunk) & 0xFFFFFFFF
        if stored_crc != actual_crc:
            raise ValueError("bad CRC32 in %s chunk" % ctype.decode("latin1"))
        if not seen_ihdr:
            if ctype != b"IHDR":
                raise ValueError("first chunk is not IHDR")
            if length != 13:
                raise ValueError("IHDR has wrong length")
            width, height = struct.unpack(">II", chunk[4:12])
            if (width, height) != (1024, 1024):
                raise ValueError("expected 1024x1024, got %dx%d" % (width, height))
            seen_ihdr = True
        if ctype == b"IEND":
            seen_iend = True
            pos = end
            break
        pos = end
    if not seen_iend:
        raise ValueError("missing IEND chunk")
    if pos != len(data):
        raise ValueError("trailing bytes after IEND (%d bytes)" % (len(data) - pos))


def main():
    with open(SRC, "rb") as f:
        data = f.read()
    validate_png(data)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "entry.png")
    with open(out_path, "wb") as f:
        f.write(data)
    with open(out_path, "rb") as f:
        written = f.read()
    if written != data:
        raise ValueError("read-back mismatch: output differs from entry.png")
    print("wrote %s (%d bytes, sha256 %s)"
          % (out_path, len(data), hashlib.sha256(data).hexdigest()))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as exc:
        print("error: %s" % exc, file=sys.stderr)
        sys.exit(1)
