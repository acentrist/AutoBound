# Stage 1 Endless · Getting from W1 to the first recruit

**Start by keeping one fighter well ahead of the rest.** In the two archived starts where this approach worked, both teams relied on a Normal fighter before their first Prism appeared. A Phantom carried each team through W90. Both teams still lacked the A and D Prisms for the [late-wave recipe](Strategy.md#build-the-five-prism-roster). Change targets while the carry can still win with room for donors.

These are separate observations from 32 existing policies with two shared draw labels each. No new lineup sweep was run. Each started empty at W1 on Stage 1 map 44, with full research, 550 Gold, 2 Essence, 7 HP, Merc Contract and two free core redraws. The experiment carried purchases, draws, transfers, base HP and combat results forward until defeat or the **W90 observation limit**. The two artificial controls are excluded below. The two labels per policy cannot estimate a reliable success rate. The later single-wave combat tests use map 42 and supplied rosters.

## Keep investing after LV31

The `focus` and `mixed` policies both target W using Nudge. They prioritize cores 15, 27, 12, 07, 04, 13, 19 and 39 in this order. They boost 15 and 27 at setup. At the start of a wave they try to consume the saved W before the first draw. They trim to four paid slots before battle. Their only configured difference is how they choose a recipient when the top one reaches LV31.

* **Focus** keeps feeding the highest-ranked available recipient. The ranking prioritizes Prism, then uses grade, level up to 100, rank and class to order bodies. The identity of the recipient can change.
* **Mixed** seeks another eligible recipient below LV31 once the first reaches that level. It can fall back to the original recipient.

| Label | First different transfer | Focus path | Mixed path |
|---|---|---|---|
| 137 | W9, same donor 19. Focus takes body 4 from LV33 to 37. Mixed takes body 10 from LV1 to 2. | First Prism W12, first Phantom W15. Won 90/90 with 7 HP left. Phantom LV1541. | Terminal at W25. Won 24 battles. |
| 563 | W7, same donor 21. Focus takes body 2 from LV32 to 34. Mixed takes body 14 from LV1 to 2. | First Prism W11, first Phantom W16. Won 90/90 with 7 HP left. Phantom LV1603. | Terminal at W27. Won 25 battles. |

In each pair, the opening state and all spin records on the first different wave matched. Payments, traits, opponents and draws can diverge later. These two focus examples were the only starts still active after W90. They identify an opening to investigate. They do not establish that every seed benefits from concentrating levels.

## What the winners still lacked

Count each received body once, even when already consumed. This deliberately generous budget ignores storage, timing, promotions and all earlier combat demands. It gives an upper bound on what the recorded receipts could have funded. A new decision could change future receipts.

| Exact body | Needed | Focus 137 | Focus 563 | Most on any one of the 64 paths |
|---|---:|---:|---:|---:|
| Prism A for the Seraph | 1 | 0 | 0 | 0 |
| Prism D for Overlord | 3 | 0 | 0 | 0 |
| Prism W for Majesty | 1 | 8 | 9 | 9 |
| Advanced A for seven recipients and Blind | 42 | 4 | 6 | 7 |
| Legendary W for Earthquake | 7 | 7 | 8 | 8 |
| Rare D for Execute | 5 | 1 | 1 | 1 |
| Normal D for Relentless | 5 | 6 | 8 | 12 |
| Normal M for Transfer | 4 | 31 | 21 | 84 |
| Normal H used for training in the test | 33 | 19 | 16 | 28 |

The H count can be reduced with other sources of levels. Each High Elf with Blind 5 and Earthquake 1 needs six Advanced A bodies including the recipient, plus one Legendary W before training. **Only two paths** had the supply for even one such set. Seventeen had enough for one Advanced A, Blind 1 and Earthquake 1. Neither count confirms an actual promotion. The best column combines maxima from different paths.

Across 2,106 observed waves, 6,333 accepted spins and 9,781 receipts including stones and hires, the 30 Prisms were W × 27, S × 2 and M × 1. Most policies favored W. The first D bottleneck appeared before choosing an Overlord recipient. Improving transfers alone cannot produce absent donors.

## Change the ban while farming W

**Ban S ahead of A when both are visible and A is still needed.** The tested rule picked the first visible off-target symbol. On the two focused W paths, 118 X2 openings had three fixed W cells traced to a saved donor. The rule banned A on **100** of them. None of those first boards contained A. Later stages on those spins still delivered 16 A bodies across all grades.

On 78 of those 100 boards, S was visible too. A and S each have base weight 20%. With W selected on Old Crown and no Spore, banning either one leaves W at `4/13` of ordinary outcomes. Banning S leaves A at `3/13`. With independent draws, a random Joker chance j and b fixed Jokers in addition to three fixed W cells, the direct W jackpot probability stays `(j + (1 − j) × 4/13)^(6 − b)`. This equality refers to the initial draw. Specific outcomes, follow-ups, available materials and subsequent waves can change.

On the remaining 22 boards, H or M was visible. Both have base weight **15%**. Banning one instead of A reduces W to `16/55` of ordinary outcomes. Decide whether to accept that cost based on the need for A. H is easier to replace for the leveling step if M is still needed for Transfer.

The [per-draw calculation](../../output/stage1-27477013/supply-27477013-58d826179c22/bans.csv) uses the actual fixed positions and Joker rates. Over the 78 equivalent-weight substitutions, the independent model predicts **5.21 initial A lines** in total, about 10.4 base X2 bodies across both starts and all grades. For a line with no fixed W and k unfixed cells, its contribution is `(pA + j)^k − j^k`, where pA is the unconditional A probability on a free cell. The second term removes all-Joker lines. The estimate excludes pity edits, assists, extra grants and changes to later draws. A dedicated A phase still has a role.

## Use surplus W to train six archers

**Budget to test first** — one carry, six archers and one paid position for the next reserve. A Legendary W gives Earthquake 1. Five Advanced W give Bash 5. Both fit on an Advanced A. A Rare A has a third slot for Blind. This replaces much of the demand for Advanced A with an ingredient these W-heavy starts produced often. It changes the control effects. Bash 5 lists an 18% on-attack chance for a 1.3 s single-target stun with a 2 s cooldown. It does not provide Blind's miss checks. No survival result is available for this formation.

| Receipt stream | Non-reserved Advanced W available over the full path | A recipients | W donors actually allocated in this calculation | First wave with six meeting both imprint and level requirements |
|---|---:|---|---|---:|
| Focus 137 | 70 of 83 | 3 Rare, 3 Advanced | 45 Advanced, 6 Legendary, 7 Normal | W85 |
| Focus 563 | 72 of 82 | 1 Rare, 5 Advanced | 40 Advanced, 6 Legendary, 7 Normal | W75 |

After the first Prism W receipt, keep the first six eligible one-slot Advanced or Rare A bodies. Give each one Earthquake before upgrading any. Spread Bash upgrades. After reaching Bash 5, extra matching donors convert into more levels. Convert Normal W only on full imprint slots. Give a spare Advanced A to a Rare archer with room for Blind. In both paths just one Rare received Blind 1 by W90. The remaining Blind deficit is substantial.

The [ordered ledger](../../output/stage1-27477013/supply-27477013-58d826179c22/archers.csv) applies this rule to the observed receipt sequence. It excludes every ID reserved for the next wave in the original run. It never spends a donor twice or before the recipient appears. It reaches the rank-three level thresholds of 14 and 18. Actual promotion hands, training options, extra paid space from traits, temporary overflow between spins and later battles are outside the calculation. Saving these bodies reduces what the original carry can absorb. The six-unit allocation also leaves no space for **two** reserves. Stop at five if a second reserve takes priority.

## When to try a different symbol

Keep a new Normal D in addition to the W reserve when there is room. On the next wave, check the visible board, favorite-selection access, another ordinary symbol to ban, first absorption and actual X2 price. Make the selected donor the first eligible transfer. Protect a Rare D for Execute and a Prism D for Overlord. A saved D can also serve a future wave if the required conditions are absent.

Two specific examples passed a narrow retrospective check. Each had a deployed Phantom, four occupied slots out of eight, a spare Normal D actually consumed during final trimming, and cores 04, 07, 12 and 15 held for the next draw. In both cases the W reserve actually supplied three fixed cells on a doubled opening spin, with a visible D and another symbol available for the ban.

| Path | D consumed before battle | Next opening grid | Gold before / actual cost | What the game used |
|---|---|---|---:|---|
| Focus 137 | W26, body 111 | W27 · `WWWDDDHMS` | 705 / 300 | W donor 110, ban S |
| Focus 563 | W83, body 632 | W84 · `ADAWHWMWW` | 590 / 250 | W donor 630, ban A |

**These are alternative decisions, with no measured D payout.** Keeping the discarded D would have taken a fifth slot in the observed formation. Modifying a W transfer can change the current battle, the next budget and the random sequence. A visible D is a conservative condition for changing Old Crown. A favorite selected earlier can persist. Use the state criteria whenever they arise. The two wave numbers identify the recorded examples.

The same check found 13 and eight distinct openings for a Normal A. When both choices are open, D has the stronger scarcity argument. When only A is open, start building the Blind team and seek the eventual Prism recipient. Consider [exact-grade bonuses](Materials.md) for the Advanced A supply. Keep the next paid slot open until the last reserve is spent.

### Can each attempt replace its own donor?

Restrict attention to the intended spin where an identified reserve caused the matching three fixed cells and X2 actually applied. Count whether this spin, including its own follow-ups, returned at least one matching level-one non-Prism. Even on a positive result the unit may be needed elsewhere.

| Target and policy | Label 137 | Label 563 | Combined |
|---|---:|---:|---:|
| W, focus | 67/70 | 46/48 | 113/118 |
| D, duelist | 2/4 | 1/3 | 3/7 |

The D paths ended at W34 and W45. They differed in preparation and resources from the W paths. Only seven D draws qualified. Retaining a second D is insurance worth evaluating. No estimate of its survival benefit follows from these counts. The separate [funded Blast comparison](Strategy.md#the-two-measured-plans) used a different machine and a supplied core set. A mid-run machine switch is not assumed.

## Preserve the carry until the next team is ready

At W90 each focus path still had two level-one Prism W bodies beside its Phantom. Use one of those for Majesty before sacrificing the active carry. If the Phantom is eventually absorbed with a free imprint slot, the estimated level gains are `1 + 513 + 24 = 538` and `1 + 534 + 29 = 564`. Those terms are base gain, one third of donor level rounded down and the value of held imprints. The recipient gets one Majesty contribution. Other imprints contribute levels and do not transfer as five active effects.

This is an extrapolation of the [absorption rule](../mechanics/README.md). The largest donor actually consumed across these 64 starts was LV56. Neither W90 Phantom was sacrificed. Losing the current main attacker for a projected benefit would need its own survival check.

## Evidence and refresh

[All paths](../../output/stage1-27477013/supply-27477013-58d826179c22/paths.csv) · [Per-wave states](../../output/stage1-27477013/supply-27477013-58d826179c22/waves.csv) · [Individual receipts](../../output/stage1-27477013/supply-27477013-58d826179c22/receipts.csv) · [Target opportunities](../../output/stage1-27477013/supply-27477013-58d826179c22/options.csv) · [Summary and thresholds](../../output/stage1-27477013/supply-27477013-58d826179c22/summary.json) · [Audit](../../output/stage1-27477013/supply-27477013-58d826179c22/audit.json)

Replay the archived two-label panel from the project root. These commands stay offline.

```powershell
python -B -X utf8 -m autobound supply --replay .\output\stage1-27477013\supply-27477013-58d826179c22
python -B -X utf8 -m unittest -q tests.strategy.test_supply
```

The historical wrapper ran the [connected path logic](../../lua/capture/Lab/98_series.lua) using labels 137 and 563 and the two controls. Its hashes and raw stream are distinct from the full 16-label mechanics suite. This analysis uses only the road records and validates those records against their original catalog. The audit covers the controls too. No historical player session is involved.

To re-evaluate a later accepted full mechanics capture that is already available, supply its folder to `--snapshot`. This uses the full label panel. Compare matching labels and assumptions before drawing conclusions about a version change. The full reference required for this optional import is absent here.

```powershell
$source = python -B -X utf8 -c "from autobound.catalog.query import newest; print(newest())"
if ($LASTEXITCODE) { throw 'An accepted full mechanics capture is required for import' }
python -B -X utf8 -m autobound supply --snapshot $source --out .\output\rechecked
```
