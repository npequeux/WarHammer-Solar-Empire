"""Opponent behaviour. Uses only engine actions, so it works headlessly."""

import random

from . import data, engine

TECH_PRIORITY = [
    "forges", "archives", "cruisers", "voidshields", "trade",
    "plasma", "armor", "dreadnoughts", "impulse", "psyker", "warp", "titans",
]
SHIP_PRIORITY = ["titan", "battleship", "carrier", "cruiser", "frigate"]


def _pick_research(state, fid):
    e = engine.get_empire(state, fid)
    if e["researching"]:
        return
    for tid in TECH_PRIORITY:
        if engine.can_research(state, fid, tid)[0]:
            engine.set_research(state, fid, tid)
            return
    for tid in data.TECHS:
        if engine.can_research(state, fid, tid)[0]:
            engine.set_research(state, fid, tid)
            return


def _develop(state, fid, budget):
    """Spend at most `budget` credits on construction this turn."""
    rng = random.Random(state["seed"] + state["turn"] * 31 + len(fid) * 7)
    systems = sorted(
        engine.empire_systems(state, fid),
        key=lambda s: (s["id"] != engine.get_empire(state, fid)["capital"], s["id"]))
    for s in systems:
        if budget <= 0:
            break
        sid = s["id"]
        if len(s["queue"]) >= 3:
            continue
        want = []
        if not s["buildings"].get("shipyard"):
            want.append("shipyard")
        counts = s["buildings"]
        if counts.get("forge", 0) < 2:
            want.append("forge")
        if counts.get("archive", 0) < 1:
            want.append("archive")
        if counts.get("hive", 0) < 2:
            want.append("hive")
        want.append(rng.choice(["forge", "archive", "hive", "voidshield"]))
        for bid in want:
            if budget < data.BUILDINGS[bid]["cost"]:
                continue
            ok, _ = engine.can_build(state, fid, sid, bid)
            if ok:
                ok, _ = engine.queue_building(state, fid, sid, bid)
                if ok:
                    budget -= data.BUILDINGS[bid]["cost"]
                break


def _produce(state, fid, budget):
    avail = engine.available_ships(state, fid)
    systems = [s for s in engine.empire_systems(state, fid)
               if s["buildings"].get("shipyard", 0) > 0]
    for s in systems:
        if budget <= 0:
            break
        if len(s["queue"]) >= 3:
            continue
        # Keep at least one transport per fleet so expansion can continue.
        transports = sum(f["ships"].get("transport", 0)
                         for f in engine.empire_fleets(state, fid))
        if transports < 2 and "transport" in avail:
            pick = "transport"
        else:
            pick = next((x for x in SHIP_PRIORITY if x in avail), "frigate")
        if budget < data.SHIPS[pick]["cost"]:
            pick = "frigate" if budget >= data.SHIPS["frigate"]["cost"] else None
        if not pick:
            continue
        ok, _ = engine.queue_ship(state, fid, s["id"], pick)
        if ok:
            budget -= data.SHIPS[pick]["cost"]


def _expand(state, fid):
    fleets = engine.empire_fleets(state, fid)
    rng = random.Random(state["seed"] * 13 + state["turn"] * 101 + len(str(fid)))
    for fl in fleets:
        if fl["path"]:
            continue
        here = fl["system"]
        neighbors = state["adjacency"].get(here, [])
        # Neutral neighbours first: colonise with a transport.
        neutral = [n for n in neighbors if state["systems"][n]["owner"] is None]
        hostile = [n for n in neighbors
                   if state["systems"][n]["owner"] not in (None, fid)]
        if neutral and fl["ships"].get("transport", 0):
            engine.move_fleet(state, fl["id"], rng.choice(neutral))
            continue
        aggression = engine.get_empire(state, fid)["aggression"]
        if hostile and rng.random() < aggression:
            target = min(hostile, key=lambda n: engine.system_yields(
                state, n)["defense"])
            if engine.fleet_strength(state, fl) > 55 + 10 * aggression:
                engine.move_fleet(state, fl["id"], target)
                continue
        # Otherwise reinforce a border world.
        if not neutral and not hostile:
            frontier = [s["id"] for s in engine.empire_systems(state, fid)
                        if any(n not in (None, fid)
                               for n in state["adjacency"][s["id"]])]
            if frontier and rng.random() < 0.5:
                engine.move_fleet(state, fl["id"], rng.choice(frontier))


def take_turn(state, fid):
    """All decisions for one AI empire, called before engine.advance_turn()."""
    if not engine.get_empire(state, fid)["alive"]:
        return
    _pick_research(state, fid)
    e = engine.get_empire(state, fid)
    budget = e["credits"]
    _develop(state, fid, min(budget // 2, 160))
    _produce(state, fid, min(budget // 2, 160))
    _expand(state, fid)
