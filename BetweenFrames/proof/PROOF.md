# Between Frames: bend the path, keep the log

Consider a 16 × 16 lattice of discs, pitch 1 and diameter 0.8. Positions are complex numbers, with the origin at the center of the lattice. At each logged endpoint, t = 0 and t = 1, a disc at initial position p starts at p and ends at ip, a quarter-turn. (In screen coordinates this is clockwise.)

Interpolate the **path** as follows, for a bend parameter b between 0 and 1:

    z(t) = (1-b)(1-t+it) + b exp(iπt/2)
    position(p,t) = p z(t)

This is inspired by [Heuristica's calibrated correction](https://nafyou.github.io/heuristica/#loop): find a change that one measurement sees and another ignores. Here, z(t) is the straight interpolation plus b times the difference between the circular path and straight interpolation. This difference vanishes at both sampled times, so the correction preserves the entire endpoint log, even for each disc's ID.

## Why 32% is enough

Every distance between two disc centers is multiplied by |z(t)|. Define x = |t − 1/2| and k = π/2. By rotating the coordinates through −π/4, expanding the squared norm, and using symmetry about the midpoint,

    |z(t)|² = (1-b)²(1/2+2x²) + b²
             + √2 b(1-b)[cos(kx)+2x sin(kx)]

The derivative of the bracket in x is

    (2-k)sin(kx) + 2kx cos(kx).

Both summands are nonnegative for 0 ≤ x ≤ 1/2 because k < 2 and kx ≤ π/4. The polynomial term is also nondecreasing in x. All weights are nonnegative, so the minimum occurs at the midpoint. (For b = 1 the norm is constant.) At the midpoint,

    min |z(t)| = (1-b)/√2 + b.

There are 256 discs, 16×15 horizontal neighbor pairs and 16×15 vertical neighbor pairs, for 480 pairs at distance 1 initially. Every other pair starts at distance at least √2; the minimum scaling factor is at least 1/√2, so those pairs can never have distance below 1 and cannot overlap. Only the 480 nearest-neighbor pairs can overlap.

Strict overlap is center separation less than diameter 0.8. Tangency, with distance exactly 0.8, is contact without overlap. Solving (1-b)/√2 + b = 0.8 gives the exact critical bend

    b* = (0.8 − 1/√2)/(1 − 1/√2)
       = 0.317157287525381… (31.7157287525381…%).

At 31%, midpoint spacing is 0.7979036790187177: all 480 adjacent pairs overlap simultaneously. At 32%, minimum spacing is 0.8008326112068522: no overlaps or tangencies occur anywhere in the path. We recommend labeling 32% as the first safe integer-percent setting in this synthetic model.

The test script independently constructs all 256 coordinates and counts unordered pairs using actual distances rather than a nearest-neighbor shortcut. It checks the minimum distance and overlap count on a time grid for 0%, 31%, 32%, 100%, and the exact threshold. Because floating-point squared distances cannot reliably distinguish tangency from extremely small penetration, the script separately classifies distances within 1e-10 (squared distance) as numerical contact and tests these at the critical bend. The exact derivation, not the time grid alone, establishes the whole-interval bound.

**Limits:** This is a synthetic mathematical disc experiment. It does not establish safety for real robots, independent trajectories, obstacles, acceleration or torque limits, localization error, or unobserved motion. Nor can this experiment establish a collision from identical endpoint logs alone. The transfer uses an existing mathematical pedagogical heuristic; no new theorem about any famous conjecture is claimed.
