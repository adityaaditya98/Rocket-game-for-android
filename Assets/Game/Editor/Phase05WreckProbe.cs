using System.IO;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEngine;

namespace RocketGame.Editor
{
    public static class Phase05WreckProbe
    {
        public static void Run()
        {
            var sb = new StringBuilder();
            GameObject legacyPrefab = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Game/Levels/Stage01_DesertOutpost/Prefabs/Generated_Environment.prefab");
            var config = AssetDatabase.LoadAssetAtPath<StageDefinition>("Assets/Game/Levels/Stage01_DesertOutpost/Stage01_DesertOutpost_Config.asset");
            GameObject legacy = Object.Instantiate(legacyPrefab);
            GameObject overlay = Object.Instantiate(config.EnvironmentHardware);
            try
            {
                Transform wreck = FindDeep(legacy.transform, "Shipwreck 3 and mast");
                sb.AppendLine("=== LEGACY SHIPWRECK 3 COLLIDERS ===");
                foreach (Collider c in wreck.GetComponentsInChildren<Collider>(true))
                {
                    sb.AppendLine($"{c.GetType().Name} | {c.gameObject.name} | pos={c.transform.position:F2} rot={c.transform.eulerAngles:F1} boundsCenter={c.bounds.center:F2} boundsSize={c.bounds.size:F2}");
                    if (c is BoxCollider box)
                    {
                        Vector3 hx = c.transform.right * (box.size.x * .5f);
                        Vector3 hy = c.transform.up * (box.size.y * .5f);
                        Vector3 hz = c.transform.forward * (box.size.z * .5f);
                        Vector3 p = c.transform.TransformPoint(box.center);
                        sb.AppendLine($"  box size={box.size:F2} centerLocal={box.center:F2}");
                        sb.AppendLine($"  bottomCenter={p - hy:F2} topCenter={p + hy:F2}");
                        sb.AppendLine($"  corners min/max: X[{Min(p, hx, hy, hz).x:F2},{Max(p, hx, hy, hz).x:F2}] Y[{Min(p, hx, hy, hz).y:F2},{Max(p, hx, hy, hz).y:F2}] Z[{Min(p, hx, hy, hz).z:F2},{Max(p, hx, hy, hz).z:F2}]");
                    }
                }
                Transform hw = FindDeep(overlay.transform, "Wreck_3");
                sb.AppendLine("=== HARDWARE WRECK_3 ===");
                sb.AppendLine($"root localPos={hw.localPosition:F2} localRot={hw.localEulerAngles:F1} localScale={hw.localScale:F3}");
                MeshFilter[] filters = hw.GetComponentsInChildren<MeshFilter>(true);
                var lod0 = filters.FirstOrDefault(f => f.name.Contains("LOD0")) ?? filters.OrderByDescending(f => f.sharedMesh != null ? f.sharedMesh.vertexCount : 0).FirstOrDefault();
                sb.AppendLine($"meshFilter={lod0.name} verts={lod0.sharedMesh.vertexCount}");
                Vector3[] verts = lod0.sharedMesh.vertices;
                float[] edges = { 8f, 12f, 14.5f, 16f, 18f, 20f, 22f, 24f, 26f, 28f, 29.5f, 31f };
                for (int i = 0; i < edges.Length - 1; i++)
                {
                    float lo = edges[i], hi = edges[i + 1];
                    var pts = verts.Select(v => lod0.transform.TransformPoint(v)).Where(p => p.y >= lo && p.y < hi).ToArray();
                    if (pts.Length == 0) continue;
                    sb.AppendLine($"  Y[{lo:F1},{hi:F1}) n={pts.Length} X[{pts.Min(p => p.x):F2},{pts.Max(p => p.x):F2}] Z[{pts.Min(p => p.z):F2},{pts.Max(p => p.z):F2}]");
                }
                var allPts = verts.Select(v => lod0.transform.TransformPoint(v)).ToArray();
                sb.AppendLine($"  ALL X[{allPts.Min(p => p.x):F2},{allPts.Max(p => p.x):F2}] Y[{allPts.Min(p => p.y):F2},{allPts.Max(p => p.y):F2}] Z[{allPts.Min(p => p.z):F2},{allPts.Max(p => p.z):F2}]");
                // Project visible high geometry points (mast/sail region y>14) to compact clusters
                var high = allPts.Where(p => p.y > 14f && p.x > 4f).ToArray();
                if (high.Length > 0)
                {
                    var top = high.OrderByDescending(p => p.y).Take(40).ToArray();
                    sb.AppendLine($"  TOP40 Y range [{top.Min(p => p.y):F2},{top.Max(p => p.y):F2}] X[{top.Min(p => p.x):F2},{top.Max(p => p.x):F2}] Z[{top.Min(p => p.z):F2},{top.Max(p => p.z):F2}]");
                }
                // Print raw mesh bounds in mesh local space too
                Bounds mb = lod0.sharedMesh.bounds;
                sb.AppendLine($"  meshLocalBounds center={mb.center:F2} size={mb.size:F2}");
            }
            finally
            {
                Object.DestroyImmediate(legacy);
                Object.DestroyImmediate(overlay);
            }
            Directory.CreateDirectory("docs/real-hardware/phase0.5");
            File.WriteAllText("docs/real-hardware/phase0.5/wreck-align-probe.txt", sb.ToString());
        }

        private static Transform FindDeep(Transform root, string name)
        {
            if (root.name == name) return root;
            for (int i = 0; i < root.childCount; i++)
            {
                Transform hit = FindDeep(root.GetChild(i), name);
                if (hit != null) return hit;
            }
            return null;
        }

        private static Vector3 Min(Vector3 p, Vector3 hx, Vector3 hy, Vector3 hz)
        {
            Vector3 r = p;
            for (int i = 0; i < 8; i++)
            {
                Vector3 c = p + ((i & 1) == 0 ? hx : -hx) + ((i & 2) == 0 ? hy : -hy) + ((i & 4) == 0 ? hz : -hz);
                r = Vector3.Min(r, c);
            }
            return r;
        }

        private static Vector3 Max(Vector3 p, Vector3 hx, Vector3 hy, Vector3 hz)
        {
            Vector3 r = p;
            for (int i = 0; i < 8; i++)
            {
                Vector3 c = p + ((i & 1) == 0 ? hx : -hx) + ((i & 2) == 0 ? hy : -hy) + ((i & 4) == 0 ? hz : -hz);
                r = Vector3.Max(r, c);
            }
            return r;
        }
    }
}
