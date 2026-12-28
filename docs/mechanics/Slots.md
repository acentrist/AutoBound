# Slots and recruitment

[Stage 1 mechanics](README.md) · Build 27477013

## Evaluation and payment

The board has three rows and three columns. Line IDs 1–3 are rows from the top, 4–5 the diagonals, 6–8 the columns from the left. The string format uses row order, with `J` representing the game's `Joker`. W, A, S, M, H and D denote Warrior, Archer, Spearman, Mage, Cavalry and Duelist symbols.

1. A line wins if removing all Jokers leaves at most one distinct symbol. A line of three Jokers evaluates to Joker.
2. The grid qualifies for jackpot if the **entire grid** has at most one distinct non-Joker symbol. For example `WWJ/JJA/WWJ` wins all eight lines but contains both W and A. It fails the jackpot test.
3. A fresh jackpot sequence must claim at least one line with ID 1–5. A sequence made only of columns did not qualify. A repeat claim against a paid result failed. Selection uses the **last non-Joker payout step** in the supplied order. Reversing the sequence can move the index. An all-Joker grid can award a jackpot without a Prism step.
4. The slot result, the claim, selection of a Prism step, the reward multiplier and creation of roster entries are separate events. A matching picture on screen is insufficient evidence of the number of units received.

The shape enumeration in `slot_patterns` uses 115,179 canonical boards. Assigning the six ordinary labels to those shapes covers all 40,353,607 grids over seven symbols including Joker. The default independent draw has base weights 20%, 20%, 20%, 15%, 15%, 10% and zero Jokers. Under that model P(any line) is 22.740518% and P(jackpot) is 0.00016139%. These are checks on the calculator. A prepared spin can depart substantially from both.

Evidence includes [Lab/30](../../lua/capture/Lab/30_slots.lua), [Lab/31](../../lua/capture/Lab/31_jackpot.lua), `jackpot_payout`, `jackpot_x2`, `jackpot_nudge` and [rules.py](../../autobound/mechanics/rules.py). The checks include six targets × 512 Joker masks and four boards × 256 line subsets in both orders.

## Reveal, delivery and delayed Essence

The same spin can have multiple deposits. For the 304 draw observations in [the reveal panel](../../lua/capture/Lab/98_lever.lua), the initial display added 2 Essence for at least five lines. A paid jackpot claim added 2 more at settlement. With Echo Mirror (08) equipped, a blank with four or more of one ordinary symbol yielded 1 Essence once per wave. Counting a Joker as an extra copy would misclassify some controls. The grant on a blank is distinct from the two credits on a winning draw.

[Late selection](../../lua/capture/Lab/98_late_echo.lua) varies ownership before or immediately after a draw, payment, assistance, a second draw and admission to combat. In the 576 controls, choosing Echo Mirror immediately after a qualifying **paid** blank left the first receipt unchanged. Starting another accepted spin paid the outstanding 1 Essence, including on a free spin. If no spin intervened, entering combat paid it. A refused attempt left it available for admission. A free first draw or a Nudge or Blast actually applied before selection precluded that delayed payment. Merely considering an unavailable assist did not have the same effect. Inspect `echo_late`, `journey_board` and `journey_stage` to separate the deposits.

## What the Comeback Lever guarantees

A pending Comeback Lever first affects the generated board. Bloodline Seal and a guaranteed Joker can subsequently overwrite cells. [The controlled matrix](../../lua/capture/Lab/98_lever.lua) records the generator, explicit coordinates, pending board, initial reveal and number of delivered units. The pending flag is explicitly supplied at W1, W5 and W41 on two synthetic profiles. The connected tests also record actual pending flags after base damage.

* On W41 with all research the control contains 512 seeds per condition. The generated boards won on all admitted pending draws. Ordinary paid, free and guaranteed-Joker-only results retained at least one win. The application of the three Bloodline cells could erase every line. A rejected attempt retained the pending flag.
* One example is `HWSMMSSAS`, a vertical S win. Fixing cells 8, 9 and 1 to W gives `WWSMMSSWW`, a blank. For this one generated board, 49 of the 84 possible placements leave no win. With one additional Joker, 161 of the 504 layouts are blank. Each layout is counted once. This enumeration makes no assumption about the game's placement probabilities.
* Run `python -B -X utf8 -m autobound query lever HWSMMSSAS/W` for the layout counts or `python -B -X utf8 -m autobound query lever bloodline --details` for observed draws. `deferLever` defers the planned absorption and X2 to spin two in this overlap. The second draw may become unaffordable.

