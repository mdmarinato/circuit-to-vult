"""Extract the trained SketchLogic checkpoint from its verified v0.1.0 release."""

import argparse
import hashlib
from pathlib import Path

from PyInstaller.archive.readers import CArchiveReader

RELEASE_SHA256 = "0604f35574fe8dff1b8abf0ef116ce468bb8480f03955317d1e84de6b7cf8c43"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("release", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    with args.release.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != RELEASE_SHA256:
            parser.error("The executable does not match the SketchLogic v0.1.0 release digest.")
    archive = CArchiveReader(str(args.release))
    matches = [name for name in archive.toc if name.replace("\\", "/").split("/")[-1] == "SketchLogic.pt"]
    if len(matches) != 1:
        parser.error("The release must contain exactly one SketchLogic.pt checkpoint.")
    checkpoint = archive.extract(matches[0])
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("xb") as stream:
        stream.write(checkpoint)
    print(f"{hashlib.sha256(checkpoint).hexdigest()}  {args.output}")
