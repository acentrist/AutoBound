# Stage 1 Endless expedition results

**1 continuous W1000 clear. 1 won each of the first 1,000 waves without losing base HP.**

The archives contain 69 starts and 6,098 completed battles on Steam build 27477013. 24 starts targeted W1000 or later. 0 attempts ended unresolved. Short reference checks, exploratory changes and repeated draw labels are included. These counts describe the archive and do not estimate a new player's odds.

Each attempt starts at W1 with an empty Stage 1 roster, map seed 44, full synthetic research, 550 Gold, 2 Essence, 7 base HP, Merc Contract and two free core redraws. A private fixed-step driver calls the installed game’s handlers. Saves, achievements and score reporting stay outside the experiment. The simulator does not establish a Steam score.

## Longest verified path

Archive **expedition-27477013-69f2f1cd19b5/3** used **hammer** with draw label **947**. W1–W1000 recorded 1,000 victories, 0 base HP lost before healing, 0 shield activations and 56 ally deaths. Final base HP was 7. The first base loss was never observed.

Hammer of Fate was used on 983 spins. The intended nine cells matched the revealed board on 958 spins. 779 reveals were jackpot boards, including 741 for the selected target. 740 target jackpots paid at least two Prisms of that symbol on the first reveal. Across all Hammer activations, the game marked 1557 guaranteed Prism receipts. X2 was active for 979 spins. The planner reads the full three in-memory reel strips and requests a stop on each reel. Some strip cells can change during rotation. The reveal and actual payout remain authoritative.

| Event | First wave |
|---|---|
| Hammer acquired | 17 |
| First Prism W | 19 |
| Phantom deployed | 21 |
| First Prism A | 30 |
| Seraph deployed | 31 |
| First Prism D | 114 |
| Can compare retention and absorption | 114 |
| First recruit | 114 |
| Four followers before and after, with changed IDs | 118 |
| Followers above half of effective damage | 280 |
| First gatekeeper above half | 300 |
| First battle lost | — |

## W1000 at battle entry

The first wave tracks the identity of each body at battle entry. A later promotion can give it the name shown here. For followers the recruitment wave can precede first deployment. Coordinates are the game’s starting positions.

| Body | Unit | First wave | LV | Slots | Position | Imprints |
|---|---|---|---|---|---|---|
| 47 | High Elf | 15 | 56 | 1 | 357, 176 | Earthquake 1 · Blind 5 |
| 71 | Phantom | 19 | 1317 | 1 | 380, 209 | Majesty 5 · Poison 3 · Volley 5 · Lifesteal 5 · Earthquake 1 |
| 169 | High Elf | 29 | 20 | 1 | 357, 209 | Blind 5 · Earthquake 1 |
| 170 | High Elf | 29 | 19 | 1 | 357, 242 | Blind 5 · Earthquake 1 |
| 188 | High Elf | 30 | 23 | 1 | 317, 176 | Blind 5 · Earthquake 1 |
| 201 | Seraph | 30 | 53911 | 1 | 362, 209 | Execute 5 · Overlord 5 · Relentless 5 · Transfer 4 · Majesty 5 |
| 242 | High Elf | 33 | 23 | 1 | 317, 209 | Blind 5 · Earthquake 1 |
| 2096 | High Elf | 134 | 18 | 1 | 317, 242 | Blind 5 · Earthquake 1 |
| 18803 | Orc Veteran | 988 | — | 0 | 390, 210 | — |
| 18823 | Orc Veteran | 989 | — | 0 | 390, 176 | — |
| 18941 | Orc Veteran | 994 | — | 0 | 390, 242 | — |
| 19006 | Orc Veteran | 997 | — | 0 | 390, 195 | — |

**Cores at entry**

Bloodline Seal (15, first seen W2) · Witch's Torch (27, first seen W5) · Ban Stamp (04, first seen W8) · Hammer of Fate (26, first seen W17) · X2 (07, first seen W21) · Spore Shroom (45, first seen W28) · Old Crown (12, first seen W40) · Wildcard (22, first seen W53)

**Equipment at entry**

