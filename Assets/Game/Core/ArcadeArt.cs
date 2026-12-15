using System;
using System.Collections.Generic;
using UnityEngine;

namespace RocketGame
{
    public sealed class ArcadeArt : IDisposable
    {
        private readonly Dictionary<Color, Material> materials = new Dictionary<Color, Material>();
        private readonly Dictionary<string, Material> surfaces = new Dictionary<string, Material>();
        private readonly Dictionary<string, Mesh> boxMeshes = new Dictionary<string, Mesh>();
        private readonly List<Mesh> meshes = new List<Mesh>();
        private readonly Shader shader;
        public static readonly Color Ivory = new Color(0.93f, 0.88f, 0.72f);
        public static readonly Color Teal = new Color(0.04f, 0.25f, 0.26f);
        public static readonly Color Amber = new Color(1f, 0.55f, 0.05f);

        public ArcadeArt(Shader shader) => this.shader = shader != null ? shader : Shader.Find("Universal Render Pipeline/Lit");

        public GameObject Group(string name, Transform parent, Vector3 position = default)
        {
            var result = new GameObject(name);
            if (parent != null) result.transform.SetParent(parent, false);
            result.transform.localPosition = position;
            return result;
        }

        // ------------------------------------------------------------------ boxes

        public GameObject Box(string name, Transform parent, Vector3 pos, Vector3 scale, Color color, bool collision = false)
            => MakeBox(name, parent, pos, scale, MaterialFor(color), collision);

        public GameObject Box(string name, Transform parent, Vector3 pos, Vector3 scale, SurfaceId surface, bool collision = false, Color? tint = null)
            => MakeBox(name, parent, pos, scale, SurfaceFor(surface, tint), collision);

        public GameObject EmissiveBox(string name, Transform parent, Vector3 pos, Vector3 scale, Color color, float strength = 1f, bool collision = false)
            => MakeBox(name, parent, pos, scale, EmissiveFor(color, strength), collision);

        private GameObject MakeBox(string name, Transform parent, Vector3 pos, Vector3 scale, Material material, bool collision)
        {
            GameObject box = Group(name, parent, pos);
            box.transform.localScale = scale;
            Mesh mesh = BoxMesh(scale);
            box.AddComponent<MeshFilter>().sharedMesh = mesh;
            box.AddComponent<MeshRenderer>().sharedMaterial = material;
            if (collision) box.AddComponent<BoxCollider>();
            return box;
        }

