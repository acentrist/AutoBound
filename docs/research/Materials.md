# Stage 1 · Target the donor's exact grade

A higher grade can remove the signature you need. Advanced A supplies Blind, Legendary W supplies Earthquake, Rare D supplies Execute and Prism D supplies Overlord. The five-Prism roster uses 42 Advanced A bodies, seven Legendary W, five Rare D and three Prism D. See [the full bill](Strategy.md#build-the-five-prism-roster).

**Use Golden Lever 23 as a candidate while assembling the roster.** The listed cycle is every fifth spin. A win touching the final golden symbol promotes eligible summons by one grade. This converts Normal to Advanced, Advanced to Rare, Rare to Legendary and Legendary to Prism. Prism stays at Prism. Equipping it requires a core slot. It was absent from both eight-core plans in the funded comparison. No change in whole-run jackpot rate has been demonstrated.

## Conditional odds after a win

The table shows the chance of **at least one exact donor** from a fresh single line with two X2 base grants, full research, no additional grants and no Joker's Grin. Each example contains one winning row of the target symbol. A golden cell touching that row promotes both eligible grants. The grid and golden position are already known. These probabilities exclude the chance of drawing the line or having the right cores.

R and L are the counts of units since Rare or better and Legendary or better, respectively, immediately before payout. They advance after each summon. For example, a Rare upgraded to Legendary resets both counters before the next grant. A spin counter is a different quantity.

| Exact donor | R / L | Plain line | Golden line | Interpretation |
|---|---:|---:|---:|---|
| Advanced A | 0 / 0 | 27.75% | 96.00% | Most Normal rolls now supply Blind or its recipient. |
| Legendary W | 0 / 0 | 0.80% | 8.80% | Golden promotes the much more frequent Rare rolls. |
| Legendary W | 26 / 26 | 0.80% | 32.73% | Elevated Rare probability helps Earthquake. |
| Legendary W | 0 / 75 | 16.54% | 8.80% | Elevated Legendary rolls promote past Earthquake. |
| Rare D | 26 / 26 | 35.13% | 27.75% | The plain line better serves Execute. |
| Prism D | 0 / 0 | 0.20% | 1.00% | Fresh counters give only a modest absolute gain. |
| Prism D | 0 / 75 | 0.20% | 16.35% | Legendary rolls can now fund Overlord. |

At R = 0, L = 67 is the first integer where the plain W line pulls ahead for Earthquake. When both counters are equal, 24 is the first value where plain D pulls ahead for Execute. These crossings apply to the two-grant, one-line cases above. Preceding payouts can change both counters. A high counter is a conditional opportunity and may reset before the desired board.

## Can a single X2 jackpot supply all three Prism D bodies?

On a fresh grid of nine D symbols, the last eligible line supplies two guaranteed Prisms. The other fourteen base grants still roll. At R = 0, L = 75, the probability of a **third or later** Prism D is **1.39%** without golden upgrades. It ranges from **16.30% to 40.13%** over the nine final golden positions. The center gives 40.13%. At R = L = 0 the center gives only **4.51%**. The order of line payouts, exposure to the marked cell and resets explain the variation. The calculation assumes no ability to choose the final cell.

If three Prism D bodies arrive this way, the recruiting build no longer needs a second D pair to reach Overlord 3. Check actual receipts before spending again. No benefit from the fourth D is included in that target.

## Stone alternatives

Use these names when a relevant choice actually appears. With the grades unlocked, the catalog lists the following weights per grade draw. Class selection, quest eligibility, extra rolls and stone availability have separate rules.

| Need | Relevant stone | Grade weight | Limitation |
|---|---|---:|---|
| Advanced A | Gambit 15 or Milestone 08 | 85% or 78% Advanced | Neither guarantees an A. |
| Legendary W | Zenith 20 or Gambit 15 | 17% or 13.5% Legendary | Eclipse 21 has zero listed Legendary weight. |
| Rare D | Sanctum 17 | 97% Rare | A Rare of another class lacks Execute. |
| Prism D | Eclipse 21 | 5% Prism | Endless S reward with a Prism unlock gate. |

Stone IDs and core IDs are separate namespaces. A higher grade is useful only if its symbol and intended role match. Protect rare donors against unintended absorption.

## Check another board offline

Use row-major symbols W, A, S, M, D, H and J. Specify the final golden position 1 through 9 after any relocation off a Joker. Omit `--cell` for a plain board. Use `--copies 1` for a single grant per line or `--grin` for the first eligible Joker-assisted selection. The default is two copies without Grin.

```powershell
$study = '.\output\stage1-27477013\materials-27477013-435d2457afbb'
python -B -X utf8 -m autobound materials --replay $study --board DDDDDDDDD --symbol D --grade prism --cell 5 --rare 0 --legend 75
python -B -X utf8 -m autobound materials --replay $study --board WWWAMDHAS --symbol W --grade legendary --rare 26 --legend 26 --cell 1
python -B -X utf8 -m unittest -q tests.strategy.test_materials
```

The earlier two-panel capture used the same game binaries as the five combat and funding studies and an earlier collector wrapper. Its catalog, stream and measurement source hashes are pinned separately. It supplied W41 boards, starting counters and marks. The [audit](../../output/stage1-27477013/materials-27477013-435d2457afbb/audit.json) checks 424 payout fixtures with 3,484 recipient records plus 896 reel-stop controls. The probabilities above come from an offline calculation using the observed order of operations and exported weights. The W41 fixture counts do not directly estimate these probabilities.

[84 conditional examples](../../output/stage1-27477013/materials-27477013-435d2457afbb/grades.csv) · [Thresholds and stone weights](../../output/stage1-27477013/materials-27477013-435d2457afbb/materials.json) · [Measurement source](../../lua/capture/Lab/98_settlement.lua) · [Calculation](../../autobound/strategy/materials.py)

For a new build, run this optional focused capture alongside the [five main studies](Strategy.md#reproduce-and-update). The current collector selects only the two payout panels and uses the same isolation as other current studies. The archived wrapper and this new path are recorded separately. Supply a fresh destination.

```powershell
$previous = '.\output\stage1-27477013\materials-27477013-435d2457afbb'
$next = Join-Path '.\output' ('materials-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
pwsh -NoProfile -File .\scripts\Capture.ps1 -Study materials -OutDir $next -PreviousStudy $previous
```
