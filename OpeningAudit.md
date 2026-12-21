# Stage 1 opening diagnostics

[Each start](output/stage1-27477013/expeditions/opening_starts.csv) has a separate row. [Each settled wave](output/stage1-27477013/expeditions/opening_waves.csv) has one row through W25. Use `archive` and `run` to join them. Draw labels can repeat. An early defeat, a truncated control and a clean full opening should remain separate. Rebuild both tables with `python -B campaign_report.py`. The release check regenerates them in a temporary directory.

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
