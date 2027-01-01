"""Compare the cost of differentiating the solution vs tracing each step."""

import statistics
import time
import numpy as np
from tracelet import Tensor, equilibrium


def unroll(w, b, steps):
    z = Tensor(np.zeros_like(b.data))
    for _ in range(steps):
        z = (w @ z + b).tanh()
    return z


def measure(q):
    weights = q * np.array([[.95, .05], [.05, .95]])
    drive = np.array([[.001], [.002]])
    _, diag = equilibrium(weights, drive)

    def trial(implicit):
        w, b = Tensor(weights), Tensor(drive)
        start = time.perf_counter()
        if implicit:
            z, _ = equilibrium(w, b)
        else:
            z = unroll(w, b, diag.iterations)
        z.backward(np.ones_like(drive))
        ms = 1000 * (time.perf_counter() - start)
        return ms, z.nodes(), np.concatenate((w.grad, b.grad), axis=1)

    a, b = trial(True), trial(False)
    gap = float(np.max(np.abs(a[2] - b[2])))
    times = np.array([(trial(True)[0], trial(False)[0]) for _ in range(9)])
    medians = [statistics.median(c) for c in times.T]
    print(f"{q:.2f} {diag.iterations:5d} {a[1]:4d}/{b[1]:4d} "
          f"{gap:.2e} {medians[0]:7.3f}/{medians[1]:7.3f}")


if __name__ == "__main__":
    print("q    steps nodes I/U  max gap   ms I/U")
    for strength in [0.2, 0.8, 0.98]:
        measure(strength)
