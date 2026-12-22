# Stage 1 Endless expedition results

**2 continuous W1000 clears. 2 won each of the first 1,000 waves without losing base HP.**

The archives contain 70 starts and 7,498 completed battles on Steam build 27477013. 25 starts targeted W1000 or later. 1 attempt ended unresolved. Short reference checks, exploratory changes and repeated draw labels are included. These counts describe the archive and do not estimate a new player's odds.

Each attempt starts at W1 with an empty Stage 1 roster, map seed 44, full synthetic research, 550 Gold, 2 Essence, 7 base HP, Merc Contract and two free core redraws. A private fixed-step driver calls the installed game’s handlers. Saves, achievements and score reporting stay outside the experiment. The simulator does not establish a Steam score.

## W1000 and later outcomes

The first 1,000 completed battles and the final stop are evaluated separately. An unresolved battle never advances the closed wave count. Consecutive victories start at W1. The undamaged streak also ends on any base HP loss, including a loss followed by healing.

| Policy and draw | Goal | W1000 | Closed | Last win | Win streak | Undamaged | HP | Partial wave | End |
|---|---|---|---|---|---|---|---|---|---|
| hammer 947 | 1000 | perfect | 1000 | 1000 | 1000 | 1000 | 7 | — | scheduled horizon |
| endurance 6101 | 1700 | perfect | 1400 | 1400 | 1400 | 1400 | 7 | 1401 | operator stop |

### Same interval from W1 through W1000

| Policy and draw | Battle clock | Combat wall | Elapsed | Speed | Shields |
|---|---|---|---|---|---|
| hammer 947 | 52h 11m 11s | 4h 18m 45s | 4h 20m 04s | 12.04× | 0 |
| endurance 6101 | 50h 11m 46s | 3h 48m 02s | 3h 49m 44s | 13.11× | 0 |

Elapsed time uses the timestamp immediately before writing the W1000 record. The [distance table](distance.csv) also gives the last complete record and the full attempt time. Each row is a distinct start. Different draws, teams and computer load can all affect speed.

## Longest verified path

Archive **expedition-27477013-962ba7918ed4/1** used **endurance** with draw label **6101**. W1–W1400 recorded 1,400 victories, 0 base HP lost before healing, 0 shield activations and 147 ally deaths. Final base HP was 7. The first base loss was never observed.

Hammer of Fate was used on 1392 spins. The intended nine cells matched the revealed board on 1311 spins. 786 reveals were jackpot boards, including 653 for the selected target. 652 target jackpots paid at least two Prisms of that symbol on the first reveal. Across all Hammer activations, the game marked 1570 guaranteed Prism receipts. X2 was active for 1388 spins. The planner reads the full three in-memory reel strips and requests a stop on each reel. Some strip cells can change during rotation. The reveal and actual payout remain authoritative.

| Event | First wave |
|---|---|
| Hammer acquired | 8 |
| First Prism W | 11 |
| Phantom deployed | 11 |
| First Prism A | 10 |
| Seraph deployed | 15 |
| First Prism D | 53 |
| Can compare retention and absorption | 53 |
| First recruit | 53 |
| Four followers before and after, with changed IDs | 112 |
| Followers above half of effective damage | 270 |
| First gatekeeper above half | 300 |
| First battle lost | — |

## W1400 at battle entry

The first wave tracks the identity of each body at battle entry. A later promotion can give it the name shown here. For followers the recruitment wave can precede first deployment. Coordinates are the game’s starting positions.