Decoy Dummy LV2 (51, first seen W2) · First Aid LV3 (03, first seen W6) · Sturdy Shield LV3 (02, first seen W8) · Dust Cloak LV3 (07, first seen W11) · Archer Manual LV3 (32, first seen W15) · Guardian Blades LV1 (25, first seen W17) · Healing Spring LV2 (11, first seen W19) · Rapid Fire Manual LV2 (38, first seen W38)

The [formation data](formation.json) also list traits, awakenings, attack, period and maximum HP.

## Where the materials came from

Each row covers consecutive waves with the same goal. Counts include all slot, stone and hire receipts, even when the intended symbol differed. The cost counts accepted base wagers and X2 surcharges. It excludes shop purchases and does not subtract income.

| Waves | Goal | Target | Gold | Bodies | Prism W | Legendary W | Prism A | Advanced A | Prism D | Rare D |
|---|---|---|---|---|---|---|---|---|---|---|
| 1–29 | foundation | W | 15050 | 186 | 7 | 1 | 0 | 3 | 0 | 0 |
| 30–35 | archers | A | 3500 | 90 | 0 | 0 | 4 | 11 | 0 | 0 |
| 36–113 | earthquake | W | 51050 | 1425 | 133 | 4 | 2 | 7 | 0 | 1 |
| 114–117 | recruits | D | 2300 | 67 | 0 | 0 | 0 | 0 | 4 | 4 |
| 118–121 | aura | W | 2350 | 76 | 5 | 1 | 0 | 0 | 0 | 1 |
| 122–126 | blind | A | 2900 | 96 | 0 | 0 | 8 | 12 | 0 | 0 |
| 127–133 | power | D | 4050 | 118 | 3 | 0 | 0 | 2 | 2 | 2 |
| 134–1000 | support | A | 888150 | 16731 | 43 | 5 | 1393 | 2020 | 0 | 5 |

See [all intervals](orders.csv) and [the donors that advanced key imprints](donor_path.csv). An imprint level counts only when it increased on the recipient. A later replacement can remove it. A Prism W supplies Majesty. Legendary W supplies Earthquake.

The longest Earthquake order ran for 78 waves, supplying 4 Legendary W and 133 Prism W. Golden Lever appeared in an offer at W60. No paid or free ordinary spin in this interval had an active golden modifier. Its effect on the run is unknown.

## The transition

From W114 through W1000, Seraph and Phantom received credit for 2,485 and 52 kills respectively. The driver observed 300 new follower IDs. On 244 waves, entry and exit both had four followers and the IDs changed. Followers accounted for 52.9% of effective damage in this interval. They exceeded half in 270 of 887 fights.

The damage hook caps each recorded hit at the target’s remaining HP. The denominator includes every recorded source, including unknown ones. It can miss HP removal outside that hook. A high gatekeeper share can coexist with a lower share in ordinary fights. Damage credit, kills and recruitment are counted separately.

Since first recruitment, the deployed Phantom recorded 32 deaths, Seraph 0, other paid fighters 0 and followers 0. Phantom finished alive on 32 occasions when it had died during the fight. This measures exposure. The logs cannot say who would have been hit in its absence.

![Recorded follower damage and gatekeeper times](gatekeepers.svg)

