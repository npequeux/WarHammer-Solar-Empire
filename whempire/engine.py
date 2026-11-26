"""Pure-Python game engine. No pygame imports: fully headless / JSON-serialisable."""

import json
import random
from collections import deque

from . import data

WORLD_W = 1600
WORLD_H = 1020

SHIP_PREREQ = {
    "frigate": [], "transport": [], "cruiser": ["cruisers"],
    "battleship": ["dreadnoughts"], "carrier": ["dreadnoughts"],
    "titan": ["titans"],
}


# ------------------------------------------------------------------ lookup
def get_system(state, sid):
    return state["systems"][sid]


def get_fleet(state, fid):
    return state["fleets"].get(fid)


def get_empire(state, fid):
    return state["empires"].get(fid)


def empire_systems(state, fid):
    return [s for s in state["systems"] if s["owner"] == fid]


def empire_fleets(state, fid):
    return [f for f in state["fleets"].values() if f["owner"] == fid]


def system_fleets(state, sid):
    return [f for f in state["fleets"].values() if f["system"] == sid]


def faction_color(state, fid):
    if fid is None or fid not in state["empires"]:
        return (150, 150, 165)
    return data.FACTIONS[fid]["color"]


# -------------------------------------------------------------- generation
def new_game(seed=None, player_faction="imperium"):
    seed = seed if seed is not None else random.randrange(1, 2**31)
    rng = random.Random(seed)
    names = data.SYSTEM_NAMES[:]
    rng.shuffle(names)

    points = []
    attempts = 0
    while len(points) < 38 and attempts < 20000:
        attempts += 1
        x = rng.uniform(100, WORLD_W - 100)
        y = rng.uniform(90, WORLD_H - 90)
        # Slight elliptical bias so the galaxy reads as a disc.
        nx = (x - WORLD_W / 2) / (WORLD_W / 2)
        ny = (y - WORLD_H / 2) / (WORLD_H / 2)
        if nx * nx + ny * ny > 1.0:
            continue
        if all((x - px) ** 2 + (y - py) ** 2 > 135 ** 2 for px, py in points):
            points.append((x, y))
    points = points[:38]

    systems = []
    for i, (x, y) in enumerate(points):
        star = rng.choice(data.STAR_TYPES)
        planets = []
        for _ in range(rng.randint(1, 3)):
            ptype, pcol = rng.choice(data.PLANET_TYPES)
            planets.append({
                "type": ptype,
                "color": list(pcol),
                "orbit": rng.uniform(26, 62),
                "size": rng.randint(5, 10),
                "angle": rng.uniform(0, 6.283),
            })
        systems.append({
            "id": i, "name": names[i % len(names)], "x": x, "y": y,
            "star_name": star[0], "star_color": list(star[1]),
            "planets": planets, "owner": None, "buildings": {},
            "queue": [], "progress": 0.0,
        })

    # Connect each system to its two nearest neighbours, then add an MST so
    # the whole map is traversable, then drop redundant long edges.
    pairs = {}
    for a in range(len(systems)):
        d = sorted(
            (b, (systems[a]["x"] - systems[b]["x"]) ** 2 +
             (systems[a]["y"] - systems[b]["y"]) ** 2)
            for b in range(len(systems)) if b != a
        )
        for b, _ in d[:2]:
            pairs[tuple(sorted((a, b)))] = True
    # Kruskal-style connectivity pass.
    parent = list(range(len(systems)))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    all_pairs = sorted(
        ((systems[a]["x"] - systems[b]["x"]) ** 2 +
         (systems[a]["y"] - systems[b]["y"]) ** 2, a, b)
        for a in range(len(systems)) for b in range(a + 1, len(systems))
    )
    for _, a, b in all_pairs:
        if find(a) != find(b):
            parent[find(a)] = find(b)
            pairs[tuple(sorted((a, b)))] = True
    lanes = [list(k) for k in sorted(pairs)]
    adjacency = {i: [] for i in range(len(systems))}
    for a, b in lanes:
        adjacency[a].append(b)
        adjacency[b].append(a)

    # Four capitals at the corners of the galaxy.
    corners = [(0.22, 0.25), (0.78, 0.25), (0.22, 0.75), (0.78, 0.75)]
    homes = []
    for cx, cy in corners:
        target = (cx * WORLD_W, cy * WORLD_H)
        homes.append(min(
            range(len(systems)),
            key=lambda i: (systems[i]["x"] - target[0]) ** 2 +
                          (systems[i]["y"] - target[1]) ** 2,
        ))

    capital_names = {
        "imperium": "Terra", "orks": "Armageddon",
        "eldar": "Elysium", "chaos": "Acheron",
    }
    reserved = set(capital_names.values())
    spare = [n for n in data.SYSTEM_NAMES if n not in reserved]
    rng.shuffle(spare)
    spare_i = 0
    for s in systems:
        if s["name"] in reserved and s["id"] not in homes:
            s["name"] = spare[spare_i]
            spare_i += 1
    empires = {}
    fleets = {}
    fid_counter = 1
    for fid, home in zip(data.FACTION_ORDER, homes):
        s = systems[home]
        s["name"] = capital_names[fid]
        s["owner"] = fid
        s["buildings"] = {"shipyard": 1, "forge": 1, "hive": 1}
        s["star_color"] = list(data.FACTIONS[fid]["color"])
        empires[fid] = {
            "id": fid, "name": data.FACTIONS[fid]["name"],
            "color": list(data.FACTIONS[fid]["color"]),
            "credits": 130, "techs": [], "researching": None,
            "research_progress": 0.0, "capital": home, "alive": True,
            "aggression": {"imperium": 0.7, "orks": 1.0,
                           "eldar": 0.6, "chaos": 0.85}[fid],
        }
        flid = fid_counter
        fid_counter += 1
        fleets[flid] = {
            "id": flid, "owner": fid, "system": home,
            "ships": {"frigate": 2, "transport": 1},
            "name": data.FACTIONS[fid]["short"] + " Expeditionary Fleet",
            "target": None, "path": [],
        }

    return {
        "version": 1, "seed": seed, "turn": 1,
        "systems": systems, "lanes": lanes, "adjacency": adjacency,
        "empires": empires, "fleets": fleets,
        "fleet_counter": fid_counter, "player": player_faction,
        "log": ["The long night falls. The galaxy stirs."],
        "pending_battles": [], "game_over": None,
    }