| Body | Unit | First wave | LV | Slots | Position | Imprints |
|---|---|---|---|---|---|---|
| 32 | Seraph | 10 | 83627 | 1 | 362, 209 | Transfer 4 · Majesty 5 · Relentless 5 · Execute 5 · Overlord 5 |
| 41 | Phantom | 11 | 2345 | 1 | 380, 209 | Transfer 5 · Majesty 1 · Earthquake 1 · Lifesteal 5 · Volley 5 |
| 159 | High Elf | 20 | 17 | 1 | 357, 176 | Blind 5 · Earthquake 1 |
| 160 | High Elf | 20 | 16 | 1 | 357, 209 | Blind 5 · Earthquake 1 |
| 162 | High Elf | 20 | 19 | 1 | 357, 242 | Blind 5 · Earthquake 1 |
| 163 | High Elf | 20 | 27 | 1 | 317, 176 | Blind 5 · Earthquake 1 |
| 166 | High Elf | 21 | 20 | 1 | 317, 209 | Blind 5 · Earthquake 1 |
| 3079 | High Elf | 171 | 20 | 1 | 317, 242 | Blind 5 · Earthquake 1 |
| 30796 | Orc Veteran | 1384 | — | 0 | 390, 210 | — |
| 30903 | Orc Veteran | 1388 | — | 0 | 390, 176 | — |
| 31101 | Orc Veteran | 1397 | — | 0 | 390, 242 | — |
| 31184 | Orc Berserker | 1400 | — | 0 | 390, 195 | — |

**Cores at entry**

Bloodline Seal (15, first seen W2) · Hammer of Fate (26, first seen W8) · X2 (07, first seen W12) · Old Crown (12, first seen W23) · Ban Stamp (04, first seen W31) · Black Note (19, first seen W40) · Witch's Torch (27, first seen W50) · Wildcard (22, first seen W56)

**Equipment at entry**

Sturdy Fist LV3 (01, first seen W3) · Decoy Dummy LV2 (51, first seen W5) · First Aid LV3 (03, first seen W7) · Frontline Armor LV3 (06, first seen W11) · Sturdy Shield LV3 (02, first seen W13) · Dust Cloak LV3 (07, first seen W15) · Archer Manual LV3 (32, first seen W21) · Burning Heart LV1 (48, first seen W191)

The [formation data](formation.json) also list traits, awakenings, attack, period and maximum HP.

## Where the materials came from

Each row covers consecutive waves with the same goal. Counts include all slot, stone and hire receipts, even when the intended symbol differed. The cost counts accepted base wagers and X2 surcharges. It excludes shop purchases and does not subtract income.

| Waves | Goal | Target | Gold | Bodies | Prism W | Legendary W | Prism A | Advanced A | Prism D | Rare D |
|---|---|---|---|---|---|---|---|---|---|---|
| 1–5 | foundation | W | 2050 | 12 | 0 | 0 | 0 | 0 | 0 | 0 |
| 6–6 | foundation | H | 450 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| 7–7 | foundation | S | 650 | 5 | 0 | 0 | 0 | 0 | 0 | 0 |
| 8–8 | foundation | A | 700 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| 9–19 | foundation | W | 6400 | 134 | 1 | 0 | 1 | 1 | 0 | 0 |
| 20–24 | archers | A | 2850 | 93 | 0 | 0 | 2 | 18 | 0 | 0 |
| 25–53 | first_recruit | D | 17050 | 387 | 2 | 0 | 6 | 10 | 1 | 13 |
| 54–89 | earthquake | W | 24800 | 736 | 51 | 0 | 2 | 5 | 0 | 2 |
| 90–111 | recruits | D | 14200 | 403 | 4 | 1 | 0 | 2 | 2 | 21 |
| 112–161 | earthquake | W | 33950 | 1068 | 69 | 4 | 2 | 4 | 0 | 0 |
| 162–169 | power | D | 8950 | 155 | 0 | 0 | 0 | 0 | 2 | 6 |
| 170–1400 | support | A | 1566450 | 27798 | 154 | 9 | 1445 | 3317 | 6 | 11 |

See [all intervals](orders.csv) and [the donors that advanced key imprints](donor_path.csv). An imprint level counts only when it increased on the recipient. A later replacement can remove it. A Prism W supplies Majesty. Legendary W supplies Earthquake.

The longest Earthquake order ran for 50 waves, supplying 4 Legendary W and 69 Prism W. Golden Lever appeared in an offer at W120. No paid or free ordinary spin in this interval had an active golden modifier. Its effect on the run is unknown.

## What later training changed

These windows follow the same uninterrupted start. A transfer counts as an imprint change when a mark or its level changes on the recipient. An automatic conversion at the cap can still give levels. The period column shows Seraph's observed attack interval at the last admission in each window, before any change during combat.

