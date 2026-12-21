-- AutoBound offline index. Text IDs retain leading zeros and a category.
-- source_path is relative to the catalog or mechanics snapshot, then a JSON pointer.
PRAGMA foreign_keys=ON;
PRAGMA user_version=11;

CREATE TABLE metadata (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
CREATE TABLE entity (
    kind TEXT NOT NULL,
    id TEXT NOT NULL,
    name TEXT NOT NULL,
    definition TEXT NOT NULL CHECK(json_valid(definition)),
    PRIMARY KEY(kind, id)
);
CREATE INDEX entity_name ON entity(name COLLATE NOCASE);
CREATE TABLE trio_test (
    sample TEXT PRIMARY KEY, team TEXT, wave INTEGER, copies INTEGER, prism INTEGER,
    legendary INTEGER, rare INTEGER, essence INTEGER, actors_json TEXT, imprints_json TEXT,
    split TEXT, gear_json TEXT, trials INTEGER, victories INTEGER, leaks INTEGER, mean_hp REAL,
    median_seconds REAL, source_path TEXT UNIQUE,
    CHECK(prism+legendary+rare<=copies AND victories<=trials AND leaks<=trials)
);
CREATE TABLE trio_trial (
    sample TEXT REFERENCES trio_test, seed INTEGER, result TEXT, deaths INTEGER, damage REAL,
    kills INTEGER, ticks INTEGER, leaked INTEGER, base_hp REAL, source_path TEXT UNIQUE,
    PRIMARY KEY(sample, seed)
);
CREATE TABLE trio_pair (
    sample TEXT REFERENCES trio_test, reference TEXT REFERENCES trio_test, comparison TEXT,
    stronger INTEGER, weaker INTEGER, tied INTEGER, same_enemies INTEGER, same_choices INTEGER,
    source_path TEXT UNIQUE, PRIMARY KEY(sample,comparison)
);
CREATE TABLE trio_interaction (
    gear TEXT, wave INTEGER, control INTEGER, majesty INTEGER, revival INTEGER, both_effects INTEGER,
    net INTEGER, trials INTEGER, same_enemies INTEGER, source_path TEXT UNIQUE,
    PRIMARY KEY(gear,wave), CHECK(net=both_effects-majesty-revival+control)
);
CREATE TABLE entry_clock (
    sample TEXT PRIMARY KEY, wave INTEGER, template INTEGER, mode TEXT, hz INTEGER,
    entry_tick INTEGER, first_hit INTEGER, first_hurt INTEGER, enemy TEXT,
    actor_x INTEGER, actor_y INTEGER, source_path TEXT NOT NULL UNIQUE
);
CREATE TABLE wipe_case (
    sample TEXT PRIMARY KEY, wave INTEGER, kind TEXT, hz INTEGER, delay REAL, sudden INTEGER,
    entry_tick INTEGER, last_death INTEGER, first_leak INTEGER, zero_tick INTEGER,
    ended_tick INTEGER, victory INTEGER, base_hp INTEGER, source_path TEXT NOT NULL UNIQUE
);
CREATE TABLE enemy_contact (
    kind TEXT, gap INTEGER, first_tick INTEGER, peak INTEGER, spawns INTEGER,
    direct INTEGER, skills INTEGER, other INTEGER, damage INTEGER, source_path TEXT NOT NULL UNIQUE,
    PRIMARY KEY(kind,gap)
);
CREATE TABLE enemy_hit (
    kind TEXT, gap INTEGER, hit INTEGER, tick INTEGER, actor TEXT, channel TEXT, missile INTEGER, damage INTEGER,
    source_path TEXT NOT NULL UNIQUE, PRIMARY KEY(kind,gap,hit),
    FOREIGN KEY(kind,gap) REFERENCES enemy_contact
);
CREATE TABLE draw_control (
    arm TEXT PRIMARY KEY, trials INTEGER, same_generated INTEGER, same_fixed INTEGER,
    same_pending INTEGER, same_visible INTEGER, same_received INTEGER, same_prisms INTEGER,
    same_guarantees INTEGER, same_counts INTEGER, love_calls INTEGER, lua_calls INTEGER, hits INTEGER,
    phases TEXT CHECK(json_valid(phases)), source_path TEXT UNIQUE
);
CREATE TABLE draw_input (
    panel TEXT, arm TEXT, target TEXT, banned TEXT, wait_frames INTEGER,
    trials INTEGER, hits INTEGER, rate REAL, low REAL, high REAL, predicted REAL,
    identical INTEGER, gained INTEGER, lost INTEGER, both INTEGER, neither INTEGER,
    mean_received REAL, mean_prisms REAL, discordance_p REAL CHECK(discordance_p BETWEEN 0 AND 1),
    source_path TEXT UNIQUE, PRIMARY KEY(panel,arm),
    CHECK(trials=gained+lost+both+neither AND hits=gained+both)
);
CREATE TABLE journey_calls (
    run TEXT, wave INTEGER, opened INTEGER, finished INTEGER, setup INTEGER, actions INTEGER,
    formation INTEGER, combat INTEGER, restock INTEGER, door INTEGER, source_path TEXT UNIQUE,
    PRIMARY KEY(run,wave), FOREIGN KEY(run,wave) REFERENCES journey_wave,
    CHECK(finished-opened=setup+actions+formation+combat+coalesce(restock,0)+coalesce(door,0))
);
CREATE TABLE journey_spin_calls (
    run TEXT, wave INTEGER, position INTEGER, before_spin INTEGER, after_start INTEGER,
    source_path TEXT UNIQUE, PRIMARY KEY(run,wave,position),
    FOREIGN KEY(run,wave,position) REFERENCES journey_draw, CHECK(after_start>=before_spin)
);
CREATE TABLE trait_trigger (
    sample TEXT PRIMARY KEY, trait TEXT, wave INTEGER, arrangement TEXT, variant INTEGER,
    value TEXT, symbol TEXT, starting_atk REAL, ending_atk REAL, survivors INTEGER,
    hits INTEGER, dealt INTEGER, source_path TEXT UNIQUE
);
CREATE TABLE trait_hit (
    sample TEXT REFERENCES trait_trigger, hit INTEGER, tick INTEGER, enemy INTEGER,
    attack REAL, damage INTEGER, source_path TEXT UNIQUE, PRIMARY KEY(sample,hit)
);
CREATE TABLE cloak_contact (
    level INTEGER, symbol TEXT, enemy TEXT, distance INTEGER, position INTEGER, tick INTEGER,
    blocked INTEGER, raw INTEGER, lost INTEGER, source_path TEXT UNIQUE,
    PRIMARY KEY(level,symbol,enemy,position), CHECK(lost=raw*(1-blocked))
);
CREATE TABLE seal_control (
    sample TEXT, position INTEGER, wave INTEGER, kind TEXT, donor TEXT, before_wave INTEGER, before_symbol TEXT,
    after_wave INTEGER, after_symbol TEXT, accepted INTEGER, cash INTEGER, forced INTEGER, symbol TEXT,
    source_path TEXT UNIQUE, PRIMARY KEY(sample, position),
    CHECK(forced IS NULL OR forced IN (0,3))
);
CREATE TABLE zone_case (
    item TEXT, level INTEGER, symbol TEXT, center_x INTEGER, center_y INTEGER, foot_y INTEGER,
    inside INTEGER, middle_value REAL, damage_factor REAL, source_path TEXT UNIQUE,
    PRIMARY KEY(item,level,symbol)
);
CREATE TABLE placement_trial (
    sample TEXT, seed INTEGER, wave INTEGER, layout TEXT, gear TEXT, essence INTEGER,
    outcome TEXT, hp INTEGER, spring_pulses INTEGER, in_spring INTEGER, heals INTEGER, hp_restored REAL,
    circle_ticks INTEGER, advanced REAL, totem_calls INTEGER, requested REAL, source_path TEXT UNIQUE,
    PRIMARY KEY(sample,seed)
);
CREATE TABLE zone_roll (
    setup TEXT, seed INTEGER, item TEXT, x INTEGER, y INTEGER, nearest_x INTEGER, nearest_y INTEGER,
    usable INTEGER, calls INTEGER, source_path TEXT UNIQUE, PRIMARY KEY(setup,seed,item)
);
CREATE TABLE zone_start (
    sample TEXT, seed INTEGER, item TEXT, x INTEGER, y INTEGER, actor TEXT, actor_x REAL, actor_y REAL,
    inside INTEGER, source_path TEXT UNIQUE, PRIMARY KEY(sample,seed,item),
    FOREIGN KEY(sample,seed) REFERENCES placement_trial
);
CREATE TABLE opener_choice (
    sample INTEGER, policy TEXT, label INTEGER, delay INTEGER, target TEXT, ban TEXT, prefix INTEGER,
    generated TEXT, predicted TEXT, visible TEXT, paid INTEGER, total INTEGER, prisms INTEGER,
    guaranteed INTEGER, exact INTEGER, source_path TEXT UNIQUE, PRIMARY KEY(sample,policy)
);
CREATE TABLE rarity_band (
    rank INTEGER, tier TEXT, start_pct INTEGER, end_pct INTEGER, midpoint_id TEXT, source_path TEXT UNIQUE,
    PRIMARY KEY(rank,tier)
);
CREATE TABLE option_draw (
    path TEXT, label INTEGER, mode TEXT, draw INTEGER, wave INTEGER, selector TEXT, rank INTEGER,
    at_draw INTEGER, tier_draw REAL, within_draw REAL, variant_draw REAL, remap REAL,
    tier TEXT, trait TEXT, value TEXT, pool TEXT CHECK(json_valid(pool)), source_path TEXT UNIQUE,
    PRIMARY KEY(path,draw)
);
CREATE TABLE option_pair (
    mode TEXT, label INTEGER, same_traits INTEGER, same_rows INTEGER, first_option INTEGER,
    first_wave INTEGER, same_inputs INTEGER, same_pool INTEGER, fields TEXT CHECK(json_valid(fields)),
    source_path TEXT UNIQUE, PRIMARY KEY(mode,label)
);
CREATE TABLE progress_event (
    sample TEXT, trait TEXT, mode TEXT, enabled INTEGER, step INTEGER,
    credited INTEGER, handled INTEGER, first INTEGER, repeated INTEGER, saved INTEGER,
    bonus INTEGER, remainder INTEGER, basic REAL, skill REAL, dot REAL, source_path TEXT UNIQUE,
    PRIMARY KEY(sample,step)
);
CREATE TABLE mock_capacity (
    sample TEXT PRIMARY KEY, layout TEXT, bonus INTEGER, actual INTEGER, owned INTEGER, cost INTEGER,
    allowed INTEGER, room INTEGER, source_path TEXT UNIQUE
);
CREATE TABLE contact_test (
    sample TEXT PRIMARY KEY, scenario TEXT, skill TEXT, item TEXT, trait TEXT, level INTEGER, variant INTEGER,
    weak INTEGER, callbacks TEXT CHECK(json_valid(callbacks)), impacts INTEGER, kills INTEGER,
    before_timer REAL, after_timer REAL, source_path TEXT UNIQUE
);
CREATE TABLE contact_call (
    sample TEXT, seq INTEGER, tick INTEGER, handler TEXT, inputs TEXT CHECK(json_valid(inputs)),
    outputs TEXT CHECK(json_valid(outputs)), source_path TEXT UNIQUE, PRIMARY KEY(sample,seq),
    FOREIGN KEY(sample) REFERENCES contact_test
);
CREATE TABLE retarget (
    sample TEXT PRIMARY KEY, item TEXT, level INTEGER, scenario TEXT, gap INTEGER, delay INTEGER,
    distance REAL, searched INTEGER, redirected INTEGER, hit TEXT, damage REAL, source_path TEXT UNIQUE
);
CREATE TABLE focus_banner (
    level INTEGER, step INTEGER, t REAL, scenario TEXT, ready REAL, expires REAL, chosen INTEGER,
    source_path TEXT UNIQUE, PRIMARY KEY(level,step)
);
CREATE TABLE ailment_transfer (
    sample TEXT PRIMARY KEY, level INTEGER, scenario TEXT, gap INTEGER, elapsed REAL,
    receiver INTEGER, statuses INTEGER, hits INTEGER, damage INTEGER, source_path TEXT UNIQUE
);
CREATE TABLE ailment_hit (
    sample TEXT, seq INTEGER, tick INTEGER, target TEXT, damage INTEGER, source_path TEXT UNIQUE,
    PRIMARY KEY(sample,seq), FOREIGN KEY(sample) REFERENCES ailment_transfer
);
CREATE TABLE donation (
    form TEXT REFERENCES form, carried TEXT, signature TEXT, granted TEXT, grant_level INTEGER,
    inherited INTEGER, gained INTEGER, source_path TEXT NOT NULL UNIQUE,
    PRIMARY KEY(form,carried), CHECK(gained=1+inherited)
);
CREATE TABLE fortify_contact (
    level INTEGER, raw INTEGER, damage INTEGER, tick INTEGER, source_path TEXT NOT NULL UNIQUE,
    PRIMARY KEY(level,raw), CHECK(level BETWEEN 0 AND 5 AND raw>=damage AND damage>=1)
);
CREATE TABLE amplify_area (
    owner TEXT, skill TEXT, direction TEXT, gap INTEGER, began INTEGER, hit INTEGER,
    change_json TEXT CHECK(json_valid(change_json)), source_path TEXT NOT NULL UNIQUE,
    PRIMARY KEY(owner,direction,gap)
);
CREATE TABLE unbound_screen (
    sample TEXT PRIMARY KEY, owner TEXT, scene TEXT, imprint TEXT, level INTEGER,
    control INTEGER, loss INTEGER, changed INTEGER, difference_json TEXT CHECK(json_valid(difference_json)),
    source_path TEXT NOT NULL UNIQUE, CHECK(level BETWEEN 1 AND 5),
    CHECK(imprint IN ('amplify','fortify'))
);
CREATE TABLE coverage (
    kind TEXT NOT NULL, id TEXT NOT NULL, panel TEXT NOT NULL,
    cases INTEGER CHECK(cases >= 0), changed INTEGER CHECK(changed BETWEEN 0 AND cases),
    measurements TEXT NOT NULL CHECK(json_valid(measurements)),
    sources TEXT NOT NULL CHECK(json_valid(sources)),
    targeted TEXT NOT NULL CHECK(json_valid(targeted)),
    flags TEXT NOT NULL CHECK(json_valid(flags)),
    PRIMARY KEY(kind,id),
    FOREIGN KEY(kind,id) REFERENCES entity
);
CREATE VIEW coverage_summary AS
    SELECT kind, count(*) AS definitions, sum(json_array_length(sources)>0) AS linked,
           sum(coalesce(cases,0)>0) AS screened, sum(coalesce(changed,0)>0) AS signal,
           sum(coalesce(changed=0 AND cases>0,0)) AS quiet, sum(json_array_length(targeted)>0) AS targeted,
           sum(json_array_length(flags)>0) AS flagged
    FROM coverage GROUP BY kind;
CREATE TABLE alias (
    kind TEXT NOT NULL,
    id TEXT NOT NULL,
    term TEXT NOT NULL COLLATE NOCASE,
    PRIMARY KEY(kind, id, term),
    FOREIGN KEY(kind,id) REFERENCES entity
);
CREATE INDEX alias_term ON alias(term);
CREATE TABLE link (
    kind TEXT NOT NULL, id TEXT NOT NULL,
    target_kind TEXT NOT NULL, target_id TEXT NOT NULL,
    PRIMARY KEY(kind,id,target_kind,target_id),
    FOREIGN KEY(kind,id) REFERENCES entity,
    FOREIGN KEY(target_kind,target_id) REFERENCES entity
);
CREATE INDEX incoming_link ON link(target_kind,target_id);
CREATE TABLE evidence (
    kind TEXT NOT NULL, id TEXT NOT NULL,
    label TEXT NOT NULL, source_path TEXT NOT NULL,
    sampled INTEGER NOT NULL CHECK(sampled IN(0,1)),
    PRIMARY KEY(kind,id,label),
    FOREIGN KEY(kind,id) REFERENCES entity
);
CREATE TABLE dataset (
    source TEXT NOT NULL, name TEXT NOT NULL,
    sha256 TEXT NOT NULL, sampled INTEGER NOT NULL,
    PRIMARY KEY(source,name)
);

CREATE TABLE form (
    code TEXT PRIMARY KEY, name TEXT NOT NULL, symbol TEXT NOT NULL, grade TEXT NOT NULL,
    rank INTEGER NOT NULL, parent TEXT REFERENCES form DEFERRABLE INITIALLY DEFERRED,
    owner TEXT UNIQUE, faction TEXT, signature TEXT NOT NULL, imprint_slots INTEGER NOT NULL,
    hp REAL NOT NULL, attack REAL NOT NULL, period REAL NOT NULL, attack_range REAL,
    speed REAL, power REAL, primary_skill TEXT
);
CREATE INDEX form_tree ON form(symbol,grade,rank);
CREATE TABLE form_skill (
    code TEXT NOT NULL REFERENCES form, skill TEXT NOT NULL REFERENCES skill DEFERRABLE INITIALLY DEFERRED, PRIMARY KEY(code,skill)
);
CREATE TABLE skill (
    id TEXT PRIMARY KEY, name TEXT NOT NULL, activation TEXT, category TEXT, target TEXT,
    cooldown REAL, max_targets, duration, description TEXT
);
CREATE TABLE imprint (
    id TEXT PRIMARY KEY, name TEXT NOT NULL,
    donor_symbol TEXT, donor_grade TEXT, tag TEXT,
    UNIQUE(donor_symbol,donor_grade)
);
CREATE TABLE imprint_level (
    imprint TEXT REFERENCES imprint, level INTEGER, effect TEXT, stats TEXT NOT NULL,
    PRIMARY KEY(imprint, level)
);
CREATE TABLE trait_variant (
    trait TEXT NOT NULL, variant INTEGER NOT NULL, chance REAL, value_json TEXT NOT NULL,
    PRIMARY KEY(trait,variant)
);
-- Success conditions in trait_chance refer to one chosen target at a time.
-- Include zero probabilities even for unoffered IDs.
CREATE TABLE trait_pool (
    profile TEXT, code TEXT REFERENCES form, trait TEXT, source_path TEXT,
    PRIMARY KEY(profile,code,trait)
);
CREATE TABLE trait_chance (
    profile TEXT, owner TEXT REFERENCES form(owner), trait TEXT, branch INTEGER, hand INTEGER,
    spawn REAL, second REAL, third_first REAL, third_last REAL, third_any REAL,
    obtainable REAL, last_variant REAL, source_path TEXT, PRIMARY KEY(profile,owner,trait)
);
CREATE TABLE trait_sample (
    profile TEXT, owner TEXT, trait TEXT, n INTEGER, spawn INTEGER, second INTEGER,
    third_first INTEGER, third_last INTEGER, third_any INTEGER, obtainable INTEGER,
    last_variant INTEGER, source_path TEXT, PRIMARY KEY(profile,owner,trait),
    FOREIGN KEY(profile,owner,trait) REFERENCES trait_chance
);
CREATE TABLE trait_path (
    owner TEXT REFERENCES form(owner), profile TEXT, via TEXT, pick INTEGER,
    spawn TEXT, second TEXT, third TEXT, last_level INTEGER, source_path TEXT UNIQUE,
    PRIMARY KEY(owner,profile,via,pick)
);
CREATE TABLE faction_tier (
    faction TEXT NOT NULL, count INTEGER NOT NULL, value_json TEXT NOT NULL,
    PRIMARY KEY(faction,count)
);
CREATE TABLE awakening_pool (
    owner TEXT REFERENCES form(owner), candidate TEXT NOT NULL, weight INTEGER,
    PRIMARY KEY(owner,candidate)
);
CREATE TABLE awakening_stage (
    owner TEXT NOT NULL, candidate TEXT NOT NULL, stage INTEGER NOT NULL,
    params TEXT NOT NULL, value_json TEXT NOT NULL, selections TEXT NOT NULL,
    PRIMARY KEY(owner,candidate,stage),
    FOREIGN KEY(owner,candidate) REFERENCES awakening_pool
);

-- Ordered, accepted choices. Each edge is present in at least one lawful hand.
CREATE TABLE awakening_path (
    owner TEXT NOT NULL, first TEXT NOT NULL, second TEXT NOT NULL, third TEXT NOT NULL,
    PRIMARY KEY(owner,first,second,third),
    FOREIGN KEY(owner,first) REFERENCES awakening_pool,
    FOREIGN KEY(owner,second) REFERENCES awakening_pool,
    FOREIGN KEY(owner,third) REFERENCES awakening_pool,
    CHECK(first<>second AND second<>third AND first<>third)
) WITHOUT ROWID;
CREATE VIEW awakening_sets AS
    SELECT owner,first,second,third FROM awakening_path WHERE first<second AND second<third;
CREATE TABLE awakening_odds (
    size INTEGER NOT NULL, desired INTEGER NOT NULL, expected REAL NOT NULL,
    zero REAL NOT NULL, one REAL NOT NULL, two REAL NOT NULL, three REAL NOT NULL,
    exact_json TEXT NOT NULL CHECK(json_valid(exact_json)),
    PRIMARY KEY(size,desired),
    CHECK(desired BETWEEN 0 AND size)
);
CREATE VIEW awakening_targets AS
    SELECT f.owner, f.name, a.size, a.desired, a.expected, a.one+a.two+a.three AS at_least_one,
           a.two+a.three AS at_least_two, a.three AS all_three
    FROM form f JOIN awakening_odds a ON a.size=(SELECT count(*) FROM awakening_pool p WHERE p.owner=f.owner)
    WHERE f.owner IS NOT NULL;

-- Exact in-method ID references. A reference alone cannot show a branch ran.
CREATE TABLE game_method (
    method TEXT PRIMARY KEY, arguments INTEGER NOT NULL, vararg INTEGER NOT NULL
);
CREATE TABLE method_reference (
    kind TEXT NOT NULL, id TEXT NOT NULL, method TEXT NOT NULL REFERENCES game_method,
    literal TEXT NOT NULL, PRIMARY KEY(kind,id,method,literal),
    FOREIGN KEY(kind,id) REFERENCES entity
);
CREATE INDEX method_details ON method_reference(method);

CREATE TABLE core (
    id TEXT PRIMARY KEY, name TEXT NOT NULL, rarity TEXT NOT NULL, timing TEXT,
    nudge INTEGER NOT NULL, blast INTEGER NOT NULL, echo_nudge INTEGER, echo_blast INTEGER,
    effect TEXT NOT NULL, unlock_node TEXT
);
CREATE TABLE item (
    id TEXT PRIMARY KEY, name TEXT NOT NULL, category TEXT, rarity TEXT, purchase_cap INTEGER,
    currency TEXT, unlock_node TEXT
);
CREATE TABLE item_level (
    item TEXT REFERENCES item, level INTEGER, price REAL, effect TEXT, values_json TEXT NOT NULL,
    effective_level INTEGER, is_purchasable_level INTEGER NOT NULL, PRIMARY KEY(item,level)
);
CREATE TABLE core_window (
    selection INTEGER PRIMARY KEY, spins INTEGER, cumulative INTEGER, early_cumulative INTEGER,
    common REAL, uncommon REAL, rare REAL, legendary REAL
);
CREATE TABLE core_offer (
    machine TEXT, core TEXT REFERENCES core, selection INTEGER REFERENCES core_window,
    base REAL, rate_up REAL, guaranteed REAL, rate_up_guaranteed REAL,
    PRIMARY KEY(machine,core,selection)
);
CREATE TABLE bundle_odds (
    scenario TEXT, machine TEXT, cores TEXT, guaranteed INTEGER, rate_up TEXT,
    zero_redraws REAL, one_redraw REAL, two_redraws REAL, best_pair INTEGER,
    PRIMARY KEY(scenario,guaranteed,rate_up)
);
CREATE TABLE core_path (
    scenario TEXT, machine TEXT, started_with TEXT, held TEXT, targets TEXT, rate_up TEXT,
    window_count INTEGER, last_choice INTEGER REFERENCES core_window, countdown INTEGER,
    zero_redraws REAL, one_redraw REAL, two_redraws REAL, source_path TEXT UNIQUE,
    PRIMARY KEY(scenario,started_with,window_count)
);
CREATE TABLE shop_offer (
    item TEXT REFERENCES item, first_wave INTEGER, chance REAL,
    PRIMARY KEY(item,first_wave)
);
CREATE TABLE shop_pool (
    wave INTEGER, sold_out TEXT, capped_items INTEGER, common REAL, uncommon REAL, rare REAL, legendary REAL,
    empty REAL, source_path TEXT UNIQUE, PRIMARY KEY(wave,sold_out)
);
CREATE TABLE reroll (
    sample INTEGER, attempt INTEGER, shop INTEGER, initial_essence INTEGER, free_at_start INTEGER,
    offer_index INTEGER, success INTEGER, price_paid INTEGER, balance INTEGER, free_left INTEGER,
    next_price INTEGER, source_path TEXT NOT NULL, PRIMARY KEY(sample,attempt)
);
CREATE TABLE upgrade_section (
    reward TEXT NOT NULL, node TEXT NOT NULL, required_count INTEGER, total_count INTEGER,
    PRIMARY KEY(reward,node)
);
CREATE TABLE stone (
    id TEXT PRIMARY KEY, name TEXT, grade TEXT, special REAL, effect_json TEXT NOT NULL
);
CREATE TABLE stone_grade (
    stone TEXT REFERENCES stone, grade TEXT, chance REAL, PRIMARY KEY(stone,grade)
);
CREATE TABLE quest (
    id TEXT PRIMARY KEY, name TEXT, grade TEXT, event TEXT, target INTEGER, within_waves INTEGER,
    description TEXT
);
CREATE TABLE stone_quest (
    stone TEXT REFERENCES stone, quest TEXT REFERENCES quest, PRIMARY KEY(stone,quest)
);
CREATE TABLE quest_window (
    quest TEXT REFERENCES quest, machine TEXT, first_wave INTEGER, last_wave INTEGER,
    PRIMARY KEY(quest,machine,first_wave)
);

-- Originite and gold are distinct. show_menu gates actual visibility.
CREATE TABLE stand_offer (
    profile TEXT, roll INTEGER, position INTEGER, capacity INTEGER, show_menu INTEGER,
    stone TEXT REFERENCES stone, source_path TEXT, PRIMARY KEY(profile,roll,position)
);
CREATE TABLE stand_payment (
    stone TEXT REFERENCES stone, scenario TEXT, price INTEGER, balance_before INTEGER,
    balance_after INTEGER, charge_requests INTEGER, received_slot INTEGER, restored_slot INTEGER,
    market_after TEXT, gold INTEGER, source_path TEXT UNIQUE, PRIMARY KEY(stone,scenario)
);
CREATE TABLE stone_use (
    stone TEXT REFERENCES stone, scenario TEXT, source TEXT, card_slot INTEGER, ready INTEGER,
    allowed_to_activate INTEGER, claimed INTEGER, unlock_tick INTEGER, gold_before INTEGER, settled_gold INTEGER,
    spins_before INTEGER, settled_spins INTEGER, next_price INTEGER, follow_started INTEGER,
    follow_gold INTEGER, actor_count INTEGER, promotions INTEGER, source_path TEXT UNIQUE,
    PRIMARY KEY(stone,scenario)
);
CREATE TABLE stone_actor (
    stone TEXT, scenario TEXT, position INTEGER, symbol TEXT, grade TEXT, rank INTEGER, level INTEGER,
    traits_json TEXT, subclass TEXT, PRIMARY KEY(stone,scenario,position),
    FOREIGN KEY(stone,scenario) REFERENCES stone_use
);
CREATE TABLE quest_conflict (
    quest TEXT REFERENCES quest, other TEXT REFERENCES quest, PRIMARY KEY(quest,other)
);
CREATE TABLE quest_panel (
    wave INTEGER PRIMARY KEY REFERENCES wave, available INTEGER, cba INTEGER, cbs INTEGER,
    source_path TEXT UNIQUE
);
CREATE TABLE quest_refresh (
    wave INTEGER REFERENCES wave, position INTEGER, scenario TEXT, qualified INTEGER, rerolled INTEGER,
    redrawn_on_win INTEGER, ready_next INTEGER, used_late INTEGER, offered_wave_after INTEGER,
    source_path TEXT UNIQUE, PRIMARY KEY(wave,position,scenario)
);

-- Scoped observations of separate fixtures. The preview and scaled wave need not share a lineup.
CREATE TABLE wave (
    wave INTEGER PRIMARY KEY, source INTEGER, depth INTEGER, door INTEGER, gatekeeper INTEGER,
    elite_count INTEGER, boss_step INTEGER, hp_multiplier REAL, attack_multiplier REAL,
    originite REAL, preview_kind TEXT, next_judgement INTEGER, next_sudden_death INTEGER,
    preview_hp REAL, preview_dps REAL, preview_power REAL, preview_skill_multiplier REAL
);
CREATE TABLE preview_enemy (
    wave INTEGER REFERENCES wave, position INTEGER, kind TEXT NOT NULL,
    PRIMARY KEY(wave,position)
);
CREATE TABLE wave_tribe (
    wave INTEGER REFERENCES wave, tribe TEXT NOT NULL, PRIMARY KEY(wave,tribe)
);
CREATE TABLE growth (
    absorbs INTEGER PRIMARY KEY, hp REAL, attack REAL, speed REAL
);

-- Treatment and control are separate battles, never guaranteed to share RNG.
CREATE TABLE form_screen (
    code TEXT PRIMARY KEY REFERENCES form, ticks INTEGER, stop_reason TEXT,
    damage REAL, skill_damage REAL, hp REAL, healing REAL, shield REAL,
    deaths INTEGER, peak_allies INTEGER, cast_ticks TEXT, damage_events TEXT
);
CREATE TABLE skill_runtime (
    skill TEXT, code TEXT, mode TEXT CHECK(mode IN ('single','group')), ticks INTEGER, stop_reason TEXT,
    kind TEXT, cooldown REAL, duration REAL, max_targets INTEGER, release_frame INTEGER, range REAL,
    damage_multiplier TEXT, entries INTEGER, cooldown_drops INTEGER, first_meter_tick INTEGER,
    skill_damage REAL, healing REAL, peak_allies INTEGER, entry_ticks TEXT, cooldown_ticks TEXT, source_path TEXT,
    PRIMARY KEY(skill,code,mode),
    FOREIGN KEY(code,skill) REFERENCES form_skill,
    CHECK(json_array_length(entry_ticks)=entries AND json_array_length(cooldown_ticks)=cooldown_drops)
);
CREATE TABLE skill_condition (
    skill TEXT PRIMARY KEY REFERENCES skill, mode TEXT, ticks INTEGER, peak_allies INTEGER,
    skill_damage REAL, healing REAL, hp_gains INTEGER, cooldown_gains INTEGER, calls TEXT, source_path TEXT
);
CREATE VIEW skill_evidence AS
    SELECT r.skill, s.name, s.activation, r.code, r.kind, r.cooldown, r.duration,
           r.entries, r.cooldown_drops, r.skill_damage, r.healing, r.first_meter_tick,
           g.ticks AS group_ticks, c.mode AS condition, c.skill_damage AS condition_damage,
           c.healing AS condition_healing, c.peak_allies, c.hp_gains, c.cooldown_gains, r.source_path
    FROM skill_runtime r JOIN skill s ON r.skill=s.id
    LEFT JOIN skill_runtime g ON g.skill=r.skill AND g.code=r.code AND g.mode='group'
    LEFT JOIN skill_condition c ON c.skill=r.skill
    WHERE r.mode='single';
CREATE TABLE imprint_screen (
    owner TEXT REFERENCES form(owner), treatment TEXT, mode TEXT,
    ticks INTEGER, full_window INTEGER, damage REAL, skill_damage REAL,
    net_loss REAL, max_reduction REAL, hp REAL, healing REAL, shield REAL, kills INTEGER,
    peak_allies INTEGER, revived INTEGER, effects TEXT, delta TEXT,
    PRIMARY KEY(owner,treatment,mode)
);
CREATE TABLE imprint_member (
    owner TEXT, treatment TEXT, mode TEXT, position INTEGER, imprint TEXT REFERENCES imprint,
    PRIMARY KEY(owner,treatment,mode,position),
    FOREIGN KEY(owner,treatment,mode) REFERENCES imprint_screen
);
CREATE INDEX imprint_member_id ON imprint_member(imprint);
CREATE TABLE arena (
    test TEXT CHECK(test IN ('awakening','boundary','baseline','item','trait')),
    owner TEXT REFERENCES form(owner), mode TEXT, id TEXT, variant INTEGER,
    stage INTEGER, level INTEGER, ticks INTEGER, first_hit INTEGER,
    damage REAL, skill_damage REAL, item_damage REAL, net_loss REAL,
    max_reduction REAL, hp REAL, healing REAL, shield REAL, kills INTEGER, deaths INTEGER,
    ally_change REAL, ally_damage REAL, peak_allies INTEGER, effects TEXT, details TEXT,
    query_count INTEGER, value_queries INTEGER, chosen TEXT, delta TEXT, source_path TEXT NOT NULL,
    PRIMARY KEY(test,id,variant,owner,mode)
);
CREATE INDEX arena_owner ON arena(owner,mode);
CREATE TABLE boss_screen (
    scenario TEXT, treatment TEXT, enemy TEXT, wave INTEGER,
    is_boss INTEGER, base_max_hp REAL, starting_max_hp REAL, final_max_hp REAL,
    base_attack REAL, starting_attack REAL, final_attack REAL, first_tick INTEGER, ticks INTEGER,
    damage REAL, skill_damage REAL, hp REAL, elites TEXT, tribes TEXT,
    PRIMARY KEY(scenario,treatment)
);
CREATE TABLE faction_screen (
    faction TEXT, arrangement TEXT, size INTEGER, owner TEXT REFERENCES form(owner),
    counted INTEGER, threshold INTEGER, tier INTEGER, value REAL, measured TEXT,
    PRIMARY KEY(faction,arrangement,size)
);
CREATE VIEW awakening_screen AS
    SELECT a.*, p.weight FROM arena a
    JOIN awakening_pool p ON p.owner=a.owner AND p.candidate=a.id
    WHERE a.test='awakening';
CREATE TABLE awakening_range (
    owner TEXT, candidate TEXT, mode TEXT, ticks INTEGER, peak_allies INTEGER, damaging_ticks INTEGER,
    hurt_ticks INTEGER, hp_left REAL, query_count INTEGER, calls TEXT, first_ticks TEXT, other_calls TEXT,
    enemies TEXT, source_path TEXT, PRIMARY KEY(owner,candidate,mode),
    FOREIGN KEY(owner,candidate) REFERENCES awakening_pool
);
CREATE TABLE awakening_probe (
    owner TEXT, candidate TEXT, query_count INTEGER, control_queries INTEGER,
    changed INTEGER, measurements INTEGER, reads TEXT, source_path TEXT,
    PRIMARY KEY(owner,candidate), FOREIGN KEY(owner,candidate) REFERENCES awakening_pool
);
CREATE TABLE awakening_metric (
    owner TEXT, candidate TEXT, metric TEXT, control REAL, selected REAL, delta REAL,
    PRIMARY KEY(owner,candidate,metric), FOREIGN KEY(owner,candidate) REFERENCES awakening_probe
);
-- Only changed values are stored in awakening_change. Paired arms and
-- unmodified metrics remain available through the evidence pointers.
CREATE TABLE awakening_response (
    owner TEXT, candidate TEXT, skill TEXT,
    measurements INTEGER NOT NULL, changes INTEGER NOT NULL,
    contact_queries INTEGER NOT NULL, has_native INTEGER NOT NULL,
    prepared_path TEXT NOT NULL, probe_path TEXT NOT NULL, delivery_path TEXT,
    PRIMARY KEY(owner,candidate), FOREIGN KEY(owner,candidate) REFERENCES awakening_pool
);
CREATE TABLE awakening_change (
    owner TEXT, candidate TEXT, channel TEXT, metric TEXT,
    control, selected, delta REAL, control_type TEXT NOT NULL, selected_type TEXT NOT NULL,
    PRIMARY KEY(owner,candidate,channel,metric),
    FOREIGN KEY(owner,candidate) REFERENCES awakening_response
);
CREATE INDEX awakening_channel ON awakening_change(candidate,channel,metric);
CREATE VIEW awakening_coverage AS
    SELECT candidate,count(*) AS owners,sum(changes>0) AS contrasted,
           sum(has_native) AS native_trials,sum(changes) AS changed_metrics
    FROM awakening_response GROUP BY candidate;

CREATE TABLE rain_cast (
    scene TEXT, arm TEXT CHECK(arm IN ('control','selected')), near INTEGER, immune INTEGER, spacing INTEGER,
    released INTEGER, start_tick INTEGER, launch_tick INTEGER, launched INTEGER, landed INTEGER,
    connected TEXT, strikes INTEGER, targets INTEGER, retargets INTEGER, damage REAL, path TEXT NOT NULL,
    PRIMARY KEY(scene,arm)
);
CREATE TABLE rain_arrow (
    scene TEXT, arm TEXT, arrow INTEGER, initial INTEGER, final INTEGER, aim INTEGER, landing INTEGER,
    knocked INTEGER, struck INTEGER, lost INTEGER, start_x REAL, end_x REAL,
    PRIMARY KEY(scene,arm,arrow), FOREIGN KEY(scene,arm) REFERENCES rain_cast
);
CREATE VIEW rain_pair AS
    SELECT a.scene,a.near,a.immune,a.spacing,a.released,
           a.connected AS control,b.connected AS selected,a.strikes AS control_hits,b.strikes AS selected_hits,
           a.damage AS control_damage,b.damage AS selected_damage,b.damage-a.damage AS change
    FROM rain_cast a JOIN rain_cast b USING(scene) WHERE a.arm='control' AND b.arm='selected';

CREATE VIEW awakening_lookups AS
    SELECT owner,candidate,
        sum(CASE WHEN extended=0 THEN query_count ELSE 0 END) AS standard_queries,
        sum(CASE WHEN extended=1 THEN query_count ELSE 0 END) AS extended_queries,
        sum(CASE WHEN extended=2 THEN query_count ELSE 0 END) AS probe_queries,
        sum(query_count) AS total_queries, sum(changed) AS changed_metrics,
        sum(query_count>0) AS observed_modes
    FROM (
        SELECT owner,id AS candidate,query_count,0 AS extended,0 AS changed FROM awakening_screen
        UNION ALL
        SELECT owner,candidate,query_count,1 AS extended,0 AS changed FROM awakening_range
        UNION ALL
        SELECT owner,candidate,query_count,2 AS extended,changed FROM awakening_probe
    ) GROUP BY owner,candidate;

-- Each counted success means a target Prism-eligible step under the handoff in Lab/87.
CREATE TABLE setup (
    scenario TEXT PRIMARY KEY, machine TEXT, target TEXT, spin INTEGER,
    release_before_reroll INTEGER, prior_offset INTEGER, x2_cost INTEGER,
    trials INTEGER, pair_eligible INTEGER, extra_rows INTEGER, blasts INTEGER,
    direct INTEGER, torch INTEGER, nudged INTEGER, successes INTEGER, rate REAL,
    wilson_low REAL, wilson_high REAL, units_if_x2_applies REAL,
    CHECK(successes=direct+torch+nudged AND successes<=trials)
);
CREATE TABLE setup_core (
    scenario TEXT REFERENCES setup, core TEXT REFERENCES core, PRIMARY KEY(scenario,core)
);
-- A separate denominator for tests with the installed start and settlement callbacks.
CREATE TABLE wave_payment (
    sample INTEGER PRIMARY KEY, wave INTEGER, victory INTEGER, ended INTEGER, seconds REAL, deaths INTEGER,
    loot REAL, win_bonus INTEGER, refund INTEGER, credits INTEGER, earned INTEGER, grant_gold INTEGER,
    balance INTEGER, essence INTEGER, spins INTEGER, next_cost INTEGER, source_path TEXT UNIQUE
);
CREATE TABLE next_spin (
    sample INTEGER, spin INTEGER, x2 INTEGER, credits_at_start INTEGER, carry INTEGER,
    gold_before INTEGER, credits_before INTEGER, remaining INTEGER, price INTEGER, started INTEGER,
    gold_after INTEGER, paid_so_far INTEGER, credits_after INTEGER, multiplier INTEGER,
    PRIMARY KEY(sample,spin)
);
CREATE TABLE donor_order (
    first_wave INTEGER, first_donor TEXT, second_donor TEXT, leaf INTEGER,
    forced_symbol TEXT, copies INTEGER, forced_jokers INTEGER, price INTEGER, final_gold INTEGER,
    source_path TEXT NOT NULL, PRIMARY KEY(first_wave,first_donor,second_donor,leaf)
);
CREATE TABLE low_balance_quest (
    initial_gold INTEGER, paid INTEGER, x2 INTEGER, planned_win INTEGER, started INTEGER, final_gold INTEGER,
    gold_at_win INTEGER, completed INTEGER, PRIMARY KEY(initial_gold,paid,x2,planned_win)
);
-- Battle admission, occupied slots and irreversible purchase decisions on private fixtures.
CREATE TABLE admission (
    sample INTEGER PRIMARY KEY, wave INTEGER REFERENCES wave, gold INTEGER, interest_cap INTEGER,
    interest INTEGER, chalice INTEGER, before_core INTEGER, final_gold INTEGER,
    unused_spins INTEGER, sack_pending INTEGER, source_path TEXT NOT NULL
);
CREATE TABLE roster_capacity (
    bonus INTEGER, bodies INTEGER, heavy INTEGER, occupied INTEGER, free INTEGER,
    last_can_add INTEGER, first_can_add INTEGER, quest_room INTEGER, source_path TEXT NOT NULL,
    PRIMARY KEY(bonus,bodies,heavy)
);
CREATE TABLE item_trade (
    sample INTEGER, step INTEGER, item TEXT REFERENCES item, operation TEXT, action TEXT,
    outcome TEXT, cash INTEGER, spent INTEGER, after_cash INTEGER, prior_level INTEGER, level INTEGER,
    prior_count INTEGER, owned INTEGER, capacity INTEGER, discount_available INTEGER, used INTEGER,
    refund_rate REAL, source_path TEXT NOT NULL, PRIMARY KEY(sample,step)
);
CREATE INDEX trade_item ON item_trade(item,action,level);
CREATE TABLE core_transaction (
    sample INTEGER PRIMARY KEY, machine TEXT, action TEXT, prior_choices INTEGER, after_choices INTEGER,
    initial_count INTEGER, final_count INTEGER, removed TEXT REFERENCES core, incoming TEXT REFERENCES core,
    granted TEXT REFERENCES core, essence INTEGER, wait_spins INTEGER, open_hand INTEGER,
    source_path TEXT NOT NULL
);
CREATE TABLE core_step (
    sample INTEGER REFERENCES core_transaction, step INTEGER, action TEXT, balance INTEGER, wait_spins INTEGER,
    choice_count INTEGER, active INTEGER, pending INTEGER, deferred INTEGER, can_resume INTEGER,
    confirming INTEGER, denied TEXT, button_mode TEXT, hand TEXT, owned TEXT, source_path TEXT NOT NULL,
    PRIMARY KEY(sample,step)
);
CREATE VIEW removal AS
    SELECT t.machine, t.removed, c.name, c.rarity, t.essence AS refund, t.granted, t.wait_spins, t.source_path
    FROM core_transaction t JOIN core c ON t.removed=c.id WHERE t.action='replace';


CREATE TABLE leaf_charge (
    sample INTEGER PRIMARY KEY, crossed_wave INTEGER, admitted INTEGER, previous_paid INTEGER, previous_win INTEGER,
    variant TEXT, x2 INTEGER, basis INTEGER, quote INTEGER, charged INTEGER, final_gold INTEGER,
    retained INTEGER, forced_count INTEGER, source_path TEXT NOT NULL
);
CREATE TABLE core_eligibility (
    machine TEXT, available TEXT, name TEXT, common INTEGER, uncommon INTEGER, rare INTEGER, legendary INTEGER,
    prob_c REAL, prob_u REAL, prob_r REAL, prob_l REAL, favorite_count INTEGER, source_path TEXT,
    PRIMARY KEY(machine,available)
);
CREATE TABLE offer_sample (
    machine TEXT, scenario TEXT, selection INTEGER, desired TEXT, rate_up TEXT, held TEXT, upgraded INTEGER,
    trials INTEGER, hits INTEGER, observed REAL, predicted REAL, source_path TEXT,
    PRIMARY KEY(machine,scenario)
);
CREATE TABLE payout (
    id TEXT PRIMARY KEY, experiment TEXT NOT NULL, trial INTEGER NOT NULL,
    phase TEXT NOT NULL CHECK(phase IN ('draw','torch','nudge')),
    board TEXT NOT NULL CHECK(length(board)=9), multiplier INTEGER NOT NULL,
    roster_before_spin INTEGER, cores TEXT NOT NULL, jackpot INTEGER NOT NULL,
    paid_lines INTEGER, base INTEGER, bonus INTEGER, summons INTEGER, essence_after INTEGER,
    special_step INTEGER, prism_step INTEGER, prism_symbol TEXT, guaranteed INTEGER, rolled_prism INTEGER,
    source_path TEXT NOT NULL UNIQUE, CHECK(base+bonus=summons)
);
CREATE TABLE payout_line (
    payout TEXT REFERENCES payout, step INTEGER, line INTEGER NOT NULL, symbol TEXT NOT NULL,
    amount INTEGER NOT NULL, special INTEGER NOT NULL, PRIMARY KEY(payout, step)
);
CREATE TABLE payout_member (
    payout TEXT REFERENCES payout, position INTEGER, symbol TEXT NOT NULL,
    grade TEXT NOT NULL, grade_chance REAL NOT NULL, marker INTEGER NOT NULL, forced_step INTEGER,
    PRIMARY KEY(payout,position), FOREIGN KEY(payout,forced_step) REFERENCES payout_line
);
CREATE TABLE payout_extra (
    payout TEXT REFERENCES payout, position INTEGER, source TEXT NOT NULL, symbol TEXT NOT NULL,
    amount INTEGER, PRIMARY KEY(payout,position)
);
CREATE TABLE spin_session (
    scenario TEXT PRIMARY KEY, machine TEXT, target TEXT, spin INTEGER, prior_offset INTEGER,
    x2_cost INTEGER, trials INTEGER, blasts INTEGER, row_blasts INTEGER,
    direct INTEGER, torch INTEGER, nudged INTEGER, successes INTEGER, rate REAL,
    wilson_low REAL, wilson_high REAL, weighted_steps INTEGER, weighted_rate REAL,
    with_spore INTEGER, without_spore INTEGER, torch_uses INTEGER, nudge_uses INTEGER,
    pre_blast TEXT NOT NULL, rejected TEXT NOT NULL, source_path TEXT NOT NULL,
    CHECK(successes=direct+torch+nudged AND successes<=trials AND trials>0),
    CHECK(with_spore+without_spore=successes AND with_spore<=blasts AND row_blasts<=blasts)
);
CREATE TABLE session_core (
    scenario TEXT REFERENCES spin_session, core TEXT REFERENCES core, PRIMARY KEY(scenario,core)
);
CREATE TABLE funded_session (
    scenario TEXT PRIMARY KEY, machine TEXT NOT NULL, target TEXT NOT NULL, spin INTEGER, prior_offset INTEGER,
    x2_cost INTEGER, trials INTEGER, setup_wins INTEGER, blasts INTEGER, row_blasts INTEGER,
    direct INTEGER, torch INTEGER, nudged INTEGER, rotated INTEGER, followup INTEGER,
    successes INTEGER, rate REAL, wilson_low REAL, wilson_high REAL,
    guaranteed INTEGER, incidental_on_hit INTEGER, mean_spent REAL, mean_left REAL, per_thousand REAL,
    rotations INTEGER, followups INTEGER, source_path TEXT NOT NULL,
    CHECK(successes=direct+torch+nudged+rotated+followup AND successes<=trials AND trials>0),
    CHECK(guaranteed=successes*(1+x2_cost/200) AND incidental_on_hit>=0),
    CHECK(mean_left>=0 AND abs(mean_left+mean_spent-500)<0.000001 AND row_blasts<=blasts)
);
CREATE TABLE funded_core (
    scenario TEXT REFERENCES funded_session, core TEXT REFERENCES core, PRIMARY KEY(scenario,core)
);
CREATE TABLE funded_charge (
    scenario TEXT REFERENCES funded_session, opening INTEGER, before_spin INTEGER,
    price INTEGER, bet INTEGER, gold_left INTEGER, remaining INTEGER, paid INTEGER,
    next_price INTEGER, trials INTEGER, PRIMARY KEY(scenario,price),
    CHECK(gold_left=before_spin-price-bet AND gold_left>=0 AND trials>0)
);
CREATE TABLE funded_price (
    scenario TEXT REFERENCES funded_session, setup TEXT, blast TEXT, price INTEGER, trials INTEGER,
    PRIMARY KEY(scenario,setup,blast,price), FOREIGN KEY(scenario,price) REFERENCES funded_charge
);
CREATE TABLE funded_grant (
    scenario TEXT REFERENCES funded_session, phase TEXT, guaranteed INTEGER,
    target_prisms INTEGER, members INTEGER, occurrences INTEGER,
    PRIMARY KEY(scenario,phase,guaranteed,target_prisms,members),
    CHECK(guaranteed<=target_prisms AND target_prisms<=members AND occurrences>0)
);
CREATE TABLE spin_charge (
    remaining INTEGER, free INTEGER, x2 INTEGER, discount INTEGER, gold INTEGER, price INTEGER,
    started INTEGER, final_gold INTEGER, final_free INTEGER, final_remaining INTEGER,
    next_base INTEGER, multiplier INTEGER, estimate INTEGER,
    PRIMARY KEY(remaining,free,x2,discount,gold)
);
CREATE TABLE aura_pair (
    wave INTEGER REFERENCES wave, imprint TEXT REFERENCES imprint,
    first_owner TEXT REFERENCES form(owner), second_owner TEXT REFERENCES form(owner),
    first_level INTEGER, second_level INTEGER, first_attack REAL, second_attack REAL,
    first_damage REAL, second_damage REAL, enemy TEXT, base_hp REAL, base_attack REAL,
    enemy_cap REAL, enemy_attack REAL, final_hp REAL,
    PRIMARY KEY(wave,imprint,first_owner,second_owner,first_level,second_level)
);
CREATE TABLE revival_chain (
    owner TEXT REFERENCES form(owner), treatment TEXT, seraphs INTEGER,
    deaths INTEGER, returns INTEGER, initial_hp REAL, initial_attack REAL,
    first_delay INTEGER, first_hp REAL, first_attack REAL,
    next_delay INTEGER, next_hp REAL, next_attack REAL, source_path TEXT NOT NULL,
    PRIMARY KEY(owner,treatment,seraphs)
);
CREATE TABLE opening_model (
    machine TEXT, target TEXT, cores TEXT, condition TEXT, cost INTEGER,
    prior_pair REAL, extra_row REAL, spore_available REAL, direct REAL, torch REAL,
    steps REAL, nudge_estimate REAL, units_if_x2_applies REAL,
    PRIMARY KEY(machine,target,cores,condition)
);
-- Single-target status records. Delay is the requested attack window, not necessarily the contact tick.
CREATE TABLE poison_case (
    scenario TEXT PRIMARY KEY, wave INTEGER REFERENCES wave, level INTEGER, next_level INTEGER,
    min_delay INTEGER, max_hp REAL, wave_scale REAL, trials INTEGER, applications INTEGER,
    replacements INTEGER, retained INTEGER, pulses INTEGER, expected_first REAL, observed_next REAL,
    source_path TEXT NOT NULL
);
CREATE TABLE poison_trial (
    scenario TEXT REFERENCES poison_case, seed INTEGER, enemy TEXT, boss INTEGER, max_hp REAL,
    contacts INTEGER, start_tick INTEGER, contact_tick INTEGER, owner_after INTEGER, seconds_after REAL,
    timer_after REAL, end_tick INTEGER, pulse_count INTEGER, source_path TEXT NOT NULL,
    PRIMARY KEY(scenario,seed)
);
CREATE TABLE poison_pulse (
    scenario TEXT, seed INTEGER, pulse INTEGER, tick INTEGER, elapsed_ticks INTEGER, level INTEGER,
    incoming REAL, hp_loss REAL, source_path TEXT NOT NULL,
    PRIMARY KEY(scenario,seed,pulse), FOREIGN KEY(scenario,seed) REFERENCES poison_trial
);

-- Fixed teams. Initial occupancy excludes additional units summoned during battle.
CREATE TABLE formation (
    team TEXT PRIMARY KEY, size INTEGER CHECK(size BETWEEN 1 AND 8), layout TEXT, donors INTEGER,
    items INTEGER CHECK(items BETWEEN 0 AND 8), list_essence INTEGER, source_path TEXT NOT NULL
);
CREATE TABLE formation_gear (
    team TEXT REFERENCES formation, item TEXT REFERENCES item, price INTEGER, PRIMARY KEY(team,item)
);
CREATE TABLE formation_donor (
    team TEXT REFERENCES formation, imprint TEXT REFERENCES imprint, symbol TEXT,
    grade TEXT, copies INTEGER, PRIMARY KEY(team,imprint)
);
CREATE TABLE formation_member (
    team TEXT REFERENCES formation, position INTEGER, owner TEXT REFERENCES form(owner),
    PRIMARY KEY(team,position)
);
CREATE TABLE formation_imprint (
    team TEXT, position INTEGER, slot INTEGER, imprint TEXT REFERENCES imprint, level INTEGER,
    PRIMARY KEY(team,position,slot), FOREIGN KEY(team,position) REFERENCES formation_member
);
CREATE TABLE field_case (
    scenario TEXT PRIMARY KEY, team TEXT REFERENCES formation, wave INTEGER REFERENCES wave, level INTEGER,
    poison_scale REAL, trials INTEGER, wins INTEGER, rate REAL, low REAL, high REAL, leaks INTEGER,
    overtime INTEGER, median_duration REAL, mean_base_hp REAL, mean_actor_deaths REAL, mean_actor_kills REAL,
    spawn_streams INTEGER, peak_allies INTEGER, source_path TEXT NOT NULL
);
CREATE INDEX field_lookup ON field_case(wave,level,team);
CREATE TABLE field_trial (
    scenario TEXT REFERENCES field_case, seed INTEGER, source_wave INTEGER, hosts TEXT,
    occupied INTEGER, slot_limit INTEGER, item_limit INTEGER, peak_allies INTEGER, start_hp REAL, base_hp REAL,
    leaked INTEGER, spawns INTEGER, entry_tick INTEGER, ticks INTEGER, game_seconds REAL, outcome TEXT,
    end_callback INTEGER, actor_deaths INTEGER, all_deaths INTEGER, actor_kills INTEGER, actor_damage REAL,
    actor_taken REAL, stored_gold INTEGER, item_queries TEXT, random_calls INTEGER, source_path TEXT NOT NULL,
    PRIMARY KEY(scenario,seed)
);
CREATE TABLE field_actor (
    scenario TEXT, seed INTEGER, position INTEGER, owner TEXT REFERENCES form(owner),
    x REAL, y REAL, initial_hp REAL, attack REAL, first TEXT, second TEXT, third TEXT,
    alive INTEGER, final_hp REAL, deaths INTEGER, kills INTEGER, damage REAL, skill_damage REAL,
    taken REAL, healed REAL, source_path TEXT NOT NULL,
    PRIMARY KEY(scenario,seed,position), FOREIGN KEY(scenario,seed) REFERENCES field_trial,
    FOREIGN KEY(owner,first,second,third) REFERENCES awakening_path
);
CREATE TABLE field_enemy (
    scenario TEXT, seed INTEGER, spawn INTEGER, enemy TEXT, spawn_tick INTEGER, boss INTEGER,
    hosts TEXT, elites TEXT, base_hp REAL, base_attack REAL, initial_hp REAL, initial_attack REAL,
    poison_tick INTEGER, final_cap REAL, final_hp REAL, lowest_fraction REAL, source_path TEXT NOT NULL,
    PRIMARY KEY(scenario,seed,spawn), FOREIGN KEY(scenario,seed) REFERENCES field_trial
);
CREATE TABLE field_pair (
    wave INTEGER REFERENCES wave, level INTEGER, seed INTEGER, same_spawns INTEGER,
    baseline INTEGER, majesty INTEGER, poison INTEGER, combined INTEGER,
    poison_gain INTEGER, majesty_gain INTEGER, interaction INTEGER, source_path TEXT NOT NULL,
    PRIMARY KEY(wave,level,seed)
);


CREATE VIEW prism AS
    SELECT f.code,f.name,f.symbol,f.owner,f.faction,f.signature,i.name AS imprint_name,
           f.hp,f.attack,f.period,f.attack_range,f.speed,f.power,f.imprint_slots,
           f.primary_skill,s.name AS skill_name,
           (SELECT count(*) FROM awakening_pool a WHERE a.owner=f.owner) AS choices
    FROM form f LEFT JOIN imprint i ON i.id=f.signature
    LEFT JOIN skill s ON s.id=f.primary_skill
    WHERE f.grade='prism' AND f.rank=3;
CREATE VIEW imprint_sources AS
    SELECT i.id,i.name,i.donor_symbol,i.donor_grade,f.name AS base_name,i.tag
    FROM imprint i LEFT JOIN form f
    ON f.rank=1 AND f.symbol=i.donor_symbol AND f.grade=i.donor_grade;

-- Upgrade effects are synthetic one-node sensitivity tests. A tier combination
-- need not be a legal purchase order. Local scores never contact a server.
CREATE TABLE upgrade_effect (
    node TEXT PRIMARY KEY, only_this TEXT, all_except_this TEXT
);
CREATE TABLE grade_research (
    advanced_tier INTEGER, rare_tier INTEGER, legendary_tier INTEGER, prism_tier INTEGER,
    prism_open INTEGER, normal REAL, advanced REAL, rare REAL, legendary REAL, prism REAL,
    source_path TEXT UNIQUE, PRIMARY KEY(advanced_tier,rare_tier,legendary_tier,prism_tier)
);
CREATE TABLE unlock_probe (
    profile TEXT, kind TEXT, id TEXT, available INTEGER, forced_roll INTEGER, pack TEXT,
    source_path TEXT UNIQUE, PRIMARY KEY(profile,kind,id), FOREIGN KEY(kind,id) REFERENCES entity
);
CREATE TABLE prism_progress (
    route TEXT PRIMARY KEY, owner TEXT REFERENCES form(owner), mode TEXT, donors INTEGER, donor_grades TEXT,
    rank2 INTEGER, rank3 INTEGER, first_pick INTEGER, second_pick INTEGER, third_pick INTEGER,
    five_level INTEGER, five_rank INTEGER, final_level INTEGER, hp REAL, attack REAL, period REAL,
    first TEXT, second TEXT, third TEXT, source_path TEXT UNIQUE, UNIQUE(owner,mode),
    FOREIGN KEY(owner,first,second,third) REFERENCES awakening_path
);
CREATE TABLE prism_intake (
    route TEXT REFERENCES prism_progress, donor_index INTEGER, symbol TEXT, grade TEXT,
    action TEXT, request TEXT, preview_gain INTEGER, conversion_bonus INTEGER, lunchbox INTEGER,
    level INTEGER, source_path TEXT UNIQUE, PRIMARY KEY(route,donor_index)
);
CREATE TABLE prism_decision (
    route TEXT REFERENCES prism_progress, decision INTEGER, donor_index INTEGER,
    level INTEGER, rank_before INTEGER, rank_after INTEGER, awakening_stage INTEGER,
    offers TEXT, choice TEXT, source_path TEXT UNIQUE, PRIMARY KEY(route,decision),
    FOREIGN KEY(route,donor_index) REFERENCES prism_intake
);
CREATE TABLE door_pool (
    wave INTEGER PRIMARY KEY REFERENCES wave, depth INTEGER UNIQUE, gold INTEGER, essence INTEGER,
    picks INTEGER, trials INTEGER, hosts_matched INTEGER, core_shown INTEGER, gold_shown INTEGER,
    essence_shown INTEGER, fate_shown INTEGER, empty_panel TEXT, unfinished_panel TEXT, source_path TEXT UNIQUE
);
CREATE TABLE door_grant (
    wave INTEGER REFERENCES door_pool, reward TEXT, action TEXT, delay INTEGER, gold_delta INTEGER,
    essence_delta INTEGER, confirmations INTEGER, held_after INTEGER, delay_after INTEGER, source_path TEXT UNIQUE,
    PRIMARY KEY(wave,reward,action,delay)
);
CREATE TABLE door_fate (
    wave INTEGER REFERENCES door_pool, panel TEXT, eligible TEXT, roles TEXT, hosts TEXT, completed TEXT,
    gain INTEGER, source_path TEXT UNIQUE, PRIMARY KEY(wave,panel)
);
CREATE TABLE local_score (
    wave INTEGER REFERENCES wave, progress REAL, value REAL, medal TEXT, PRIMARY KEY(wave,progress)
);

-- Controlled inputs have no acquisition costs. The three kinds of run are
-- explicitly separated in journey_run and in all aggregate views.
CREATE TABLE inherit_test (
    family TEXT, case_id TEXT, position INTEGER, signature TEXT REFERENCES imprint,
    donor_level INTEGER, held_json TEXT NOT NULL CHECK(json_valid(held_json)),
    from_donor INTEGER, from_held INTEGER, net_gain INTEGER, source_path TEXT UNIQUE,
    PRIMARY KEY(family,case_id,position)
);
CREATE TABLE donor_carry (
    scenario TEXT PRIMARY KEY, grid TEXT, paid INTEGER, bodies INTEGER, forced_step INTEGER,
    forced_prism INTEGER, entry_slots INTEGER, actors INTEGER, blocked_next INTEGER,
    donor INTEGER, joker INTEGER, next_price INTEGER, fixed_json TEXT, source_path TEXT UNIQUE
);
CREATE TABLE shop_refresh (
    profile TEXT, handler TEXT, sample INTEGER, stored_wave INTEGER, prior_cycle INTEGER,
    pending INTEGER, active INTEGER, shown INTEGER, new_cycle INTEGER, refresh INTEGER,
    wave_argument INTEGER, cost INTEGER, source_path TEXT UNIQUE,
    PRIMARY KEY(profile,handler,sample)
);
CREATE TABLE bounty_receipt (
    sample INTEGER PRIMARY KEY, wave_spawn INTEGER, flag TEXT, hp REAL, meter INTEGER,
    recipient INTEGER, amount INTEGER, credited INTEGER, counted INTEGER, source_path TEXT UNIQUE
);
CREATE TABLE bounty_hit (
    sample INTEGER PRIMARY KEY, attacker TEXT, relation TEXT, effect TEXT, context_json TEXT,
    owner INTEGER, scorer INTEGER, bounty INTEGER, kill_credit INTEGER, paid INTEGER, source_path TEXT UNIQUE
);
CREATE TABLE journey_policy (
    policy TEXT PRIMARY KEY, fixture TEXT, profile TEXT, machine TEXT, target TEXT,
    map INTEGER, config_json TEXT NOT NULL CHECK(json_valid(config_json)),
    sample_size INTEGER, mean_survived REAL, median_survived REAL, stopped INTEGER,
    source_path TEXT UNIQUE
);
CREATE TABLE journey_target (
    policy TEXT REFERENCES journey_policy, priority INTEGER, core TEXT REFERENCES core, boosted INTEGER,
    PRIMARY KEY(policy,priority), UNIQUE(policy,core)
);
CREATE TABLE journey_run (
    run TEXT PRIMARY KEY, policy TEXT NOT NULL REFERENCES journey_policy, seed INTEGER, fixture TEXT,
    first_wave INTEGER, last_wave INTEGER, horizon INTEGER, terminal INTEGER, waves INTEGER,
    survived INTEGER, wins INTEGER, doors INTEGER, gold INTEGER, essence INTEGER, hp INTEGER,
    paid_gold INTEGER, draws INTEGER, jackpots INTEGER, guaranteed INTEGER, new_prism INTEGER,
    first_prism INTEGER, first_guarantee INTEGER, first_maxed INTEGER,
    max_prism INTEGER, max_level INTEGER, best_set INTEGER, source_path TEXT UNIQUE,
    UNIQUE(policy,seed), CHECK(terminal IN (0,1)), CHECK(survived=waves-terminal),
    CHECK(fixture IN ('from_start','granted','empty')), CHECK(terminal=1 OR last_wave=horizon)
);
CREATE TABLE journey_wave (
    run TEXT REFERENCES journey_run, wave INTEGER REFERENCES wave, victory INTEGER, terminal INTEGER,
    hp INTEGER, hp_left INTEGER, duration REAL, deaths INTEGER,
    gold INTEGER, entry_gold INTEGER, interest INTEGER, battle_income INTEGER, gold_left INTEGER,
    essence INTEGER, essence_left INTEGER, shop_cost INTEGER, draws INTEGER, paid INTEGER, refused INTEGER,
    jackpots INTEGER, guaranteed INTEGER, new_prism INTEGER, stone_prism INTEGER, bodies INTEGER, slots INTEGER,
    prism INTEGER, maxed INTEGER, level INTEGER, reserved INTEGER, redeemed INTEGER, door TEXT,
    hands INTEGER, replacements INTEGER, rerolls INTEGER, held_json TEXT, equipment_json TEXT, source_path TEXT UNIQUE,
    PRIMARY KEY(run,wave)
);
CREATE TABLE journey_draw (
    run TEXT, wave INTEGER, position INTEGER, allowed INTEGER, paid INTEGER, charge INTEGER, doubled INTEGER,
    slots INTEGER, pending INTEGER, fixed_json TEXT, guaranteed_joker INTEGER, assist TEXT,
    grid_before TEXT, grid_after TEXT, jackpots INTEGER, joined INTEGER, prism INTEGER, guaranteed INTEGER,
    source_path TEXT UNIQUE, PRIMARY KEY(run,wave,position),
    FOREIGN KEY(run,wave) REFERENCES journey_wave
);
CREATE TABLE journey_choice (
    run TEXT, wave INTEGER, selection INTEGER, origin TEXT, deals_json TEXT,
    initial_essence INTEGER, rerolls INTEGER, cost INTEGER, grant_id TEXT REFERENCES core,
    replaced TEXT REFERENCES core, next_countdown INTEGER, held_json TEXT, source_path TEXT UNIQUE,
    PRIMARY KEY(run,selection), FOREIGN KEY(run,wave) REFERENCES journey_wave
);
CREATE TABLE journey_body (
    run TEXT, wave INTEGER, actor INTEGER, pos INTEGER, symbol TEXT, grade TEXT, rank INTEGER,
    level INTEGER, owner TEXT REFERENCES form(owner), awakened INTEGER, traits_json TEXT, imprints_json TEXT,
    chosen_json TEXT, maxed INTEGER, battle_json TEXT, source_path TEXT UNIQUE,
    PRIMARY KEY(run,wave,actor), FOREIGN KEY(run,wave) REFERENCES journey_wave
);
CREATE TABLE journey_transfer (
    run TEXT, wave INTEGER, step INTEGER, phase TEXT, receiver INTEGER, donor INTEGER, symbol TEXT,
    grade TEXT, donor_level INTEGER, signature TEXT REFERENCES imprint,
    action TEXT, request TEXT, from_held INTEGER, converted INTEGER, net_gain INTEGER, gold INTEGER,
    essence INTEGER, source_path TEXT UNIQUE, PRIMARY KEY(run,wave,step), UNIQUE(run,donor),
    FOREIGN KEY(run,wave) REFERENCES journey_wave
);
CREATE TABLE journey_source (
    run TEXT, wave INTEGER, actor INTEGER, origin TEXT, symbol TEXT, grade TEXT,
    rank INTEGER, level INTEGER, traits_json TEXT, source_path TEXT UNIQUE,
    PRIMARY KEY(run,actor), FOREIGN KEY(run,wave) REFERENCES journey_wave
);
CREATE INDEX journey_wave_depth ON journey_wave(wave,terminal);
CREATE INDEX journey_member ON journey_body(run,actor,wave);
CREATE INDEX journey_inheritance ON journey_transfer(signature,grade);
CREATE INDEX journey_found ON journey_source(origin,grade);
CREATE VIEW journey_summary AS
    SELECT policy, count(*) AS runs, sum(terminal) AS lost, avg(survived) AS mean_survived,
           sum(survived>=30) AS through_30, sum(survived>=40) AS through_40,
           sum(survived>=54) AS through_54, count(first_prism) AS with_prism,
           count(first_guarantee) AS with_guarantee, count(first_maxed) AS with_maxed,
           sum(guaranteed) AS guarantees, sum(new_prism) AS prism_total,
           sum(jackpots) AS jackpots, sum(draws) AS draws, sum(paid_gold) AS paid_gold
    FROM journey_run WHERE fixture='from_start' GROUP BY policy;

-- The pre-overlay board and the actual payout have separate columns.
CREATE TABLE comeback_draw (
    profile TEXT, wave INTEGER REFERENCES wave, scenario TEXT, pending INTEGER, seed INTEGER,
    allowed INTEGER, paid INTEGER, retained INTEGER, generated TEXT, rule_cells TEXT,
    initial_lines INTEGER, prepared TEXT, revealed TEXT, final_lines INTEGER, joined INTEGER,
    source_path TEXT UNIQUE, PRIMARY KEY(profile,wave,scenario,pending,seed)
);
CREATE VIEW comeback_summary AS
    SELECT scenario,pending,count(*) AS attempts,sum(allowed) AS accepted,
           sum(retained) AS still_pending,sum(initial_lines>0) AS initial_wins,
           sum(final_lines>0) AS final_wins,sum(initial_lines>0 AND final_lines=0) AS erased,
           sum(joined) AS members
    FROM comeback_draw WHERE profile='full' AND wave=41 GROUP BY scenario,pending;
CREATE TABLE reveal_credit (
    profile TEXT, free INTEGER, mirror INTEGER, code TEXT, turn INTEGER, lines INTEGER,
    jackpot INTEGER, at_reveal INTEGER, at_delivery INTEGER, source_path TEXT UNIQUE,
    PRIMARY KEY(profile,free,mirror,code,turn)
);

-- One board per accepted draw, plus its ordered payout phases.
CREATE TABLE journey_board (
    run TEXT, wave INTEGER, position INTEGER, generated TEXT, forced_cells_json TEXT, overlaid TEXT,
    pending TEXT, visible TEXT, preparation_edit TEXT, reveal_edit TEXT,
    generated_lines INTEGER, overlay_lines INTEGER, pending_lines INTEGER, initial_lines INTEGER,
    delayed_echo INTEGER, initial_credit INTEGER, source_path TEXT UNIQUE,
    PRIMARY KEY(run,wave,position), FOREIGN KEY(run,wave,position) REFERENCES journey_draw
);
CREATE TABLE journey_stage (
    run TEXT, wave INTEGER, position INTEGER, seq INTEGER, phase TEXT, board TEXT, deliveries INTEGER,
    jackpot INTEGER, credit INTEGER, units INTEGER, prism INTEGER, guaranteed INTEGER, source_path TEXT UNIQUE,
    PRIMARY KEY(run,wave,position,seq), FOREIGN KEY(run,wave,position) REFERENCES journey_board
);
CREATE INDEX journey_payout ON journey_stage(jackpot,guaranteed);
CREATE TABLE echo_test (
    column_id INTEGER, ownership TEXT, first_free INTEGER, ending TEXT, grid TEXT, second TEXT,
    assisted INTEGER, visible TEXT, on_first INTEGER, on_next INTEGER, on_reveal INTEGER,
    on_entry INTEGER, source_path TEXT UNIQUE, PRIMARY KEY(column_id,ownership,first_free,ending,grid,second)
);

-- Paired rarity controls. Each case uses a granted final class and real donor transfers.
CREATE TABLE grade_plan (
    plan TEXT PRIMARY KEY, branch TEXT, arm TEXT, owner TEXT REFERENCES form(owner),
    form TEXT REFERENCES form(code), level INTEGER, grade TEXT, contacts INTEGER, bodies INTEGER,
    hp INTEGER, atk REAL, fifth TEXT REFERENCES imprint, copies INTEGER, slot_ids_json TEXT,
    slot_levels_json TEXT, source_path TEXT UNIQUE
);
CREATE TABLE grade_donor (
    plan TEXT REFERENCES grade_plan, signature TEXT REFERENCES imprint, bodies INTEGER,
    PRIMARY KEY(plan,signature)
);
CREATE TABLE grade_battle (
    plan TEXT, wave INTEGER REFERENCES wave, seed INTEGER, result TEXT, elapsed REAL, leaked INTEGER,
    base INTEGER, first_depletion INTEGER, ticks INTEGER, kills INTEGER, damage REAL, fallen INTEGER,
    alive INTEGER, choices_json TEXT, observed_enemies INTEGER, same_spawns INTEGER,
    relative_win INTEGER, source_path TEXT UNIQUE,
    PRIMARY KEY(plan,wave,seed), FOREIGN KEY(plan) REFERENCES grade_plan
);
CREATE INDEX grade_owner ON grade_plan(owner,arm,level);
CREATE INDEX grade_frame ON grade_battle(wave,result);
CREATE VIEW grade_summary AS
    SELECT p.branch, p.owner,p.arm,p.level,b.wave,p.contacts,p.bodies,p.fifth,p.copies,
           count(*) AS tests,sum(result='victory') AS wins,sum(result='limit') AS censored,
           sum(result='base_lost') AS lost_bases,avg(b.base) AS mean_base,
           sum(same_spawns) AS matched,
           sum(relative_win>0) AS better,sum(relative_win<0) AS worse
    FROM grade_battle b JOIN grade_plan p USING(plan)
    GROUP BY p.plan,b.wave;

-- Hindsight donor budgets on one fixed recorded path. The same donor
-- can occur in two recipients' supply, but can only be fed to one.
CREATE TABLE prism_growth (
    run TEXT, actor INTEGER, received INTEGER, origin TEXT, symbol TEXT, retired INTEGER,
    deployments INTEGER, transfers INTEGER, excess INTEGER, displaced INTEGER,
    supply_bound INTEGER, fed_bound INTEGER, peak INTEGER, ending INTEGER, best_capped INTEGER,
    first_supply INTEGER, first_fed INTEGER, first_complete INTEGER, first_field INTEGER,
    outcome TEXT, source_path TEXT UNIQUE, PRIMARY KEY(run,actor),
    CHECK(0<=ending AND ending<=peak AND peak<=fed_bound AND fed_bound<=supply_bound AND supply_bound<=25),
    CHECK(ending=transfers-excess-displaced), FOREIGN KEY(run,actor) REFERENCES journey_source
);
CREATE TABLE prism_material (
    run TEXT, actor INTEGER, signature TEXT REFERENCES imprint, available INTEGER, transferred INTEGER,
    CHECK(available>=transferred AND transferred>=0), PRIMARY KEY(run,actor,signature),
    FOREIGN KEY(run,actor) REFERENCES prism_growth
);
CREATE TABLE prism_deployment (
    run TEXT, actor INTEGER, wave INTEGER, level INTEGER, total INTEGER, capped INTEGER,
    fed_bound INTEGER, supply_bound INTEGER, PRIMARY KEY(run,actor,wave),
    FOREIGN KEY(run,actor) REFERENCES prism_growth, FOREIGN KEY(run,wave,actor) REFERENCES journey_body
);

-- A spin can grant several Prisms, sometimes across different reward stages.
CREATE TABLE prism_payout (
    run TEXT, actor INTEGER, wave INTEGER, position INTEGER, phase TEXT, board TEXT,
    jackpot INTEGER, doubled INTEGER, guaranteed INTEGER, source_path TEXT UNIQUE,
    PRIMARY KEY(run,actor), FOREIGN KEY(run,actor) REFERENCES prism_growth,
    FOREIGN KEY(run,wave,position) REFERENCES journey_draw, CHECK(guaranteed<=jackpot)
);
CREATE TABLE prism_group (
    run TEXT, wave INTEGER, position INTEGER, size INTEGER, guaranteed INTEGER, actors TEXT,
    retire_wave INTEGER, fields INTEGER, shared_bound INTEGER, best_field INTEGER,
    supply_wave INTEGER, completed_wave INTEGER, source_path TEXT UNIQUE,
    PRIMARY KEY(run,wave,position), FOREIGN KEY(run,wave,position) REFERENCES journey_draw,
    CHECK(size>=2 AND json_array_length(actors)=size AND guaranteed<=size),
    CHECK(0<=best_field AND best_field<=shared_bound AND shared_bound<=25*size)
);

-- A designated position exists even if the run could not pay for that spin.
CREATE TABLE journey_seal (
    run TEXT, seq INTEGER, wave INTEGER, phase TEXT, kind TEXT, action_index INTEGER,
    owned_before INTEGER, owned_after INTEGER, used_before INTEGER, used_after INTEGER,
    pending_before TEXT, pending_after TEXT, victim INTEGER, symbol TEXT,
    triggered INTEGER, accepted INTEGER, delivered INTEGER, origin INTEGER,
    origin_wave INTEGER, reserved INTEGER, spent INTEGER, source_path TEXT,
    PRIMARY KEY(run,seq), FOREIGN KEY(run,wave) REFERENCES journey_wave,
    CHECK(delivered=0 OR (kind='draw' AND accepted AND spent)),
    CHECK(triggered=0 OR (kind='intake' AND symbol=pending_after))
);
CREATE TABLE journey_window (
    run TEXT, wave INTEGER, position INTEGER, symbol TEXT, status TEXT, held_json TEXT,
    desired INTEGER, reserved INTEGER, consumed INTEGER, carried INTEGER, seal INTEGER,
    bet_owned INTEGER, fixed INTEGER, doubled INTEGER, ready INTEGER, paid INTEGER, jokers INTEGER,
    joker_chance REAL, banned TEXT, assisted INTEGER, awarded INTEGER, guaranteed INTEGER,
    targeted INTEGER, incidental INTEGER, delivered INTEGER, origin INTEGER, origin_wave INTEGER,
    attributed INTEGER, source_path TEXT UNIQUE,
    PRIMARY KEY(run,wave), FOREIGN KEY(run,wave) REFERENCES journey_wave,
    CHECK(status IN ('accepted','refused','not_reached')), CHECK(ready<=fixed AND ready<=carried AND ready<=seal),
    CHECK(targeted<=guaranteed AND incidental>=0), CHECK(carried=0 OR consumed=reserved),
    CHECK(attributed=0 OR (ready AND delivered AND origin=reserved AND origin_wave=wave))
);
CREATE VIEW journey_opportunity AS
    SELECT r.policy, count(*) AS waves, sum(w.status='accepted') AS accepted,
           sum(w.status='refused') AS refused, sum(w.status='not_reached') AS not_reached,
           sum(w.seal AND w.status='accepted') AS seal, sum(w.fixed) AS fixed, sum(w.carried) AS consumed,
           sum(w.ready) AS ready, sum(w.ready AND w.doubled) AS bet,
           sum(w.ready AND w.doubled AND w.desired=8) AS bet_set,
           sum(w.ready AND w.doubled AND w.jokers>=1) AS note,
           sum(w.ready AND w.doubled AND w.targeted>=2) AS pairs, sum(w.targeted>=2) AS all_pairs,
           sum(w.guaranteed) AS guaranteed, sum(w.targeted) AS targeted,
           sum(w.incidental) AS incidental, sum(w.paid) AS gold,
           sum(w.delivered) AS delivered, sum(w.attributed) AS attributed,
           sum(w.attributed AND w.doubled) AS attributed_bet,
           sum(w.attributed AND w.doubled AND w.targeted>=2) AS attributed_pairs,
           sum(w.delivered AND NOT w.attributed) AS other_source
    FROM journey_window w JOIN journey_run r USING(run)
    GROUP BY r.policy;

-- Exact controlled loadouts. IDs are strings, even for all-zero levels.
CREATE TABLE manual_case (
    sample TEXT PRIMARY KEY, code TEXT NOT NULL REFERENCES form, levels TEXT NOT NULL, reversed INTEGER,
    traits TEXT, hp REAL, maximum REAL, attack REAL, period REAL, ticks INTEGER, deficit REAL,
    gear TEXT NOT NULL, reads TEXT NOT NULL, source_path TEXT NOT NULL
);
CREATE INDEX manual_assignment ON manual_case(code, traits, levels);
CREATE TABLE watchtower (
    code TEXT REFERENCES form, treatment TEXT, level INTEGER, eligible INTEGER, admitted INTEGER,
    seated INTEGER, mounted INTEGER, original_range REAL, mounted_range REAL, tower_hp REAL,
    leftover REAL, targets TEXT, alone TEXT, range_after REAL, source_path TEXT NOT NULL,
    PRIMARY KEY(code,treatment)
);
CREATE TABLE bloom_ratio (
    code TEXT REFERENCES form, skill TEXT REFERENCES skill, level INTEGER, ratio REAL,
    initial_range REAL, active_range REAL, exclusions TEXT, source_path TEXT NOT NULL,
    PRIMARY KEY(code,level)
);
CREATE TABLE bloom_delivery (
    skill TEXT REFERENCES skill, layout TEXT, enemies INTEGER, level INTEGER, ratio REAL,
    triggers INTEGER, bonus_hits INTEGER, credited REAL, losses TEXT, source_path TEXT NOT NULL,
    PRIMARY KEY(skill,layout,enemies,level)
);
CREATE TABLE golem (
    sample TEXT PRIMARY KEY, preparation INTEGER, roster TEXT, hp INTEGER, attack INTEGER, source_path TEXT NOT NULL
);
CREATE TABLE shield_step (
    sample TEXT, position INTEGER, treatment TEXT, level INTEGER, amount REAL, event TEXT,
    result REAL, hp REAL, golem_hp REAL, held INTEGER, shield REAL, budget REAL, cooldown REAL,
    second_actor REAL, third_actor REAL, source_path TEXT NOT NULL, PRIMARY KEY(sample,position)
);
CREATE TABLE support_cast (
    sample TEXT PRIMARY KEY, skill TEXT REFERENCES skill, treatment TEXT, partners TEXT,
    planned TEXT, launches INTEGER, deliveries INTEGER, heals INTEGER, healed REAL, source_path TEXT NOT NULL
);
CREATE TABLE support_event (
    sample TEXT REFERENCES support_cast, position INTEGER, tick INTEGER, target INTEGER,
    effect TEXT, attempted REAL, actual REAL, source_path TEXT NOT NULL, PRIMARY KEY(sample,position)
);
CREATE TABLE undead_reinforcement (
    sample TEXT, skill TEXT REFERENCES skill, mask INTEGER, caster_hp REAL, caster_max REAL, caster_attack REAL,
    position INTEGER, tick INTEGER, slot INTEGER, name TEXT, hp REAL, attack REAL, period REAL, reach REAL,
    source_path TEXT NOT NULL, PRIMARY KEY(sample,position)
);
CREATE TABLE hammer_stop (
    sample TEXT, treatment TEXT, seed INTEGER, timing TEXT, reel INTEGER, tick INTEGER,
    initial TEXT, pending TEXT, final TEXT, phase TEXT, position REAL, shift INTEGER, stop_index INTEGER,
    fixed INTEGER, visible INTEGER, aligned INTEGER, coincident INTEGER,
    source_path TEXT NOT NULL, PRIMARY KEY(sample,reel)
);
CREATE TABLE golden_draw (
    sample TEXT PRIMARY KEY, grid TEXT, copies INTEGER, pity TEXT, requested INTEGER, actual INTEGER,
    seed INTEGER, bodies INTEGER, guaranteed INTEGER, promoted INTEGER, rolled INTEGER, predicted REAL,
    extra_probability REAL, distribution TEXT, source_path TEXT NOT NULL
);
CREATE TABLE golden_unit (
    sample TEXT REFERENCES golden_draw, position INTEGER, step INTEGER, line INTEGER, copy INTEGER, symbol TEXT,
    forced INTEGER, golden INTEGER, grin INTEGER, candidates TEXT, kept TEXT, before_upgrade TEXT,
    final_grade TEXT, prism_source TEXT, since_rare INTEGER, since_legendary INTEGER,
    source_path TEXT NOT NULL, PRIMARY KEY(sample,position)
);

-- Geometry is in virtual game units. One row per declared input variant.
CREATE TABLE field_layout (
    variant TEXT PRIMARY KEY, x INTEGER, y INTEGER, width INTEGER, height INTEGER,
    x_min INTEGER, x_max INTEGER, y_min INTEGER, y_max INTEGER, source_path TEXT UNIQUE,
    CHECK(x <= x_min AND x_min <= x_max AND x_max <= x+width),
    CHECK(y <= y_min AND y_min <= y_max AND y_max <= y+height)
);
CREATE TABLE journey_panel (
    run TEXT PRIMARY KEY REFERENCES journey_run, panel TEXT NOT NULL, source_path TEXT UNIQUE
);
CREATE VIEW journey_by_panel AS
    SELECT panel, policy, count(*) AS starts, round(avg(survived),2) AS mean_survived,
           sum(survived>=40) AS through_40, sum(survived>=50) AS through_50,
           sum(survived>=70) AS through_70, sum(survived>=90) AS through_90,
           sum(first_prism IS NOT NULL) AS received, sum(first_maxed IS NOT NULL) AS deployed,
           sum(new_prism) AS prism_total, sum(guaranteed) AS guaranteed, sum(jackpots) AS jackpots
    FROM journey_run JOIN journey_panel USING(run)
    WHERE fixture='from_start' GROUP BY panel, policy;
CREATE TABLE journey_training (
    run TEXT PRIMARY KEY REFERENCES journey_run, baseline TEXT REFERENCES journey_run,
    first_difference INTEGER, first_prism INTEGER, baseline_prism INTEGER,
    both INTEGER, matched INTEGER, best_field INTEGER, baseline_field INTEGER,
    survived INTEGER, baseline_survived INTEGER, source_path TEXT UNIQUE,
    CHECK(matched <= both AND (matched=0 OR first_prism=baseline_prism))
);
CREATE TABLE allocation (
    example TEXT PRIMARY KEY, run TEXT REFERENCES journey_run, kind TEXT,
    actors TEXT, size INTEGER, first_wave INTEGER, final_wave INTEGER,
    donors INTEGER, budget INTEGER, material TEXT, plan TEXT, source_path TEXT UNIQUE,
    CHECK(json_array_length(actors)=size AND size>=1 AND kind IN ('unit','group')),
    CHECK(0<=budget AND budget<=donors AND budget<=25*size)
);
CREATE TABLE allocation_rule (
    example TEXT REFERENCES allocation, method TEXT, credited INTEGER, converted INTEGER,
    conversion_lv INTEGER, displaced INTEGER, best_field INTEGER, final_field INTEGER,
    complete INTEGER, inventories TEXT, source_path TEXT UNIQUE,
    PRIMARY KEY(example,method), CHECK(final_field=credited-displaced AND final_field<=best_field)
);
CREATE VIEW allocation_summary AS
    SELECT kind, method, count(*) AS cases, sum(first_wave IS NOT NULL) AS played,
           sum(donors) AS transfers, sum(budget) AS maximum, sum(final_field) AS retained,
           sum(complete IS NOT NULL) AS completed, sum(conversion_lv) AS conversion_lv
    FROM allocation JOIN allocation_rule USING(example)
    GROUP BY kind,method;

-- Fixed W41 conditions. Each row has a separate measured preparation.
-- Outcome probabilities and donation ceilings come from the discrete model.
CREATE TABLE direct_jackpot (
    sample TEXT PRIMARY KEY, cores TEXT NOT NULL, phase TEXT NOT NULL, prior INTEGER,
    gold INTEGER, fixed_jokers INTEGER, random_joker REAL, matching REAL,
    direct REAL CHECK(direct BETWEEN 0 AND 1), mean_prisms REAL, mean_levels REAL, third REAL,
    bodies_per_hit REAL, prisms_per_hit REAL, bonus_probability REAL, donors_per_hit REAL,
    one_receiver REAL, two_receivers REAL, grades TEXT CHECK(json_valid(grades)), frontier INTEGER,
    fixed_cells TEXT, measured_grid TEXT, gold_cell INTEGER, clover_cell INTEGER,
    source_path TEXT UNIQUE, setup_path TEXT UNIQUE,
    CHECK(one_receiver <= two_receivers + 1e-8 AND two_receivers <= donors_per_hit + 1e-8),
    CHECK(third BETWEEN 0 AND direct)
);
CREATE TABLE jackpot_cycle (
    cores TEXT PRIMARY KEY, direct REAL, mean_prisms REAL, mean_levels REAL, third REAL,
    frontier INTEGER, source_path TEXT UNIQUE
);
CREATE TABLE jackpot_core (
    cores TEXT REFERENCES jackpot_cycle, id TEXT, PRIMARY KEY(cores,id)
);
CREATE INDEX jackpot_core_by_id ON jackpot_core(id,cores);
-- Rewards are observations on forced boards with independently supplied counters.
CREATE TABLE jackpot_mask (
    sample TEXT PRIMARY KEY, grid TEXT, treatment TEXT, copies INTEGER, seed INTEGER, golden INTEGER,
    clover INTEGER, bodies INTEGER, supplements INTEGER, guaranteed INTEGER, other_prisms INTEGER,
    source_path TEXT UNIQUE
);
CREATE TABLE jackpot_grant (
    sample TEXT REFERENCES jackpot_mask, position INTEGER, step INTEGER, symbol TEXT, grade TEXT,
    forced INTEGER, golden INTEGER, grin INTEGER, since_rare INTEGER, since_legendary INTEGER,
    source_path TEXT NOT NULL, PRIMARY KEY(sample,position)
);
