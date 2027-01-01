"""Offline deadline bounds. Never export individual job records."""
from datetime import timedelta
import argparse
import csv
import json
import re
import sys
from pathlib import Path

HEADER = 'job_id,outcome,release_us,start_us,due_us,finish_us'.split(',')


def csv_jobs(path):
    with path.open(encoding='utf-8-sig', newline='') as source:
        reader = csv.reader(source, strict=True)
        if next(reader, None) != HEADER:
            raise ValueError('expected header: ' + ','.join(HEADER))
        for n, row in enumerate(reader, 2):
            if len(row) != 6 or not re.fullmatch(r'[A-Za-z0-9_-]{1,80}', row[0]):
                raise ValueError(f'record {n}: check columns and anonymous ID')
            if not all(re.fullmatch(r'[0-9]{1,18}', x) for x in row[2:]):
                raise ValueError(f'record {n}: expected nonnegative integer microseconds')
            yield row[0], row[1], *map(int, row[2:])


def moro_jobs(directory):
    import pyarrow.parquet as pq
    times = ['release_date', 'start_time', 'due_date', 'finish_time']
    files = sorted(directory.glob('*_jobs.parquet'))
    if len(files) != 9:
        raise ValueError('expected nine MoRoOp shift files')
    for path in files:
        table = pq.read_table(path, columns=['id', 'payload', 'outcome'] + times)
        for key in times:
            if str(table[key].type) != 'timestamp[us, tz=UTC]':
                raise ValueError('unexpected MoRoOp clock')
        for row in table.to_pylist():
            if json.loads(row['payload'])['job_type'] == 'kit supply':
                if not row['id'] or any(row[t] is None for t in times):
                    raise ValueError('incomplete MoRoOp job')
                origin = min(row[t] for t in times)
                yield (path.name, row['id']), row['outcome'], *(
                    (row[t]-origin) // timedelta(microseconds=1) for t in times)


def audit(jobs, advance_s, cut_pct):
    seen = set()
    observed = dict(on_time=0, late=0, failed=0, late_started_after_due=0)
    bounds = dict(instant_execution=0, immediate_start=0, both=0)
    cases = dict(earlier_only=0, shorter_only=0, either=0, needs_both=0, neither=0)
    for n, (job, status, release, start, due, end) in enumerate(jobs, 2):
        if job in seen or not release <= start <= end or status not in ('SUCCESS', 'FAILURE'):
            raise ValueError(f'record {n}: duplicate ID, invalid ordering or unknown outcome')
        seen.add(job)
        if status == 'FAILURE':
            observed['failed'] += 1
            continue
        if end <= due:
            observed['on_time'] += 1
            continue
        observed['late'] += 1
        observed['late_started_after_due'] += start > due
        wait, duration = start-release, end-start
        bounds['instant_execution'] += start <= due
        bounds['immediate_start'] += release + duration <= due
        bounds['both'] += release <= due
        # Scale to hundredths of a microsecond: ties count, no float rounding.
        need = (end-due)*100
        earlier = min(advance_s*1_000_000, wait)*100
        shorter = duration*cut_pct
        if min(earlier, shorter) >= need:
            cases['either'] += 1
        elif earlier >= need:
            cases['earlier_only'] += 1
        elif shorter >= need:
            cases['shorter_only'] += 1
        elif earlier + shorter >= need:
            cases['needs_both'] += 1
        else:
            cases['neither'] += 1
    if not seen:
        raise ValueError('no jobs')
    return dict(jobs=len(seen), observed=observed, independent_ceiling_counts=bounds,
                scenario=dict(advance_s=advance_s, duration_cut_pct=cut_pct,
                              exclusive_late_counts=cases,
                              earlier_alone=cases['earlier_only']+cases['either'],
                              shorter_alone=cases['shorter_only']+cases['either'],
                              combined=observed['late']-cases['neither']),
                scope='Independent timing bounds on late successes only. Not a feasible fleet schedule.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('--moro', action='store_true', help='read MoRoOp parquet directory instead of CSV')
    parser.add_argument('--advance-s', type=int, required=True)
    parser.add_argument('--cut-pct', type=int, required=True)
    args = parser.parse_args()
    if not (0 <= args.cut_pct <= 100 and 0 <= args.advance_s <= 604800):
        parser.error('cut must be 0–100 percent and advance 0–604800 seconds')
    try:
        report = audit((moro_jobs if args.moro else csv_jobs)(args.source), args.advance_s, args.cut_pct)
    except (ImportError, OSError, UnicodeError, csv.Error, KeyError, TypeError, ValueError) as error:
        reason = str(error) if type(error) is ValueError else 'check input, schema and optional Parquet dependency'
        sys.exit('No report: ' + reason)
    print(json.dumps(report, indent=2))