# --------------------------------------------------------------- economics
def system_yields(state, sid):
    s = get_system(state, sid)
    if s["owner"] is None:
        return {"credits": 0, "production": 0, "research": 0, "defense": 0}
    out = {"credits": 1, "production": 1, "research": 0, "defense": 1}
    for bid, lvl in s["buildings"].items():
        b = data.BUILDINGS[bid]
        for key in ("credits", "production", "research", "defense"):
            out[key] += b.get(key, 0) * lvl
    return out


def has_tech(state, fid, tid):
    return tid in get_empire(state, fid)["techs"]


def empire_yields(state, fid):
    out = {"credits": 0, "production": 0, "research": 0, "defense": 0}
    techs = get_empire(state, fid)["techs"]
    for sid in [s["id"] for s in empire_systems(state, fid)]:
        y = system_yields(state, sid)
        for k in out:
            out[k] += y[k]
    out["credits"] += len([s for s in empire_systems(state, fid) if s["owner"] == fid]) if "trade" in techs else 0
    if "forges" in techs:
        out["production"] += len(empire_systems(state, fid))
    if "archives" in techs:
        out["research"] += len(empire_systems(state, fid))
    if "psyker" in techs:
        out["research"] += 2 * len(empire_systems(state, fid))
    fac = data.FACTIONS[fid]
    out["credits"] = int(out["credits"] * fac["economy"])
    out["research"] = int(out["research"] * fac["research"])
    return out


def available_ships(state, fid):
    return [sid for sid in data.SHIP_ORDER
            if all(has_tech(state, fid, t) for t in SHIP_PREREQ[sid])]


def can_build(state, fid, sid, bid):
    s = get_system(state, sid)
    if s["owner"] != fid:
        return False, "You do not control this system"
    if s["buildings"].get(bid, 0) >= 3:
        return False, "Already at maximum level"
    if sum(1 for q in s["queue"] if q["kind"] == "building" and q["id"] == bid):
        return False, "Already queued"
    if len(s["queue"]) >= 6:
        return False, "Production queue full"
    if get_empire(state, fid)["credits"] < data.BUILDINGS[bid]["cost"]:
        return False, "Not enough credits"
    return True, ""


def queue_building(state, fid, sid, bid):
    ok, why = can_build(state, fid, sid, bid)
    if not ok:
        return False, why
    get_empire(state, fid)["credits"] -= data.BUILDINGS[bid]["cost"]
    get_system(state, sid)["queue"].append(
        {"kind": "building", "id": bid, "progress": 0,
         "work": data.BUILDINGS[bid]["time"]})
    return True, "Queued " + data.BUILDINGS[bid]["name"]


