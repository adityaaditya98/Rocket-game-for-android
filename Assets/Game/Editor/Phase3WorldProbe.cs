using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEngine;

namespace RocketGame.Editor
{
    /// <summary>Dumps the untouched legacy generated-environment hierarchy, renderer and collider bounds for the
    /// three Phase 3 stages so the overlay builder fits authored hardware deterministically from colliders.</summary>
    public static class Phase3WorldProbe
    {
        private static readonly Dictionary<string, string> Stages = new Dictionary<string, string>
        {
            ["arctic"] = "Assets/Game/Levels/Stage02_ArcticHarbor/Prefabs/Generated_Environment.prefab",
            ["volcanic"] = "Assets/Game/Levels/Stage03_VolcanicCanyon/Prefabs/Generated_Environment.prefab",
            ["megapolis"] = "Assets/Game/Levels/Stage04_MegapolisAtoll/Prefabs/Generated_Environment.prefab",
        };

        public static void Run()
        {
            Directory.CreateDirectory("docs/real-hardware/phase3");
            foreach (var pair in Stages)
            {
                GameObject asset = AssetDatabase.LoadAssetAtPath<GameObject>(pair.Value);
                if (asset == null) { File.WriteAllText($"docs/real-hardware/phase3/legacy-probe-{pair.Key}.txt", "MISSING " + pair.Value); continue; }
                GameObject root = Object.Instantiate(asset);
                var sb = new StringBuilder();
                StageWorld world = root.GetComponent<StageWorld>();
                sb.AppendLine($"STAGE {pair.Key} root={pair.Value} children={root.transform.childCount} world={(world != null)}");
                foreach (Transform child in root.transform)
                    Dump(sb, child, 0);
                DumpColliders(sb, root.transform);
                foreach (Transform child in root.GetComponentsInChildren<Transform>(true))
                {
                    var hazard = child.GetComponent<CourseHazard>();
                    if (hazard != null)
                    {
                        sb.AppendLine($"HAZARD {child.name} pos={child.position:F2} From={hazard.From:F2} To={hazard.To:F2} Body={(hazard.Body != null ? hazard.Body.name : "null")} Warning={(hazard.Warning != null ? hazard.Warning.name : "null")}");
                    }
                }
                Object.DestroyImmediate(root);
                File.WriteAllText($"docs/real-hardware/phase3/legacy-probe-{pair.Key}.txt", sb.ToString());
            }
            Debug.Log("Phase3WorldProbe complete");
        }

        private static void Dump(StringBuilder sb, Transform t, int depth)
        {
            Renderer[] rs = t.GetComponentsInChildren<Renderer>(true);
            Bounds? b = null;
            if (rs.Length > 0)
            {
                Bounds bb = rs[0].bounds;
                foreach (Renderer r in rs) bb.Encapsulate(r.bounds);
                b = bb;
            }
            Collider[] cs = t.GetComponentsInChildren<Collider>(true);
            Bounds? cb = null;
            if (cs.Length > 0)
            {
                Bounds bb = cs[0].bounds;
                foreach (Collider c in cs) bb.Encapsulate(c.bounds);
                cb = bb;
            }
            if (depth <= 1 || cb.HasValue || t.GetComponent<CourseHazard>() != null)
                sb.AppendLine($"{new string(' ', depth * 2)}NODE {t.name} pos={t.position:F2} local={t.localPosition:F2} rot={t.eulerAngles:F1} children={t.childCount} renderers={rs.Length} colliders={cs.Length}" +
                    (b.HasValue ? $" rBounds c={b.Value.center:F2} s={b.Value.size:F2}" : "") + (cb.HasValue ? $" cBounds c={cb.Value.center:F2} s={cb.Value.size:F2} min={cb.Value.min:F2} max={cb.Value.max:F2}" : ""));
            if (depth < 1 || (t.GetComponent<CourseHazard>() != null))
                foreach (Transform child in t) Dump(sb, child, depth + 1);
        }

        private static void DumpColliders(StringBuilder sb, Transform root)
        {
            sb.AppendLine("=== COLLIDERS ===");
            foreach (Collider c in root.GetComponentsInChildren<Collider>(true).OrderBy(c => c.transform.position.z).ThenBy(c => c.name))
            {
                Bounds b = c.bounds;
                Transform chain = c.transform;
                string path = c.name;
                int guard = 0;
                while (chain.parent != null && chain.parent != root && guard++ < 3) { chain = chain.parent; path = chain.name + "/" + path; }
                string extra = "";
                if (c is BoxCollider box) extra = $" size={box.size:F2} center={box.center:F2}";
                if (c is MeshCollider mesh) extra = $" mesh={(mesh.sharedMesh != null ? mesh.sharedMesh.name : "null")}";
                sb.AppendLine($"{path} | {c.GetType().Name}{extra} | pos={c.transform.position:F2} rot={c.transform.eulerAngles:F1} | c={b.center:F2} s={b.size:F2} min={b.min:F2} max={b.max:F2}");
            }
        }
    }
}
