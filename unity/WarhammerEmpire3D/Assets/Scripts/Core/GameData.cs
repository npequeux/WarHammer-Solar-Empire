using System.Collections.Generic;
using UnityEngine;

namespace WarhammerEmpire
{
    public sealed class FactionDef
    {
        public string Id, Name, ShortName, Motto, Style;
        public Color Color;
        public float Hull, Damage, Speed, Economy, Research;
        public FactionDef(string id, string name, string shortName, string motto,
            Color color, float hull, float damage, float speed, float economy,
            float research, string style)
        {
            Id = id; Name = name; ShortName = shortName; Motto = motto;
            Color = color; Hull = hull; Damage = damage; Speed = speed;
            Economy = economy; Research = research; Style = style;
        }
    }

    public sealed class ShipDef
    {
        public string Id, Name;
        public float Hull, Damage, Range, Speed;
        public int Cost, Work;
        public bool Colonizer;
        public ShipDef(string id, string name, float hull, float damage,
            float range, float speed, int cost, int work, bool colonizer = false)
        {
            Id = id; Name = name; Hull = hull; Damage = damage; Range = range;
            Speed = speed; Cost = cost; Work = work; Colonizer = colonizer;
        }
    }

    public sealed class BuildingDef
    {
        public string Id, Name, Icon, Desc;
        public int Cost, Work, Credits, Production, Research, Defence;
        public bool Shipyard;
        public BuildingDef(string id, string name, string icon, string desc,
            int cost, int work, int credits, int production, int research,
            int defence, bool shipyard = false)
        {
            Id = id; Name = name; Icon = icon; Desc = desc; Cost = cost; Work = work;
            Credits = credits; Production = production; Research = research;
            Defence = defence; Shipyard = shipyard;
        }
    }

    public sealed class TechDef
    {
        public string Id, Name, Desc;
        public int Cost, Column, Row;
        public string[] Prereq;
        public TechDef(string id, string name, string desc, int cost,
            int column, int row, string[] prereq)
        {
            Id = id; Name = name; Desc = desc; Cost = cost; Column = column;
            Row = row; Prereq = prereq;
        }
    }

    public static class GameData
    {
        public static readonly string[] FactionOrder =
            { "imperium", "orks", "eldar", "chaos" };

        public static readonly Dictionary<string, FactionDef> Factions =
            new Dictionary<string, FactionDef>
            {
                ["imperium"] = new FactionDef("imperium", "Imperium of Man",
                    "Imperium", "For the Emperor!", RGB(236, 196, 96),
                    1.15f, 1f, 1f, 1f, 1f, "imperium"),
                ["orks"] = new FactionDef("orks", "Ork Waaagh!", "Orks",
                    "We'z gonna krump 'em!", RGB(118, 190, 86),
                    0.90f, 1.25f, 1f, 1.05f, 0.85f, "ork"),
                ["eldar"] = new FactionDef("eldar", "Aeldari Asuryani", "Aeldari",
                    "The Aeldari shall endure", RGB(186, 138, 232),
                    0.90f, 1f, 1.25f, 1f, 1.10f, "eldar"),
                ["chaos"] = new FactionDef("chaos", "Chaos Legion", "Chaos",
                    "Blood for the Blood God!", RGB(224, 84, 84),
                    1f, 1.05f, 1f, 1f, 1.25f, "chaos")
            };

        public static readonly string[] ShipOrder =
            { "frigate", "cruiser", "battleship", "carrier", "transport", "titan" };

        public static readonly Dictionary<string, ShipDef> Ships =
            new Dictionary<string, ShipDef>
            {
                ["frigate"] = new ShipDef("frigate", "Frigate", 30, 7, 3.4f, 1.15f, 28, 2),
                ["cruiser"] = new ShipDef("cruiser", "Cruiser", 70, 14, 4.2f, 0.90f, 68, 3),
                ["battleship"] = new ShipDef("battleship", "Battleship", 160, 28,
                    5.4f, 0.62f, 160, 4),
                ["carrier"] = new ShipDef("carrier", "Carrier", 115, 11, 6.2f, 0.55f, 135, 4),
                ["transport"] = new ShipDef("transport", "Transport", 24, 0, 0,
                    1f, 18, 1, true),
                ["titan"] = new ShipDef("titan", "Titan", 340, 58, 6.6f, 0.45f, 320, 6)
            };

        public static readonly string[] BuildingOrder =
            { "hive", "forge", "archive", "shipyard", "voidshield", "temple" };

        public static readonly Dictionary<string, BuildingDef> Buildings =
            new Dictionary<string, BuildingDef>
            {
                ["hive"] = new BuildingDef("hive", "Hive Spire", "H",
                    "+3 credits / turn", 40, 2, 3, 0, 0, 1),
                ["forge"] = new BuildingDef("forge", "Forge World", "F",
                    "+3 production / turn", 55, 2, 0, 3, 0, 0),
                ["archive"] = new BuildingDef("archive", "Cogitate Archive", "A",
                    "+3 research / turn", 60, 2, 0, 0, 3, 0),
                ["shipyard"] = new BuildingDef("shipyard", "Orbital Shipyard", "S",
                    "Unlocks ship construction", 80, 3, 0, 1, 0, 1, true),
                ["voidshield"] = new BuildingDef("voidshield", "Void Shield", "V",
                    "+5 system defence", 70, 2, 0, 0, 0, 5),
                ["temple"] = new BuildingDef("temple", "Psyker Temple", "P",
                    "+2 research, +2 credits", 90, 3, 2, 0, 2, 0)
            };

