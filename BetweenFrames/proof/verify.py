#!/usr/bin/env python3
"""Independent brute-force coordinate check; requires Python and NumPy."""
import math
import numpy as np

pitch, diameter, n = 1., .8, 16
coords=np.array([(i-(n-1)/2,j-(n-1)/2) for i in range(n) for j in range(n)],dtype=np.float64)*pitch
ends=np.stack((-coords[:,1],coords[:,0]),axis=1)
a,b=np.triu_indices(n*n,k=1)
d2=diameter**2
epsilon=1e-10  # squared distances near tangency
threshold=(diameter-1/math.sqrt(2))/(1-1/math.sqrt(2))
times=np.linspace(0,1,201)

def positions(t,bend):
    angle=math.pi*t/2
    turn=np.array([[math.cos(angle),-math.sin(angle)],[math.sin(angle),math.cos(angle)]])
    arc=coords@turn.T
    chord=(1-t)*coords+t*ends
    return (1-bend)*chord+bend*arc

for bend,expected,expected_touch in [(0.,480,0),(.31,480,0),(threshold,0,480),(.32,0,0),(1.,0,0)]:
    np.testing.assert_allclose(positions(0,bend),coords,rtol=0,atol=1e-13)
    np.testing.assert_allclose(positions(1,bend),ends,rtol=0,atol=1e-13)
    mins=[]; overlaps=[]; touch=[]
    for t in times:
        p=positions(float(t),bend)
        delta=p[a]-p[b]
        distances=np.einsum('ij,ij->i',delta,delta)
        mins.append(math.sqrt(float(distances.min())))
        overlaps.append(np.count_nonzero(distances<d2-epsilon))
        touch.append(np.count_nonzero(np.abs(distances-d2)<=epsilon))
        assert overlaps[-1] in (0,480)
    analytic=(1-bend)/math.sqrt(2)+bend
    assert abs(min(mins)-analytic)<1e-12
    assert max(overlaps)==expected
    # Test contact specifically at midpoint; discrete samples elsewhere might touch.
    assert touch[len(times)//2]==expected_touch
    print(f'bend {bend:17.14%} | min spacing {min(mins):.15f} | max overlaps {max(overlaps):3} | midpoint contact {touch[len(times)//2]:3}')

print(f'PASS: {len(a)} unordered pairs × {len(times)} timestamps × 5 settings = {len(a)*len(times)*5:,} pair-time checks')