| Waves | Spins | Transfers | Imprint changes | Seraph LV | Period (s) | New follower IDs at exit | Ordinary share | Logged / HP | Latest gate | Gate share |
|---|---|---|---|---|---|---|---|---|---|---|
| 1–100 | 299 | 1587 | 137 | 3107 | 0.17919 | 14 | 0.0000% | 93.7204% | 100 | 4.0390% |
| 101–200 | 337 | 2053 | 24 | 8585 | 0.09402 | 51 | 10.6538% | 55.0927% | 200 | 27.7196% |
| 201–300 | 416 | 2235 | 0 | 14989 | 0.06044 | 32 | 30.3787% | 86.0551% | 300 | 69.5142% |
| 301–400 | 491 | 2257 | 0 | 21165 | 0.04495 | 26 | 41.9439% | 88.0411% | 400 | 91.1157% |
| 401–500 | 379 | 2163 | 0 | 27147 | 0.03601 | 23 | 47.8848% | 89.4452% | 500 | 97.6326% |
| 501–600 | 560 | 2285 | 0 | 33393 | 0.02982 | 25 | 45.6351% | 89.7955% | 600 | 99.4536% |
| 601–700 | 569 | 2271 | 0 | 39699 | 0.02541 | 29 | 45.7099% | 89.6551% | 700 | 99.8765% |
| 701–800 | 423 | 2202 | 0 | 45804 | 0.02223 | 23 | 40.9954% | 90.0044% | 800 | 99.9847% |
| 801–900 | 568 | 2246 | 0 | 52058 | 0.01970 | 24 | 46.1565% | 90.4836% | 900 | 99.9952% |
| 901–1000 | 478 | 2248 | 0 | 58365 | 0.01768 | 32 | 48.5524% | 89.3931% | 1000 | 99.9993% |
| 1001–1100 | 600 | 2324 | 0 | 64851 | 0.01739 | 22 | 44.1602% | 90.6991% | 1100 | 99.9998% |
| 1101–1200 | 600 | 2334 | 0 | 71177 | 0.01739 | 27 | 41.8002% | 90.2537% | 1200 | 100.0000% |
| 1201–1300 | 600 | 2289 | 0 | 77342 | 0.01739 | 27 | 44.7431% | 90.6359% | 1300 | 100.0000% |
| 1301–1400 | 600 | 2291 | 0 | 83627 | 0.01739 | 26 | 40.2979% | 89.3420% | 1400 | 100.0000% |

Damage is clipped at remaining target HP. Ordinary share is the median fraction of logged damage from followers on ordinary wins with positive recorded damage. Logged / HP compares all recorded damage with the sum of observed enemy maximum HP on those waves. For example, a finishing effect can leave part of the HP loss outside the hit log. No actor is credited with the difference. The gate column uses the last won gatekeeper in that window. New IDs count followers present at exit but absent before admission. [All windows](training.csv) include level gains, kills, turnover, HP and shields.

The last recorded imprint change was at W195. From W196 through W1400, 27,259 more transfers gave 76,720 levels across all recipients, including 75,387 on the admitted Seraph. These observations do not establish survival or recruitment rates with fewer spins.

## The transition

From W53 through W1400, Seraph and Phantom received credit for 3,570 and 125 kills respectively. The driver observed 413 new follower IDs. On 343 waves, entry and exit both had four followers and the IDs changed. Followers accounted for 52.5% of effective damage in this interval. They exceeded half in 500 of 1348 fights.

The damage hook caps each recorded hit at the target’s remaining HP. The denominator includes every recorded source, including unknown ones. It can miss HP removal outside that hook. A high gatekeeper share can coexist with a lower share in ordinary fights. Damage credit, kills and recruitment are counted separately.

Since first recruitment, the deployed Phantom recorded 130 deaths, Seraph 0, other paid fighters 14 and followers 0. Phantom finished alive on 118 occasions when it had died during the fight. This measures exposure. The logs cannot say who would have been hit in its absence.

