using System.IO;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEngine;

namespace RocketGame.Editor
{
    public static class Phase05AlignmentProbe
    {
        public static void Run()
        {
            var sb = new StringBuilder();
            string envPath = "Assets/Game/Levels/Stage01_DesertOutpost/Prefabs/Generated_Environment.prefab";
            GameObject envAsset = AssetDatabase.LoadAssetAtPath<GameObject>(envPath);
            GameObject env = Object.Instantiate(envAsset);
            sb.AppendLine("=== LEGACY COLLIDERS ===");
            foreach (Collider c in env.GetComponentsInChildren<Collider>(true).OrderBy(c => c.transform.position.z).ThenBy(c => c.name))
            {
                Transform root = c.transform;
                string chain = c.name;
                for (int i = 0; i < 3 && root.parent != null && root.parent != env.transform; i++)
                {
                    root = root.parent; chain = root.name + "/" + chain;
                }
                Bounds b = c.bounds;
                sb.AppendLine($"{chain} | {c.GetType().Name} | center={b.center:F1} size={b.size:F1}");
            }
            sb.AppendLine("=== OVERLAY CHILDREN ===");
            string ovPath = "Assets/Game/Content/Hardware/Desert/Prefabs/Environment/DesertHardwareOverlay.prefab";
            GameObject ovAsset = AssetDatabase.LoadAssetAtPath<GameObject>(ovPath);
            GameObject ov = Object.Instantiate(ovAsset);
            foreach (Transform t in ov.transform)
            {
                Renderer[] rs = t.GetComponentsInChildren<Renderer>(true);
                if (rs.Length == 0) { sb.AppendLine(t.name + " | no renderers"); continue; }
                Bounds b = rs[0].bounds; foreach (Renderer r in rs) b.Encapsulate(r.bounds);
                sb.AppendLine($"{t.name} | center={b.center:F1} size={b.size:F1} | localPos={t.localPosition:F1} localScale={t.localScale:F2}");
            }
            Object.DestroyImmediate(env);
            Object.DestroyImmediate(ov);
            Directory.CreateDirectory("docs/real-hardware/phase0.5");
            File.WriteAllText("docs/real-hardware/phase0.5/alignment-probe.txt", sb.ToString());
        }
    }
}
