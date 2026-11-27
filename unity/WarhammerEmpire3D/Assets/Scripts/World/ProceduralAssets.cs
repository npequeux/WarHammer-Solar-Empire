using System.Collections.Generic;
using UnityEngine;

namespace WarhammerEmpire
{
    /// <summary>All visual assets are generated at runtime - no downloaded art.</summary>
    public static class ProceduralAssets
    {
        static readonly Dictionary<string, Texture2D> PlanetCache =
            new Dictionary<string, Texture2D>();
        static readonly Dictionary<string, Mesh> ShipCache =
            new Dictionary<string, Mesh>();
        static Texture2D _glow, _nebula;
        static Mesh _sphere, _starfield, _quad;

        public static Mesh Quad()
        {
            if (_quad != null) return _quad;
            _quad = new Mesh();
            _quad.vertices = new[]
            {
                new Vector3(-0.5f, -0.5f, 0), new Vector3(0.5f, -0.5f, 0),
                new Vector3(0.5f, 0.5f, 0), new Vector3(-0.5f, 0.5f, 0)
            };
            _quad.uv = new[] { Vector2.zero, Vector2.right, Vector2.one, Vector2.up };
            _quad.triangles = new[] { 0, 1, 2, 0, 2, 3 };
            _quad.RecalculateNormals();
            return _quad;
        }

        // ------------------------------------------------------------ noise
        static float Hash(int x, int y, int seed)
        {
            unchecked
            {
                int h = x * 374761393 + y * 668265263 + seed * 1442695041;
                h = (h ^ (h >> 13)) * 1274126177;
                return ((h ^ (h >> 16)) & 0x7fffffff) / 2147483647f;
            }
        }

        static float Smooth(float t) { return t * t * (3 - 2 * t); }

        static float ValueNoise(float x, float y, int seed)
        {
            int x0 = Mathf.FloorToInt(x), y0 = Mathf.FloorToInt(y);
            float fx = Smooth(x - x0), fy = Smooth(y - y0);
            float a = Hash(x0, y0, seed), b = Hash(x0 + 1, y0, seed);
            float c = Hash(x0, y0 + 1, seed), d = Hash(x0 + 1, y0 + 1, seed);
            return Mathf.Lerp(Mathf.Lerp(a, b, fx), Mathf.Lerp(c, d, fx), fy);
        }

        static float Fbm(float x, float y, int seed, int octaves)
        {
            float sum = 0, amp = 1, norm = 0, freq = 1;
            for (int o = 0; o < octaves; o++)
            {
                sum += ValueNoise(x * freq, y * freq, seed + o * 37) * amp;
                norm += amp;
                amp *= 0.52f;
                freq *= 2;
            }
            return sum / norm;
        }

        // --------------------------------------------------------- textures
        public static Texture2D PlanetTexture(string type, Color baseColor, int seed)
        {
            string key = type + "_" + seed;
            if (PlanetCache.TryGetValue(key, out var cached)) return cached;
            const int w = 2048, h = 1024;
            var tex = new Texture2D(w, h, TextureFormat.RGB24, true, false)
            {
                wrapMode = TextureWrapMode.Repeat,
                filterMode = FilterMode.Trilinear,
                anisoLevel = 8,
                name = "Planet_" + type
            };
            var px = new Color32[w * h];
            Color ice = new Color(0.88f, 0.94f, 1f);
            Color cloud = new Color(0.95f, 0.96f, 1f);
            for (int y = 0; y < h; y++)
            {
                float v = (float)y / h;
                float lat = Mathf.Abs(v - 0.5f) * 2f;
                for (int x = 0; x < w; x++)
                {
                    float u = (float)x / w;
                    float elev = Fbm(u * 7f, v * 4f, seed, 3) * 0.72f
                               + Fbm(u * 19f, v * 11f, seed + 91, 3) * 0.28f;
                    Color c = Color.Lerp(baseColor * 0.45f,
                        Color.Lerp(baseColor, Color.white * 0.85f, 0.35f),
                        Mathf.SmoothStep(0.25f, 0.78f, elev));
                    float iceAmount = Mathf.SmoothStep(0.80f, 0.96f, lat);
                    c = Color.Lerp(c, ice, iceAmount);
                    float clouds = Fbm(u * 9f + 4f, v * 6f, seed + 211, 3);
                    float cloudAmount = Mathf.SmoothStep(0.62f, 0.82f, clouds) * 0.45f;
                    c = Color.Lerp(c, cloud, cloudAmount);
                    px[y * w + x] = c;
                }
            }
            tex.SetPixels32(px);
            tex.Apply(true, false);
            PlanetCache[key] = tex;
            return tex;
        }

