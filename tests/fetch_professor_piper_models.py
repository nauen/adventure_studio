"""Fetch the five explicitly selected, release-pinned local Piper models.

No dialogue is sent to the model host. Fail closed on file size/hash mismatch.
The binaries are installed only on the local author/CI machine, never committed.
"""
from pathlib import Path
from hashlib import md5
import json, sys, urllib.request

def fetch(manifest, destination):
    spec=json.loads(manifest.read_text())
    tag=spec["pinned_release"]
    assert tag=="v1.0.0"
    destination.mkdir(parents=True,exist_ok=True)
    for model in spec["models"].values():
        for remote,record in model["files"].items():
            file=destination/Path(remote).name
            def valid(path):
                return path.is_file() and path.stat().st_size==record["size_bytes"] and                        md5(path.read_bytes()).hexdigest()==record["md5_digest"]
            if not valid(file):
                url=f"https://huggingface.co/rhasspy/piper-voices/resolve/{tag}/{remote}"
                partial=file.with_suffix(file.suffix+".part")
                with urllib.request.urlopen(url,timeout=120) as source,partial.open("wb") as target:
                    while block:=source.read(1024*1024):target.write(block)
                if not valid(partial):
                    partial.unlink(missing_ok=True)
                    raise ValueError(f"Unverified model file: {file.name}")
                partial.replace(file)
            print(f"Verified {file.name} ({file.stat().st_size} bytes)",flush=True)

if __name__=="__main__":fetch(*map(Path,sys.argv[1:]))
