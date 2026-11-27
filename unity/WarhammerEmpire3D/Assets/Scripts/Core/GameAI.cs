using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace WarhammerEmpire
{
    public static class GameAI
    {
        static readonly string[] TechPriority =
        {
            "forges", "archives", "cruisers", "voidshields", "trade",
            "plasma", "armor", "dreadnoughts", "impulse", "psyker", "warp", "titans"
        };

        public static void TakeTurn(GameState st, string fid)
        {
            var e = st.GetEmpire(fid);
            if (!e.Alive) return;
            if (e.Researching == null)
            {
                foreach (string t in TechPriority.Concat(GameData.TechOrder))
                {
                    string why;
                    if (st.SetResearch(fid, t, out why)) break;
                }
            }
            var rng = new System.Random(st.Seed + st.Turn * 31 + fid.Length * 7);
            int budget = e.Credits / 2;
            var systems = st.EmpireSystems(fid)
                .OrderBy(s => s.Id == e.Capital ? 0 : 1).ToList();
            foreach (var s in systems)
            {
                if (budget <= 0 || s.Queue.Count >= 3) continue;
                var wanted = new List<string>();
                if (s.Buildings.GetValueOrDefault("shipyard", 0) == 0) wanted.Add("shipyard");
                if (s.Buildings.GetValueOrDefault("forge", 0) < 2) wanted.Add("forge");
                if (s.Buildings.GetValueOrDefault("archive", 0) < 1) wanted.Add("archive");
                wanted.Add(new[] { "forge", "archive", "hive", "voidshield" }[rng.Next(4)]);
                foreach (string b in wanted)
                {
                    string why;
                    if (st.QueueBuilding(fid, s.Id, b, out why))
                    {
                        budget -= GameData.Buildings[b].Cost;
                        break;
                    }
                }
            }
            foreach (var s in st.EmpireSystems(fid)
                .Where(s => s.Buildings.GetValueOrDefault("shipyard", 0) > 0))
            {
                if (budget <= 0 || s.Queue.Count >= 3) continue;
                int transports = st.EmpireFleets(fid)
                    .Sum(f => f.Ships.GetValueOrDefault("transport", 0));
                var unlocked = new[] { "titan", "battleship", "carrier", "cruiser", "frigate" }
                    .Where(sh => st.ShipUnlocked(fid, sh)).ToList();
                string pick = transports < 2 ? "transport"
                    : (unlocked.Count > 0 ? unlocked[0] : "frigate");
                if (budget < GameData.Ships[pick].Cost) pick = "frigate";
                string why;
                if (st.QueueShip(fid, s.Id, pick, out why)) budget -= GameData.Ships[pick].Cost;
            }

            foreach (var f in st.EmpireFleets(fid))
            {
                if (f.Path.Count > 0) continue;
                var neighbours = st.Adjacency[f.System];
                var neutral = neighbours.Where(n => st.System(n).Owner == null).ToList();
                var hostile = neighbours.Where(n =>
                    st.System(n).Owner != null && st.System(n).Owner != fid).ToList();
                if (neutral.Count > 0 && f.Ships.GetValueOrDefault("transport", 0) > 0)
                {
                    string why;
                    st.MoveFleet(f.Id, neutral[rng.Next(neutral.Count)], out why);
                    continue;
                }
                if (hostile.Count > 0 && rng.NextDouble() < e.Aggression &&
                    st.FleetStrength(f) > 55 + 10 * e.Aggression)
                {
                    int target = hostile.OrderBy(n => st.SystemYields(st.System(n))["defence"]).First();
                    string why;
                    st.MoveFleet(f.Id, target, out why);
                    continue;
                }
                if (neutral.Count == 0 && hostile.Count == 0 && rng.NextDouble() < 0.5)
                {
                    var frontier = st.EmpireSystems(fid).Where(s =>
                        st.Adjacency[s.Id].Any(n => n < 0 || st.System(n).Owner != fid)).ToList();
                    if (frontier.Count > 0)
                    {
                        string why;
                        st.MoveFleet(f.Id, frontier[rng.Next(frontier.Count)].Id, out why);
                    }
                }
            }
        }
    }
}
