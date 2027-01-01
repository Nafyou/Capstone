# Deadline audit on MoRoOp: success is not timeliness

An independent read-only aggregate of the public **MoRoOp** AMR operations dataset. The experiment is separate from the synthetic shared operator desk replay in `POOL.md`; MoRoOp does not measure human assistance queues.

## Reproduce

Download only the nine `*_jobs.parquet` files in the jobs subset at the [pinned revision](https://huggingface.co/datasets/Self-Organizing-Production-Logistics/MoRoOp/tree/f453772c9d209988df2f171bb3e5a5f3443d9fa5), retaining the distinct shift filenames in a local directory. No download is performed by this tool.

```sh
python -m pip install pyarrow
python deadline_audit.py /path/to/moro-jobs > aggregate.json
python -m unittest deadline_audit_test.py
```

The script reads only six fields: payload, outcome, release_date, start_time, due_date, finish_time. It emits shift-level and total aggregates, never task identifiers or records. Duplicate shift filenames are rejected. Results below use all nine files in the pinned revision.

## Observed aggregate

| Shift | Kit jobs | SUCCESS | On-time SUCCESS | Late SUCCESS | Already late at start | Median late-success lateness (s) |
|---|---:|---:|---:|---:|---:|---:|
| 07-27 morning | 115 | 115 | 109 | 6 | 6 | 461.615 |
| 07-27 evening | 115 | 114 | 96 | 18 | 13 | 287.945 |
| 07-28 morning | 116 | 116 | 94 | 22 | 15 | 303.535 |
| 07-28 evening | 116 | 116 | 88 | 28 | 20 | 296.075 |
| 07-29 morning | 116 | 116 | 116 | 0 | 0 | n/a |
| 07-29 evening | 116 | 115 | 95 | 20 | 14 | 287.765 |
| 07-30 morning | 114 | 112 | 45 | 67 | 57 | 612.520 |
| 07-31 morning | 115 | 112 | 103 | 9 | 4 | 104.980 |
| 07-31 evening | 115 | 114 | 94 | 20 | 15 | 354.290 |
| **Total** | **1,038** | **1,030** | **840** | **190** | **144** | **377.380** |

Of the 1,382 recorded jobs, 344 non-kit jobs are intentionally excluded and 1,038 kit supply jobs remain. Confirmed SUCCESS: 1,030/1,038 (99.23%). Confirmed on-time SUCCESS: 840/1,038 (80.92%). Eight recorded failures; zero unknown outcomes; zero missing release, start, due, or finish timestamps among kit supply jobs. 144 of the 190 late successes (75.79%) started strictly after their due date; all 190 had evaluable start/due pairs.

| Successful kit job group | n | Median release-to-start (s) | Median start-to-finish (s) |
|---|---:|---:|---:|
| On-time | 840 | 0.990 | 162.530 |
| Late | 190 | 502.985 | 161.205 |

Both timing medians use all jobs in their named group because endpoints are complete in this dataset. These are group summaries, not paired causal comparisons. **A near-identical execution-time median does not imply a queue policy caused lateness.** Release-to-start is an observed timestamp interval, not operator waiting or human labor. This is a laboratory production-logistics scenario with generated job arrivals and deadlines; do not generalize to commercial deployments or service-level commitments.

## Definitions

Only payload job_type exactly equal to "kit supply" enters the denominator. Unknown or malformed task types are counted separately. SUCCESS and FAILURE are taken directly from the outcome field; anything else is unknown, not silently recoded. On-time SUCCESS requires both finish and due timestamps and finish ≤ due; late SUCCESS requires finish > due. Already-late start requires a known start/due pair and start > due. Missing outcomes and timestamps are separately counted; missing does not become observed failure or late. The two confirmed rates use all scoped jobs (so missing records cannot inflate them). Timings use only complete endpoint pairs in the named groups; no imputation. Total median is recomputed across individual observations rather than averaging shift medians.

## Attribution

Jan-Felix Klein and Yongkuk Jeong, KTH Royal Institute of Technology, Self-Organizing Production Logistics project, [MoRoOp dataset](https://huggingface.co/datasets/Self-Organizing-Production-Logistics/MoRoOp), revision f453772c9d209988df2f171bb3e5a5f3443d9fa5, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [Dataset paper: *Autonomous mobile robot operations logistics: a dataset of jobs, dispatch events and robot states* (2026), arXiv:2610.02428](https://arxiv.org/abs/2610.02428). ShiftGlass authored the aggregation and this analysis; no raw data redistributed or claims of author endorsement.
