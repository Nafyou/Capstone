# TakeCheck · Before you train

A researcher collected robot demonstrations all afternoon. One faulty segment can waste time later, but one unusual successful recovery may be exactly the example worth keeping. A whole recording collection is too large to inspect every frame. **TakeCheck helps choose where a human should look, not which demonstration should be deleted.**

![Two flagged synthetic demonstrations: injected error vs designed valid motion](review.gif)

## Try the local review station

Open `dist/index.html` directly in a modern browser. No dependencies, upload or server required for the bundled synthetic example. Pick a segment, scrub its action or state trace, mark Keep / Inspect / Review later, and export your decisions. The comparison is unflagged, not certified clean. Review the actual recording in your usual video or episode viewer: the browser does not decode it.

For a real report, Python 3.10+:

```sh
cd core
python3 takecheck.py --fixture --budget 6 --output sample.json
python3 -m unittest -v
python3 benchmark.py
# A real local LeRobot v3 Parquet dataset requires pyarrow.
python3 -m pip install pyarrow
python3 takecheck.py --dataset /path/to/local/dataset --budget 10 --seed 3 --output queue.json
```

Use **Open report** to load that JSON into the browser. Export decisions as a separate JSON; the original dataset is not edited. See `core/API.md` for the input requirements, scoring, trace format and limitations. A report contains data from its source; keep sensitive reports local.

## What we measured

The designed synthetic dataset contains eight 180-frame episodes, four labeled anomalies, and one rare valid unusual-motion episode. Label boundaries are used only for evaluation. With a budget of six windows:

| Method | Labeled events inspected | Overlapping duplicate windows | Rare valid example inspected |
|---|---:|---:|---:|
| Uniform random (100 seeded trials, mean) | 0.82/4 | 0.51 | 15% of trials |
| Highest score | 3/4 | 2 | 1 |
| Highest score without overlap | 4/4 | 0 | 1 |
| Diversity + unflagged control | 4/4 | 0 | 1 |

**Removing overlaps alone ties the diverse queue.** The latter includes an unflagged comparison when available. With a budget of three, diversity and score-only tie on 2/4 events. These are deliberately constructed fixtures; the result is not a field performance claim, and equal window counts are a proxy for equal review time. Rare but valid cases are not automatically rejected. The figure is a feature visualization, not a pose or physics simulator. Normalization is segment-local; compare raw values rather than distances in the display across different segments.

### Real data surprised us

The problem was our detector. On [LeRobot PushT](https://huggingface.co/datasets/lerobot/pusht/tree/7628202a2180972f291ba1bc6723834921e72c19), all 25,650 timestamps across 206 episodes matched the 10 Hz schedule rounded to float32. But successive differences were off by up to 1.53 microseconds. Our initial robust score amplified tiny differences into 130 timing-only flags. Allowing 100 microseconds here reduced flagged frames from **278 to 148**. The remaining outliers are not confirmed errors. This tolerance is a heuristic, not clock calibration. In a 12-window check all three ranked approaches covered 12 distinct episodes without overlaps. We have no evidence yet for better human review speed on PushT.

Reproduce locally by saving only `meta/info.json` and `data/chunk-000/file-000.parquet` from the pinned dataset above with the same relative paths. From `core/`, run `python3 audit_pusht.py /path/to/pusht` with PyArrow installed. It checks both file hashes and repeats the comparison, which should match [audit.json](core/audit.json). No data download or upload happens automatically. The synthetic animation is generated with `python3 render_review.py` from the project root (Pillow and Liberation Sans required). Run `node trace-test.cjs` to check the renderer.

### Why this problem?

Stars tell us where to look, not what to build. [See the evidence and proposed trial](EVIDENCE.md). [LeRobot’s proposed quality command](https://github.com/huggingface/lerobot/pull/5531) ranks episodes. [Quality over Quantity](https://arxiv.org/abs/2603.09056) estimates how examples affect validation loss. We ask a narrower question before training: which moments should occupy the next few minutes of someone's attention?

## Heilmeier's eight questions

1. **Problem:** Researchers need to find questionable moments without watching every frame of every recording. They also need to protect useful unusual behavior from overzealous filtering.
2. **Current practice:** LeRobot users can inspect recordings, run diagnostics, and repair datasets. [LeRobot issue #3760](https://github.com/huggingface/lerobot/issues/3760) is a public starting point. [LeRobot Doctor](https://github.com/jashshah999/lerobot-doctor) already offers diagnostics. Reviewing top scores, sampling randomly, and viewing every clip are legitimate alternatives.
3. **New approach:** A deliberately small, reproducible review queue; rank suspected segments, reduce overlapping recommendations, diversify across episodes and signal types, and place an unflagged comparison among them. The operator sees raw signals, makes the decision, and exports a separate review record. This is not a claim of algorithmic novelty.
4. **Who cares:** Research teams collecting demonstrations and paying for training. They may spend less time locating faults and preserve rare successes. Neither benefit has been measured on human reviewers or trained policies.
5. **What could go wrong:** Velocity-like changes may be good behavior; metadata timing can be quantized; embeddings and mixed units may mislead; a bad demonstration can look normal; the sampler may miss subtle issues. Local loading is memory-bound; no camera/video playback is provided.
6. **Cost:** The synthetic demo runs offline with standard Python and a browser. For a proposed 20-person, 30-minute review test, $500 in participant compensation at $25 each plus staff and preparation; real data labeling and training compute separate and unknown.
7. **Timeline:** Working offline fixture now; proposed 2–3 weeks to reproduce with consented datasets and frozen, labeled cases. Further integration only if findings justify it.
8. **Tests:** Midpoint: compare identical window budgets across random and score baselines, check duplicate effort and retention of rare valid actions. Final: independent operators review blinded recordings under equivalent time, compare recall, false alarms, elapsed time, inter-rater agreement and downstream training only if justified. If the queue does not improve actual review efficiency, keep a simpler sampler.

## Contribute a case

Bring a small anonymized episode excerpt and labels from a robotics task where diagnostics missed a bad take or a large movement was a valuable successful recovery. Tell us how you review it today, what you wish you could locate faster, and which signals are meaningful. Avoid publishing raw private videos or sensitive data.