| Gate | HP | Phantom LV | Seraph LV | Elves | Followers | Share | Logged / HP | Followers / HP | Paid hits | Battle seconds | Wall seconds |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 100 | 7 | 699 | 3189 | 5 | 0 | 0.0% | 68.9% | 0.0% | 5 | 27.66 | 1.11 |
| 150 | 7 | 767 | 5634 | 6 | 4 | 19.6% | 27.3% | 5.4% | 1 | 37.95 | 2.17 |
| 200 | 7 | 782 | 8247 | 6 | 4 | 25.8% | 58.0% | 15.0% | 0 | 103.68 | 6.8 |
| 250 | 7 | 823 | 11103 | 6 | 4 | 40.8% | 91.0% | 37.1% | 0 | 131.83 | 8.75 |
| 300 | 7 | 830 | 13964 | 6 | 4 | 61.0% | 98.0% | 59.8% | 0 | 155.61 | 10.72 |
| 350 | 7 | 860 | 16608 | 6 | 4 | 75.7% | 99.6% | 75.5% | 0 | 174.4 | 11.35 |
| 400 | 7 | 866 | 19370 | 6 | 4 | 86.3% | 99.9% | 86.2% | 0 | 190.84 | 13.21 |
| 450 | 7 | 898 | 22339 | 6 | 4 | 93.2% | 99.987% | 93.2% | 1 | 210.58 | 12.86 |
| 500 | 7 | 938 | 25189 | 6 | 4 | 97.7% | 99.998% | 97.7% | 0 | 220.43 | 13.83 |
| 550 | 7 | 966 | 27922 | 6 | 4 | 98.5% | >99.999% | 98.5% | 0 | 240.59 | 14.35 |
| 600 | 7 | 982 | 30742 | 6 | 4 | 99.5% | >99.999% | 99.5% | 1 | 250.26 | 17.27 |
| 650 | 7 | 999 | 33595 | 6 | 4 | 99.7% | >99.999% | 99.7% | 0 | 267.39 | 18.27 |
| 700 | 7 | 1035 | 36455 | 6 | 4 | 99.9% | >99.999% | 99.9% | 0 | 283.69 | 19.5 |
| 750 | 7 | 1124 | 39112 | 6 | 4 | 99.951% | >99.999% | 99.951% | 0 | 296.64 | 20.42 |
| 800 | 7 | 1167 | 42017 | 6 | 4 | 99.982% | >99.999% | 99.982% | 1 | 310.52 | 21.6 |
| 850 | 7 | 1190 | 44932 | 6 | 4 | 99.990% | >99.999% | 99.990% | 1 | 330.81 | 25.03 |
| 900 | 7 | 1225 | 47913 | 6 | 4 | 99.996% | >99.999% | 99.996% | 0 | 342.27 | 21.11 |
| 950 | 7 | 1274 | 50832 | 6 | 4 | 99.998% | >99.999% | 99.998% | 0 | 359.65 | 22.46 |
| 1000 | 7 | 1317 | 53911 | 6 | 4 | 99.999% | >99.999% | 99.999% | 0 | 376.74 | 21.62 |

Share divides recorded follower damage by all recorded damage. The next two columns divide recorded totals and follower damage by the lone boss’s maximum HP at first sight. These denominators can differ. Leave the difference unattributed. Paid hits count hurt callbacks on paid fighters, including zero damage. They do not measure base damage.

Both follower ratios first exceeded 50% at W300. They did so in 15 of 19 observed single-boss fights.

The 4 followers entering W1000 joined on waves 987, 988, 993, 996. The [gatekeeper records](gates.csv) include their IDs, recruitment ages, attack at entry, the first disable and subsequent gaps. Control gap counts begin only after a first Blind, stun or time stop. They exclude the opening.

## How long can followers keep pace?

The forecast for expedition-27477013-69f2f1cd19b5/3 was fixed after W900, before W950. It uses only the four most recent gatekeeper durations through W900. Each 50 waves, a boss with the same other modifiers gets 5.86 times as much HP. A refreshed attack source grows about 2.44 times. That leaves about 2.40 times as much work per point of attack. After the first 60 seconds the overtime multiplier grows at 6% per battle second, so that extra work takes about 15 more seconds per gate until the multiplier reaches its ceiling near 415.65 seconds.

The retrospective W700–900 forecasts used the four previous gates for each estimate. The median absolute error was 1.58 battle seconds. The W950 and W1000 forecasts both use W750–900. Observed time is shown only for a recorded victory.

| Wave | Estimate (s) | Observed (s) | Observed − estimate (s) | Basis |
|---|---|---|---|---|
| W950 | 357.06 | 359.65 | 2.60 | forecast |
| W1000 | 372.10 | 376.74 | 4.64 | forecast |
| W1100 | 402.17 | — | — | sensitivity |
| W1150 | 417.29 | — | — | sensitivity |
| W1200 | 443.65 | — | — | sensitivity |
| W1400 | 1902.29 | — | — | sensitivity |