def can_produce(state, fid, sid, ship):
    s = get_system(state, sid)
    if s["owner"] != fid:
        return False, "You do not control this system"
    if s["buildings"].get("shipyard", 0) < 1:
        return False, "Requires an Orbital Shipyard"
    if ship not in available_ships(state, fid):
        return False, "Technology not researched"
    if len(s["queue"]) >= 6:
        return False, "Production queue full"
    if get_empire(state, fid)["credits"] < data.SHIPS[ship]["cost"]:
        return False, "Not enough credits"
    return True, ""


def queue_ship(state, fid, sid, ship):
    ok, why = can_produce(state, fid, sid, ship)
    if not ok:
        return False, why
    get_empire(state, fid)["credits"] -= data.SHIPS[ship]["cost"]
    get_system(state, sid)["queue"].append(
        {"kind": "ship", "id": ship, "progress": 0,
         "work": data.SHIPS[ship]["time"]})
    return True, "Queued " + data.SHIPS[ship]["name"]


def can_research(state, fid, tid):
    t = data.TECHS.get(tid)
    e = get_empire(state, fid)
    if not t or tid in e["techs"]:
        return False, "Already known"
    if any(p not in e["techs"] for p in t["prereq"]):
        return False, "Missing prerequisite"
    return True, ""


def set_research(state, fid, tid):
    ok, why = can_research(state, fid, tid)
    if not ok:
        return False, why
    e = get_empire(state, fid)
    if e["researching"] != tid:
        e["researching"] = tid
        e["research_progress"] = 0.0
    return True, "Researching " + data.TECHS[tid]["name"]


def new_fleet(state, owner, sid, ships, name=None):
    fid = state["fleet_counter"]
    state["fleet_counter"] += 1
    state["fleets"][fid] = {
        "id": fid, "owner": owner, "system": sid,
        "ships": dict(ships), "name": name or data.FACTIONS[owner]["short"] + " Fleet",
        "target": None, "path": [],
    }
    return fid


def fleet_strength(state, fleet):
    """Combat power used by the strategic layer and the auto-resolver."""
    fid = fleet["owner"]
    fac = data.FACTIONS.get(fid, data.FACTIONS["imperium"])
    power = 0.0
    for ship, count in fleet["ships"].items():
        d = data.SHIPS[ship]
        power += count * (d["hull"] + d["damage"] * 4)
    power *= fac["hull"] * fac["damage"]
    if "plasma" in get_empire(state, fid)["techs"]:
        power *= 1.25
    if "voidshields" in get_empire(state, fid)["techs"]:
        power *= 1.25
    return power


def find_path(state, start, goal):
    if start == goal:
        return []
    adj = state["adjacency"]
    prev = {start: None}
    q = deque([start])
    while q:
        cur = q.popleft()
        for nb in adj.get(cur, []):
            if nb not in prev:
                prev[nb] = cur
                if nb == goal:
                    path = []
                    node = goal
                    while node != start:
                        path.append(node)
                        node = prev[node]
                    return list(reversed(path))
                q.append(nb)
    return None


def move_fleet(state, fleet_id, dest):
    fleet = get_fleet(state, fleet_id)
    if not fleet or fleet["system"] == dest:
        return False, "Already there"
    path = find_path(state, fleet["system"], dest)
    if not path:
        return False, "No route"
    fleet["path"] = path
    fleet["target"] = dest
    return True, "Course laid in"


# --------------------------------------------------------------- turn loop
def _complete_queue(state, sid, events):
    s = get_system(state, sid)
    fid = s["owner"]
    if fid is None:
        s["progress"] = 0.0
        return
    y = system_yields(state, sid)
    s["progress"] += y["production"]
    while s["queue"] and s["progress"] >= s["queue"][0]["work"]:
        item = s["queue"].pop(0)
        s["progress"] -= item["work"]
        if item["kind"] == "building":
            s["buildings"][item["id"]] = s["buildings"].get(item["id"], 0) + 1
            msg = "%s: %s completed" % (s["name"], data.BUILDINGS[item["id"]]["name"])
        else:
            ships = get_empire(state, fid)["techs"]
            local = [f for f in system_fleets(state, sid) if f["owner"] == fid]
            if local:
                target = min(local, key=lambda f: len(f["ships"]))
                target["ships"][item["id"]] = target["ships"].get(item["id"], 0) + 1
            else:
                new_fleet(state, fid, sid, {item["id"]: 1})
            msg = "%s: %s launched" % (s["name"], data.SHIPS[item["id"]]["name"])
        s["log"] = s.get("log", [])
        state["log"].append(msg)
        events.append({"type": "built", "message": msg, "system": sid})


