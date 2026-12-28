# Visible session history

These are [historical observations](README.md) from several revisions. See the [player guide](../Player.md) for current controls and saves.

## Accelerated player

The [continuous timing record](Speed.md#continuous-run) covers the equipment rule used in that study and a fresh W1 start in a separate profile. It includes all 1,270 victories through W1270. The observer stopped at W1271 after all four followers fell and the remaining attacks barely moved the two enemies’ HP. The earlier tests below used other player revisions.

## Visible play checks

On Steam build 27477013, `AutoBound.cmd -Waves 1 -SkipStand` skipped the opening Stone purchase and cleared W1 at 7 HP. After a restart, the launcher loaded the game's W2 save with one unit. AutoBound equipped Echo Mirror, transferred Volley and completed a promotion to Veteran. W2 ended at 7 HP. Both launches stopped at the requested wave and removed the temporary loader after normal exit.

The W151 milestone covers two Gatekeepers, the W150 host decision and the next battle. The earlier individual-transfer build reached it in 8,548.402 s, including 18.603 s at launch, 7,718.1 s preparing and 811.698 s fighting. Phantom first appeared at W14, Seraph joined at W23 and the first three followers entered at W59. W151 retained both hosts with four followers and three archers carrying both marks. The game ran at the player's 3× setting.

A control failure is separate from a combat loss. Each row below describes one or more development sessions. Do not combine their wins into a continuous result.

| Observation | Current handling |
|---|---|
| W6 spin counters lagged behind the charge and checked board. | Wait for the counter changes. Reject duplicate charges or excess increments. |
| W8 and W17 lacked Nudge receipts. At W37 the accepted Nudge changed another reel. Witch's Torch could explain that board, but the old journal lacked a mask. | Verify the intermediate board, reroll mask and payment counters. Use the enabled button after the shortcut failed to start a shift at W78. No repeat after an uncertain result. |
| The last lifted fighter disappeared from the selectable list at W24. | Complete the drop only for the original actor and an active drag on the same field. |
| At W27 an archer reached level 67 in one transfer and an awakening appeared during placement. | Check for pending awakening hands before field actions, including the gap after a choice. |
| A 12-unit field at W14 lacked a matching contact. An offset of (+8, −8) worked for Volley in a 20-unit roster at W20. | Move the held donor within a bounded area and check the native picker again before release. |
| At W31 on a 22-unit field the picker changed from Elf Archer to Dominion before release. All 30 earlier waves had ended at HP7. | [Return and separate](../Watch.md#formation-and-absorption) only before a drop. On a disposable W30 restore, two induced mismatches on 9- and 32-unit fields each led to exactly one verified transfer. The session won W31 with HP7. |
| In the shorter-wait run at W14 the picker found Seraph #47 instead of Gunslinger #46 on a 29-unit field. | Donor #89 was returned before release. The same planned pair completed one transfer to #46 after separation. All 800 transfers in the first 57 completed waves matched their recipients. Neither primary became a donor. |
| One full inventory exchanged Golden Crest for Wildcard at W36. A restored toolbar could still be sliding into view at W78. | Recheck the displayed core slot and viewport before arming. |
| The shorter-wait session stopped at W58 after 57 wins. The enabled Nudge button produced no usage marker in 40 seconds. | Only skip an [unused Nudge](../Watch.md#how-the-session-works) with a continuous observation of the same available button and unchanged field. An ambiguous result still stops the run. Never press the button twice. |

## Placement on crowded fields

The [spacing check](../../tests/watch/test_spacing.py) covered 3,661 formations from Hammer 947, Endurance 6101, ten VanguardPivot starts and a practice journal. Before spacing, 3,332 formations had at least one pair closer than 18 pixels. In 21 cases the targets overlapped exactly. The revised positions stayed within 12.17 pixels of their references for all 39,198 targets. All pairs were at least 18 pixels apart, even with the input order reversed.

## Individual absorption

The earlier W151 baseline recorded 2,701 individual transfers including 2,532 conversions, 115 upgrades, 40 inserts and 14 replacements. They took 2,956.138 seconds. The [paired study](Absorption.md) measured both methods again with shorter pointer travel. Individual conversion averaged about half a second per donor. Preparing seven locks took longer than the benefit of one 24-donor group. The visible player now has one path for individual transfers. The game mechanics capture and historical receipt checks remain available for older sessions.

The [roster replay](../../tests/watch/reconstruction.lua) checks the proposals from 2,433 practice transfers. It separates 80 reserve redemptions. In the remaining 2,353 cases the tested policy kept the historical donor 1,562 times, reserved D in place of a sixth archer 205 times and changed 586 selections when the Endurance policy requested recruitment ahead of Earthquake. These are independent observations of the original hands. Changing one live decision can change every subsequent hand.

The driver checks protected IDs after the decision. In a separate offline replay, all 60,778 transfers over 3,086 archived waves passed the new check. Two transfers used temporary opening carries when the field exceeded capacity. The [workflow tests](../../tests/watch/test_workflows.py) request illegal transfers of protected fighters, reverse the recipient and donor, change a lock after lift and try to confirm with physical input. A separate [game-over test](../../tests/watch/test_scene.py) ends an uncapped run at W2, verifies a single Endless entry and rejects continuation even with a W1 save.

## Private continuation

These measurements used the former private checkpoint system. It saved a separate Stage 1 slot at completed wave boundaries and verified each restore against its journal. The current [player](../Player.md#stop-and-resume) uses Slotbound's own save.

During preparation for W41, a diagnostic reader denied write sharing while the game reopened its journal. The log ends at the third spin request. No delivery receipt or final session result could be recorded. The interrupted segment has 40 confirmed wins. A second process loaded the W40 checkpoint through the Stage 1 save control. It recovered seven units, eight cores, currency and the first door choice. It chose the core reward, won five more waves at 7 HP and saved after W45. The new segment has 243 confirmed actions. Neither the unconfirmed spin nor a second copy of W1–40 counts toward that result.

The later private writer kept both files open and flushed each entry. The Windows test reproduces the conflicting reader with a temporary fixture. Other tests interrupt a spin receipt, a checkpoint file, a rename, a checkpoint journal entry and the final report. A failure before the journal commit must leave the preceding save usable.

The shorter-wait run won W1–57 before the W58 Nudge stop. The [timing comparison](Absorption.md#timings-on-the-same-wave-range) includes only those 57 closed waves. The next test used a copy of the W57 checkpoint. It restored the original twelve roster IDs, four followers, eight cores and seven equipment entries. It won W58–65 with 7 HP, no shield use and no paid fighters lost. All 158 individual transfers went to the intended receiver. Phantom #23 and Seraph #47 remained on the field. All eight shop checks skipped entry. The session verified 475 actions, 96 placements and the W61 door. The eight new saves and 57 earlier saves loaded in separate offline reader checks.

The W58 draw changed after resuming. All eight Nudge clicks produced normal shifts, two followed by Witch's Torch. The unused path was checked with a reconstructed W58 board and explicit changes during the wait. The packaged test ended at W65 in 345.105 seconds including launch. The temporary loader was removed and four normal fallback save files retained their original digests and modification times across the two runs.