        public static Texture2D Glow()
        {
            if (_glow != null) return _glow;
            const int s = 256;
            _glow = new Texture2D(s, s, TextureFormat.RGBA32, false);
            var px = new Color32[s * s];
            for (int y = 0; y < s; y++)
                for (int x = 0; x < s; x++)
                {
                    float dx = (x - s / 2f) / (s / 2f), dy = (y - s / 2f) / (s / 2f);
                    float d = Mathf.Clamp01(Mathf.Sqrt(dx * dx + dy * dy));
                    float a = Mathf.Pow(1 - d, 2.6f);
                    px[y * s + x] = new Color32(255, 255, 255, (byte)(a * 255));
                }
            _glow.SetPixels32(px); _glow.Apply();
            return _glow;
        }

        public static Texture2D Nebula(int seed)
        {
            if (_nebula != null) return _nebula;
            const int s = 512;
            _nebula = new Texture2D(s, s, TextureFormat.RGBA32, false);
            var px = new Color32[s * s];
            for (int y = 0; y < s; y++)
                for (int x = 0; x < s; x++)
                {
                    float dx = (x - s / 2f) / (s / 2f), dy = (y - s / 2f) / (s / 2f);
                    float d = Mathf.Clamp01(Mathf.Sqrt(dx * dx + dy * dy));
                    float n = Fbm(x / 48f, y / 48f, seed, 5);
                    float a = Mathf.Pow(1 - d, 2f) * Mathf.Clamp01(n * 1.5f);
                    px[y * s + x] = new Color32(150, 120, 220, (byte)(a * 160));
                }
            _nebula.SetPixels32(px); _nebula.Apply();
            return _nebula;
        }

        // ------------------------------------------------------------ meshes
        public static Mesh Sphere()
        {
            if (_sphere != null) return _sphere;
            var b = new MeshBuilder();
            const int rings = 32, seg = 64;
            for (int r = 0; r <= rings; r++)
            {
                float theta = Mathf.PI * r / rings;
                for (int s = 0; s <= seg; s++)
                {
                    float phi = 2 * Mathf.PI * s / seg;
                    b.Vert(new Vector3(Mathf.Sin(theta) * Mathf.Cos(phi),
                        Mathf.Cos(theta), Mathf.Sin(theta) * Mathf.Sin(phi)),
                        new Vector2((float)s / seg, 1f - (float)r / rings));
                }
            }
            for (int r = 0; r < rings; r++)
                for (int s = 0; s < seg; s++)
                {
                    int a = r * (seg + 1) + s, c = a + seg + 1;
                    b.Tri(a, c, a + 1); b.Tri(c, c + 1, a + 1);
                }
            _sphere = b.Build("Sphere");
            return _sphere;
        }

