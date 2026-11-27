using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace WarhammerEmpire
{
    /// <summary>Builds and animates the 3D galaxy from the game state.</summary>
    public sealed class GalaxyView : MonoBehaviour
    {
        public GameState State;
        public GameController Controller;

        readonly List<Transform> _planetBodies = new List<Transform>();
        readonly Dictionary<int, GameObject> _systemObjects = new Dictionary<int, GameObject>();
        readonly Dictionary<int, GameObject> _fleetObjects = new Dictionary<int, GameObject>();
        readonly List<LineRenderer> _laneLines = new List<LineRenderer>();
        readonly List<Transform> _glows = new List<Transform>();

        Camera _cam;
        Transform _selectionRing;
        float _yaw = 0.65f, _pitch = 0.8f, _distance = 15.5f;
        Vector3 _target = Vector3.zero;
        bool _dragging;
        Vector2 _lastMouse;
        int _dragButton;
        float _time;

        Material _planetMat, _shipMat, _glowMat, _lineMat;
        Mesh _sphere;
        Texture2D _white;

        public void Build(GameState state, GameController controller)
        {
            State = state;
            Controller = controller;
            _cam = Camera.main;
            if (_cam == null)
            {
                var go = new GameObject("Main Camera");
                go.tag = "MainCamera";
                _cam = go.AddComponent<Camera>();
            }
            _cam.clearFlags = CameraClearFlags.SolidColor;
            _cam.backgroundColor = new Color(0.015f, 0.02f, 0.045f);
            _cam.fieldOfView = 55f;
            _cam.nearClipPlane = 0.05f;
            _cam.farClipPlane = 400f;

            _white = new Texture2D(1, 1);
            _white.SetPixel(0, 0, Color.white); _white.Apply();
            _sphere = ProceduralAssets.Sphere();

            _planetMat = new Material(Shader.Find("Warhammer/Planet"));
            _shipMat = new Material(Shader.Find("Warhammer/Ship"));
            _glowMat = new Material(Shader.Find("Warhammer/UnlitColor"));
            _glowMat.mainTexture = ProceduralAssets.Glow();
            _lineMat = new Material(Shader.Find("Sprites/Default"));

            BuildStarfield();
            BuildNebulae();
            BuildLanes();
            foreach (var s in State.Systems) BuildSystem(s);
            BuildSelectionRing();
            RebuildFleets();
        }

        void BuildStarfield()
        {
            var go = new GameObject("Starfield");
            var mf = go.AddComponent<MeshFilter>();
            mf.sharedMesh = ProceduralAssets.Starfield();
            var mr = go.AddComponent<MeshRenderer>();
            var mat = new Material(Shader.Find("Sprites/Default"));
            mat.mainTexture = _white;
            mr.sharedMaterial = mat;
        }

        void BuildNebulae()
        {
            for (int i = 0; i < 6; i++)
            {
                var go = new GameObject("Nebula " + i);
                var mf = go.AddComponent<MeshFilter>();
                mf.sharedMesh = Quad();
                var mr = go.AddComponent<MeshRenderer>();
                var mat = new Material(Shader.Find("Warhammer/UnlitColor"));
                mat.mainTexture = ProceduralAssets.Nebula(11 + i * 7);
                mat.color = new Color(0.55f, 0.45f, 0.85f, 0.45f);
                mr.sharedMaterial = mat;
                float a = i * 1.7f;
                go.transform.position = new Vector3(
                    Mathf.Cos(a) * 55f, -18f, Mathf.Sin(a) * 45f);
                go.transform.localScale = new Vector3(70, 45, 1);
                go.transform.rotation = Quaternion.Euler(90, 0, 0);
            }
        }

        static Mesh Quad()
        {
            var m = new Mesh();
            m.vertices = new[]
            {
                new Vector3(-0.5f,-0.5f,0), new Vector3(0.5f,-0.5f,0),
                new Vector3(0.5f,0.5f,0), new Vector3(-0.5f,0.5f,0)
            };
            m.uv = new[] { Vector2.zero, Vector2.right, Vector2.one, Vector2.up };
            m.triangles = new[] { 0, 1, 2, 0, 2, 3 };
            m.RecalculateNormals();
            return m;
        }

        void BuildLanes()
        {
            foreach (var lane in State.Lanes)
            {
                var go = new GameObject("Lane");
                var lr = go.AddComponent<LineRenderer>();
                lr.positionCount = 2;
                lr.SetPosition(0, State.Systems[lane[0]].WorldPos);
                lr.SetPosition(1, State.Systems[lane[1]].WorldPos);
                lr.startWidth = lr.endWidth = 0.025f;
                lr.material = _lineMat;
                lr.startColor = lr.endColor = new Color(0.35f, 0.42f, 0.55f, 0.6f);
                _laneLines.Add(lr);
                go.name = "Lane_" + lane[0] + "_" + lane[1];
            }
        }

        void BuildSystem(StarSystem s)
        {
            var root = new GameObject("System_" + s.Name);
            root.transform.position = s.WorldPos;
            _systemObjects[s.Id] = root;

            // Star sphere, unlit and bright.
            var star = new GameObject("Star");
            star.transform.SetParent(root.transform, false);
            star.transform.localScale = Vector3.one * 0.30f;
            star.AddComponent<MeshFilter>().sharedMesh = _sphere;
            var starMat = new Material(Shader.Find("Warhammer/UnlitColor"));
            starMat.color = new Color(s.StarColor.r * 2.2f, s.StarColor.g * 2.2f,
                s.StarColor.b * 2.2f, 1f);
            star.AddComponent<MeshRenderer>().sharedMaterial = starMat;

            // Corona billboard.
            var glow = new GameObject("Corona");
            glow.transform.SetParent(root.transform, false);
            glow.AddComponent<MeshFilter>().sharedMesh = Quad();
            var gm = new Material(_glowMat);
            gm.color = new Color(s.StarColor.r, s.StarColor.g, s.StarColor.b, 0.55f);
            glow.AddComponent<MeshRenderer>().sharedMaterial = gm;
            glow.transform.localScale = Vector3.one * 1.9f;
            _glows.Add(glow.transform);

            // Planets and rings.
            for (int k = 0; k < s.Planets.Count; k++)
            {
                var p = s.Planets[k];
                var planet = new GameObject("Planet_" + p.Type);
                planet.transform.SetParent(root.transform, false);
                planet.transform.localScale = Vector3.one * p.Size;
                planet.AddComponent<MeshFilter>().sharedMesh = _sphere;
                var pm = new Material(_planetMat);
                int typeIndex = GameData.PlanetTypes.ToList()
                    .FindIndex(t => t[0] == p.Type);
                pm.mainTexture = ProceduralAssets.PlanetTexture(p.Type, p.Color,
                    100 + Mathf.Max(0, typeIndex) * 13);
                pm.SetVector("_LightDir", new Vector4(0.5f, 0.7f, 0.3f, 0));
                pm.SetColor("_Atmosphere", p.Color);
                planet.AddComponent<MeshRenderer>().sharedMaterial = pm;
                _planetBodies.Add(planet.transform);
                planet.transform.localPosition = OrbitPosition(p, _time);

                var atmo = new GameObject("Atmosphere");
                atmo.transform.SetParent(planet.transform, false);
                atmo.transform.localScale = Vector3.one * 1.12f;
                atmo.AddComponent<MeshFilter>().sharedMesh = _sphere;
                var am = new Material(Shader.Find("Warhammer/Atmosphere"));
                am.SetColor("_Color", new Color(p.Color.r, p.Color.g, p.Color.b, 0.9f));
                atmo.AddComponent<MeshRenderer>().sharedMaterial = am;

                // Atmospheric halo sprite.
                var halo = new GameObject("Halo");
                halo.transform.SetParent(planet.transform, false);
                halo.AddComponent<MeshFilter>().sharedMesh = Quad();
                var hm = new Material(_glowMat);
                hm.color = new Color(p.Color.r, p.Color.g, p.Color.b, 0.22f);
                halo.AddComponent<MeshRenderer>().sharedMaterial = hm;
                halo.transform.localScale = Vector3.one * 2.3f;
                _glows.Add(halo.transform);

                if (p.Size > 0.19f)
                {
                    var ring = new GameObject("Ring");
                    ring.transform.SetParent(planet.transform, false);
                    var lr = ring.AddComponent<LineRenderer>();
                    lr.positionCount = 49;
                    lr.loop = false;
                    lr.useWorldSpace = false;
                    for (int i = 0; i <= 48; i++)
                    {
                        float a = i * Mathf.PI * 2 / 48;
                        lr.SetPosition(i, new Vector3(Mathf.Cos(a) * 1.7f, 0,
                            Mathf.Sin(a) * 1.7f));
                    }
                    lr.startWidth = lr.endWidth = 0.035f;
                    lr.material = _lineMat;
                    lr.startColor = lr.endColor = p.Color;
                }
            }

            // Ownership ring.
            if (s.Owner != null)
            {
                var ring = new GameObject("OwnerRing");
                ring.transform.SetParent(root.transform, false);
                var lr = ring.AddComponent<LineRenderer>();
                lr.positionCount = 49;
                float radius = 1.85f + s.Buildings.Count * 0.07f;
                for (int i = 0; i <= 48; i++)
                {
                    float a = i * Mathf.PI * 2 / 48;
                    lr.SetPosition(i, new Vector3(Mathf.Cos(a) * radius, 0,
                        Mathf.Sin(a) * radius));
                }
                lr.startWidth = lr.endWidth = 0.035f;
                lr.material = _lineMat;
                Color c = State.FactionColor(s.Owner);
                lr.startColor = lr.endColor = new Color(c.r, c.g, c.b, 0.9f);
            }
        }

        static Vector3 OrbitPosition(PlanetInfo p, float t)
        {
            float a = p.Angle + t * 0.055f * (1 + p.Size * 6);
            return new Vector3(Mathf.Cos(a) * p.Orbit,
                Mathf.Sin(a * 0.7f) * 0.12f,
                Mathf.Sin(a) * p.Orbit * 0.65f);
        }

        void BuildSelectionRing()
        {
            var go = new GameObject("Selection");
            var lr = go.AddComponent<LineRenderer>();
            lr.positionCount = 49;
            for (int i = 0; i <= 48; i++)
            {
                float a = i * Mathf.PI * 2 / 48;
                lr.SetPosition(i, new Vector3(Mathf.Cos(a), 0, Mathf.Sin(a)));
            }
            lr.startWidth = lr.endWidth = 0.04f;
            lr.material = _lineMat;
            lr.startColor = lr.endColor = new Color(0.95f, 0.76f, 0.38f);
            _selectionRing = go.transform;
        }

        public void RebuildFleets()
        {
            foreach (var obj in _fleetObjects.Values) Destroy(obj);
            _fleetObjects.Clear();
            foreach (var f in State.Fleets.Values)
            {
                var root = new GameObject("Fleet_" + f.Name);
                _fleetObjects[f.Id] = root;
                string type = f.Ships.Count > 0
                    ? f.Ships.OrderByDescending(kv => kv.Value).First().Key : "frigate";
                var mesh = ProceduralAssets.Ship(type);
                Color c = State.FactionColor(f.Owner);
                int count = Mathf.Min(4, f.Ships.Values.Sum());
                for (int i = 0; i < count; i++)
                {
                    var ship = new GameObject("Ship");
                    ship.transform.SetParent(root.transform, false);
                    ship.AddComponent<MeshFilter>().sharedMesh = mesh;
                    var mat = new Material(_shipMat);
                    mat.SetColor("_Tint", new Color(c.r * 1.8f, c.g * 1.8f, c.b * 1.8f));
                    ship.AddComponent<MeshRenderer>().sharedMaterial = mat;
                    float a = i * Mathf.PI * 2 / Mathf.Max(1, count) + f.Id * 0.7f;
                    ship.transform.localPosition = new Vector3(
                        Mathf.Cos(a) * 1.15f, 0.62f + i * 0.12f,
                        Mathf.Sin(a) * 1.15f);
                    ship.transform.localScale = Vector3.one * 0.95f;
                    ship.transform.localRotation = Quaternion.Euler(0, -a * Mathf.Rad2Deg, 0);

                    var engine = new GameObject("Engine Light");
                    engine.transform.SetParent(ship.transform, false);
                    engine.transform.localPosition = new Vector3(-1.2f, 0, 0);
                    engine.transform.localRotation = Quaternion.Euler(0, 0, 90);
                    engine.AddComponent<MeshFilter>().sharedMesh = ProceduralAssets.Quad();
                    var em = new Material(Shader.Find("Warhammer/UnlitColor"));
                    em.mainTexture = ProceduralAssets.Glow();
                    em.color = new Color(1f, 0.78f, 0.4f, 0.85f);
                    engine.AddComponent<MeshRenderer>().sharedMaterial = em;
                    engine.transform.localScale = new Vector3(0.75f, 0.75f, 1);

                    var wake = new GameObject("Wake");
                    var wl = wake.AddComponent<LineRenderer>();
                    wl.useWorldSpace = false;
                    wl.positionCount = 5;
                    wl.startWidth = 0.09f;
                    wl.endWidth = 0.01f;
                    wl.material = new Material(Shader.Find("Sprites/Default"));
                    wl.startColor = new Color(c.r, c.g, c.b, 0.8f);
                    wl.endColor = new Color(c.r, c.g, c.b, 0f);
                    for (int k = 0; k < 5; k++)
                        wl.SetPosition(k, new Vector3(-1.4f - k * 0.55f, 0, 0));
                }
                var marker = new GameObject("Fleet Marker");
                marker.transform.SetParent(root.transform, false);
                var mlr = marker.AddComponent<LineRenderer>();
                mlr.useWorldSpace = false;
                mlr.positionCount = 33;
                for (int k = 0; k <= 32; k++)
                {
                    float a = k * Mathf.PI * 2 / 32;
                    mlr.SetPosition(k, new Vector3(Mathf.Cos(a) * 1.55f, 0,
                        Mathf.Sin(a) * 1.55f));
                }
                mlr.startWidth = mlr.endWidth = 0.025f;
                mlr.material = new Material(Shader.Find("Sprites/Default"));
                mlr.startColor = mlr.endColor = new Color(c.r, c.g, c.b, 0.7f);
                UpdateFleetPositions();
            }
        }

        void UpdateFleetPositions()
        {
            foreach (var kv in _fleetObjects)
            {
                var f = State.GetFleet(kv.Key);
                if (f == null) continue;
                var s = State.System(f.System);
                kv.Value.transform.position = s.WorldPos;
            }
        }

        void Update()
        {
            _time += Time.deltaTime;
            foreach (var p in _planetBodies)
            {
                // The parent is the system root; derive planet info from its name index.
                // Positions are refreshed by the owning system loop below.
            }
            int i = 0;
            foreach (var s in State.Systems)
            {
                var root = _systemObjects[s.Id];
                for (int k = 0; k < s.Planets.Count; k++)
                {
                    var planet = root.transform.Find("Planet_" + s.Planets[k].Type);
                    if (planet != null)
                        planet.localPosition = OrbitPosition(s.Planets[k], _time);
                    i++;
                }
            }
            UpdateFleetPositions();
            if (_selectionRing != null && Controller.SelectedSystem >= 0)
            {
                _selectionRing.position = State.System(Controller.SelectedSystem).WorldPos;
                float r = 2.0f + Mathf.Sin(_time * 2.2f) * 0.12f;
                _selectionRing.localScale = Vector3.one * r;
            }
            HandleInput();
            UpdateCamera();
            foreach (var g in _glows)
                if (g != null) g.LookAt(_cam.transform.position);
        }

        void HandleInput()
        {
            if (UnityEngine.Input.GetMouseButtonDown(1))
            { _dragging = true; _dragButton = 1; _lastMouse = UnityEngine.Input.mousePosition; }
            if (UnityEngine.Input.GetMouseButtonDown(2))
            { _dragging = true; _dragButton = 2; _lastMouse = UnityEngine.Input.mousePosition; }
            if (UnityEngine.Input.GetMouseButtonUp(1) || UnityEngine.Input.GetMouseButtonUp(2))
                _dragging = false;
            if (_dragging)
            {
                Vector2 d = (Vector2)UnityEngine.Input.mousePosition - _lastMouse;
                if (_dragButton == 1)
                {
                    _yaw -= d.x * 0.006f;
                    _pitch = Mathf.Clamp(_pitch + d.y * 0.005f, 0.12f, 1.45f);
                }
                else
                {
                    _target -= _cam.transform.right * d.x * 0.012f * _distance;
                    _target -= _cam.transform.up * d.y * 0.012f * _distance;
                }
                _lastMouse = UnityEngine.Input.mousePosition;
            }
            float wheel = UnityEngine.Input.mouseScrollDelta.y;
            if (Mathf.Abs(wheel) > 0.01f)
                _distance = Mathf.Clamp(_distance * (wheel > 0 ? 0.9f : 1.11f), 1.6f, 38f);

            if (UnityEngine.Input.GetMouseButtonDown(0) && Controller != null)
            {
                Vector2 mouse = UnityEngine.Input.mousePosition;
                float best = 32f;
                int hit = -1;
                foreach (var s in State.Systems)
                {
                    Vector3 sp = _cam.WorldToScreenPoint(s.WorldPos);
                    if (sp.z <= 0) continue;
                    float dist = Vector2.Distance(new Vector2(sp.x, sp.y), mouse);
                    if (dist < best) { best = dist; hit = s.Id; }
                }
                if (hit >= 0) Controller.SelectSystem(hit);
            }
        }

        void UpdateCamera()
        {
            float r = _distance * Mathf.Cos(_pitch);
            var eye = _target + new Vector3(
                r * Mathf.Cos(_yaw), _distance * Mathf.Sin(_pitch),
                r * Mathf.Sin(_yaw));
            _cam.transform.position = eye;
            _cam.transform.LookAt(_target);
        }

        public Vector3 FleetWorld(int fleetId)
        {
            var f = State.GetFleet(fleetId);
            return f == null ? Vector3.zero : State.System(f.System).WorldPos;
        }

        public void Focus(int sid, float distance = 4f)
        {
            _target = State.System(sid).WorldPos;
            _distance = distance;
            _pitch = 0.45f;
        }
    }
}
