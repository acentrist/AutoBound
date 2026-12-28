"""Compile the Stage 1 Nudge menus and inspect single, visible boards offline."""
from __future__ import annotations

import argparse
import csv
import io
import json
from enum import StrEnum, unique
from pathlib import Path

from autobound.core.luajit import lua_value
from autobound.core.records import load, require
from autobound.policy import stage1
from autobound.policy.roster_index import DEFAULT, SOURCE, hash_object
from autobound.workspace import LUA, OUTPUT

TABLE = LUA / "policy/Menus/00_catalog.lua"
EXPORT = DEFAULT / "menus.csv"
EQUIPMENT = DEFAULT / "equipment_levels.csv"
MENU_FILES = (
    "Menus/00_catalog.lua", "Menus/05_objectives.lua", "Menus/10_offers.lua",
    "Menus/11_shop.lua", "Menus/12_omen.lua", "Menus/14_imprints.lua",
    "Menus/16_supply.lua", "Menus/18_opening.lua", "Menus/20_nudge.lua", "Menus/30_hammer.lua",
)


@unique
class Core(StrEnum):
    """Keys used by the Python policy or receipt checks. Validate against the dump before use."""

    BanStamp = "04"
    X2 = "07"
    MultiEchoMirror = "08"
    MercContract = "10"
    NutrientLeaf = "11"
    OldCrown = "12"
    JokerSeed = "13"
    BloodlineSeal = "15"
    RewindClock = "16"
    EchoLantern = "18"
    BlackNote = "19"
    ResonantAnvil = "20"
    Wildcard = "22"
    GoldenLever = "23"
    HammerOfFate = "26"
    WitchTorch = "27"
    FourLeafClover = "30"
    GoldTooth = "31"
    ResonoscopeChain = "33"
    ReverseAxis = "36"
    JesterCandle = "39"
    SporeShroom = "45"


TARGETS = [Core.HammerOfFate, Core.BloodlineSeal, Core.X2, Core.BanStamp,
           Core.OldCrown, Core.Wildcard, Core.BlackNote, Core.WitchTorch]
RESERVES = [Core.JesterCandle, Core.GoldenLever, Core.ResonantAnvil, Core.FourLeafClover, Core.GoldTooth,
            Core.EchoLantern, Core.JokerSeed, Core.NutrientLeaf, Core.RewindClock, Core.MultiEchoMirror, Core.ReverseAxis]
MANUAL = [Core.OldCrown, Core.BanStamp, Core.X2, Core.HammerOfFate]
# A hand with no Skip button and a free slot may force a temporary passive.
SPARES = ("JokerGrin TornNote GreedyPearl ChaliceGreed CoinSack ResonoscopeChain GoldenCrest SpareBattery "
          "ReboundAxis MagicLamp Copycap LuckyNail TwinCherries TwistedBell GreedyTail CrookedFang "
          "DoubleLedger TricksterCube CycleBell EchoShell").split()
# Order applies to an eligible card, including an upgrade. The order also
# resolves which slots to keep when an earlier purchase occupies a slot.
ITEMS = ("BurningHeart DecoyDummy SturdyShield ScatterScope ArcherTraining "
         "SturdyFist NecklaceOfUnity OathHelm").split()
# Sanctum guarantees Rare or better. Gambit has the next best Legendary+ chance.
STAND = {"SanctumStone": "17", "GambitStone": "15", "BlessingStone": "14", "MileStone": "08",
         "RiftStone": "09", "BreezeStone": "02", "OriginStone": "01"}
STAND_ORDER = list(STAND.values())

SCOPE = {
    "cores": "f56740109d193a118400dd8948ec2e19aefed94f4298908cdfb3b761086e487b",
    "items_stage1": "633267c9e4f999f5889a9748795adb8d55c9498425f26b0e33e24565503c14e9",
    "stones": "c243aa9a743398130d7d917703b552b84186d80e0b574781f58ad9d3fecdb836",
    "hosts": "c67c8e74b42f1f1d2baea5d8abf23088325a83bc9eecd42e12a92d1770de70d3",
    "weights": "048a994af40b85240532dcbbee0e20b321e9cb1a2b0e90c3db936a0cac558a20",
}


def sources():
    root = OUTPUT / load(DEFAULT / SOURCE)["catalog"]
    data = {k: load(root / (k + ".json")) for k in SCOPE if k != "weights"}
    data["weights"] = load(root / "constants.json")["slot"]["symbolWeights"]
    for k, expected in SCOPE.items():
        require(hash_object(data[k]) == expected, "Review the updated " + k + " catalog")
    return data


