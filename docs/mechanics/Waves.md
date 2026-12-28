# Endless waves, doors and defeat

[Stage 1 mechanics](README.md) · Build 27477013

These measurements cover W1–1,000, with a declared seed of 42 for the common field setup. Beyond W30 every block of ten uses source waves 21–24 and 26–29 once each in the eight ordinary positions. The Judgement source is 25. Boss sources cycle through 10, 20, 30 and gatekeepers use source 30. Changing the doors or the active hosts changes the scale. Do not assume that the sampled enemy list and a separate preview call selected the same formation.

| Event | Measured boundary |
|---|---|
| Threat class | A wave ending in 5 is Judgement. A multiple of ten is a boss wave. The next Judgement and next multiple of five are strictly later. |
| Doors | First at W40, then every ten. A selection opens the next depth. W40 has depth 0 and W41 depth 1. |
| Depth d ≥ 1 | Waves 31+10d through 40+10d. Gold query 900+300d, essence 6+2d and pick count 1, then 2 starting at depth 5. |
| Elite count | Increases at 41, 61, 91 and 131. |
| Kinds per elite | Starts at 1 and increases at 81, 121 and 161. |
| Gatekeepers | W100 and every 50 thereafter. |
| Boss step | Increases at 100, 130, 160, 190, 220, 250 and 300. |

`sudden_death` sums **unscaled** enemy HP, damage divided by attack period, and preview power. The skill factor is 1.4 for bosses, 1.2 for Judgement and 1 otherwise. Use the scaled attributes for a battle estimate. The wave and depth queries have different input units.

For positive integer wave w, `n=max(w-30,0)` and `ease=1-0.005×min(10,n)`. The wave weight is 1 on W30 and otherwise `1+0.035×clamp(w-20,0,20)`. Starting from distinct host modifiers, the tested queries give

```text
enemy HP factor     = weight × 1.036^n × ease × (1 + sum(host HP))
enemy attack factor = weight × 1.018^n × ease × (1 + sum(host attack))
poison scale        = 1.036^(-max(w-150,0))
```

The strength query also includes attack speed. Boss weight, enemy base definitions, elites and in-battle effects remain separate inputs. `rules.wave` and `rules.depth` implement the measured functions.

## Door selection and confirmation

[Door cases](../../lua/capture/Lab/90_doors.lua) test the 97 doors after W40 through W1000. W40 means depth 1. Each offer contains three alternatives. At depth d a Gold reward adds `900 + 300d` and Essence adds `6 + 2d`. The Core reward gives one hand through d=4 and two from d=5. Every accepted hand or Skip increments selection order once. A bonus that interrupted a positive countdown returns to the outstanding wait. At zero, the ordinary hand is also pending. The fixture that started with four prior choices and zero wait at W80 requested hands five, six and seven, then reset to 20. The hands use fixed card payloads to isolate scheduling from the deal odds.

* The empty quest panel allowed Gold, Core and Essence on all 12,416 depth and seed pairs. With live A and B quests the same pairs included 3,107 offers without a Core door. All paired body and gear sequences matched. These inputs use seeds 1–128 with no prior decisions. This frequency describes the fixed grid. A particular run can depart from it.
* The 1,261 panel cases use a fixed seed of 42. The C19, B02, A02 quest assignments are explicit inputs. Status letters in `door_fate.panel` mean unfinished (n), completed (y), failed (f), purchased (b), occupied (o) or absent (-). Eligible slots are 3 then 2. Unfinished C alone did not enable Fate. Fate set the selected target progress to its goal. It completed both eligible quests when available from d=5. The stone still has to be used. At W40 on this seed, adding both eligible cards replaced Gold/Core/Essence with Core/Essence/Fate.
* The score query returned `100 × wave + pct`. A private medal function reads a supplied stage-one result. Bronze begins at W50, Silver at W70, Gold at W90 and Abyss at W110. The query does not establish remote scoring, tie breaks or acceptance of a score.

## Entry, progress and defeat

1. `wave_entry` records spawn calls before decoration. In the enlarged arena with default timing, selected Judgement samples entered at tick 340 and other sampled entries at tick 1. These are reference controls for that fixture. The progress ledger uses registered spawns, caps at 99 before completion and resets on a fresh wave. The gold collection query returned a nonnegative floored amount once.
2. In active Endless battles after W30 and strictly beyond 60 in-game seconds, the overtime multiplier is `min(1e9, 1.06^(time-60))` and healing is halved. `overtime_hits` separates a pre-ramp damage meter from rounded HP changes. Overtime is inactive in the tested spin and pause states.
3. The starting base HP query was 5 plus the supplied upgrade bonus. Novice Shield protected one breach on W1–4 in the enabled fixture. Comeback Lever produced a one-use pending flag on actual base HP loss. See the generator and fixed-cell controls in section 1 for the next draw. The formation and rarity trials also retain the first tick with depleted HP and the actual callback outcome. Several enemies can breach in that interval and leave final base HP below zero.
4. In the empty-roster tests a multiple of five led to zero base HP after 158 updates. Other tested breaches cost one HP each after shield accounting. The test stops at the battlefield transition. The current runner substitutes a no-op for the Endless defeat recorder before entering battle.
