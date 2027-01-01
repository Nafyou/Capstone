# FirstDiff

![One arm misses until the signal is corrected](firstdiff.gif)

**The model was right. The robot heard something else.**

Imagine training overnight, then discovering deployment interprets your numbers differently. FirstDiff is an offline prototype for finding that disagreement in a declared motion representation.

## The trap

In a constructed fixture, named positions are 20° and 40°, targets 22° and 43°. Correct offsets: [2, 3]. Positional indexing instead selects a 2°/s velocity as the second position. The wrong decoder returns [22, 5]. With both encoder and decoder wrong, their errors cancel.

Across 24 synthetic state-order permutations, all paired legacy endpoints numerically match; 22 have incorrect mappings, only two are semantically correct. Eight tests pass.

## Run

Open `dist/index.html` for the schematic.

```sh
python3 firstdiff.py
python3 -m unittest -v
python3 regression.py fixed       # passes
python3 regression.py wrong       # expected failure
python3 regression.py coincident  # expected failure despite numerical agreement
```

## Heilmeier's eight questions

1. **Problem:** Detect incompatible motion representations before blaming model weights.
2. **Today:** Debuggers, hooks, configuration checks, round trips. See [LeRobot's guide](https://huggingface.co/docs/lerobot/debug_processor_pipeline), reported [mapping issue #3863](https://github.com/huggingface/lerobot/issues/3863), [policy identity issue #4617](https://github.com/huggingface/lerobot/issues/4617) and [ExecSpec research](https://arxiv.org/abs/2606.03724).
3. **Difference:** Compare intermediate values, names and units to an independent reference; expose the first discrepancy as a replayable test. Broader pipeline integration remains proposed.
4. **Who cares:** Robot-learning researchers migrating datasets and checkpoints. Potentially less diagnosis time and wasted compute; neither measured.
5. **Risks:** Wrong reference, incomplete metadata, stateful transforms, equivalent reorderings. Missing semantics must remain unresolved.
6. **Cost:** Proposed 2–3 engineering days for initial public reproductions; $500 participant compensation for a 20-person review study, excluding staffing.
7. **Timeline:** Two weeks for frozen reproductions and comparative study, contingent on reviewer availability.
8. **Tests:** Target ≥18/20 correctly localized injected defects and ≤1/20 false flags on benign cases. Halve median diagnosis time versus existing tools without reducing accuracy; stop if simpler checks match us.

**Scope:** All current experiments are fabricated additive-mapping fixtures, without model inference, actual robot motion, or hardware safety claims. No research novelty or practical performance advantage has been established.
