from dataclasses import dataclass

import numpy as np

from .tensor import Tensor


@dataclass(frozen=True)
class Diagnostics:
    iterations: int
    residual: float
    error_bound: float


def equilibrium(weights, drive, *, tol=1e-11, max_steps=5000):
    """Return z = tanh(W z + b) and diagnostics. Columns are independent."""
    weights, drive = Tensor.wrap(weights), Tensor.wrap(drive)
    w, b = weights.data, drive.data
    if (w.ndim != 2 or b.ndim != 2 or not b.size
            or w.shape != (len(b), len(b))):
        raise ValueError("Expected W[n,n], b[n,batch], n and batch positive")
    if not np.isfinite(tol) or tol <= 0 or max_steps < 1:
        raise ValueError("Expected positive finite tolerance and step budget")
    q = np.linalg.norm(w, ord=np.inf)
    if q >= 1:
        raise ValueError("Require maximum absolute row sum < 1")
    z = np.zeros_like(b)
    for step in range(max_steps + 1):
        candidate = np.tanh(w @ z + b)
        residual = float(np.max(np.abs(candidate - z)))
        bound = float(residual / (1 - q))
        if bound <= tol:
            break
        z = candidate
    else:
        raise RuntimeError(f"No convergence in {max_steps} steps; bound={bound:g}")

    def pullback(g):
        # One adjoint system per column, never a trace of the iterations.
        d = 1 - z.T**2
        system = np.eye(len(w)) - w.T[None, :, :] * d[:, None, :]
        adjoint = np.linalg.solve(system, g.T[:, :, None])[:, :, 0]
        db = (d * adjoint).T
        return db @ z.T, db

    return Tensor(z, (weights, drive), pullback), Diagnostics(step, residual, bound)
