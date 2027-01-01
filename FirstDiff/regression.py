#!/usr/bin/env python3
"""Run python regression.py wrong (expected FAIL) or python regression.py fixed."""
import sys

if len(sys.argv)!=2 or sys.argv[1] not in ("wrong","fixed","coincident"):
    raise SystemExit("choose wrong, fixed, or coincident")
state = {"j0.pos":20,"j0.vel":2,"j1.pos":40,"j1.vel":3}
if sys.argv[1] == "coincident": state["j0.vel"] = 40
order = ("j0.pos","j0.vel","j1.pos","j1.vel")
units = ("deg","deg/s","deg","deg/s")
raw = [state[k] for k in order]
target = [22,43]
expected_delta = [2,3]  # named positions, independent oracle
indices = (0,2) if sys.argv[1] == "fixed" else (0,1)
decoded = [raw[i]+d for i,d in zip(indices,expected_delta)]
assert decoded == target, f"decode target: got {decoded}, expected {target}"
assert tuple(order[i] for i in indices) == ("j0.pos","j1.pos"), "numeric match hides wrong named channels"
assert tuple(units[i] for i in indices) == ("deg","deg"), "incompatible units"
print("PASS: independently checked target", decoded)
