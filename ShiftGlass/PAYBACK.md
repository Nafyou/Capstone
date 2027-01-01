# Payback instrument
This is a reusable scenario calculator, **not actual company economics or a quote**. All nine defaults are illustrative in USD, adjustable via icon inputs with accessible titles. Human cost uses manual minutes per successful task; manual failures, equipment and maintenance assumed zero (conservative for a robot comparison). Robot cost assumes every attempt consumes the stated supervision time, failure retries continue until success, independent constant success probability, and each failed attempt adds the stated rework cost beyond its supervision. Both routes deliver the same required good tasks per month; unit economics require sufficient throughput. No hardware sizing, safety, demand forecasting or guarantee of capacity.

For good monthly volume V, success fraction p, equipment E, setup S, recurring maintenance M, wage w (loaded $/hour), manual m minutes/good task, robot supervision h minutes/attempt, extra rework c dollars per failure:

- Expected robot attempts = V/p; failed attempts = V/p - V.
- Human operating cost = V*m*w/60.
- Robot operating cost = M + V*h*w/(60*p) + (V/p - V)*c.
- Cumulative human cost at month t = t × human operating cost.
- Cumulative robot cost = E + S + t × robot operating cost.
- Monthly cost difference D = manual - robot. Payback (continuous fractional months) = (E+S)/D if D>0; infinity if D≤0 and capital>0 or ongoing cost is worse; zero if capital=0 and robot operating cost ≤ human.
- Gross scheduled labor hours freed = V*m/60 - V*h/(60*p), excludes any extra labor represented by rework cost. Hours may be negative.
- Each sensitivity row changes only one input ±20%, bounded to valid range; middle remains baseline. Displayed months are rounded. Curves span a 12–120 month horizon as needed, or 36 if no payback; the exact numeric result is displayed even if outside the graph.

Defaults: $22k equipment + $8k setup, $350/mo recurring, $28/h, 4 manual min vs 0.8 supervision min/attempt, 94% success, $2 extra failure cost and 2,000 good tasks/mo. Human cost $3,733.33/mo; robot $1,399.65/mo; estimated cost difference $2,333.69/mo; parity 12.8552 months; gross labor hours freed 104.96/mo. These are scenario outputs, not measured results. The calculator does not assign revenue to saved hours automatically; the loaded wage implicitly assumes those hours can be monetized/redeployed at that rate. If not, reduce the wage or compare against actual avoidable costs. Electricity, financing/discount rate, tax, residual value, idle capacity, downtime and replacement not explicitly modeled; include relevant recurring amounts in maintenance or modify the model.

Run node payback-test.cjs from this folder. Includes hand-calculated fixture, no-payback/zero-volume/zero-capital/invalid cases, directional sensitivity, extreme bounded inputs and mocked DOM interaction through the same shipped script. Browser appearance/touch accessibility and all real-world inputs remain unverified.