The wave event count minus attributed actor deaths was 2. Temporary units and unassigned events are outside the identity breakdown.

![Recorded follower damage and gatekeeper times](gatekeepers.svg)

| Gate | HP | Phantom LV | Seraph LV | Elves | Followers | Share | Logged / HP | Followers / HP | Paid hits | Battle seconds | Wall seconds |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 100 | 7 | 840 | 3107 | 5 | 2 | 4.0% | 54.7% | 2.2% | 3 | 21.04 | 1.06 |
| 150 | 7 | 925 | 5787 | 5 | 4 | 13.6% | 19.4% | 2.6% | 0 | 28.78 | 1.64 |
| 200 | 7 | 1012 | 8585 | 6 | 4 | 27.7% | 99.9% | 27.7% | 0 | 99.12 | 5.97 |
| 250 | 7 | 1028 | 11834 | 6 | 4 | 41.7% | 99.990% | 41.7% | 0 | 125.46 | 7.45 |
| 300 | 7 | 1043 | 14989 | 6 | 4 | 69.5% | 99.998% | 69.5% | 0 | 145.52 | 8.67 |
| 350 | 7 | 1087 | 17933 | 6 | 4 | 76.1% | >99.999% | 76.1% | 0 | 165.24 | 10.22 |
| 400 | 7 | 1166 | 21165 | 6 | 4 | 91.1% | >99.999% | 91.1% | 1 | 181.56 | 10.88 |
| 450 | 7 | 1272 | 24197 | 6 | 4 | 93.7% | >99.999% | 93.7% | 0 | 200.88 | 12.19 |
| 500 | 7 | 1304 | 27147 | 6 | 4 | 97.6% | >99.999% | 97.6% | 0 | 212.01 | 11.73 |
| 550 | 7 | 1381 | 30173 | 6 | 4 | 98.8% | >99.999% | 98.8% | 0 | 226.96 | 14.49 |
| 600 | 7 | 1440 | 33393 | 6 | 4 | 99.5% | >99.999% | 99.5% | 0 | 240.35 | 15.62 |
| 650 | 7 | 1484 | 36580 | 6 | 4 | 99.8% | >99.999% | 99.8% | 1 | 255.52 | 13.95 |
| 700 | 7 | 1507 | 39699 | 6 | 4 | 99.9% | >99.999% | 99.9% | 0 | 274.2 | 16.31 |
| 750 | 7 | 1525 | 42647 | 6 | 4 | 99.9% | >99.999% | 99.9% | 0 | 287.93 | 19.71 |
| 800 | 7 | 1584 | 45804 | 6 | 4 | 99.985% | >99.999% | 99.985% | 0 | 300.64 | 16.15 |
| 850 | 7 | 1629 | 48845 | 6 | 4 | 99.992% | >99.999% | 99.992% | 1 | 320.04 | 17.54 |
| 900 | 7 | 1688 | 52058 | 6 | 4 | 99.995% | 100.0% | 99.995% | 0 | 333.45 | 18.08 |
| 950 | 7 | 1727 | 55308 | 6 | 4 | 99.998% | 100.0% | 99.998% | 1 | 350.82 | 18.86 |
| 1000 | 7 | 1743 | 58365 | 6 | 4 | 99.999% | 100.0% | 99.999% | 0 | 363.5 | 20.15 |
| 1050 | 7 | 1773 | 61651 | 6 | 4 | >99.999% | 100.0% | >99.999% | 0 | 376.77 | 27.08 |
| 1100 | 7 | 1827 | 64851 | 6 | 4 | >99.999% | 100.0% | >99.999% | 0 | 395.88 | 22.88 |
| 1150 | 7 | 1925 | 68065 | 6 | 4 | >99.999% | 100.0% | >99.999% | 0 | 411.65 | 22.98 |
| 1200 | 7 | 1992 | 71177 | 6 | 4 | >99.999% | 100.0% | >99.999% | 1 | 431.9 | 24.02 |
| 1250 | 7 | 2058 | 74226 | 6 | 4 | >99.999% | 100.0% | >99.999% | 0 | 467.53 | 26.01 |
| 1300 | 7 | 2207 | 77342 | 6 | 4 | >99.999% | 100.0% | >99.999% | 0 | 590.28 | 32.31 |
| 1350 | 7 | 2273 | 80408 | 6 | 4 | >99.999% | 100.0% | >99.999% | 0 | 784.7 | 44.11 |
| 1400 | 7 | 2345 | 83627 | 6 | 4 | >99.999% | >99.999% | >99.999% | 0 | 1528.31 | 105.39 |

