-- Run these read-only queries against a stage1-*.sqlite3 file.
-- The numbers of rows can change after a game update.
SELECT key,value FROM metadata ORDER BY key;

-- Rank 3 Prism forms, with ownership and the imprint transferred as a donor.
SELECT owner, name, symbol, faction, hp, attack, round(period,3) AS seconds,
       imprint_name AS donated, skill_name, choices AS awakening_pool_size
FROM prism ORDER BY owner;

-- Find ordinary donors for a specific max-level imprint.
SELECT i.id,i.name,i.donor_symbol,i.donor_grade,i.base_name,l.effect,l.stats
FROM imprint_sources i JOIN imprint_level l ON l.imprint=i.id
WHERE l.level=5 AND i.id IN ('majesty','timeless','volley','brace','overdrive','amplify');

-- Compare like-for-like preconditions. Success measures a payout step.
SELECT s.scenario, s.x2_cost, s.trials, s.blasts, s.direct, s.torch, s.nudged,
       round(100*s.rate,3) AS percent, round(100*s.wilson_low,3) AS low,
       round(100*s.wilson_high,3) AS high
FROM setup s
WHERE target='W' AND spin=1 AND release_before_reroll=0 AND prior_offset=0
ORDER BY s.scenario;
SELECT sc.scenario,c.id,c.name,c.effect FROM setup_core sc JOIN core c ON c.id=sc.core
WHERE sc.scenario IN ('reference','retained','hotW') ORDER BY sc.scenario,c.id;

-- The independent model and measured setups have different preconditions.
SELECT machine, target, cores, condition, cost, round(steps,6) AS modeled_steps,
       round(nudge_estimate,6) AS approx_nudge, round(units_if_x2_applies,6) AS hypothetical_units
FROM opening_model
WHERE condition='ordinary_held' AND machine='blast' AND target='W'
ORDER BY steps DESC LIMIT 10;

-- Distinguish actual combat totals from changes to the target HP limit.
SELECT treatment,mode,ticks,damage,skill_damage,net_loss,max_reduction,hp,
       healing,shield,kills,peak_allies,effects
FROM imprint_screen WHERE owner='W09' AND full_window AND mode='crowd'
ORDER BY treatment;
SELECT scenario, treatment, enemy, base_max_hp, starting_max_hp, base_attack, starting_attack
FROM boss_screen WHERE is_boss AND treatment IN ('majesty','none') AND wave>=100
ORDER BY wave,treatment;

-- An observed query does not prove effect activation.
SELECT s.owner,s.id AS first_choice,e.name,s.mode,s.level,s.stage,s.chosen,s.query_count,
       s.value_queries,s.damage,s.net_loss,s.healing,s.ally_change,s.hp,s.source_path
FROM awakening_screen s JOIN entity e ON e.kind='awakening' AND e.id=s.id
WHERE s.owner='W09' ORDER BY s.id,s.mode;

-- Prices only at purchase levels. Gear can raise effective levels separately.
SELECT i.id,i.name,l.level,l.price,l.effect,l.values_json
FROM item i JOIN item_level l ON l.item=i.id
WHERE l.is_purchasable_level AND i.id='01' ORDER BY l.level;

-- Quest windows were measured only through wave 310.
SELECT s.id,s.name,q.id,q.name,q.event,w.machine,w.first_wave,w.last_wave
FROM stone s JOIN stone_quest x ON x.stone=s.id JOIN quest q ON q.id=x.quest
JOIN quest_window w ON w.quest=q.id
WHERE 41 BETWEEN w.first_wave AND w.last_wave AND w.machine='blast'
ORDER BY s.id,q.id;

-- Scaled factors and unscaled preview values are different quantities.
SELECT wave,source,depth,door,gatekeeper,elite_count,boss_step,hp_multiplier,attack_multiplier,
       preview_hp,preview_dps,preview_kind,next_judgement,next_sudden_death
FROM wave WHERE wave IN (40,41,99,100,101,149,150,151,300,1000);

-- Follow namespaced IDs back to evidence or inspect raw parameters.
SELECT label,source_path,sampled FROM evidence WHERE kind='core' AND id='15' ORDER BY label;
SELECT kind,id,name,json_extract(definition,'$.runtime') AS runtime
FROM entity WHERE kind='skill' AND id='titans_gaze';
SELECT kind,id,name FROM entity WHERE id='W09' ORDER BY kind;
SELECT kind,id,name FROM entity WHERE kind='upgrade' AND name LIKE '%Limit%';

