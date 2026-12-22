# Stage 1 controls

## Start and stop

See the [player guide](Player.md) for setup and launch options. [AutoBound.cmd](../AutoBound.cmd) starts a new run. [Resume.cmd](../Resume.cmd) opens the game's Stage 1 Endless save. Both use your normal profile. The separate [practice](Practice.md) and [expedition](Expedition.md) drivers run isolated experiments.

The launcher checks [update compatibility](Player.md#updates) and allows one session per Slotbound installation. It refuses to start over an active game or another loader. **Ctrl+C** or **Q** in the terminal ends automation without closing Slotbound. Closing the terminal has the same effect.

AutoBound removes its temporary `winmm.dll` after Slotbound exits. If cleanup was interrupted, the next launch can recover the file from either checkout. A missing ownership record, a different Windows file ID or changed contents leave the file untouched.

## Native saves

Resume follows Play, Endless, Stage 1 and the save button. It skips rate-ups and the initial Stone stand. The [resume adapter](../lua/adapters/Watch/07_resume.lua) checks the stage, Nudge machine and wave limit before selecting a slot. It compares the restored wave, map seed, HP, balances and roster with that selection before issuing a field command. If a spin has already occurred this wave, it keeps the live counter and skips the opening purchases. Unit IDs are local to the current launch. A missing or incompatible slot stops automation without starting a new game.

The game controls saving and end-of-run processing. When starting over, the player must click **Yes** or **No** in the game's save confirmation. AutoBound sends neither answer. **Yes** continues to machine selection. **No** cancels the launch and leaves you in manual control until you press **F9** or close the game.

Slotbound shares its confirmation panel between quitting and replacing a save. The Stage 1 Endless save prompt suspends the menu timeout. The launcher also waits indefinitely during this prompt and manual control, even while the game is minimized.

## Inspecting units during play

Move the pointer normally to see the game's tooltips and imprints. During this launch, [the input filter](../lua/adapters/Watch/04_input.lua) intercepts player commands in Slotbound before they reach the menus, reels, shop or roster. An accidental press cannot start a drag. A release over a new screen cannot confirm a choice. Play continues during inspection.

* In battle, use the displayed speed button or the game's assigned keyboard shortcut. The driver never sends a speed command. It checks the game's own button mask before passing a player click.
* **F8** pauses automation and restores manual input. **F9** rechecks the current screen and resumes in the same game. A defeat, a configured wave limit or a failed action check ends the session.
* Other gameplay keyboard, mouse button, wheel, touch and controller events are ignored. The filter applies only while AutoBound is playing in this game process.

### Following the pointer

During preparation, the pointer follows the selected controls. It moves from the donor to the recipient for an absorption and stays at the last target between actions. A short gold ring marks activation. AutoBound uses only Slotbound's loaded cursor image, aligned by its hotspot. Some frames have a cursor on a canvas, others draw it directly to the window, and some omit it. While guiding, AutoBound defers draws of that exact image and draws it once over the finished frame. If the image is unavailable the game draws normally. Windows cursor movement and simulated mouse input are never needed.

Move your mouse to inspect an item or a character. The visual guide yields to you for two seconds after the last movement. Hover and tooltips continue to follow the physical mouse. The guide stays off in battle. Launch with `AutoBound.cmd -NoPointer` to disable it for a session.

The [renderer](../lua/adapters/Watch/05_pointer.lua) maps the current control's focus point into the game viewport. It skips a missing or out-of-bounds point and leaves the controller timing alone.

## How the session works

The [driver](../lua/adapters/Watch) runs after a normal game draw. It reads the active controller context, locates enabled targets and checks them again on a later frame. It dispatches the game's named actions or activates a rendered control through the controller bridge. A few controls need a game-local point, such as a right-click on an inventory icon or a selected reel cell. It never moves your Windows cursor or queues simulated LÖVE mouse events.

| Screen | What you should see | What confirms the operation |
|---|---|---|
| Title and stage | Play, Endless, Stage 1, difficulty, machine selection | The destination control appears after each transition. A glimpse of the previous page during the slide does not count. |
| Machine | The available rate-up slots favor Hammer of Fate and Bloodline Seal. Correct active favorites stay in place. | The game includes the chosen keys in its starting rate-ups. A higher chance still permits a miss. |
| Stone stand | The best affordable reviewed Stone is reserved before Nudge starts. | The purchased Stone and Originite balance must agree on entry. In the observed opening Sanctum Stone cost 225 Originite, leaving 367 of 592. The first Stone spin cost no Gold. |
| Preparation | Claim eligible Stones, hire early and visit the shop for purchases, redraws or uncertain stock. | Purchases require the displayed item, its new level and the expected Essence balance. AutoBound returns to the field before a spin. |
| Reels | Activate eligible manual cores, choose a visible symbol, spin, stop Hammer reels when armed and evaluate Nudge. | The game reports the charge, counters, individual stops and resulting board. A Stone spin spends its credit separately. |
| Roster | Select a donor, lift it, overlap the recipient, drop it and use the imprint dialog. Place the retained fighters. | The preview must match both units, signature and slot capacity. The receipt must match the donor removal, level and every resulting mark. |
| Battle | The native battle runs with the player's chosen speed. | The driver observes the admitted actors, HP, shield and wave result. It sends no battle controls and never sets or restores speed. |

Each operation requires a receipt before the next one. If a single absorption grants several awakenings, the driver waits for each available hand, even when the field briefly reappears between them. An unexpected screen, changed hand or unverified payment stops play. The driver does not repeat a purchase on timeout. Stopping while holding a unit returns it to its original position and clears the hold.

The [shop check](../lua/adapters/Watch/30_menus.lua) uses the settled battlefield wave ID `w` and the [deal rules](Mechanics.md). It can decline a complete three-card page at cycle `floor(w/2)` from the field. It recomputes the decision from equipment, available slots, discounts, currency, sold positions and the current redraw state. A manual reroll can replace the cards without changing the cycle. The driver caches no decisions across visits. Every purchase or redraw requires the actual shop, a fresh decision there and a receipt.

The ordinary field delay and initial guide movement are now 80 ms. A drag uses 60 ms for each subsequent step. The imprint control has 95 ms from its first visible frame. Every command still resolves the current control before activation. A slow draw advances at most 40 ms of an input wait. The driver leaves the game's own reveal, settlement and combat timers alone.

Nudge uses the enabled on-screen column button. A previous shortcut passed the eligibility check at W78 without starting a shift. A successful shift requires the game's used-wave marker and unchanged spin counters. A toolbar can slide in after a save loads. An equipped core must be on screen and in its original slot at delivery.

At W58 the first column showed three matching symbols. The click left Nudge available, without the used-wave marker or an observed shift. A still picture alone cannot distinguish a refusal from a shift that drew the same symbol. Watch checks that the game continues to offer the same column, with no use marker, animation, pending payout or change to the board, balances, credits, roster count or spin counters. These conditions must hold from delivery through at least 12 frames and 1.5 seconds. It compares the members and equipment again before skipping the assist for this wave. A transient change rules out skipping. Any later use marker or unexpected Nudge animation stops play.

The driver sends no second Nudge for that wave. This exception applies only to an optional assist. Purchases and transfers still require their exact receipts.

A Nudge can trigger Witch's Torch. The driver observes the shifted board and the protected cells before the reroll, then checks the final board. The selected reel must shift in the requested direction, the other reels must initially stay in place and all protected cells must survive the reroll. The wave spin index, total spins and paid spins must stay unchanged. A second Nudge is never sent to recover a lost receipt.

The strategy uses internal observations, including the circular reel strips, with the [current decision rules](Menus.md). It does not depend on OCR. It excludes the callback-based practice and simulation modules.

## Formation and absorption

The [opening formation](../lua/policy/Roster/30_plan.lua) groups units by their measured attack style. The strongest front-line candidate starts at x=394 and the first ranged candidate at x=304. Both can share y=209. In a recorded W1, cavalry entered at (394, 209) and the archer at (304, 209), a separation of 90 game units. This is a starting formation. Movement during combat belongs to the game.

The roster driver identifies units by their live game objects. The game first checks for contact between the sprites. If the donor and recipient do not touch at the same anchor, AutoBound tries small offsets with the held donor and allows time for a landing animation. It then tests nearby points on the recipient's mask with the game's target picker. Before dropping it verifies the chosen recipient again. An ambiguous preview cannot authorize a transfer. No donor is consumed by directly invoking the effect.

A lifted unit leaves the controller's selectable list. If the last fighter is being placed, the list can be empty until the drop. AutoBound requires the original field, its ready control, the same single actor and an active drag to continue. The initial selection still requires a visible target.

On a crowded field the game can select a third unit between overlap and release. After five misses, if the sprites touch and the picker identifies a third unit, AutoBound [returns the donor](../lua/adapters/Watch/48_separate.lua) to its original position without dropping it. It verifies the roster, marks, locks and balances, turns absorption off and moves the intended recipient into an open space. After landing, the game must allow the same donor, recipient and imprint choice. The normal formation is applied before battle. A changed field, a second failed selection or an unconfirmed drop stops play.

The [roster policy](../lua/policy/Intake/05_roster.lua) assigns one opening Prism warrior to the carry role. A higher level takes priority, followed by the current combat ranking and stable ID. The [donor check](../lua/adapters/Watch/45_protection.lua) excludes protected and locked units before scoring and checks the selected ID again before any input. These units can still receive transfers. A retained Seal donor needs an explicit request for its own ID. If its role changes, the driver checks the current reserve for the same symbol or skips that request.

Only donors that free slots count toward clearing overflow. If none remain, the player can correct the roster and resume with **F9**. The driver waits for both units to appear before lifting. It validates both live objects, IDs, roster count and donor lock before each drag step. It checks the same pair, signature and slot capacity again at confirmation. A changed lock during a drag or a reversed preview stops play. AutoBound never changes a lock.

See [the paired timing study](Absorption.md) for the measured cost of both approaches.

### Placement spacing

In the original simulation Seraph and a support archer can stand five virtual pixels apart. A follower can be ten pixels from Phantom. The input driver keeps the original assignments and [separates the targets](../lua/policy/Formation/10_spacing.lua) before a drag. Starting with the front line, it compares positions on a two-pixel grid within 15 pixels of the original target. It first seeks 18 pixels of clearance to previously assigned positions, then minimizes squared displacement plus squared shortfalls to the remaining targets. With no clear position it uses the largest available gap. Identical coordinates use role and roster ID to break ties.

The offline check included W1–1000 from Hammer 947 and Endurance 6101, W1–151 from ten VanguardPivot starts and W1–151 from the callback practice journal. Of those 3,661 formations, 3,332 had a pair closer than 18 pixels, including 21 with identical positions. All 39,198 proposed positions stayed within 12.17 pixels of their references, each pair was at least 18 pixels apart and reversing the input kept the target for each ID. The [fixture](../tests/watch/test_spacing.py) includes an exact overlap and the full late formation. This spacing helps distinguish individual units. It cannot prove sprite visibility or predict victory.

## Console progress

Status lines travel over a local named pipe. The launcher keeps the generated Lua and Lovely files in a temporary directory. Ordinary play writes no AutoBound journal, checkpoint or session report.

If a menu appears stuck, check the latest console line. **Not ready for** means AutoBound was waiting to deliver a control. **No receipt for** means the game has already received the action. AutoBound stops on a timeout and leaves the screen available for inspection. A five-minute display stall disconnects the launcher.

Use `-LovelyZip` for a local copy of the pinned archive. Use `-GameDir` or `-SteamExe` to override library discovery. For offline checks, `-AssembleOnly` compiles the player without launching Steam or installing a DLL. Pass `-RunDir` with that switch to choose a fresh output directory.

During battle, the console shows paid slots, Phantom and Seraph levels, Overlord level, followers and archers with both Blind and Earthquake. The admission count excludes any retiring boss follower. If several Seraphs are present, Overlord refers to the highest-level Seraph, with roster order breaking ties. A zero level indicates that the final class is absent.

The console labels special waves. Waves ending in 5 are Judgement. Waves ending in 0 have a boss. Gatekeepers start at W100 and recur every 50 waves. In the [breach tests](Mechanics.md#entry-progress-and-defeat), a breach on a multiple of five took the base to zero HP.
