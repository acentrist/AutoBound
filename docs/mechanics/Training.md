# Promotion, absorption and awakening

[Stage 1 mechanics](README.md) · Build 27477013

There are six ordinary symbols × five grades plus one Joker/Special family. Each family has a starting form, two rank 2 choices and a rank 3 continuation for each choice. The resulting 155 forms include all 148 subclass stat keys, six base classes and Jester. The 125 skill definitions all have at least one form link. Both promoted Joker branches also expose `two_faced_card`. Their extra links make the relation count larger than the skill count.

| Grade | Imprint slots | Rank 2 | Rank 3 | Conversion bonus |
|---|---:|---:|---:|---:|
| Normal | 1 | 5 | 12 | 1 |
| Advanced | 2 | 6 | 14 | 2 |
| Rare | 3 | 8 | 18 | 3 |
| Legendary | 4 | 10 | 20 | 5 |
| Prism | 5 | 16 | 28 | 8 |
| Special | 3 | 8 | 18 | 3 |

The displayed thresholds are absorption levels. `promotion_gate` tests each branch before, at and after the threshold, plus a high-level input. Some fixtures explicitly supply the destination rank. In particular, an ordinary Joker spawn clamps rank to 1. Setting an explicit promoted Joker in the test roster is a construction step.

## One donor at a time

* The dropped unit is the donor. A signature lookup describes the imprint it offers. A recipient starts with its own inventory of acquired imprints. Those are different fields.
* `imprint_paths` contains 31 six-transfer paths. A new entry occupies one slot. Matching transfers increase its level through 5. The next copy encounters the maximum. The two missing direct donor signatures are Fortify and Amplify. No alternative acquisition path is assumed.
* Preview level gain includes the grade of each held imprint. The measured conversion bonus is separate from the preview's `totalAbsorbLvGain`. Cross-check `absorb_inputs`, `imprint_choices` and `absorb_conversion` for insertion, replacement, cancellation and conversion.
* A full recipient can still receive a matching upgrade. The bulk operation requires full slots and skips locked victims. The 1,248 test orders put Normal, Advanced, Special, Rare, Legendary, Prism in that order, then lower rank, then the selection flag, then squared distance from the recipient, then roster index. Special and Rare share a conversion value but differ in this priority. Selection did not protect a valuable donor. Explicit locking did.
* In the hold-clock fixture the first delay is 0.45 s. After an accepted victim the next delay starts at 0.5 s and scales by 0.92 down to 0.28 s. The model carries fractional time across updates. See `mass_sequence` for the observed chain including an unprotected Prism.

## What survives a transfer

The level preview and the net increase have different inputs. [The inheritance fixtures](../../lua/capture/Lab/56_inheritance.lua) use 155 single-signature chains, 20 mixed chains and 108 controls crossing a stored rarity with a potentially different signature. The last group isolates a field and can include combinations unavailable in play.

```text
inherited = sum(imprint.level + held_extra[imprint.rarity] for imprint in donor.imprints)
preview   = 1 + floor(donor.absorbLV / 3) + inherited + Lunchbox
net       = preview + conversion_if_taken
```

| Rarity | Extra for each held imprint | Conversion of the offered signature |
|---|---:|---:|
| Normal | 0 | 1 |
| Advanced | 1 | 2 |
| Rare | 2 | 3 |
| Special | 2 | 3 |
| Legendary | 3 | 5 |
| Prism | 4 | 8 |

For example, a level-10 donor carrying a level-1 Normal imprint and a level-5 Prism imprint contributes `1 + 3 + 1 + 9 = 14` before Lunchbox and conversion. A +2 Lunchbox and conversion of a Prism signature make 24. The two held imprints supply **levels**. Only the donor's own signature can raise an imprint on the recipient. A new signature can be inserted, replaced or converted according to available space. Matching at level 5 gives the conversion automatically. A replacement can discard several previously invested levels.

Golden Egg (13) and Growth Acceleration (18) on a donor add their displayed Essence and Gold on intake. Lunchbox (12) increases the preview. Cross-check the `victim`, `before`, `after`, `gain`, `gold`, `fromDonorLevel` and `fromDonorImprints` fields in `road`. The `journey_transfer` table distinguishes the preview action, explicit request, realized conversion and total level increase. Use `autobound/catalog/query.py carry majesty`, `autobound/catalog/query.py carry sets` or `autobound/catalog/query.py carry swaps` to check the input cases.

## Growth and rounding

For absorption level L, let `n=L-1`. Use nonnegative inputs.

```text
g = min(n,29) + 0.5 × max(n-29,0)
s = min(n,29) + 0.5 × min(max(n-29,0),170) + 0.1 × max(n-199,0)
HP factor  = 1 + 0.015 × g
ATK factor = 1 + 0.010 × g
ASPD factor = 1 + 0.005 × s
```