-- Start and settlement callbacks with no cherry-picking of the setup board.
SELECT scenario,machine,spin,prior_offset,x2_cost,trials,blasts,direct,torch,nudged,
       successes,round(100*rate,2) AS pct,round(100*wilson_low,2) AS lo,
       round(100*wilson_high,2) AS hi,weighted_steps,pre_blast
FROM spin_session WHERE target='W' ORDER BY prior_offset,spin,rate DESC;
SELECT s.scenario,c.id,c.name FROM session_core s JOIN core c ON c.id=s.core
WHERE s.scenario IN ('reference','torchReverse','hotSecond','tornHot') ORDER BY s.scenario,c.id;
SELECT remaining,free,x2,discount,gold,price,started,final_gold,final_free,final_remaining,next_base
FROM spin_charge WHERE x2 AND remaining=1 AND gold BETWEEN 199 AND 300
ORDER BY free,discount,gold;

-- Paired aura tests retain both application orders and both meters.
SELECT wave,imprint,first_owner,second_owner,first_level,second_level,first_damage,second_damage,
       base_hp,enemy_cap,final_hp,base_attack,enemy_attack
FROM aura_pair WHERE wave=100 AND first_level=5 AND second_level IN (0,3,5)
ORDER BY imprint,first_owner,second_level;
SELECT p.name,r.treatment,r.seraphs,r.deaths,r.returns,r.first_delay,r.first_hp,r.first_attack,
       r.next_delay,r.next_hp,r.next_attack
FROM revival_chain r JOIN prism p USING(owner)
WHERE r.seraphs=1 AND r.treatment IN ('revival','both')
ORDER BY r.first_delay,p.name,r.treatment;

-- Keep a guaranteed Prism grant separate from an ordinary high roll.
SELECT board,cores,multiplier,prior.roster_before_spin,paid_lines,base,bonus,summons,
       jackpot,special_step,prism_step,prism_symbol,guaranteed,rolled_prism
FROM payout prior WHERE experiment IN ('W9','W@1','JJJJJJJJJ','07 20 22/WJWWWWWWW','prior50')
ORDER BY experiment,multiplier;
SELECT p.phase,p.multiplier,count(*) AS trials,sum(jackpot) AS jackpots,sum(guaranteed) AS forced
FROM payout p WHERE phase IN ('nudge','torch') GROUP BY p.phase,p.multiplier;

-- Study one owner from the draw through its conditional lookups.
SELECT owner,name,size,desired,expected,at_least_two,all_three
FROM awakening_targets WHERE owner='W09' AND desired IN (2,3);
SELECT first,second,third FROM awakening_sets WHERE owner='W09' AND first='W01' LIMIT 10;
SELECT * FROM awakening_lookups WHERE owner='W09' ORDER BY candidate;
SELECT candidate,count(*) AS unobserved_owners FROM awakening_lookups
WHERE observed_modes=0 GROUP BY candidate ORDER BY unobserved_owners DESC;
SELECT kind,id,method,literal FROM method_reference WHERE kind='awakening' AND id='W17';
SELECT owner,candidate,metric,control,selected,delta FROM awakening_metric
WHERE candidate IN ('A02','J14','H20','H22','W17') AND delta!=0 ORDER BY owner,candidate,metric;

-- Follow wave-end income through the next charges, donor order and low-balance quest.
SELECT wave,seconds,deaths,earned,grant_gold,essence FROM wave_payment
WHERE victory AND wave=41 AND credits=0 ORDER BY seconds,deaths;
SELECT sample,credits_at_start,x2,spin,price,gold_before,started,gold_after FROM next_spin
WHERE carry=0 AND credits_at_start IN (0,3) ORDER BY sample,spin;
SELECT * FROM donor_order WHERE first_donor IN ('Joker','W') AND second_donor='M';
SELECT * FROM low_balance_quest WHERE started AND planned_win AND final_gold BETWEEN 199 AND 201;