        public static Mesh Ship(string type)
        {
            if (ShipCache.TryGetValue(type, out var cached)) return cached;
            var b = new MeshBuilder();
            Color steel = new Color(0.55f, 0.58f, 0.63f);
            Color dark = new Color(0.26f, 0.29f, 0.34f);
            Color light = new Color(0.78f, 0.80f, 0.84f);
            Color engine = new Color(1f, 0.78f, 0.42f);
            float s = 1f;
            switch (type)
            {
                case "frigate":
                    b.Hull(new[] { S(-1.7f, .06f, .06f), S(-1.1f, .20f, .16f),
                        S(0.1f, .30f, .22f), S(1.1f, .22f, .17f), S(1.8f, .04f, .04f) }, steel);
                    b.Box(new Vector3(-0.2f, 0, .48f), new Vector3(1.3f, .1f, .55f), dark);
                    b.Box(new Vector3(-0.2f, 0, -.48f), new Vector3(1.3f, .1f, .55f), dark);
                    b.Box(new Vector3(.55f, .24f, 0), new Vector3(.7f, .22f, .26f), light);
                    b.Box(new Vector3(-1.72f, 0, -.18f), new Vector3(.12f, .16f, .16f), engine, true);
                    b.Box(new Vector3(-1.72f, 0, .18f), new Vector3(.12f, .16f, .16f), engine, true);
                    break;
                case "cruiser":
                    b.Hull(new[] { S(-2.8f, .10f, .10f), S(-2f, .36f, .24f),
                        S(-.4f, .48f, .32f), S(1.6f, .40f, .28f), S(2.6f, .08f, .08f) }, steel);
                    b.Box(new Vector3(-.5f, 0, .62f), new Vector3(2.2f, .16f, .52f), dark);
                    b.Box(new Vector3(-.5f, 0, -.62f), new Vector3(2.2f, .16f, .52f), dark);
                    b.Box(new Vector3(.4f, .36f, 0), new Vector3(1f, .26f, .34f), light);
                    foreach (float x in new[] { -.9f, .7f, 1.6f })
                        b.Box(new Vector3(x, .34f, 0), new Vector3(.28f, .22f, .1f), dark);
                    foreach (float z in new[] { -.28f, 0f, .28f })
                        b.Box(new Vector3(-2.82f, 0, z), new Vector3(.14f, .18f, .16f), engine, true);
                    break;
                case "battleship":
                    b.Hull(new[] { S(-4.4f, .18f, .16f), S(-3.3f, .72f, .38f),
                        S(-.5f, .92f, .5f), S(2.5f, .74f, .4f), S(3.8f, .14f, .14f) }, steel);
                    b.Box(new Vector3(-1.2f, 0, 1.05f), new Vector3(4f, .22f, .66f), dark);
                    b.Box(new Vector3(-1.2f, 0, -1.05f), new Vector3(4f, .22f, .66f), dark);
                    b.Box(new Vector3(.6f, .58f, 0), new Vector3(2f, .42f, .48f), light);
                    foreach (float x in new[] { -2f, -.2f, 1.6f })
                        foreach (float z in new[] { -.55f, .55f })
                            b.Box(new Vector3(x, .58f, z), new Vector3(.46f, .36f, .22f), dark);
                    foreach (float z in new[] { -.55f, -.18f, .18f, .55f })
                        b.Box(new Vector3(-4.42f, 0, z), new Vector3(.18f, .22f, .18f), engine, true);
                    break;
                case "carrier":
                    b.Hull(new[] { S(-3.6f, .18f, .14f), S(-2.6f, .85f, .24f),
                        S(-.2f, 1.1f, .3f), S(2.4f, .9f, .26f), S(3.3f, .16f, .14f) }, steel);
                    b.Box(new Vector3(0, .34f, 0), new Vector3(4.4f, .08f, 1.7f), dark);
                    foreach (float x in new[] { -1.4f, -.4f, .6f, 1.6f })
                        b.Box(new Vector3(x, .39f, 0), new Vector3(.08f, .03f, 1.36f), light, true);
                    b.Box(new Vector3(2f, .62f, .55f), new Vector3(1f, .42f, .4f), light);
                    foreach (float z in new[] { -.55f, .55f })
                        b.Box(new Vector3(-3.62f, 0, z), new Vector3(.18f, .2f, .18f), engine, true);
                    break;
                case "transport":
                    b.Hull(new[] { S(-2f, .28f, .26f), S(-1.4f, .52f, .42f),
                        S(1.2f, .52f, .42f), S(1.9f, .28f, .26f) }, steel);
                    foreach (float x in new[] { -1f, -.2f, .6f })
                        foreach (float y in new[] { -.42f, .42f })
                            b.Box(new Vector3(x, y, 0), new Vector3(.66f, .3f, .8f), dark);
                    b.Box(new Vector3(1.55f, .34f, 0), new Vector3(.5f, .24f, .34f), light);
                    break;
                case "titan":
                    b.Hull(new[] { S(-6.2f, .3f, .28f), S(-4.8f, 1.25f, .62f),
                        S(-1f, 1.55f, .9f), S(3f, 1.15f, .7f), S(5f, .24f, .24f) }, dark);
                    b.Box(new Vector3(-1f, .9f, 0), new Vector3(3.2f, .55f, .75f), light);
                    foreach (float x in new[] { -3.2f, -.8f, 1.8f })
                    {
                        b.Box(new Vector3(x, 1.25f, 0), new Vector3(.44f, .85f, .34f), steel);
                        b.Box(new Vector3(x, 1.8f, 0), new Vector3(.14f, .4f, .14f), engine, true);
                    }
                    foreach (float z in new[] { -1.2f, 1.2f })
                        b.Box(new Vector3(-.5f, 0, z), new Vector3(5f, .3f, .55f), steel);
                    foreach (float z in new[] { -.95f, -.32f, .32f, .95f })
                        b.Box(new Vector3(-6.22f, 0, z), new Vector3(.24f, .28f, .22f), engine, true);
                    break;
                default:
                    b.Box(Vector3.zero, new Vector3(2, .4f, .8f), steel);
                    break;
            }
            var mesh = b.Build("Ship_" + type);
            ShipCache[type] = mesh;
            return mesh;
        }

        struct Section { public float X, W, H; }
        static Section S(float x, float w, float h)
        {
            return new Section { X = x, W = w, H = h };
        }

