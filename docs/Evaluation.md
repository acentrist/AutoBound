# Stage 1 transition evaluation

The [frozen schedule](../config/evaluation.json) was set before trying these opening labels. It fixes the policy inputs, adapter, journey hooks, order, battle step limit and observation horizon on build 27477013. The development run with label 947 and its five companions are outside this set.

## One opening question

How often does the policy get through the second gatekeeper and the following wave, with an unbroken sequence of wins at full base HP? Use W1–151. Ten previously unused public draw labels each start once under each policy. Alternate which policy runs first. A label influences two public random functions. It does not determine every game choice, so report counts for each policy without assuming their trajectories were matched.

* **hammer** uses the best of the eight planned cores on offer. Redraw a weaker hand if affordable. Keep both trained owners when they fit.
* **seek** keeps the initial free redraws for later hands on a first miss. On choices 2–6, continue looking for Hammer within the redraw budget. Hold three Essence while shopping, except for Decoy Dummy. This tests the combined search and purchase policy. It cannot isolate either change.
* Both use the same map 44, full detached research, Blast, W1 admission and legal action handlers. No supplied units, equipment, preloaded reserve or forced draw outcomes. Leave every cost and grant in the run.

Count an entry when its run starts. Include defeats, unresolved starts and unfunded opportunities. A run can use the early shield or recover HP and finish a milestone without earning the perfect result. Track every observed base drop and every loss separately. Report the numerator, number started and number not started. For secondary diagnostics, record W10, 25, 50, 100 and 150, time to Hammer, Phantom, Seraph, Prism D, the first transfer opportunity, a recruit and replacement at capacity. Count clean survival through W151 per start and per eligible start. W151 cannot estimate W1000 reliability.

### Endurance gatekeeper timing

The [W700 specification](../config/gate700.json) fixes the original [four-gate calculation](../autobound/reports/gate_forecast.py) on Endurance 6101 before its W750 encounter. Use only W550, W600, W650 and W700. Compare W750 and every subsequent won gate through W1700 with the same frozen estimate. Preserve missing observations and stop reasons. Do not fit later measurements back into the estimate.

After W1200, add an independent comparison using the [observed field](../autobound/reports/endurance_timing.py). Let A(t) be the integral of the overtime multiplier up to battle second t. For each of the same four calibration gates compute A(t) times summed follower attack divided by enemy maximum HP. Take the median. Multiply it by enemy maximum HP divided by summed follower attack on the gate of interest and invert A. The actual opponent and attack values are required. The estimate is unavailable for fewer than four followers. Compare median absolute errors on the same observed wins from W1250 onward. Treat W750–1200 as exploratory for this comparison. Keep the W700 forecast and its original sample separate.

The replenished attack model projects W1000 at 361.6 battle seconds and W1200 at 423.0 seconds. The first forecast above the overtime ceiling is W1200. The first over the one-million-update budget is W1600, assuming a steady 0.95/60 seconds per update. Hit stops, recruit age, type, contact and host selection can change the measured duration. These estimates apply to a single enemy. They predict neither the cost of intermediate battles nor survival.

The [sealed comparison](../output/stage1-27477013/expeditions/endurance_timing.csv) includes 14 subsequent wins through W1400. W1200 was the first to exceed 415.65 battle seconds. The original W700 model's median absolute error was 4.26 s over all 14 wins. On the four later gates W1250–1400 its median absolute error was 48.85 s, compared with 23.54 s when the observed field was available. The operator stopped during W1401. Later estimates remain untested.

### Opening result

The [twenty starts](../output/stage1-27477013/expeditions/evaluation.csv) completed 1,937 battles. None stopped with an ambiguous action. Hammer finished five of ten starts through W151 and Seek finished six of ten. One of those six had already lost HP at W16. **Both had five uninterrupted runs at full HP.** Seek acquired Hammer by W20 eight times, compared with four under Hammer. The timing is conditional on reaching that choice.