## Preparing the next wave

The tested core capacity is eight. Either machine can use the 32 shared cores. Each has eight more machine-specific cores. Filtering and having enough slots do not guarantee a future offer. Core IDs are strings, including their leading zero.

| Core | Observed behavior and constraint |
|---|---|
| 04 Ban Stamp | A selected ordinary symbol must be visible on the current grid. Preparation excludes it for that spin. The next preparation no longer carries the ban. |
| 07 X2 | Arming and paying are separate. 199 gold failed the payment test, 200 succeeded. The paid preparation consumes the payment and returns reward multiplier 2. A forced Prism spawn request with count 2 produced two Prism records. |
| 12 Old Crown | Adds five percentage points to the selected ordinary weight and rescales the others proportionally. Selection requires a visible ordinary symbol. Once selected, the effect persists when the symbol leaves the board and across waves. The name of this core is separate from the Joker wildcard. |
| 13 Joker Seed and 22 Wildcard | Add 0.015 and 0.020 to the random Joker chance. Wildcard also has a distinct extra reward path. |
| 14 Torn Note and 19 Black Note | Torn Note acts on its sixth counted preparation. Black Note acts on the first spin of a wave. Both can supply fixed Joker positions in an aligned fixture. Free, paid and automatic preparations advanced its counter in `note_alignment`. Stone preparations did not. |
| 15 Bloodline Seal | The first eligible absorption records the donor symbol. The next preparation fixes three cells to it. A second donor did not replace it. Joker did not provide three wildcard cells. The wave boundary reopens eligibility. |
| 27 Witch's Torch | The first qualifying win protects winning lines, Jokers and marked golden cells. The other cells can be rolled again. Confirm the new reward line IDs and exclude paid lines. |
| 36 Reverse Axis and 39 Jester's Candle | Reversing can remove an off-target top cell. Candle specifies one incoming Joker column. An upward move or a cyclic move does not use the same substitution as a downward incoming draw. |
| 41 Hot Chili and 45 Spore Shroom | Row Blast requires at least two ordinary cells. The leftmost non-Joker sets the Spore symbol, including when only one target symbol is in that row. A symbol Blast requires a matching pair. |

For the tested Spore case let `j` denote random Joker probability. Before a ban, the ordinary conditional target weight is `0.40/(1-j)`, plus 0.05 when Old Crown favors the same symbol. The other ordinary weights scale to fill the remaining mass. Then remove the banned symbol and renormalize. A free cell has probability `j+(1-j)×p_target` of matching the target or Joker. Fixed cells are outside this draw. The 1,176 cases in `spore_weights` test symbol identity, ban, Old Crown and Joker combinations.

For a spin with exactly three fixed target cells and `b` fixed Jokers, the independent direct jackpot probability for the target is `q^(6-b)`, with `q` the matching probability above. This is conditional on obtaining the donor and preparation. The Torch model in [wheel.py](../../autobound/mechanics/slots/wheel.py) weights the actual protected cell geometry. A possible Nudge opportunity uses a separate estimate. The model omits several full-run constraints and does not choose a globally optimal build.

The paired draw study in [Lab/87](../../lua/capture/Lab/87_setup_trials.lua) retains every setup board, including cases with no usable Blast. It compares separate modifier cleanup orders, different symbols, a second-spin option, alignment and the X2 tradeoff. Some of those component inputs are infeasible with the main action checks. Use the following tests for availability.

## Eligibility and settlement

The [session harness](../../lua/capture/Lab/86_callbacks.lua) obtains the Lua callbacks installed on the title's slot and resolves their dependencies by gameplay names. It supplies a substitute environment, fresh roster, new grid and explicit credits. The update loop, manual activation buttons, automatic choices and achievement, checkpoint, sound and visual calls are outside these tests. The harness restores function environments, mutable counters, core state and quest bindings after the task. This adapter is version-sensitive.

