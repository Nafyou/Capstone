# Capstone · When a robot gets stuck

Two robots each fold 9 of 12 towels without help. Which one should you inspect first?

```text
SFSSSFSSSFSS    Three isolated misses. The next attempt always worked.
SSSSSSSSSFFF    Three misses in a row. The recording ends there.
```

I'd pull the second clip. The same **75% success rate** hides a potential stall.
It could also be a recording that ended too early. This offline tool flags the
difference without guessing why it happened.

## Try the offline viewer

Open [`web/index.html`](web/index.html) locally in a browser. Click a tile to cycle
its result, or type up to 48 attempt codes per trace. The viewer suggests which
clip to inspect first by comparing trailing failures, longest failure runs and
assisted attempts, in that order. Download the comparison as a PNG; it contains
only the attempt codes, counts and suggested review priority. No account, upload
or robot connection. To check the embedded JavaScript scorer against Python:

```sh
python3 verify_web.py   # requires Node.js on PATH
```

## Run the examples

Python 3.9+ and the standard library are enough. From the repo root:

```sh
python3 trace_score.py < example.txt
python3 verify.py
```

Each input line is one session of ordered attempts. Mark an autonomous success
`S`, an unassisted failure `F`, or an attempt with human assistance `H` regardless
of outcome. Use one symbol per attempt, **not** one per camera frame. Pick a
consistent completion criterion before recording, e.g. “folded and placed in the
tray without a person touching it.” Start a new line after a reset. Leave out
names, images and sensor data.

Each nonempty line produces a JSON record. For the second session:

```json
{"attempts":12,"autonomous":9,"assists":0,"bursts":1,"recovered":0,"longest":3,"unresolved":3}
```

- **attempts**, **autonomous**, **assists**: all attempts, count of S, count of H.
- **bursts**: number of contiguous runs of F. **longest**: largest such run, in attempts.
- **recovered**: bursts immediately followed by S, not proof the same towel was fixed.
- **unresolved**: length of the trailing F run. Zero if the session ends with S or H.
  The number of bursts ended by help is `bursts - recovered - (unresolved > 0)`
  with the condition counted as 1 or 0. A standalone H counts as help but ends no burst.

Use LF or CRLF. Blank lines are ignored. Unknown symbols cause a nonzero exit;
discard output from a failed batch, as earlier records may already have been written.

## Check the native scorer

The independent Python implementation counts symbols, matches failure runs with
a regular expression and counts FS transitions. The [Blood](https://github.com/anomalyco/blood)
implementation scans each session once with seven counters. The scoring loop has
constant working space, **not the entire process**: the Blood CLI buffers stdin.
Use bounded files, not a live feed. Neither program connects to a robot.

Tested with Blood 0.0.30 (#b47e811c) and Clang 19.1.7. Install the official
Blood release with its matching standard library and a supported Clang. Point
`BLOOD_CC` to Clang if it isn't on PATH.

```sh
blood lint
blood test --offline
blood build --release --offline -o robot_trace
./robot_trace < example.txt
python3 verify.py --native ./robot_trace --bench
```

The verifier checks hand-scored examples and malformed input, then compares every
output field for all 9,840 nonempty sequences up to length eight plus three long
boundary cases. Without `--native`, it runs only Python smoke tests. The optional
benchmark repeats one synthetic pattern across 100 sessions of 40,000 attempts.

**One Linux x86-64 run** (Python 3.12.16, versions above): all 9,843 comparisons
agreed. Median of five timed processes after one warmup per scorer was 0.6276 s
for Python and 0.0200 s for Blood. This includes startup, pipes and JSON decoding,
not compilation. It compares these implementations on repetitive synthetic input,
not the languages in general or the speed of a physical robot.