The [recruitment audit](../output/stage1-27477013/expeditions/recruitment.csv) separates drawing Prism D, obtaining Overlord, securing a last hit and deploying a control line. Among all starts, Hammer had two and Seek had four clean runs with recruits, four surviving followers and at least four Advanced or Rare archers carrying both Blind and Earthquake at W151. The four other clean runs spent a combined 420 preparation waves targeting Earthquake without recruiting. In Hammer 3709, eleven Legendary W intakes went to Seraph, including six after she had Earthquake 5. No archer received one. A capped donor still yielded levels.

These observations motivate two separate tests. Vanguard changes the development of the early front line. Pivot changes when to pursue the first D and where to direct Earthquake. The same labels can give different shops, draws, traits and combat. Comparisons on these labels are useful for diagnosis and cannot validate a new policy on unseen draws.

## One transfer question

The separate control starts from W1 using the development label 947. Run keep twice, then absorb once. If the label misses the decision, repeat the same three arms for the first eligible label in the opening schedule, in schedule order with its original search policy. A failure to reach the decision remains a result.

Take the first legal opportunity after trimming and before battle with a W09, an A09 at LV95 or higher, Overlord on A09, and enough Majesty to preserve the stronger of their auras. Keep the formation or have Seraph absorb Phantom. Hold Seraph as the successor so that a newly drawn W cannot replace it. No recruit is required before this decision. The freed space may be used by the ordinary policy.

Require the same build, profile, options, public label, collector, every recorded wave before the decision, and the same partial preparation before absorption. Exclude host elapsed time and sampled memory. Repeated controls also need the same later observations. If a comparison fails, describe the earliest mismatch. A clean A/B comparison requires a matching control repeat. Separate nonmatching outcomes from controlled evidence.

Compare the decision wave through the next gatekeeper and following ordinary wave. The W151 cutoff can censor a late decision. Record the levels gained, first base loss, wins, deaths, hits on paid fighters, control gaps, kills, new followers and their share of effective damage. A survivor in one arm cannot prove the other would have failed.

The [three 947 starts](../output/stage1-27477013/experiments/clock_review-27477013-e63afe309566/diagnostics.json) ended at W145, W147 and W149. None acquired Overlord or reached the decision. The first control also had two winning encounters at W7 and W10 whose reported duration was four update intervals short. The reason is unknown. All three remain together in the diagnostic archive, excluded from verified campaigns. The normal validator still rejects both clock discrepancies. The second and third starts agreed through W146, then diverged even though neither had made a transfer. The fallback label is Seek 3109, the first eligible arm of the original opening panel.

The [three fallback starts](../output/stage1-27477013/expeditions/expedition-27477013-318c59e4265e/report.json) completed 445 battles with 366,077 consistency checks and no discrepancy. The first keep run qualified at W76 and won through W151 without a base hit. The repeat keep and intended absorb runs had identical recorded play through their W147 defeats. Neither reached the decision. Their public call counters already differed from the first control in W1 combat (2,090 against 2,102). No actual transfer took place in the six W1 attempts. This comparison supports no causal claim about absorption. The supplied W114 test below remains the direct evidence.

## Full roster opening

The independent [Vanguard schedule](../config/vanguard.json) fixes the complete W151 collector, including the versioned roster, before any of the three policies see these ten labels. The 25-wave pilot uses the earlier development labels 137, 563 and 947. Keep the pilot separate. A shorter campaign, a technical failure or a later policy revision cannot replace a declared result.

Use one W1 start per label on the same map, difficulty, detached research and clock as the other policies. The machine is Nudge. The treatment changes hiring, classes, mark selection, donor allocation, the early shop and the target order together. Use the same W151 primary outcome, milestones, acquisition counts and denominators. A fresh start with the same public seed can diverge before combat. Treat a small advantage as a lead for follow-up. Each early loss is retained with the preceding field, including trained units that were consumed.

```powershell
$v = Get-Content -Raw .\config\vanguard.json | ConvertFrom-Json
.\scripts\Capture.ps1 -Study expedition -RunSpec $v.pilot -LovelyZip $lovely -OutDir $pilot
.\scripts\Capture.ps1 -Study expedition -RunSpec $v.opening -LovelyZip $lovely -OutDir $validation
```

