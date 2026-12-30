# Team and training priorities

The [roster planner](../../lua/policy/Intake/10_prism.lua) assigns the paid slots. The [training planner](../../lua/policy/Intake/08_training.lua) picks the next missing imprint. Each [absorption](../../lua/policy/Intake/12_absorb.lua) chooses a recipient from the fighters the roster retains.

The [shared objectives](../../lua/policy/Menus/05_objectives.lua) connect those decisions to [Stones and Omen](Menus.md#choice-rules). The planner reconstructs role assignments from the field when you resume.

## After recruitment

AutoBound keeps Phantom and assigns the strongest Overlord owner to recruiting. Once Phantom reaches LV95 and two Prism A bodies are available, it can keep up to six more Prism archers. A trained line on a resumed save keeps up to four controllers until replacements have both control marks. An unused slot can hold one Bloodline donor.

**Eight paid slots.** Keep Phantom, five Seraphs including the lead, Eclipse and Frankenstein. Four ordinary followers share a separate pool. If a carry takes two slots, keep four Seraphs including the lead and field Demolitionist in place of Frankenstein. Both routes retain five support archers. The default run has no wave cutoff.

All imprints below target level 5 unless marked **4**. For each awakening, take the first available choice from left to right. The table shows the highest priorities. The [player rules](../../lua/policy/Intake/20_roles.lua) and [base order](../../output/stage1-27477013/roster/awakening_order.csv) cover the remaining cards. An offered hand may contain none of the top choices.

| Member | Count | Final imprints | Awakening priority |
|---|---:|---|---|
| Phantom | 1 | Earthquake, Lifesteal, Transfer, Volley, Chain | Crowd Guard → Front Guard → Gathered Afterimages → Twin Flash |
| Lead Seraph | 1 | Overlord, Majesty, Execute, Earthquake, Transfer **4** | Long Reach → Range Pressure → Focus Fire → Hymn of the Living → Return Ward |
| Control Seraph | 3 or 2 | Blind, Earthquake, Relentless, Bash, Transfer | Long Reach → Range Pressure → Return Ward → Hymn of the Living → Focus Fire |
| Soul Split Seraph | 1 | Blind, Earthquake, Relentless, Soul Split, Transfer | Same as control Seraph |
| Eclipse | 1 | Blind, Earthquake, Relentless, Volley, Transfer | Long Reach → Range Pressure → Focus Fire |
| Frankenstein | 1 or 0 | Blind, Earthquake | Impact Guard → Ranged Guard → Back to Back |
| Demolitionist | 0 or 1 | Blind, Earthquake, Relentless | Scatter Charge → Long Reach → Range Pressure. Delay Repelling Bomb to keep targets together. |

**Recruitment.** Prefer Calculated Luck, then Combat Experience among otherwise equal Prism A offers. On the field, switch only among fresh, unmarked LV1 candidates of equal slot cost before training. Never wait for either [spawn trait](../research/Scaling.md#growth-traits). Use Overlord level, then level, slot cost and stable ID to identify the lead. This also lets the Seraph branch make its rank-three choice before the first Overlord. Favor Undying, Predatory Instinct, Opportunity Strikes, Battle Fervor and Combat Shift when offered. Leave Rapid Strikes low on the lead because its attack penalty can outlast the benefit of extra speed.

**Training.** Reach Overlord 3 for four recruits, then Majesty 5. Spread Earthquake 1 across the line. Complete the lead and train Blind and Relentless before Volley and Transfer. Finish Earthquake 5 on a full line. Feed spare levels to the lead while training. See [the three late battles](../research/Scaling.md#beyond-w1600).

**Transfer.** Use Normal M to reach level 4 on the lead (40% damage to each of two neighbors), then level 5 on the rear Seraphs and Eclipse (30% each to three). The extra target gives [Blind and Bash more chances to land](../research/Scaling.md#transfer-on-rear-archers). On resume, keep Bash, Soul Split or Volley while upgrading Transfer. Give surplus Normal M to Phantom for level 5. Complete its other marks from spare donors after the Engineers and Soul Split are ready.

**Shared equipment.** Buy Burning Heart when safe, Decoy Dummy, Sturdy Shield, Scatter Scope, Archer Manual, Sturdy Fist, Necklace of Unity and Oath Helm in [shop priority order](Equipment.md#fixed-eight). Save 12 Essence and skip paid shop refreshes until the [eight cores](Menus.md#choice-rules) are equipped.

## When training pauses

On a fresh field, [the player](../../lua/adapters/Watch/60_turn.lua) can go straight to positioning and battle. It checks these conditions each wave, including after a resume.

- The recruiting Seraph is at least LV10,000. Phantom and the lead each have three awakenings. Support awakenings can vary.
- All eight paid slots are filled with the intended team, with no spare donor. Four followers can enter the next battle. All eight target cores and all eight fully upgraded items are equipped.
- Through W1000, the lead has Relentless and the supporting Seraphs have Volley. Phantom has its four permanent marks at level 5 and at least one Majesty. At W1001 training resumes until the [final lineup](#after-recruitment) and its marks are complete.
- Base HP is full. A hit, a shield activation, a lost battle or losing at least half the paid fighters calls for another training turn. Missing or expiring followers also prevent a skip.

AutoBound resolves mandatory choices first. A spin already in progress, a free spin credit or an activated Stone keeps the usual preparation sequence.

## Two Engineers after W1000

The [late formation](../../lua/policy/Intake/15_specialists.lua) starts at W1001 or later. Each exchange requires all eight items at their purchase caps, four followers who can stay, a trained lead and Earthquake 5 on Phantom. Start with fully trained, single-slot Seraphs. Postpone exchanges under pressure, on a boss or Judgement wave, and on the wave immediately before either encounter.

With **five support slots**, train [Earthquake 5 on the lead](#earthquake-on-the-recruiting-seraph) before the first exchange. Check it again before the second. This keeps five ranged Earthquake users while a new Engineer waits for its first Legendary W. With **six support slots**, five trained supports remain during each exchange.

1. Wait for a fresh, unlocked, single-slot Prism A. Train it as **Eclipse**.
2. Keep five archer supports in the final line. With six support slots, recruit an Advanced D for **Frankenstein**. With five, use a Rare A for **Demolitionist**. Other budgets keep the previous allocation.
3. Each candidate must be on the field before the last veteran in the support order can be traded. A lock on that veteran postpones the trade. Its projected inheritance must take the new body directly to the final class threshold. The actual hand still has to offer the requested subclass. Advance to the second exchange only after the first unit finishes training.

A promotion request belongs to one recipient. The formation reserves every trained Seraph before counting Engineers, including on resume. A rank-two Mastery pick or an unmarked Galaxy pick cannot displace one. After an interruption, retain established Engineers and refill a missing archer before another exchange. See the [equipment comparisons](Equipment.md#equipment-and-support-classes) and [regression tests](../../tests/watch/test_prism.py).

## One Soul Split after both Engineers

Once the lead, controllers and both Engineers finish training and the field is full, seek Legendary S on spins and prefer it over a spare Prism in an Omen hand. Replace Volley on the support Seraph with the lowest stable ID. Keep Blind 5, Earthquake 5, Relentless 5 and Transfer 5. Continue on the same Seraph until Soul Split 5, including after a resume. The lead keeps Execute and Overlord. Eclipse keeps Volley. Return to support after the fifth copy.

The [moving-boss study](../research/Scaling.md#moving-targets-and-fresh-followers) compares one and two holders, with and without recruits. A soul can give Transfer a nearby target even when only one enemy remains.

## Phantom against summons

Keep the second Majesty through training. Once both Engineers and Soul Split 5 are ready, the lead has Majesty 5 and Phantom has Earthquake 5, Transfer 4 or higher, Lifesteal and Volley, use a spare Rare A to replace Phantom’s Majesty with Chain. Upgrade Chain to 5 with later copies. Check the actual marks on resume and keep Chain when another Prism W arrives.

Only the [strongest Majesty applies](../mechanics/Combat.md#paired-imprints-and-revival-timing). The trade gives Phantom extra hits when enemies cluster, at the cost of the backup aura if the recruiting Seraph falls. Chain needs a second target. See the [W1540 comparisons](../research/Scaling.md#phantom-against-grimwolf-orc-at-w1540) for the effect on boss HP and summons.

## Earthquake on the recruiting Seraph

Keep Relentless through recruitment. With five support slots, start the switch when the team qualifies for an Engineer exchange. With six, wait for both trained Engineers, Soul Split 5 and Phantom’s Chain 5.

Target W on spins. Prefer Legendary W in Omen and favor Stones with more Legendary draws until Earthquake 5. The first match replaces Relentless on the lead. Keep Overlord, Majesty, Execute and Transfer intact.

The lead trades its stacking attack speed bonus for another chance to stun every enemy from range. This helps protect the followers when the front line loses control. Some fights take longer. See the [late battle comparison](Equipment.md#earthquake-on-the-lead).

## Bash on the control Seraphs

After both Engineers, Soul Split 5 and Phantom’s Chain 5, use Advanced W to replace Volley on each remaining control Seraph. Finish one at a time. Pick the highest unfinished Bash level first, then the lowest fighter ID. Read the marks again after each absorption and on resume. Preserve Blind 5, Earthquake 5, Relentless 5 and Transfer 5. Leave the Soul Split holder and both Engineers alone.

Once the lead has Earthquake 5, prefer Advanced W in Omen and favor Advanced draws until every control Seraph has Bash 5. Then return to A. The extra stuns can [prevent Grimwolf from summoning wolves](../research/Scaling.md#stopping-grimwolf-summons).

In a [detached training run](../../output/stage1-27477013/expeditions/bash_training.csv), a supplied team with the lead already trained used Hammer, Nudge and 125 individual absorptions. The 15 Advanced W donors arrived over 36 spins from W1252 through W1257. W1258 targeted A and kept all three Bash marks at level 5. A separate run without Hammer and with the default ban order found four donors in 72 spins. Both runs skipped Stones and shopping. Draws vary.

## Earlier lineups

The [supply rule](../../lua/policy/Menus/16_supply.lua) checks each retained archer after the original planner reaches support. Seek W until every archer has Earthquake, then A until each has Blind 5. Finish the lead Seraph in order with D for Execute 5, M for Transfer 4 and D for Relentless 5. Return to A for support. Recompute after every change. Bloodline can use a spare donor only. These are targets for legal spins within the current budget. The policy never waits indefinitely for a particular draw.

On the W1000 reference formation, the [late intake test](../../tests/policy/late_supply.lua) covers 31 spare families with 32 single traits or none. Two zero-cost archers with Concentration stay as a seventh controller. In the other 1,021 cases, Lifesteal and Transfer materials go to Phantom and the rest go to Seraph. All 1,021 become levels and preserve every held mark. This result applies to the tested formation. Earlier promotions and incomplete loadouts still use the role and capacity rules.

The historical callback run reached the aggregate support threshold with one of six archers still missing Earthquake. The new planner targets W on the nine affected W143–151 observations. Those observations are replays of decisions, without drawing replacement rewards or changing the recorded victories.
