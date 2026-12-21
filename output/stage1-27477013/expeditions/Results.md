# Stage 1 Endless expedition results

**0 continuous W1000 clears. 0 won every wave without losing base HP.**

The archives contain 28 starts and 807 completed battles on Steam build 27477013. 18 starts had a W1000 horizon. 0 attempts ended unresolved. Short reference checks, exploratory changes and repeated draw labels are included. These counts describe the archive and do not estimate a new player's odds.

Each attempt starts at W1 with an empty Stage 1 roster, map seed 44, full synthetic research, 550 Gold, 2 Essence, 7 base HP, Merc Contract and two free core redraws. A private fixed-step driver calls the installed game’s handlers. Saves, achievements and score reporting stay outside the experiment. The simulator does not establish a Steam score.

## Longest verified path

Archive **expedition-27477013-8c2c2d07efa2/1** used **bridge** with draw label **137**. W1–W192 recorded 186 victories, 19 base HP lost before healing, 0 shield activations and 283 ally deaths. Final base HP was -1. The first base loss was W18.

| Event | First wave |
|---|---|
| Hammer acquired | — |
| First Prism W | 52 |
| Phantom deployed | 52 |
| First Prism A | 88 |
| Seraph deployed | 88 |
| First Prism D | — |
| Can compare retention and absorption | — |
| First recruit | — |
| Four followers before and after, with changed IDs | — |
| Followers above half of effective damage | — |
| First gatekeeper above half | — |
| First battle lost | 18 |

## Where the materials came from

Each row covers consecutive waves with the same goal. Counts include all slot, stone and hire receipts, even when the intended symbol differed. The cost counts accepted base wagers and X2 surcharges. It excludes shop purchases and does not subtract income.

| Waves | Goal | Target | Gold | Bodies | Prism W | Legendary W | Prism A | Advanced A | Prism D | Rare D |
|---|---|---|---|---|---|---|---|---|---|---|
| 1–33 | other | W | 17050 | 107 | 0 | 1 | 0 | 2 | 0 | 0 |
| 34–34 | other | A | 450 | 2 | 0 | 0 | 0 | 0 | 0 | 0 |
| 35–54 | other | W | 12500 | 234 | 1 | 2 | 0 | 4 | 0 | 0 |
| 55–57 | other | A | 1750 | 60 | 0 | 0 | 0 | 6 | 0 | 0 |
| 58–58 | other | W | 450 | 11 | 0 | 0 | 0 | 0 | 0 | 0 |
| 59–62 | other | A | 2200 | 47 | 0 | 0 | 0 | 9 | 0 | 0 |
| 63–64 | other | W | 1300 | 47 | 0 | 0 | 0 | 1 | 0 | 0 |
| 65–65 | other | D | 450 | 12 | 0 | 0 | 0 | 0 | 0 | 0 |
| 66–66 | other | A | 450 | 15 | 0 | 0 | 0 | 0 | 0 | 0 |
| 67–68 | other | D | 1050 | 9 | 0 | 0 | 0 | 1 | 0 | 0 |
| 69–76 | other | A | 4850 | 116 | 0 | 0 | 0 | 10 | 0 | 0 |
| 77–78 | other | W | 1100 | 33 | 0 | 0 | 0 | 0 | 0 | 0 |
| 79–79 | other | A | 450 | 22 | 0 | 0 | 0 | 1 | 0 | 0 |
| 80–80 | other | D | 650 | 3 | 0 | 0 | 0 | 0 | 0 | 0 |
| 81–81 | other | A | 1450 | 2 | 0 | 0 | 0 | 0 | 0 | 0 |
| 82–82 | other | W | 1500 | 24 | 0 | 0 | 0 | 4 | 0 | 0 |
| 83–83 | other | A | 1200 | 26 | 0 | 0 | 0 | 2 | 0 | 0 |
| 84–86 | other | D | 2150 | 34 | 0 | 0 | 0 | 1 | 0 | 0 |
| 87–88 | other | A | 1100 | 30 | 0 | 0 | 1 | 3 | 0 | 0 |
| 89–100 | other | W | 7200 | 193 | 0 | 3 | 0 | 2 | 0 | 0 |

