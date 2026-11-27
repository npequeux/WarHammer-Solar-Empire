using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace WarhammerEmpire
{
    public sealed class Combatant
    {
        public GameObject Go;
        public int FleetId;
        public string Owner, Type, Side;
        public float Hull, MaxHull, Shield, MaxShield, Damage, Range, Speed, Cooldown;
        public Combatant Target, ForcedTarget;
        public bool Selected;
        public LineRenderer Trail, LaserCore, LaserGlow;
        public GameObject EngineGlow, ShieldBubble, HitGlow, Reticle;
        public float LaserLife, HitLife, TrailTimer;
        public readonly List<Vector3> TrailPoints = new List<Vector3>();
    }

    sealed class Effect
    {
        public GameObject Go;
        public float Life, MaxLife, BaseScale;
        public Color Colour;
    }

    /// <summary>Real-time 3D fleet action, resolved back into the game state.</summary>
    public sealed class BattleView : MonoBehaviour
    {
        public GameController Controller;
        public BattleEvent Event;
        readonly List<Combatant> _ships = new List<Combatant>();
        readonly List<Effect> _effects = new List<Effect>();
        Camera _cam;
        float _yaw, _pitch = 0.96f, _distance = 19f, _time;
        Vector3 _camTarget;
        bool _done;

        public void Init(GameController controller, BattleEvent ev)
        {
            Controller = controller;
            Event = ev;
            _cam = Camera.main;
            _cam.clearFlags = CameraClearFlags.SolidColor;
            _cam.backgroundColor = new Color(0.015f, 0.02f, 0.045f);
            BuildBackdrop();
            var st = controller.State;
            int n = 0;
            foreach (var side in new[] { "attacker", "defender" })
            {
                var ids = side == "attacker" ? ev.Attackers : ev.Defenders;
                foreach (int fid in ids)
                {
                    var fleet = st.GetFleet(fid);
                    if (fleet == null) continue;
                    var fac = GameData.Factions[fleet.Owner];
                    foreach (var kv in fleet.Ships)
                    {
                        var def = GameData.Ships[kv.Key];
                        for (int i = 0; i < kv.Value; i++)
                        {
                            bool shieldTech = st.HasTech(fleet.Owner, "voidshields");
                            float hull = def.Hull * fac.Hull * (shieldTech ? 1.25f : 1f);
                            var go = new GameObject("Ship_" + kv.Key);
                            go.AddComponent<MeshFilter>().sharedMesh = ProceduralAssets.Ship(kv.Key);
                            var mat = new Material(Shader.Find("Warhammer/Ship"));
                            Color c = fac.Color;
                            mat.SetColor("_Tint", new Color(c.r * 1.8f, c.g * 1.8f,
                                c.b * 1.8f));
                            go.AddComponent<MeshRenderer>().sharedMaterial = mat;
                            int index = n++;
                            float x = side == "attacker" ? -6f - (index % 3) * 1.15f
                                : 6f + (index % 3) * 1.15f;
                            float z = ((index * 3) % 7 - 3) * 1.4f;
                            go.transform.position = new Vector3(x, 0, z);
                            go.transform.localScale = Vector3.one * 0.78f;
                            var ship = new Combatant
                            {
                                Go = go, FleetId = fid, Owner = fleet.Owner,
                                Type = kv.Key, Side = side, Hull = hull, MaxHull = hull,
                                Shield = shieldTech ? hull * 0.35f : 0,
                                MaxShield = shieldTech ? hull * 0.35f : 0,
                                Damage = def.Damage * fac.Damage
                                    * (st.HasTech(fleet.Owner, "plasma") ? 1.25f : 1f),
                                Range = Mathf.Max(def.Range * 9f, 12f),
                                Speed = def.Speed * fac.Speed
                                    * (st.HasTech(fleet.Owner, "impulse") ? 1.2f : 1f) * 4f,
                                Cooldown = Random.Range(0f, 0.6f)
                            };
                            BuildShipFx(ship, c);
                            _ships.Add(ship);
                        }
                    }
                }
            }
        }

        void BuildBackdrop()
        {
            var root = new GameObject("Battle Backdrop");
            var stars = new GameObject("Starfield");
            stars.transform.SetParent(root.transform, false);
            stars.AddComponent<MeshFilter>().sharedMesh = ProceduralAssets.Starfield();
            var sm = new Material(Shader.Find("Sprites/Default"));
            sm.mainTexture = ProceduralAssets.Glow();
            stars.AddComponent<MeshRenderer>().sharedMaterial = sm;

            for (int i = 0; i < 4; i++)
            {
                var neb = new GameObject("Nebula");
                neb.transform.SetParent(root.transform, false);
                neb.AddComponent<MeshFilter>().sharedMesh = ProceduralAssets.Quad();
                var nm = new Material(Shader.Find("Warhammer/UnlitColor"));
                nm.mainTexture = ProceduralAssets.Nebula(21 + i * 9);
                nm.color = new Color(0.55f, 0.45f, 0.9f, 0.5f);
                neb.AddComponent<MeshRenderer>().sharedMaterial = nm;
                neb.transform.position = new Vector3(
                    Mathf.Sin(i * 2.1f) * 34f, -14f, Mathf.Cos(i * 2.1f) * 28f);
                neb.transform.rotation = Quaternion.Euler(90, 0, 0);
                neb.transform.localScale = new Vector3(60, 40, 1);
            }

            var planet = new GameObject("Battle Planet");
            planet.transform.SetParent(root.transform, false);
            planet.transform.position = new Vector3(-18f, -24f, 26f);
            planet.transform.localScale = Vector3.one * 13f;
            planet.AddComponent<MeshFilter>().sharedMesh = ProceduralAssets.Sphere();
            var pm = new Material(Shader.Find("Warhammer/Planet"));
            pm.mainTexture = ProceduralAssets.PlanetTexture("Volcanic World",
                GameData.ParseColor("158,68,38"), 7);
            pm.SetColor("_Atmosphere", new Color(1f, 0.45f, 0.25f));
            pm.SetVector("_LightDir", new Vector4(0.4f, 0.8f, -0.3f, 0));
            planet.AddComponent<MeshRenderer>().sharedMaterial = pm;
        }

        void BuildShipFx(Combatant ship, Color faction)
        {
            var engine = new GameObject("Engine Glow");
            engine.transform.SetParent(ship.Go.transform, false);
            engine.transform.localPosition = new Vector3(-1.15f, 0, 0);
            engine.transform.localRotation = Quaternion.Euler(0, 0, 90);
            engine.AddComponent<MeshFilter>().sharedMesh = ProceduralAssets.Quad();
            var em = new Material(Shader.Find("Warhammer/UnlitColor"));
            em.mainTexture = ProceduralAssets.Glow();
            em.color = new Color(1f, 0.75f, 0.35f, 0.9f);
            engine.AddComponent<MeshRenderer>().sharedMaterial = em;
            engine.transform.localScale = new Vector3(0.7f, 0.7f, 1);
            ship.EngineGlow = engine;

            if (ship.MaxShield > 0)
            {
                var bubble = new GameObject("Shield Bubble");
                bubble.transform.SetParent(ship.Go.transform, false);
                bubble.transform.localScale = Vector3.one * 1.45f;
                bubble.AddComponent<MeshFilter>().sharedMesh = ProceduralAssets.Sphere();
                var bm = new Material(Shader.Find("Warhammer/Atmosphere"));
                bm.SetColor("_Color", new Color(faction.r, faction.g, faction.b, 0.30f));
                bubble.AddComponent<MeshRenderer>().sharedMaterial = bm;
                ship.ShieldBubble = bubble;
            }

            var hit = new GameObject("Hit Flash");
            hit.transform.SetParent(ship.Go.transform, false);
            hit.AddComponent<MeshFilter>().sharedMesh = ProceduralAssets.Quad();
            var hm = new Material(Shader.Find("Warhammer/UnlitColor"));
            hm.mainTexture = ProceduralAssets.Glow();
            hm.color = new Color(1f, 0.9f, 0.6f, 1f);
            hit.AddComponent<MeshRenderer>().sharedMaterial = hm;
            hit.transform.localScale = Vector3.one * 2.6f;
            hit.SetActive(false);
            ship.HitGlow = hit;

            var reticle = new GameObject("Reticle");
            reticle.transform.SetParent(ship.Go.transform, false);
            var lr = reticle.AddComponent<LineRenderer>();
            lr.useWorldSpace = false;
            lr.positionCount = 33;
            for (int i = 0; i <= 32; i++)
            {
                float a = i * Mathf.PI * 2 / 32;
                lr.SetPosition(i, new Vector3(Mathf.Cos(a) * 2.4f, 0,
                    Mathf.Sin(a) * 2.4f));
            }
            lr.startWidth = lr.endWidth = 0.035f;
            lr.material = new Material(Shader.Find("Sprites/Default"));
            lr.startColor = lr.endColor = new Color(0.95f, 0.78f, 0.38f);
            reticle.SetActive(false);
            ship.Reticle = reticle;

            var trail = new GameObject("Wake");
            var tl = trail.AddComponent<LineRenderer>();
            tl.useWorldSpace = true;
            tl.positionCount = 16;
            tl.startWidth = 0.14f;
            tl.endWidth = 0.01f;
            tl.material = new Material(Shader.Find("Sprites/Default"));
            tl.startColor = new Color(faction.r, faction.g, faction.b, 0.85f);
            tl.endColor = new Color(faction.r, faction.g, faction.b, 0f);
            for (int i = 0; i < 16; i++)
            {
                ship.TrailPoints.Add(ship.Go.transform.position);
                tl.SetPosition(i, ship.Go.transform.position);
            }
            ship.Trail = tl;
        }

        public int Alive(string side)
        {
            return _ships.Count(s => s.Side == side && s.Hull > 0);
        }

        public IEnumerable<Combatant> Ships { get { return _ships; } }

        public void SelectAt(Vector2 screen)
        {
            foreach (var s in _ships)
                if (s.Reticle != null) s.Reticle.SetActive(false);
            Combatant best = null;
            float bd = 34f;
            foreach (var s in _ships.Where(x => x.Hull > 0 && x.Side == "attacker"))
            {
                Vector3 p = _cam.WorldToScreenPoint(s.Go.transform.position);
                if (p.z <= 0) continue;
                float d = Vector2.Distance(new Vector2(p.x, p.y), screen);
                if (d < bd) { bd = d; best = s; }
            }
            if (best != null)
            {
                best.Selected = true;
                best.Reticle.SetActive(true);
                Controller.Say(best.Type + " selected - click an enemy to focus fire");
            }
        }

        public void FocusAt(Vector2 screen)
        {
            var selected = _ships.Where(s => s.Selected && s.Hull > 0).ToList();
            if (selected.Count == 0) return;
            Combatant best = null;
            float bd = 38f;
            foreach (var e in _ships.Where(x => x.Hull > 0 && x.Side == "defender"))
            {
                Vector3 p = _cam.WorldToScreenPoint(e.Go.transform.position);
                if (p.z <= 0) continue;
                float d = Vector2.Distance(new Vector2(p.x, p.y), screen);
                if (d < bd) { bd = d; best = e; }
            }
            if (best != null)
            {
                foreach (var s in selected) s.ForcedTarget = best;
                Controller.Say("Focus fire ordered");
            }
        }

        void Update()
        {
            if (_done) return;
            float raw = Mathf.Min(Time.deltaTime, 0.05f);
            float dt = raw * Controller.BattleSpeed;
            _time += raw;

            foreach (var s in _ships)
            {
                if (s.Hull <= 0) continue;
                var enemies = _ships.Where(o => o.Hull > 0 && o.Side != s.Side).ToList();
                if (enemies.Count == 0) break;
                if (s.ForcedTarget != null && s.ForcedTarget.Hull <= 0) s.ForcedTarget = null;
                var target = s.ForcedTarget;
                if (target == null || s.Target == null || s.Target.Hull <= 0)
                    target = s.Target = enemies.OrderBy(o =>
                        Vector3.Distance(o.Go.transform.position, s.Go.transform.position))
                        .First();
                Vector3 to = target.Go.transform.position - s.Go.transform.position;
                float dist = to.magnitude;
                if (dist > 0.001f)
                    s.Go.transform.rotation = Quaternion.LookRotation(to.normalized,
                        Vector3.up) * Quaternion.Euler(0, -90, 0);
                if (s.Damage > 0)
                {
                    if (dist > s.Range * 0.88f)
                        s.Go.transform.position += to.normalized * s.Speed * dt;
                    else
                        s.Go.transform.position += Vector3.Cross(Vector3.up,
                            to.normalized) * s.Speed * 0.22f * dt;
                }
                UpdateShipFx(s, raw);

                s.Cooldown -= dt;
                if (s.Damage > 0 && dist <= s.Range && s.Cooldown <= 0)
                {
                    s.Cooldown = 0.65f;
                    float absorbed = Mathf.Min(target.Shield, s.Damage * 0.7f);
                    target.Shield -= absorbed;
                    target.Hull -= s.Damage - absorbed * 0.4f;
                    target.HitLife = 0.22f;
                    if (target.HitGlow != null) target.HitGlow.SetActive(true);
                    FireLaser(s, target);
                    if (target.Hull <= 0)
                    {
                        SpawnExplosion(target.Go.transform.position,
                            GameData.Factions[target.Owner].Color);
                        target.Go.SetActive(false);
                    }
                }
            }

            for (int i = _effects.Count - 1; i >= 0; i--)
            {
                var fx = _effects[i];
                fx.Life -= raw;
                if (fx.Life <= 0) { Destroy(fx.Go); _effects.RemoveAt(i); continue; }
                float p = 1 - fx.Life / fx.MaxLife;
                fx.Go.transform.localScale = Vector3.one * fx.BaseScale * (0.6f + p * 1.8f);
                var mr = fx.Go.GetComponent<MeshRenderer>();
                if (mr != null)
                    mr.sharedMaterial.color = new Color(fx.Colour.r, fx.Colour.g,
                        fx.Colour.b, 1 - p);
                fx.Go.transform.LookAt(_cam.transform.position);
            }
            UpdateCamera(raw);
            if (Alive("attacker") == 0 || Alive("defender") == 0) Finish();
        }

        void UpdateShipFx(Combatant s, float dt)
        {
            s.TrailTimer += dt;
            if (s.TrailTimer >= 0.05f)
            {
                s.TrailTimer = 0;
                s.TrailPoints.RemoveAt(s.TrailPoints.Count - 1);
                s.TrailPoints.Insert(0, s.Go.transform.position);
                for (int i = 0; i < 16; i++) s.Trail.SetPosition(i, s.TrailPoints[i]);
            }
            if (s.EngineGlow != null)
            {
                float pulse = 0.85f + Mathf.Sin(_time * 9 + s.FleetId) * 0.18f;
                s.EngineGlow.transform.localScale = new Vector3(0.7f * pulse,
                    0.7f * pulse, 1);
            }
            if (s.ShieldBubble != null)
            {
                float active = s.MaxShield > 0 ? s.Shield / s.MaxShield : 0;
                s.ShieldBubble.transform.localScale = Vector3.one * (1.25f + active * 0.25f);
            }
            if (s.HitLife > 0)
            {
                s.HitLife -= dt;
                if (s.HitLife <= 0 && s.HitGlow != null) s.HitGlow.SetActive(false);
                else if (s.HitGlow != null)
                {
                    s.HitGlow.transform.localScale = Vector3.one * (2.2f + s.HitLife * 3f);
                    s.HitGlow.transform.LookAt(_cam.transform.position);
                }
            }
            if (s.LaserLife > 0)
            {
                s.LaserLife -= dt;
                if (s.LaserLife <= 0)
                {
                    Destroy(s.LaserCore.gameObject);
                    Destroy(s.LaserGlow.gameObject);
                    s.LaserCore = null;
                    s.LaserGlow = null;
                }
            }
        }

        void FireLaser(Combatant from, Combatant to)
        {
            Color c = GameData.Factions[from.Owner].Color;
            from.LaserGlow = MakeLine(from.Go.transform.position, to.Go.transform.position,
                0.22f, new Color(c.r, c.g, c.b, 0.35f));
            from.LaserCore = MakeLine(from.Go.transform.position, to.Go.transform.position,
                0.06f, new Color(1f, 0.96f, 0.82f, 1f));
            from.LaserLife = 0.16f;

            var flash = new GameObject("Impact");
            flash.AddComponent<MeshFilter>().sharedMesh = ProceduralAssets.Quad();
            var fm = new Material(Shader.Find("Warhammer/UnlitColor"));
            fm.mainTexture = ProceduralAssets.Glow();
            fm.color = new Color(1f, 0.85f, 0.55f, 1f);
            flash.AddComponent<MeshRenderer>().sharedMaterial = fm;
            flash.transform.position = to.Go.transform.position;
            flash.transform.localScale = Vector3.one * 1.4f;
            _effects.Add(new Effect { Go = flash, Life = 0.25f, MaxLife = 0.25f,
                BaseScale = 1.4f, Colour = new Color(1f, 0.85f, 0.55f) });
        }

        static LineRenderer MakeLine(Vector3 a, Vector3 b, float width, Color c)
        {
            var go = new GameObject("Laser");
            var lr = go.AddComponent<LineRenderer>();
            lr.positionCount = 2;
            lr.SetPosition(0, a);
            lr.SetPosition(1, b);
            lr.startWidth = lr.endWidth = width;
            lr.material = new Material(Shader.Find("Sprites/Default"));
            lr.startColor = lr.endColor = c;
            return lr;
        }

        void SpawnExplosion(Vector3 pos, Color colour)
        {
            for (int i = 0; i < 3; i++)
            {
                var go = new GameObject("Explosion");
                go.AddComponent<MeshFilter>().sharedMesh = ProceduralAssets.Quad();
                var mat = new Material(Shader.Find("Warhammer/UnlitColor"));
                mat.mainTexture = ProceduralAssets.Glow();
                mat.color = new Color(1f, 0.65f + i * 0.1f, 0.3f, 1f);
                go.AddComponent<MeshRenderer>().sharedMaterial = mat;
                go.transform.position = pos + new Vector3(
                    Random.Range(-0.6f, 0.6f), Random.Range(-0.4f, 0.4f),
                    Random.Range(-0.6f, 0.6f));
                _effects.Add(new Effect { Go = go, Life = 0.65f + i * 0.15f,
                    MaxLife = 0.65f + i * 0.15f, BaseScale = 2.4f + i,
                    Colour = new Color(1f, 0.6f + i * 0.12f, 0.28f) });
            }
        }

        void Finish()
        {
            if (_done) return;
            _done = true;
            var losses = new Dictionary<int, Dictionary<string, int>>();
            foreach (var s in _ships)
            {
                if (!losses.ContainsKey(s.FleetId))
                    losses[s.FleetId] = new Dictionary<string, int>();
                if (s.Hull <= 0)
                    losses[s.FleetId][s.Type] = losses[s.FleetId].GetValueOrDefault(s.Type, 0) + 1;
            }
            var a = new Dictionary<int, Dictionary<string, int>>();
            var d = new Dictionary<int, Dictionary<string, int>>();
            foreach (var kv in losses)
            {
                if (Event.Attackers.Contains(kv.Key)) a[kv.Key] = kv.Value;
                else d[kv.Key] = kv.Value;
            }
            Controller.EndBattle(Event, a, d, Alive("attacker") == 0
                && Event.Attacker == Controller.State.Player);
        }

        void UpdateCamera(float dt)
        {
            var alive = _ships.Where(s => s.Hull > 0).ToList();
            if (alive.Count > 0)
            {
                Vector3 c = Vector3.zero;
                float minX = float.MaxValue, maxX = float.MinValue,
                    minZ = float.MaxValue, maxZ = float.MinValue;
                foreach (var s in alive)
                {
                    Vector3 p = s.Go.transform.position;
                    c += p;
                    minX = Mathf.Min(minX, p.x); maxX = Mathf.Max(maxX, p.x);
                    minZ = Mathf.Min(minZ, p.z); maxZ = Mathf.Max(maxZ, p.z);
                }
                c /= alive.Count;
                float span = Mathf.Max(maxX - minX, maxZ - minZ);
                _distance = Mathf.Lerp(_distance, Mathf.Clamp(span * 1.15f + 8f, 14f, 30f),
                    dt * 1.5f);
                _camTarget = Vector3.Lerp(_camTarget, c, dt * 0.8f);
            }
            _yaw = Mathf.Sin(_time * 0.08f) * 0.12f;
            float r = _distance * Mathf.Cos(_pitch);
            _cam.transform.position = _camTarget + new Vector3(
                Mathf.Sin(_yaw) * r, _distance * Mathf.Sin(_pitch),
                Mathf.Cos(_yaw) * r);
            _cam.transform.LookAt(_camTarget);
        }
    }
}