1. Entering a new wave resets the spin index. Attempting a Blast or Nudge is refused with `need_spin` at index 0, including on a board that would admit an action. When the index is positive, assisted moves can be available even after credits run out. An active win sequence, pending Torch, a jackpot, a stone spin or a used action can each block an assist. See `assist_gates` for individual action results.
2. A W40 Blast can leave a pending Spore symbol in the serialized core state. When preparing W41, that field did **not** change the new weights. In the six same-wave controls the selected target with Crown went to 45% before a ban. The effect was spent by the next preparation. See `spore_carry`.
3. A successful first-spin setup for Blast in W41 can only affect a **later** spin. It can also spend Torch on an earlier win. The Nudge alternative can make use of Black Note, a reserved donor and the remaining assists on spin 1. For both machines the experiments include a usable matching donor, prior access to the desired Old Crown symbol and all eight named cores.
4. At settlement the callbacks ran `prepareSpin`, registered winning lines and queued any Torch reroll, then executed `onSpinEnd`, `onSpinResult` and `finishSpinModifiers`. Ordinary weights returned to baseline while the result retained the reward multiplier. The exact order and a flagged payout example are in `paid_steps`. The forced-step example passed the special flag explicitly to the line summon function.
5. The [session trials](../../lua/capture/Lab/87_callback_trials.lua) count a chosen target step before playing out its reward animation. They do not credit steps from the setup spin or from Blast itself. Every setup is retained. `reference` uses 04 07 12 13 15 19 22 39. Both random Joker cores fill out the eight slots of one possible interpretation of the supplied example. The `torn` cases split the sixth-spin timing from the cost of arranging it. Compare the offset, spin number, bet and success numerator before interpreting any rate.

For the measured price query on nonnegative balances, halve and floor the base cost if Nutrient Leaf applies, then subtract 25 for Rewind Clock, 50 for a qualifying assist miss and the last-spin bonus if applicable. Clamp at zero. A free credit waives the ordinary charge. X2 still costs 200. A rejected start keeps all credits and gold. On a successful ordinary paid spin the **base** price rises by 50. The 100 + 150 + 200 progression costs 450 in the six-spin case supplied with three credits, or 400 with the tested final discount. See `spin_budget`, `spin_discounts` and `clock_settlement`. These are separate tests of the discount query and charging state.

## Paid setups

The second study in [the callback trials](../../lua/capture/Lab/87_callback_trials.lua) uses the installed wave-end and absorption handlers on new local state. A simulated W40 victory at 20 s with three deaths and no bonus, loot or carry supplies **500 gold and zero free credits**. The preceding W40 spin, where used, is the third paid draw and consumes a separate 200. Keeping an ordinary donor available is an input. The price of building the roster, combat and any skipped spins are outside this study.

* With X2, a W41 opening target costs 100 + 200 and leaves 200. On the Blast route, the W41 setup costs 100 and the target usually costs 150 + 200, leaving 50. Gold Tooth after an opening win makes the second draw free apart from X2. This leaves 200 and the next base price stays at 150.
* In `funded_price` a losing first draw followed by a Blast win blocked the Rewind Clock discount. The same sequence did not fund a Gold Tooth credit. Nutrient Leaf on the second W41 draw charged 75. On the installed entry path the new W41 Leaf discount survives a prior paid loss. See `leaf_admission`.
* The Nudge comparison tries an upward shift only with Reverse Axis. Where equipped, Trickster's Cube uses the first legal clockwise rotation that leaves an actionable pattern. Rebound Axis can shift twice when the remaining mismatches are in the middle and possibly bottom of one column. The follow-up requires the eligibility check again on the same reel. No hidden incoming symbol is read.
* All target successes settle their reward sequence with the installed update callback. The collector checks that the guaranteed **target** records match X2, stores extra natural target rolls separately and counts no incidental roll from other payouts. Earlier wins and non-target awards do not populate the roster. Look up `funded_rates` for rates and `funded_trials` for examples and counts. Target steps per attempt, guaranteed units per attempt, forced units per W41 expenditure and remaining gold are distinct metrics.

## Roster delivery

The [reward update](../../lua/capture/Lab/88_delivery.lua) runs against the installed spin callbacks in an isolated environment. The 91 board and loadout pairs each use one ordinary and one doubled payout. Another 216 setups, with the one mismatch in the bottom row, run through both the initial draw and a Nudge or Torch action. Use `delivery_totals` to link each phase to the raw calls and the appended members. A special-line instruction that produces a Prism with zero ordinary grade chance is the evidence for a guaranteed summon. An ordinary roll can also carry the marker.

* WJJ/JJJ/JJJ produced a guaranteed W on step 6, doubled to two by X2. JJJ/JJJ/JJJ gave an award and a final special instruction. All grants were Special.
* WJW/WWW/WWW with Resonant Anvil and Wildcard paid eight base units plus three extra units. X2 paid sixteen plus three. The additional units had their own grade rolls. The Four-Leaf Clover fixture added two more on its winning line.
* The tested downward Nudge pays matching lines from 1–5 plus the moved column. Torch pays newly won lines. A test starting with 50 roster entries still appended the units. Deploying all of them is a separate question.

## Board changes and overlapping effects