All three [pilot starts](../output/stage1-27477013/experiments/clock_review-27477013-3f57d865679f/diagnostics.json) won W1–25 without a base hit. The independent Lua replay checked 598 intakes and 54 promotions. The event clock on 22 victories was short by five, ten or twenty update intervals. Those are diagnostic outcomes only. Keep the original decision records and the shorter durations. Do not recompute a battle clock from its victory.

The [Vanguard panel](../output/stage1-27477013/experiments/clock_review-27477013-d512363d2f15/diagnostics.json) is also diagnostic. Across the ten starts, 109 clock discrepancies lacked a contemporaneous timer record. A departing boss follower shifted the roster index on four boss admissions in three starts. Those actor identities cannot be certified from the preparation roster. Subsequent combined captures check the [pause intervals](research/Speed.md) and read the roster after admission before associating fighters with their owners. A departing unit must be a boss follower due to expire on this exact boss wave.

The combined [pilot](../output/stage1-27477013/expeditions/expedition-27477013-5d68d7cc09b9/report.json) used the earlier labels 137 and 3221. Both reached their respective W25 and W151 horizons with a win at every wave and no base loss. The latter acquired Phantom at W22, Seraph at W27, and the first follower at W44. The pilot is separate from the new evaluation.

## Combined policy on new draws

The [combined schedule](../config/vanguardpivot.json) fixes ten new labels 5201–5210 in that order, each with one Stage 1 start on Nudge. Score uninterrupted wins without a base HP drop through W151 as the primary outcome. Retain defeats, missing starts and unresolved actions. Record the first failed wave and the presence of Hammer, Phantom, Seraph, Overlord, active followers and a working archer line. The secondary formation goal requires four followers and four archers with both Blind and Earthquake on the same clean W151 start.

The policy uses Vanguard during the opening, then Pivot for recruiting and control. From W151 it gives Poison and Ruin no preference on a full imprint hand. A vacancy or duplicate still follows the game's automatic rule. The policy never buys a spin specifically to remove these imprints. The study tests the whole policy. Only one wave uses the late priority change. Any later performance claim requires a longer run.

### Result on the ten new draws

All ten [starts](../output/stage1-27477013/expeditions/expedition-27477013-159ef7c7d772/report.json) won all 151 battles at 7 base HP, including W10, W15, W20 and W25. There were no missing or unresolved starts. All 1,337,458 ledger checks passed. Independent Lua replay agreed across 1,510 waves, including 27,011 intakes, 416 promotions, 100 awakenings, 23 Omen offers and 30 hires. The panel uses synthetic full research and a fixed map. Ten starts support a follow-up on real draws and longer horizons. They cannot establish universal survival.

Nine of ten also met the [formation criterion](../output/stage1-27477013/expeditions/recruitment.csv) at W151. Those nine first satisfied both counts between W45 and W133, with a median of W79. Every start recruited at least once, between W34 and W78. On 5203 Seraph arrived at W28 and began recruiting at W63. The remaining 88 waves targeted Earthquake. At W151 Overlord was still at LV2, capping the line at three followers. Three archers had both marks. A later policy should revisit the recruit cap while the fourth control mark is pending. Keep this panel separate from any such change.

## Pivot allocation check

The [Pivot schedule](../config/pivot.json) uses a W165 development pilot on 1193 and 947, followed by the ten previously studied opening labels through W151. The comparison with Hammer is descriptive. The new runs share the old labels, build, Blast and preparation budget. They can diverge before any new rule applies.

* Keep Phantom and Seraph. Once the front line is ready and there are five eligible archers and at least eight total Blind levels, prioritize the first Prism D if Seraph still lacks Overlord. Return to the control order as soon as Overlord appears.
* Send an available Legendary W to an archer missing Earthquake first. The first imprint unlocks the stun. Extra levels on a single owner must wait until all retained archers have coverage. Give Phantom a backup Majesty if Seraph has reached five and Phantom lacks the mark.
* Use the same clean W151 criterion. Report the first D order, first recruit, four lasting followers and four archers with both marks. Record early defeats even if Pivot has not yet changed a decision. Retain the previous rule if the change prevents the control line from forming. Any later combined policy requires new data for a generalization test.

