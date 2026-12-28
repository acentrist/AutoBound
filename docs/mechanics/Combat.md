# Combat and placement

[Stage 1 mechanics](README.md) · Build 27477013

## What the meters measured

The 155 form screens run fixed 1/60 s updates against one target. `conditional_samples` adds 16 skills where ally, death, kill or other conditions need extra care. `hit_traces` records ordered public callbacks and HP changes for six loadouts. With the ordinary W fixture, the basic hit was 9. Equipping level 3 Sturdy Fist changed it to 10. Shield alone and both item orders absorbed a total of 12. Titan's outgoing hits were 124 and 174 and the incoming amounts included 4 and 6.

The imprint screen uses rank 3, level 29 actors and actual level-5 imprint records obtained by repeated transfers. Single and crowd use one and four enemies, respectively, set to 8,000 HP. A kill trigger scene starts enemies at 35/200. A death scene starts the actor at 1 HP. Runs last up to 480 ticks after warmup. For each treatment `imprint_observations` records absolute and control-relative results. Record net HP, maximum HP, team size, kills, healing, shields, time and revival separately from credited damage.

The arena used by `awakening_combat`, `item_combat` and `trait_combat` has a 40-tick warmup and up to 720 measured ticks. The pressure case uses a low-HP actor, a wounded ally, three 18/180 enemies and one 18,000-HP target. The equipment suite includes 24 controls, 439 gear samples and 249 trait samples. They do not all use the same classes or trigger states. A callback query alone cannot establish that an effect was applied. Check `arena.source_path` for inputs and effects.

## Stage 1 placement and timing

[The field adapter](../../lua/capture/Lab/97_geometry.lua) calls the installed layout computation with the virtual screen and slot settings. For this build the virtual size is 640 × 360 at scale 0.8. The battlefield begins at (218, 32) and measures 380 × 260. The tested roster clamp spans x = 234 to 394 and y = 174 to 244. The physical monitor resolution is irrelevant to these measurements. `field_layout` also records the result with other scale, size and configuration inputs.

The connected sequences, single-unit grade comparisons and formation tests use that battlefield, the game's roster clamp and the selected startup settings from the title. Fixed line formations start at (351, 176) with 33-unit vertical spacing and 48-unit horizontal spacing between columns. The protect layout places the first actor at (386, 209). Other interaction experiments deliberately use an enlarged 1,000 × 400 area for isolated contacts. Distances, arrival times and losses from those fixtures cannot be pooled with outcomes on the Stage 1 field.

## Training manuals and targeting equipment

The [manual experiment](../../lua/capture/Lab/73_manuals.lua) covers 2,146 assignments. The six digits in a query correspond to item IDs 31 through 36, in class order W, A, S, M, H, D. Zero leaves out a manual. Four selects its Gear effect above the three ordinary levels. The panel includes each form with and without Versatile (trait 26), six unpromoted owners, six rank-three Prisms, single manuals, mixed levels, reversed inventory and selected trait combinations. A query can also calculate an unmeasured combination. Check `matched_fixture` and inspect the raw record before citing it as an observation.

* Ordinary wearers receive the effect of their own class manual. Versatile enables all six. Each HP multiplier rounds the new maximum separately, nearest integer, halves up. At the start of battle the initial deficit created by the HP trait is still missing. A second HP manual multiplies the first increase. Reversing the inventory did not reverse the rounding order. Attack and attack speed multiply without those intermediate rounds. The attack period is the reciprocal of speed.
* For `training A09/444444/2632 --details`, the supplied traits are Versatile and Heavyweight. The actor begins at **464/604 HP** with 242.71446528 attack and a period of about 0.478927 s (29 nominal ticks). Heavyweight takes an extra roster slot. This is a controlled Gear assignment. The manuals, trait combination and class have separate acquisition costs.
* [Wooden Watchtower](../../lua/capture/Lab/74_gear.lua) admitted 55 of 155 indexed forms. In this set they had the archer role and range above 100. The seat holds one actor. Range increased by 100 at base or 150 with Gear. The tower absorbed 60% of actor max HP before excess damage passed through. The mounted actor left the ordinary candidate list while another candidate was present. With no alternative it could be targeted. Removal or destruction restored range. The comparison uses the prepared range. M01 started at 140 and reached 150 in the preparation control.
* Branching Bloom returned a positive extra-target ratio for 54 distinct primary skills. The classifiers in [equipment.py](../../autobound/mechanics/combat/equipment.py) reproduce that panel. A delivery test then compared two and seven enemies, two layouts and four item states on six skills. Twin Bolt, Triple Shot, Piercing Bullet and Storm Blade hit the additional target on both seven-enemy layouts. Earth Crush and Arcane Orb needed the close arrangement. The measured extra damage was the base hit scaled by 50%, 80% or 100% and rounded to the nearest integer. See `bloom_ratio` for eligibility and `bloom_delivery` for actual damage.

