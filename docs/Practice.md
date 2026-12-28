# Local Stage 1 practice

Practice runs the installed game's own update loop in a dedicated process. It opens the normal title first and requests an unlocked Stage 1 Endless session. It uses the active research, starting resources, machine, ordinary draws, and map. No archived W1 path is played back into the game. Practice records remain separate from the [expedition results](../output/stage1-27477013/expeditions/Results.md).

## Decision rules

| `-PracticePolicy` | Early decisions | Later allocation |
|---|---|---|
| `pivot` (default) | Hammer | [Pivot](../lua/policy/Pivot/10_route.lua) |
| `vanguard` | [Vanguard](policy/Vanguard.md), including the Nudge core order | Original Hammer routing |
| `vanguardpivot` | Vanguard | Pivot |
| `endurance` | Vanguard with reserved gear slots | Pivot with earlier Overlord 3 and host selection |

The two Vanguard modes load only the checked roster data and pure decisions. They keep a record of the current wave, available gear, the rank-two class chosen for each body, and the previous encounter's paid fighters at settlement. A loss, any base HP drop or the death of at least half the paid actors increases the priority of immediate survival on the next wave. Recruits and temporary summons do not enter this calculation.

The journal records the displayed hand and observed traits before a hire or promotion. Classes come from the selected branch. The replay recomputes the branch, hire, shop purchase, spin plan, intake, imprint yield and battle roles. It reads the actual Hammer availability and pending Bloodline Seal before checking X2. Archival sessions without a policy field use the original Pivot rules.

New sessions record `admission=1`. A boss follower can leave on its scheduled boss wave between preparation and the first battle update. The adapter compares the actual entry IDs with the remaining roster and checks each actor's symbol before assigning deaths to paid fighters. The audit checks follower identities again at wave close and at the next admission. Earlier journals lack this evidence and keep their original verification rules.

## Evidence and scope

The [three-wave integration check](../output/stage1-27477013/experiments/practice-27477013-df39039199fe/practice.json) reached W3 with all victories at 7 HP. It records Nudge, eight paid slots, two free core rerolls and Prism unlocked. The 33 accepted transactions include seven spins, three Nudges, five intakes, one promotion and one purchase. The Python audit validates transaction order and receipts. The LuaJIT check recomputes supported choices from recorded observations. These checks do not re-simulate the battles or prove that arbitrary future offers will work.

A [longer practice run](../output/stage1-27477013/experiments/practice-27477013-a44f929ab285/practice.json) reached W15 on Nudge. All 157 requests settled, including two Stone spins and one awakening using the displayed choices. The Judgement loss took HP from 7 to 0. The deployment had one level 51 Cannoneer and four level 1 characters. Hammer was absent. This is evidence for a weak early field and a working defeat path. It provides no proof of a successful late transition.

The [Vanguard and Pivot integration run](../output/stage1-27477013/experiments/practice-27477013-7f7bb519b530/practice.json) won W1–25 at 7 HP without shield use. All 342 requests settled. These included 75 spins, four Stone spins, 18 Nudges, 106 intakes, 20 promotions, four awakenings and six purchases. The independent Lua check replayed the choices through W25. This run used the callback driver with a maximum batch size of 90.

The [W151 follow-up](../output/stage1-27477013/experiments/practice-27477013-abf136dc33c5/practice.json) won 151 consecutive waves at 7 HP without shield use on the active Nudge profile. Four followers remained at W151. The journal contains 3,908 accepted requests with no stale or unresolved actions. These include 457 spins, 137 Nudges, 23 Stone spins, 2,433 intakes, 32 promotions, eight awakenings, 22 purchases, 12 door selections and a core replacement. The callback driver took 242.23 seconds with up to 90 updates per frame. The Python audit and LuaJIT decision replay cover the entire session. This time applies only to the batched driver. The [visible launcher](research/Speed.md) has a separate update budget and speed target.

An Endless door can use the same modal as an awakening. The modal has a Boolean door flag. The game stores the actual cards on the Endless offer. Check the flag first, read those cards and wait for resolution before looking for an awakening. The live W151 test exercised this distinction.

Earlier development checks stopped on the initial stage assertion, the shop section, a pending paid spin, a zero-price spin or an open awakening modal. The adapter now distinguishes the first actual rotation from the old checked result, and reads the active awakening hand. Core 31 can make a regular spin cost zero without granting a credit. Check the paid counter, credits, regular slots and Gold separately. The W25 integration run did not exercise this particular offer. Interrupted checks remain diagnostics outside all outcome tables.

The local capture uses a temporary, pinned Lovely loader. It checks that the game is closed and the loader path is empty, starts through Steam, and removes only its own DLL after the process quits. The practice process suppresses normal save writes and checkpoints, switches the filesystem identity after reading settings, and mutes run reports, defeat recording and achievement callbacks. No score or public run is requested. Ordinary unguarded title exits during earlier simulator development changed both fallback file hashes. The saved data was never opened for analysis. The dedicated launch guard also protects subsequent standalone simulations from the title's save-on-exit behavior. These are application-level protections.

## Run locally

Use a clean game directory and running Steam. The mode does not attach to a process already in progress. Use a new destination for every invocation. Default to a zero-action title check. A positive horizon starts a fresh practice session.

```powershell
$dest = Join-Path $env:TEMP ("autobound-practice-" + [guid]::NewGuid().ToString("N"))
.\scripts\Capture.ps1 -Study practice -PracticeWaves 3 -PracticeSteps 60 -OutDir $dest -TimeoutSeconds 180
Get-Content -Raw (Join-Path $dest 'practice.json')
```

* Use `-AssembleOnly` for a preflight without launching Steam.
* With `-PracticeSteps 1`, each rendered frame uses the original delta. Values from 2 to 120 allow that many updates of 1/60 s before the next draw, with a 35 ms wall budget. A batch size is an upper bound. It cannot guarantee a wall-clock speed or identical RNG.
* The loop can service a stop request every 20 frames. Create `capture\mods\stop.txt` in this session's destination. The capture script closes the session and retains diagnostics. An interrupted action stays unresolved. Starting another practice session always begins at the title.
* The policy invokes Lua handlers without desktop input. Some commands use a temporary hit-test binding for the selected shop or core action. The driver changes displayed sections, manages resolved modals and places paid actors within the roster area. It waits for the game's own charges, outcomes and battle receipts. Each request is logged before dispatch. A rejected or ambiguous action stops the run.
* The raw journal in `capture\mods\practice.jsonl` is the timeline. Inspect `practice.json` for suppression counts, chosen settings and completed waves. Recheck with `python -B -m autobound practice $dest`. Use `--archive` to keep private evidence alongside the other experiments. A paused or operator-stopped check returns a nonzero exit code.