The [calculation](gate_timing.csv) integrates the measured overtime multiplier, takes the median adjusted work of four earlier gates and inverts the curve. The held column instead fixes attack at the last observation. Both assume stationary contact and comparable enemies. They ignore changes in host traits, targeting, the age and type of recruits, and deaths. Values beyond W1000 are sensitivity calculations. They give no survival guarantee.

## Elapsed time

Total time inside this attempt was **4h 20m 04s**. The game reported 52h 11m 11s of combat. The ratio including preparation and output was 12.0×. Launch, shutdown and Python verification are excluded. A battle update is 1/60 s of input time. The game's encounter duration can advance at a different rate.

4,232 accepted spins took 60.85 s. Other preparation took 11.11 s, combat 15524.57 s for 11,865,508 updates, settlement 2.07 s and wave output 5.25 s. Lua memory is sampled at the end of each wave.

Combat accounted for **99.49%** of this attempt. The battle loop processed 764 updates per wall second. Even with all noncombat costs removed, these updates would yield 12.10×. At the same step and unchanged noncombat costs, reaching 100× end to end would need about 6,595 battle updates per wall second.

| Waves | Wins | Base loss | Recruits | Follower share | Majority fights | Combat speed | Peak Lua MiB |
|---|---|---|---|---|---|---|---|
| 1–50 | 50 | 0 | 0 | 0.0% | 0 | 29.7× | 87.2 |
| 51–100 | 50 | 0 | 0 | 0.0% | 0 | 23.1× | 95.5 |
| 101–150 | 50 | 0 | 55 | 13.3% | 0 | 16.7× | 110.3 |
| 151–200 | 50 | 0 | 11 | 21.9% | 0 | 14.9× | 155.6 |
| 201–250 | 50 | 0 | 19 | 29.1% | 0 | 12.4× | 229.5 |
| 251–300 | 50 | 0 | 16 | 33.6% | 4 | 12.1× | 297.7 |
| 301–350 | 50 | 0 | 13 | 40.9% | 13 | 11.8× | 380.1 |
| 351–400 | 50 | 0 | 12 | 44.1% | 17 | 11.7× | 480.1 |
| 401–450 | 50 | 0 | 14 | 50.4% | 24 | 12.7× | 570.9 |
| 451–500 | 50 | 0 | 11 | 46.1% | 18 | 13.1× | 667.0 |
| 501–550 | 50 | 0 | 9 | 48.2% | 21 | 13.1× | 850.5 |
| 551–600 | 50 | 0 | 19 | 48.2% | 19 | 12.0× | 982.5 |
| 601–650 | 50 | 0 | 14 | 41.8% | 18 | 11.4× | 1123.2 |
| 651–700 | 50 | 0 | 14 | 56.0% | 20 | 11.6× | 1257.4 |
| 701–750 | 50 | 0 | 14 | 45.1% | 16 | 11.6× | 1382.7 |
| 751–800 | 50 | 0 | 12 | 43.8% | 20 | 11.3× | 1641.2 |
| 801–850 | 50 | 0 | 20 | 49.1% | 22 | 11.4× | 1824.9 |
| 851–900 | 50 | 0 | 13 | 45.8% | 17 | 12.3× | 2037.9 |
| 901–950 | 50 | 0 | 16 | 45.4% | 17 | 12.3× | 2186.6 |
| 951–1000 | 50 | 0 | 18 | 54.4% | 24 | 12.5× | 2442.9 |

## All starts by capture and policy

The W25 column counts 25 consecutive wins with no base loss. Eligibility requires a deployed Phantom, Seraph at LV95 or higher, Overlord and enough Majesty to preserve the strongest aura after absorption. A perfect result requires all 1,000 victories and zero recorded base loss.