        private Mesh BoxMesh(Vector3 size)
        {
            string key = size.x.ToString("0.00") + "x" + size.y.ToString("0.00") + "x" + size.z.ToString("0.00");
            if (boxMeshes.TryGetValue(key, out Mesh cached)) return cached;
            float hx = 0.5f, hy = 0.5f, hz = 0.5f;
            float sx = Mathf.Max(0.01f, size.x), sy = Mathf.Max(0.01f, size.y), sz = Mathf.Max(0.01f, size.z);
            var vertices = new List<Vector3>(24);
            var normals = new List<Vector3>(24);
            var uvs = new List<Vector2>(24);
            var triangles = new List<int>(36);

            void Quad(Vector3 a, Vector3 b, Vector3 c, Vector3 d, Vector3 normal, Vector2 ua, Vector2 ub, Vector2 uc, Vector2 ud)
            {
                int o = vertices.Count;
                vertices.Add(a); vertices.Add(b); vertices.Add(c); vertices.Add(d);
                for (int i = 0; i < 4; i++) normals.Add(normal);
                uvs.Add(ua); uvs.Add(ub); uvs.Add(uc); uvs.Add(ud);
                triangles.Add(o); triangles.Add(o + 1); triangles.Add(o + 2);
                triangles.Add(o); triangles.Add(o + 2); triangles.Add(o + 3);
            }

            // +X / -X (u spans Z, v spans Y)
            Quad(new Vector3(hx, -hy, -hz), new Vector3(hx, hy, -hz), new Vector3(hx, hy, hz), new Vector3(hx, -hy, hz), Vector3.right,
                new Vector2(0, 0), new Vector2(0, sy), new Vector2(sz, sy), new Vector2(sz, 0));
            Quad(new Vector3(-hx, -hy, hz), new Vector3(-hx, hy, hz), new Vector3(-hx, hy, -hz), new Vector3(-hx, -hy, -hz), Vector3.left,
                new Vector2(0, 0), new Vector2(0, sy), new Vector2(sz, sy), new Vector2(sz, 0));
            // +Y / -Y (u spans X, v spans Z)
            Quad(new Vector3(-hx, hy, -hz), new Vector3(-hx, hy, hz), new Vector3(hx, hy, hz), new Vector3(hx, hy, -hz), Vector3.up,
                new Vector2(0, 0), new Vector2(0, sz), new Vector2(sx, sz), new Vector2(sx, 0));
            Quad(new Vector3(-hx, -hy, -hz), new Vector3(hx, -hy, -hz), new Vector3(hx, -hy, hz), new Vector3(-hx, -hy, hz), Vector3.down,
                new Vector2(0, 0), new Vector2(sx, 0), new Vector2(sx, sz), new Vector2(0, sz));
            // +Z / -Z (u spans X, v spans Y)
            Quad(new Vector3(hx, -hy, hz), new Vector3(hx, hy, hz), new Vector3(-hx, hy, hz), new Vector3(-hx, -hy, hz), Vector3.forward,
                new Vector2(0, 0), new Vector2(0, sy), new Vector2(sx, sy), new Vector2(sx, 0));
            Quad(new Vector3(-hx, -hy, -hz), new Vector3(-hx, hy, -hz), new Vector3(hx, hy, -hz), new Vector3(hx, -hy, -hz), Vector3.back,
                new Vector2(0, 0), new Vector2(0, sy), new Vector2(sx, sy), new Vector2(sx, 0));

            var mesh = new Mesh { name = "UV Box " + key, vertices = vertices.ToArray(), normals = normals.ToArray(), uv = uvs.ToArray(), triangles = triangles.ToArray() };
            mesh.RecalculateTangents();
            mesh.RecalculateBounds();
            boxMeshes[key] = mesh;
            meshes.Add(mesh);
            return mesh;
        }

        // ------------------------------------------------------------------ ringed / custom meshes

        public GameObject Ringed(string name, Transform parent, Vector3 pos, Vector2[] rings, int sides, Color color, int variation = 0)
            => RingedCore(name, parent, pos, rings, sides, MaterialFor(color), variation);

        public GameObject Ringed(string name, Transform parent, Vector3 pos, Vector2[] rings, int sides, SurfaceId surface, int variation = 0, Color? tint = null)
            => RingedCore(name, parent, pos, rings, sides, SurfaceFor(surface, tint), variation);

