# Cores, shops, traits and Stones

[Stage 1 mechanics](README.md) · Build 27477013

## Core choices and rerolls

The second argument of the core deal is the next selection number. [The deal probes](../../lua/capture/Lab/89_offers.lua) vary this independently of wave, call the opening and countdown functions, scan the rarity draw at 1,000 midpoints, then scan the identity draws within a fixed tier. The first selector upgrade shortens only the initial required delay by one. The private countdown reset retained the previous choice count and restored the wait for that order. Confirming Skip in the full decision handler advances the count.

| Selection | Wait | C | U | R | L |
|---|---:|---:|---:|---:|---:|
| 1 | 5 | 80% | 18% | 2% | 0% |
| 2 | 10 | 74% | 21% | 4.5% | 0.5% |
| 3 | 10 | 68% | 24% | 7% | 1% |
| 4 | 15 | 60% | 28% | 10% | 2% |
| 5 | 15 | 52% | 31% | 14% | 3% |
| 6 | 15 | 44% | 33% | 19% | 4% |
| 7 | 20 | 36% | 34% | 24% | 6% |
| 8 | 20 | 30% | 35% | 28% | 7% |
| 9–14 | 25 | 30% | 35% | 28% | 7% |

The first eight waits sum to 110 standard countdown units. A selection is distinct from a spin, a reroll and a wave. This schedule alone says nothing about how many waves are required.

* Before a given draw, remove held and already presented IDs. The default C/U/R/L pools in these fixtures contain 13/13/9/3 for Nudge and 12/14/9/3 for Blast. Merc Contract requires the option. Echo Shell joins the L pool if an eligible core is owned. See `echo_targets`.
* The main comparison assumes all upgrade gates open. For controlled absence of every core with an unlock node, both machines had 12 C and 7 U. At selection eight the resulting first-card weights were 30% C and 70% U. An empty rolled tier fell back to the nearest lower available tier, then the lowest available higher tier. The first-card upgrade keeps the U-or-higher constraint when it can. The 34 combinations in `core_eligibility` include all 16 tier masks per machine plus the no-upgrade fixture. `K.favoriteCandidates` uses discovery separately. With all gates open, the all-seen answer yielded 46 candidates across both machines and the unseen answer yielded zero. Neither 10 nor 32 was a rate-up option.
* At most one L is present per hand. Its subsequent weight goes to R. Radiant First Pick and Lingering Radiance condition the first card on U/R/L for the first one or two selections. On the first selection that gives 90% U and 10% R. The following two cards use the usual thresholds.
* For a tier with n choices and b matching rate-ups, draw a named favorite with probability `0.30 + (1 - 0.30 b)/n` and every other member with `(1 - 0.30 b)/n`. Recompute n and b after removing a card. The upgrade tree permits up to two favorites. With 3 L candidates and one favorite this gives 53.33% conditional on an L draw. The per-hand probability at the eighth selection is `(1 - 0.93³) × (0.30 + 0.70/3)` or 10.43% under those assumptions.
* [Reroll tests](../../lua/capture/Lab/89_reroll_prices.lua) use private functions, inert UI dependencies and a fixed abstract action. The 42 configurations cover 336 attempts. Starting at price 1, each accepted core refresh advances the next price by 1, even for the two free attempts. A pending free item refresh preserves the previous paid price. Insufficient essence leaves the deal and price unchanged. Initial price setup lies outside the scope of this test.
* [Offer probabilities](../../autobound/mechanics/economy/offers.py) use the measured rules and independent uniform draws. A requested group of IDs is split by tier, whether requested and whether boosted. The distribution accounts for removal within the same hand. See `core_offer` and `shop_offer` for empty-pool baselines and `autobound/catalog/query.py offer` for current inventory. Once an item reaches its purchase cap, pass it in `autobound/catalog/query.py shop --held`.
* [Fixed-list calculation](../../autobound/mechanics/economy/assembled.py) starts empty, requires each new pick to be from a target set and values only completion. Sort the available pick identities by the probability of finishing after accepting each. The incremental probability of seeing any of the top j identities when increasing j by one gives the chance that the j-th continuation is best. The alternative for each hand is to spend a redraw token if available. This backward calculation preserves dependence within a hand. It assumes a new independent hand on each redraw. No filler, skip, sale or replacement is permitted in this comparison. The six families in `bundle_odds` each have 28 tested pairs of rate-ups and two baselines. Results change with unlocks and input eligibility.

## Completing a list across later choices