-- Choice order and per-deal inclusion probabilities before any cores are held.
SELECT w.selection,spins,cumulative,common,uncommon,rare,legendary,c.name,base,rate_up,rate_up_guaranteed
FROM core_window w JOIN core_offer o USING(selection) JOIN core c ON o.core=c.id
WHERE o.machine='nudge' AND c.id IN ('15','22','27','39') ORDER BY w.selection,c.id;
SELECT scenario,cores,guaranteed,rate_up,zero_redraws,two_redraws
FROM bundle_odds WHERE rate_up='' OR best_pair ORDER BY scenario,two_redraws DESC;
SELECT wave,sold_out,common,uncommon,rare,legendary,empty FROM shop_pool WHERE wave=41 ORDER BY capped_items;
SELECT i.name,o.first_wave,o.chance FROM shop_offer o JOIN item i ON i.id=o.item
WHERE i.id IN ('01','54') ORDER BY i.name,first_wave;
SELECT sample,shop,attempt,success,price_paid,balance,free_left,next_price FROM reroll
WHERE initial_essence=20 AND free_at_start=2-shop ORDER BY sample,attempt;
SELECT machine,scenario,trials,observed,predicted,observed-predicted AS gap
FROM offer_sample ORDER BY abs(observed-predicted) DESC;
SELECT * FROM core_eligibility WHERE available IN ('CURL','base','CUR','CUL');
SELECT admitted,crossed_wave,previous_paid,previous_win,variant,quote,charged,retained,forced_count
FROM leaf_charge WHERE x2=0 AND previous_paid AND NOT previous_win AND crossed_wave ORDER BY variant,admitted;

-- One row per W41 attempt family. Include failed setups in every denominator.
SELECT scenario, target, spin, prior_offset, x2_cost, successes, trials,
       round(100.0*guaranteed/trials,3) AS forced_per_100_attempts,
       round(mean_left,2) AS gold_remaining, round(per_thousand,4) AS forced_per_1000_w41_gold
FROM funded_session ORDER BY target, prior_offset, spin, scenario;

-- The price columns exclude X2. A Blast win and an initial line have distinct effects.
SELECT * FROM funded_price WHERE scenario IN ('hotClock','hotTooth','leafCandle','leafHot')
ORDER BY scenario, setup, blast;

-- Guaranteed grants versus incidental rolls on the same payout.
SELECT scenario, phase, sum(occurrences) AS successes, sum(occurrences*guaranteed) AS forced,
       sum(occurrences*(target_prisms-guaranteed)) AS more_targets_on_hit
FROM funded_grant GROUP BY scenario, phase ORDER BY scenario, phase;

-- Retain the hand, discard a Legendary and use the open slot.
SELECT scenario,started_with,rate_up,last_choice,countdown,round(100*two_redraws,4) AS pct_complete
FROM core_path WHERE last_choice IN (8,10,12,14) AND started_with!=scenario
ORDER BY machine,started_with,scenario,last_choice;
SELECT r.machine,r.name,r.rarity,r.refund,r.granted,r.wait_spins
FROM removal r WHERE r.rarity='L' ORDER BY r.machine,r.name;
SELECT s.step,s.action,s.choice_count,s.wait_spins,s.balance,s.pending,s.deferred,s.owned,s.hand
FROM core_transaction t JOIN core_step s USING(sample)
WHERE t.machine='nudge' AND t.action='replace' AND t.removed='22' ORDER BY s.step;

-- Compare fresh purchases and upgrades at full inventory. spent < 0 means a refund.
SELECT item,action,outcome,prior_level,spent,cash,after_cash,capacity
FROM item_trade WHERE item='01' AND prior_count=capacity AND discount_available;
SELECT item,action,outcome,spent,used,refund_rate,after_cash FROM item_trade
WHERE operation='cycle' AND item IN ('01','11','44') AND action='delete';
SELECT * FROM admission WHERE interest_cap=50 AND gold=250 AND chalice=300;
SELECT * FROM roster_capacity WHERE bonus=3 AND bodies=7;

-- Status timing. A weaker source can replace Poison while preserving the elapsed timer.
SELECT t.seed,t.start_tick,t.contact_tick,t.timer_after,p.pulse,p.elapsed_ticks,p.level,p.incoming,p.hp_loss
FROM poison_trial t JOIN poison_pulse p USING(scenario,seed)
WHERE t.scenario='100/5/1/37' AND t.owner_after=2 ORDER BY t.seed,p.pulse;
SELECT wave,max_hp,wave_scale,expected_first FROM poison_case WHERE level=5 AND next_level=0 ORDER BY wave;

