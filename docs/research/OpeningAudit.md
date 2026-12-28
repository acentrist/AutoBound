# Stage 1 opening diagnostics

[Each start](../../output/stage1-27477013/expeditions/opening_starts.csv) has a separate row. [Each settled wave](../../output/stage1-27477013/expeditions/opening_waves.csv) has one row through W25. Use `archive` and `run` to join them. Draw labels can repeat. An early defeat, a truncated control and a clean full opening should remain separate. Rebuild both tables with `python -B -m autobound campaign-report`. The release check regenerates them in a temporary directory.

## What the counters mean

* `perfect` requires every battle through the smaller of W25 and the declared horizon to be won without a recorded base HP loss. Check `goal` before comparing attempts. A shield can prevent HP loss on a lost wave. `first_problem` includes both losses and base damage.
* `prior_warning` is the first victory before that problem with at least half the paid combatants down at settlement. Revived actors still standing are excluded. Warnings can occur on clean paths too. They describe observed pressure on the team.
* The hero columns refer to the policy's actual carry assignment. Older reference policies without role receipts have empty columns. HP, attack and attack period come from admitted fighters. `overlap` counts duplicate deployed coordinate pairs among paid actors. Coordinates can diverge once combat starts.
* `members` counts the new units from accepted spins, including follow-up rewards. It excludes contracts and stones. `empty` counts accepted spins without new units. A spin can still award resources. `assisted_blanks` counts blank first reveals with a grant on a direct Blast or Nudge stage.
* `nudge_geometry` counts waves with at least one blank first reveal on which one downward shift could create a payable line for every incoming symbol. It uses the actual grid, all six symbols and Joker, lines 1–5 and the shifted column. It ignores machine eligibility, earlier assist use and changes to later draws. It describes opportunities on known boards only.
* `seal_open` requires the Seal on an accepted first draw. `seal_first` and `seal_any` require three forced positions matching its recorded ordinary symbol at spin preparation. `alternative` counts Seal openings that missed this first fixed draw despite at least two paid bodies and a LV1 Normal or Advanced body outside the current target on entry. A candidate can be important to survival. Inspect `alternative_ids` before considering a transfer.
* `unbacked` counts X2 spins without Hammer or any fixed cells. `unbacked_empty` counts those with no members from any stage. The extra stake is 200 Gold each. Other active bonuses and refunds can affect returns.
* `unmatched_spend` is the actual Essence spent on class items 31–38 on waves where the paid team fielded no matching class. Trait 26 qualifies for the six basic manuals. The check does not measure activation or the value of holding gear for a future class. `rare_reserve` counts Rare or higher bodies used as reserve transfers.

Receipt summaries cannot establish the result of a different decision. Branch testing must separate a supplied battle from a continuous attempt and include the costs of retiring the previous receiver.

## Which change rescued the archived openings?

The [120 battles](../../output/stage1-27477013/experiments/openingcase-27477013-3f69fc47748f/effects.csv) used the same twelve public draw labels for each arm. The [supply](../../lua/studies/OpeningCase/supply.json) came from the W10 and W20 defeats. Each battle starts independently with its original HP, gear, cores and body grants. The two waves of each case are separate observations. The study omits the cost of surviving earlier encounters with the altered team.

| Wave | Original field | Alternate training | Retire the first fighter |
|---|---:|---:|---:|
| W9 | 2 / 12 | Elf Knight 14 won 8 / 12 | — |
| W10 | 0 / 12 | Elf Knight 14 won 0 / 12 | — |
| W19 | 0 / 12 | Templar 25 and Sword Emperor 40 won 12 / 12 | Templar 41 won 12 / 12 |
| W20 | 0 / 12 | Templar 31 and Sword Emperor 40 won 12 / 12 | Templar 48 won 12 / 12 |

At W9, two transfers moved Elf Soldier #6 from LV10 to LV14. At W10 the field needed just one transfer. The median remaining boss HP fell from 552 to 345.5, still a defeat in every case. This opening needs an earlier improvement.

In the second case, the original Sword Emperor #1 reached LV86 by W20. Diverting donors after W10 to Rare W #29 and deploying it at (394, 222) produced a Templar. Absorbing #1 added 17 levels at W20 but reduced median surviving bodies from five to two. Both alternatives preserved the starting 4 HP in all twelve W20 battles. The result supports training the second frontliner while the first still fits. It does not isolate position, class and level from one another.

Use a fresh destination with `.\scripts\Capture.ps1 -Study openingcase` and run `python -B -m autobound openingcase $path --archive`. See [per-battle outcomes](../../output/stage1-27477013/experiments/openingcase-27477013-3f69fc47748f/outcomes.csv).
