"""Compare two actual native exports without extracting or rewriting them."""
from hashlib import file_digest
from pathlib import Path
import sys
from zipfile import BadZipFile, ZipFile


REQUIRED = {"tentacle.000", "tentacle.001"}


def members(path):
    with ZipFile(path) as archive:
        names = archive.namelist()
        if len(set(names)) != len(names):
            raise ValueError(f"{path.name}: ZIP contains duplicate file names.")
        missing = REQUIRED - set(names)
        if missing:
            raise ValueError(f"{path.name}: linked game files missing: {', '.join(sorted(missing))}")
        result = {}
        for name in sorted(names):
            if name in REQUIRED and archive.getinfo(name).file_size == 0:
                raise ValueError(f"{path.name}: linked game file is empty: {name}")
            with archive.open(name) as contents:
                result[name] = file_digest(contents, "sha256").hexdigest()
        return result


def compare(first, second):
    left, right = members(first), members(second)
    different = [name for name in sorted(left.keys() | right.keys()) if left.get(name) != right.get(name)]
    if different:
        raise ValueError("ZIP members differ: " + ", ".join(different))
    with first.open("rb") as left_file, second.open("rb") as right_file:
        left_hash = file_digest(left_file, "sha256").hexdigest()
        right_hash = file_digest(right_file, "sha256").hexdigest()
    if left_hash != right_hash:
        raise ValueError("ZIP encoding or metadata differs; members are byte-identical.")
    return left_hash, left


if __name__ == "__main__":
    try:
        archive, files = compare(*map(Path, sys.argv[1:]))
    except (OSError, ValueError, BadZipFile) as error:
        raise SystemExit(str(error))
    print("ZIP SHA-256:", archive)
    for name, digest in files.items():
        print(f"{digest}  {name}")