-- Compare the same four teams and the number of matched enemies at every level-100 wave.
SELECT wave,level,count(*) AS all_seeds,sum(same_spawns) AS matched,
       sum(baseline) AS baseline,sum(majesty) AS majesty,sum(poison) AS poison,sum(combined) AS both,
       avg(interaction) FILTER (WHERE same_spawns) AS interaction_matched
FROM field_pair GROUP BY wave,level ORDER BY wave,level;
SELECT c.team,wave,level,wins,trials,median_duration,leaks,overtime,donors,list_essence
FROM field_case c JOIN formation f USING(team)
WHERE wave IN (100,200) ORDER BY wave,level,c.team;
SELECT team,symbol,grade,imprint,copies FROM formation_donor WHERE team IN ('oneAura','soulTeam','lowGrade');
SELECT scenario,seed,occupied,peak_allies,actor_deaths,all_deaths,base_hp,outcome
FROM field_trial WHERE scenario='soulTeam/200/500';
SELECT a.seed,a.owner,f.name,a.first,a.second,a.third,a.kills,a.deaths,a.healed,a.damage
FROM field_actor a JOIN form f ON a.owner=f.owner WHERE a.scenario='joint/100/100' ORDER BY a.seed,a.position;
SELECT seed,enemy,base_hp,initial_hp,final_hp,poison_tick,elites
FROM field_enemy WHERE scenario='joint/100/100' ORDER BY seed,spawn;
-- How many donors does one path need? Costs exclude the recipient.
SELECT mode, donors, donor_grades, rank2, rank3, first_pick, second_pick, third_pick,
       five_level, five_rank, final_level, hp
FROM prism_progress WHERE owner='W09' ORDER BY donors, mode;

-- Bonus versus ordinary core choices on a ready or partially spent countdown.
SELECT * FROM door_grant WHERE reward='core' AND wave IN (40,80)
ORDER BY wave,action,delay;

-- An unfinished B or A quest changes which rewards can appear.
SELECT wave, picks, gold, essence, empty_panel, unfinished_panel, core_shown, trials
FROM door_pool WHERE wave<=100 ORDER BY wave;

-- Hold other cumulative tiers fixed and vary only the Prism research tier.
SELECT * FROM grade_research WHERE rare_tier=3 AND legendary_tier=3 AND advanced_tier=3
ORDER BY prism_tier;

-- A changed runtime setting can precede the first hit. Requests and observed
-- HP / shields stay in separate metrics. Use both controls for S12.
SELECT owner, candidate, channel, metric, control, selected, delta
FROM awakening_change
WHERE (candidate = 'D06' AND owner = 'D01' AND metric IN ('sum500','single500','changed499'))
   OR (candidate IN ('A23','A24','D19','M27','M28','S12') AND
       metric IN ('strikes','revivalShield','delay','maxHP','fireball','firstRequest'))
ORDER BY candidate, owner, channel, metric;

SELECT count(*) AS candidates, sum(owners) AS owner_choices, sum(contrasted) AS with_observed_change
FROM awakening_coverage;

-- Review the target and damage changes in the controlled skill executions.
SELECT owner,candidate,metric,control,selected FROM awakening_change WHERE channel='delivery'
  AND metric IN ('firstDamage','firstTarget','healing','heals','slots','ratio','copies','members',
                 'shared','swords','wards','charge','aspd','cage','duration','hits','refilledBy123')
ORDER BY candidate,metric;

-- A20. Each + is a connected projectile and each - is a miss.
SELECT * FROM rain_pair ORDER BY near,immune,spacing,released;
SELECT scene,arm,arrow,initial,final,aim,landing,knocked,struck,start_x,end_x
FROM rain_arrow WHERE scene='3/false/6/released' ORDER BY arm,arrow;

-- Compare the actual menu with the synthetic reservation receiver.
SELECT s.id, s.name, s.grade, p.price, p.received_slot,
       COUNT(o.roll) AS displayed_in_256_rolls
FROM stone s JOIN stand_payment p ON p.stone=s.id AND p.scenario='exact'
LEFT JOIN stand_offer o ON o.stone=s.id AND o.show_menu=1 AND o.profile='full'
GROUP BY s.id ORDER BY s.id;

-- Successful redemptions at zero gold and zero normal spins.
SELECT s.name, u.actor_count, a.position, a.symbol, a.grade, a.rank, a.level, u.follow_started
FROM stone_use u JOIN stone s ON s.id=u.stone JOIN stone_actor a USING(stone,scenario)
WHERE u.scenario='spent' ORDER BY s.id, a.position;

