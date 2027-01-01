"""One extra snapshot: identify a *path model*, not just contact in that frame."""
import csv
import math
from collections import Counter
from itertools import combinations
from pathlib import Path

TICKS = tuple(range(10, 1000, 10))  # milliseconds
HINTS = tuple(range(300, 701, 40))
PRIOR = (-40, -20, 0, 20, 40)
FAMILIES = {
    'aligned': PRIOR,
    'wide': tuple(range(-180, 181, 20)),
    'slipped': (-180, -160, -140, 140, 160, 180),
}
MODELS = ('straight', 'turn')
DIAMETER = .8
POINTS = tuple(complex(i - 7.5, j - 7.5) for i in range(16) for j in range(16))


def factor(model, u):
    """Each initial position is multiplied by this complex number."""
    if u <= 0:
        return 1 + 0j
    if u >= 1:
        return 1j
    if model == 'straight':
        return complex(1 - u, u)
    if model == 'turn':
        return complex(math.cos(math.pi*u/2), math.sin(math.pi*u/2))
    raise ValueError(model)


def pairs(z):
    return sum(abs((a-b)*z) <= DIAMETER for a, b in combinations(POINTS, 2))


def pose(model, tick, center):
    # One 200 ms maneuver with stationary tails, inside a one-second log gap.
    return factor(model, (tick - center + 100) / 200)


def active(hint):
    """Pick the strongest worst-case separation of predicted neighbor distances."""
    def margin(tick):
        return min(abs(abs(pose('turn', tick, hint+d)) -
                       abs(pose('straight', tick, hint+d))) for d in PRIOR)
    return max(TICKS, key=margin)


def observe(model, tick, center):
    """Only return the displacement of two labeled neighbors. No time or label."""
    z = pose(model, tick, center)
    a, b = POINTS[:2]
    return (b*z - a*z) / (b - a)


def infer(z):
    # A chord satisfies x+y=1. The quarter-circle satisfies x²+y²=1.
    # They coincide at the logged endpoints; abstain on both or neither.
    straight = math.isclose(z.real + z.imag, 1, abs_tol=1e-9)
    turn = math.isclose(abs(z), 1, abs_tol=1e-9)
    if min(z.real, z.imag) < -1e-9 or straight == turn:
        return None
    return 'straight' if straight else 'turn'


def score(offsets):
    """Exhaustively average uniform random timing; one observation per trial."""
    counts = {k: Counter() for k in ('midpoint', 'uniform', 'hint', 'maximin')}
    for hint in HINTS:
        plan = {'midpoint': (500,), 'uniform': TICKS, 'hint': (hint,),
                'maximin': (active(hint),)}
        for offset in offsets:
            for model in MODELS:
                for policy, times in plan.items():
                    for tick in times:
                        z = observe(model, tick, hint + offset)
                        guess = infer(z)
                        c = counts[policy]
                        c['cases'] += 1
                        c['resolved' if guess == model else 'abstain' if guess is None
                          else 'wrong'] += 1
                        if model == 'straight':
                            c['unsafe'] += 1
                            c['witnessed'] += abs(z) <= DIAMETER
    return counts


def run():
    with Path(__file__).with_name('results.csv').open('w', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(['family', 'policy', 'paired_worlds', 'timings_per_world',
                         'resolved', 'abstain', 'wrong', 'resolved_pct',
                         'direct_contact_pct_given_straight'])
        for family, offsets in FAMILIES.items():
            worlds = len(HINTS) * len(offsets) * len(MODELS)
            for policy, c in score(offsets).items():
                row = [family, policy, worlds, c['cases']//worlds, c['resolved'],
                       c['abstain'], c['wrong'], round(100*c['resolved']/c['cases'], 3),
                       round(100*c['witnessed']/c['unsafe'], 3)]
                writer.writerow(row)
                print(*row)


if __name__ == '__main__':
    run()
