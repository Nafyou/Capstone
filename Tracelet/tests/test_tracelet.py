import unittest
import numpy as np

from tracelet import equilibrium, Tensor
from calibrate import run
from benchmark import unroll


def central(f, x, h=1e-6):
    result = np.empty_like(x)
    for index in np.ndindex(x.shape):
        delta = np.zeros_like(x)
        delta[index] = h
        result[index] = (f(x + delta) - f(x - delta)) / (2*h)
    return result


class TensorTests(unittest.TestCase):
    def test_repeated_inputs_and_shared_intermediate(self):
        x = Tensor(3)
        squared = x * x
        answer = squared + x * squared
        for _ in range(2):
            answer.backward()
            self.assertEqual(x.grad, 33)

    def test_broadcast(self):
        x = Tensor(np.arange(6).reshape(2, 3))
        y = Tensor([1., 2., 3.])
        z = Tensor([[1.], [2.]])
        a = Tensor(2.)
        ((x * y - z) / a).sum().backward()
        np.testing.assert_allclose(x.grad, [[.5, 1., 1.5]] * 2)
        np.testing.assert_allclose(y.grad, [1.5, 2.5, 3.5])
        np.testing.assert_allclose(z.grad, [[-1.5], [-1.5]])
        self.assertAlmostEqual(a.grad, -6.25)

    def test_division_gradient_avoids_unnecessary_overflow_and_underflow(self):
        for magnitude in (1e200, 1e-200):
            with self.subTest(magnitude=magnitude):
                numerator = Tensor(magnitude)
                denominator = Tensor(magnitude)
                result = numerator / denominator
                self.assertEqual(result.data.item(), 1.)
                result.backward(magnitude)
                self.assertEqual(numerator.grad.item(), 1.)
                self.assertEqual(denominator.grad.item(), -1.)

    def test_numpy_left_and_chain(self):
        x = Tensor([.1, .2])
        (2. / (np.ones(2) - x).tanh()).mean().backward()
        np.testing.assert_allclose(x.grad, 1/np.sinh(1 - x.data)**2)

    def test_no_input_mutation(self):
        source = np.array([1., 2.])
        x = Tensor(source)
        source[:] = 9.
        np.testing.assert_allclose(x.data, [1., 2.])
        with self.assertRaises(ValueError):
            x.data[0] = 3.

    def test_bad_inputs(self):
        x = Tensor([1., 2.])
        with self.assertRaises(ValueError):
            x.backward()
        with self.assertRaises(ValueError):
            x.backward([1.])
        with self.assertRaises(ValueError):
            Tensor(np.inf)
        with self.assertRaises(ValueError):
            x @ x

    def test_long_tape(self):
        x = y = Tensor(0.)
        for _ in range(1500):
            y = y + x
        y.backward()
        self.assertEqual(x.grad, 1501)


class EquilibriumTests(unittest.TestCase):
    def test_nonsymmetric_batch_against_independent_finite_difference(self):
        w = Tensor([[.10, -.35], [.42, -.04]])
        b = Tensor([[.22, -.22, .2], [.7, .1, -.12]])
        seed = np.array([[.5, -.1, 1.], [1., 2., -1.]])
        z, diag = equilibrium(w, b)
        z.backward(seed)

        def reference(a, c):
            state = np.ones_like(c)
            for _ in range(100):
                state = np.tanh(a @ state + c)
            return (state * seed).sum()

        expected_w = central(lambda a: reference(a, b.data), w.data)
        expected_b = central(lambda c: reference(w.data, c), b.data)
        np.testing.assert_allclose(w.grad, expected_w, atol=1e-8)
        np.testing.assert_allclose(b.grad, expected_b, atol=1e-8)
        self.assertLessEqual(diag.error_bound, 1e-11)

    def test_closed_form_at_zero(self):
        b = Tensor([[0.]])
        state, d = equilibrium([[.99]], b)
        self.assertEqual(d.iterations, 0)
        state.backward()
        self.assertAlmostEqual(float(b.grad.item()), 100.)

    def test_late_convergence(self):
        w, b = Tensor([[.98]]), Tensor([[.001]])
        z, d = equilibrium(w, b, tol=1e-13)
        z.backward()
        grad = b.grad.copy()
        trajectory = unroll(w, b, d.iterations)
        trajectory.backward()
        np.testing.assert_allclose(z.data, trajectory.data, atol=1e-14)
        np.testing.assert_allclose(grad, b.grad, atol=1e-8, rtol=0)
        self.assertEqual(z.nodes(), 3)
        self.assertEqual(trajectory.nodes(), 3*d.iterations + 3)

    def test_refuses_invalid_systems(self):
        for w, b in [([[1.]], [[.1]]), ([[.8, -.4], [0., 0.]], [[0.], [0.]]),
                     ([[.3]], [.2]), ([[.5]], [[], []])]:
            with self.assertRaises(ValueError):
                equilibrium(w, b)
        with self.assertRaises(RuntimeError):
            equilibrium([[.95]], [[.1]], max_steps=1)

    def test_active_and_random_reproducible(self):
        for active in (True, False):
            error, selected = run(0, active)
            self.assertEqual(len(set(selected)), 4)
            self.assertLess(error, .1)
            self.assertEqual(run(0, active), (error, selected))


if __name__ == "__main__":
    unittest.main()