        private GameObject RingedCore(string name, Transform parent, Vector3 pos, Vector2[] rings, int sides, Material material, int variation)
        {
            var vertices = new List<Vector3>();
            var uvs = new List<Vector2>();
            var indices = new List<int>();
            var random = new System.Random(variation);
            var points = new Vector3[rings.Length, sides];
            for (int ring = 0; ring < rings.Length; ring++)
            for (int i = 0; i < sides; i++)
            {
                float angle = 2 * Mathf.PI * i / sides;
                float radius = rings[ring].y * (variation == 0 ? 1f : (0.82f + (float)random.NextDouble() * 0.28f));
                points[ring, i] = new Vector3(Mathf.Cos(angle) * radius, rings[ring].x, Mathf.Sin(angle) * radius);
            }

            // Profile length in metres gives a stable v coordinate for cylindrical texture mapping.
            var profileV = new float[rings.Length];
            for (int ring = 1; ring < rings.Length; ring++)
            {
                float dy = rings[ring].x - rings[ring - 1].x;
                float dr = rings[ring].y - rings[ring - 1].y;
                profileV[ring] = profileV[ring - 1] + Mathf.Sqrt(dy * dy + dr * dr);
            }
            float CapOffset = 37.5f;

            for (int ring = 0; ring < rings.Length - 1; ring++)
            for (int i = 0; i < sides; i++)
            {
                int next = (i + 1) % sides;
                float circumferenceA = 2 * Mathf.PI * Mathf.Max(0.05f, rings[ring].y);
                float circumferenceB = 2 * Mathf.PI * Mathf.Max(0.05f, rings[ring + 1].y);
                Vector2 aUv = new Vector2((float)i / sides * circumferenceA, profileV[ring]);
                Vector2 bUv = new Vector2((float)i / sides * circumferenceB, profileV[ring + 1]);
                Vector2 cUv = new Vector2((float)(i + 1) / sides * circumferenceB, profileV[ring + 1]);
                Vector2 dUv = new Vector2((float)(i + 1) / sides * circumferenceA, profileV[ring]);
                Face(points[ring, i], points[ring + 1, i], points[ring + 1, next], aUv, bUv, cUv);
                Face(points[ring, i], points[ring + 1, next], points[ring, next], aUv, cUv, dUv);
            }
            for (int i = 1; i < sides - 1; i++)
            {
                Face(points[0, 0], points[0, i], points[0, i + 1], CapUv(points[0, 0]), CapUv(points[0, i]), CapUv(points[0, i + 1]));
                int top = rings.Length - 1;
                Face(points[top, 0], points[top, i + 1], points[top, i], CapUv(points[top, 0]), CapUv(points[top, i + 1]), CapUv(points[top, i]));
            }
            return MeshObjectInternal(name, parent, pos, vertices.ToArray(), indices.ToArray(), uvs.ToArray(), material);

            Vector2 CapUv(Vector3 p) => new Vector2(p.x + CapOffset, p.z + CapOffset);

            void Face(Vector3 a, Vector3 b, Vector3 c, Vector2 ua, Vector2 ub, Vector2 uc)
            {
                int offset = vertices.Count;
                vertices.Add(a); vertices.Add(b); vertices.Add(c);
                uvs.Add(ua); uvs.Add(ub); uvs.Add(uc);
                indices.Add(offset); indices.Add(offset + 1); indices.Add(offset + 2);
            }
        }

        public GameObject MeshObject(string name, Transform parent, Vector3 position, Vector3[] vertices, int[] triangles, Color color)
            => MeshObjectInternal(name, parent, position, vertices, triangles, null, MaterialFor(color));

        public GameObject MeshObject(string name, Transform parent, Vector3 position, Vector3[] vertices, int[] triangles, SurfaceId surface, Color? tint = null)
            => MeshObjectInternal(name, parent, position, vertices, triangles, null, SurfaceFor(surface, tint));

        private GameObject MeshObjectInternal(string name, Transform parent, Vector3 position, Vector3[] vertices, int[] triangles, Vector2[] uvs, Material material)
        {
            GameObject result = Group(name, parent, position);
            var mesh = new Mesh { name = name, vertices = vertices, triangles = triangles };
            mesh.RecalculateNormals();
            if (uvs == null || uvs.Length != vertices.Length)
            {
                // Dominant-axis planar projection in metres for custom meshes (fins, dishes, arches, guides).
                Vector3[] normals = mesh.normals;
                uvs = new Vector2[vertices.Length];
                for (int i = 0; i < vertices.Length; i++)
                {
                    Vector3 n = normals[i];
                    float ax = Mathf.Abs(n.x), ay = Mathf.Abs(n.y), az = Mathf.Abs(n.z);
                    Vector3 p = vertices[i];
                    if (ax >= ay && ax >= az) uvs[i] = new Vector2(p.z, p.y);
                    else if (ay >= ax && ay >= az) uvs[i] = new Vector2(p.x, p.z);
                    else uvs[i] = new Vector2(p.x, p.y);
                }
            }
            mesh.uv = uvs;
            mesh.RecalculateTangents();
            mesh.RecalculateBounds();
            meshes.Add(mesh);
            result.AddComponent<MeshFilter>().sharedMesh = mesh;
            result.AddComponent<MeshRenderer>().sharedMaterial = material;
            return result;
        }

        // ------------------------------------------------------------------ materials

        public Material MaterialFor(Color color)
        {
            if (materials.TryGetValue(color, out Material found)) return found;
            var material = new Material(shader) { name = ColorUtility.ToHtmlStringRGB(color), color = color };
            if (material.HasProperty("_Smoothness")) material.SetFloat("_Smoothness", 0.18f);
            materials.Add(color, material);
            return material;
        }