        public static Mesh Starfield()
        {
            if (_starfield != null) return _starfield;
            var b = new MeshBuilder();
            var rng = new System.Random(4242);
            for (int i = 0; i < 1800; i++)
            {
                var dir = new Vector3((float)rng.NextDouble() * 2 - 1,
                    (float)rng.NextDouble() * 2 - 1,
                    (float)rng.NextDouble() * 2 - 1).normalized;
                float r = 140f;
                var p = dir * r;
                float size = 0.05f + (float)rng.NextDouble() * 0.16f;
                b.Quad(p - Vector3.right * size - Vector3.up * size,
                    p + Vector3.right * size - Vector3.up * size,
                    p + Vector3.right * size + Vector3.up * size,
                    p - Vector3.right * size + Vector3.up * size,
                    Color.white);
            }
            _starfield = b.Build("Starfield");
            return _starfield;
        }

        // ------------------------------------------------------------- builder
        sealed class MeshBuilder
        {
            readonly List<Vector3> _v = new List<Vector3>();
            readonly List<int> _t = new List<int>();
            readonly List<Color> _c = new List<Color>();
            readonly List<Vector2> _uv = new List<Vector2>();

            public void Vert(Vector3 p) { Vert(p, Vector2.zero); }
            public void Vert(Vector3 p, Vector2 uv)
            {
                _v.Add(p); _c.Add(Color.white); _uv.Add(uv);
            }

            public void Tri(int a, int b, int c)
            {
                _t.Add(a); _t.Add(b); _t.Add(c);
            }

            public void Quad(Vector3 a, Vector3 b, Vector3 c, Vector3 d, Color col,
                bool accent = false)
            {
                int s = _v.Count;
                _v.Add(a); _v.Add(b); _v.Add(c); _v.Add(d);
                _uv.Add(Vector2.zero); _uv.Add(Vector2.right);
                _uv.Add(Vector2.one); _uv.Add(Vector2.up);
                for (int i = 0; i < 4; i++) _c.Add(new Color(col.r, col.g, col.b, accent ? 1 : 0));
                _t.Add(s); _t.Add(s + 1); _t.Add(s + 2);
                _t.Add(s); _t.Add(s + 2); _t.Add(s + 3);
            }

            public void Box(Vector3 centre, Vector3 size, Color col, bool accent = false)
            {
                Vector3 h = size * 0.5f;
                Vector3[] p =
                {
                    centre + new Vector3(-h.x, -h.y, -h.z),
                    centre + new Vector3( h.x, -h.y, -h.z),
                    centre + new Vector3( h.x,  h.y, -h.z),
                    centre + new Vector3(-h.x,  h.y, -h.z),
                    centre + new Vector3(-h.x, -h.y,  h.z),
                    centre + new Vector3( h.x, -h.y,  h.z),
                    centre + new Vector3( h.x,  h.y,  h.z),
                    centre + new Vector3(-h.x,  h.y,  h.z)
                };
                Quad(p[0], p[1], p[2], p[3], col, accent);
                Quad(p[5], p[4], p[7], p[6], col, accent);
                Quad(p[4], p[0], p[3], p[7], col, accent);
                Quad(p[1], p[5], p[6], p[2], col, accent);
                Quad(p[3], p[2], p[6], p[7], col, accent);
                Quad(p[4], p[5], p[1], p[0], col, accent);
            }

            public void Hull(Section[] sections, Color col)
            {
                var rings = new List<Vector3[]>();
                foreach (var sec in sections)
                {
                    rings.Add(new[]
                    {
                        new Vector3(sec.X, -sec.H, -sec.W),
                        new Vector3(sec.X,  sec.H, -sec.W),
                        new Vector3(sec.X,  sec.H,  sec.W),
                        new Vector3(sec.X, -sec.H,  sec.W)
                    });
                }
                for (int i = 0; i < rings.Count - 1; i++)
                    for (int k = 0; k < 4; k++)
                        Quad(rings[i][k], rings[i + 1][k], rings[i + 1][(k + 1) % 4],
                            rings[i][(k + 1) % 4], col);
                Quad(rings[0][3], rings[0][2], rings[0][1], rings[0][0], col);
                var last = rings[rings.Count - 1];
                Quad(last[0], last[1], last[2], last[3], col);
            }

            public Mesh Build(string name)
            {
                var m = new Mesh { name = name };
                m.SetVertices(_v);
                m.SetTriangles(_t, 0);
                m.SetColors(_c);
                m.SetUVs(0, _uv);
                m.RecalculateNormals();
                m.RecalculateBounds();
                return m;
            }
        }
    }
}
