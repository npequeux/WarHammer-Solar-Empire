#if UNITY_EDITOR
using System;
using System.IO;
using UnityEditor;
using UnityEditor.Build.Reporting;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace WarhammerEmpire.EditorTools
{
    /// <summary>Creates a minimal bootstrap scene and builds the Windows player.</summary>
    public static class BuildPlayer
    {
        const string ScenePath = "Assets/Scenes/Game.unity";

        public static void BuildWindows()
        {
            EnsureScene();
            string root = Directory.GetParent(Application.dataPath).FullName;
            string output = Path.Combine(root, "Builds", "WarhammerEmpire3D",
                "WarhammerEmpire3D.exe");
            Directory.CreateDirectory(Path.GetDirectoryName(output));

            var options = new BuildPlayerOptions
            {
                scenes = new[] { ScenePath },
                locationPathName = output,
                target = BuildTarget.StandaloneWindows64,
                options = BuildOptions.None
            };
            BuildReport report = UnityEditor.BuildPipeline.BuildPlayer(options);
            if (report.summary.result != BuildResult.Succeeded)
                throw new Exception("Build failed: " + report.summary.result);
            Debug.Log("BUILD_OK " + output);
        }

        static void EnsureScene()
        {
            if (File.Exists(Path.Combine(Directory.GetParent(Application.dataPath).FullName,
                ScenePath)))
            {
                EditorBuildSettings.scenes = new[]
                {
                    new EditorBuildSettingsScene(ScenePath, true)
                };
                return;
            }

            Directory.CreateDirectory(Path.Combine(Application.dataPath, "Scenes"));
            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,
                NewSceneMode.Single);
            var camera = new GameObject("Main Camera");
            camera.tag = "MainCamera";
            camera.AddComponent<Camera>();
            var light = new GameObject("Directional Light");
            var l = light.AddComponent<Light>();
            l.type = LightType.Directional;
            l.intensity = 1f;
            EditorSceneManager.SaveScene(scene, ScenePath);
            EditorBuildSettings.scenes = new[]
            {
                new EditorBuildSettingsScene(ScenePath, true)
            };
            AssetDatabase.SaveAssets();
        }
    }
}
#endif