        public static readonly string[] TechOrder =
            { "impulse", "plasma", "voidshields", "trade", "forges", "archives",
              "warp", "cruisers", "armor", "dreadnoughts", "psyker", "titans" };

        public static readonly Dictionary<string, TechDef> Techs =
            new Dictionary<string, TechDef>
            {
                ["impulse"] = new TechDef("impulse", "Impulse Drives",
                    "+20% fleet speed", 55, 0, 0, new string[0]),
                ["plasma"] = new TechDef("plasma", "Plasma Weaponry",
                    "+25% weapon damage", 65, 1, 0, new string[0]),
                ["voidshields"] = new TechDef("voidshields", "Void Shields",
                    "+25% ship hull", 75, 2, 0, new string[0]),
                ["trade"] = new TechDef("trade", "Imperial Tithe",
                    "+1 credit per system", 50, 3, 0, new string[0]),
                ["forges"] = new TechDef("forges", "Forge Mastery",
                    "+1 production per system", 65, 0, 1, new string[0]),
                ["archives"] = new TechDef("archives", "Cogitate Archives",
                    "+1 research per system", 65, 3, 1, new string[0]),
                ["warp"] = new TechDef("warp", "Warp Navigation",
                    "+1 system movement", 115, 0, 2, new[] { "impulse" }),
                ["cruisers"] = new TechDef("cruisers", "Cruiser Construction",
                    "Unlocks Cruisers", 95, 1, 1, new[] { "forges" }),
                ["armor"] = new TechDef("armor", "Ceramite Armour",
                    "+20% damage resistance", 95, 2, 1, new[] { "voidshields" }),
                ["dreadnoughts"] = new TechDef("dreadnoughts", "Dreadnought Doctrine",
                    "Unlocks Battleships", 145, 1, 2, new[] { "cruisers" }),
                ["psyker"] = new TechDef("psyker", "Astropathic Choir",
                    "+2 research per system", 120, 3, 2, new[] { "archives" }),
                ["titans"] = new TechDef("titans", "Titan Legions",
                    "Unlocks Titans", 230, 2, 2,
                    new[] { "dreadnoughts", "voidshields" })
            };

        public static readonly string[][] PlanetTypes =
        {
            new[] { "Hive World", "96,88,82" },
            new[] { "Forge World", "104,82,68" },
            new[] { "Ice World", "108,158,196" },
            new[] { "Jungle World", "48,112,62" },
            new[] { "Desert World", "176,124,66" },
            new[] { "Ocean World", "24,86,146" },
            new[] { "Barren World", "112,104,98" },
            new[] { "Volcanic World", "158,68,38" }
        };

        public static readonly string[] StarTypes =
            { "Blue Giant", "White Star", "Yellow Star", "Orange Dwarf", "Red Dwarf" };

        public static readonly string[] SystemNames =
        {
            "Terra", "Mars", "Ultramar", "Cadia", "Armageddon", "Ryza", "Baal",
            "Fenris", "Macragge", "Deliverance", "Elysium", "Tallarn", "Attila",
            "Catachan", "Avernus", "Hagia", "Vervunhive", "Thracian", "Luthax",
            "Balmorra", "Rosette", "Tarsis", "Vilnus", "Horst", "Charybdis",
            "Sabbath", "Gothic", "Segantis", "Koronus", "Obscura", "Halo Stars",
            "Dorn", "Sanguina", "Iolaus", "Nyx", "Orpheus", "Cocytus", "Acheron",
            "Lethe", "Styx", "Erebus", "Vaal", "Mordia", "Gryphon", "Ravenna",
            "Sable", "Vigil", "Antares", "Cygnus", "Vega", "Altair", "Mizar",
            "Corvus", "Draco", "Hydra", "Lerna", "Nemea", "Eryx", "Olympus",
            "Titan", "Luna", "Ceres", "Astraeus", "Boreas", "Zephyr", "Kairos"
        };

        public static readonly Dictionary<string, string[]> CapitalNames =
            new Dictionary<string, string[]>
            {
                ["imperium"] = new[] { "Terra", "159,194,255" },
                ["orks"] = new[] { "Armageddon", "255,116,92" },
                ["eldar"] = new[] { "Elysium", "186,138,232" },
                ["chaos"] = new[] { "Acheron", "224,84,84" }
            };

        static Color RGB(int r, int g, int b)
        {
            return new Color(r / 255f, g / 255f, b / 255f, 1f);
        }

        public static Color ParseColor(string csv)
        {
            string[] p = csv.Split(',');
            return RGB(int.Parse(p[0]), int.Parse(p[1]), int.Parse(p[2]));
        }
    }
}