-- Follow one completed card across a boss win and an ordinary win.
SELECT wave, position, ready_next, used_late, offered_wave_after, source_path FROM quest_refresh
WHERE scenario='complete' AND wave IN (40,41) AND position=3 ORDER BY wave;

-- Which quests conflict with S04 independently of their appearance window?
SELECT q.id, q.name FROM quest_conflict c JOIN quest q ON q.id=c.other
WHERE c.quest='S04' AND c.other<>c.quest ORDER BY q.id;

-- Single-target conditional acquisition. Each row assumes one target at a time.
SELECT f.owner,f.name,e.name AS trait,round(100*c.spawn,3) AS at_spawn,
       round(100*c.second,3) AS at_rank_2,round(100*c.third_any,3) AS at_rank_3,
       round(100*c.obtainable,3) AS by_rank_3,round(100*c.last_variant,3) AS final_value,
       round(100.0*s.obtainable/s.n,3) AS measured
FROM trait_chance c JOIN form f ON f.owner=c.owner
JOIN entity e ON e.kind='trait' AND e.id=c.trait
LEFT JOIN trait_sample s ON s.profile=c.profile AND s.trait=c.trait AND s.owner=c.owner
WHERE c.profile='full' AND f.grade='prism' AND c.trait IN ('22','32')
ORDER BY f.owner,c.trait;

-- Each sequence starts once with synthetic full research and map 44.
-- A terminal loss on W40 is not survival through W40. Never count the
-- granted W39 or empty team controls as a strategy trial.
SELECT * FROM journey_summary ORDER BY policy;

-- A seed points to one sequence and may give different draws across launches.
SELECT wave, hp, hp_left, gold, entry_gold, interest, battle_income, gold_left,
       essence, shop_cost, essence_left, draws, paid, refused, slots, bodies,
       reserved, redeemed, new_prism, prism, level, door
FROM journey_wave WHERE run='mixed/137' ORDER BY wave;

-- Watch one body from its grant through combat and a possible transfer.
SELECT s.run,s.actor,s.origin,s.grade,s.wave AS received,
       count(b.wave) AS battles,max(b.level) AS peak_level,max(b.maxed) AS fully_imprinted,
       t.wave AS given_up,t.receiver,t.from_held,t.converted,t.net_gain
FROM journey_source s
LEFT JOIN journey_body b USING(run,actor)
LEFT JOIN journey_transfer t ON t.run=s.run AND t.donor=s.actor
WHERE s.run='mixed/137' GROUP BY s.run,s.actor ORDER BY s.actor;

-- Distinguish an occupied-slot warning, a price refusal and a paid blank.
SELECT w.wave,d.position,d.slots,d.allowed,d.charge,d.assist,d.grid_before,
       d.grid_after,d.fixed_json,d.joined,d.guaranteed
FROM journey_wave w JOIN journey_draw d USING(run,wave)
WHERE w.run='mixed/137' AND (d.allowed=0 OR d.joined=0 OR d.guaranteed>0)
ORDER BY w.wave,d.position;

-- How much of the planned eight was reachable before a terminal loss?
SELECT policy,best_set,count(*) AS sequences,round(avg(survived),2) AS survived
FROM journey_run WHERE fixture='from_start' GROUP BY policy,best_set ORDER BY policy,best_set;

-- The guaranteed W39 hand is supplied, the W40 door uses the native grant.
SELECT wave,selection,origin,initial_essence,cost,grant_id,replaced,next_countdown,held_json
FROM journey_choice WHERE run='control/611' ORDER BY selection;
SELECT scenario,grid,paid,bodies,forced_prism,entry_slots,actors,blocked_next,fixed_json
FROM donor_carry ORDER BY scenario;

-- Inheriting the value of a held imprint does not copy it to the recipient.
SELECT case_id,position AS held_level,signature AS received,from_donor,from_held,net_gain
FROM inherit_test WHERE family='chains' AND case_id IN ('brace','shrink','earthquake','majesty')
ORDER BY case_id,position;

SELECT profile,handler,stored_wave,prior_cycle,new_cycle,pending,refresh,wave_argument,cost
FROM shop_refresh WHERE stored_wave IN (0,2,3,4) AND pending=1 ORDER BY profile,handler,sample;
SELECT flag,wave_spawn,count(*) AS cases,sum(credited) AS meter_kills,sum(amount) AS coins
FROM bounty_receipt WHERE hp<=0 GROUP BY flag,wave_spawn ORDER BY flag,wave_spawn;