An accepted transfer multiplies the current stat by the **ratio** of new to old factors. HP rounds to nearest integer at each step. A W09 starting at 520 HP, already promoted, reached 720 after 25 single-level transfers. A single jump to the same level gives 715. Both have the same level. Keep order and transfer sizes when forecasting HP.

All 12 Prism endpoints accepted five different level-5 imprints in the 25-base-donor test. The result was absorption level 26, two short of a natural rank 3 promotion and four short of a first awakening. Five filled slots are therefore a useful capacity milestone. They do not by themselves determine which unit wins a fight.

The power query uses `r = rate/(1+0.08×rate)`, where rate is attacks per second. For the nonnegative domain in `power` the score is `100 × (HP/70)^0.6 × (ATK/9)^0.7 × (r/1.5)^1.1`. The separate simple power query returns `sqrt(HP × ATK × r)`. The score omits many contextual effects.

## Continuous promotion path

[Rank 1 to battle](../../lua/capture/Lab/88_prism_routes.lua) keeps the recipient through each absorption, the installed private promotion handler, three awakening choices and battle admission. The first 25 Normal donors arrive five each in A, W, S, M, D order. The base supplies only the chosen class, without an extra promotion trait. Each later awakening takes the first card of a bounded test hand. All 12 endpoints passed the same milestone tests. Counts below include the first 25 and exclude the recipient.

| After the first 25 | Rank 2 | Rank 3 | First awakening | Second | Third | Final level |
|---|---:|---:|---:|---:|---:|---:|
| Repeat a maxed A or convert Normal H | 15 | 26 | 27 | 42 | 62 | 100 |
| Convert Advanced H | 15 | 26 | 27 | 37 | 50 | 101 |
| Convert Rare H or Joker Special | 15 | 26 | 26 | 34 | 44 | 102 |
| Convert Legendary H | 15 | 26 | 26 | 31 | 38 | 104 |
| Convert Prism H | 15 | 26 | 26 | 29 | 34 | 107 |

Repeating a maxed signature with no explicit action and requesting conversion produced equal results. The preview's base gain excludes the subsequent conversion bonus. Converting Rare at level 26 raises the unit to 30 in one transfer. The class choice comes first, then the awakening. Converting nine Prisms saves 28 bodies compared with the default path, at a high cost in rare units. The three Lunchbox controls force the same trait on **every** donor, including the initial 25. With +3 each, 25 transfers reach 101. These deliberately favorable inputs measure sensitivity to access. See `prism_progress`, `prism_intake` and `prism_decision`.

## Awakening

`awakening_trials` and `awakening_gate` show choices at levels 30, 60 and 100. In the tested state a pending choice blocked battle entry. `awakening_parameters` covers 699 owner and first-candidate pairs across 62 owners and 177 distinct candidates. Each first choice was followed to stages 2 and 3 with deterministic additional choices. The first ability's level tracked the stage. This yields 2,097 parameter rows.

[Offer path enumeration](../../lua/capture/Lab/94_awakening_paths.lua) separately tested selection of 68,838 legal ordered triples or 11,473 sets, counted per owner. A path certifies that at least one sequence of offers can lead to it. The first hand has three unseen candidates. Each later hand has two new candidates and one earlier pass. Reopening the same hand retained it. The exact model in [awakening.py](../../autobound/mechanics/roster/awakening.py) prioritizes a set of desired abilities whenever offered, using equiprobable draw indices, equal values and no rerolls. With 12 candidates it gives a 57.58% chance to finish with at least two of three named choices and 8.33% to finish with all three. A hand's availability does not determine its combat value.

The [method index](../../lua/capture/Lab/94_identifiers.lua) records signatures and exact references to known gameplay names. A literal can match more than one namespace. The extra `awakening_ranges` trials test each pair with ranged enemies, close enemies and an escort. The `awakening_lookups` view counts owner lookups in both sets of fights and the focused effect tests. A method reference, a lookup and a measured change to an outcome represent three different levels of evidence.

[Paired tests](../../lua/capture/Lab/69_awakening_ranges.lua) compare 699 stage-one selections to the same setup with the choice removed after the battle starts. This leaves opening effects outside the comparison. The stimuli include damage categories, status duration, movement, casting, adjacent allies, skill state and conditional callbacks. Some tests supply an intermediate state directly. Read `awakening_probe` for query counts and `awakening_metric` for every pair of numbers. One matched input does not identify a trigger probability. A difference on a stochastic or position-dependent effect needs a separate confirmation.

