using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace RocketGame.Editor
{
    /// <summary>Phase 5 offline-flight-planning helper: dumps live course colliders (boxes + mesh triangles)
    /// for each generated stage scene so offline input scripts can be designed and checked without changing
    /// any gameplay code or assets. Output goes to docs/real-hardware/phase5/course-colliders-&lt;stage&gt;.json.</summary>
    public static class Phase5CourseProbe
    {
        private static readonly string[] Ids = { "Stage01_DesertOutpost", "Stage02_ArcticHarbor", "Stage03_VolcanicCanyon", "Stage04_MegapolisAtoll" };
        private static readonly string[] Keys = { "desert", "arctic", "volcanic", "megapolis" };

        [MenuItem("Rocket Game/Phase 5 Dump Course Colliders")]
        public static void Dump()
        {
            Directory.CreateDirectory("docs/real-hardware/phase5");
            for (int i = 0; i < Ids.Length; i++)
            {
                string scenePath = "Assets/Game/Levels/" + Ids[i] + "/Scene_" + Ids[i] + ".unity";
                EditorSceneManager.OpenScene(scenePath, OpenSceneMode.Single);
                StageWorld world = UnityEngine.Object.FindFirstObjectByType<StageWorld>();
                if (world == null) throw new InvalidOperationException("No StageWorld in " + scenePath);
                var sb = new StringBuilder();
                sb.Append("{\n  \"stage\": ").Append(i).Append(",\n  \"scene\": \"").Append(scenePath).Append("\",\n");
                sb.Append("  \"targetPosition\": [").Append(F(world.Target != null ? world.Target.position.x : 0)).Append(", ")
                    .Append(F(world.Target != null ? world.Target.position.y : 0)).Append(", ")
                    .Append(F(world.Target != null ? world.Target.position.z : 0)).Append("],\n");
                var boxLines = new List<string>();
                var meshLines = new List<string>();
                foreach (Collider collider in world.GetComponentsInChildren<Collider>(true))
                {
                    if (collider == null || collider.isTrigger) continue;
                    string path = PathOf(collider.transform, world.transform);
                    string name = collider.gameObject.name;
                    bool underTarget = world.Target != null && collider.transform.IsChildOf(world.Target);
                    bool underDebris = world.Debris != null && collider.transform.IsChildOf(world.Debris);
                    if (collider is BoxCollider box)
                    {
                        Matrix4x4 m = box.transform.localToWorldMatrix;
                        Vector3 c = box.center;
                        Vector3 s = box.size;
                        var b = new StringBuilder();
                        b.Append("    {\"name\": \"").Append(Esc(name)).Append("\", \"path\": \"").Append(Esc(path))
                            .Append("\", \"layer\": ").Append(collider.gameObject.layer).Append(", \"underTarget\": ").Append(underTarget ? "true" : "false")
                            .Append(", \"underDebris\": ").Append(underDebris ? "true" : "false")
                            .Append(", \"localCenter\": [").Append(F(c.x)).Append(", ").Append(F(c.y)).Append(", ").Append(F(c.z)).Append("]")
                            .Append(", \"size\": [").Append(F(s.x)).Append(", ").Append(F(s.y)).Append(", ").Append(F(s.z)).Append("]")
                            .Append(", \"matrix\": [");
                        for (int r = 0; r < 4; r++)
                            for (int col = 0; col < 4; col++)
                                b.Append((r == 0 && col == 0 ? "" : ", ") + F(m[r, col]));
                        b.Append("]}");
                        boxLines.Add(b.ToString());
                    }
                    else if (collider is MeshCollider meshCollider && meshCollider.sharedMesh != null)
                    {
                        Mesh mesh = meshCollider.sharedMesh;
                        Vector3[] verts = mesh.vertices;
                        int[] tris = mesh.triangles;
                        Matrix4x4 m = meshCollider.transform.localToWorldMatrix;
                        var b = new StringBuilder();
                        b.Append("    {\"name\": \"").Append(Esc(name)).Append("\", \"path\": \"").Append(Esc(path))
                            .Append("\", \"layer\": ").Append(collider.gameObject.layer).Append(", \"underTarget\": ").Append(underTarget ? "true" : "false")
                            .Append(", \"underDebris\": ").Append(underDebris ? "true" : "false")
                            .Append(", \"vertices\": [");
                        for (int v = 0; v < verts.Length; v++)
                        {
                            Vector3 w = m.MultiplyPoint3x4(verts[v]);
                            if (v > 0) b.Append(", ");
                            b.Append("[").Append(F(w.x)).Append(",").Append(F(w.y)).Append(",").Append(F(w.z)).Append("]");
                        }
                        b.Append("], \"triangles\": [");
                        for (int t = 0; t < tris.Length; t++) b.Append(t == 0 ? "" : ",").Append(tris[t]);
                        b.Append("]}");
                        meshLines.Add(b.ToString());
                    }
                }
                sb.Append("  \"boxes\": [\n").Append(string.Join(",\n", boxLines)).Append("\n  ],\n");
                sb.Append("  \"meshes\": [\n").Append(string.Join(",\n", meshLines)).Append("\n  ]\n}\n");
                string outPath = "docs/real-hardware/phase5/course-colliders-" + Keys[i] + ".json";
                File.WriteAllText(outPath, sb.ToString());
                Debug.Log("PHASE5_COURSE_PROBE " + Keys[i] + " boxes=" + boxLines.Count + " meshes=" + meshLines.Count + " -> " + outPath);
            }
        }

        private static string PathOf(Transform t, Transform root)
        {
            var parts = new List<string>();
            while (t != null && t != root)
            {
                parts.Add(t.name);
                t = t.parent;
            }
            parts.Reverse();
            return string.Join("/", parts);
        }

        private static string Esc(string s) => s.Replace("\\", "\\\\").Replace("\"", "\\\"");

        private static string F(float v) => v.ToString("R", CultureInfo.InvariantCulture);
    }
}