-- The Comeback Lever wins at generation. Three fixed cells can erase the win.
SELECT * FROM comeback_summary ORDER BY pending,scenario;
SELECT generated,rule_cells,revealed,initial_lines,final_lines,source_path
FROM comeback_draw WHERE profile='full' AND wave=41 AND scenario='bloodline'
  AND pending AND initial_lines>0 AND final_lines=0 ORDER BY seed LIMIT 10;
SELECT code,turn,lines,at_reveal,at_delivery FROM reveal_credit WHERE profile='full'
  AND mirror AND NOT free AND code IN ('WWAAMWHDW','WWWWWWWWA','WWWWWWWWW')
ORDER BY code,turn;

-- Show the exact payout phase when one draw supplied multiple Prisms.
SELECT d.run,d.wave,d.position,d.prism,d.guaranteed,b.generated,b.overlaid,b.pending,b.visible,
       s.phase,s.board,s.units,s.guaranteed AS forced_in_phase
FROM journey_draw d JOIN journey_board b USING(run,wave,position)
JOIN journey_stage s USING(run,wave,position)
WHERE d.prism>=2 AND s.prism>0 ORDER BY d.run,d.wave,d.position,s.seq;

-- Loss settlement if Echo Mirror is acquired after the first spin.
SELECT column_id, first_free,ending,assisted,count(*) AS setups,
       sum(on_next) AS prior_at_next, sum(on_reveal) AS new_on_second, sum(on_entry) AS prior_at_entry
FROM echo_test WHERE ownership='late' AND grid='DSWSDWSHS'
GROUP BY column_id,first_free,ending,assisted;

-- Compare one branch and wave. Relative outcomes refer to four-slot Prism.
SELECT owner,arm,tests,wins,censored,lost_bases,contacts,bodies,matched,better,worse
FROM grade_summary WHERE branch='W1' AND level=31 AND wave=40
ORDER BY arm;
SELECT plan,grade,bodies,contacts,hp,atk,slot_levels_json FROM grade_plan WHERE arm='majesty1';

-- The supply ceiling may include allies that carried the fight. The
-- transfer ceiling only counts bodies actually directed to this recipient.
SELECT run, actor, symbol, received, deployments, transfers, supply_bound,
       fed_bound, peak, ending, displaced, first_field, outcome
FROM prism_growth ORDER BY peak DESC, received, run, actor;

-- Follow the signatures available to a particular recipient.
SELECT run, actor, signature, available, transferred,
       min(available,5) - min(transferred,5) AS unallocated
FROM prism_material WHERE available >= 5 ORDER BY run, actor, available DESC, signature;

-- Primary skills with no ordinary transition or positive actor meter in this scene.
-- The follow-up tests can reveal conditional behavior.
SELECT skill, code, activation, group_ticks, condition, condition_damage,
       condition_healing, peak_allies, hp_gains, cooldown_gains
FROM skill_evidence
WHERE entries=0 AND cooldown_drops=0 AND skill_damage=0 AND healing=0
ORDER BY skill;

-- All recipients of a spin compete for the same candidates. Compare
-- shared supply while all are retained to actual joint deployment.
SELECT run, wave, position, size, guaranteed, actors, retire_wave, fields,
       shared_bound, 25*size-shared_bound AS deficit, best_field, completed_wave
FROM prism_group ORDER BY deficit, fields DESC, run;

SELECT phase, jackpot, doubled, guaranteed, count(*) AS bodies
FROM prism_payout GROUP BY phase, jackpot, doubled, guaranteed;

-- Opportunity to repeat the saved-donor plan, with actual card timing.
SELECT * FROM journey_opportunity ORDER BY policy;
SELECT run, wave, position, symbol, held_json, consumed, paid, jokers, targeted
FROM journey_window WHERE ready AND doubled
ORDER BY targeted DESC, run, wave LIMIT 20;

-- Repeat the comparison with separate starting labels.
SELECT * FROM field_layout;
SELECT * FROM journey_by_panel ORDER BY panel, through_40 DESC, mean_survived DESC;
SELECT j.run, j.baseline, first_difference, matched, best_field, baseline_field,
       j.survived, baseline_survived
FROM journey_training AS j WHERE j.first_prism IS NOT NULL OR j.baseline_prism IS NOT NULL
ORDER BY matched DESC, j.run;