## Healing, overflow and shield transfer

The [recovery experiments](../../lua/capture/Lab/75_recovery.lua) include 176 Golem stat inputs and 172 ordered healing and damage sequences. Eligibility for each trigger depends on the source. Use `shield_step` for the balances before and after each event.

* Guardian Golem averages up to the three highest eligible HP values and separately up to the three highest attacks. The lists can contain different units. Multiply by 0.90 and 0.40 respectively, round and enforce a minimum of one. Current max HP, original HP and combat exclusions are separate inputs in the preparation and battle tests.
* While the Golem has room, a heal shares 30% of **actual HP restored** with it, or 50% with Gear. Overflowing Chalice uses the unspent amount. It converts 75% or 100% to a shield, limited by an initial budget of 8% max HP and a total cap of 15%. The measured regeneration restores half the initial budget after half a second. The shield lasts five seconds. A qualifying hit locks generation for two battle seconds. In the 60 Hz test the lock still applied at update 126 and cleared at 127.
* For example, give a 180/200 HP ally a heal of 60 while both items are at base level. The ally gains 20 HP, the Golem gains 6 HP and the Chalice shield receives 16, limited by its budget. A full ally can generate a shield without healing the Golem.
* In these tests an enemy hit breaking the Chalice shield could give another actor a four-second Broken Shield equal to 6%, 9%, 12% or 15% of the receiving actor's max HP. The trigger cooldown was three seconds. A second event at 2.999 seconds still saw the original shield pool. Poison, indirect damage and a missing attacker did not pass the transfer test. Breaking the resulting Broken Shield did not continue the chain.

## Healing, cooldown and summon targeting

The [support tests](../../lua/capture/Lab/76_support.lua) capture both selection and delivery. Each of the 42 cast trials starts with one caster and three controlled partners. The separate 42 undead trials vary vacancies and caster attributes.

* Healing Field and Healing Sanctuary choose living partners within radius by current HP fraction. They reevaluate at each pulse. Damaging a different target or moving the previous target out of range between pulses can change recipients. The 60 Hz pulse frames were 21, 96, 171 and 17, 94, 171 respectively. Healing stops at max HP.
* Ferret Courier and Ferret Express prefer longer remaining cooldowns, breaking ties by distance and then order. The launch can precede a change in eligible targets. The effect is delivered on the give step, capped at readiness. A selected target need not receive anything.
* Call of the Dead and Legion of the Dead open with three summons. Later releases replace up to two missing positions in slot order. With all three removed, Legion replaced slots 1 and 2 at tick 573 and slot 3 at tick 1,127. Each summoned stat scales by at least one times the caster's current maximum HP or attack relative to its unmodified reference, then rounds. Reducing only current HP had no effect in the control. Read `undead_reinforcement` for the three templates and observed spawn frames.

## Runtime skills and repeated controls

The 155 forms include 30 with no linked skill, 121 with one and four promoted Joker forms with two. The runtime index covers 125 distinct primary skills, 115 active and 10 passive. Follow `skill_runtime`, `skill_condition` and `skill_evidence` from the owner to the first observed transition, cooldown drop, credited skill damage or healing. A passive can act without any of these signals. In particular, damage credits and shared callbacks do not identify the exact cast. The screen retains the first 12 state transitions and the first 24 damage changes. It does not separately attribute a second skill on a Joker.

Equipment controls use public seed 993, a repeat with 993 and an alternative with 997 on six owners and four scenes each. `equipment_observations` records which summarized measurements changed in the repeats. A treatment may consume extra random draws even with an identical seed. Use the first changed event and a targeted trigger control before attributing a difference. Imprint combat uses public seed 983.

## Legendary, Prism and the marginal fifth slot

[The rarity trials](../../lua/capture/Lab/98_rarity.lua) cross twelve branch indices, twelve treatments, eight wave and level pairs and four seed labels. Each trial grants a single rank-three class, uses position (351, 176), excludes gear and random traits, and takes the first awakening choice at each eligible stage. Legendary and Prism classes sharing a branch index have different skills. The four-imprint Prism of the same class provides the comparison for its fifth slot.

