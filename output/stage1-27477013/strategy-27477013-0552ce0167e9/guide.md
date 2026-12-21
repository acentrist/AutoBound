# Stage 1 Endless · Steam build 27477013

Detached measurements with synthetic full research, seeded public draws and Stage 1 geometry. Each trial supplies rank-one bodies and equipment. Promotion, absorption, entry and combat use the game handlers. The team does not pay for summons or items. No claim of acquisition from W1 follows.

Checked 323 reference values. 0 require review. See audit.json before interpreting a changed build.

## Preparation

| Plan | Granted bodies | Donors | Prisms | List price in Essence | Slots at entry |
|---|---:|---:|---:|---:|---:|
| route | 146 | 138 | 28 | 77 | 8 |
| lean | 107 | 99 | 5 | 77 | 8 |

Details of every level and recipient are in teams.json. The lean plan changes recipients, levels and coverage together. A loss alone cannot identify a single cause.

## Combat

A jump skips all intervening waves. Each plan stops at its first non-win or time limit. The shadow fraction uses recorded damage callbacks including overkill. Hits count separate ally hurt callbacks. They can include area damage. Miss checks and hurt callbacks have different denominators.

| Plan | Wave | Jump | Source | Result | Seconds | Base HP | Followers in → out | Hurt | Stop ticks | Shadow share |
|---|---:|:---:|---:|---|---:|---:|---:|---:|---:|---:|
| route | 581 | yes | 27 | won | 394.91 | 7 → 7 | 0 → 3 | 0 | 62.3% | 0.000000% |
| route | 811 | yes | 27 | won | 391.02 | 7 → 7 | 3 → 4 | 0 | 61.4% | 11.021015% |
| route | 935 | yes | 25 | won | 399.30 | 7 → 7 | 4 → 4 | 0 | 61.6% | 87.638221% |
| route | 991 | yes | 29 | won | 401.31 | 7 → 7 | 4 → 4 | 0 | 62.8% | 57.347953% |
| route | 992 |  | 21 | won | 368.63 | 7 → 7 | 4 → 4 | 0 | 61.9% | 99.897613% |
| route | 993 |  | 23 | won | 366.19 | 7 → 7 | 4 → 4 | 0 | 65.5% | 96.553779% |
| route | 994 |  | 28 | won | 376.20 | 7 → 7 | 4 → 4 | 0 | 60.6% | 98.175857% |
| route | 995 |  | 25 | won | 358.99 | 7 → 7 | 4 → 4 | 1 | 61.8% | 90.464997% |
| route | 996 |  | 26 | won | 365.53 | 7 → 7 | 4 → 4 | 0 | 59.1% | 99.997369% |
| route | 997 |  | 22 | won | 365.69 | 7 → 7 | 4 → 4 | 0 | 62.4% | 99.014157% |
| route | 998 |  | 24 | won | 364.17 | 7 → 7 | 4 → 4 | 1 | 62.6% | 86.290285% |
| route | 999 |  | 27 | won | 368.00 | 7 → 7 | 4 → 4 | 1 | 62.0% | 75.657557% |
| route | 1000 |  | 30 | won | 376.17 | 7 → 7 | 4 → 4 | 4 | 60.6% | 99.999988% |
| route | 1001 |  | 24 | won | 380.70 | 7 → 7 | 4 → 4 | 0 | 63.1% | 98.154562% |
| lean | 581 | yes | 27 | lost | 32.25 | 7 → 2 | 0 → 0 | 9 | 0.0% | 0.000000% |

## Controlled comparisons

The isolated panels force contact, timers, HP or statuses. These are mechanism checks. Only the route rows above use native encounter HP and timing.

| W1000 contact | Attackers | Active ticks | Miss checks blocked | Hurt | Hurt during status |
|---|---:|---:|---:|---:|---:|
| bash | 2 | 484/900 | 0/26 | 18 | 0 |
| blind | 2 | 414/900 | 9/41 | 22 | 0 |
| chill | 2 | 895/900 | 0/43 | 30 | 30 |
| earthquake | 2 | 128/900 | 0/49 | 34 | 0 |
| fear | 2 | 183/900 | 0/43 | 30 | 0 |
| plain | 2 | 0/900 | 0/55 | 38 | 0 |
| skyward_strike | 2 | 0/900 | 0/55 | 38 | 0 |
| timeless | 2 | 467/900 | 0/26 | 18 | 0 |
| bash | 8 | 894/900 | 0/10 | 8 | 8 |
| blind | 8 | 892/900 | 25/25 | 0 | 0 |
| fear | 8 | 585/900 | 0/28 | 21 | 0 |
| plain | 8 | 0/900 | 0/78 | 59 | 0 |

## Reading the exports

* control.json covers direct hits, boss summons, status clocks and Courier cooldowns.
* recruitment.json contains last-hit controls, follower stats, replacement capacity and boss departure.
* damage.json gives first contact inputs and outputs. A loss of precision on huge HP pools can hide real callbacks.
* scaling.json contains measured growth and host alternatives. Forecasts extrapolate W1000 with identical conditions and constant base damage per second. They are hypothetical.
* supply.json assumes X2, Bloodline, a fixed favorite and ban, a 3.5% free-cell Joker chance, and one or two fixed Jokers. It counts guaranteed pairs only. Miss corrections, assists and changing the cores are outside the model.
* waves.json and waves.csv identify follower cohorts. A new id denotes a newly retained follower on exit. Complete events and setup steps are in raw/results.jsonl.gz.