* `core_pairs` checks 1,064 machine-compatible pairs at the preparation boundary, including both orders. There are 1,128 unordered pairs of 48 cores, of which 64 mix incompatible machine-only groups. These checks do not measure the entire activation chain.
* `repeat_wins`, `clover_cells`, `clover_samples`, `extra_patterns`, `golden_claims` and `echo_usage` cover overlapping payouts. Clover applies to the first qualifying line containing its marked cell and grants two ordinary-grade extras. A Clover location is random. Anvil needs four copies of an ordinary winning symbol. Echo Shell can target only eligible cores. Seal did not qualify in the tested open state.
* `nudge_preview` separates a visible preview from the handoff used by the action. Rebound Axis gave one follow-up on the same reel. The follow-up did not recursively grant another. Fresh lines, old lines and reward lines are distinct lists. Check `nudge_effects` for refunds and gold.
* `hot_rows` tests 343 possible row patterns in each of the three positions. `mirror_fill` covers direction, Oracle's Mirror and Arsonist's Lighter. Survivors keep vertical order. A revealed incoming symbol is nearest the survivors. An extra removal increases the removal count without necessarily meeting Blast Cart's four-matching-symbol requirement.
* `recovery_profiles` weights legal rescue operations on losing grids. The bare model gives a Crooked Fang win opportunity on about 51.29% of losses. For a downward Candle Nudge, the probability that at least one possible Joker column works is about 79.27%. One uniformly random column works about 40.74% of the time. These opportunities have overlapping sets of boards.

## Reel stops and Golden Lever

The [manual stop study](../../lua/capture/Lab/98_settlement.lua) makes a distinction between a guaranteed mark on a reel strip and a guaranteed position on the final board. The 896 cases combine two loadouts, 16 seeds and 28 stop schedules. The assisted fixture reserves three W cells and one Joker. All four occur on the pending grid. A manual Hammer of Fate stop can expose a different part of the strip. A matching symbol can also occur by coincidence.

* With 1/60 s updates, speed 8, acceleration period 0.12 s and period 64, add `8 × (1 − max(0, 1 − j/7.2)^2) / 60` for each update j starting at 1. The shift is one plus the floor of that distance. The measured stop index is one plus the residue of the negative shift modulo 64. The reserved marks begin at strip positions 62, 62 and 61. In the tested setup, stops at ticks **18, 18, 25** aligned all marks. These are synthetic frame counts. A live animation can have a different step schedule.
* The separate 424 payout fixtures cross the marked cell with X2, Joker's Grin, pity and the guaranteed step. Use the **final** golden position after any relocation off a Joker. The Grin selects the better of two grades on the first eligible copy. Golden Lever then raises the grade on each eligible grant, capped at Prism. A forced Prism resets grade counters. Extra line grants have their own checks.
* Try `golden WJWWWWWWW/5/2/0/0/1`. This starts with two guaranteed W Prisms and zero pity. With Grin available, the base-line probability of a third or later Prism is **4.6012%** when the final golden cell is central, **4.2177%** when it is top left and **1.4895%** with no golden cell. These are conditional distributions over grades on an already known board. They exclude the chance of first drawing it.

## Loss correction and grade pity

The correction roll and the legal board edit are separate checks. `luck`, `luck_state`, `correction_patterns` and `correction_weights` cover the tested counters, early uses and protected cells. The ordinary replacement must create exactly one winning line. A matching pair containing a Joker is insufficient in the tested edit rule.

| Wave | Loss count and streak roll |
|---|---|
| 1 | Disabled |
| 2 | 3 → 25%, 4 → 60%, 5+ → 100% |
| 3 | 4 → 20%, 5 → 55%, 6+ → 100% |
| 4+ | 4 → 15%, 5 → 30%, 6 → 50%, 7 → 75%, 8+ → 100% |

Early-use and permanent counters gate the W2 and W3 streak rules. Starting at spin 3 with no win, the tested round floor is 70% through W5 after W1, 20% on W7 and 45% otherwise. Use the greater eligible probability.

The base rarity weights Normal through Prism are 80%, 15%, 4.5%, 0.4%, 0.1%. The enabled Rare correction starts at counter 20, adds 2 percentage points per step and caps Rare at 40%. The Legendary correction starts at 80, 70 or 60 for tiers 1, 2 or 3 and adds 0.5 point per step. Both take mass from Normal then Advanced. If the pool is exhausted the gains are scaled together. This correction leaves the Prism component unchanged in the measured inputs. `grade_pity` includes counter resets across grades.
