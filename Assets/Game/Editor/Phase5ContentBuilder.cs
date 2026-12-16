using System;
using System.IO;
using UnityEditor;
using UnityEngine;

namespace RocketGame.Editor
{
    /// <summary>Phase 5 release-hardening helpers. Generator-side counterparts live in HardwareBuilder.Phase3.cs
    /// (backdrop material GPU-instancing flag) so clean regeneration produces the same assets.</summary>
    public static class Phase5ContentBuilder
    {
        public static readonly string[] InstancedMegapolisMaterials =
        {
            "Megapolis_Concrete", "Megapolis_DeckSteel", "Megapolis_Emit_Warm", "Megapolis_Glass",
            "Megapolis_Facade", "Megapolis_Emit_Cool"
        };

        [MenuItem("Rocket Game/Phase 5 Enable Backdrop GPU Instancing")]
        public static void EnableBackdropInstancing()
        {
            string dir = "Assets/Game/Content/Hardware/Megapolis/Materials";
            foreach (string name in InstancedMegapolisMaterials)
            {
                string path = dir + "/" + name + ".mat";
                Material m = AssetDatabase.LoadAssetAtPath<Material>(path);
                if (m == null) throw new InvalidOperationException("Missing Megapolis backdrop material: " + path);
                if (!m.enableInstancing)
                {
                    m.enableInstancing = true;
                    EditorUtility.SetDirty(m);
                }
            }
            AssetDatabase.SaveAssets();
            Debug.Log("PHASE5_INSTANCING: enabled GPU instancing on " + InstancedMegapolisMaterials.Length + " Megapolis backdrop materials");
        }
    }
}