-- Only the recorded rows describe observed choices. Keep the two scopes separate.
SELECT * FROM allocation_summary ORDER BY kind, method;
SELECT example, donors, budget, method, final_field, displaced, conversion_lv
FROM allocation JOIN allocation_rule USING(example)
WHERE kind='group' AND first_wave IS NOT NULL ORDER BY example, method;

-- Versatile, gear-tier manuals, and current vs maximum health.
SELECT code, traits, hp, maximum, deficit, attack, period, ticks
FROM manual_case WHERE levels='444444' AND code='A/prism/3.1.1' AND reversed=0 ORDER BY traits;
SELECT code, admitted, mounted, tower_hp, original_range, mounted_range
FROM watchtower WHERE treatment='gear' AND eligible ORDER BY code;
SELECT skill, layout, enemies, sum(bonus_hits) AS contacts, sum(credited) AS damage
FROM bloom_delivery WHERE level>0 GROUP BY skill, layout, enemies ORDER BY skill, layout, enemies;
SELECT sample, roster, hp, attack FROM golem WHERE sample LIKE 'contrast/%';
SELECT sample, position, event, hp, shield, budget, held, golem_hp, second_actor, third_actor
FROM shield_step WHERE sample IN ('base/1/24','poison/1/60','secondary/1/60')
ORDER BY sample, position;

-- An attempted heal or a launch can exceed the amount that reaches an ally.
SELECT skill, treatment, launches, deliveries, heals, healed FROM support_cast ORDER BY skill, treatment;
SELECT sample, tick, target, attempted, actual FROM support_event WHERE actual<attempted;
SELECT sample, position, tick, slot, name, hp, attack
FROM undead_reinforcement WHERE mask=7 ORDER BY sample, position;

-- A matching picture can have another origin on the reel.
SELECT timing, reel, sum(fixed), sum(visible), sum(aligned), sum(coincident)
FROM hammer_stop WHERE treatment='assisted' GROUP BY timing, reel ORDER BY timing, reel;
SELECT grid, requested, actual, copies, guaranteed, promoted, rolled, extra_probability
FROM golden_draw WHERE grid='WJWWWWWWW' AND copies=2 AND seed=223 AND pity='base' ORDER BY requested;
SELECT step, line, copy, forced, golden, grin, candidates, final_grade, prism_source, since_legendary
FROM golden_unit WHERE sample='WJWWWWWWW/2/base/5/223' ORDER BY position;

-- A direct target jackpot is one component of an attempt. All rows here
-- assume Seal, X2 and exact prior counters. No assist has been used yet.
SELECT phase,cores,round(direct*100,4) AS hit_pct,round(mean_prisms*100,3) AS prisms_per_100,
       round(third*100,4) AS third_pct,round(two_receivers,2) AS levels_given_jackpot
FROM direct_jackpot WHERE frontier ORDER BY phase,cores;

-- Equal weights across 30 possible offsets. Retain the first ten by the
-- shared ceiling per *prepared draw*, including zeros on misses.
SELECT cores,direct,mean_prisms,mean_levels,third,frontier
FROM jackpot_cycle ORDER BY mean_levels DESC,cores LIMIT 10;

-- Consequences of changing one slot. Hold the other seven constant.
SELECT a.phase,a.cores,b.cores,a.direct,b.direct,a.two_receivers,b.two_receivers
FROM direct_jackpot a JOIN direct_jackpot b ON a.phase=b.phase
WHERE a.cores='04+07+12+13+14+15+19+22' AND b.cores='04+07+12+14+15+19+22+23';

-- Order of actual grants, including extras and counter resets.
SELECT position,step,symbol,grade,forced,golden,grin,since_rare,since_legendary
FROM jackpot_grant WHERE sample='WJWWWWWWW/full/2' ORDER BY position;

-- The panel column determines what a case or a change means.
SELECT * FROM coverage_summary ORDER BY kind;
SELECT e.kind, e.id, e.name, c.panel, c.cases, c.changed, c.targeted, c.flags
FROM coverage c JOIN entity e USING(kind, id)
WHERE json_array_length(c.flags)>0 AND c.kind IN ('skill','item','trait','imprint')
ORDER BY e.kind, e.id;
SELECT imprint, scene, level, count(*) AS tests, sum(changed), sum(control), sum(loss)
FROM unbound_screen GROUP BY imprint, scene, level ORDER BY imprint, scene, level;

