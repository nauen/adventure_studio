"""Check the legacy debugger advances to the exact requested native address."""
import json
from pathlib import Path
import re
import sys


def parse_stops(text):
    blocks = re.split(r"(?m)^(?:\(scvm\) )?Thread (\d+)\s*$", text)
    rows=[]
    for i in range(1,len(blocks),2):
        data=blocks[i+1].split("(scvm)",1)[0]
        if not re.search(r"(?m)^\s*Flags\s*:\s*.*\bAT_BREAKPOINT\b",data):
            continue
        def number(label):
            value=re.search(r"(?m)^\s*"+label+r"\s*:\s*(\d+)",data)
            assert value, f"Missing {label} in a paused thread"
            return int(value[1])
        rows.append({"thread":int(blocks[i]),"script":number("Script"),
                     "offset":number("Code pointer"),"opcode_start":number("OP start")})
    return rows


for game in ("prof","station"):
    folder=Path(sys.argv[1])/game/"reports"
    result=parse_stops((folder/"debugger.log").read_text(errors="replace"))
    assert [r["offset"] for r in result] == [0,6], (game, result)
    assert all(r["script"]==1 and r["offset"]==r["opcode_start"] for r in result)
    (folder/"pause-points.json").write_text(json.dumps(result,indent=2)+"\n")
    print(game,result)