* Poison, Lifesteal, Block and Relentless each reach level 5. The four-slot controls stop there. Other treatments add Volley, Pierce, Chill, Revival, Majesty, Ruin, Timeless or Undying Soul. Two arms use only a single copy.
* The LV31 receiver takes 20 one-level transfers and five two-level transfers. Each fifth-slot transfer replaces a capped Normal conversion and requires one additional Normal Archer fed into the donor. The LV100 recipe adds 33 two-level and one three-level transfer. Each gain passes through the installed transfer handler. The class itself and all donors are supplied. The recipe values are costs in bodies, independent of the odds of acquiring them.
* Compare the same level, wave, seed and class. `grade_pairs` distinguishes identical observed spawn sequences. An earlier defeat can truncate the list of arrivals. Check the full set as well as that subset. Unfinished fights are outside the resolved denominator. A difference across these single-unit battles does not establish a ranking for a team collected from W1.

## Paired imprints and revival timing

[The team tests](../../lua/capture/Lab/68_team_imprints.lua) use imprints acquired from donors, copied onto the declared actors. They test both Phantom and Grail Knight in the first position. The W1 and W100 experiments keep the actors out of basic attack range between controlled contacts.

* In 288 opening cases, Majesty used the strongest eligible level. Enemy HP cap and attack round to the nearest integer after the respective reductions. With two level-5 owners, the W100 cap stayed at 258,079. In 312 fall cases, losing the strongest eligible owner exposed the next highest reduction and preserved the enemy's current HP fraction across cap changes.
* Ruin credited each active owner individually. Round each owner's ATK multiplied by the level's damage ratio. Against the W100 target, multiply that integer by 0.6 and round again. At levels 3 and 5 on Phantom and Grail Knight the W1 pulses were 9 and 18, and W100 received 5 and 11. No universal boss multiplier is inferred.
* With Revival, returned HP is the floor of the level's HP fraction times max HP. The measured attack on return adds the floor of the ATK boost times the original attack. Undying Soul took precedence over Revival in both tested orders. It restored max HP with reduced attack. Ruin resumed in this state. The owner's Majesty did not return, whereas it did after ordinary Revival.
* The 144 single-victim cases include 12 Prism endpoints, four personal imprint conditions and zero, one or two additional Seraphs. Personal returns ranged from 102 ticks for Eclipse to 272 for Lich Lord. A Seraph return took 101 updates and restored the floor of 60% HP. Another Seraph did not give the same victim another return. The 12 separate multi-victim tests allowed more victims to return. These are successive falls at 1/60-second updates, with the victim set to one HP before contact. See `aura_rules`, `revival_chains` and `seraph_teams`.

## Poison refresh and wave scaling

[Poison contact trials](../../lua/capture/Lab/69_poison.lua) use two normal Warriors, one isolated target and a single second contact after a first application. The actors have raised HP to keep the status observable. The W1 target has a supplied 100,000 HP cap. Single-owner cases include W1, 100, 150, 200, 250, 300 and 500. All 25 ordered pairs of levels were tested on W1 and W100. The delayed subset tests both orders of levels 1 and 5 on W100 and W200. The collector continues paired seeds until it observes a refresh or reaches the limit. Counts from this design **cannot estimate the activation chance**.

* The exported chance is 25%. Duration in seconds is 2, 2.5, 3, 4 or 5 by level, halved on the tested bosses. The single stack stores the latest successful source, fraction and remaining duration. A weaker application can replace a stronger one. An attempted application that fails leaves the first source in place.
* The pulse timer continues through a refresh. At the measured update step of 1/60 s, it advances by 0.95/60 s per update. The first five pulse offsets are 32, 64, 95, 127 and 158. With a delayed level 5 → 1 refresh on W100, the ordered damage values were 9,385, 5,631 and 5,631. Check `autobound/catalog/query.py poison 100/5/1/37 --details`.
* In these fixtures the amount entering the damage modifier is `floor(maxHP × (0.010 + 0.002 × level) × 1.036^(-max(wave−150,0)) + 0.5)`. Other target modifiers, changing max HP and uptime matter. A nominal 2% per pulse at level 5 on W150 becomes about 0.341% on W200 before rounding. The effect of adding another Poison user depends on contact timing.

## Formation experiments

[The formation schedule](../../lua/capture/Lab/98_formations.lua) tests 21 plans in 125 groups across W41, 65, 80, 100, 150, 175, 180 and 200. These are **single-wave** combat experiments. Each starts with 5 base HP, 8 roster slots, 8 item slots and one to eight rank-three Prism actors. Levels 100, 200, 250, 500 and 1,000 are supplied in separate subsets. A synthetic high-level donor sets each actor's level before the final copied imprints are equipped. Three actual awakening picks use the first offered option under a fixed draw. Purchased items start at their normal maximum. The generated guide lists the observations. Use `autobound/catalog/query.py formation joint/100/100 --details` to inspect one group and `autobound/catalog/query.py formation soulTeam` for all sampled waves of another plan.