| Archive | Policy | Goal | Starts | W25 | Hammer | Seraph | Prism D | Eligible | Recruit | Gate >50% | Best wave | Clears | Perfect |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 159ef7c7d772 | vanguardpivot | 151 | 10 | 10 | 10 | 10 | 10 | 10 | 10 | 0 | 151 | 0 | 0 |
| 318c59e4265e | seekabsorb | 151 | 1 | 1 | 1 | 1 | 0 | 0 | 0 | 0 | 147 | 0 | 0 |
| 318c59e4265e | seekkeep | 151 | 2 | 2 | 2 | 2 | 1 | 1 | 1 | 0 | 151 | 0 | 0 |
| 5d68d7cc09b9 | vanguardpivot | 25 | 1 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 25 | 0 | 0 |
| 5d68d7cc09b9 | vanguardpivot | 151 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 151 | 0 | 0 |
| 5df1ebb50d72 | guard | 1000 | 2 | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 119 | 0 | 0 |
| 5df1ebb50d72 | relay | 1000 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 19 | 0 | 0 |
| 69f2f1cd19b5 | hammer | 1000 | 6 | 2 | 2 | 2 | 1 | 1 | 1 | 1 | 1000 | 1 | 1 |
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
| f825321976b8 | hammer | 151 | 10 | 5 | 5 | 5 | 2 | 2 | 2 | 0 | 151 | 0 | 0 |
| f825321976b8 | seek | 151 | 10 | 6 | 8 | 7 | 4 | 4 | 4 | 0 | 151 | 0 | 0 |

## Vanguard and Pivot on new draws

Ten previously unused labels test a single combined policy on Nudge. The pilot and earlier opening labels are outside this panel. The overlap with the late priority change is only W151. Count all started runs, including unresolved ones. The W columns require an uninterrupted chain of wins with zero base loss through that wave.

Archive expedition-27477013-159ef7c7d772. See the [protocol](../../../docs/Evaluation.md).

| Policy | Started | Not started | Defeats | Unresolved | Survived | W10 | W25 | W50 | W100 | W150 | W151 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| vanguardpivot | 10 | 0 | 0 | 0 | 10 | 10 | 10 | 10 | 10 | 10 | 10 |

| Policy | Hammer by W20 | Phantom | Seraph | Prism D | Eligible | Recruit | Replacement | Perfect if eligible |
|---|---|---|---|---|---|---|---|---|
| vanguardpivot | 9 | 10 | 10 | 10 | 10 | 10 | 9 | 10/10 |

The conditional column counts perfect W151 runs among starts that reached the transfer condition. The sample is small. Early Hammer access also depends on surviving to a hand, so comparisons by acquisition time alone cannot establish its effect.

## Frozen opening evaluation

Each label appears once under each policy. The starting order alternates by label. The two policies change core selection and shop spending together. A shared label does not guarantee identical offers or combat. Count all started runs, including unresolved ones. The W columns require an uninterrupted chain of wins with zero base loss through that wave.

Archive expedition-27477013-f825321976b8. See the [protocol](../../../docs/Evaluation.md).

| Policy | Started | Not started | Defeats | Unresolved | Survived | W10 | W25 | W50 | W100 | W150 | W151 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| hammer | 10 | 0 | 5 | 0 | 5 | 10 | 5 | 5 | 5 | 5 | 5 |
| seek | 10 | 0 | 4 | 0 | 6 | 9 | 6 | 6 | 6 | 5 | 5 |

| Policy | Hammer by W20 | Phantom | Seraph | Prism D | Eligible | Recruit | Replacement | Perfect if eligible |
|---|---|---|---|---|---|---|---|---|
| hammer | 4 | 5 | 5 | 2 | 2 | 2 | 2 | 2/2 |
| seek | 8 | 7 | 7 | 4 | 4 | 4 | 4 | 4/4 |

The conditional column counts perfect W151 runs among starts that reached the transfer condition. The sample is small. Early Hammer access also depends on surviving to a hand, so comparisons by acquisition time alone cannot establish its effect.

## Was the transition under way by W151?

Read across from clean W151 starts to those with at least one recruit. The two formation columns are separate counts within those recruiting starts at W151. Count Advanced or Rare archers who hold Blind and Earthquake. **Both at W151** requires both targets on the same clean start. The last two columns cover only the clean starts with **no recruit**. They total waves targeting Earthquake and Legendary W intakes to any holder who already had Earthquake 5.