## Decisions after the test

Keep Phantom by default if it fits and Seraph can renew followers. Change that recommendation only if measured benefits to survival, recruitment or control justify the irreversible transfer. If the opening still fails, identify the first limiting event before selecting a further test. Do not relabel a development attempt as a new start.

Keep every archived run even if the policy changes. For a new revision, make a separate schedule. Use a new capture directory for each invocation and verify the previous evidence without a game launch.

## Supplied intervention at the first eligible formation

The separate [fixture](../lua/studies/Succession/supply.json) records the first eligible W114 paid roster from the third development start. It exists because two W1 runs with the same public draw label may already differ by the time a transfer becomes possible. This experiment is ineligible for continuous or opening performance counts.

* Admit the 1,717 observed bodies with their observed traits, then apply the 1,709 observed intakes, twenty promotions and nine awakenings in preparation order. Three earlier stone donors begin at the recorded levels 5, 5 and 14. None are on the field at W114. Use the same eight items, cores, positions, base HP and shield. Reject a control with different visible combat stats or a different paid unit.
* Keep Phantom #71 at LV704 or consume him into Seraph #201 at LV3911. Preview 263 levels plus 8 from the sixth Majesty, reaching LV4182. The freed paid slot remains empty. In either arm no subsequent spin, purchase or manual recruitment occurs. Normal combat can recruit followers. Follow ordinary door offers, preferring gold then Essence.
* Use preparation seed 1171, intervention seed 1172 and the public combat seed `label * 1000 + wave`. The fixed labels are 7321, 7433 and 7507. Repeat the first keep control before its transfer. Alternate order for the second pair. Stop at game over or W151. Preserve the first difference in the repeated gameplay record, map source or tribes. A seed cannot synchronize every call.
* Track wins, every observed HP drop, shield use, paid hits, ally deaths by role, follower arrivals, clipped damage, time, the gate and the next ordinary battle. Compare totals over the common observation period only. Every summary includes the observation end. Do not count the repeated control twice in the three pairs.

The setup reconstructs observed admissions and transfers without the earlier battles. Hidden counters such as accumulated kills and later income can differ. This isolates the direct tradeoff of a stronger Seraph against keeping Phantom. The value of spending the open slot belongs to the W1 comparison.

### Result at the observed W114 formation

**Keep Phantom when the slot is otherwise unused.** Every [supplied arm](../output/stage1-27477013/experiments/relaycase-27477013-69d0c83a5556/outcomes.csv) won all 38 battles without shield use or a base HP drop. The roster had five High Elves and a Normal D donor alongside the two Prisms. Absorption raised Seraph from LV3911 to LV4182 but removed Phantom's attacks, control and presence at the front. Seraph survived every battle either way.

| Draw label | Keep / absorb seconds | Other paid deaths | New followers | Paid hits |
|---|---:|---:|---:|---:|
| 7321 | 1,145 / 1,728 | 5 / 27 | 28 / 26 | 21 / 39 |
| 7433 | 1,146 / 1,728 | 9 / 27 | 27 / 28 | 44 / 43 |
| 7507 | 1,150 / 1,707 | 4 / 27 | 27 / 34 | 26 / 42 |

All columns show keep first. The [wave records](../output/stage1-27477013/experiments/relaycase-27477013-69d0c83a5556/waves.csv) matched on source and host assignments within each pair. Repeating the first keep arm diverged at W114, winning in 1,150 seconds with four other paid deaths and 28 recruits. Excluding this repeat, the three means were 1,147 versus 1,721 seconds. Other paid deaths totaled 18 versus 81. Recorded recruit counts totaled 82 versus 88. A repeat discrepancy limits causal precision. The consistent costs and limited recruitment gain give no reason to sacrifice Phantom just to transfer levels. A different replacement for the empty slot needs its own evidence.

```powershell
.\scripts\Capture.ps1 -Study relaycase -LovelyZip $lovely -OutDir $freshDirectory -TimeoutSeconds 3600
python -B -m autobound relaycase $freshDirectory --archive
```
