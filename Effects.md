# Stage 1 enemy effects and spare imprints

The [effect index](output/stage1-27477013/expeditions/status_catalog.csv) links all 33 imprint definitions and 125 skills to the [155 observed forms](output/stage1-27477013/roster/forms.csv). A row marked **outside screen** describes an ability outside the selected enemy effects. It remains available in the catalog for review. The index includes the level-five imprint or skill description and numeric parameters. The [full skill records](output/build-27477013-a7026c71322c/skills.json) retain additional runtime fields.

The [support table](output/stage1-27477013/expeditions/status_support.csv) covers 177 awakenings and 42 Stage 1 items. It lists eligible classes and the text at the first and last defined levels. Read IDs together with their type. For example, awakening A04 is Focus Fire, while unit A04 is Deadeye. A level in the text does not guarantee the owner can attain it. The owner, capacity and choices determine the actual bonus. Rapid Bleeding and Spreading Fire modify existing damage. Blazing Blade scales on the owner's ATK. Return to Sender and Counterblow require incoming hits and depend on the attack, whose growth trails enemy HP.

## What can keep up with HP growth?

| Mechanism | Where to get it | What it can do | Limitation |
|---|---|---|---|
| Majesty | Prism W imprint | At L5 the observed HP and ATK factors were 0.55 and 0.58. | Reduces the initial burden once. A second holder does not imply a second multiplication. |
| Execute | Rare D imprint | L5 removes the last 18% when a qualified hit lands. This helps the Overlord owner win the kill. | Failed against the gatekeeper. |
| Poison | Advanced M imprint | Nominally 2% at L5 every half second. | One shared stack. After W150 the game reduces the fraction by the inverse of enemy HP growth. |
| Ruin | Prism H imprint | Repeated damage based on its owner's ATK. | Personal attack progression cannot track the HP exponent. |
| Overlord | Prism D imprint | Acquires enemy ATK before Majesty. Fresh ordinary recruits get a 1.5 factor at L5. | The growth factor of 1.018 still trails HP growth of 1.036. |
| Transfer | Normal M imprint | Uses damage already dealt and can receive the overtime multiplier twice. | Needs neighbors. Soul Split did not reproduce this gain on a lone gatekeeper. |
| Blind, Earthquake, Timeless | Advanced A, Legendary W, Prism A | Limit enemy action even as attack rises. | Early hits, boss casts, summons and source cooldowns matter. |

[Measured boss contacts](output/stage1-27477013/strategy-27477013-0552ce0167e9/control.json) use a 900-update observation window with supplied HP and close contact. Eight L5 Blind holders covered 892 updates with zero hits from the W1000 boss. Eight L5 Bash holders covered 894 updates with eight hits. Two L5 Chill holders registered 895 active updates but 30 hits. Fear reached 0.6 seconds on the boss. Skyward Strike recorded no stun in the two-holder boss test. The denominator includes opening time. These contact counts do not predict the win rate of a real team.

## Identify an actual exchange

Only the donor family signature can enter an imprint slot. Promoting an Advanced A to Deadeye gives the unit Deadly Bullet. Feeding it to another character still gives Blind. A Deadeye requires the Ranger branch. It trades High Elf's base range 150 and 1.90 attacks per second for 110 and 0.85. Keep both Blind and Earthquake on the replacement and check whether any benefit to recruited units compensates for fewer contacts.

The expedition report reconstructs the materials from W151 onward on the selected path. It counts level-one, rank-one bodies that were converted into levels for Seraph, left the Seal state unchanged, and had a signature missing from Phantom's full, unchanged hand containing Poison. The first five IDs identify one possible exchange at a time. The level cost is the sum actually gained by Seraph from those bodies. Counting them assumes the observed supply. Changing any action can alter future draws, timing and survival.

The poison table estimates a single pulse from the deployed level and enemy entry HP. It excludes timing, rounding of actual HP loss, boosts, resistance and uptime. It is separate from the measured combat receipts.

## Reproduce the comparisons

Run `python -B -X utf8 campaign_report.py` to rebuild the catalog, applicable poison rows and spare conversions. For a new isolated study use a fresh directory with Slotbound closed and Steam running.

```powershell
$path = Join-Path $PWD ('work/effects-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
pwsh -NoProfile -File .\Capture.ps1 -Study effects -OutDir $path
if ($LASTEXITCODE) { throw 'Inspect this capture before using its results' }
python -B -X utf8 effects.py $path --archive
```

The [76 conditions](Effects/90_study.lua) include contacts at W1 and W1000, one-factor contrasts for enemy HP and owner ATK, an actual W999 recruit after a supplied last hit, and Cursed Mushroom transfers with a supplied stack. Eight follower trials move one support into or out of range. Use High Elf as the control for Deadeye. Arbiter and Frost Empress each carry the first-choice awakening Seal Assault. Four item trials hold a warrior and archer in contact alongside the recruit. Compare no equipment with Necklace of Unity, Burning Heart or Hunting Mask at maximum level. These isolated interventions do not contribute to the continuous-clear count.

## Test a proposed exchange at W1000

The [gatekeeper comparison](Counterplay/90_cases.lua) supplies the eight paid actors from [W950](Counterplay/supply.json), including recorded positions, levels, choices, traits, equipment and cores. One large intake per actor compresses the original training. Rounding of HP and kill history can differ. The report lists entry attributes that differ from the source. IDs are labels from the original field. Setup forces close contact and last hits against weakened W999 enemies so that four in-game recruits enter W1000. No last hit, position, clock or HP is forced during the measured W1000 battle.

| Condition | Single intervention |
|---|---|
| Keep and repeat | Leave Phantom's Poison 3 and all six High Elves in place |
| Timeless | Give Phantom Timeless 5 in place of Poison 3 |
| Block | Give Phantom Block 5 in place of Poison 3 |
| Deadeye | Use Deadeye in the slot of High Elf #169, which has no awakening. Keep Blind 5 and Earthquake 1. This class choice is made at setup. |

Use a new destination with `-Study counterplay` and run `python -B -X utf8 counterplay.py $path --archive`. Check `controls_repeat`, the source differences and each arm's `matched_entrants` before comparing durations. The latter compares the boss and host assignments, recruits including their gifts, and their initial combat attributes. The adapter checks the paid positions and rejects cross-arm stat changes outside the intended archer swap. The observed stop ticks, successful follower hits, first contact, gaps in Blind/stun/time stop, casts, deaths and base damage help distinguish protection from slower kills. Each treatment has one draw stream. A matched result measures that fight only. None of these trials proves that the changed roster can reach W1000.