def _income(state, events):
    for fid, e in state["empires"].items():
        if not e["alive"]:
            continue
        y = empire_yields(state, fid)
        e["credits"] += y["credits"]
        if e["researching"]:
            e["research_progress"] += y["research"]
            t = data.TECHS[e["researching"]]
            if e["research_progress"] >= t["cost"]:
                e["techs"].append(e["researching"])
                e["researching"] = None
                e["research_progress"] = 0.0
                msg = "%s researched %s" % (e["name"], t["name"])
                state["log"].append(msg)
                events.append({"type": "tech", "message": msg, "empire": fid})


def _advance_fleets(state, events):
    battles = {}
    for fleet in list(state["fleets"].values()):
        if not fleet["path"] or not get_empire(state, fleet["owner"])["alive"]:
            continue
        fid = fleet["owner"]
        steps = 2 if "warp" in get_empire(state, fid)["techs"] else 1
        for _ in range(steps):
            if not fleet["path"]:
                break
            fleet["system"] = fleet["path"].pop(0)
            sid = fleet["system"]
            s = get_system(state, sid)
            # Colonise neutral systems with transports.
            if s["owner"] is None and fleet["ships"].get("transport", 0) > 0:
                fleet["ships"]["transport"] -= 1
                if fleet["ships"]["transport"] == 0:
                    del fleet["ships"]["transport"]
                s["owner"] = fid
                s["buildings"] = {}
                msg = "%s colonised %s" % (data.FACTIONS[fid]["short"], s["name"])
                state["log"].append(msg)
                events.append({"type": "colonized", "message": msg,
                               "system": sid, "empire": fid})
            fleet["target"] = fleet["path"][-1] if fleet["path"] else None
            if s["owner"] and s["owner"] != fid:
                key = sid
                battles.setdefault(key, {"system": sid, "fleets": []})
                battles[key]["fleets"].append(fleet["id"])
                break
    # Add stationary defenders and build battle events.
    for sid, b in battles.items():
        present = {}
        for flid in b["fleets"]:
            fl = get_fleet(state, flid)
            present.setdefault(fl["owner"], []).append(flid)
        for fl in system_fleets(state, sid):
            if fl["owner"] != state["systems"][sid]["owner"]:
                continue
            present.setdefault(fl["owner"], []).append(fl["id"])
        owners = [o for o, ids in present.items() if ids]
        if len(owners) < 2:
            for o, ids in present.items():
                for flid in ids:
                    fl = get_fleet(state, flid)
                    fl["path"] = []
            continue
        # Attacker = the side that just moved in (last in the list).
        atk_owner = get_fleet(state, b["fleets"][-1])["owner"]
        def_owner = get_system(state, sid)["owner"]
        atk = present.pop(atk_owner, [])
        rest = [x for ids in present.values() for x in ids]
        defs = rest if def_owner != atk_owner else []
        if not defs:
            # Multiple attackers: treat all but the first as defenders for resolution.
            defs = atk[1:]
            atk = atk[:1]
        event = {"type": "battle", "system": sid, "attackers": atk,
                 "defenders": defs, "attacker": atk_owner,
                 "defender": def_owner, "resolved": False}
        state["pending_battles"].append(event)
        events.append(event)
        for flid in atk + defs:
            fl = get_fleet(state, flid)
            fl["path"] = []
            fl["target"] = None


def advance_turn(state):
    """Run one full turn. Returns a list of events (battles need resolution)."""
    events = []
    if state["game_over"]:
        return events
    state["pending_battles"] = []
    _income(state, events)
    for s in state["systems"]:
        _complete_queue(state, s["id"], events)
    _advance_fleets(state, events)
    _check_elimination(state, events)
    return events


