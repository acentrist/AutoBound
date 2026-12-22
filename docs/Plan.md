# AutoBound delivery plan

Two private Stage 1 Endless expeditions through W1000 are [verified](../output/stage1-27477013/expeditions/Results.md). Hammer 947 stopped at W1000 and Endurance 6101 won through W1400. Both kept 7 base HP without using the shield. The tested starts use synthetic full research. Fresh draws and the visible user experience require their own evidence.

## Checkpoint after W1400

| Step | What has passed | What is still open |
|---|---|---|
| 1. Baseline | Hammer 947 reached W1000 at 7 HP. Its wave records and decisions replay offline. | Preserve this baseline across collector changes. |
| 2. Early survival | All ten held-out VanguardPivot starts won through W151 without a base hit. Nine had four followers and at least four dual archers. | Label 5203 reached three of each. Endurance targets Overlord 3 sooner in this case. |
| 3. Decisions and distance | Complete. Endurance 6101 won W1–1400 with HP7. The sealed capture passed 1,514,828 checks and replay of 30,785 intakes. The [late supply rule](Menus.md#after-recruitment) covers 1,023 spare cases on the reference formation. | Operator stop during W1401. No result is claimed for that battle. The later rule has separate offline coverage. |
| 4. Practice | The callback-based Nudge session won W1–151 at 7 HP with 3,908 confirmed actions. | It cannot verify mouse input or manual speed changes. |
| 5. Organization | The package separates pure decisions, game adapters, reports and tests. An extracted archive started Slotbound with the active profile. | Recheck the release after the live fixes. [Full export validation](Catalog.md#working-with-a-full-mechanics-capture) runs separately after a new collection. |
| 6. Visible play | The [watch driver](Watch.md) won W1–151 in one visible session at 7 HP with 8,511 confirmed actions, 12 doors, 1,474 placements and no shield use. | Repeat the complete route with the hold and checkpoint adapters. |
| 7. Hold to absorb | The [mechanics study](Mechanics.md) tested victim order, lock exclusions, actual removal, matching upgrades and release. In a live test, four donors took 1.83 s after activation. The receiver and protected unit remained. | Measure end-to-end groups, including lock cost, on a long run. |
| 8. Private continuation | Separate processes restored W3 and W6 saves, including a protected unit, then won W4–5 and W7 respectively. An interruption during W41 left a valid W40 save. A new launch restored the team, pending door and inventory, then won W41–45 with HP7. | Retest with followers and late equipment. |

### Visible play checks

The first long test target is W151. It covers two Gatekeepers, the W150 host decision and the next battle. The individual-transfer build reached it in 8,548.402 s, including 18.603 s at launch, 7,718.1 s preparing and 811.698 s fighting. Phantom first appeared at W14, Seraph joined at W23 and the first three followers entered at W59. W151 retained both hosts with four followers and three archers carrying both marks. The game ran at the player's 3× setting. A failed control ends a run and does not count as a combat loss. Keep the W1000 and W1400 evidence in the simulator section.

* Previous Nudge requests lacked a receipt at W8 and W17. Capture the board and counters before delivery, after delivery and at timeout. Never repeat a shift on an unknown result.
* In the W23 run the only remaining fighter disappeared from the selectable list during placement at W24. A regression fixture now verifies that the same held fighter can complete the drop. A changed screen or replaced actor still cancels the action.
* Another start stopped at W6 after the spin charge and a checked board with inconsistent counters. Wait for the counter changes and log intermediate states. Reject duplicate charges or excess increments.
* A fresh start won W1–26 at 7 HP and stopped in W27 when an awakening appeared during placement. An archer had reached level 67 in one transfer. Check for another available awakening before issuing a field action. A fixture covers the gap between hands and a missing second offer.
* A separate visible start won W1–13 at 7 HP. A 12-unit field at W14 did not yield the intended receiver after the lift. Vary the held donor's contact point, check the native picker on each draw and record failed contact separately from a different target. These conditions were indistinguishable in the original log.
* The next start won W1–36 with HP7. At W20, offsetting a held archer by (+8, −8) in a 20-unit roster delivered Volley to the intended recipient. At W36 the full inventory exchanged Golden Crest for Wildcard. At W37 the game acknowledged Nudge on spin four but the final board had changed outside the selected reel. The anti-diagonal matches a possible Witch's Torch reroll. The earlier journal has no intermediate grid or mask. Require both for future rerolls and reconcile the payment counters.
* Compare real time spent in preparation and combat at the same milestone. Keep manual speed changes and unobserved victory packets visible in the report.

### Hold to absorb

The W151 baseline used 2,701 individual transfers, including 2,532 conversions, 115 upgrades, 40 inserts and 14 replacements. The transfers took 2,956.138 seconds. At W45 Seraph received 21 consecutive Relentless donors, then Phantom needed a different group. A run of profitable transfers can stop before the next intended recipient.

1. Project the individual decisions on a copy of the roster. Do inserts, replacements, reserve redemptions and choices affecting a different unit separately. Only consider full recipients and compare every level and mark against the native order. A matching mark below five can gain a level during a hold. The [standalone replay](../tests/watch/test_hold_capture.py) checks the two measured tables against the same collector in 1,900 assertions.
2. Protect the rest of the roster before any bulk action. Check actual locks on live objects and compare the game's eligible donor set to the plan. Include other recipients, temporary reserves, support archers and unassigned Prisms in the protection check. Never rely on the order of selection or on releasing just before a valuable donor.
3. Use the active game's lock and bulk controls at ordinary speed. Check each removal, unchanged protected identities, recipient growth and final count. If no safe batch can be proved, use individual transfers. A delivered command with missing evidence must stop without a retry.
4. Test incorrect locks, a changed roster, a missing control and an interrupted hold. Compare observed timings including protection costs. Report visible results separately for individual and bulk runs.

The [roster replay](../tests/watch/reconstruction.lua) used all 2,433 individual transfers from the practice session. With the [D reservation change](Menus.md#reserving-d-for-bloodline), single-family groups without Lunchbox gave 877 overlapping candidate starts. Allowing a new family at a higher grade and tracking each Lunchbox gave 1,313 starts, including 994 with several grades and 608 with Lunchbox. The current individual choices agreed with 12,878 projected steps. A second pass fixed the selected donor and reversed each remaining family to model a different distance order. Every step used the same recipient and both passes finished with identical levels and marks.

On 422 starts the Endurance rule preferred Overlord over Earthquake from W90 onward. On another 88 starts an available D took priority over a sixth archer. This replay compares possible groups with today's individual choices on recorded inputs. Overlapping starts do not count as independent deliveries or measured time savings.

### Private continuation

1. Keep the individual W151 result separate. Earlier journals describe decisions and observed outcomes. They lack the complete game state needed to continue.
2. Inspect the game's Endless slot interface and when it makes a checkpoint. Keep the profile, publishing, achievement and default filesystem guards in place. Only the private run may supply a checkpoint.
3. Prefer a completed wave boundary with no outstanding choice or delivered transaction. Keep the last complete checkpoint if an interruption cuts a write short. Reject a wrong build, mode, stage, wave or incomplete save. Never load executable text from a checkpoint.
4. Start the next private session through the title. Check the restored roster, imprints, paid capacity, locks, inventory, balances and wave before allowing any new input. Verify a clean stop and a second process. Keep evidence for a resumed segment separate from a continuous W1 result.
5. Document what F8, closing the game and a forced exit can recover. Do not promise that killing a process will create a checkpoint.

During preparation for W41, a diagnostic reader denied write sharing while the game reopened its journal. The log ends at the third spin request. No delivery receipt or final session result could be recorded. The interrupted segment has 40 confirmed wins. A second process loaded the W40 checkpoint through the Stage 1 save control. It recovered seven units, eight cores, currency and the first door choice. It chose the core reward, won five more waves at 7 HP and saved after W45. The new segment has 243 confirmed actions. Neither the unconfirmed spin nor a second copy of W1–40 counts toward that result.

The current writer holds its two live files open and flushes every entry. The Windows test reproduces the conflicting reader with a temporary fixture. Other tests interrupt a spin receipt, a checkpoint file, a rename, a checkpoint journal entry and the final report. A failure before the journal commit must leave the preceding save usable.

## Work in order

1. **Preserve the simulator baseline.** Keep the build, settings, policy, start label, ordered decisions, full costs and receipts. Recompute the choices with LuaJIT and audit every admitted wave. Keep supplied states, continuous simulations, practice sessions and input-driven sessions in separate result sets.
2. **Stabilize W1–151.** Complete the [fixed schedule](../config/vanguardpivot.json) with all ten labels, including losses and incomplete starts. Report all wins without a base drop and the subset with four followers and four or more archers carrying both Blind and Earthquake at W151. Check W10, W15, W20 and W25 before the late build exists. For each miss, trace the earliest failed condition, including missing Prism draws, equipment, paid units lost and donor choices. Change a decision only when that evidence suggests a useful test.
3. **Compile the finite decisions and extend the run.** Before launching the long policy, rank every legal awakening for all final classes and account for zero- and two-slot promotions, current roles, locked cards and capacity. Check every catalog candidate and reordered hand offline. Preserve the frozen panel as a control. These rankings express priorities inferred from effects and observations. Test the resulting policy on fresh draws.

   Preserve the 1/60 s simulation step and actual hit-stop observations. Track the W1000 result separately from the eventual stop. Continue from W1 beyond W1000 as far as practical, reporting the last verified victory, any damage, time to kill and stop reason. Compare a small number of evidence-backed changes to gear and host selection. Track follower turnover, attack share and control gaps. A timeout remains unresolved. A supplied W1200 and forecasts cannot certify a continuous run.
   Extend the finite policy to every known Nudge core, shop item, host pair and Stone. Preserve the actual button after sorting. Resolve ties without offer-order bias. Score the actual delivery path, including repeated lines intersecting a shifted reel. Handle Cycle, a visible preview and Jester's Candle. Compare Python and Lua across controlled boards and archived observations. Use nominal weights for unseen symbols and as a tiebreaking estimate for future draws. Preserve archer supply until the Blind requirement is met. Include the remaining manual reel windows and Nudge availability in the Hammer decision. Report these [decisions](Menus.md) separately from the frozen expedition that generated the observations.
4. **Verify the practice adapter and commit.** Check the actual profile, machine, offers and battle outcomes with writes and score submission suppressed. Match each action to a receipt. Reconcile the roster after expiring boss followers leave. Investigate discrepancies that could change a decision or invalidate a result, retain unresolved traces separately and return to the main task. Commit the strategy, observations and tests in local Git.
5. **Refactor and verify in a separate commit.** Organize pure Lua decisions, simulator and game adapters, data acquisition, Python validation and reporting, tests, configuration, scripts and English guides. Keep historical source fingerprints and evidence readable. Exercise the development commands, offline replay, fresh assembly and actual launch. Check the packaged copy outside the checkout. Keep the repository local.
6. **Deliver a visible launcher.** Start Stage 1 Endless from one script. Use the native controller and selection APIs after the matching screen has rendered. Inspect rate-ups and the Stone stand before choosing Nudge. Open the store and confirm its visible offer before purchasing. Select the actual donor and recipient, show their overlap and verify the preview before accepting an imprint. Leave the 1×, 2× and 3× controls to the player. Allow hover inspection and F8. Prevent player clicks, drags and shortcuts from changing the run outside those controls. Preserve normal timing, research, draws and costs. Show wave, HP, task and stop reason. Require a receipt before spending again. A missing control or ambiguous result must stop with an explanation. Keep the simulator and accelerated practice drivers separate. Verify transitions, purchases, uninterrupted waves and cleanup. State the tested horizon separately from simulation success.

## Strategy and priorities

Keep Phantom alongside Seraph when both fit. In [three supplied transfer cases](Evaluation.md) absorption was slower and cost more lives. Use the [155 measured forms](Vanguard.md) to fill temporary roles. Build Seraph's Overlord and supply Earthquake to the archers missing it first. Preserve Blind and stun coverage. Give late damage over time low priority. A full team of Prisms is unnecessary for the proven route.

Late HP grows by 3.6% per wave and enemy attack by 1.8%. Even renewed followers face roughly twice the work per attack every 40 waves. [Combat](Speed.md) took 99.49% of the baseline run. Check faster damage against the same safety measures. Test equipment availability, purchase cost and door effects before assuming an isolated improvement can be acquired in time. Avoid broad combinations of minor variations.

## Investigation and maintenance

Use the English [field guide](../README.md), [mechanics notes](Mechanics.md), game exports and [SQL queries](../sql/examples.sql). Keep observed IDs and actual outcomes separate from predictions. The following questions and checks apply to each game update.

## Questions in order

1. **What can be acquired?** Index the forms, skills, awakening pools, factions, imprints, traits, items, cores, machines, stones, quests, enemies, hosts and unlocks. Link by category plus ID. Retain the English display name as an attribute.
2. **What transitions are legal?** For each trigger, record the prior state, request, accepted or rejected result, resource changes, pending callbacks and final state. Distinguish a legal hand, an eligible click, payment, payout, roster addition and battle admission. Force a negative control at each boundary.
3. **What effects matter in combat?** Compare identical placements, levels, status sources, elapsed time and encounter assignments. Vary one effect or a small set of interactions at a time. Check maximum HP, current HP, defense, shields, damage credit, summons, revival, movement and the breach condition separately.
4. **Which choices survive the cost of reaching them?** Carry the result of one transition into the next. Charge the setup draw, the donor, the bet, missed or refused actions, redraws and discarded or held alternatives. Check the roster and active inventory before counting a team as available. Keep acquisition assumptions beside each result.
5. **Which results repeat after an update?** Compare two independent launches of the same build before interpreting build-to-build differences. Rebuild the accepted exports from the archived raw pair. Flag changed rules, changed instrumentation and sampled variation separately.

## Candidate strategies

| Question | Comparison | Measurements that can change the choice |
|---|---|---|
| Save a donor for the next wave | Consume now, retain locked, absorb a Joker first, absorb an ordinary donor before the next draw | Slots lost, donor survival, trigger owner, fixed positions, grant and remaining gold |
| Increase target jackpot frequency | Reconstructed Nudge example, Witch's Torch, reverse or repeat Nudge, Cube, Hot Chili with Spore and timed Torn Note | Target steps and actual Prism grants per attempt and per expenditure, including misses |
| Insist on eight particular cores | Exact first eight, additional skipped choices, swap after the eighth slot, fewer required components | Eligibility, card probabilities, countdown, remaining redraws, discarded effects and opportunity cost |
| Develop maximum-rarity units | Direct signature transfers, level conversion, using a lower-rarity donor or keeping a temporary combatant | Body count, absorbed levels, donor grade and symbol, time to each legal promotion and awakening |
| Stack a team effect | One source, duplicate sources, stronger and weaker applications in both orders, loss and return of the owner | Effect on the target, uptime, stacking, replacement, and change in the cost of the team |
| Specialize the team for late waves | Boss, Judgement and ordinary waves before and after a scaling threshold | Conditional win, base HP, breaches, duration, overtime, deaths, surviving units and assigned hosts |

No one scalar resolves all of these comparisons. For example, two successful payouts can require different setup costs and different numbers of choices. Preserve each metric and eliminate a candidate only within a scenario where it is no better on any of the relevant measures. Carry both candidates forward when the tradeoff depends on a later decision.

## Evidence and decision rules

* Use table values to nominate rules. Treat a callback reference as a location for a test. Treat controlled changes at a documented boundary as evidence for that boundary. Leave unobserved branches explicit.
* Prefer enumeration for a finite hand or grid. For a sampled action include the denominator, setup failures, conditions and interval. For matched combat show the same inputs and actual spawn signatures. A repeated seed can still yield another outcome.
* Select candidates on one set of inputs, then retest the chosen comparisons on a fresh launch. Vary the target symbol, machine, unlocks, starting funds and wave. Never turn a favorable conditional rate into a whole-run forecast.
* For a continuous path, start at W1 with an empty roster. Carry every payment and receipt across waves and reconcile the roster after each spin and transfer. The two exceptional controls exercise the first door, choice at full capacity and terminal defeat with explicit interventions. Separate these controls from ordinary starts.
* Follow one intended draw per wave. Divide guaranteed pairs by all scheduled positions and again by positions with the full preparation. Record the earlier draw cost and any missing reserve. For a paired grant, require two sets of donors before attributing a second completed combatant to that spin.
* Compare a fifth imprint against four on the same Prism with the same absorb-level history. Then test survival on acquired teams. Keep the cost of absorbing another Prism visible in the donor table.
* Keep simulation evidence separate from live callback checks. No player save, score submission or account operation is required for this work.

## How to interpret the current studies

| Study | Starting conditions | Primary use | Limitation |
|---|---|---|---|
| Funded W41 | Eight granted cores, 500 Gold, matching donor, explicit Torn Note counter | Compare target payouts and remaining cash | Excludes the route to W41 and cost of alignment |
| Continuous W1 | Synthetic full research, fixed map, shared seed labels, no supplied roster | Compare acquisition, use of a reserve, budget, promotions and survival | Short horizon and small sample per policy |
| Prism lifetime | Reconciled roster and callback history | Separate supply, allocation, replacement and actual deployment | A different choice can change the future stream |
| Rarity | Supplied rank-three owner, level-matched transfers and the first offered awakening | Compare the marginal fifth slot and the cost in donor bodies | Different classes across grades and no teammates |
| Combat and interactions | Fixed actor, trigger, enemy and time window | Explain a particular effect and identify exceptions | A missing event is inconclusive outside that setup |

Longer-term candidates must survive acquisition. Favorable W41 likelihood, damage and uptime alone cannot settle which policy survives the longest. Track the longest observed paths, the number that reached each threshold and the number still alive at the horizon. Before selecting a policy for further work, retest its exact choices against newly specified inputs and inspect the first divergence. Report a change in timing, sampled state or action availability before attributing the result to a core.

## Refresh checklist

1. Preserve the previous accepted pair. Run the pinned capture in a new workspace or with an explicit predecessor. Keep the new raw streams even if a category or test fails.
2. Inspect parser warnings, missing identifiers, changed thresholds, changed callback signatures and failed controls. For new IDs extend the catalog and add representative valid and invalid inputs. For missing methods revisit the smallest affected adapter.
3. Run the tests, offline replay, SQLite integrity checks and independent-launch comparison. Check sample changes against the recorded setup. When the build or instrumentation changes, describe it before reporting a gameplay change.
4. Publish the matched inputs, normalized files, guide and database together. Keep diagnostics from interrupted and rejected captures separate. Git records the source and accepted evidence locally.
