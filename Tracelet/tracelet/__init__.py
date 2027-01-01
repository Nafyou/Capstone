"""Eager, first-order reverse mode over small real arrays."""

from .tensor import Tensor
from .equilibrium import equilibrium

__all__ = ["Tensor", "equilibrium"]