-- Trace the first absorption that changed the pending request.
SELECT run, wave, phase, victim, symbol, pending_before, pending_after, origin, reserved
FROM journey_seal WHERE triggered OR delivered ORDER BY run, seq LIMIT 50;
SELECT policy, fixed, ready, delivered, attributed, attributed_bet, attributed_pairs, other_source
FROM journey_opportunity ORDER BY attributed_pairs DESC, policy;

-- Five copies of Majesty, identical teammates and equal absorption level.
SELECT team,split,wave,prism,legendary,copies,trials,victories,leaks,round(mean_hp,2) AS hp
FROM trio_test WHERE split IS NOT NULL AND prism=5 ORDER BY wave,victories DESC,team;

-- A paired change can alter the enemy stream. Read both matching counts.
SELECT p.sample,p.reference,p.stronger,p.weaker,p.tied,p.same_enemies,p.same_choices
FROM trio_pair p JOIN trio_test t ON t.sample=p.sample
WHERE t.wave=150 AND p.comparison='without Majesty' ORDER BY p.sample;
SELECT gear,wave,control,majesty,revival,both_effects,net,trials,same_enemies
FROM trio_interaction ORDER BY wave,gear;

-- The same private input index is paired only within a panel.
SELECT arm, target, banned, trials, hits, round(100*rate,3) AS observed_pct,
       round(100*predicted,3) AS model_pct, identical, gained, lost
FROM draw_input WHERE panel='ban' AND target='W' ORDER BY predicted, arm;
SELECT wait_frames, hits, both, gained, lost, neither, identical, discordance_p
FROM draw_input WHERE panel='delay' ORDER BY wait_frames;
SELECT arm, same_generated, same_fixed, same_pending, same_prisms, lua_calls, love_calls
FROM draw_control ORDER BY arm;
SELECT wave, setup, actions, formation, combat, restock, door
FROM journey_calls WHERE run='reference/137' ORDER BY wave;

-- Whole-grid control. The all-Joker mask receives no forced ordinary unit.
SELECT copies, grid='JJJJJJJJJ' AS all_joker, count(*) AS masks, sum(guaranteed) AS forced,
       sum(other_prisms) AS additional, sum(supplements) AS extras
FROM jackpot_mask WHERE treatment='full' GROUP BY copies, all_joker ORDER BY copies, all_joker;

-- Each supplied donor keeps its original signature when feeding another unit.
SELECT carried, count(*) AS forms, count(DISTINCT signature) AS sources,
       sum(signature<>granted) AS different, min(gained) AS min_gain, max(gained) AS max_gain
FROM donation GROUP BY carried;
SELECT raw, level, damage FROM fortify_contact WHERE raw IN (1,9,25,100) ORDER BY raw,level;
SELECT skill, sum(began) AS casts, sum(hit) AS hit_trials, sum(change_json<>'{}') AS changed
FROM amplify_area GROUP BY skill;

-- Compare entry clocks and wipeout on the measured Stage 1 field.
SELECT hz, wave, mode, entry_tick, first_hit, first_hurt, enemy
FROM entry_clock WHERE wave IN (1,5,10) AND mode IN ('native','original') ORDER BY wave,hz,mode;
SELECT kind,hz,delay,last_death,first_leak,zero_tick,ended_tick
FROM wipe_case WHERE wave=5 ORDER BY kind,hz,delay;
SELECT kind,gap,first_tick,peak,direct,skills,other,damage
FROM enemy_contact ORDER BY kind,gap;

-- Conditional traits and ranged block charges.
SELECT trait, wave, arrangement, variant, starting_atk, ending_atk, hits, dealt
FROM trait_trigger WHERE variant IN (0,5) AND wave IN (1,5,10) ORDER BY trait,wave,arrangement,variant;
SELECT level, symbol, enemy, sum(blocked) AS prevented, sum(lost) AS hp_lost
FROM cloak_contact WHERE level=4 GROUP BY level,symbol,enemy ORDER BY symbol,enemy;

-- A rejected spin, a free preparation and the next wave.
SELECT sample,position,wave,kind,donor,before_symbol,after_symbol,accepted,cash,forced,symbol
FROM seal_control WHERE sample IN ('Joker/A/retry/none','W/A/poor/none','W/A/free/none','W/A/idle/none')
ORDER BY sample,position;
