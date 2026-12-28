# Roster development across waves

[Stage 1 mechanics](README.md) · Build 27477013

## What the sequence measures

[The startup experiment](../../lua/capture/Lab/98_journey.lua) executes a private restart through its initial economy, core and stone requests. Factory calls and persistence are substituted. [The series](../../lua/capture/Lab/98_series.lua) uses the recorded starting fields, a fresh private roster and a Stage 1 Endless object. Each sample has a nominal RNG seed, a fixed Endless map seed of 44 and a synthetic research profile with all flags enabled. The starting budget is 550 Gold, 2 Essence, 7 HP and two free core rerolls. Actual unlock progression is outside this design.

The default participant tries to claim completed stones, hire on W1–3, buy from a priority list and attempt up to six ordinary spins. Before each draw it consumes surplus units. It keeps a level-one non-Prism of the requested symbol for the following wave if possible. A held body costs its ordinary field space. The next draw can still be refused. Actors receive stable integer IDs within the sequence so a donor, a summoned Prism, a promoted unit and a deployment can be followed separately. Slot generation, ordered fixed cells, the prepared grid, revealed result and follow-up deliveries have separate records.

Class, awakening, item, core, hiring and aiming decisions are scripted experimental inputs. Choice hit tests return an abstract option on a private panel. The Nudge estimate scores both accessible directions on the visible grid against six equally weighted ordinary incoming symbols. The actual incoming draw has its own modifiers. A pending bonus offer can interrupt the countdown. At capacity a preferred incoming card can replace the lowest priority core. The applied change, currency debit, reroll usage and restored countdown are checked together. The buyer retains stock between visits. Each battle carries HP, income, cores, items and roster into the next preparation.

Read `road_config` for the policy, `road_samples` for a sequence, `road_rates` for aggregate counts and `road_pairs` for comparisons against mixed on the same labels. The W90 endpoint censors surviving paths. The experiment uses 32 policies and 16 start labels, with eight original and eight additional labels per policy. A nonterminal loss still contributes to survival. An earlier terminal defeat contributes its observed actions up to defeat. Totals per spin, per opportunity, per starting sequence and per surviving wave have different denominators. Later events are selected towards surviving rosters. The paired labels do not ensure common subsequent random choices.

Two controls sit outside the W1 comparison. `empty` tests the loss path. `control` starts at W39 with three granted LV100 Prisms and a supplied selection to force a core replacement. It exercises the W40 transition without estimating the probability of reaching it. A successful control proves that particular boundary was reached under the stated intervention.

## Turning a reserve into a payout

Use `journey_window` for one planned position per wave and `journey_opportunity` for its aggregate counts. Keep the waves in which spin two was never reached. A hand received at settlement cannot have affected the draw just taken. Recover the inventory before that draw from the next hand's prior inventory or from the final held list if no further hand appeared. The measured sequence is

1. The designated spin starts.
2. Bloodline Seal is already held.
3. The unit reserved on the prior wave is consumed at that position.
4. At least three requested ordinary cells are fixed.
5. The X2 modifier is applied.
6. The payouts for the draw deliver at least two guaranteed Prisms of that symbol.

A guaranteed Joker and possession of the full desired set are two overlapping subsets of step 5. Other draws can receive Prisms, including incidental grade rolls, separate stone grants and follow-up payouts. Inspect `journey_stage` and `prism_payout` before attributing a receipt to one line. A reserve and three fixed cells can coincide even when a different earlier transfer armed the effect. Do not infer which transfer was causal from the aggregate count.

## Five slots at level five

The receiver's absorb level and its imprint levels are separate. A donor's own held levels can improve the former, but its signature offers at most one increment to one slot. [The growth ledger](../../autobound/mechanics/roster/growth.py) records the following for each acquired Prism from arrival to consumption or the last observed preparation.

| Measure | Interpretation |
|---|---|
| Supply bound | Count the other bodies present on arrival and each later arrival once by signature. Cap each count at 5 and sum the largest five. Other team members can be included even if needed for survival. |
| Fed bound | Repeat the calculation using only units directly consumed by this receiver. |
| Peak | Maximum sum retained after a transfer. A replacement can remove several earlier gains. |
| First field | First observed battle deployment with five distinct signatures, each at level 5. Completion between battles may be lost before deployment. |

Each retained level reconciles against one transfer, less an uncredited transfer or a displaced level. These bounds use hindsight on the observed arrivals. Sacrificing a teammate can change the next fight and all subsequent draws.

For k Prisms paid together, exclude all k from the donor pool. Follow the group only until the first retirement or the observation limit. For a signature with n copies, split min(n, 5k) into blocks of five and one possible remainder. Sum the largest 5k blocks over all signatures. Each receiver can use at most one block per signature and at most five blocks overall. Group the selected blocks by signature and deal them round-robin. Each group has at most k blocks, so no receiver gets that signature twice. This attains the bound under free assignment. Actual donor timing, prior choices, roster space and survival can make it unattainable in play.

For example, with two recipients and 10, 10, 10, 10 and 7 donors of five signatures, either alone could attain 25. Together they have at most 47 of 50. Use `prism_group`, `prism_material`, `prism_growth` and `prism_deployment` to locate the shortfall. A zero group count means the path never delivered multiple Prisms in one ordinary draw.

## Donor allocation on a fixed stream and during play

[Allocation](../../autobound/mechanics/roster/allocation.py) replays the donors actually fed to a particular Prism or shared group up to its last common deployment. `recorded` checks each observed slot and displaced level. `keep` avoids replacing full slots. `normal` prefers Brace, Volley, Pierce, Relentless and Transfer. `frequency` uses signature counts observed through the current offer. All three forward rules prefer a usable increment, then a smaller loss on replacement, then progress on a more developed slot. `hindsight` knows the full stream and constructs the optimal assignment for final retained levels. Replacements, conversions and the first complete deployment appear in `allocation_rule`. The alternative assignments hold receipts and deployment dates fixed. They cannot measure how the roster would actually fight.

The connected study includes eight policies that change their transfer rules once a Prism is available. The `growW` and `growA` policies favor five accessible signatures and keep feeding the Prism above LV31. The `rotate` variants can change the next target using the visible board, current donors and unfinished slots. The `frequency` variants track the offers to eligible Prisms and select the receiver and replacement online. Compare each W policy against `mixed` and each A policy against `archer`. `frequencyCandle` and `frequencySeed` keep the respective `tornCandle` and `tornSeed` priorities and change only the training rule. A policy whose first Prism already differs from its comparison cannot isolate a later training decision. Inspect `journey_training` for the first observed divergence and `journey_by_panel` for the original and additional seed panels.
