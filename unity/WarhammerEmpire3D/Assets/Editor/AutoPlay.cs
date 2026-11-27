#if UNITY_EDITOR
using UnityEditor;
using UnityEngine;

namespace WarhammerEmpire.EditorTools
{
    // Temporary verification hook: enter Play mode as soon as the editor loads.
    public static class AutoPlay
    {
        [InitializeOnLoadMethod]
        static void OnLoad()
        {
            EditorApplication.update -= TryPlay;
            EditorApplication.update += TryPlay;
        }

        static int _frames;

        static void TryPlay()
        {
            if (Application.isBatchMode)
            {
                EditorApplication.update -= TryPlay;
                return;
            }
            if (EditorApplication.isPlayingOrWillChangePlaymode)
            {
                EditorApplication.update -= TryPlay;
                return;
            }
            if (EditorApplication.isCompiling || EditorApplication.isUpdating)
                return;
            if (++_frames < 20)
                return;
            EditorApplication.update -= TryPlay;
            UnityEngine.Debug.Log("AUTOPLAY: setting isPlaying = true");
            EditorApplication.isPlaying = true;
            UnityEngine.Debug.Log("AUTOPLAY: isPlaying now " + EditorApplication.isPlaying);
        }
    }
}
#endif