Share divides recorded follower damage by all recorded damage. The next two columns divide recorded totals and follower damage by the lone boss’s maximum HP at first sight. These denominators can differ. Leave the difference unattributed. Paid hits count hurt callbacks on paid fighters, including zero damage. They do not measure base damage.

Both follower ratios first exceeded 50% at W300. They did so in 23 of 27 observed single-boss fights.

The 4 followers entering W1400 joined on waves 1383, 1387, 1396, 1399. The [gatekeeper records](gates.csv) include their IDs, recruitment ages, attack at entry, the first disable and subsequent gaps. Control gap counts begin only after a first Blind, stun or time stop. They exclude the opening.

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

## Endurance timing after W700

The four won gatekeepers at W550, W600, W650 and W700 in expedition-27477013-962ba7918ed4/1 set the [forecast](../../../config/gate700.json) before W750. All later estimates use that same window. Four renewed followers are assumed. A loss, an incomplete battle and a gate never entered have no observed victory time.

| Gate | W700 estimate (s) | Given entry (s) | Observed (s) | W700 error (s) | Followers | Oldest age | Paid hits | Control gap (updates) |
|---|---|---|---|---|---|---|---|---|
| 750 | 286.37 | 288.03 | 287.93 | 1.55 | 4 | 14 | 0 | 0 |
| 800 | 301.41 | 303.59 | 300.64 | -0.77 | 4 | 14 | 0 | 0 |
| 850 | 316.45 | 321.64 | 320.04 | 3.58 | 4 | 32 | 1 | 0 |
| 900 | 331.49 | 333.68 | 333.45 | 1.96 | 4 | 16 | 0 | 0 |
| 950 | 346.53 | 351.35 | 350.82 | 4.28 | 4 | 13 | 1 | 29 |
| 1000 | 361.57 | 363.82 | 363.5 | 1.93 | 4 | 13 | 0 | 0 |
| 1050 | 376.61 | 379.25 | 376.77 | 0.16 | 4 | 13 | 0 | 0 |
| 1100 | 391.65 | 393.74 | 395.88 | 4.23 | 4 | 24 | 0 | 0 |
| 1150 | 406.69 | 411.83 | 411.65 | 4.96 | 4 | 12 | 0 | 0 |
| 1200 | 422.95 | 433.95 | 431.9 | 8.95 | 4 | 17 | 1 | 0 |
| 1250 | 457.26 | 462.43 | 467.53 | 10.27 | 4 | 19 | 0 | 0 |
| 1300 | 539.66 | 601.78 | 590.28 | 50.62 | 4 | 29 | 0 | 0 |
| 1350 | 737.61 | 749.12 | 784.7 | 47.09 | 4 | 22 | 0 | 0 |
| 1400 | 1213.11 | 1646.05 | 1528.31 | 315.2 | 4 | 17 | 0 | 0 |

The median absolute error on 14 recorded wins was 4.26 battle seconds. Error is observed time minus estimated time.

The overtime curve reaches its ceiling after 415.65 battle seconds. The first predicted crossing was W1200. The first subsequent victory past that time was W1200. The model first exceeds 1,000,000 updates at W1600. It does not account for hit stops, changing hosts, contact or the mix of recruits. See [all scheduled gates](endurance_timing.csv) for the age of recruits, follower damage, time with attack control missing, actual update counts and unobserved targets.

The separate entry estimate uses the observed enemy maximum HP divided by the four followers' summed starting attack. It converts that ratio to seconds using the same four W550–700 battles and the integrated overtime curve. This calculation was chosen after W1200. Only later gates test it on new observations. Neither estimate uses the target battle's duration.