def compile_menus(data):
    """Map every observed identifier to an explicit category or a conditional rule."""
    rows = []

    def record(kind, key, name, action, rank="", detail=""):
        rows.append(dict(kind=kind, id=key, name=name, action=action, rank=rank, detail=detail))

    def identifiers(group):
        table = data[group]
        codes = {entry["key"]: key for key, entry in table.items()}
        require(len(codes) == len(table), "Ambiguous keys in " + group)
        return codes

    core_ids, item_ids, stone_ids = map(identifiers, ("cores", "items_stage1", "stones"))
    require(all(core_ids.get(c.name) == c for c in Core), "Review core identities")
    require(all(stone_ids.get(k) == v for k, v in STAND.items()), "Review Stone identities")
    require(len(TARGETS) == stage1.CORE_SLOTS, "Unexpected target capacity")
    require(set(SPARES) <= core_ids.keys(), "Unknown temporary core")
    spares = [core_ids[k] for k in SPARES]
    require(len(set(spares)) == len(spares) and set(spares).isdisjoint(TARGETS + RESERVES),
            "Ambiguous temporary core")
    cores, inventory, stones, hosts = {}, {}, {}, {}
    require(len(set(TARGETS + RESERVES)) == len(TARGETS + RESERVES), "Duplicate core priority")
    require(set(TARGETS + RESERVES) <= data["cores"].keys(), "Unknown Nudge core")
    for k, core in sorted(data["cores"].items()):
        rank = ""
        if k in TARGETS:
            kind, rank = "target", TARGETS.index(k) + 1
        elif k in RESERVES:
            kind, rank = "reserve", RESERVES.index(k) + 1
        elif core.get("machine") == "blast":
            kind = "other machine"
        elif k == Core.MercContract:
            kind = "starting contract"
        else:
            kind = "skip"
        require(kind not in ("target", "reserve") or core.get("machine") != "blast", "Blast-only core")
        cores[k] = kind
        record("core", k, core["name_en"], kind, rank, core.get("machine", "both"))

    require(len(ITEMS) == len(set(ITEMS)) == stage1.ITEM_SLOTS, "Expected one target per item slot")
    require(set(ITEMS) <= item_ids.keys(), "Unknown gear")
    for k, item in sorted(data["items_stage1"].items()):
        name = item["key"]
        rank = ITEMS.index(name) + 1 if name in ITEMS else None
        action = "reserve slot" if rank else "skip"
        inventory[k] = dict(max=item["maxLevel"], action=action)
        require(len(item["prices"]) == item["maxLevel"], "Price levels changed for " + k)
        if rank:
            inventory[k]["prices"] = item["prices"]
        record("item", k, item["name_en"], action, rank or "", " / ".join(map(str, item["prices"])))

    for k, stone in sorted(data["stones"].items()):
        rates = {grade: round(chance * 10000) for grade, chance in stone["probs"].items()}
        if "special" in stone:
            rates["special"] = round(stone["special"] * 10000)
        require(sum(rates.values()) == 10000 and min(rates.values()) >= 0,
                "Unknown Stone distribution for " + k)
        draws = stone.get("lines", stone.get("pick", 1))
        rank = stone.get("rankTarget", 1)
        stones[k] = dict(rates=rates, draws=draws, rank=rank, pick="pick" in stone)
        detail = " ".join(f"{grade}={n}" for grade, n in sorted(rates.items()))
        record("stone", k, stone["name_en"], "when complete", rank=rank,
               detail=f"{detail} draws={draws} pick={int('pick' in stone)}")
    for k, host in sorted(data["hosts"].items()):
        params = host["parameters"]
        hp, atk = (round(100 * (1 + params.get(stat, 0))) for stat in ("hp", "atk"))
        hosts[k] = dict(hp=hp, atk=atk)
        record("host", k, host["en"]["name"], "late cost", detail=f"HP {hp}% / ATK {atk}%")
    weights = {k: round(10000 * n) for k, n in data["weights"].items()}
    require(set(weights) == set("WASMDH") and sum(weights.values()) == 10000, "Unknown symbol weights")
    config = dict(targets=TARGETS, other=RESERVES, items=[item_ids[k] for k in ITEMS], seek=True, redraw=12)
    return dict(cores=cores, offers=config, items=inventory, stones=stones, hosts=hosts, weights=weights,
                coreIds=core_ids, manual=MANUAL, spares=spares,
                itemIds={k: item_ids[k] for k in ("BurningHeart", "ScatterScope", "RapidFireManual")},
                stand={key: rank for rank, key in enumerate(STAND_ORDER, 1)},
                coreSlots=stage1.CORE_SLOTS, itemSlots=stage1.ITEM_SLOTS,
                contractCost=stage1.CONTRACT_COST, x2Surcharge=stage1.X2_SURCHARGE,
                hammer=dict(length=stage1.STRIP_LENGTH, first=stage1.FIRST_STABLE_STOP)), rows


