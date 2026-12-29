# Screen actions

See the [player guide](Player.md) for commands, hotkeys and recovery. This guide describes the live Lua adapter and its tests.

## How the session works

The [frame loop](../lua/adapters/Watch/90_loop.lua) processes operator input before asking the [turn driver](../lua/adapters/Watch/60_turn.lua) what to do. The [dispatcher](../lua/adapters/Watch/02_events.lua) allows one outstanding action. A receipt is the observed state change that confirms it succeeded. A timeout never authorizes a second purchase or transfer.

- **New run** — [Title navigation](../lua/adapters/Watch/10_title.lua) selects the difficulty and waits for machine selection. For an existing save, AutoBound checks the Stage 1 Endless request and confirms it once. Accelerated play calls the menu’s confirmation handler with the current Yes button bounds. Normal play waits for the button to enter the screen before moving the cursor. Both paths use the game’s button ID regardless of language. The machine screen favors Hammer of Fate and Bloodline Seal. The opening Stone and Originite balance must agree on entry.
- **Resume** — [Save selection](../lua/adapters/Watch/07_resume.lua) checks the Stage 1 Endless Nudge slot twice. It compares the loaded wave, seed, HP, currencies and roster with the selection before spending. It rebuilds the turn if the save already includes a spin.
- **Preparation** — After resolving mandatory choices, the driver checks whether [training can pause](policy/Lineup.md#when-training-pauses). Otherwise it [claims Stones and handles hiring](../lua/adapters/Watch/35_preparation.lua) before considering the [shop](../lua/adapters/Watch/30_menus.lua). A complete, current offer can be declined from the field. A redraw can change stock within the same two-wave cycle, so the player checks the actual cards again on entry. Every purchase needs the expected item level and Essence balance.
- **Reels** — [Spins](../lua/adapters/Watch/40_spins.lua) check charges, credits, counters, Hammer stops and the resulting board. [Nudge](../lua/adapters/Watch/42_nudge.lua) also checks direction, unchanged reels and cells protected during a Witch's Torch reroll.
- **Roster** — [Promotions and awakenings](../lua/adapters/Watch/46_classes.lua) can arrive in sequence. The driver waits through brief returns to the field between hands.
- **Battle** — The game resolves combat. The adapter checks the admitted actors, HP, shield and result before beginning the next turn. [The clock](../lua/adapters/Watch/80_clock.lua) batches updates when `-Speed` is present without a number or with a multiplier above 1.

### When Nudge appears to do nothing

A shifted reel can display the same symbols. The driver may skip an optional Nudge only if the same button stays available, no use marker or animation appears, and the board, counters, roster and balances remain unchanged. The [observation window](../autobound/watch/profile.py) requires both 12 frames and 1.5 seconds. The driver checks the roster and equipment again before skipping. A late use marker or unexpected shift stops play.

## Formation and absorption

1. [The roster planner](policy/Lineup.md) selects retained fighters. [Donor protection](../lua/adapters/Watch/45_protection.lua) excludes locked or protected units, then checks the chosen ID again. A saved Bloodline donor requires a request for its own ID. Overflow requires a donor that frees a slot.
2. [The drag handler](../lua/adapters/Watch/47_drag.lua) checks the same field, actors and donor lock throughout the lift. It confirms sprite contact and checks the game's selected recipient before dropping. A held unit temporarily leaves the selectable list.
3. If another sprite obscures the recipient, the driver can [return the donor and separate the pair](../lua/adapters/Watch/48_separate.lua) before dropping. It checks the roster, balances, marks and locks, then retries the same transfer once.
4. [The roster adapter](../lua/adapters/Watch/50_roster.lua) checks the donor, recipient, signature and capacity in the preview. After confirmation it checks donor removal, the recipient's new level and all resulting imprints.

[Placement](../lua/policy/Formation/10_spacing.lua) starts at the planned positions and searches nearby points to separate crowded sprites. The [spacing tests](../tests/watch/test_spacing.py) include overlapping targets and the final lineup. [Session history](research/VisibleRuns.md) records the original crowded-field failures.

## Console progress

[The Lua session](../lua/adapters/Watch/01_session.lua) sends a tag and one line of display text to [the console](../scripts/Console.ps1). Only the tag controls the launcher's state. An empty line checks connectivity.

- `progress` resets the five-minute inactivity timer.
- `choice` suspends that timer during manual control.
- `stop` ends the session. `blocked` reports an action failure and exits with code 1.

The connection deadline at launch is 90 seconds. Terminal cancellation exits with code 130. [Manual control](../lua/adapters/Watch/08_manual.lua) clears the outstanding action and rechecks the current screen on F9. [The input filter](../lua/adapters/Watch/04_input.lua) allows hover and battle speed changes during automation.

The [screen fixture](../tests/watch/fixture.py) runs the assembled player in memory. [Receipt checks](../tests/watch/validation) compare observed actions with expected outcomes. The visible player writes no separate checkpoint or action journal.
