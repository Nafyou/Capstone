import numpy as np


def _sum_to(x, shape):
    """Adjoint of broadcasting: fold missing axes, then repeated axes."""
    while x.ndim > len(shape):
        x = x.sum(axis=0)
    axes = tuple(i for i, n in enumerate(shape) if n == 1)
    return x.sum(axis=axes, keepdims=True).reshape(shape)


class Tensor:
    """Each operation records its inputs and a vector-Jacobian product."""

    __array_priority__ = 1000

    def __init__(self, value, parents=(), pullback=None):
        if np.iscomplexobj(value):
            raise TypeError("Only real values are supported")
        self._data = np.array(value, dtype=np.float64, copy=True)
        if not np.isfinite(self._data).all():
            raise ValueError("Nonfinite tensor")
        self._data.flags.writeable = False
        self._parents = parents
        self._pullback = pullback
        self.grad = None

    @property
    def data(self):
        return self._data.view()

    @staticmethod
    def wrap(x):
        return x if isinstance(x, Tensor) else Tensor(x)

    def _ordered(self):
        seen, stack = set(), [(self, False)]
        while stack:
            node, expanded = stack.pop()
            if expanded:
                yield node
            elif node not in seen:
                seen.add(node)
                stack.append((node, True))
                stack.extend((p, False) for p in node._parents)

    def nodes(self):
        return sum(1 for _ in self._ordered())

    def backward(self, seed=None):
        """Overwrite gradients on the reachable graph. No global tape."""
        if seed is None:
            if self._data.size != 1:
                raise ValueError("Provide a seed for a nonscalar output")
            seed = np.ones_like(self._data)
        seed = Tensor(seed)._data
        if seed.shape != self._data.shape:
            raise ValueError("Seed must match output shape")
        pending = {self: seed}
        for node in reversed(list(self._ordered())):
            adjoint = pending.pop(node)
            if not np.isfinite(adjoint).all():
                raise FloatingPointError("Nonfinite gradient")
            node.grad = adjoint.copy()
            if node._parents:
                parts = node._pullback(adjoint)
                for parent, part in zip(node._parents, parts, strict=True):
                    if part.shape != parent._data.shape:
                        raise ValueError("Invalid pullback shape")
                    pending[parent] = pending.get(parent, 0.) + part

    def _binary(self, other, op, vjp):
        other = Tensor.wrap(other)
        a, b = self._data, other._data

        def pullback(g):
            da, db = vjp(g, a, b)
            return _sum_to(da, a.shape), _sum_to(db, b.shape)

        return Tensor(op(a, b), (self, other), pullback)

    def __add__(self, other):
        return self._binary(other, np.add, lambda g, a, b: (g, g))

    __radd__ = __add__

    def __sub__(self, other):
        return self._binary(other, np.subtract, lambda g, a, b: (g, -g))

    def __rsub__(self, other):
        return Tensor.wrap(other) - self

    def __mul__(self, other):
        return self._binary(other, np.multiply, lambda g, a, b: (g*b, g*a))

    __rmul__ = __mul__

    def __truediv__(self, other):
        def vjp(g, a, b):
            # Scale by the denominator before multiplying; g*a can overflow
            # or underflow even when the final gradients are representable.
            scaled_seed = g / b
            return scaled_seed, -scaled_seed * (a / b)

        return self._binary(other, np.divide, vjp)

    def __rtruediv__(self, other):
        return Tensor.wrap(other) / self

    def __matmul__(self, other):
        other = Tensor.wrap(other)
        a, b = self._data, other._data
        if a.ndim != 2 or b.ndim != 2:
            raise ValueError("Matrix product expects two rank-2 tensors")
        return Tensor(a @ b, (self, other), lambda g: (g @ b.T, a.T @ g))

    def __rmatmul__(self, other):
        return Tensor.wrap(other) @ self

    def tanh(self):
        y = np.tanh(self._data)
        return Tensor(y, (self,), lambda g: (g * (1 - y*y),))

    def sum(self):
        return Tensor(self._data.sum(), (self,),
                      lambda g: (np.broadcast_to(g, self._data.shape),))

    def mean(self):
        if self._data.size == 0:
            raise ValueError("Mean of empty tensor")
        return self.sum() / self._data.size
