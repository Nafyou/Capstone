# CloseCall / Afterimage

What can we infer about a swarm from two position samples one second apart? Here are two paths with **exactly the same endpoints for every ID**. One has 480 intersecting pairs. The other has none.

This is a synthetic kinematic counterexample. Discs can pass through one another; we count overlaps in planned motion, not rigid-body impacts. Timeline playback is slowed and eased for legibility; the displayed millisecond clock tracks simulation time.

## Proof

Start with a 16 × 16 grid centered at zero, unit pitch, radius 0.4. In screen coordinates let each center be z = x + iy. Finish at iz, a clockwise quarter turn. For normalized time t in [0,1]:

- Straight: z(t) = (1 − t + it)z. Every distance shrinks by the same factor √((1 − t)² + t²), minimum 1/√2 at 500 ms. Adjacent pairs touch or overlap when that factor is at most 0.8, from about 235.425 to 764.575 ms. There are 16 × 15 horizontal + 16 × 15 vertical pairs. Every other pair starts at least √2 apart and stays at least 1 apart.
- Circular: z(t) = exp(iπt/2)z. All distances stay constant. The closest center separation stays at 1, greater than 0.8.

The endpoint record cannot establish safety without assumptions about motion between samples. This does not mean all sampling fails, or that the circular motion is equally fast or feasible under every speed limit.

## Reproduce

Run on Linux with Python 3.10+, NumPy, Pillow and ffmpeg with libx264. The renderer prefers installed Space Grotesk Bold and DM Mono Regular, falling back to DejaVu Sans Bold and DejaVu Sans Mono.

    python render.py check   # validates endpoints and 32,640 pairs over 1,001 timestamps per motion; writes preview.jpg
    python render.py         # repeats checks and encodes silent CloseCall-Afterimage.mp4


For the optional warm prediction cut, first render the MP4 above, install DM Mono Regular and Space Grotesk Bold at the paths in fireside.py (or set the paths to local font files), then run `python fireside.py`.
