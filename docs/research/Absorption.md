# Absorption timing on build 27477013

After shortening the guide's movement and button waits, **six donors** was the first measured group where a hold was quicker on a protected roster. The gain was only 0.093 s. New sessions use individual transfers only. The earlier hold comparison remains here as a record of why the player no longer manages groups.

## Paired measurements

One disposable copy of the W59 private checkpoint supplied a fully awakened Seraph with five imprints, including Relentless 5. Seven other units stayed locked. The fixture supplied identical level-one normal D donors by copying the available donor into additional roster slots. Only the test copy had these extra units. The opening transfer exercised Bloodline and was excluded. The game did not enter battle or write a campaign checkpoint during the test.

The test used the visible roster lift, overlap, release, imprint panel and gamepad hold. To measure small or uneconomical holds, the fixture allowed groups down to two and ignored the cost threshold. All donor, eligibility, lock and outcome checks remained active. With one eligible donor, no hold button appeared. Every donor added two levels and the same eight units survived each trial. Other rewards, imprint choices and changed recipients were outside this comparison.

Each size ran three times per method. The order alternated between pairs. Individual timing starts with the first drag request and ends with the last confirmation, including gaps between donors. Hold timing starts at the same point and includes the panel and the final receipt. Press time measures only the interval from native hold activation to the last observed removal. All columns are arithmetic means in seconds. Positive differences favor holding. The [42 pairs](absorption-pairs.csv) retain individual repeats.

| Donors | Individual | Hold | Press to last | Difference |
|---:|---:|---:|---:|---:|
| 2 | 1.003 | 1.283 | 0.953 | −0.280 |
| 3 | 1.504 | 1.750 | 1.417 | −0.245 |
| 4 | 2.001 | 2.169 | 1.835 | −0.167 |
| 5 | 2.506 | 2.556 | 2.225 | −0.051 |
| 6 | 3.012 | 2.919 | 2.584 | 0.093 |
| 7 | 3.516 | 3.248 | 2.915 | 0.268 |
| 8 | 4.021 | 3.551 | 3.217 | 0.469 |
| 9 | 4.532 | 3.832 | 3.500 | 0.700 |
| 10 | 5.020 | 4.109 | 3.776 | 0.911 |
| 12 | 6.063 | 4.670 | 4.336 | 1.393 |
| 14 | 7.029 | 5.233 | 4.902 | 1.796 |
| 16 | 8.046 | 5.790 | 5.458 | 2.256 |
| 20 | 10.068 | 6.910 | 6.576 | 3.158 |
| 24 | 12.083 | 8.037 | 7.701 | 4.046 |

In total each method processed 420 donors. The individual route took 211.212 s. The hold route took 168.172 s plus 5.915 s for seven locks and seven releases, saving 37.125 s. This assumes reuse across all trials. Seven new locks alone cost 4.317 s, enough to outweigh even the 24-donor saving for a single isolated group. The order of panels affected release times. This one machine and roster cannot establish a universal crossover.

## Choice for visible play

A single conversion took roughly half a second and left a checked receipt for exactly one donor. In the live campaign, upgrade opportunities and changes of recipient break up runs of compatible conversions. Keeping the full team locked across a long sequence is optimistic. The player now selects each imprint individually and never starts a group or creates a lock. It can release a saved lock owned by an earlier version when the selected donor requires it.

## Timings on the same wave range

Two visible runs completed W1–57 at the game's 3× setting with 7 HP. The first used the older waits. The second checked current stock before entry and used shorter waits between individual actions. The comparison ends at W57. It excludes the second session's unfinished preparation for W58 and the later continuation.

| W1–57 observation | Earlier waits | Shorter waits |
|---|---:|---:|
| All individual transfers | 745 | 800 |
| Conversions | 604 | 673 |
| Median conversion | 1.0919 s | 0.4918 s |
| 95th percentile conversion | 1.1010 s | 0.5007 s |
| Shop visits | 57 | 32 |
| Skipped from the field | 0 | 25 |
| Visits without a purchase or redraw | 24 | 1 |
| Time in those empty visits | 26.1561 s | 0.3084 s |
| Total preparation | 2,587 s | 1,891 s |
| Total combat | 190 s | 173 s |

The conversion median fell by 55%. The draws differed. Phantom joined at W14 and W7 respectively, and Seraph joined at W23 and W13. These timings describe two observed campaigns. They cannot isolate a speedup for the entire strategy.

## Reading campaign results

Each verified launch writes `timing.json`. Its action times are totals. `before_input_s` includes time waiting for a legal Hammer window or a visible target. `input_s` measures the remaining steps, such as movement and drop. `receipt_s` includes native game timing after delivery. The shop summary counts completed visits, including both buying and rerolling. A visit with neither action is empty. `skipped` counts current stock that the policy declined before entry.

The transfers section groups completed individual actions by their actual imprint effect. Each sample includes the drag, panel, choice and confirmed result. The reported median and 95th percentile exclude incomplete actions, gaps between transfers and any earlier session.