        public Material SurfaceFor(SurfaceId surface, Color? tint = null)
        {
            if (surface == SurfaceId.None) return MaterialFor(tint ?? Color.white);
            string key = (int)surface + "|" + (tint.HasValue ? ColorUtility.ToHtmlStringRGB(tint.Value) : "default");
            if (surfaces.TryGetValue(key, out Material found)) return found;
            Material material = SurfaceLibrary.CreateMaterial(shader, surface, tint);
            surfaces.Add(key, material);
            return material;
        }

        public Material EmissiveFor(Color color, float strength = 1f)
        {
            // Two brightness buckets (soft lamp / bright beacon) keep material counts low while preserving
            // the relative hierarchy: lamps stay gentle, beacons, seams and hazard telegraphs read brighter.
            bool bright = strength >= 1.45f;
            string bucket = bright ? "bright" : "soft";
            string key = "emissive|" + ColorUtility.ToHtmlStringRGB(color) + "|" + bucket;
            if (surfaces.TryGetValue(key, out Material found)) return found;
            var material = new Material(shader)
            {
                name = "Glow_" + ColorUtility.ToHtmlStringRGB(color) + "_" + bucket,
                color = Color.Lerp(color, Color.black, 0.38f)
            };
            if (material.HasProperty("_Smoothness")) material.SetFloat("_Smoothness", 0.3f);
            if (material.HasProperty("_EmissionColor"))
            {
                // Linearise the colour and normalise its peak to ~0.86-1.12: saturated emissives (orange hazards, gold
                // lamps, cyan tech) stay saturated and can still cross the bloom threshold without desaturating to white.
                Color linear = color.linear;
                float peak = Mathf.Max(linear.r, Mathf.Max(linear.g, linear.b));
                float target = bright ? 1.12f : 0.86f;
                Color emission = linear / Mathf.Max(peak, 0.001f) * target;
                emission.a = 1f;
                material.SetColor("_EmissionColor", emission);
                material.globalIlluminationFlags = MaterialGlobalIlluminationFlags.RealtimeEmissive;
                material.EnableKeyword("_EMISSION");
            }
            surfaces.Add(key, material);
            return material;
        }

        // ------------------------------------------------------------------ rockets

        public Transform Rocket(Transform root, int tier, bool skin, int stageId) => stageId switch
        {
            1 => FrostPike(root, tier, skin),
            2 => CinderHauler(root, tier, skin),
            3 => SkylineDart(root, tier, skin),
            _ => DuneRunner(root, tier, skin)
        };

