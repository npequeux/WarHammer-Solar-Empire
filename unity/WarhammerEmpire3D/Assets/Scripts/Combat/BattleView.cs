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
        public Combatant Target;
        public LineRenderer Laser;
        public float LaserLife;
    }

    /// <summary>Real-time 3D fleet action, resolved back into the game state.</summary>
    public sealed class BattleView : MonoBehaviour
    {
        public GameController Controller;
        public BattleEvent Event;
        readonly List<Combatant> _ships = new List<Combatant>();
        Camera _cam;
        float _yaw, _pitch = 1.02f, _distance = 19f;
        bool _done;

        public void Start(GameController controller, BattleEvent ev)
        {
            Controller = controller;
            Event = ev;
            _cam = Camera.main;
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
                            float hull = def.Hull * fac.Hull;
                            bool shieldTech = st.HasTech(fleet.Owner, "voidshields");
                            if (shieldTech) hull *= 1.25f;
                            var go = new GameObject("Ship_" + kv.Key);
                            go.AddComponent<MeshFilter>().sharedMesh = ProceduralAssets.Ship(kv.Key);
                            var mat = new Material(Shader.Find("Warhammer/Ship"));
                            Color c = fac.Color;
                            mat.SetColor("_Tint", new Color(c.r * 1.8f, c.g * 1.8f,
                                c.b * 1.8f));
                            go.AddComponent<MeshRenderer>().sharedMaterial = mat;
                            int index = n++;
                            float x = side == "attacker" ? -6f - (index % 3) * 1.1f
                                : 6f + (index % 3) * 1.1f;
                            float z = ((index * 3) % 7 - 3) * 1.3f;
                            go.transform.position = new Vector3(x, 0, z);
                            go.transform.localScale = Vector3.one * 0.55f;
                            go.transform.rotation = side == "attacker"
                                ? Quaternion.Euler(0, 90, 0) : Quaternion.Euler(0, -90, 0);
                            _ships.Add(new Combatant
                            {
                                Go = go, FleetId = fid, Owner = fleet.Owner,
                                Type = kv.Key, Side = side, Hull = hull, MaxHull = hull,
                                Shield = shieldTech ? hull * 0.35f : 0,
                                MaxShield = shieldTech ? hull * 0.35f : 0,
                                Damage = def.Damage * fac.Damage
                                    * (st.HasTech(fleet.Owner, "plasma") ? 1.25f : 1f),
                                Range = def.Range * 9f,
                                Speed = def.Speed * fac.Speed
                                    * (st.HasTech(fleet.Owner, "impulse") ? 1.2f : 1f) * 4f,
                                Cooldown = Random.Range(0f, 0.6f)
                            });
                        }
                    }
                }
            }
            _cam.clearFlags = CameraClearFlags.SolidColor;
            _cam.backgroundColor = new Color(0.02f, 0.03f, 0.05f);
        }

        public int Alive(string side)
        {
            return _ships.Count(s => s.Side == side && s.Hull > 0);
        }

        public IEnumerable<Combatant> Ships { get { return _ships; } }

        void Update()
        {
            if (_done) return;
            float dt = Mathf.Min(Time.deltaTime, 0.05f) * Controller.BattleSpeed;
            for (int i = _ships.Count - 1; i >= 0; i--)
            {
                var s = _ships[i];
                if (s.Hull <= 0) continue;
                var enemies = _ships.Where(o => o.Hull > 0 && o.Side != s.Side).ToList();
                if (enemies.Count == 0) break;
                if (s.Target == null || s.Target.Hull <= 0)
                    s.Target = enemies.OrderBy(o =>
                        Vector3.Distance(o.Go.transform.position, s.Go.transform.position))
                        .First();
                var target = s.Target;
                Vector3 to = target.Go.transform.position - s.Go.transform.position;
                float dist = to.magnitude;
                s.Go.transform.rotation = Quaternion.LookRotation(to.normalized, Vector3.up);
                if (s.Damage > 0)
                {
                    if (dist > s.Range * 0.88f)
                        s.Go.transform.position += to.normalized * s.Speed * dt;
                    else
                        s.Go.transform.position += Vector3.Cross(Vector3.up, to.normalized)
                            * s.Speed * 0.22f * dt;
                }
                s.Cooldown -= dt;
                if (s.Damage > 0 && dist <= s.Range && s.Cooldown <= 0)
                {
                    s.Cooldown = 0.65f;
                    float absorbed = Mathf.Min(target.Shield, s.Damage * 0.7f);
                    target.Shield -= absorbed;
                    target.Hull -= s.Damage - absorbed * 0.4f;
                    FireLaser(s, target);
                    if (target.Hull <= 0) Destroy(target.Go);
                }
            }
            for (int i = _ships.Count - 1; i >= 0; i--)
            {
                var s = _ships[i];
                if (s.Laser == null) continue;
                s.LaserLife -= dt;
                if (s.LaserLife <= 0)
                {
                    Destroy(s.Laser.gameObject);
                    s.Laser = null;
                }
            }
            if (Alive("attacker") == 0 || Alive("defender") == 0) Finish();
        }

        void FireLaser(Combatant from, Combatant to)
        {
            var go = new GameObject("Laser");
            var lr = go.AddComponent<LineRenderer>();
            lr.positionCount = 2;
            lr.SetPosition(0, from.Go.transform.position);
            lr.SetPosition(1, to.Go.transform.position);
            lr.startWidth = lr.endWidth = 0.06f;
            lr.material = new Material(Shader.Find("Sprites/Default"));
            Color c = GameData.Factions[from.Owner].Color;
            lr.startColor = lr.endColor = c;
            from.Laser = lr;
            from.LaserLife = 0.14f;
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

        void LateUpdate()
        {
            if (_cam == null) return;
            float r = _distance * Mathf.Cos(_pitch);
            _cam.transform.position = new Vector3(Mathf.Sin(_yaw) * r,
                _distance * Mathf.Sin(_pitch), Mathf.Cos(_yaw) * r);
            _cam.transform.LookAt(Vector3.zero);
        }
    }
}
