"""Static game data for Warhammer Empire. No logic, no pygame imports."""

# ---------------------------------------------------------------- factions
# hull/damage/speed/economy/research are multipliers applied by the engine.
FACTIONS = {
    "imperium": {
        "name": "Imperium of Man",
        "short": "Imperium",
        "motto": "For the Emperor!",
        "color": (236, 196, 96),
        "dark": (92, 62, 26),
        "trait": "Sturdy hulls: +15% ship hull",
        "hull": 1.15, "damage": 1.0, "speed": 1.0,
        "economy": 1.0, "research": 1.0,
        "style": "imperium",
    },
    "orks": {
        "name": "Ork Waaagh!",
        "short": "Orks",
        "motto": "We'z gonna krump 'em!",
        "color": (118, 190, 86),
        "dark": (40, 74, 30),
        "trait": "Brutal firepower: +25% damage, -10% hull",
        "hull": 0.90, "damage": 1.25, "speed": 1.0,
        "economy": 1.05, "research": 0.85,
        "style": "ork",
    },
    "eldar": {
        "name": "Aeldari Asuryani",
        "short": "Aeldari",
        "motto": "The Aeldari shall endure",
        "color": (186, 138, 232),
        "dark": (60, 38, 92),
        "trait": "Swift vessels: +25% speed, -10% hull",
        "hull": 0.90, "damage": 1.0, "speed": 1.25,
        "economy": 1.0, "research": 1.1,
        "style": "eldar",
    },
    "chaos": {
        "name": "Chaos Legion",
        "short": "Chaos",
        "motto": "Blood for the Blood God!",
        "color": (224, 84, 84),
        "dark": (88, 24, 24),
        "trait": "Dark insight: +25% research",
        "hull": 1.0, "damage": 1.05, "speed": 1.0,
        "economy": 1.0, "research": 1.25,
        "style": "chaos",
    },
}

FACTION_ORDER = ["imperium", "orks", "eldar", "chaos"]

# ------------------------------------------------------------------ ships
# size is the tactical-view radius in pixels; range is in tactical world units.
SHIPS = {
    "frigate": {
        "name": "Frigate", "hull": 30, "damage": 7, "range": 3.4,
        "speed": 1.15, "cost": 28, "time": 2, "shape": "triangle",
        "size": 5, "desc": "Fast picket ship. Cheap and numerous.",
    },
    "cruiser": {
        "name": "Cruiser", "hull": 70, "damage": 14, "range": 4.2,
        "speed": 0.90, "cost": 68, "time": 3, "shape": "arrow",
        "size": 8, "desc": "Line ship with balanced guns and armour.",
    },
    "battleship": {
        "name": "Battleship", "hull": 160, "damage": 28, "range": 5.4,
        "speed": 0.62, "cost": 160, "time": 4, "shape": "capital",
        "size": 12, "desc": "Heavy capital ship. Dominates fleet actions.",
    },
    "carrier": {
        "name": "Carrier", "hull": 115, "damage": 11, "range": 6.2,
        "speed": 0.55, "cost": 135, "time": 4, "shape": "diamond",
        "size": 11, "desc": "Long-range attack craft platform.",
    },
    "transport": {
        "name": "Transport", "hull": 24, "damage": 0, "range": 0,
        "speed": 1.0, "cost": 18, "time": 1, "shape": "transport",
        "size": 5, "colonizer": True,
        "desc": "Colonises uninhabited systems. No weapons.",
    },
    "titan": {
        "name": "Titan", "hull": 340, "damage": 58, "range": 6.6,
        "speed": 0.45, "cost": 320, "time": 6, "shape": "titan",
        "size": 17, "desc": "God-machine of the Legio. A battle-winner.",
    },
}

SHIP_ORDER = ["frigate", "cruiser", "battleship", "carrier", "transport", "titan"]

# --------------------------------------------------------------- buildings
BUILDINGS = {
    "hive": {
        "name": "Hive Spire", "cost": 40, "time": 2, "icon": "H",
        "credits": 3, "production": 0, "research": 0, "defense": 1,
        "desc": "+3 credits / turn",
    },
    "forge": {
        "name": "Forge World", "cost": 55, "time": 2, "icon": "F",
        "credits": 0, "production": 3, "research": 0, "defense": 0,
        "desc": "+3 production / turn",
    },
    "archive": {
        "name": "Cogitate Archive", "cost": 60, "time": 2, "icon": "A",
        "credits": 0, "production": 0, "research": 3, "defense": 0,
        "desc": "+3 research / turn",
    },
    "shipyard": {
        "name": "Orbital Shipyard", "cost": 80, "time": 3, "icon": "S",
        "credits": 0, "production": 1, "research": 0, "defense": 1,
        "shipyard": True, "desc": "Allows ship construction. +1 production",
    },
    "voidshield": {
        "name": "Void Shield", "cost": 70, "time": 2, "icon": "V",
        "credits": 0, "production": 0, "research": 0, "defense": 5,
        "desc": "+5 system defence",
    },
    "temple": {
        "name": "Psyker Temple", "cost": 90, "time": 3, "icon": "P",
        "credits": 2, "production": 0, "research": 2, "defense": 0,
        "desc": "+2 research, +2 credits / turn",
    },
}

