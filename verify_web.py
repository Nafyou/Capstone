"""Check the exact scorer embedded in the static viewer (Python + Node only)."""
import itertools
import json
from pathlib import Path
import subprocess

from trace_score import score

ROOT = Path(__file__).parent
html = (ROOT / "web/index.html").read_text(encoding="utf-8")
script = html.split("<script>", 1)[1].split("</script>", 1)[0]
codes = ["".join(p) for n in range(1, 9) for p in itertools.product("SFH", repeat=n)]
codes += ["S" * 47 + "F", "F" * 47 + "H"]
outputs = subprocess.check_output(
    ["node", "-e", script + r"""
const assert=require("node:assert/strict");
const fs=require("node:fs");
assert.throws(()=>score("SF?"));
assert.throws(()=>score(""));
assert.deepEqual(order(score("SFSSSFSSSFSS"),score("SSSSSSSSSFFF")),["B","unresolved"]);
assert.deepEqual(order(score("SH"),score("SS")),["A","assists"]);
assert.deepEqual(order(score("SS"),score("SS")),["",""]);
console.log(JSON.stringify(JSON.parse(fs.readFileSync(0,"utf8")).map(score)));
"""],
    input=json.dumps(codes).encode(),
)
values = json.loads(outputs)
assert len(values) == len(codes)
for trace, actual in zip(codes, values):
    assert actual == score(trace.encode("ascii")), (trace, actual)
print(f"{len(codes):,} traces match Python; invalid strings and inspection order checked.")