| Candidate | Controlled input | Response with the selection |
|---|---|---|
| A01, A02 | 100 basic damage against the same enemy class | 105 from ground distance 100 and 116 through 45 respectively. The thresholds held on both axes at ±0.01. Use `A.groundPoint` for each actor. Simply subtracting model coordinates gives different cutoffs. |
| A27 | Two snipe kills then one basic start and release | 30 stored and released once, zero left |
| H20 | Flurry loses its first target, another is reachable | One transfer and a 20 request on input 100 |
| H22 | 1,000 stored healing | 150 requested shield in total |
| M15, M18 | Native capacity 3 | Focused Heal changes it to 2 and supplies a 1.3 multiplier for the two-target input. Wide Healing changes it to 4 at 0.8. |
| M19 | Marked a 100 HP summon as killed at x=480. Requested two successors at x=256. | The first appeared at 480 with 8 shield. The next appeared at 256 without shield. |
| M20 | Newly created summon before its first attack | Movement factor 1.15 on the normalized input |
| J11, J12 | Charm fallback or removal | 60% or 50% of actor damage requested respectively |
| J13, J14 | A courier starting at speed 100, one delivery and cooldown effect 2 | Speed 120 or capacity 2 and an extra 0.6 cooldown effect |
| M14 | Native heal of 800 with 600 missing | 40 shared across the two other allies |
| S11, W17 | 100 damage against the 50 defense case | 40% pierce, 70 effective instead of 50 |
| W25 | Native shield break | Additional request of 40% of actor damage |

The requested values above are captured where the effect hands work to a subsequent callback. Resistance, clipping, target availability and actual HP changes may alter the result.

## From setup to a measured response

The [preparation and contact probes](../../lua/capture/Lab/69_contact.lua) clear the selection on the control actor before skill preparation or at the first observed lookup once bound. Both arms use the same accepted roster with a pending choice resolved. The collector verifies stage, level and ownership on the active unit. For Joker actors the fixture supplies the final rank explicitly. Each test begins with seed 781 on the two public draw functions. Updates and private draws can still differ.

`awakening_deltas` covers every legal first pick on each of its owners. The field guide lists one change per candidate and `awakening_change` retains all changed metrics. A missing parameter stays distinct from zero or false. A read counter, seed, actor ID or timestamp alone does not count. The five kinds of evidence are configuration, a post-admission probe, a constructed contact, a native cast (with a second layout for S12) and a targeted execution. Each of the 699 owner and first-choice pairs had a contrast beyond configuration on this build. The observations measure a specific response. They do not verify every part of each description, all three levels, a trigger frequency or the value of a three-choice combination.

* For D06, a 5,000 starting HP fixture reduced an incoming hit at the 500 boundary. An action total of 500 with a current hit of 250 qualified. Supplying 250 as the total with the same current hit missed. Changing the total after that initial classification left the second decision unchanged. W04 and W11 include the exact 40% boundary. S16 reduced a linked 500 hit to 100 on animation frame 3, then let 500 through on the same cast. M27 raised the summoned spirit's max HP from 170 to 1,170. S12 needs a suitable layout to make its extra request.
* The [focused casts](../../lua/capture/Lab/69_native.lua) use 100 ATK, held positions and HP, with enemy attacks suppressed to isolate execution. Skill readiness is supplied. A19 can lower first damage from 140 to 115 while moving the hit cap from 3 to 5. D22 raised first damage from 180 to 220 but reduced the initial target count from 4 to 2 in this formation. W30 had 3 versus 4 simultaneously active swords before consumption. H23 with a fixed 300 stored distributed 100 to each of three allies or 330 to the one with lowest HP fraction.
* M33 charged two spell copies at 0.8 or one at 1.2. M34 started on the first update of 0.1 s from a 7.95 s starting meter where the control required eleven updates. M35 received vacant slots and a 6.95 s meter at update 110. Only its selected arm had started the refill by update 123. These supplied conditions identify readiness gates.
* A20 tests 24 paired layouts at 60 updates per second. For each cast `arrow_rain` retains five arrows, aim and land ticks, initial and final targets, motion and each damage callback. Enemy actions resume after the projectile first updates. The fixed condition restores positions and HP every tick, including during knockback. Under release, nearby enemies move freely. With one nearby enemy held in place and vulnerable to knockback, one arrow connected for 60 or 65. With immunity, five connected for 300 or 325. Releasing the target can change the result. `rain_pair` compares both arms. `rain_arrow` records each arrow. Counting projectiles alone can reverse which awakening looks better.

Named parameter arrays are authoritative for the tested `A.param` calls. The runtime `valuesV10` lookup can pick different arrays from the same unchanged candidate between starts. Compare the named values before interpreting a change. The exporter records that variation separately.