BUILDING_ORDER = ["hive", "forge", "archive", "shipyard", "voidshield", "temple"]

# ----------------------------------------------------------------- techs
TECHS = {
    "impulse": {"name": "Impulse Drives", "cost": 55, "prereq": [],
                "desc": "+20% fleet speed", "icon": ">>", "column": 0, "row": 0},
    "plasma": {"name": "Plasma Weaponry", "cost": 65, "prereq": [],
               "desc": "+25% weapon damage", "icon": "PX", "column": 1, "row": 0},
    "voidshields": {"name": "Void Shields", "cost": 75, "prereq": [],
                    "desc": "+25% ship hull", "icon": "VS", "column": 2, "row": 0},
    "trade": {"name": "Imperial Tithe", "cost": 50, "prereq": [],
              "desc": "+1 credit per system", "icon": "Cr", "column": 3, "row": 0},
    "forges": {"name": "Forge Mastery", "cost": 65, "prereq": [],
               "desc": "+1 production per system", "icon": "Fg", "column": 0, "row": 1},
    "archives": {"name": "Cogitate Archives", "cost": 65, "prereq": [],
                 "desc": "+1 research per system", "icon": "Ar", "column": 3, "row": 1},
    "cruisers": {"name": "Cruiser Construction", "cost": 95, "prereq": ["forges"],
                 "desc": "Unlocks Cruisers", "icon": "CR", "column": 1, "row": 1},
    "armor": {"name": "Ceramite Armour", "cost": 95, "prereq": ["voidshields"],
              "desc": "+20% damage resistance", "icon": "CM", "column": 2, "row": 1},
    "psyker": {"name": "Astropathic Choir", "cost": 120, "prereq": ["archives"],
               "desc": "+2 research per system", "icon": "Ps", "column": 3, "row": 2},
    "dreadnoughts": {"name": "Dreadnought Doctrine", "cost": 145,
                     "prereq": ["cruisers"], "desc": "Unlocks Battleships and Carriers",
                     "icon": "DN", "column": 1, "row": 2},
    "warp": {"name": "Warp Navigation", "cost": 115, "prereq": ["impulse"],
             "desc": "+1 system movement per turn", "icon": "Wp", "column": 0, "row": 2},
    "titans": {"name": "Titan Legions", "cost": 230,
               "prereq": ["dreadnoughts", "voidshields"],
               "desc": "Unlocks Titans", "icon": "TT", "column": 2, "row": 2},
}

# ------------------------------------------------------------ map flavour
STAR_TYPES = [
    ("Blue Giant", (154, 194, 255)),
    ("White Star", (236, 238, 250)),
    ("Yellow Star", (255, 222, 140)),
    ("Orange Dwarf", (255, 168, 96)),
    ("Red Dwarf", (255, 116, 92)),
]

PLANET_TYPES = [
    ("Hive World", (176, 152, 124)),
    ("Forge World", (150, 138, 132)),
    ("Ice World", (168, 206, 226)),
    ("Jungle World", (94, 158, 104)),
    ("Desert World", (206, 168, 108)),
    ("Ocean World", (92, 150, 200)),
    ("Barren World", (150, 142, 138)),
    ("Volcanic World", (186, 104, 74)),
]

SYSTEM_NAMES = [
    "Terra", "Mars", "Ultramar", "Cadia", "Armageddon", "Ryza", "Baal",
    "Fenris", "Macragge", "Deliverance", "Elysium", "Tallarn", "Attila",
    "Catachan", "Avernus", "Hagia", "Vervunhive", "Thracian", "Luthax",
    "Balmorra", "Rosette", "Tarsis", "Vilnus", "Horst", "Charybdis",
    "Sabbath", "Gothic", "Segantis", "Koronus", "Obscura", "Halo Stars",
    "Dorn", "Sanguina", "Perturabo", "Guilliman's Rest", "Iolaus",
    "Nyx", "Orpheus", "Cocytus", "Acheron", "Lethe", "Styx", "Erebus",
    "Vaal", "Mordia", "Gryphon", "Ravenna", "Sable", "Vigil", "Antares",
    "Cygnus", "Vega", "Altair", "Mizar", "Corvus", "Draco", "Hydra",
    "Lerna", "Nemea", "Eryx", "Olympus", "Titan", "Luna", "Ceres",
    "Astraeus", "Boreas", "Zephyr", "Kairos", "Mnemosyne", "Leto",
]