[The multi-window model](../../autobound/mechanics/economy/core_path.py) holds the missing IDs, owned inventory, selection index and shared redraw budget in the decision state. At each draw it compares skipping, a fresh deal at the same index for one token and taking the most valuable missing card offered. For a full inventory it compares the next states after discarding each off-list core. Current ownership determines the hand before a discard. The policy retains all targets and never adds a new off-list card. If it would remove the only enabling core for an offered Echo Shell, that replacement is excluded. This is a conservative policy choice.

* The initial comparison in `core_path` fixes the rate-up pair chosen in the eight-pick calculation. The column by choice 8 must reproduce the stricter model. Each later horizon independently maximizes the probability of having the list by that point. The earliest 14 standard countdowns sum to 260. Counts refer to choices, including confirmed skips. Neither combat nor bonus selections are used to predict a wave number.
* A second comparison starts at choice 9 holding all of `reference` for Nudge or `hotSecond` for Blast and keeps those starting rate-ups. Two redraw tokens are available at the start of this conditional comparison. The cost of reaching this state is excluded. To specify other conditions use `autobound/catalog/query.py bundle 04,07,12,15,19,27,36,39 --held 04 07 12 13 15 19 22 39 --rate-up 13 15 --windows 6`.

## Making room and spending Essence

The [detached choice handler](../../lua/capture/Lab/89_reroll_prices.lua) receives abstract actions. The initial three cards, equipped core detail, panel geometry, wallet and upgrades are supplied fixtures. The installed handlers then update the private state. There are no live mouse events. The experiment separates acceptance of a card from the probability of seeing it.

* The 278 core cases include 80 removals and 80 replacements across the two compatible pools. A new choice at eight held cores was denied. Back deferred the hand. Opening the supplied detail, confirming discard twice and returning to a still-eligible hand kept its three cards. Selecting the first option restored eight and advanced the selection count once. Discard alone advanced it zero times. Skipping advanced it once, even when full. Duplicate offers were refused. Choice nine and later used a 25-spin interval in the tested range.
* A Common, Uncommon, Rare or Legendary discard gave 0, 1, 2 or 3 Essence respectively. See `removal`, `core_transaction` and the individual states in `core_step`. These tests do not establish optimal replacement order or the opportunity cost of losing an active effect.
* The shop has 6 slots plus up to two upgrades. The 1,076 fixtures cover all 42 Stage 1 items, all 91 purchasable levels, exact balances, one short, repeated purchase attempts and 5 representative price schedules at the space limit. Existing stock can be upgraded at capacity. A card can be purchased once per offered slot. Fresh cards cannot take an item above its purchase cap.
* Regular's Discount reduced the next accepted price by 1 Essence, including on an upgrade, and remained available after a refusal. Deletion pays `floor(sum(list prices at levels 1..owned) × rate)` with rates 0.50 and 0.80. For Sturdy Fist, a discounted 1 + 3 + 4 purchase still returned 7 with the upgraded refund. In `item_trade` a positive amount is a charge and a negative amount is a refund.
* In 152 [capacity tests](../../lua/capture/Lab/98_capacity.lua), each Heavyweight trait (32) used a second slot without adding a body. At capacity 8, a roster of seven with one Heavyweight has no open slots. The eligible rank-three quest room was `bodies + max(0, capacity − occupied)`. The two room probes and trait eligibility check agree on the 5 through 8 slot budgets. Injected over-capacity samples test refusal and counting only. Receiving many summons at once is separate from deploying them.
* [Admission](../../lua/capture/Lab/87_cash_entry.lua) covers 200 entries into the real battlefield start with one unit, a controlled 0 or 50 interest cap and 0–3 prior Chalice wins. Tactical Interest credited `min(cap, 10 × floor(gold/100))` before the core callback. Chalice then paid 100 per banked win and reset. For 250 cash and a 300 bank, the balance reached 570 with Tactical Interest. Coin Sack recorded 20 per unused spin as pending. A banked reward becomes spendable after the admission that collects it.

## Economy and eligibility

The constants list `freePerWave=3`. The private initializers gave zero free credits. In the isolated Endless wave-end callback the six spin slots reopen, paid count returns to zero, price resets to 100 with step 50, and a pre-existing free credit count survives unchanged. Zero remaining credits stayed zero. Other events can still supply credits. `spin_economy` covers individual core actions such as saving, resetting, collecting and consuming charges.

The 237 [wave-end cases](../../lua/capture/Lab/86_wave_budget.lua) separate a 400 gold grant from a second award. Add nonnegative floored loot and the following amounts. The tests supply time and ally deaths directly. Round a nonnegative number with `floor(x + 0.5)`.

