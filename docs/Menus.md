# Stage 1 · Decisions on visible offers

The [menu table](../output/stage1-27477013/roster/menus.csv) covers 48 cores, 42 Stage 1 items, 15 Stones and eight hosts. The [awakening order](../output/stage1-27477013/roster/awakening_order.csv) covers 177 effects and all 699 eligible owner and effect pairs. Both files are generated from the reviewed catalog. Rebuilding after any relevant data change requires a new catalog review.

A given observation and set of enabled actions give one choice. This is a deterministic policy for a game with random draws. The priorities express an acquisition strategy and are open to revision. They have no optimality guarantee. These additions leave the earlier expedition programs unchanged.

## Choice rules

| Situation | Decision |
|---|---|
| Machine setup | Set up to two available rate-ups in core priority order. Preserve a correct choice in either slot. Prefer Sanctum Stone, then IDs 15, 14, 08, 09, 02 and 01 among affordable stand offers. Leave a closed or previously used stand alone. |
| Initial and later core offers | Prefer Hammer of Fate, Bloodline Seal, X2, Ban Stamp, Old Crown, Wildcard, Black Note and Witch's Torch in that order. Save free redraws on the first offer. Until choice six seek Hammer when missing. After that seek any target. Cap at 12 attempts and 12 paid Essence per offer. |
| Full core inventory | Skip when all eight targets are equipped and a Skip button exists. Otherwise keep the best eight by the same ordering. Replace a lower priority only after checking that the deferred offer and the held core still match. |
| No Skip button | If redraws are exhausted and no priority card is available, fill a free slot using the [temporary core order](../autobound/policy/menus.py). With eight held, use the [visible Back option](../lua/policy/Menus/18_opening.lua) and verify the pending hand and unchanged selection count. |
| Ban Stamp | Keep the existing ban order during the transition. With a recruiting Seraph and at least five other archers (Advanced, Rare or Prism) all carrying Blind 5, sort by descending nominal weight. Retain the existing order for equal weights. Never ban the target, a Joker or an absent symbol. |
| Hire, class, trait, awakening | Validate each hand with the [catalog policy](../lua/policy/Endurance/15_prompts.lua). Apply [role priorities](#after-recruitment) to legal cards. Respect protected branches, paid capacity and locked cards. |
| Imprint | Keep the role priorities and the opening solver's requested replacement. When multiple held marks have no priority, evaluate the recipient after each legal replacement. Resolve equal estimates by removing the lowest level and then the first ID. |
| Shop | Keep the [eight fixed targets](Equipment.md) and upgrade only those items. While any target core is missing, protect 12 Essence and decline all paid shop redraws. Once the core set is complete, allow one opening refresh per wave for up to 2 Essence if the balance still covers the most expensive eligible next purchase. |
| Multiple completed Stones | Order by opportunities at the required grade. Favor Advanced for Blind or Bash, Legendary for Earthquake and Prism for the primary carries and Overlord. Count the choices offered by Omen and the multiple summons of Twin and Constellation separately. Use grade quality, promotion rank and ID to break ties. These counts rank opportunities and do not estimate the chance of at least one exact class. |
| Door | Prefer Core, Gold and Essence while collecting cores. Once all eight targets are equipped, order the rewards Gold, Essence and Core. Exclude Fate. From W150 with the complete line, minimize HP divided by the sum of attack and the lowest eligible attack. Count distinct host effects once. Break equal host costs by the current reward order and then ordered host IDs. |
| Equal options | Use stable IDs and retain the original physical card index. Unsupported items, unknown effects, incompatible machines and missing legal doors fail the policy check. |

The [Stone export](../autobound/policy/menus.py) uses basis points. Special Stone 10 has 8,500 ordinary points plus a separate 1,500 special points. Normalizing the five ordinary entries to 100% would overstate each of them.

### Full imprint slots

The [replacement decision](../lua/policy/Menus/14_imprints.lua) preserves the existing choice of donor, recipient and conversion versus replacement. A matching mark levels up or converts automatically at level five. On a full hand, the explicit priority list wins. Only when several marks fall outside that list do we need a tie breaker. From W151, discard unranked Poison or Ruin first. Compare the remaining possible results with the [recipient estimate](../lua/policy/Roster/20_field.lua) for that wave, equipment and class. This costs at most five evaluations.

Of the 2,433 W151 practice intakes, 14 replaced a mark. On those recorded offers, two replacements would change. At W29, discard Self Destruct 1 to retain Brace 5 for the archer. At W32, discard Pierce 2 to retain Chain 2 on Seraph. Both changes keep the same immediate level gain. These are independent comparisons against the original hands. W33 would see a changed hand in a new run. Reversing the two candidate slots gives the same answer for all 496 pairs of the 32 marks distinct from Blind, across five level assignments both before and after W150.

### Door receipts

Core rewards offer one extra hand through depth four and two from depth five. Every hand would be skipped with the full set of eight targets. For the 11 doors before W150 in the [practice journal](Practice.md), the updated rule chooses six Gold and two Essence alternatives to Core. The other three choices agree. This compares the recorded offers with the earlier inventory. It does not hold future draws or the enemy hosts fixed. The original journal lacks the full roster at the W150 door, so that observation is excluded.

After a selection, check the new offer or the actual currency. At depth `d`, Gold increases by `900 + 300 × d` or Essence increases by `6 + 2 × d`. A closed panel alone cannot confirm a reward. See the [door measurements](Mechanics.md) for the extra ordinary hand when the countdown reaches zero.

### Uncertainty in fresh follower damage

Let `h` and `a` be the offered enemy HP and attack factors. Let `low` be the lowest eligible attack factor in this hand. Model the work per kill as `h / (1 + f × (a/low − 1))`. The unknown fraction `f` ranges from zero for existing power to one for all power scaling with new recruits. At one half, sorting this cost amounts to sorting `h / (a + low)`.

For any pair of offers, the ratio of their costs is a ratio of two positive linear functions of `f`. Its derivative has constant sign. The largest relative loss to any other offer is therefore at zero or one. For each card take the larger of its HP relative to the minimum HP and its HP/attack ratio relative to the minimum ratio. Subtract one to obtain its worst relative loss.

On this build, the 64 ordered host pairs give 29 distinct HP and attack pairs. The [exact fraction test](../tests/policy/test_menus.py) checks all 4,060 sets of two or three distinct pairs against the Lua policy, both with and without all eight target cores. In 527 sets no single card minimizes both endpoint costs. The halfway choice minimizes worst relative loss in every set. The largest such loss across sets is 5%. Equal factor pairs use reward order and IDs. This bound concerns only that cost model. It makes no guarantee about damage taken, elapsed time, hit frequency, ranged resistance or the speed of recruiting replacements.

### Omen choices

[Omen](../lua/policy/Menus/12_omen.lua) offers three possible bodies and grants one. Keep Prism and Legendary ahead of the lower grades. Among Prisms, prefer a missing W, a missing A, D for capacity through Overlord 3, W for Majesty, D for Overlord 5 and A to complete the Seraph line. Count stored Prism D when assessing the shortage. A Legendary W supplies Earthquake.

From Phantom LV95, count the Advanced and Rare archers until the second Prism A arrives. Then look for Blind 5 and Earthquake 5 on the Prism supports. Identify the recruiting Seraph by Overlord level before checking body level. Train Execute 5, Transfer 4 and Relentless 5 in order. When the corresponding late objective is active, prefer Legendary S for [Soul Split](#one-soul-split-after-both-engineers), Legendary W for [the lead's Earthquake](#earthquake-on-the-recruiting-seraph) or Advanced W for [Bash](#bash-on-the-control-seraphs) over a spare Prism.

For identical families prefer Concentration, Lunchbox, extra Essence or Gold, an ordinary trait and finally Heavyweight. The picker records the physical card, checks its lock and confirms a revealed trait on the granted body.

On 54 earlier expedition hands, using the opening roster with the same three revealed families changed nine choices from the Endurance grade and symbol order. One changed to Advanced A, six to Normal M and two to Normal D. These comparisons reuse historical hands, including related starts. They measure a changed decision, not its impact on later offers or survival. The tests permute all 4,495 distinct three-family subsets in four different lineups and compare all 32 × 32 trait pairs on a single family.

### Ban Stamp and archer supply

Of the 107 actual Ban Stamp uses in the [W151 practice journal](../output/stage1-27477013/experiments/practice-27477013-abf136dc33c5/practice.json), 17 removed M or H at a nominal 15% while A at 20% was visible and was not the target. The revised rule would change eight of them, at W98, W107–109, W119, W123, W134 and W136. The other nine retain the archer opportunity because some Blind levels were still missing. This comparison uses the old boards and does not account for future changed draws. The menu tests cover all 64 symbol-presence masks with six targets and four different roster conditions. The planner rechecks visibility after every spin and consumes at most one Ban Stamp per wave.

### Paying for a spin

The [W151 Nudge callback session](Practice.md) recorded 457 ordinary spins. All matched the game's actual quote. Of those, 47 cost 50 Gold below the normal `100 + 50 × paid` price. In ten cases the balance covered the charge but was below the undiscounted price. All six last slots cost 300 against a base of 350. None of those observations proves the origin of every discount.

The pure calculator follows the [measured order](Mechanics.md). Halve and floor for Leaf, apply Rewind and Nudge reductions, then the last-slot discount, with a floor of zero. A supplied waiver or credit also gives a zero ordinary quote. The visible driver uses the displayed quote if present, otherwise it applies observed Leaf, Nudge and reviewed final-slot reductions. If an effect cannot be observed it can miss an affordable spin. Check the actual charge and paid counter after pressing. An X2 payment is separate and a zero ordinary charge need not spend a credit.

### Ordering the manual cores

For each ordinary spin, freeze the current grid, quote, wallet, bet and available controls. Select an available Old Crown for the target, Ban Stamp for a different visible symbol, X2 if its 200 Gold surcharge fits and Hammer for the planned spin. X2 requires Hammer availability or a matching pending Bloodline Seal. Reuse a confirmed active control without toggling it. Ban Stamp and Hammer each have one use per wave. The journal checks the symbol selection against its picker, the ordered activations against the charged spin and each use against the previous uses in that wave.

The isolated policy matched all 457 ordinary requests in the W151 practice journal with their original ban priorities. This includes 394 Crown, 107 Ban Stamp, 134 X2 and 134 Hammer activations. A separate 384-case test varies the four available controls, bet position, Seal and exact affordability thresholds. These checks verify how the controls are chosen. They do not test the locations of the game's buttons.

## Nudge and payout

Use the row-major order W, A, S, M, D, H and J. A downward shift takes an incoming symbol at the top. Upward motion takes it at the bottom. Cycle wraps the displaced cell. A visible Candle column gives J only for the downward noncyclic draw. Resonoscope applies to its revealed column in either direction without Cycle. Conflicting observations stop the calculation. When no incoming symbol is shown, use nominal 20/20/20/15/10/15 weights for the six ordinary symbols. This is a prior for comparing buttons. It does not predict hidden game draws.

The [isolated slot trial](../lua/capture/Lab/81_jackpot_cores.lua) pre-registers paid lines and tests the event's new reward list. The [integrated delivery experiment](../lua/capture/Lab/88_delivery.lua) and campaign receipts answer the player-facing question. Nudge repays **all winning rows and diagonals plus the shifted column**. A win can pay twice. Torch has a different delivery rule. On the ten held-out VanguardPivot starts, all 1,510 Nudges and their 2,970 line calls matched this rule. Of those payments, 2,083 reused earlier paid line IDs across 842 Nudges. The verifier checks the line sequence, the actual calls and jackpot awards.

Order legal moves by expected target Prism step, any Prism step, twice the paid line count plus matching lines, chance of any payout, matching lines and optional Pearl reward. A qualifying jackpot includes the last non-Joker payout and requires at least one paying row or diagonal. The all-Joker case has no Prism step. Preserve a weak attempt for another spin unless this is the last opportunity or the observed refund condition makes it worthwhile. Empty moves are skipped without a Pearl gain. Tie order is lower reel index, down before up and ordinary before Cycle. Only buttons supplied by the caller can be selected.

### Same-board comparison

On 1,494 archived **downward** actions, assume three enabled downward buttons and one final opportunity. The older journal lacks a full availability and preview observation. Exclude 16 upward actions from this comparison. There were 1,380 identical choices, 41 changed columns and 73 positions where none of the modeled inputs paid. On the 1,421 nonempty positions, estimated total lines changed from 2,880.55 to 2,881.25. Estimated matching lines changed from 2,447.95 to 2,460.15. Expected Prism steps stayed at 26. These numbers compare the immediate conditional expectation on the same boards. They do not measure an improvement in wave survival.

The W151 callback journal also supplies 166 core decisions and 153 paid shop decisions or redraws. The revised rule retains 54 core decisions. The other 112 were redraws after all eight targets had been acquired, across 21 waves and 280 Essence of actual fees. Each such offer is now skipped. The new equipment order and budget change the action on all 153 archived shop prompts. These include 23 paid redraws before the final target core. The replay uses the equipped IDs from the preceding core receipts. Each comparison uses the old inventory at that point. Changes to earlier decisions could lead to different subsequent offers.

## Hammer stop selection

If a slow frame takes a reel past the stable part of the strip, the player finishes each remaining reel at the next available stop. It verifies the accepted indices and waits for the actual board before choosing a Nudge.

The private run and earlier practice used the [original planner](../lua/policy/Expedition/24_hammer.lua). The [input policy](../lua/policy/Menus/30_hammer.lua) reads the three current circular strips from game state. Both have more information than a player looking at the screen. Neither needs the next RNG draw. Stopping a reel at the requested index does not guarantee that the original cells are still there.

The [receipt audit](../autobound/policy/reels.py) compares each requested stop with the accepted stop and the column at the first reveal. At 8 cells per second with 1/60 updates, the first pass starts at index 64 and moves toward 1. Late in the pass the first few strip positions can change.

| Archived observations | Spins with Hammer | Columns changed at stops 1–5 | Columns changed at stops 6–64 |
|---|---:|---:|---:|
| VanguardPivot, ten Nudge starts | 1,389 | 90 / 98 | 0 / 4,069 |
| Hammer, five Blast starts | 1,138 | 30 / 38 | 0 / 3,376 |

Keep candidate stops 6–64 and already accepted stops. Group each column by which of its three cells match the symbol or Joker and which are Joker. The earliest reachable stop in a group dominates later ones for this objective. Prefer an immediate jackpot for the target, then D, W or A, then another ordinary symbol. All Jokers have no guaranteed Prism. If none is available, favor a board one legal shift from a target jackpot, with the incoming weight from the visible hint or nominal draw. Break ties by lines for the chosen symbol, the earliest final stop, total travel and ordered indices. The policy scores only the initial strips and supplied actions. The game can change the available buttons or resolve another effect before the actual Nudge. Recalculate from the displayed result.

On the Nudge sample the historical plans projected 482 direct target jackpots and the actual first reveals supplied 447. The restricted windows contain 442 direct target jackpots. With these windows, adding a downward Nudge opportunity to the score raises the sum of nominal target jackpot probabilities from 28.4 to 75.7 across the 1,389 spins. It reduces lines for the chosen symbol from 8,630 to 8,389. Both calculations assume three available downward buttons and no hints. The 47.3 difference is conditional on those assumptions. It does not measure additional recruits or victories. Keep the observed direct result separate from the model.

## Reserving D for Bloodline

The original planner can turn a W order into a D order after allocating archer slots. A sixth support can then occupy the last paid slot. In the individual Watch session, W70–100 targeted recruits 31 times with Bloodline equipped. Only three plans had a matching donor, including one hired before the spin. The sixth archer and an empty reserve appeared together in 29 battle formations. The team eventually reached Overlord 4 at W102 and four followers at W103.

The [Watch allocation](../lua/policy/Intake/05_roster.lua) looks for a spare untrained Normal or Advanced D when the recruitment order lacks a reserve. Prefer lower slot cost, then Normal. Try free capacity first. Only while the team is ready and outside pressure, a sixth or seventh archer at the bottom of the existing value order can yield its slot. That archer must have no Earthquake. At least five archers with eight combined levels of Blind must remain. This decision requires an actual matching donor. The next first-spin transfer still uses the individual prompt. The allocator recomputes the team after each confirmed transfer.

## After recruitment

The [visible player](../lua/policy/Intake/10_prism.lua) keeps Phantom and assigns the strongest Overlord owner to recruiting. Once Phantom reaches LV95 and two Prism A bodies are available, it can keep up to six more Prism archers. A trained line on a resumed save keeps up to four controllers until replacements have both control marks. An unused slot can hold one Bloodline donor.

**Eight paid slots.** Keep Phantom, five Seraphs including the lead, Eclipse and Frankenstein. Four ordinary followers share a separate pool. If a carry takes two slots, keep four Seraphs including the lead and field Demolitionist in place of Frankenstein. Both routes retain five support archers. The default run has no wave cutoff.

All imprints below target level 5 unless marked **4**. For each awakening, take the first available choice from left to right. The table shows the highest priorities. The [player rules](../lua/policy/Intake/20_roles.lua) and [base order](../output/stage1-27477013/roster/awakening_order.csv) cover the remaining cards. An offered hand may contain none of the top choices.

| Member | Count | Final imprints | Awakening priority |
|---|---:|---|---|
| Phantom | 1 | Earthquake, Lifesteal, Transfer, Volley, Chain | Crowd Guard → Front Guard → Gathered Afterimages → Twin Flash |
| Lead Seraph | 1 | Overlord, Majesty, Execute, Earthquake, Transfer **4** | Long Reach → Range Pressure → Focus Fire → Hymn of the Living → Return Ward |
| Control Seraph | 3 or 2 | Blind, Earthquake, Relentless, Bash, Transfer **4** | Long Reach → Range Pressure → Return Ward → Hymn of the Living → Focus Fire |
| Soul Split Seraph | 1 | Blind, Earthquake, Relentless, Soul Split, Transfer **4** | Same as control Seraph |
| Eclipse | 1 | Blind, Earthquake, Relentless, Volley, Transfer **4** | Long Reach → Range Pressure → Focus Fire |
| Frankenstein | 1 or 0 | Blind, Earthquake | Impact Guard → Ranged Guard → Back to Back |
| Demolitionist | 0 or 1 | Blind, Earthquake, Relentless | Scatter Charge → Long Reach → Range Pressure. Delay Repelling Bomb to keep targets together. |

**Recruitment.** Prefer Calculated Luck, then Combat Experience among otherwise equal Prism A offers. On the field, switch only among fresh, unmarked LV1 candidates of equal slot cost before training. Never wait for either [spawn trait](Scaling.md#growth-traits). Use Overlord level, then level, slot cost and stable ID to identify the lead. This also lets the Seraph branch make its rank-three choice before the first Overlord. Favor Undying, Predatory Instinct, Opportunity Strikes, Battle Fervor and Combat Shift when offered. Leave Rapid Strikes low on the lead because its attack penalty can outlast the benefit of extra speed.

**Training.** Reach Overlord 3 for four recruits, then Majesty 5. Spread Earthquake 1 across the line. Complete the lead and train Blind and Relentless before Volley and Transfer. Finish Earthquake 5 on a full line. Transfer 4 spreads 40% to two neighbors. Level 5 spreads 30% to three. Use surplus Normal M on Phantom. Complete its other marks from spare donors after the Engineers and Soul Split are ready. Keep feeding spare levels to the lead. See [the three late battles](Scaling.md#beyond-w1600).

**Shared equipment.** Buy Burning Heart when safe, Decoy Dummy, Sturdy Shield, Scatter Scope, Archer Manual, Sturdy Fist, Necklace of Unity and Oath Helm in [shop priority order](Equipment.md#fixed-eight). Save 12 Essence and skip paid shop refreshes until the [eight cores](#choice-rules) are equipped.

### Two Engineers after W1000

The [late formation](../lua/policy/Intake/15_specialists.lua) waits until W1001 or later, all eight target items are maxed, four followers can stay and the field is outside pressure, boss and Judgement waves. The lead needs all five target marks. Phantom needs Earthquake 5. The starting supports must be fully trained, single-slot Seraphs.

1. Wait for a fresh, unlocked, single-slot Prism A. Train it as **Eclipse**.
2. Keep five archer supports in the final line. With six support slots, recruit an Advanced D for **Frankenstein**. With five, use a Rare A for **Demolitionist**. Other budgets keep the previous allocation.
3. Each candidate must be on the field before the last veteran in the support order can be traded. A lock on that veteran postpones the trade. Its projected inheritance must take the new body directly to the final class threshold. The actual hand still has to offer the requested subclass. Advance to the second exchange only after the first unit finishes training.

A promotion request belongs to one recipient. The formation reserves every trained Seraph before counting Engineers, including on resume. A rank-two Mastery pick or an unmarked Galaxy pick cannot displace one. After an interruption, retain established Engineers and refill a missing archer before another exchange. See the [equipment comparisons](Equipment.md#equipment-and-support-classes) and [regression tests](../tests/watch/test_prism.py).

### One Soul Split after both Engineers

Once the lead, controllers and both Engineers finish training and the field is full, seek Legendary S on spins and prefer it over a spare Prism in an Omen hand. Replace Volley on the support Seraph with the lowest stable ID. Keep Blind 5, Earthquake 5, Relentless 5 and Transfer 4. Continue on the same Seraph until Soul Split 5, including after a resume. The lead keeps Execute and Overlord. Eclipse keeps Volley. Return to support after the fifth copy.

The [moving-boss study](Scaling.md#moving-targets-and-fresh-followers) compares one and two holders, with and without recruits. A soul can give Transfer a nearby target even when only one enemy remains.

### Phantom against summons

Keep the second Majesty through training. Once both Engineers and Soul Split 5 are ready, the lead has Majesty 5 and Phantom has Earthquake 5, Transfer 4 or higher, Lifesteal and Volley, use a spare Rare A to replace Phantom’s Majesty with Chain. Upgrade Chain to 5 with later copies. Check the actual marks on resume and keep Chain when another Prism W arrives.

Only the [strongest Majesty applies](Mechanics.md#paired-imprints-and-revival-timing). The trade gives Phantom extra hits when enemies cluster, at the cost of the backup aura if the recruiting Seraph falls. Chain needs a second target. See the [W1540 comparisons](Scaling.md#phantom-against-grimwolf-orc-at-w1540) for the effect on boss HP and summons.

### Earthquake on the recruiting Seraph

Keep Relentless through recruitment and training. Once the full line has both trained Engineers, Soul Split 5 and Phantom’s Chain 5, target W on spins. Prefer Legendary W in Omen and favor Stones with more Legendary draws until Earthquake 5. The first match replaces Relentless on the lead. Keep Overlord, Majesty, Execute and Transfer intact.

The lead trades its stacking attack speed bonus for another chance to stun every enemy from range. This helps protect the followers when the front line loses control. Some fights take longer. See the [late battle comparison](Equipment.md#earthquake-on-the-lead).

### Bash on the control Seraphs

During the same W spins, use Advanced W to replace Volley on each remaining control Seraph. Finish one at a time. Pick the highest unfinished Bash level first, then the lowest fighter ID. Read the marks again after each absorption and on resume. Preserve Blind 5, Earthquake 5, Relentless 5 and Transfer 4. Leave the Soul Split holder and both Engineers alone.

Once the lead has Earthquake 5, prefer Advanced W in Omen and favor Advanced draws until every control Seraph has Bash 5. Then return to A. The extra stuns can [prevent Grimwolf from summoning wolves](Scaling.md#stopping-grimwolf-summons).

In a [detached training run](../output/stage1-27477013/expeditions/bash_training.csv), a supplied team with the lead already trained used Hammer, Nudge and 125 individual absorptions. The 15 Advanced W donors arrived over 36 spins from W1252 through W1257. W1258 targeted A and kept all three Bash marks at level 5. A separate run without Hammer and with the default ban order found four donors in 72 spins. Both runs skipped Stones and shopping. Draws vary.

### Earlier lineups

The [supply rule](../lua/policy/Menus/16_supply.lua) checks each retained archer after the original planner reaches support. Seek W until every archer has Earthquake, then A until each has Blind 5. Finish Seraph in order with D for Execute 5, M for Transfer 4 and D for Relentless 5. Return to A for support. Recompute after every change. Bloodline can use a spare donor only. These are targets for legal spins within the current budget. The policy never waits indefinitely for a particular draw.

On the W1000 reference formation, the [late intake test](../tests/policy/late_supply.lua) covers 31 spare families with 32 single traits or none. Two zero-cost archers with Concentration stay as a seventh controller. In the other 1,021 cases, Lifesteal and Transfer materials go to Phantom and the rest go to Seraph. All 1,021 become levels and preserve every held mark. This result applies to the tested formation. Earlier promotions and incomplete loadouts still use the role and capacity rules.

The historical callback run reached the aggregate support threshold with one of six archers still missing Earthquake. The new planner targets W on the nine affected W143–151 observations. Those observations are replays of decisions, without drawing replacement rewards or changing the recorded victories.

## Verify and inspect

```powershell
python -B -X utf8 -m autobound menus
python -B -X utf8 -m autobound menus --nudge SDDWSADWW --target D --last
python -B -X utf8 -m autobound menus --nudge WWWWWWAWW --target W --reverse --candle 1
python -B -X utf8 -m autobound menus --compare .\output\stage1-27477013\expeditions\expedition-27477013-159ef7c7d772
python -B -X utf8 -m autobound reels .\output\stage1-27477013\expeditions\expedition-27477013-159ef7c7d772
python -B -X utf8 -m unittest -q tests.policy.test_menus tests.policy.test_finite_choices tests.policy.test_reels
```

The [tests](../tests/policy/test_menus.py) evaluate all 9,139 first-hand subsets of the 39 remaining core IDs in all six orders, all item pairs, Stone pairs and host pair combinations. They cross-check [Lua](../lua/policy/Menus/20_nudge.lua) against [Python](../autobound/policy/nudge.py) on 9,216 single-blocker cases plus changing button lists, Cycle, preview, refund and invalid input controls. Use `python -B -X utf8 -m autobound menus --write` after reviewing the catalog hashes and decisions.
