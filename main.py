"""Copy the pre-rendered entry.png beside this script to the output directory."""

import hashlib
import os
from pathlib import Path
import struct
import sys


def main():
    repository = Path(__file__).resolve().parent
    payload = (repository / "entry.png").read_bytes()
    if len(payload) > 1_048_576:
        raise ValueError("entry.png exceeds the 1,048,576-byte limit")
    if payload[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("entry.png has an invalid PNG signature")
    if len(payload) < 33 or payload[8:16] != b"\x00\x00\x00\rIHDR":
        raise ValueError("entry.png has a missing or truncated PNG IHDR chunk")
    dimensions = struct.unpack_from(">II", payload, 16)
    if dimensions != (1024, 1024):
        raise ValueError(f"entry.png must be 1024x1024; found {dimensions}")

    target = (Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
              / "entry.png").resolve()
    if repository in target.parents:
        raise ValueError("output must be outside the repository directory")
    target.parent.mkdir(parents=True, exist_ok=True)
    source_hash = hashlib.sha256(payload).hexdigest()
    target.write_bytes(payload)
    if hashlib.sha256(target.read_bytes()).hexdigest() != source_hash:
        raise ValueError("output entry.png SHA-256 does not match the source")
    print(f"sha256: {source_hash}")
    print(f"size: {len(payload)} bytes")
    print(f"dimensions: {dimensions[0]}x{dimensions[1]} PNG")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as error:
        print(f"entry copy failed: {error}", file=sys.stderr)
        sys.exit(1)