* A victory pays 100 plus the upgrade bonus, the rounded positive part of `20 - seconds`, and the rounded positive part of `10 × (1 - deaths / 3)`. Essence is 6 on a multiple of ten, 4 on another multiple of five and 1 otherwise.
* Defeat pays 10 plus the enabled comeback refund and 1 essence. A terminal flag removed the refund. Seeing the grant in an artificially invoked terminal callback does not imply another playable wave.
* With no additional credits, 500 gold buys three ordinary spins (100 + 150 + 200) or two after betting X2 on the first (300 + 150). An all-paid set of six costs 1,350 before additional bets. See `autobound/mechanics/economy/budget.py`, `wave_payment` and `next_spin`.
* The W40 to W41 boundary tests use actual roster transfers and 84 donor sequences. The first ordinary symbol absorbed after crossing the boundary supplies three matching cells. Absorbing Joker first preserves the trigger. A donor used on W40 cannot supply the W41 trigger. Nutrient Leaf still halves the base price after Joker. A separate 200 charge applies to X2.
* [Leaf timing](../../lua/capture/Lab/87_leaf_history.lua) includes 24 tests through [battle admission](../../lua/capture/Lab/86_entry.lua) and 48 controls. With a pending paid loss, admission calls the game's failure resolver before W40 battle. After a supplied victory, W41 absorption produced a quote and charge of 50, or 25 with Rewind Clock. The price also matched after a win or free spin. In six controls which bypassed admission, the pending failure was processed late and cleared the new discount at the next start (50 → 100, or 25 → 75). The three Bloodline cells survived either way. Use `admitted=1` in `leaf_charge` for W40 → W41 comparisons. The tests replace battlefield simulation with a supplied result.
* `absorb_receipts` separates Lunchbox (1–5 levels), Golden Egg (1–5 essence) and the gold trait (50–250). These amounts depend on the rolled variant. The trials supply one eligible donor and a recipient.

| Stage 1 wave | C | U | R | L |
|---|---:|---:|---:|---:|
| 1–4 | 85 | 15 | 0 | 0 |
| 5–10 | 70 | 25 | 5 | 0 |
| 11–14 | 62 | 30 | 8 | 0 |
| 15–20 | 52 | 36 | 11 | 1 |
| 21–1,000 | 45 | 40 | 13 | 2 |

These are rarity weights. Unlocks, remaining candidates, inventory and caps still determine actual offers. Only 42 of 63 item definitions pass the Stage 1 filter. The companion catalog retains all 63 for comparison. The database `item` table, the entity index and the combat screens use Stage 1 only. The empty pool sizes are 18 C, 13 U, 7 R and 4 L. The shop can show three Legendary items together. In 192 wave and saturation scans, an exhausted grade fell back to the first remaining grade in C/U/R/L order. All grades capped returned no items. The private reroll callback passed the stored battlefield index, 40 when preparing W41, to the item offer. Use the actual request index near a boundary.

* `item_levels` and `gear_levels` distinguish purchase cap, effective level and synthetic input above cap. Sturdy Fist costs 2, 3 and 4 at levels 1–3. Its basic attack bonuses are 6%, 9%, 12%. The 15% level belongs to boosted gear.
* A battle or training gear bonus uses the matching item category, clamped to purchase cap plus one. Peddler's Pack has its own exception and can supply temporary stock. The 820 pairs of the other 41 items cover both acquisition orders at the opening boundary. The 41 pairs containing Peddler and its six symbol openings are separate samples.
* `trait_rolls`, `trait_opening` and `trait_combat` separate a forced variant from whether a given spawn is offered that trait. An unavailable variant is recorded explicitly. `upgrade_tree` and the 69 upgrade labels include prerequisites and effect descriptions. They do not describe the player's purchases.

## Stock lifetime and Bounty

The shop has two ways to create an offer. [The market panel](../../lua/capture/Lab/98_market.lua) tests 25 stored wave IDs, including 0 and 1,000, with each free-redraw state under both research profiles.

* When the shop display is active and a positive even wave ID `w` has not already been shown, the scheduled transition requests three items at wave `w+1` and stores cycle `w//2`. The transition clears sold positions, sets the initial price and preserves a pending free redraw.
* A manual opening uses the stored wave ID itself. It requests fresh stock when no cards are stored or the previous cycle is outside `{c, c+1}`, where `c=max(0,(w-1)//2)`. Thus repeatedly opening the panel does not imply repeated rolls. The initial redraw price in the two profiles is 2 or 1 Essence.
* In connected tests each purchase, upgrade, refresh, price, available inventory slot and sold position is reconciled with the next panel state. A list of affordable items alone would miss the effect of carrying a page forward.