        private Transform DuneRunner(Transform root, int tier, bool skin)
        {
            Color orange = new Color32(192, 76, 39, 255);
            Color dark = new Color32(54, 60, 57, 255);
            Color body = BodyPaint(skin, new Color32(244, 235, 221, 255));
            float width = .86f + tier * .06f;
            const int sides = 8;
            const float tail = -2.42f;
            Axial(root, "Ivory fuselage", SurfaceId.Painted, body, sides,
                new Vector2(-1.83f, width * .84f), new Vector2(-1.31f, width),
                new Vector2(1.08f, width), new Vector2(1.47f, width * .89f));
            Axial(root, "Burnt orange nose", SurfaceId.Painted, orange, sides,
                new Vector2(1.47f, width * .89f), new Vector2(2.19f, width * .53f),
                new Vector2(2.68f, width * .13f));
            Axial(root, "Tail collar", SurfaceId.Painted, orange, sides,
                new Vector2(-1.84f, width * .85f), new Vector2(-1.30f, width * 1.015f),
                new Vector2(-1.12f, width * 1.015f));
            Axial(root, "Engine bell", SurfaceId.Gunmetal, dark, sides,
                new Vector2(tail, width * .68f), new Vector2(-2.12f, width * .70f),
                new Vector2(-1.82f, width * .57f));

            float span = tier >= 2 ? 2.19f : 1.98f;
            for (int i = 0; i < 4; i++)
            {
                Transform radial = Group("Dune Runner fin mount", root).transform;
                radial.localRotation = Quaternion.Euler(0, 0, 45 + i * 90);
                Vector3 leading = new Vector3(width * .73f, 0, .38f);
                Vector3 tip = new Vector3(span, 0, -1.80f);
                Vector3 trailing = new Vector3(width * .71f, 0, -2.02f);
                Vector3 stripeStart = Vector3.Lerp(leading, tip, .68f);
                Vector3 stripeEnd = Vector3.Lerp(trailing, tip, .68f);
                MeshObject("Burnt orange delta fin", radial, Vector3.zero,
                    new[] { leading, stripeStart, stripeEnd, trailing },
                    new[] { 0, 1, 2, 0, 2, 3, 2, 1, 0, 3, 2, 0 }, SurfaceId.Painted, orange);
                MeshObject("Dark fin tip", radial, Vector3.zero, new[] { stripeStart, tip, stripeEnd },
                    new[] { 0, 1, 2, 2, 1, 0 }, SurfaceId.Painted, dark);
            }

            if (tier == 1)
            {
                foreach (int side in new[] { -1, 1 })
                    Axial(root, "Twin booster", SurfaceId.Painted, dark, 6,
                        new Vector2(-1.98f, .29f), new Vector2(.33f, .29f), new Vector2(.86f, .06f)).transform.localPosition = new Vector3(side * (width + .13f), 0, 0);
            }
            if (tier == 3)
                Axial(root, "Reinforced collar", SurfaceId.Gunmetal, dark, sides,
                    new Vector2(.54f, width * 1.023f), new Vector2(.78f, width * 1.023f));

            Box("Teal skimmer canopy", root, new Vector3(0, width * .94f, .67f), new Vector3(width * .76f, .29f, 1.09f),
                SurfaceId.Glass, tint: new Color32(31, 111, 120, 255)).transform.localRotation = Quaternion.Euler(-8, 0, 0);
            Box("Belly heat shield", root, new Vector3(0, -width * .88f, -.11f), new Vector3(width * 1.32f, .24f, 2.3f),
                SurfaceId.Gunmetal, tint: dark);
            foreach (int side in new[] { -1, 1 })
                EmissiveBox("Amber navigation light", root, new Vector3(side * width * .95f, .06f, -.24f),
                    new Vector3(.17f, .16f, .36f), new Color32(255, 209, 102, 255), 1.7f);
            return NozzleAnchor(root, tail);
        }

        private Transform NozzleAnchor(Transform root, float tail)
        {
            Transform anchor = Group("Nozzle anchor", root, Vector3.forward * tail).transform;
            anchor.localRotation = Quaternion.Euler(0, 180, 0);
            return anchor;
        }

        private Transform FrostPike(Transform root, int tier, bool skin)
        {
            Color navy = new Color32(26, 47, 82, 255);
            Color frost = new Color32(108, 225, 242, 255);
            Color hull = BodyPaint(skin, new Color32(232, 235, 223, 255));
            float width = .65f + tier * .045f;
            const float tail = -2.40f;
            Axial(root, "Frost Pike hull", SurfaceId.Painted, hull, 8, new(-2.04f, width * .81f), new(-1.55f, width),
                new(1.35f, width), new(2.55f, width * .78f), new(3.75f, width * .09f));
            Axial(root, "Navy motor shroud", SurfaceId.Painted, navy, 8, new(-2.29f, width * .69f), new(-1.58f, width * 1.018f),
                new(-1.24f, width * 1.019f));
            Axial(root, "Cyan nozzle ring", SurfaceId.Painted, frost, 8, new(tail, width * .72f), new(-2.27f, width * .74f));
            Axial(root, "Navy identification band", SurfaceId.Painted, navy, 8, new(1.13f, width * 1.017f), new(1.42f, width * 1.01f));
            TailFins(root, "Swept ice fin", SurfaceId.Painted, navy, 4, 45f,
                new(width * .81f, .03f), new(1.53f + tier * .07f, -1.82f), new(1.27f, -2.02f), new(width * .72f, -1.79f));
            TierHardware(root, tier, width, navy, frost);
            Box("Frost canopy", root, new Vector3(0, width * .96f, .66f), new Vector3(.48f, .21f, .86f),
                SurfaceId.Glass, tint: frost);
            Axial(root, "Pitot probe", SurfaceId.Painted, frost, 6, new(3.68f, .065f), new(4.34f, .031f));
            foreach (int side in new[] { -1, 1 })
                Box("Cryo skid", root, new Vector3(side * width * .66f, -width * .77f, -.11f),
                    new Vector3(.12f, .15f, 2.52f), SurfaceId.Painted, tint: frost);
            TailFins(root, "Cyan fin leading edge", SurfaceId.Painted, frost, 4, 45f,
                new(width * .84f, .03f), new(1.53f + tier * .07f, -1.82f),
                new(1.42f + tier * .07f, -1.79f), new(width * .84f, -.12f));
            return NozzleAnchor(root, tail);
        }