def _check_elimination(state, events):
    for fid, e in state["empires"].items():
        if not e["alive"]:
            continue
        alive = any(s["owner"] == fid for s in state["systems"])
        if not alive:
            e["alive"] = False
            for fl in list(state["fleets"].values()):
                if fl["owner"] == fid:
                    del state["fleets"][fl["id"]]
            msg = e["name"] + " has been destroyed"
            state["log"].append(msg)
            events.append({"type": "eliminated", "message": msg, "empire": fid})
    alive = [fid for fid, e in state["empires"].items() if e["alive"]]
    if state["player"] not in alive:
        state["game_over"] = "defeat"
    elif len(alive) == 1:
        state["game_over"] = "victory"


def finish_turn(state):
    state["turn"] += 1
    state["pending_battles"] = []
    if len(state["log"]) > 60:
        state["log"] = state["log"][-60:]


# ------------------------------------------------------------------ combat
def resolve_battle(state, event):
    """Auto-resolve a battle deterministically, then apply the result."""
    rng = random.Random(state["seed"] * 7919 + state["turn"] * 131 +
                        event["system"] * 17)
    aids, dids = event["attackers"], event["defenders"]
    ap = sum(fleet_strength(state, get_fleet(state, i)) for i in aids)
    dp = sum(fleet_strength(state, get_fleet(state, i)) for i in dids)
    s = get_system(state, event["system"])
    y = system_yields(state, event["system"]) if s["owner"] else {
        "defense": 0, "credits": 0, "production": 0, "research": 0}
    dp += y["defense"] * 10
    ap *= rng.uniform(0.85, 1.15)
    dp *= rng.uniform(0.85, 1.15)

    if ap >= dp:
        loss = min(0.85, 0.12 + 0.62 * (dp / max(ap, 1)))
        return apply_battle_result(state, event, _losses(state, aids, loss),
                                   _losses(state, dids, 1.0))
    loss = min(0.85, 0.12 + 0.62 * (ap / max(dp, 1)))
    return apply_battle_result(state, event, _losses(state, aids, 1.0),
                               _losses(state, dids, loss))


def _losses(state, fleet_ids, fraction):
    out = {}
    for flid in fleet_ids:
        fl = get_fleet(state, flid)
        if not fl:
            continue
        out[flid] = {}
        for ship, count in fl["ships"].items():
            n = int(count * fraction)
            if fraction >= 1.0:
                n = count
            if n > 0:
                out[flid][ship] = min(n, count)
    return out


def apply_battle_result(state, event, attacker_losses, defender_losses):
    """Apply casualty dicts {fleet_id: {ship_type: count}} to a battle event."""
    for flid, losses in list(attacker_losses.items()) + list(defender_losses.items()):
        fl = get_fleet(state, flid)
        if not fl:
            continue
        for ship, n in losses.items():
            fl["ships"][ship] = max(0, fl["ships"].get(ship, 0) - n)
            if fl["ships"][ship] == 0:
                del fl["ships"][ship]
        if not fl["ships"]:
            del state["fleets"][flid]
    sid = event["system"]
    survivors_a = [i for i in event["attackers"] if i in state["fleets"]]
    survivors_d = [i for i in event["defenders"] if i in state["fleets"]]
    combat_a = any(
        k != "transport" and v > 0
        for i in survivors_a for k, v in get_fleet(state, i)["ships"].items())
    s = get_system(state, sid)
    captured = False
    if combat_a and not survivors_d and s["owner"] != event["attacker"]:
        old = s["owner"]
        s["owner"] = event["attacker"]
        for k in list(s["buildings"]):
            s["buildings"][k] -= 1
            if s["buildings"][k] <= 0:
                del s["buildings"][k]
        captured = True
        msg = "%s captured %s" % (data.FACTIONS[event["attacker"]]["short"], s["name"])
        state["log"].append(msg)
    elif not survivors_a and not survivors_d:
        msg = "%s: mutual destruction" % s["name"]
        state["log"].append(msg)
    event["resolved"] = True
    # Surviving fleets stay in the contested system.
    for flid in survivors_a + survivors_d:
        get_fleet(state, flid)["system"] = sid
    _check_elimination(state, [])
    return {"captured": captured, "survivors_a": survivors_a,
            "survivors_d": survivors_d, "attacker": event["attacker"],
            "defender": event["defender"], "system": sid}


# -------------------------------------------------------------- save/load
def serialize(state):
    return json.dumps(state, separators=(",", ":"))


def load_game(raw):
    state = json.loads(raw)
    state.setdefault("pending_battles", [])
    state.setdefault("game_over", None)
    for s in state["systems"]:
        s.setdefault("progress", 0.0)
        s.setdefault("buildings", {})
        s.setdefault("queue", [])
    return state
