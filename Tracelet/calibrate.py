"""One sensor, two fingers: choose a useful experiment before taking a reading."""

import numpy as np

from tracelet import Tensor, equilibrium

# Left and right command values. All quantities are dimensionless.
POOL = np.array([(a, b) for a in np.linspace(0, 1, 5)
                 for b in np.linspace(0, 1, 5)])
SWAP = np.array([[0., 1.], [1., 0.]])
LEFT = np.array([[1., 0.]])


def predict(params, commands):
    """Unknown left offset and symmetric coupling. Only left pad is read."""
    bias, coupling = map(Tensor, params)
    drive = commands.T + bias * LEFT.T
    state, _ = equilibrium(coupling * SWAP, drive)
    return LEFT @ state, (bias, coupling)


def jacobian(params, commands):
    out, variables = predict(params, commands)
    rows = []
    for seed in np.eye(len(commands)):
        out.backward(seed[None, :])
        rows.append([float(v.grad) for v in variables])
    return np.array(rows)


def choose(params, seen):
    """Greedy local D-optimal design, with a small isotropic prior."""
    j = jacobian(params, POOL)
    information = j[seen].T @ j[seen] + 0.01 * np.eye(2)
    # det(A + v v^T) / det(A) = 1 + v^T inv(A) v.
    gain = (j * np.linalg.solve(information, j.T).T).sum(axis=1)
    gain[seen] = -np.inf
    return int(np.argmax(gain))


def fit(params, x, y):
    for _ in range(6):
        error = predict(params, x)[0].data.ravel() - y
        j = jacobian(params, x)
        step = np.linalg.solve(j.T @ j + 0.01 * np.eye(2), j.T @ error)
        params = np.clip(params - step, [-0.4, 0.], [0.4, 0.8])
    return params


def run(seed, active=True, budget=4):
    if not 1 <= budget <= len(POOL):
        raise ValueError("Probe budget outside pool")
    rng = np.random.default_rng(seed)
    truth = rng.uniform([-0.2, 0.15], [0.2, 0.65])
    # Pre-sample identical noise for each command across policies.
    readings = predict(truth, POOL)[0].data.ravel() + rng.normal(0, 0.01, len(POOL))
    held = rng.uniform(size=(100, 2))
    target = predict(truth, held)[0].data
    params = np.array([0., 0.3])
    used = []
    for _ in range(budget):
        if active:
            idx = choose(params, used)
        else:
            idx = int(rng.choice(np.setdiff1d(np.arange(len(POOL)), used)))
        used.append(idx)
        params = fit(params, POOL[used], readings[used])
    err = predict(params, held)[0].data - target
    return float(np.sqrt(np.mean(err**2))), used


if __name__ == "__main__":
    results = np.array([[run(s, mode)[0] for mode in (True, False)]
                        for s in range(32)])
    print("Seed 0 probes:", POOL[run(0)[1]].tolist())
    print("Mean held-out RMSE (active, random):", results.mean(axis=0))
    print("Paired wins for active:", np.sum(results[:, 0] < results[:, 1]), "/ 32")