        private Transform CinderHauler(Transform root, int tier, bool skin)
        {
            Color charcoal = new Color32(65, 55, 59, 255);
            Color copper = new Color32(190, 112, 73, 255);
            float width = 1.10f + tier * .055f;
            const float tail = -2.45f;
            Axial(root, "Cinder Hauler hull", SurfaceId.Painted, BodyPaint(skin, charcoal), 6, new(-1.97f, width * .81f),
                new(-1.47f, width), new(1.25f, width), new(2.05f, width * .80f), new(2.29f, width * .58f));
            Color hot = new Color32(255, 179, 71, 255);
            Axial(root, "Copper heat shield nose", SurfaceId.BrushedSteel, copper, 6, new(1.48f, width * .96f),
                new(2.19f, width * .72f), new(2.46f, width * .41f));
            EmissiveBox("Amber vision slit", root, new Vector3(0, width * .80f, 1.87f), new Vector3(.83f, .19f, .35f), hot, 1.8f);
            for (int rib = 0; rib < 3; rib++)
            {
                float z = -.89f + rib * .59f;
                Axial(root, "Copper cooling rib", SurfaceId.BrushedSteel, copper, 6, new(z, width * 1.02f), new(z + .19f, width * 1.07f));
                AxialGlow(root, "Glowing rib seam", hot, 1.7f, 6, new(z + .18f, width * 1.072f), new(z + .226f, width * 1.055f));
            }
            Axial(root, "Copper exhaust collar", SurfaceId.BrushedSteel, copper, 6, new(tail, width * .68f), new(-2.17f, width * .72f),
                new(-1.93f, width * .81f));
            TailFins(root, "Hauler brake vane", SurfaceId.Painted, charcoal, 3, 25f,
                new(width * .75f, -.42f), new(1.78f + tier * .09f, -.99f), new(1.86f + tier * .09f, -1.81f), new(width * .69f, -1.94f));
            TierHardware(root, tier, width, charcoal, copper, true);
            return NozzleAnchor(root, tail);
        }

        private Transform SkylineDart(Transform root, int tier, bool skin)
        {
            Color graphite = new Color32(45, 53, 75, 255);
            Color teal = new Color32(40, 193, 182, 255);
            Color neon = new Color32(56, 240, 208, 255);
            float width = .61f + tier * .04f;
            const float tail = -2.79f;
            Axial(root, "Skyline Dart hull", SurfaceId.Painted, BodyPaint(skin, graphite), 6,
                new(-2.46f, width * .72f), new(-1.48f, width), new(1.80f, width),
                new(2.87f, width * .64f), new(4.15f, width * .055f));
            Axial(root, "Teal intake shoulders", SurfaceId.Painted, teal, 6, new(.79f, width * 1.022f), new(1.04f, width * 1.022f));
            Axial(root, "Teal shroud", SurfaceId.Painted, teal, 6, new(tail, width * .59f), new(-2.57f, width * .65f), new(-2.42f, width * .73f));
            TailFins(root, "Teal forward blade", SurfaceId.Painted, teal, 4, 45f,
                new(width * .78f, .81f), new(1.62f + tier * .065f, -.76f), new(1.39f, -.87f), new(width * .72f, -.12f));
            TailFins(root, "Graphite aft blade", SurfaceId.Painted, graphite, 4, 45f,
                new(width * .75f, -.48f), new(2.10f + tier * .06f, -2.06f), new(1.77f, -2.30f), new(width * .64f, -1.95f));
            AxialGlow(root, "Ionic nozzle ring", neon, 1.5f, 6, new(tail, width * .62f), new(-2.69f, width * .65f));
            Box("Low blue canopy", root, new Vector3(0, width * .89f, 1.03f), new Vector3(.48f, .18f, 1.04f),
                SurfaceId.Glass, tint: new Color32(85, 168, 202, 255));
            foreach (int side in new[] { -1, 1 })
            {
                EmissiveBox("Cyan pinstripe", root, new Vector3(side * width * .86f, width * .37f, -.12f),
                    new Vector3(.065f, .075f, 3.14f), neon, 1.5f);
                EmissiveBox("Twin tail marker", root, new Vector3(side * width * .67f, width * .50f, -2.54f),
                    new Vector3(.14f, .12f, .44f), neon, 1.5f);
            }
            TierHardware(root, tier, width, graphite, teal);
            return NozzleAnchor(root, tail);
        }

