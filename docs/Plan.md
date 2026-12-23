# Stage 1 status and maintenance

Two private Stage 1 Endless expeditions through W1000 are [verified](../output/stage1-27477013/expeditions/Results.md). Hammer 947 stopped at W1000 and Endurance 6101 won through W1400. Both kept 7 base HP without using the shield. The tested starts use synthetic full research. Fresh draws and the visible user experience require their own evidence.

## Verified milestones

| Step | Evidence | Limits and maintenance |
|---|---|---|
| 1. Baseline | Hammer 947 reached W1000 at 7 HP. Its wave records and decisions replay offline. | Preserve this baseline across collector changes. |
| 2. Early survival | All ten held-out VanguardPivot starts won through W151 without a base hit. Nine had four followers and at least four dual archers. | Label 5203 reached three of each. Endurance targets Overlord 3 sooner in this case. |
| 3. Decisions and distance | Endurance 6101 won W1–1400 with HP7. The sealed capture passed 1,514,828 checks and replay of 30,785 intakes. The [late supply rule](Menus.md#after-recruitment) covers 1,023 spare cases on the reference formation. | The operator stopped during W1401. The later rule has separate offline coverage. |
| 4. Practice | The callback-based Nudge session won W1–151 at 7 HP with 3,908 confirmed actions. | It cannot verify pointer input or manual speed changes. |
| 5. Organization | The package separates pure decisions, game adapters, reports and tests. Launchers and tools now run from a single checkout. | [Full export validation](Catalog.md#working-with-a-full-mechanics-capture) runs separately after a new collection. |
| 6. Visible play | The earlier [watch driver](Watch.md) won W1–151 in one visible session at 7 HP with 8,511 confirmed actions, 12 doors, 1,474 placements and no shield use. | This historical test predates the accelerated player. |
| 7. Individual absorption | [42 paired measurements](Absorption.md) on a protected roster compared individual and held actions. Individual conversions took about half a second. | The player uses single transfers. Group actions and new locks were retired. |
| 8. Historical private continuation | Separate processes restored W3 and W6 saves, including a protected unit. A W40 save retained a pending door. The packaged player restored W57 with four followers and won W58–65 at 7 HP. | Report the two segments separately. The last test ended at its configured limit. A game over never launches a second attempt. |
| 9. Accelerated play | The [visible Watch run](Speed.md#continuous-run) cleared W1000 in 1 h 00 min 24 s and W1270 in 1 h 28 min 47 s with 7 HP, no breaches and no shield use. | One isolated launch with the starting upgrades and no saving or submission. W1271 lost all followers and reached the diagnostic limit without an outcome. |
| 10. Role selection | An isolated W1–45 start using a copy of the cleared profile finished with HP 7, Phantom LV365, Seraph LV854, Overlord 4 and four followers. The player accepted 2,223 actions, including 26 promotions and nine awakenings. | This covers early play through the W45 test limit. The [three late fights](Scaling.md#beyond-w1600) used a separate supplied formation. |

## Remaining verification

The isolated Watch run leaves ordinary save writes, external reporting and other random starts untested. Use the [console](Watch.md#console-progress) and the game screen to observe the wave, HP and stop reason. A resume starts a separate segment. Never add wins from different launches to certify a continuous run.

See [visible session history](VisibleRuns.md) for earlier tests and [the player checks](../tests/checks/test_player.py) for offline coverage of native resume and control handoff. Current play leaves saving and end-of-run processing to Slotbound.

## Strategy and priorities

Keep Phantom alongside Seraph when both fit. In [three supplied transfer cases](Evaluation.md) absorption was slower and cost more lives. Use the [155 measured forms](Vanguard.md) to fill temporary roles. Build Seraph's Overlord and supply Earthquake to the archers missing it first. Preserve Blind and stun coverage. Give late damage over time low priority. A full team of Prisms is unnecessary for the proven route.

Late HP grows by 3.6% per wave and enemy attack by 1.8%. The [Prism and awakening study](Scaling.md) found no repeatable percentage hit against a lone late gatekeeper. Even renewed followers face roughly twice the work per attack every 40 waves. The [late combat test](Scaling.md#beyond-w1600) uses a supplied team, one Soul Split holder and recent followers. For a continuous run, check recruitment and survival across ordinary waves as well as boss clears. [Combat](Speed.md) took 99.49% of the baseline run. Check faster damage against the same safety measures. Test equipment availability, purchase cost and door effects before assuming an isolated improvement can be acquired in time. Avoid broad combinations of minor variations.

## Investigation and maintenance

Use the English [field guide](../README.md), [mechanics notes](Mechanics.md), game exports and [SQL queries](../sql/examples.sql). Keep observed IDs and actual outcomes separate from predictions. The following questions and checks apply to each game update.

### Questions in order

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
4. Publish the matched inputs, normalized files, guide and database together. Keep diagnostics from interrupted and rejected captures separate. Commit source and reviewed evidence. Exclude personal run folders.