| Policy | Started | Clean | Clean + recruit | Four followers | 4+ archers with both | Both at W151 | Waiting waves | Capped intakes |
|---|---|---|---|---|---|---|---|---|
| vanguardpivot | 10 | 10 | 10 | 9 | 9 | 9 | 0 | 0 |
| hammer | 10 | 5 | 2 | 2 | 2 | 2 | 305 | 6 |
| seek | 10 | 5 | 4 | 4 | 4 | 4 | 115 | 0 |

A capped transfer still adds levels. Waiting for a mark is different from spending a scarce donor on an already capped fighter. See [the allocation audit](recruitment.csv) for the first D order, Overlord, actual recruitment, recipients and remaining followers in each attempt. W151 cannot determine long-term survival.

## Retain or absorb

The first eligible setup and later gatekeepers show the immediate trade. Only the W signature can advance Majesty by one. When Majesty is capped, conversion adds eight levels. Growth is the relative change in Seraph’s level multiplier for attack. It excludes lost attacks, targeting, effective attack speed and the potential extra archer. A forecast never counts as an actual absorption.

| Wave | Phantom LV | Seraph LV | Majesty | Freed slots | Added LV | Attack growth | Result |
|---|---|---|---|---|---|---|---|
| 114 | 704 | 3911 | 5 → 5 | 1 | 271 | 6.55% | Forecast |
| 150 | 767 | 5634 | 5 → 5 | 1 | 292 | 4.98% | Forecast |
| 200 | 782 | 8247 | 5 → 5 | 1 | 297 | 3.50% | Forecast |
| 250 | 823 | 11103 | 5 → 5 | 1 | 311 | 2.74% | Forecast |
| 300 | 830 | 13964 | 5 → 5 | 1 | 313 | 2.21% | Forecast |
| 350 | 860 | 16608 | 5 → 5 | 1 | 323 | 1.92% | Forecast |
| 400 | 866 | 19370 | 5 → 5 | 1 | 325 | 1.66% | Forecast |
| 450 | 898 | 22339 | 5 → 5 | 1 | 336 | 1.49% | Forecast |
| 500 | 938 | 25189 | 5 → 5 | 1 | 349 | 1.37% | Forecast |
| 550 | 966 | 27922 | 5 → 5 | 1 | 359 | 1.28% | Forecast |
| 600 | 982 | 30742 | 5 → 5 | 1 | 364 | 1.18% | Forecast |
| 650 | 999 | 33595 | 5 → 5 | 1 | 370 | 1.09% | Forecast |
| 700 | 1035 | 36455 | 5 → 5 | 1 | 382 | 1.04% | Forecast |
| 750 | 1124 | 39112 | 5 → 5 | 1 | 411 | 1.04% | Forecast |
| 800 | 1167 | 42017 | 5 → 5 | 1 | 426 | 1.01% | Forecast |
| 850 | 1190 | 44932 | 5 → 5 | 1 | 433 | 0.96% | Forecast |
| 900 | 1225 | 47913 | 5 → 5 | 1 | 445 | 0.92% | Forecast |
| 950 | 1274 | 50832 | 5 → 5 | 1 | 461 | 0.90% | Forecast |
| 1000 | 1317 | 53911 | 5 → 5 | 1 | 476 | 0.88% | Forecast |

| Draw label | Actions | History | First difference | Decision wave | Keep repeated |
|---|---|---|---|---|---|
| 3109 | keep / keep | prefix_mismatch | 1 | — | — |
| 3109 | keep / absorb | prefix_mismatch | 1 | — | — |
| 3109 | keep / absorb | not_eligible | — | — | — |

No opposite-arm pair had both a matching history and a verified identical keep repeat.

The comparison checks all recorded play before the decision, excluding wall time. Different draws, traits or prices invalidate a pair. A repeated label alone gives no guarantee of a match.

## Evidence

See [the start index](attempts.csv), [milestones](milestones.csv), [opening summaries](opening_starts.csv), [the first 25 waves](opening_waves.csv), [the selected path](longest.csv) and [machine-readable results](campaigns.json). Each archive contains the raw stream, collector, build hashes, per-wave table and independent accounting checks. No interrupted attempt is resumed or joined to another.