Trait 31 Bounty has a payment owner separate from the kill meter. [The attribution controls](../../lua/capture/Lab/69_bounty.lua) vary the lethal hit, an earlier decision, stored damage, direct and item hits, structures, summoned units and the presence of a registered wave enemy. An ordinary credited kill can award 5 to 9 Gold. A duplicate death notification pays no further Gold. An item effect can credit the damage or kill to an actor and still yield no Bounty. Some summons and clones route credit to the master. The tests record an undecided owner separately from an explicitly ineligible owner. The `bounty_hits` inputs are artificial contacts. The connected sequences also check each observed Gold receipt against the deployed trait.

## Trait rolls and promotion hands

[The promotion experiment](../../lua/capture/Lab/89_traits.lua) observes the class handler and the native trait selector separately. `trait_pools` contains 155 forms under each of two research profiles. It records the active skill, attack skill, basic attack, ranged basic attack, bounty and healing tests before held traits are removed. Spawn used basic attack and bounty with no active, attack skill or ranged flag in all tested families. Check the actual class at promotion. For example, Skill Acceleration (22) was unavailable throughout the Seraph and Phantom routes. The last form alone does not establish eligibility at the earlier promotion.

| Event | Common | Rare | Legend | Cards |
|---|---:|---:|---:|---|
| Spawn | 70 | 25 | 5 | One |
| Rank 2 | 60 | 38 | 2 | One for each of two classes |
| Rank 3 | 40 | 50 | 10 | One for the final class, three with Growth Branch |

1. Filter by source, research, grade, class and roster conditions. Heavyweight (32) needs room for an extra slot. Forty cases cover one to ten bodies with capacity five through eight. The declared conflict with 14 tests the held set. Putting the conflicting ID in an exclusion list alone does not establish ownership. These conflict controls explicitly allow the otherwise unavailable 14.
2. Pick a rarity using the applicable row. Remove empty tiers and renormalize. Draw uniformly among remaining IDs in the tier. The 21 rank and tier masks use 10,000 evenly spaced inputs each and 120 positions per nonempty tier. For 22 traits there are five variants with chances 40%, 25%, 18%, 12% and 5% in listed order. Nine others are single values. Trait 14 (Concentration) failed every direct roll with research on.
3. At rank 2 both offers exclude the spawn trait. The second class also excludes the first class's offer. When rank 3 is reached, exclude the two owned IDs and any earlier offers in this final hand. The rejected class's trait can return. Pick just one final card. In 496 paths, including both branches, both profiles and every final position, the three acquired IDs were always distinct.
4. The donor cases set a donor's level to reach the next threshold in one absorption. The other cases use a forced rank target of three on spawn, including grades outside Galaxy's normal pack. Neither case charges for acquiring the starting body or donors. `trait_trials` separately calls the selectors in 14 groups of 8,000 fixed-route draws. Some groups reuse seeds. Compare individual marginals and avoid pooling them.

[The calculator](../../autobound/mechanics/roster/traits.py) conditions on a supplied grade, a class branch fixed before the draws and reaching both promotions. It sums over the ordered spawn and class outcomes, then conditions on the remaining counts in each rarity. With room and full research, Grail Knight can take 22 with probability 16.1698%, or its −16% variant with probability 0.8085%. Excluding 32 for lack of room raises the first chance to 17.6830%. The chance to take **both** 22 and 32 with room is 0.9159%. For a joint target use `autobound/catalog/query.py traits W10/22,32` and read `target.can_finish`. Multiplying marginal chances ignores hand exclusions and shared choices. `--highest` selects the last listed variant, which may be a negative percentage. The `base` profile describes the conditional trait pool even when the specified grade itself needs research.

## Stones and quests

The 15 stones span four grades. The exported pool costs include C 60, B 120 and A 225. Preserve the separate Special field and the structured effect, even when the English description is blank. The catalog alone does not specify the full activation sequence.

* `stone_locks` tracks purchase, pending overlay, armed state, spinning, result and clearing. The result-only lock left core IDs 04, 07, 10, 12, 26 and 32 available. During the active tested phase none of the listed core actions were unlocked. The broad suppression flag remained false.
* Each stone was tested over 100 spins. Twin Stone forced two lines, Constellation three and the others one. Omen offered three candidates, Mastery requested rank 2 and Galaxy requested rank 3. The reward and selection handoffs have separate checks.
* `quest_matrix` exercises 68 quests on both machines with positive controls and one-field changes. `quest_windows` records inclusive windows through W1000 under the specified empty-roster context. A well-formed window does not guarantee a card on a random deal. `quest_room` holds separate roster-limit tests.
* `quest_events`, `quest_roster`, `quest_battles`, `quest_boards` and `quest_deals` preserve different paths. A deadline can use the assignment wave plus its inclusive window or the end of a cycle. Gate quests may have no ordinary deadline. For C19 the installed quest context reads the balance after the spin charge and bet. In 112 cases a successful win with at most 200 gold completed it. A balance of 201, a loss or a refused start failed. See `low_balance_quest`.