Across 4 later wins with four followers, median absolute error was 48.85 s using the original W700 forecast and 23.54 s using the observed field. Only the original forecast can be made before the teams are known.

## Elapsed time

Total time inside this attempt was **7h 31m 14s**. The game reported 97h 34m 38s of combat. The ratio including preparation and output was 13.0×. Launch, shutdown and Python verification are excluded. A battle update is 1/60 s of input time. The game's encounter duration can advance at a different rate.

6,920 accepted spins took 99.92 s. Other preparation took 34.49 s, combat 26908.54 s for 22,186,054 updates, settlement 2.78 s and wave output 8.13 s. Lua memory is sampled at the end of each wave.

Combat accounted for **99.39%** of this attempt. The battle loop processed 824 updates per wall second. Even with all noncombat costs removed, these updates would yield 13.05×. At the same step and unchanged noncombat costs, reaching 100× end to end would need about 6,628 battle updates per wall second.

| Waves | Wins | Base loss | Recruits | Follower share | Majority fights | Combat speed | Peak Lua MiB |
|---|---|---|---|---|---|---|---|
| 1–50 | 50 | 0 | 0 | 0.0% | 0 | 28.3× | 90.2 |
| 51–100 | 50 | 0 | 17 | 3.1% | 0 | 18.6× | 102.7 |
| 101–150 | 50 | 0 | 34 | 9.0% | 0 | 15.6× | 126.2 |
| 151–200 | 50 | 0 | 24 | 22.9% | 0 | 15.0× | 182.0 |
| 201–250 | 50 | 0 | 21 | 29.9% | 0 | 14.3× | 259.5 |
| 251–300 | 50 | 0 | 12 | 38.8% | 7 | 13.8× | 434.1 |
| 301–350 | 50 | 0 | 14 | 44.7% | 14 | 13.4× | 597.6 |
| 351–400 | 50 | 0 | 14 | 50.2% | 25 | 13.5× | 862.6 |
| 401–450 | 50 | 0 | 14 | 52.8% | 21 | 13.3× | 1024.3 |
| 451–500 | 50 | 0 | 9 | 56.5% | 26 | 13.3× | 1371.8 |
| 501–550 | 50 | 0 | 11 | 51.8% | 24 | 13.3× | 1618.2 |
| 551–600 | 50 | 0 | 17 | 51.8% | 21 | 13.1× | 1925.8 |
| 601–650 | 50 | 0 | 13 | 57.0% | 29 | 13.0× | 2278.1 |
| 651–700 | 50 | 0 | 19 | 50.5% | 23 | 13.0× | 2355.6 |
| 701–750 | 50 | 0 | 13 | 49.8% | 23 | 12.9× | 3022.9 |
| 751–800 | 50 | 0 | 11 | 51.2% | 23 | 13.0× | 3439.9 |
| 801–850 | 50 | 0 | 12 | 55.3% | 26 | 13.1× | 3704.4 |
| 851–900 | 50 | 0 | 13 | 50.2% | 19 | 13.0× | 4375.2 |
| 901–950 | 50 | 0 | 21 | 55.4% | 25 | 12.8× | 4879.5 |
| 951–1000 | 50 | 0 | 16 | 53.9% | 26 | 13.1× | 5012.3 |
| 1001–1050 | 50 | 0 | 12 | 50.7% | 19 | 12.9× | 5983.9 |
| 1051–1100 | 50 | 0 | 11 | 55.2% | 23 | 12.8× | 6385.1 |
| 1101–1150 | 50 | 0 | 18 | 52.0% | 24 | 13.0× | 6934.6 |
| 1151–1200 | 50 | 0 | 12 | 48.7% | 21 | 12.9× | 7644.1 |
| 1201–1250 | 50 | 0 | 9 | 48.7% | 18 | 12.7× | 8363.2 |
| 1251–1300 | 50 | 0 | 18 | 50.7% | 25 | 13.1× | 8971.8 |
| 1301–1350 | 50 | 0 | 10 | 44.2% | 18 | 13.0× | 9480.1 |
| 1351–1400 | 50 | 0 | 18 | 53.9% | 20 | 12.8× | 10611.6 |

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
| 962ba7918ed4 | endurance | 1700 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1400 | 1 | 1 |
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
| 53 | 754 | 583 | 2 → 3 | 1 | 280 | 34.53% | Forecast |
| 100 | 840 | 3107 | 5 → 5 | 1 | 316 | 9.48% | Forecast |
| 150 | 925 | 5787 | 5 → 5 | 1 | 344 | 5.72% | Forecast |
| 200 | 1012 | 8585 | 5 → 5 | 1 | 371 | 4.21% | Forecast |
| 250 | 1028 | 11834 | 5 → 5 | 1 | 376 | 3.12% | Forecast |
| 300 | 1043 | 14989 | 5 → 5 | 1 | 381 | 2.50% | Forecast |
| 350 | 1087 | 17933 | 5 → 5 | 1 | 396 | 2.18% | Forecast |
| 400 | 1166 | 21165 | 5 → 5 | 1 | 422 | 1.97% | Forecast |
| 450 | 1272 | 24197 | 5 → 5 | 1 | 458 | 1.88% | Forecast |
| 500 | 1304 | 27147 | 5 → 5 | 1 | 468 | 1.71% | Forecast |
| 550 | 1381 | 30173 | 5 → 5 | 1 | 494 | 1.62% | Forecast |
| 600 | 1440 | 33393 | 5 → 5 | 1 | 514 | 1.53% | Forecast |
| 650 | 1484 | 36580 | 5 → 5 | 1 | 528 | 1.43% | Forecast |
| 700 | 1507 | 39699 | 5 → 5 | 1 | 536 | 1.34% | Forecast |
| 750 | 1525 | 42647 | 5 → 5 | 1 | 542 | 1.26% | Forecast |
| 800 | 1584 | 45804 | 5 → 5 | 1 | 562 | 1.22% | Forecast |
| 850 | 1629 | 48845 | 5 → 5 | 1 | 577 | 1.18% | Forecast |
| 900 | 1688 | 52058 | 5 → 5 | 1 | 596 | 1.14% | Forecast |
| 950 | 1727 | 55308 | 5 → 5 | 1 | 609 | 1.10% | Forecast |
| 1000 | 1743 | 58365 | 5 → 5 | 1 | 615 | 1.05% | Forecast |
| 1050 | 1773 | 61651 | 5 → 5 | 1 | 625 | 1.01% | Forecast |
| 1100 | 1827 | 64851 | 5 → 5 | 1 | 643 | 0.99% | Forecast |
| 1150 | 1925 | 68065 | 5 → 5 | 1 | 675 | 0.99% | Forecast |
| 1200 | 1992 | 71177 | 5 → 5 | 1 | 698 | 0.98% | Forecast |
| 1250 | 2058 | 74226 | 5 → 5 | 1 | 720 | 0.97% | Forecast |
| 1300 | 2207 | 77342 | 5 → 5 | 1 | 769 | 0.99% | Forecast |
| 1350 | 2273 | 80408 | 5 → 5 | 1 | 791 | 0.98% | Forecast |
| 1400 | 2345 | 83627 | 5 → 5 | 1 | 815 | 0.97% | Forecast |

| Draw label | Actions | History | First difference | Decision wave | Keep repeated |
|---|---|---|---|---|---|
| 3109 | keep / keep | prefix_mismatch | 1 | — | — |
| 3109 | keep / absorb | prefix_mismatch | 1 | — | — |
| 3109 | keep / absorb | not_eligible | — | — | — |

No opposite-arm pair had both a matching history and a verified identical keep repeat.

The comparison checks all recorded play before the decision, excluding wall time. Different draws, traits or prices invalidate a pair. A repeated label alone gives no guarantee of a match.

## Evidence

See [the start index](attempts.csv), [milestones](milestones.csv), [opening summaries](opening_starts.csv), [the first 25 waves](opening_waves.csv), [the selected path](longest.csv) and [machine-readable results](campaigns.json). Each archive contains the raw stream, collector, build hashes, per-wave table and independent accounting checks. No interrupted attempt is resumed or joined to another.
