# A paired wiring check at one observed boundary

The fixture contains all 80 rows from the project's July 8, 2020 coarse-grid
checkpoint. Its JSON records the original file name and SHA-256. Before running
the new simulations we selected the lexicographically first sampled point with
an opposite-label neighbor in a positive axis direction, considering EK, gKp,
then gKr. That edge differed in EK. Both conductances were 0.03333333333333333.

| EK (mV) | Role | Positive classifications / 10 |
| ---: | --- | ---: |
| -100 | First endpoint | 0 |
| -87.5 | Midpoint | 0 |
| -75 | Second endpoint | 10 |

Seeds 0 through 9 produced ten edge lists. Each list was replayed at all three
coordinates. All ten endpoint pairs changed classification. At these three
coordinates we observed no disagreement across the sampled wirings. This small
experiment leaves open how sharply the transition occurs inside the edge and
how often other regions change classification with wiring.

The detector measures the last somatic interspike interval of the fastest cell
in each population, requires recent activity in both, and accepts rates within
50% relative tolerance. The historical source gives no calibration study for
that threshold. The negative sentinel records failure to meet these criteria.

The [trial record](../evidence/wiring/trials.json) contains software versions,
source revision, detector settings, per-seed edge hashes, and all 30 outcomes.
One additional fresh-process replay of the first saved edge at the first endpoint
returned the same negative sentinel. Reproduce with the full NEURON environment:

```bash
.venv/bin/python pacemakernucleus_3D_code/wiring_experiment.py --output build/wiring
```