        private static Color BodyPaint(bool skin, Color standard) => skin ? new Color(.70f, .84f, .87f) : standard;

        private GameObject Axial(Transform root, string name, SurfaceId surface, Color tint, int facets, params Vector2[] rings)
        {
            GameObject result = Ringed(name, root, Vector3.zero, rings, facets, surface, 0, tint);
            result.transform.localRotation = Quaternion.Euler(90, 0, 0);
            return result;
        }

        private GameObject AxialGlow(Transform root, string name, Color color, float strength, int facets, params Vector2[] rings)
        {
            GameObject result = RingedCore(name, root, Vector3.zero, rings, facets, EmissiveFor(color, strength), 0);
            result.transform.localRotation = Quaternion.Euler(90, 0, 0);
            return result;
        }

        private void TailFins(Transform root, string name, SurfaceId surface, Color paint, int count, float roll,
            Vector2 leading, Vector2 tip, Vector2 corner, Vector2 trailing)
        {
            for (int i = 0; i < count; i++)
            {
                GameObject fin = MeshObject(name, root, Vector3.zero,
                    new[] { Point(leading), Point(tip), Point(corner), Point(trailing) },
                    new[] { 0, 1, 2, 0, 2, 3, 2, 1, 0, 3, 2, 0 }, surface, paint);
                fin.transform.localRotation = Quaternion.Euler(0, 0, roll + i * 360f / count);
            }

            static Vector3 Point(Vector2 point) => new Vector3(point.x, 0, point.y);
        }

        private void TierHardware(Transform root, int tier, float width, Color dark, Color trim, bool metalTrim = false)
        {
            if (tier == 1)
            {
                foreach (int side in new[] { -1, 1 })
                {
                    // The twin boosters are always named "Twin booster" at tier 1 (tests + tier identity rely on it).
                    var booster = Ringed("Twin booster", root, Vector3.right * (side * (width + .15f)),
                        new[] { new Vector2(-2.10f, .28f), new Vector2(.23f, .28f), new Vector2(.85f, .04f) }, 6, SurfaceId.Painted, 0, dark);
                    booster.transform.localRotation = Quaternion.Euler(90, 0, 0);
                }
            }
            if (tier == 3)
                Axial(root, "Reinforced collar", metalTrim ? SurfaceId.BrushedSteel : SurfaceId.Painted, trim, 6,
                    new Vector2(-1.66f, width * 1.045f), new Vector2(-1.37f, width * 1.045f));
        }

        // ------------------------------------------------------------------ launchers

        public void Launcher(Transform root, int tier, bool arctic, bool skin) => Launcher(root, tier, arctic ? 1 : 0, skin);