def equipment_levels(items, order):
    """Export the price ladder and the separate effective level from Engineers."""
    priority = {key: i for i, key in enumerate(order, 1)}
    icons = {"hp": "HP", "atk": "ATK", "aspd": "attack speed", "dist": "range"}
    rows = []
    for key, item in sorted(items.items()):
        cap = item["maxLevel"]
        engineers = {"BATTLE": 2, "TRAINING": 3}[item["type"]]
        require(set(item["effects_en"]) == {str(n) for n in range(1, cap + 2)},
                "Review equipment descriptions for " + key)
        for level in range(1, cap + 2):
            effect = item["effects_en"][str(level)]
            for icon, label in icons.items():
                effect = effect.replace("{" + icon + ".png}", label)
            require(".png}" not in effect, "Unknown equipment icon for " + key)
            bonus = level > cap
            # Keep the raw values of fields that scale with Engineer level.
            # Some English descriptions, including Decoy Dummy, omit them.
            stats = {}
            for field, value in item["gearLevel"].items():
                base = item[field]
                stats[field] = value if bonus else base[level - 1] if isinstance(base, list) else base
            action = "skip"
            if key in priority:
                action = "buy" if level == 1 else "upgrade"
            rows.append(dict(id=key, name=item["name_en"], category=item["type"], rarity=item["rarity"],
                             unlock=item["unlock_node"] or "", priority=priority.get(key, ""),
                             level=level, max_purchase=cap, action="bonus" if bonus else action,
                             essence="" if bonus else item["prices"][level - 1],
                             engineers=engineers if bonus else "", effect=effect,
                             scaled_fields=json.dumps(stats, sort_keys=True, separators=(",", ":"))))
    return rows


def csv_bytes(rows):
    csvfile = io.StringIO(newline="")
    writer = csv.DictWriter(csvfile, list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return csvfile.getvalue().encode()


def artifacts(data=None):
    data = sources() if data is None else data
    menus, rows = compile_menus(data)
    code = "-- Generated by python -m autobound menus --write\nExpedition.menus=" + lua_value(menus) + "\n"
    levels = equipment_levels(data["items_stage1"], menus["offers"]["items"])
    return {TABLE: code.encode(), EXPORT: csv_bytes(rows), EQUIPMENT: csv_bytes(levels)}


def check_menus():
    tables = sources()
    for path, data in artifacts(tables).items():
        require(path.read_bytes() == data, "Regenerate reviewed menu data for " + path.name)
    return tables


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true", help="Regenerate reviewed Lua and CSV tables")
    mode.add_argument("--nudge", metavar="GRID", help="Nine row-major symbols, using J for a Joker")
    mode.add_argument("--compare", type=Path, help="Compare observed Nudge positions on the same boards")
    parser.add_argument("--target", default="W", choices=tuple("WASMDH"))
    parser.add_argument("--reverse", action="store_true")
    parser.add_argument("--cycle", action="store_true")
    parser.add_argument("--last", action="store_true", help="No further ordinary spin is affordable")
    parser.add_argument("--candle", type=int, choices=(1, 2, 3))
    parser.add_argument("--preview", help="An exposed Resonoscope symbol, for example 2:A")
    args = parser.parse_args()
    if args.write:
        for path, data in artifacts().items():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            print(path)
    check_menus()
    if args.nudge:
        from autobound.policy.nudge import decide, moves
        view = dict(grid=args.nudge, target=args.target, last=args.last, candle=args.candle,
                    actions=moves(args.reverse, args.cycle))
        if args.preview:
            col, symbol = args.preview.split(":")
            view["preview"] = dict(col=int(col), symbol=symbol)
        print(json.dumps(decide(view), indent=2))
    elif args.compare:
        from autobound.policy.nudge import compare
        print(json.dumps(compare(args.compare), indent=2))
    else:
        print("Checked 48 cores, 42 items, 15 Stones and 8 hosts.")


if __name__ == "__main__":
    main()