* Each plan fixes positions and records the actual owner, level, imprint IDs, awakening choices and equipped items. Public draws use a local seeded generator. Shared seeds can still produce different fights. The test records enemy identity, host and elite assignments, base stats, spawn time and effective HP for comparison.
* The four arms `base`, `majesty`, `poison` and `joint` use W09, A09 and M09. Ruin, Lifesteal and Revival stay fixed. Two slots exchange Brace for Majesty and Overdrive for Poison. `formation_pairs` reports the win differences and the four-way contrast for all seeds and separately for equal observed spawn streams. Effective HP and damage can change with Majesty, so the match uses pre-effect stats.
* The original actors' counters exclude other combatants such as summons. The end callback can report a different number of deaths. A base reduced to zero takes priority over a missing wave-end callback. A fight reaching 12,000 updates without a result is censored. Compare breaches, base HP, elapsed time and overtime as well as victories.
* `formation_costs` prices each maxed item at the sum of its listed levels and each level-5 signature at five direct transfers. For example, `soulTeam` would require 200 transfers including 75 Prism and 40 Legendary donors, plus 79 Essence of equipment before discounts. This excludes the eight recipient bodies, leveling, promotion, replacement choices and rerolls. A winning fixture can be expensive or impractical to assemble. A small seed panel is insufficient to rank every team.

## Faction thresholds

The composition tests enumerate distinct owners and repetitions of the same owner. The duplicates counted once. A second copy can still contribute attacks and other effects. Check the faction and specific identity separately.

| Faction | Thresholds | Measured context |
|---|---|---|
| Abyss | 2 / 3 / 4 | After the triggering hit, a five-second mark gives 20 / 30 / 40% in the damage query. |
| Arcane | 2 / 3 / 4 | Skill damage gains 12 / 22 / 40%. The basic test stayed at 100. |
| Celestial | 2 / 3 | At one remaining ally, the triggered revival returned the others at 20 / 40% HP after 138 ticks in the fixture without Seraph. |
| Empire | 2 / 4 / 6 | Opening shield rounds 10 / 20 / 35% of max HP. A partial hit and an overflow consume distinct amounts. |
| Engineer | 2 / 3 | Extra equipment level for battle gear at 2. Training gear also benefits at 3. |
| Forest | 2 / 4 / 6 | On first crossing to at most half HP, healing is 10 / 18 / 30% of max HP in the tested sequence. |
| Holy | 2 / 3 | Healing multiplier 1.20 / 1.35. |
| Outlaw | 2 / 4 / 6 | Damage gain 15 / 35 / 60% at or below 40% target HP, including the equality boundary. |
| Tribe | 2 / 4 / 6 | Speed bonus 8 / 16 / 30%, halved after the first qualifying fall. |
| Undead | 2 / 3 / 4 | Bonus per death 3 / 4 / 5%, capped at ten stacks. |

The underlying records are `factions`, `faction_teams`, `miracle` and `gear_levels`. The SQL tables `faction_tier` and `faction_screen` separate configuration from active counts.

## Bosses, hosts and elites

* On the isolated W100 gatekeeper, the level-5 Majesty fixture changed starting max HP from 469,235 to 258,079 and attack from 159 to 92. This is an enemy stat effect. It need not appear in the actor's damage counter. Chill stored a 22.5% slow for bosses and 45% for the ordinary target. Recorded Poison durations were 2.5 and 5 seconds. Also account for the later wave scale.
* The 64 ordered host pairs use both body and gear, with duplicate host effects counted once. Ash multiplies indirect and damage-over-time inputs by 0.6. Shadow scales ordinary direct inputs by 1.1 below an attack-range stat of 80 and 0.8 at and above it. Changing the physical gap between 25 and 150 did not switch the category. Other attributes include HP, attack speed, attack, healing suppression and Originite. See `hosts`, `tribe_effects` and `door_choices`.
* `elite_effects` contains 18 single cases with HP thresholds and 153 distinct pairs. On the declared 1,000-max-HP fixture, Ironclad capped a direct 300 input at 180. Wraith blocked the first direct hit. Berserker used the inclusive half-HP threshold. Charger doubled the opening attack. Gilt paid once. Shade's random misses are separate in `shade_hits` and `shade_trials`.
* The tested gatekeepers carried Ironclad, Berserker and Charger. Interactions depend on order. For example, Vampire healing can move a unit out of Berserker's range. Never multiply tooltip values blindly.
