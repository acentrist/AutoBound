# Stage 1 Endless · mechanics and verification plan

**Reference build 27477013 · game 1.0.5**  
All game-specific evidence below comes from the installed game. Use the [English index](output/build-27477013-a7026c71322c/index_en.json) for names. For raw values, use the indicated keys under [the snapshot](output/build-27477013-a7026c71322c/manifest.json).

The current evidence covers data definitions and selected startup queries. The next milestone is to verify combat and decision rules under controlled conditions. Strategy optimization remains pending until those tests pass.

## What the data establishes

### One character across six systems

| Step | Lookup | Observed result |
|---|---|---|
| Character | `characters.CrownRevenant` | Titan. HP 650, ATK 124, attack speed 0.8, distance 60. |
| Faction | `factions.abyss` | Grudge has thresholds 2, 3, 4 with values 20%, 30%, 40%. Its English text specifies a five-second effect after an enemy attacks an Abyss unit. |
| Skill | `skills.titans_gaze` | Titan's Gaze has cooldown 7, duration 3 and a two-target limit. |
| Runtime parameters | `skills.titans_gaze.runtime` | Damage multiplier 1.4, range 190, release frame 7, cut 0.35, bossCut 0.10. A single number from the tooltip would lose the boss distinction. |
| Awakening | `awakening_owners.D07` | Rank 3, symbol D, legendary, 12 candidate IDs. Resolve the IDs in `awakenings.json`. |
| Signature | `signature_queries.D.legendary` | The module returned `shadow_clone`. This is a lookup result. An individual unit's acquired or replaced imprints require runtime state. |

The field `bossCut` establishes an available parameter. A controlled hit test must still determine which targets use it and where it enters the damage calculation.

### Economy, recruitment and upgrades

* The base symbol weights are W, A and S at 0.20 each, M and H at 0.15 each, D at 0.10. Base rarity weights are 0.80, 0.15, 0.045, 0.004, 0.001 for Normal through Prism. The `hiddenLuck` table includes distinct streak, round and Endless parameters. The base weights alone cannot predict an actual spin.
* The exported rank thresholds for Normal are 5 and 12. Advanced uses 6 and 14, Rare and Special use 8 and 18, Legendary uses 10 and 20, and Prism uses 16 and 28. These are defaults in `constants.evolution.rankThresholds`. Track exceptions separately.
* General absorption growth has bands ending at 30 and infinity with ratios 1 and 0.5. Attack speed has three bands ending at 30, 200 and infinity with ratios 1, 0.5 and 0.1. Verify the boundary step, rounding and interaction with rank multipliers.
* Sturdy Fist, item 01, has prices 2, 3, 4 and basic attack bonuses 6%, 9%, 12%. Its separate gear field holds 15%. Four text levels do not establish four shop purchases.
* Milestone, stone 08, has probabilities of 0%, 78%, 19%, 2.5%, 0.5% in ascending rarity order. Special Stone, ID 10, stores another 15% in a separate `special` field. Ten stone descriptions are empty. Preserve their structured parameters.
* Of 48 core records, eight explicitly specify Nudge and eight specify Blast. The other 32 have no machine field. Eight more English labels lack a matching core ID in the active list. A label-only entry cannot establish availability.

### Wave queries

The collector called five single-argument Endless queries and the shop weight function for integer inputs 1 through 1,000. These are title-screen observations. They do not establish the order of combat events or the contents of a particular battle.

| Inputs | Returned values |
|---|---|
| First door and depth | `isDoorWave(40)` is true. `depthOf(40)` is 0, and `depthOf(41)` is 1. |
| Elite count | 0 through 40, 1 from 41, 2 from 61, 3 from 91, 4 from 131. |
| Gatekeeper | First true input at 100, then every 50 through 1,000. |
| Boss step | Increments at 100, 130, 160, 190, 220, 250 and 300. |
| Input 1,000 | Door and gatekeeper both true, depth 96, elite count 4, boss step 7. |

| Wave inputs | C | U | R | L |
|---|---:|---:|---:|---:|
| 1–4 | 85 | 15 | 0 | 0 |
| 5–10 | 70 | 25 | 5 | 0 |
| 11–14 | 62 | 30 | 8 | 0 |
| 15–20 | 52 | 36 | 11 | 1 |
| 21–1,000 | 45 | 40 | 13 | 2 |

These are the four values returned by `weightsForWave`. Selection within a rarity, locks, stage eligibility, upgrades and already owned items can change the final offer.

## What remains unknown

* **Roster coverage.** There are 148 keys in the subclass stat table. 124 link to skill definitions. The remaining skill, `two_faced_card`, identifies Jester as its owner. Base forms, summoned units and promotion branches require an independent enumeration. A missing link never means zero damage or no ability.
* **Acquisition.** The 31 distinct signature query results omit Fortify and Amplify (Skill). Their availability by other means remains open. Two awakening owners use symbol `J`, while the special signature lookup used `Joker`. The export leaves those two joins unresolved.
* **Definitions versus execution.** Callback names tell us where to investigate. They do not reveal stacking order, target filters, immunity, cooldown clocks, ties, caps, shared damage or recursion. Neither a stat table nor a tooltip establishes the full damage formula.
* **Stage 1 scope.** The item filter was explicitly called for Stage 1. Shared catalogs and wave functions were loaded at startup. No Stage 1 map, live enemy formation, run-specific unlock set, score calculation or leaderboard result was reproduced.

## Ordered investigation

Each step should produce a repeatable case with a build ID, input state, event, observed changes, unresolved alternatives and a regression check. A new build reopens only the affected checks plus a small set of cross-system tests.

| Priority | Investigation | Acceptance criterion |
|---|---|---|
| 1 | Roster and choices | Resolve base units, rank and promotion edges, class restrictions, traits, unlocks, caps and alternate IDs. Account explicitly for every missing owner. |
| 2 | Slots and economy | Cover losing spins, multi-line wins, Joker-only lines, jackpots, Nudge follow-ups, Blast cascades, extra summons and resource costs. Reconcile each payout and purchase with before-and-after values. |
| 3 | Persistent effects | Record trigger, source, recipients, conditions, stack policy, cooldown basis, rounding and reset boundary for each item, core, trait, imprint, faction and awakening. Examine acquisition order and replacement independently. |
| 4 | Battle resolution | Test hit, mitigation, shield, lethal damage, revival, death, summon ownership and kill-credit order. Compare normal and boss targets, single-hit and area attacks, different battle speeds and repeated triggers. |
| 5 | Stage 1 Endless | Separate host choices from wave entry. Verify waves immediately before and after each observed breakpoint. Check spawn geometry, boss and judgment conditions, base damage, recovery and termination. |
| 6 | Interactions | For each pair, compare neither effect, each effect alone and both, with matched inputs and varied acquisition order. For triples, prioritize shared triggers, shared state and pairs with unexplained effects. Keep wins, losses and timeouts distinct. |

For a measured quantity Y, the additive interaction is `Y(AB) − Y(A) − Y(B) + Y(neither)`. Use the same encounter class and time horizon in each term. Preserve separate outcomes for survival, base HP, available resources and clear time. A nonzero difference is a question to investigate. It is insufficient to rank builds on its own.

The current deliverable stops at data acquisition, normalization, consistency checks and this plan. No player inputs, public score submissions or gameplay automation are part of the collector.