## Stand and payment

[The stone experiments](../../lua/capture/Lab/89_stones.lua) give each test a private purchase, upgrade state and mock Originite wallet. The two types of currency never share a counter. With the system and first shop upgrade, the three visible slots were 01, 08 and 14 in every one of 256 rolls. The second upgrade added a fourth position. When no other eligible ID existed that position contained `false`. With all research, slots 1–3 drew one C (01 or 02), one B (08 or 09) and one A (14, 15 or 17). The fourth drew a distinct ID from those seven. The hidden menu returned a card when called directly with no slots. Treat its displayed count as zero.

The six reservation controls per stone include deliberate requests for cards that were never displayed. The receiver accepted all twelve C/B/A definitions given the exact price. It refused an account balance one short. The three S definitions have a nominal cost of zero and never filled a purchased slot. An unused purchase carried into a second initial deal without a second charge. Refreshing the same initialization was idempotent. No actual Originite wallet is passed to these functions.

## Quest combinations and history

A fresh three-slot deal uses C, B and either A or S. On the tested fully unlocked Endless board the third grade follows an integer draw of 1 or 2, with 1 selecting S. The next random bounds run from 1 up to the number of compatible triples. Supplying a particular winning reservoir index selected the predicted triple in each positional control. The stone IDs follow in separate grade pools of size 4, 4 and 4 or 3. Counts apply within a grade branch. Do not weight the A and S branches by their different triple counts.

* The 4,624 ordered quest pairs give 68 self-conflicts and 124 distinct unordered conflicts. At most one of A07, B06, B07, C07 and C08 is permitted. At W41 there are 6,217 compatible C/B/A triples and 2,711 C/B/S triples on the empty roster. The ordered first selections, counts and random bounds match the offline model in both branches on both machines over W1–1000. The extra position checks use W1, 41, 121 and 1000.
* In 840 history cases, retained quests constrain replacements. An exhausted grade clears its own seen set. If the remaining unseen choices conflict, the requested grades are reopened. The model predicts the final reservoir size, first or last selected hand and updated seen set. It does not predict the state of the random generator after retries. The controlled retained quests can predate their current availability window.
* Use `autobound/catalog/query.py panel 41/S --fixed C01 B02 --held S04` for a conditioned question. `--fixed` keeps two assignments, `--held` filters the resulting triples and `--seen S04` declares previous exposure. S04 appears in 356 of 2,711 fresh S triples, in one of five with those two retained quests and in zero of four with those quests and S04 already seen. `--details` enumerates the triples.
* `card_cycle` calls the logical region handler with a supplied card layout. One successful reroll disabled all three slots. Eligibility alone did not authorize a redraw with the panel closed. Victory on a multiple of ten reset the shared allowance and replaced spent or failed cards once. Completed, unused cards stayed ready. A reward completed on W40 and redeemed after that victory refilled immediately at W41. A W41 reward used at W42 still occupied the spent slot. Purchased cards refilled at use in both cases. These are synthetic assignment states and boundary calls. Completion conditions for the quests themselves have independent tests.

## Redemption and roster delivery

The 128 cases include 45 refusals (unfinished, failed or used) and 83 successful activations. Every card worked with no gold and zero ordinary spins. With 60 Hz updates the first active observation was tick 31. A temporary credit appeared during fade-in and was consumed on starting the stone. After delivery, ordinary spin counters, free credits, gold and price matched the pre-activation state. The follow-up control consumed a normal slot and, when applicable, 100 gold, 150 gold after a prior paid miss or one pre-existing credit. Depleted controls refused the normal spin. The Fate cases use the door selection and reward functions on one eligible B, A or S quest.

Omen added no actor until its deferred choice. Each of its three selection positions is covered. Twin and Constellation delivered two and three actors. Special converted 1,500 of 10,000 evenly spaced grade inputs to a Joker, confirmed in the separate line test. Mastery and Galaxy went through real class selection to ranks 2 and 3. For Galaxy, the absorb levels are the respective rank thresholds (Advanced 14, Rare 18, Legendary 20, Prism 28). The recorded random actor grades and traits are examples. A single redemption test does not estimate the probabilities.