See [all intervals](orders.csv) and [the donors that advanced key imprints](donor_path.csv). An imprint level counts only when it increased on the recipient. A later replacement can remove it. A Prism W supplies Majesty. Legendary W supplies Earthquake.

## The transition

This path reached no new follower.

| Gate | HP | Phantom LV | Seraph LV | Elves | Followers | Share | Logged / HP | Followers / HP | Paid hits | Battle seconds | Wall seconds |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 100 | 7 | 1714 | 36 | 3 | 0 | 0.0% | 22.8% | 0.0% | 5 | 29.54 | 1.24 |
| 150 | 7 | 2852 | 208 | 3 | 0 | 0.0% | 99.6% | 0.0% | 3 | 109.27 | 4.8 |

Share divides recorded follower damage by all recorded damage. The next two columns divide recorded totals and follower damage by the lone boss’s maximum HP at first sight. These denominators can differ. Leave the difference unattributed. Paid hits count hurt callbacks on paid fighters, including zero damage. They do not measure base damage.

## Elapsed time

Total time inside this attempt was **0h 07m 01s**. The game reported 2h 32m 39s of combat. The ratio including preparation and output was 21.7×. Launch, shutdown and Python verification are excluded. A battle update is 1/60 s of input time. The game's encounter duration can advance at a different rate.

599 accepted spins took 4.80 s. Other preparation took 1.06 s, combat 414.49 s for 576,231 updates, settlement 0.34 s and wave output 0.60 s. Lua memory is sampled at the end of each wave.

| Waves | Wins | Base loss | Recruits | Follower share | Majority fights | Combat speed | Peak Lua MiB |
|---|---|---|---|---|---|---|---|
| 1–50 | 48 | 5 | 0 | 0.0% | 0 | 36.7× | 84.8 |
| 51–100 | 50 | 0 | 0 | 0.0% | 0 | 23.0× | 98.0 |
| 101–150 | 50 | 0 | 0 | 0.0% | 0 | 22.1× | 147.6 |
| 151–192 | 38 | 14 | 0 | 0.0% | 0 | 20.5× | 196.6 |

## All starts by capture and policy

The W25 column counts 25 consecutive wins with no base loss. Eligibility requires a deployed Phantom, Seraph at LV95 or higher, Overlord and enough Majesty to preserve the strongest aura after absorption. A perfect result requires all 1,000 victories and zero recorded base loss.

| Archive | Policy | Goal | Starts | W25 | Hammer | Seraph | Prism D | Eligible | Recruit | Gate >50% | Best wave | Clears | Perfect |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 5df1ebb50d72 | guard | 1000 | 2 | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 119 | 0 | 0 |
| 5df1ebb50d72 | relay | 1000 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 19 | 0 | 0 |
| 6e05f35168bb | bastion | 1000 | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 20 | 0 | 0 |
| 8c2c2d07efa2 | bridge | 300 | 2 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 192 | 0 | 0 |
| 98baf3ad96bd | harvest | 1000 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 10 | 0 | 0 |
| a8c08ddf23ed | knight | 1000 | 8 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 28 | 0 | 0 |
| bbd650561362 | focus | 90 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 90 | 0 | 0 |
| bbd650561362 | verify | 2 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 2 | 0 | 0 |
| bbd650561362 | verify | 35 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 10 | 0 | 0 |
| d87da84679c6 | focus | 90 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 15 | 0 | 0 |
| ef6462a29368 | focus | 25 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 25 | 0 | 0 |
| ef6462a29368 | verify | 25 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 20 | 0 | 0 |

## Retain or absorb

No controlled comparison is archived. Coexistence on a winning path cannot establish the effect of absorbing Phantom.

The comparison checks all recorded play before the decision, excluding wall time. Different draws, traits or prices invalidate a pair. A repeated label alone gives no guarantee of a match.

## Evidence

See [the start index](attempts.csv), [milestones](milestones.csv), [the selected path](longest.csv) and [machine-readable results](campaigns.json). Each archive contains the raw stream, collector, build hashes, per-wave table and independent accounting checks. No interrupted attempt is resumed or joined to another.