        public void Launcher(Transform root, int tier, int stageId, bool skin)
        {
            bool arctic = stageId == 1;
            Color trim = stageId switch
            {
                1 => new Color32(108, 225, 242, 255),
                2 => new Color32(190, 112, 73, 255),
                3 => new Color32(56, 240, 208, 255),
                _ => new Color32(229, 178, 101, 255)
            };
            Color standard = stageId switch
            {
                1 => new Color32(61, 91, 130, 255),
                2 => new Color32(65, 55, 59, 255),
                3 => new Color32(45, 53, 75, 255),
                _ => Teal
            };
            Color paint = skin ? new Color(0.35f, 0.48f, 0.25f) : standard;
            foreach (int side in new[] { -1, 1 })
                Box("Stage launcher livery", root, new Vector3(side * (tier == 2 ? 2.23f : 1.51f), -.7f, -.45f),
                    new Vector3(.2f, .23f, 2.7f), SurfaceId.Painted, tint: trim);
            if (arctic || tier == 3)
            {
                GameObject hull = Ringed("Submarine hull", root, new Vector3(0, arctic ? -2.40f : -4.20f, 0),
                    new[] { new Vector2(-8, 0.6f), new Vector2(-5, 2.5f), new Vector2(5, 2.5f), new Vector2(9, 0.3f) }, 12,
                    SurfaceId.Painted, 0, paint);
                hull.transform.localRotation = Quaternion.Euler(90, 0, 0);
                if (arctic)
                {
                    foreach (int side in new[] { -1, 1 })
                        Box("Open launch cradle", root, new Vector3(side * 1.45f, -1.04f, 0),
                            new Vector3(.65f, .65f, 4.2f), SurfaceId.Painted, tint: paint);
                }
                else
                    foreach (int side in new[] { -1, 1 })
                        Box("Open silo guide", root, new Vector3(side * 1.8f, -1.32f, 0),
                            new Vector3(.38f, .42f, 5.2f), SurfaceId.Painted, tint: trim);
            }
            else if (tier == 2)
            {
                foreach (int x in new[] { -1, 1 })
                foreach (int z in new[] { -1, 1 })
                    Box("Gantry leg", root, new Vector3(x * 2.1f, -1.8f, z * 2.3f), new Vector3(0.36f, 4.1f, 0.36f),
                        SurfaceId.Painted, tint: paint);
                Box("Lower gantry deck", root, Vector3.down * 2.35f, new Vector3(4.8f, .42f, 5.1f), SurfaceId.Painted, tint: trim);
                foreach (int side in new[] { -1, 1 })
                    Box("Open gantry rail", root, new Vector3(side * 1.77f, -.75f, -.12f),
                        new Vector3(.31f, .27f, 4.4f), SurfaceId.Painted, tint: trim).transform.localRotation = Quaternion.Euler(-18, 0, 0);
            }
            else
            {
                float length = tier == 1 ? 7.5f : 5.8f;
                Box("Launcher chassis", root, new Vector3(0, -0.8f, 0), new Vector3(3.0f, 0.64f, length), SurfaceId.Painted, tint: paint);
                Box("Cabin", root, new Vector3(0, -.41f, -length * .35f), new Vector3(2.9f, .92f, 1.8f), SurfaceId.Painted, tint: paint);
                Box("Cabin glass", root, new Vector3(0, -.04f, -length * .35f - .88f),
                    new Vector3(2.46f, .30f, .12f), SurfaceId.Glass, tint: new Color(.19f, .37f, .40f));
                for (int side = -1; side <= 1; side += 2)
                for (int axle = 0; axle < 2 + tier; axle++)
                {
                    float z = Mathf.Lerp(-length * 0.36f, length * 0.36f, axle / (1f + tier));
                    GameObject wheel = Ringed("Wheel", root, new Vector3(side * 1.55f, -1.4f, z),
                        new[] { new Vector2(-0.28f, 0.65f), new Vector2(0.28f, 0.65f) }, 10, new Color(0.13f, 0.16f, 0.16f));
                    wheel.transform.localRotation = Quaternion.Euler(0, 0, 90);
                }
                GameObject rail = Box("Launch rail", root, new Vector3(0, -.79f, .8f), new Vector3(1.6f, .27f, 4f),
                    SurfaceId.Painted, tint: paint);
                rail.transform.localRotation = Quaternion.Euler(-16, 0, 0);
            }
        }

        public void Dispose()
        {
            foreach (Material material in materials.Values)
                if (material != null) UnityEngine.Object.Destroy(material);
            foreach (Material material in surfaces.Values)
                if (material != null) UnityEngine.Object.Destroy(material);
            foreach (Mesh mesh in meshes)
                if (mesh != null) UnityEngine.Object.Destroy(mesh);
            materials.Clear();
            surfaces.Clear();
            boxMeshes.Clear();
            meshes.Clear();
        }
    }
}
