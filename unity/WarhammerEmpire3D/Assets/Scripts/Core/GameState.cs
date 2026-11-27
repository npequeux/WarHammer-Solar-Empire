using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace WarhammerEmpire
{
    public sealed class PlanetInfo
    {
        public string Type;
        public Color Color;
        public float Orbit, Size, Angle;
    }

    public sealed class QueueItem
    {
        public string Kind, Id;
        public float Progress, Work;
    }

    public sealed class StarSystem
    {
        public int Id;
        public string Name, StarType;
        public Color StarColor;
        public Vector2 MapPos;
        public Vector3 WorldPos;
        public List<PlanetInfo> Planets = new List<PlanetInfo>();
        public string Owner;
        public Dictionary<string, int> Buildings = new Dictionary<string, int>();
        public List<QueueItem> Queue = new List<QueueItem>();
        public float Progress;
    }

    public sealed class Fleet
    {
        public int Id;
        public string Owner, Name;
        public int System;
        public Dictionary<string, int> Ships = new Dictionary<string, int>();
        public List<int> Path = new List<int>();
        public Vector3[] BattlePositions;
    }

    public sealed class Empire
    {
        public string Id, Name;
        public Color Color;
        public int Credits, Capital;
        public List<string> Techs = new List<string>();
        public string Researching;
        public float ResearchProgress;
        public bool Alive = true;
        public float Aggression;
    }

    public sealed class BattleEvent
    {
        public int System;
        public List<int> Attackers = new List<int>();
        public List<int> Defenders = new List<int>();
        public string Attacker, Defender;
    }

    public sealed class GameState
    {
        public int Turn = 1, Seed, NextFleetId = 1;
        public List<StarSystem> Systems = new List<StarSystem>();
        public List<int[]> Lanes = new List<int[]>();
        public List<List<int>> Adjacency = new List<List<int>>();
        public Dictionary<string, Empire> Empires = new Dictionary<string, Empire>();
        public Dictionary<int, Fleet> Fleets = new Dictionary<int, Fleet>();
        public string Player = "imperium", GameOver;
        public List<string> Log = new List<string>();
        public List<BattleEvent> PendingBattles = new List<BattleEvent>();

        public StarSystem System(int id) { return Systems[id]; }
        public Empire GetEmpire(string id) { return Empires[id]; }
        public Fleet GetFleet(int id) { return Fleets.ContainsKey(id) ? Fleets[id] : null; }

        public List<StarSystem> EmpireSystems(string fid)
        {
            return Systems.Where(s => s.Owner == fid).ToList();
        }

        public List<Fleet> EmpireFleets(string fid)
        {
            return Fleets.Values.Where(f => f.Owner == fid).ToList();
        }

        public List<Fleet> SystemFleets(int sid)
        {
            return Fleets.Values.Where(f => f.System == sid).ToList();
        }

        public Color FactionColor(string fid)
        {
            return fid == null || !Empires.ContainsKey(fid)
                ? new Color(0.6f, 0.6f, 0.66f) : Empires[fid].Color;
        }

        // ------------------------------------------------------------ generation
        public static GameState NewGame(int seed)
        {
            var rng = new System.Random(seed);
            var st = new GameState { Seed = seed };
            var names = GameData.SystemNames.ToList();
            Shuffle(names, rng);

            const int count = 38;
            var points = new List<Vector2>();
            int attempts = 0;
            while (points.Count < count && attempts < 20000)
            {
                attempts++;
                float x = 95f + (float)rng.NextDouble() * 1410f;
                float y = 90f + (float)rng.NextDouble() * 840f;
                if (Math.Pow((x - 800) / 800.0, 2) + Math.Pow((y - 510) / 510.0, 2) > 1)
                    continue;
                if (points.All(p => Vector2.Distance(p, new Vector2(x, y)) > 135f))
                    points.Add(new Vector2(x, y));
            }
            while (points.Count < count)
                points.Add(new Vector2(100 + points.Count * 36, 400));

            for (int i = 0; i < count; i++)
            {
                var starCol = GameData.ParseColor(
                    new[] { "154,194,255", "236,238,250", "255,222,140",
                            "255,168,96", "255,116,92" }[rng.Next(5)]);
                var s = new StarSystem
                {
                    Id = i, Name = names[i], MapPos = points[i], StarColor = starCol,
                    StarType = GameData.StarTypes[rng.Next(GameData.StarTypes.Length)],
                    WorldPos = new Vector3((points[i].x - 800f) / 80f,
                        0.55f * Mathf.Sin(i * 1.7f),
                        (points[i].y - 510f) / 80f)
                };
                int planets = rng.Next(1, 4);
                for (int k = 0; k < planets; k++)
                {
                    var pt = GameData.PlanetTypes[rng.Next(GameData.PlanetTypes.Length)];
                    s.Planets.Add(new PlanetInfo
                    {
                        Type = pt[0],
                        Color = GameData.ParseColor(pt[1]),
                        Orbit = 0.78f + (float)rng.NextDouble() * 0.75f,
                        Size = 0.14f + rng.Next(3, 11) / 70f,
                        Angle = (float)rng.NextDouble() * Mathf.PI * 2
                    });
                }
                st.Systems.Add(s);
                st.Adjacency.Add(new List<int>());
            }

            // Nearest-neighbour lanes plus MST connectivity.
            var edges = new HashSet<string>();
            for (int a = 0; a < count; a++)
            {
                var near = Enumerable.Range(0, count).Where(b => b != a)
                    .OrderBy(b => Vector2.Distance(points[a], points[b])).Take(2);
                foreach (int b in near) edges.Add(Key(a, b));
            }
            var parent = Enumerable.Range(0, count).ToArray();
            var all = new List<Tuple<float, int, int>>();
            for (int a = 0; a < count; a++)
                for (int b = a + 1; b < count; b++)
                    all.Add(Tuple.Create(Vector2.Distance(points[a], points[b]), a, b));
            foreach (var e in all.OrderBy(e => e.Item1))
            {
                int ra = Find(parent, e.Item2), rb = Find(parent, e.Item3);
                if (ra != rb) { parent[ra] = rb; edges.Add(Key(e.Item2, e.Item3)); }
            }
            foreach (string k in edges.OrderBy(k => k))
            {
                string[] p = k.Split(':');
                int a = int.Parse(p[0]), b = int.Parse(p[1]);
                st.Lanes.Add(new[] { a, b });
                st.Adjacency[a].Add(b);
                st.Adjacency[b].Add(a);
            }

            var corners = new[] { new Vector2(0.22f, 0.25f), new Vector2(0.78f, 0.25f),
                new Vector2(0.22f, 0.75f), new Vector2(0.78f, 0.75f) };
            for (int f = 0; f < 4; f++)
            {
                string fid = GameData.FactionOrder[f];
                Vector2 target = new Vector2(corners[f].x * 1600, corners[f].y * 1020);
                int home = Enumerable.Range(0, count)
                    .OrderBy(i => Vector2.Distance(st.Systems[i].MapPos, target)).First();
                var s = st.Systems[home];
                s.Name = GameData.CapitalNames[fid][0];
                s.StarColor = GameData.ParseColor(GameData.CapitalNames[fid][1]);
                s.Owner = fid;
                s.Buildings["shipyard"] = 1;
                s.Buildings["forge"] = 1;
                s.Buildings["hive"] = 1;
                var def = GameData.Factions[fid];
                st.Empires[fid] = new Empire
                {
                    Id = fid, Name = def.Name, Color = def.Color, Credits = 130,
                    Capital = home,
                    Aggression = f == 0 ? 0.7f : (f == 1 ? 1f : (f == 2 ? 0.6f : 0.85f))
                };
                string fleetName = def.ShortName + " Expeditionary Fleet";
                st.NewFleet(fid, home,
                    new Dictionary<string, int> { ["frigate"] = 2, ["transport"] = 1 },
                    fleetName);
            }
            // Guarantee unique names.
            var used = new HashSet<string>(GameData.CapitalNames.Values.Select(v => v[0]));
            int spare = 0;
            foreach (var s in st.Systems)
                if (used.Contains(s.Name) && !st.Empires.Values.Any(e => e.Capital == s.Id))
                    s.Name = names.Where(n => !used.Contains(n)).Skip(spare++).DefaultIfEmpty(s.Name).First();

            st.Log.Add("The long night falls. The galaxy stirs.");
            return st;
        }

        static string Key(int a, int b) { return Math.Min(a, b) + ":" + Math.Max(a, b); }
        static int Find(int[] parent, int a)
        {
            while (parent[a] != a) { parent[a] = parent[parent[a]]; a = parent[a]; }
            return a;
        }
        static void Shuffle<T>(IList<T> list, System.Random rng)
        {
            for (int i = list.Count - 1; i > 0; i--)
            {
                int j = rng.Next(i + 1);
                T t = list[i]; list[i] = list[j]; list[j] = t;
            }
        }

        // --------------------------------------------------------------- actions
        public Fleet NewFleet(string owner, int system,
            Dictionary<string, int> ships, string name)
        {
            var f = new Fleet
            {
                Id = NextFleetId++, Owner = owner, System = system, Name = name,
                Ships = new Dictionary<string, int>(ships)
            };
            Fleets[f.Id] = f;
            return f;
        }

        public bool HasTech(string fid, string tid) { return GetEmpire(fid).Techs.Contains(tid); }

        public Dictionary<string, int> SystemYields(StarSystem s)
        {
            var y = new Dictionary<string, int>
            {
                ["credits"] = 0, ["production"] = 0, ["research"] = 0, ["defence"] = 0
            };
            if (s.Owner == null) return y;
            y["credits"] = 1; y["production"] = 1; y["defence"] = 1;
            foreach (var b in s.Buildings)
            {
                var d = GameData.Buildings[b.Key];
                y["credits"] += d.Credits * b.Value;
                y["production"] += d.Production * b.Value;
                y["research"] += d.Research * b.Value;
                y["defence"] += d.Defence * b.Value;
            }
            return y;
        }

        public Dictionary<string, int> EmpireYields(string fid)
        {
            var y = new Dictionary<string, int>
            {
                ["credits"] = 0, ["production"] = 0, ["research"] = 0, ["defence"] = 0
            };
            var sys = EmpireSystems(fid);
            foreach (var s in sys)
                foreach (var k in y.Keys.ToList())
                    y[k] += SystemYields(s)[k];
            if (HasTech(fid, "trade")) y["credits"] += sys.Count;
            if (HasTech(fid, "forges")) y["production"] += sys.Count;
            if (HasTech(fid, "archives")) y["research"] += sys.Count;
            if (HasTech(fid, "psyker")) y["research"] += sys.Count * 2;
            var fac = GameData.Factions[fid];
            y["credits"] = Mathf.RoundToInt(y["credits"] * fac.Economy);
            y["research"] = Mathf.RoundToInt(y["research"] * fac.Research);
            return y;
        }

        public bool CanBuild(string fid, int sid, string bid, out string why)
        {
            var s = System(sid);
            if (s.Owner != fid) { why = "You do not control this system"; return false; }
            if (s.Buildings.GetValueOrDefault(bid, 0) >= 3) { why = "Maximum level"; return false; }
            if (s.Queue.Count >= 6) { why = "Queue full"; return false; }
            if (GetEmpire(fid).Credits < GameData.Buildings[bid].Cost)
            { why = "Not enough credits"; return false; }
            why = ""; return true;
        }

        public bool QueueBuilding(string fid, int sid, string bid, out string why)
        {
            if (!CanBuild(fid, sid, bid, out why)) return false;
            GetEmpire(fid).Credits -= GameData.Buildings[bid].Cost;
            System(sid).Queue.Add(new QueueItem { Kind = "building", Id = bid,
                Work = GameData.Buildings[bid].Work });
            why = "Queued " + GameData.Buildings[bid].Name;
            return true;
        }

        public bool CanProduce(string fid, int sid, string ship, out string why)
        {
            var s = System(sid);
            if (s.Owner != fid) { why = "You do not control this system"; return false; }
            if (s.Buildings.GetValueOrDefault("shipyard", 0) < 1)
            { why = "Requires an Orbital Shipyard"; return false; }
            if (!ShipUnlocked(fid, ship)) { why = "Technology not researched"; return false; }
            if (s.Queue.Count >= 6) { why = "Queue full"; return false; }
            if (GetEmpire(fid).Credits < GameData.Ships[ship].Cost)
            { why = "Not enough credits"; return false; }
            why = ""; return true;
        }

        public bool ShipUnlocked(string fid, string ship)
        {
            if (ship == "cruiser") return HasTech(fid, "cruisers");
            if (ship == "battleship" || ship == "carrier") return HasTech(fid, "dreadnoughts");
            if (ship == "titan") return HasTech(fid, "titans");
            return true;
        }

        public bool QueueShip(string fid, int sid, string ship, out string why)
        {
            if (!CanProduce(fid, sid, ship, out why)) return false;
            GetEmpire(fid).Credits -= GameData.Ships[ship].Cost;
            System(sid).Queue.Add(new QueueItem { Kind = "ship", Id = ship,
                Work = GameData.Ships[ship].Work });
            why = "Queued " + GameData.Ships[ship].Name;
            return true;
        }

        public bool CanResearch(string fid, string tid, out string why)
        {
            var t = GameData.Techs[tid];
            if (HasTech(fid, tid)) { why = "Already known"; return false; }
            if (t.Prereq.Any(p => !HasTech(fid, p))) { why = "Missing prerequisite"; return false; }
            why = ""; return true;
        }

        public bool SetResearch(string fid, string tid, out string why)
        {
            if (!CanResearch(fid, tid, out why)) return false;
            var e = GetEmpire(fid);
            if (e.Researching != tid) { e.Researching = tid; e.ResearchProgress = 0; }
            why = "Researching " + GameData.Techs[tid].Name;
            return true;
        }

        public List<int> FindPath(int start, int goal)
        {
            if (start == goal) return new List<int>();
            var prev = new Dictionary<int, int> { [start] = -1 };
            var q = new Queue<int>(); q.Enqueue(start);
            while (q.Count > 0)
            {
                int cur = q.Dequeue();
                foreach (int nb in Adjacency[cur])
                {
                    if (prev.ContainsKey(nb)) continue;
                    prev[nb] = cur;
                    if (nb == goal)
                    {
                        var path = new List<int>();
                        int node = goal;
                        while (node != start) { path.Add(node); node = prev[node]; }
                        path.Reverse();
                        return path;
                    }
                    q.Enqueue(nb);
                }
            }
            return null;
        }

        public bool MoveFleet(int fid, int dest, out string why)
        {
            var f = GetFleet(fid);
            if (f == null || f.System == dest) { why = "Already there"; return false; }
            var path = FindPath(f.System, dest);
            if (path == null) { why = "No route"; return false; }
            f.Path = path;
            why = "Course laid in";
            return true;
        }

        public float FleetStrength(Fleet f)
        {
            var fac = GameData.Factions[f.Owner];
            float p = 0;
            foreach (var kv in f.Ships)
            {
                var d = GameData.Ships[kv.Key];
                p += kv.Value * (d.Hull + d.Damage * 4);
            }
            p *= fac.Hull * fac.Damage;
            if (HasTech(f.Owner, "plasma")) p *= 1.25f;
            if (HasTech(f.Owner, "voidshields")) p *= 1.25f;
            return p;
        }

        // -------------------------------------------------------------- turn loop
        public void CompleteQueue(StarSystem s, List<BattleEvent> events)
        {
            var fid = s.Owner;
            if (fid == null) { s.Progress = 0; return; }
            s.Progress += SystemYields(s)["production"];
            while (s.Queue.Count > 0 && s.Progress >= s.Queue[0].Work)
            {
                var item = s.Queue[0];
                s.Queue.RemoveAt(0);
                s.Progress -= item.Work;
                string msg;
                if (item.Kind == "building")
                {
                    s.Buildings[item.Id] = s.Buildings.GetValueOrDefault(item.Id, 0) + 1;
                    msg = s.Name + ": " + GameData.Buildings[item.Id].Name + " completed";
                }
                else
                {
                    var local = SystemFleets(s.Id).Where(f => f.Owner == fid).ToList();
                    if (local.Count > 0)
                    {
                        var target = local.OrderBy(f => f.Ships.Values.Sum()).First();
                        target.Ships[item.Id] = target.Ships.GetValueOrDefault(item.Id, 0) + 1;
                    }
                    else NewFleet(fid, s.Id,
                        new Dictionary<string, int> { [item.Id] = 1 },
                        GameData.Factions[fid].ShortName + " Fleet");
                    msg = s.Name + ": " + GameData.Ships[item.Id].Name + " launched";
                }
                Log.Add(msg);
                events.Add(null); // marker for a completed item
            }
        }

        public List<BattleEvent> AdvanceTurn()
        {
            var events = new List<BattleEvent>();
            PendingBattles.Clear();
            foreach (var e in Empires.Values)
            {
                if (!e.Alive) continue;
                var y = EmpireYields(e.Id);
                e.Credits += y["credits"];
                if (e.Researching != null)
                {
                    e.ResearchProgress += y["research"];
                    var t = GameData.Techs[e.Researching];
                    if (e.ResearchProgress >= t.Cost)
                    {
                        e.Techs.Add(e.Researching);
                        e.Researching = null;
                        e.ResearchProgress = 0;
                        Log.Add(e.Name + " researched " + t.Name);
                    }
                }
            }
            foreach (var s in Systems) CompleteQueue(s, events);

            var encounters = new Dictionary<int, List<int>>();
            foreach (var f in Fleets.Values.ToList())
            {
                if (f.Path.Count == 0 || !GetEmpire(f.Owner).Alive) continue;
                int steps = HasTech(f.Owner, "warp") ? 2 : 1;
                for (int i = 0; i < steps && f.Path.Count > 0; i++)
                {
                    f.System = f.Path[0];
                    f.Path.RemoveAt(0);
                    var s = System(f.System);
                    if (s.Owner == null && f.Ships.GetValueOrDefault("transport", 0) > 0)
                    {
                        f.Ships["transport"]--;
                        if (f.Ships["transport"] == 0) f.Ships.Remove("transport");
                        s.Owner = f.Owner;
                        s.Buildings.Clear();
                        Log.Add(GameData.Factions[f.Owner].ShortName + " colonised " + s.Name);
                    }
                    if (s.Owner != null && s.Owner != f.Owner)
                    {
                        if (!encounters.ContainsKey(f.System)) encounters[f.System] = new List<int>();
                        encounters[f.System].Add(f.Id);
                        break;
                    }
                }
            }
            foreach (var kv in encounters)
            {
                int sid = kv.Key;
                var present = new Dictionary<string, List<int>>();
                foreach (int id in kv.Value)
                {
                    var f = GetFleet(id);
                    if (!present.ContainsKey(f.Owner)) present[f.Owner] = new List<int>();
                    present[f.Owner].Add(id);
                }
                foreach (var f in SystemFleets(sid))
                {
                    if (f.Owner != System(sid).Owner) continue;
                    if (!present.ContainsKey(f.Owner)) present[f.Owner] = new List<int>();
                    present[f.Owner].Add(f.Id);
                }
                if (present.Count < 2) continue;
                string attacker = GetFleet(kv.Value[kv.Value.Count - 1]).Owner;
                var atk = present.ContainsKey(attacker) ? present[attacker] : new List<int>();
                var defs = present.Where(p => p.Key != attacker)
                    .SelectMany(p => p.Value).ToList();
                if (defs.Count == 0 && atk.Count > 1) { defs = atk.Skip(1).ToList(); atk = atk.Take(1).ToList(); }
                var ev = new BattleEvent
                {
                    System = sid, Attacker = attacker, Defender = System(sid).Owner,
                    Attackers = atk, Defenders = defs
                };
                PendingBattles.Add(ev);
                events.Add(ev);
                foreach (int id in atk.Concat(defs))
                {
                    var f = GetFleet(id);
                    if (f != null) { f.Path.Clear(); }
                }
            }
            CheckElimination(events);
            return events;
        }

        public void FinishTurn()
        {
            Turn++;
            PendingBattles.Clear();
            if (Log.Count > 60) Log = Log.Skip(Log.Count - 60).ToList();
        }

        public void CheckElimination(List<BattleEvent> events)
        {
            foreach (var e in Empires.Values.ToList())
            {
                if (!e.Alive) continue;
                if (EmpireSystems(e.Id).Count == 0)
                {
                    e.Alive = false;
                    foreach (var f in Fleets.Values.Where(f => f.Owner == e.Id).ToList())
                        Fleets.Remove(f.Id);
                    Log.Add(e.Name + " has been destroyed");
                }
            }
            var alive = Empires.Values.Count(e => e.Alive);
            if (!GetEmpire(Player).Alive) GameOver = "defeat";
            else if (alive == 1) GameOver = "victory";
        }

        // ----------------------------------------------------------- combat rules
        public BattleResult ResolveBattle(BattleEvent ev)
        {
            var rng = new System.Random(Seed * 7919 + Turn * 131 + ev.System * 17);
            float ap = ev.Attackers.Where(Fleets.ContainsKey)
                .Sum(id => FleetStrength(Fleets[id])) * (0.85f + 0.3f * (float)rng.NextDouble());
            float dp = ev.Defenders.Where(Fleets.ContainsKey)
                .Sum(id => FleetStrength(Fleets[id])) * (0.85f + 0.3f * (float)rng.NextDouble());
            dp += System(ev.System).Buildings.Values.Sum() * 10;
            bool win = ap >= dp;
            float lossA = win
                ? Mathf.Min(0.85f, 0.12f + 0.62f * (dp / Mathf.Max(ap, 1)))
                : 1f;
            float lossD = win ? 1f
                : Mathf.Min(0.85f, 0.12f + 0.62f * (ap / Mathf.Max(dp, 1)));
            return ApplyBattle(ev, Casualties(ev.Attackers, lossA),
                Casualties(ev.Defenders, lossD));
        }

        Dictionary<int, Dictionary<string, int>> Casualties(List<int> ids, float fraction)
        {
            var result = new Dictionary<int, Dictionary<string, int>>();
            foreach (int id in ids)
            {
                var f = GetFleet(id);
                if (f == null) continue;
                var losses = new Dictionary<string, int>();
                foreach (var kv in f.Ships)
                {
                    int n = fraction >= 1f ? kv.Value : Mathf.FloorToInt(kv.Value * fraction);
                    if (n > 0) losses[kv.Key] = Mathf.Min(n, kv.Value);
                }
                result[id] = losses;
            }
            return result;
        }

        public BattleResult ApplyBattle(BattleEvent ev,
            Dictionary<int, Dictionary<string, int>> lossesA,
            Dictionary<int, Dictionary<string, int>> lossesD)
        {
            foreach (var kv in lossesA.Concat(lossesD))
            {
                var f = GetFleet(kv.Key);
                if (f == null) continue;
                foreach (var l in kv.Value)
                {
                    int left = f.Ships.GetValueOrDefault(l.Key, 0) - l.Value;
                    if (left <= 0) f.Ships.Remove(l.Key); else f.Ships[l.Key] = left;
                }
                if (f.Ships.Count == 0) Fleets.Remove(kv.Key);
            }
            var survivorsA = ev.Attackers.Where(Fleets.ContainsKey).ToList();
            var survivorsD = ev.Defenders.Where(Fleets.ContainsKey).ToList();
            var s = System(ev.System);
            bool combat = survivorsA.Any(id => Fleets[id].Ships.Any(kv => kv.Key != "transport"));
            bool captured = false;
            if (combat && survivorsD.Count == 0 && s.Owner != ev.Attacker)
            {
                s.Owner = ev.Attacker;
                foreach (var b in s.Buildings.Keys.ToList())
                {
                    s.Buildings[b]--;
                    if (s.Buildings[b] <= 0) s.Buildings.Remove(b);
                }
                captured = true;
                Log.Add(GameData.Factions[ev.Attacker].ShortName + " captured " + s.Name);
            }
            CheckElimination(new List<BattleEvent>());
            return new BattleResult { Captured = captured };
        }
    }

    public sealed class BattleResult { public bool Captured; }
}
