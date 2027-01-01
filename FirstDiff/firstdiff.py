"""Independent semantic oracle for a synthetic joint-state vector. No robot I/O."""
import argparse
import json
import itertools
import math
from pathlib import Path

FIXTURE = {
    "state": {"j0.pos": 20, "j0.vel": 2, "j1.pos": 40, "j1.vel": 3},
    "units": {"j0.pos": "deg", "j0.vel": "deg/s", "j1.pos": "deg", "j1.vel": "deg/s"},
    "order": ["j0.pos", "j0.vel", "j1.pos", "j1.vel"],
    "target": {"j0.pos": 22, "j1.pos": 43},
}

def audit(fixture, encoder_indices, decoder_indices):
    """Indices intentionally model two implementations, independent of named oracle."""
    if not isinstance(fixture,dict):
        return {"status":"unknown","reason":"Fixture must be a mapping"}
    order = fixture.get("order")
    state, target, units = (fixture.get(k) for k in ("state", "target", "units"))
    names = ("j0.pos", "j1.pos")
    def finite(x):
        return isinstance(x,(int,float)) and not isinstance(x,bool) and abs(x)<=1e100 and math.isfinite(x)
    if not (isinstance(order,list) and all(isinstance(k,str) for k in order) and
            isinstance(state,dict) and isinstance(target,dict) and isinstance(units,dict) and
            len(order)==len(set(order)) and set(order)==set(state) and
            all(finite(x) for x in state.values()) and
            all(k in state and k in target and finite(target[k]) and units.get(k)=="deg" for k in names) and
            all(isinstance(units.get(k),str) and units[k] for k in order)):
        return {"status":"unknown","reason":"Explicit compatible names, ordering, finite values and known units required"}
    def valid_indices(indices):
        return isinstance(indices,(tuple,list)) and len(indices)==2 and all(type(i) is int and 0<=i<len(order) for i in indices)
    if not valid_indices(encoder_indices) or not valid_indices(decoder_indices):
        return {"status":"unknown","reason":"Invalid explicit two-position index mapping"}
    raw = [state[k] for k in order]
    expected_state = [state[k] for k in names]
    expected_delta = [target[k]-state[k] for k in names]
    expected_target = [target[k] for k in names]
    encoder_state = [raw[i] for i in encoder_indices]
    delta = [target[k]-v for k,v in zip(names,encoder_state)]
    decoder_state = [raw[i] for i in decoder_indices]
    output = [v+d for v,d in zip(decoder_state, delta)]
    enc_names=[order[i] for i in encoder_indices]
    dec_names=[order[i] for i in decoder_indices]
    stages = [
        {"stage":"encode state","expected":expected_state,"observed":encoder_state,"expected_names":list(names),"observed_names":enc_names,"expected_units":["deg","deg"],"observed_units":[units[k] for k in enc_names]},
        {"stage":"encode delta","expected":expected_delta,"observed":delta},
        {"stage":"decode state","expected":expected_state,"observed":decoder_state,"expected_names":list(names),"observed_names":dec_names,"expected_units":["deg","deg"],"observed_units":[units[k] for k in dec_names]},
        {"stage":"decoded target","expected":expected_target,"observed":output},
    ]
    for stage in stages:
        stage["match"] = stage["observed"] == stage["expected"] and stage.get("expected_names")==stage.get("observed_names") and stage.get("expected_units")==stage.get("observed_units")
    return {"status":"pass" if all(s["match"] for s in stages) else "mismatch",
            "endpoint_match":output==expected_target,"first_difference":next((s["stage"] for s in stages if not s["match"]),None),
            "stages":stages}

def stress():
    """Exhaustively reorder a fixed coincident-value schema; no random fixtures."""
    fixture = {**FIXTURE,"state":{"j0.pos":20,"j0.vel":20,"j1.pos":20,"j1.vel":20}}
    counts={"permutations":0,"correct_mapping_passes":0,"legacy_paired_endpoint_matches":0,
            "legacy_paired_semantic_mismatches":0,"legacy_paired_semantically_correct":0}
    for order in itertools.permutations(fixture["order"]):
        f={**fixture,"order":list(order)}
        indices=tuple(order.index(k) for k in ("j0.pos","j1.pos"))
        correct=audit(f,indices,indices)
        legacy=audit(f,(0,1),(0,1))
        counts["permutations"]+=1
        counts["correct_mapping_passes"]+=correct["status"]=="pass"
        counts["legacy_paired_endpoint_matches"]+=legacy["endpoint_match"]
        counts["legacy_paired_semantic_mismatches"]+=legacy["status"]=="mismatch"
        counts["legacy_paired_semantically_correct"]+=legacy["status"]=="pass"
    return counts

REGRESSION = '''#!/usr/bin/env python3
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
'''

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--export-regression",type=Path)
    args=p.parse_args()
    if args.export_regression:
        args.export_regression.write_text(REGRESSION)
        print(args.export_regression)
        return
    report = {
        "fixture":FIXTURE,"wrong_decoder":audit(FIXTURE,(0,2),(0,1)),
        "paired_wrong":audit(FIXTURE,(0,1),(0,1)),
        "correct_control":audit(FIXTURE,(0,2),(0,2)),
        "missing_semantics":audit({**FIXTURE,"units":{}},(0,2),(0,1)),
        "coincident_values":audit({**FIXTURE,"state":{"j0.pos":20,"j0.vel":40,"j1.pos":40,"j1.vel":3}},(0,2),(0,1)),
        "schema_permutation_stress":stress(),
        "scope":"synthetic additive mapping only; no inference of robot semantics or hardware safety"
    }
    print(json.dumps(report,indent=2))

if __name__=="__main__": main()
