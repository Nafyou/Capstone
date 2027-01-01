# Tracelet

**If only one finger of a robot gripper has a working sensor, which finger
should you press to calibrate it?** In this toy model, the agent starts with
the *other* finger. That helps it tell cross-talk apart from sensor bias.

Tracelet is a small, original reverse-mode autodiff engine built on NumPy.
Inspired by the idea of a readable framework like tinygrad, it focuses on
one question: can an agent learn from a system that takes hundreds of steps
to settle without saving those steps for backpropagation?

## Run locally

Python 3.10+ and NumPy. Run from the repository root; no accounts, models
or hardware required.

```sh
python -m venv .venv
source .venv/bin/activate  # Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python calibrate.py
python benchmark.py
```

## A surprising gradient in five lines

```python
from tracelet import Tensor, equilibrium
b = Tensor([[0.]])
z, info = equilibrium([[0.99]], b)
z.backward()
print(info.iterations, round(b.grad.item()))  # 0 100
```

The initial guess of zero already solves the equation. But change the
input ever so slightly, and feedback amplifies that small change a hundredfold
near zero. Differentiating zero executed updates would miss this completely.

For ordinary training without a solver:

```python
from tracelet import Tensor
w = Tensor([[0.], [0.]])
x = Tensor([[1., 0.], [0., 1.], [1., 1.]])
for _ in range(80):
    error = x @ w - [[1.], [2.], [3.]]
    loss = (error * error).mean()
    loss.backward()
    w = Tensor(w.data - 0.25 * w.grad)
print(w.data.round(3))  # [[1.], [2.]]
```

Gradients are overwritten for nodes reached by each backward pass. Supply
a matching seed for outputs with more than one element. Use fresh tensors
for parameter updates. See [the engine](tracelet/tensor.py) for the complete
operation set: real float64 arithmetic with broadcasting, rank-2 matrix
multiplication, tanh, whole-array sum and mean. Only first derivatives.

## Four measurements, two unknowns

[The calibration agent](calibrate.py) estimates the left sensor's offset
and a shared coupling between the two pads. It can choose from 25 pairs of
commands, observes just the left reading, then updates its estimates with
damped Gauss–Newton. It is a deterministic experiment planner, not an LLM.

At every round it recomputes the predicted reading's sensitivity row
`j` for each probe. With past sensitivity rows stacked as `J`, choose the
unused probe maximizing `j (0.01 I + JᵀJ)⁻¹ jᵀ`. By the determinant lemma,
this maximizes the one-step growth of the regularized information
determinant. In plain English: choose a measurement that helps resolve a
parameter direction the previous measurements left uncertain.

| Four probes per trial | Mean held-out RMSE ↓ |
|---|---:|
| Random without replacement | 0.00989204 |
| Active selection | 0.00335523 |

The active agent won **21 of 32** paired trials, not all of them. Each
seed (0–31) shares hidden parameters, Gaussian noise (SD 0.01) per command,
100 noise-free unseen test commands, initialization and fitter between
policies. Only selection changes. These are dimensionless **synthetic**
results: the simulator and fitted model have the same form. This checks
the algorithm in a favorable setting, not its reliability on real sensors.
The active policy also spends more compute per measurement.

## Differentiate the answer

Each column of the input is a separate experiment. For one column:

```text
z = tanh(W z + b)                    fixed point
D = diag(1 - z²)
(I - Wᵀ D) λ = g                     solve for incoming gradient g
∂L/∂b = D λ
∂L/∂W = (D λ) zᵀ                    sum across experiments
```

[The solver](tracelet/equilibrium.py) rejects weights whose maximum absolute
row sum q is ≥ 1. This sufficient contraction condition is conservative.
Given residual r in the max norm, the forward error is at most r/(1−q)
in exact arithmetic. We stop when that bound meets the tolerance or raise
on exhaustion. That is **not** a bound on gradient error. Near q = 1,
sensitivity can be large. A dense solve costs cubic time in the state
dimension and quadratic storage per column.

The design draws on [Xing, Heiden & Macklin, *Hybrid Analytic
Differentiability for Physics Simulation* (2026)](https://arxiv.org/abs/2612.29429):
differentiate a converged solution rather than tracing its solver. Here
the equation is a smooth fixed point, **not** MuJoCo's contact solver.
This is an educational use of implicit differentiation, not a claim of
novel mathematics, a replication of that paper or a fork of tinygrad.

## What gets smaller?

[Benchmark](benchmark.py): same two-state input, identical update count.
Each pair is **implicit / unrolled**. Timings are median milliseconds for
forward + backward over nine runs after one warmup each, excluding graph
counting. Example CPU run, Python 3.12.16 and NumPy 2.3.5:

| q | Updates | Reachable tensors | Max abs gradient gap | ms |
|---:|---:|---:|---:|---:|
| .20 | 12 | 3 / 39 | 5.12e-9 | 0.142 / 0.443 |
| .80 | 92 | 3 / 279 | 5.99e-9 | 1.009 / 5.750 |
| .98 | 921 | 3 / 2766 | 3.35e-8 | 9.419 / 73.025 |

The three tensors are W, b and the output. Node count is not peak memory.
The implicit run includes convergence checks; the unrolled run knows the
step count in advance. One differentiates an approximate equilibrium,
the other a finite computation. The gap compares derivatives of the sum
of outputs with respect to W and b. [Tests](tests/test_tracelet.py) also
check both gradients against central differences using an independent
iteration loop, nonsymmetric weights and multiple right-hand sides.

Timings vary. This compares two implementations in this repository, not
hardware, compilers or other frameworks. No GPU backend, JIT or physical
contact model is included.
