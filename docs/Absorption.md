# Absorption timing on build 27477013

After shortening the guide's movement and button waits, **six donors** was the first measured group where a hold was quicker on a protected roster. The gain was only 0.093 s. The player requires at least 0.25 s of estimated benefit after protection. Larger groups matter much more.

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

## How the player decides

The [planner](../lua/policy/Intake/10_hold.lua) first projects the individual decisions. The game can transfer or upgrade an imprint during a hold. AutoBound uses only conversions with the same recipient, donor set, rewards and final imprints. It confirms each required lock on screen before checking the native list again. A donor with a foreign lock remains protected.

The estimate uses 0.495 s per individual conversion, 0.34 s to open and start a hold, the native removal schedule, and 0.65 s per lock operation. A temporary reserve costs two operations. With ten or more waves left or no fixed end, the estimate spreads setup for retained fighters over three groups. Short runs charge the full cost up front. Future groups are uncertain. The session report always counts the actual cost of each toggle.

## Reading campaign results

Each verified launch writes `timing.json`. Its action times are totals. `before_input_s` includes time waiting for a legal Hammer window or a visible target. `input_s` measures the remaining steps, such as movement and drop. `receipt_s` includes native game timing after delivery. The shop summary counts completed visits, including both buying and rerolling. A visit with neither action is empty. `skipped` counts current stock that the policy declined before entry.

When at least one hold finishes, `holds.csv` lists each group and `holds_by_size.csv` groups them by donor count. Setup goes to the first confirmed group that used the lock. Release goes to that same group even if it happened later. Unassigned costs, such as releasing a lock inherited from another launch, appear in the session total. Partial holds never count as successes.

The estimated individual time uses the median of at least three complete single conversions on that same recipient with five marks, multiplied by donor count. It excludes gaps between separate requests. Without enough evidence the estimate stays blank. The session estimate deducts all lock costs and stays blank if any group lacks a comparison. These estimates describe the current launch. The controlled comparison above measured both paths directly.
