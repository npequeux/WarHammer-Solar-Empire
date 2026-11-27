using UnityEngine;

namespace WarhammerEmpire
{
    /// <summary>Auto-start: open the project and press Play, no scene setup needed.</summary>
    public static class Bootstrap
    {
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Start()
        {
            if (GameObject.Find("GameController") != null) return;

            var lightGo = new GameObject("Star Light");
            var light = lightGo.AddComponent<Light>();
            light.type = LightType.Directional;
            light.color = new Color(1f, 0.95f, 0.85f);
            light.intensity = 1.1f;
            lightGo.transform.rotation = Quaternion.Euler(45, 30, 0);
            RenderSettings.ambientLight = new Color(0.12f, 0.14f, 0.20f);

            var controllerGo = new GameObject("GameController");
            controllerGo.AddComponent<GameController>();

            var hudGo = new GameObject("Hud");
            var hud = hudGo.AddComponent<Hud>();
            hud.Controller = controllerGo.GetComponent<GameController>();

            Debug.Log("Warhammer Empire 3D ready - 38 systems, 4 factions.");
        }
    }
}
