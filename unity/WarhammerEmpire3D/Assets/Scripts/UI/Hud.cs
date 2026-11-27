using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace WarhammerEmpire
{
    /// <summary>Immediate-mode HUD: no scene setup required.</summary>
    public sealed class Hud : MonoBehaviour
    {
        public GameController Controller;
        Texture2D _white;
        GUIStyle _title, _header, _body, _small, _gold, _button;
        float W { get { return 1440f; } }
        float H { get { return 900f; } }

        void Init()
        {
            if (_white != null) return;
            _white = new Texture2D(1, 1);
            _white.SetPixel(0, 0, Color.white); _white.Apply();
            _title = Style(22, FontStyle.Bold, new Color(0.93f, 0.77f, 0.42f));
            _header = Style(13, FontStyle.Bold, new Color(0.93f, 0.77f, 0.42f));
            _body = Style(13, FontStyle.Normal, new Color(0.87f, 0.90f, 0.95f));
            _small = Style(11, FontStyle.Normal, new Color(0.64f, 0.69f, 0.78f));
            _gold = Style(16, FontStyle.Bold, new Color(0.93f, 0.77f, 0.42f));
            _button = new GUIStyle(GUI.skin.button);
            _button.fontSize = 12;
            _button.normal.textColor = new Color(0.9f, 0.92f, 0.97f);
        }

        static GUIStyle Style(int size, FontStyle fs, Color c)
        {
            var s = new GUIStyle(GUI.skin.label);
            s.fontSize = size;
            s.fontStyle = fs;
            s.normal.textColor = c;
            return s;
        }

        void Rect(float x, float y, float w, float h, Color c)
        {
            GUI.color = c;
            GUI.DrawTexture(new Rect(x, y, w, h), _white);
            GUI.color = Color.white;
        }

        void OnGUI()
        {
            Init();
            GUI.matrix = Matrix4x4.Scale(new Vector3(
                Screen.width / W, Screen.height / H, 1));
            if (Controller == null || Controller.State == null) return;
            if (Controller.Battle != null) DrawBattleHud();
            else
            {
                DrawTopBar();
                DrawSidebar();
                DrawBottom();
                DrawFleetLabels();
                if (Controller.Mode == "tech") DrawTech();
                if (Controller.Mode == "help") DrawHelp();
                if (Controller.Mode == "gameover") DrawGameOver();
            }
            if (Controller.NoticeVisible)
            {
                Rect(490, 80, 460, 34, new Color(0.07f, 0.10f, 0.16f, 0.95f));
                GUI.Label(new Rect(500, 86, 440, 24), Controller.Notice, _header);
            }
        }

        void DrawTopBar()
        {
            var st = Controller.State;
            Rect(0, 0, W, 66, new Color(0.045f, 0.06f, 0.10f, 0.98f));
            Rect(0, 64, W, 2, new Color(0.43f, 0.33f, 0.16f));
            GUI.Label(new Rect(16, 10, 210, 30), "WARHAMMER EMPIRE", _title);
            GUI.Label(new Rect(16, 38, 210, 20), "GALACTIC CONQUEST", _small);
            var y = st.EmpireYields(Controller.Player);
            Stat(246, "TURN", st.Turn);
            Stat(346, "CREDITS", y["credits"]);
            Stat(476, "PRODUCTION", y["production"]);
            Stat(628, "RESEARCH", y["research"]);
            var e = st.GetEmpire(Controller.Player);
            Rect(770, 12, 300, 42, new Color(0.08f, 0.11f, 0.17f));
            if (e.Researching != null)
            {
                var t = GameData.Techs[e.Researching];
                GUI.Label(new Rect(782, 16, 286, 18), t.Name.ToUpper(), _header);
                float pct = Mathf.Clamp01(e.ResearchProgress / t.Cost);
                Rect(782, 38, 276, 8, new Color(0.05f, 0.07f, 0.11f));
                Rect(782, 38, 276 * pct, 8, new Color(0.34f, 0.70f, 0.85f));
            }
            else
            {
                GUI.Label(new Rect(782, 16, 190, 20), "SELECT A RESEARCH", _body);
                if (GUI.Button(new Rect(980, 16, 80, 30), "TECH (T)", _button))
                    Controller.Mode = "tech";
            }
            if (GUI.Button(new Rect(W - 160, 16, 70, 34), "NEW", _button))
                Controller.NewGame();
        }

        void Stat(float x, string label, int value)
        {
            GUI.Label(new Rect(x, 12, 120, 18), label, _small);
            GUI.Label(new Rect(x, 28, 120, 32), value.ToString(), _gold);
        }

        void DrawSidebar()
        {
            var st = Controller.State;
            var s = st.System(Controller.SelectedSystem);
            if (s == null) return;
            Rect(W - 358, 66, 358, H - 114, new Color(0.055f, 0.075f, 0.115f, 0.98f));
            Rect(W - 358, 66, 2, H - 114, new Color(0.43f, 0.33f, 0.16f));
            Color owner = st.FactionColor(s.Owner);
            GUIStyle systemStyle = new GUIStyle(_title);
            systemStyle.normal.textColor = owner;
            GUI.Label(new Rect(W - 342, 78, 330, 30), s.Name.ToUpper(), systemStyle);
            GUI.Label(new Rect(W - 342, 106, 330, 20),
                s.StarType + "  ·  " + s.Planets.Count + " planets", _small);
            if (s.Owner != null)
                GUI.Label(new Rect(W - 342, 126, 330, 18),
                    st.GetEmpire(s.Owner).Name, _small);

            float y = 152;
            if (s.Owner == Controller.Player)
            {
                var yields = st.SystemYields(s);
                string ys = "C " + yields["credits"] + "    P " + yields["production"] +
                    "    R " + yields["research"] + "    D " + yields["defence"];
                GUI.Label(new Rect(W - 342, y, 330, 20), ys, _body);
                y += 26;
                GUI.Label(new Rect(W - 342, y, 330, 20), "CONSTRUCTION", _header);
                y += 24;
                foreach (string bid in GameData.BuildingOrder)
                {
                    var d = GameData.Buildings[bid];
                    string why;
                    bool ok = st.CanBuild(Controller.Player, s.Id, bid, out why);
                    int lvl = s.Buildings.GetValueOrDefault(bid, 0);
                    GUI.enabled = ok;
                    if (GUI.Button(new Rect(W - 342, y, 326, 34),
                        d.Icon + "  " + d.Name + "   L" + lvl + "   " + d.Cost + "c", _button))
                        Controller.Build(bid);
                    GUI.enabled = true;
                    GUI.Label(new Rect(W - 300, y + 15, 280, 16), d.Desc, _small);
                    y += 38;
                }
                y += 4;
                GUI.Label(new Rect(W - 342, y, 330, 20), "SHIPYARD  (credits / production)", _header);
                y += 24;
                foreach (string ship in GameData.ShipOrder)
                {
                    var d = GameData.Ships[ship];
                    string why;
                    bool ok = st.CanProduce(Controller.Player, s.Id, ship, out why);
                    GUI.enabled = ok;
                    if (GUI.Button(new Rect(W - 342, y, 326, 28),
                        d.Name + "     " + d.Cost + "c / " + d.Work + "p", _button))
                        Controller.Produce(ship);
                    GUI.enabled = true;
                    y += 31;
                }
                if (s.Queue.Count > 0)
                {
                    y += 4;
                    GUI.Label(new Rect(W - 342, y, 330, 18), "PRODUCTION QUEUE", _header);
                    y += 20;
                    for (int i = 0; i < Mathf.Min(3, s.Queue.Count); i++)
                    {
                        var q = s.Queue[i];
                        string name = q.Kind == "building"
                            ? GameData.Buildings[q.Id].Name : GameData.Ships[q.Id].Name;
                        GUI.Label(new Rect(W - 342, y, 200, 18), (i + 1) + ". " + name, _small);
                        Rect(W - 150, y + 4, 90, 7, new Color(0.05f, 0.07f, 0.11f));
                        Rect(W - 150, y + 4, 90 * Mathf.Clamp01(q.Progress / q.Work), 7,
                            new Color(0.85f, 0.70f, 0.35f));
                        y += 20;
                    }
                }
            }
            else
            {
                GUI.Label(new Rect(W - 342, y, 330, 20),
                    s.Owner == null ? "UNCOLONISED SYSTEM" : "HOSTILE TERRITORY", _header);
                y += 24;
                GUI.Label(new Rect(W - 342, y, 330, 20),
                    "Bring a fleet with transports to claim it.", _small);
                y += 22;
                if (s.Owner != null)
                    GUI.Label(new Rect(W - 342, y, 330, 20),
                        "Defence: " + st.SystemYields(s)["defence"], _body);
            }

            y = Mathf.Max(y + 10, H - 210);
            Rect(W - 350, y - 6, 336, 1, new Color(0.3f, 0.35f, 0.44f));
            GUI.Label(new Rect(W - 342, y, 330, 18), "FLEETS IN SYSTEM", _header);
            y += 22;
            var fleets = st.SystemFleets(s.Id);
            if (fleets.Count == 0)
            {
                GUI.Label(new Rect(W - 342, y, 330, 18), "No fleets present", _small);
                y += 20;
            }
            foreach (var f in fleets.Take(3))
            {
                if (GUI.Button(new Rect(W - 342, y, 326, 36),
                    f.Name + "\n" + string.Join(", ",
                        f.Ships.Select(kv => GameData.Ships[kv.Key].Name + " x" + kv.Value)),
                    _button))
                {
                    Controller.SelectedFleet = f.Id;
                    Controller.Say("Fleet selected");
                }
                y += 39;
            }
            float by = H - 48;
            if (Controller.SelectedFleet >= 0 && st.GetFleet(Controller.SelectedFleet) != null
                && st.GetFleet(Controller.SelectedFleet).Owner == Controller.Player)
            {
                if (GUI.Button(new Rect(W - 342, by, 150, 28), "MOVE FLEET", _button))
                    Controller.OrderMove();
                if (GUI.Button(new Rect(W - 186, by, 80, 28), "FOCUS", _button))
                    Controller.Focus();
                if (GUI.Button(new Rect(W - 100, by, 84, 28), "TECH", _button))
                    Controller.Mode = "tech";
            }
            else
            {
                if (GUI.Button(new Rect(W - 342, by, 150, 28), "TECH TREE", _button))
                    Controller.Mode = "tech";
                if (GUI.Button(new Rect(W - 186, by, 170, 28), "FIELD MANUAL", _button))
                    Controller.Mode = "help";
            }
        }

        void DrawFleetLabels()
        {
            if (Controller.Galaxy == null || Camera.main == null) return;
            float sx = Screen.width / W, sy = Screen.height / H;
            foreach (var f in Controller.State.Fleets.Values)
            {
                Vector3 p = Camera.main.WorldToScreenPoint(Controller.Galaxy.FleetWorld(f.Id));
                if (p.z <= 0) continue;
                float x = p.x / sx, y = H - p.y / sy;
                if (x < 40 || x > W - 380 || y < 60 || y > H - 60) continue;
                Color c = Controller.State.FactionColor(f.Owner);
                Rect(x - 54, y - 18, 108, 30, new Color(0.03f, 0.05f, 0.09f, 0.82f));
                Rect(x - 54, y - 18, 2, 30, c);
                GUI.Label(new Rect(x - 46, y - 17, 96, 16),
                    GameData.Factions[f.Owner].ShortName + " FLEET",
                    _small);
                string comp = string.Join(" ", f.Ships.Select(kv =>
                    kv.Key.Substring(0, 2).ToUpper() + "x" + kv.Value));
                GUI.Label(new Rect(x - 46, y - 2, 96, 16), comp, _small);
            }
        }

        void DrawBottom()
        {
            Rect(0, H - 48, W, 48, new Color(0.045f, 0.06f, 0.10f));
            Rect(0, H - 48, W, 2, new Color(0.43f, 0.33f, 0.16f));
            var logs = Controller.State.Log.Skip(Mathf.Max(0, Controller.State.Log.Count - 2)).ToList();
            for (int i = 0; i < logs.Count; i++)
                GUI.Label(new Rect(16, H - 42 + i * 16, 900, 18), "> " + logs[i], _small);
            GUI.Label(new Rect(560, H - 22, 480, 18),
                "LMB select  ·  RMB orbit  ·  MMB pan  ·  wheel zoom  ·  SPACE end turn",
                _small);
            if (GUI.Button(new Rect(W - 200, H - 42, 184, 34), "END TURN  [SPACE]", _button))
                Controller.EndTurn();
        }

        void DrawTech()
        {
            Rect(0, 0, W, H, new Color(0.01f, 0.02f, 0.04f, 0.85f));
            Rect(80, 50, W - 160, H - 100, new Color(0.06f, 0.085f, 0.13f));
            Rect(80, 50, W - 160, 2, new Color(0.43f, 0.33f, 0.16f));
            GUI.Label(new Rect(W / 2 - 180, 64, 360, 32), "TECHNOLOGY TREE", _title);
            var e = Controller.State.GetEmpire(Controller.Player);
            float cw = 250, ch = 112;
            float gx = 140, gy = 112;
            foreach (var kv in GameData.Techs)
            {
                var t = kv.Value;
                float x = gx + t.Column * (cw + 28);
                float y = gy + t.Row * (ch + 22);
                bool known = e.Techs.Contains(t.Id);
                bool active = e.Researching == t.Id;
                string why;
                bool ready = Controller.State.CanResearch(Controller.Player, t.Id, out why);
                Color fill = known ? new Color(0.10f, 0.24f, 0.18f)
                    : active ? new Color(0.27f, 0.21f, 0.09f)
                    : ready ? new Color(0.12f, 0.17f, 0.26f) : new Color(0.08f, 0.10f, 0.15f);
                Rect(x, y, cw, ch, fill);
                Rect(x, y, cw, 2, known || active || ready
                    ? new Color(0.85f, 0.70f, 0.35f) : new Color(0.2f, 0.23f, 0.3f));
                GUI.Label(new Rect(x + 10, y + 8, 60, 26), t.Id.Substring(0, 2).ToUpper(), _gold);
                GUI.Label(new Rect(x + 62, y + 8, 180, 22), t.Name, _header);
                GUI.Label(new Rect(x + 62, y + 32, 180, 36), t.Desc, _small);
                GUI.Label(new Rect(x + 10, y + ch - 24, 110, 20), t.Cost + " RP", _body);
                GUI.Label(new Rect(x + 130, y + ch - 24, 110, 20),
                    known ? "RESEARCHED" : active ? "IN PROGRESS" : ready ? "READY" : "LOCKED",
                    _small);
                if (ready && GUI.Button(new Rect(x, y, cw, ch), "", GUIStyle.none))
                    Controller.Research(t.Id);
            }
            if (GUI.Button(new Rect(W - 150, 64, 60, 28), "CLOSE", _button))
                Controller.Mode = "map";
        }

        void DrawHelp()
        {
            Rect(0, 0, W, H, new Color(0.01f, 0.02f, 0.04f, 0.88f));
            Rect(180, 60, W - 360, H - 120, new Color(0.06f, 0.085f, 0.13f));
            GUI.Label(new Rect(W / 2 - 140, 78, 280, 34), "FIELD MANUAL", _title);
            string[] lines =
            {
                "WARHAMMER EMPIRE - a 3D galactic 4X strategy game.",
                "",
                "CONTROLS",
                "Left-click a system to inspect it, or to set a fleet destination.",
                "Right-drag orbits the camera. Middle-drag pans. Wheel zooms in to planets and ships.",
                "SPACE ends the turn. T opens the tech tree. H opens this manual. ESC cancels orders.",
                "",
                "EMPIRE",
                "Build Hive Spires, Forge Worlds and Archives for credits, production and research.",
                "An Orbital Shipyard unlocks warships. Research unlocks cruisers, capitals and Titans.",
                "Fleets with transports colonise neutral systems.",
                "",
                "WARFARE",
                "Select one of your fleets, press MOVE FLEET, then click a destination system.",
                "Attacking an enemy world opens a real-time 3D fleet action. Left-click one of your",
                "ships, then right-click an enemy to focus fire. AUTO-RESOLVE skips the fighting.",
                "Captured worlds lose a building level. Destroy every rival world to win."
            };
            float y = 126;
            foreach (string line in lines)
            {
                bool head = line == "CONTROLS" || line == "EMPIRE" || line == "WARFARE";
                GUI.Label(new Rect(220, y, 980, 20), line, head ? _header : _body);
                y += head ? 26 : 21;
            }
            if (GUI.Button(new Rect(W / 2 - 90, H - 120, 180, 36), "RETURN", _button))
                Controller.Mode = "map";
        }

        void DrawGameOver()
        {
            Rect(0, 0, W, H, new Color(0.01f, 0.02f, 0.04f, 0.92f));
            bool win = Controller.State.GameOver == "victory";
            GUIStyle s = new GUIStyle(_title);
            s.fontSize = 40;
            s.normal.textColor = win ? new Color(0.93f, 0.77f, 0.42f)
                : new Color(0.9f, 0.35f, 0.3f);
            GUI.Label(new Rect(W / 2 - 280, H / 2 - 80, 560, 50),
                win ? "THE GALAXY IS YOURS" : "THE EMPEROR HAS FALLEN", s);
            GUI.Label(new Rect(W / 2 - 100, H / 2 - 20, 200, 24),
                "Turn " + Controller.State.Turn, _body);
            if (GUI.Button(new Rect(W / 2 - 90, H / 2 + 40, 180, 40), "NEW GAME", _button))
                Controller.NewGame();
        }

        void DrawBattleHud()
        {
            var b = Controller.Battle;
            if (UnityEngine.Input.GetMouseButtonDown(0))
                b.SelectAt(UnityEngine.Input.mousePosition);
            if (UnityEngine.Input.GetMouseButtonDown(1))
                b.FocusAt(UnityEngine.Input.mousePosition);
            Rect(0, 0, W, 52, new Color(0.045f, 0.06f, 0.10f, 0.98f));
            GUI.Label(new Rect(20, 12, 300, 28), "TACTICAL ENGAGEMENT", _header);
            GUI.Label(new Rect(240, 14, 220, 22),
                Controller.State.System(b.Event.System).Name.ToUpper(), _body);
            GUI.Label(new Rect(500, 14, 180, 22),
                "YOUR FLEET " + b.Alive("attacker") + "/" +
                (b.Event.Attackers.Count > 0 ? total(b.Event.Attackers) : 0), _body);
            GUI.Label(new Rect(700, 14, 180, 22),
                "ENEMY " + b.Alive("defender") + "/" +
                (b.Event.Defenders.Count > 0 ? total(b.Event.Defenders) : 0), _small);
            if (GUI.Button(new Rect(W - 480, 10, 110, 32), "SPEED x" + Controller.BattleSpeed, _button))
                Controller.BattleSpeed = Controller.BattleSpeed == 1 ? 2 : 1;
            if (GUI.Button(new Rect(W - 360, 10, 130, 32), "AUTO-RESOLVE", _button))
                AutoResolve();
            if (GUI.Button(new Rect(W - 220, 10, 100, 32), "RETREAT", _button))
                Retreat();
            GUI.Label(new Rect(W / 2 - 260, H - 30, 520, 20),
                "Real-time 3D fleet action  ·  ships auto-target  ·  ESC toggles speed",
                _small);
            // Faction banners.
            Rect(16, 60, 300, 46, new Color(0.04f, 0.05f, 0.09f, 0.75f));
            Rect(W - 316, 60, 300, 46, new Color(0.04f, 0.05f, 0.09f, 0.75f));
            var atkFaction = GameData.Factions[b.Event.Attacker];
            var defFaction = GameData.Factions[b.Event.Defender];
            GUIStyle atkStyle = new GUIStyle(_header);
            atkStyle.normal.textColor = atkFaction.Color;
            GUIStyle defStyle = new GUIStyle(_header);
            defStyle.normal.textColor = defFaction.Color;
            GUI.Label(new Rect(28, 68, 280, 22), atkFaction.Name.ToUpper(), atkStyle);
            GUI.Label(new Rect(28, 88, 280, 16), atkFaction.Motto, _small);
            GUI.Label(new Rect(W - 304, 68, 280, 22), defFaction.Name.ToUpper(), defStyle);
            GUI.Label(new Rect(W - 304, 88, 280, 16), defFaction.Motto, _small);

            // Hull and shield bars floating over each ship.
            foreach (var s in b.Ships)
            {
                if (s.Hull <= 0) continue;
                Vector3 p = Camera.main.WorldToScreenPoint(s.Go.transform.position);
                if (p.z <= 0) continue;
                float sx = Screen.width / W, sy = Screen.height / H;
                float x = p.x / sx, y = H - p.y / sy;
                Color c = s.Side == "attacker" ? new Color(0.35f, 0.85f, 0.45f)
                    : new Color(0.95f, 0.35f, 0.32f);
                Rect(x - 25, y - 44, 52, 9, new Color(0.02f, 0.03f, 0.06f, 0.9f));
                Rect(x - 24, y - 43, 50 * Mathf.Clamp01(s.Hull / s.MaxHull), 7, c);
                if (s.MaxShield > 0)
                    Rect(x - 24, y - 52, 50 * Mathf.Clamp01(s.Shield / s.MaxShield), 4,
                        new Color(0.35f, 0.7f, 1f));
                if (s.Selected)
                    GUI.Label(new Rect(x - 70, y - 70, 140, 18),
                        GameData.Ships[s.Type].Name.ToUpper(), _header);
            }
        }

        int total(List<int> ids)
        {
            return ids.Where(Controller.State.Fleets.ContainsKey)
                .Sum(id => Controller.State.Fleets[id].Ships.Values.Sum());
        }

        void AutoResolve()
        {
            var b = Controller.Battle;
            var ev = b.Event;
            var result = Controller.State.ResolveBattle(ev);
            Destroy(b.gameObject);
            Controller.Battle = null;
            Controller.State.FinishTurn();
            Controller.Say(result.Captured ? "Victory - system captured" : "Battle resolved");
        }

        void Retreat()
        {
            var b = Controller.Battle;
            var ev = b.Event;
            var losses = new Dictionary<int, Dictionary<string, int>>();
            foreach (int id in ev.Attackers)
            {
                var f = Controller.State.GetFleet(id);
                if (f == null) continue;
                losses[id] = f.Ships.Where(kv => kv.Key != "transport")
                    .ToDictionary(kv => kv.Key, kv => kv.Value);
            }
            Controller.EndBattle(ev, losses,
                new Dictionary<int, Dictionary<string, int>>(), true);
        }
    }
}
