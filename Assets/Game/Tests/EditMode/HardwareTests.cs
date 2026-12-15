using System.Collections.Generic;
using System.Linq;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;

namespace RocketGame.Tests
{
    public sealed class HardwareTests
    {
        private const string Root = "Assets/Game/Content/Hardware/Desert/";
        private const string Prefabs = Root + "Prefabs/";
        private static readonly HashSet<string> AllowedMaterials = new HashSet<string>
        {
            "Hull_Ivory", "Hull_Orange", "Launcher_Sand", "Launcher_Olive", "Launcher_Dark", "Ship_Hull", "Ship_Deck",
            "Ship_Dark", "Ship_Red", "Wood_Wreck", "Wood_Dark", "Canvas", "Metal_Dark", "Metal_Steel", "Metal_Rust",
            "Core_Dark", "Core_Gold", "Glass_Teal", "Glass_Dark", "Rubber_Tire", "Concrete_Base", "Concrete_Dark",
            "Rock_Sandstone", "Rock_Light", "Rock_Dark", "Emit_Amber", "Emit_Engine", "Emit_White", "Emit_Gold", "Emit_Red"
        };

        private static GameObject Load(string rel) => AssetDatabase.LoadAssetAtPath<GameObject>(Prefabs + rel);

        private static Bounds BoundsOf(GameObject obj)
        {
            Renderer[] rs = obj.GetComponentsInChildren<Renderer>(true);
            Assert.That(rs.Length, Is.GreaterThan(0), obj.name + " has no renderers");
            Bounds b = rs[0].bounds;
            foreach (Renderer r in rs) b.Encapsulate(r.bounds);
            return b;
        }

        private static Renderer Lod0Renderer(GameObject obj)
        {
            LODGroup group = obj.GetComponentInChildren<LODGroup>(true);
            Assert.That(group, Is.Not.Null, obj.name + " missing LODGroup");
            LOD[] lods = group.GetLODs();
            Assert.That(lods.Length, Is.GreaterThanOrEqualTo(2), obj.name + " should have authored LODs");
            Assert.That(lods[0].renderers.Length, Is.GreaterThan(0));
            return lods[0].renderers[0];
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

        private static Bounds ColliderBounds(Transform root)
        {
            Collider[] colliders = root.GetComponentsInChildren<Collider>(true);
            Assert.That(colliders.Length, Is.GreaterThan(0), root.name + " has no legacy collider");
            Bounds b = colliders[0].bounds;
            for (int i = 1; i < colliders.Length; i++) b.Encapsulate(colliders[i].bounds);
            return b;
        }

        private static Bounds RendererBounds(Transform root)
        {
            Renderer[] rs = root.GetComponentsInChildren<Renderer>(true);
            Assert.That(rs.Length, Is.GreaterThan(0), root.name + " has no overlay renderers");
            Bounds b = rs[0].bounds;
            for (int i = 1; i < rs.Length; i++) b.Encapsulate(rs[i].bounds);
            return b;
        }

        [TestCase(0)]
        [TestCase(1)]
        [TestCase(2)]
        [TestCase(3)]
        public void DuneRunnerHardwarePrefabKeepsNozzleContractAndBudget(int tier)
        {
            GameObject prefab = Load("Vehicles/DuneRunner_Tier" + tier + ".prefab");
            Assert.That(prefab, Is.Not.Null);
            GameObject inst = Object.Instantiate(prefab);
            try
            {
                Transform anchor = inst.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name == "Nozzle anchor");
                Assert.That(anchor, Is.Not.Null, "Nozzle anchor missing");
                Assert.That((anchor.localPosition - new Vector3(0f, .02f, -2.97f)).sqrMagnitude, Is.LessThan(.0001f));
                Assert.That(Quaternion.Angle(anchor.localRotation, Quaternion.Euler(0f, 180f, 0f)), Is.LessThan(.5f));
                Bounds b = BoundsOf(inst);
                Assert.That(b.size.z, Is.GreaterThan(5.5f), "Rocket must be oriented along +Z");
                Assert.That(b.size.y, Is.LessThan(3.0f));
                Assert.That(b.size.x, Is.GreaterThan(3.8f));
                Renderer[] rs = inst.GetComponentsInChildren<Renderer>(true);
                Assert.That(rs.Length, Is.EqualTo(3), "Hardware rocket should have LOD0/LOD1/LOD2 renderers");
                Renderer lod0 = Lod0Renderer(inst);
                Assert.That(lod0.sharedMaterials.Length, Is.LessThanOrEqualTo(8));
                Assert.That(lod0.sharedMaterials.All(m => m != null && AllowedMaterials.Contains(m.name)), Is.True);
                Assert.That(inst.GetComponentsInChildren<Collider>(true), Is.Empty);
                foreach (MeshFilter mf in inst.GetComponentsInChildren<MeshFilter>(true))
                    Assert.That(mf.sharedMesh.name.Contains("UV Box"), Is.False);
            }
            finally { Object.DestroyImmediate(inst); }
        }

        [TestCase(0)]
        [TestCase(1)]
        [TestCase(2)]
        [TestCase(3)]
        public void DesertLauncherHardwarePrefabIsUprightAndBudgeted(int tier)
        {
            GameObject prefab = Load("Vehicles/DesertLauncher_Tier" + tier + ".prefab");
            Assert.That(prefab, Is.Not.Null);
            GameObject inst = Object.Instantiate(prefab);
            try
            {
                Bounds b = BoundsOf(inst);
                Assert.That(b.size.z, Is.GreaterThan(7f), "Truck length must run along Z");
                Assert.That(b.size.y, Is.InRange(3.0f, 5.5f));
                Assert.That(b.min.y, Is.EqualTo(-2.05f).Within(.20f), "Wheel bottoms must sit on the launch apron");
                Assert.That(b.max.y, Is.LessThan(3.2f));
                Renderer[] rs = inst.GetComponentsInChildren<Renderer>(true);
                Assert.That(rs.Length, Is.EqualTo(3), "Hardware launcher should have 3 LOD renderers");
                Renderer lod0 = Lod0Renderer(inst);
                Assert.That(lod0.sharedMaterials.Length, Is.LessThanOrEqualTo(11));
                Assert.That(lod0.sharedMaterials.All(m => m != null && AllowedMaterials.Contains(m.name)), Is.True);
                Assert.That(inst.GetComponentsInChildren<Collider>(true), Is.Empty);
            }
            finally { Object.DestroyImmediate(inst); }
        }

        [Test]
        public void CommandShipFitsExistingHitboxEnvelopeAndKeepsBeacon()
        {
            GameObject prefab = Load("Targets/CoastalCommandShip.prefab");
            Assert.That(prefab, Is.Not.Null);
            GameObject inst = Object.Instantiate(prefab);
            try
            {
                Bounds b = BoundsOf(inst);
                Assert.That(b.extents.x, Is.LessThanOrEqualTo(17.5f));
                Assert.That(b.extents.z, Is.LessThanOrEqualTo(29.0f));
                Assert.That(b.max.y, Is.LessThanOrEqualTo(14.6f), "Beacon mast should reach the hitbox top");
                Assert.That(b.max.y, Is.GreaterThan(12f), "Beacon mast must remain visible");
                Assert.That(b.size.y, Is.GreaterThan(30f));
                Renderer lod0 = Lod0Renderer(inst);
                Assert.That(lod0.sharedMaterials.Any(m => m != null && m.name == "Emit_Gold"), Is.True, "Gold command beacon material missing");
                Assert.That(lod0.sharedMaterials.Length, Is.LessThanOrEqualTo(8));
                Assert.That(inst.GetComponentsInChildren<Collider>(true), Is.Empty);
            }
            finally { Object.DestroyImmediate(inst); }
        }

        [Test]
        public void DesertStageConfigWiresHardwareCatalogAndOverlay()
        {
            var config = AssetDatabase.LoadAssetAtPath<StageDefinition>("Assets/Game/Levels/Stage01_DesertOutpost/Stage01_DesertOutpost_Config.asset");
            Assert.That(config, Is.Not.Null);
            Assert.That(config.RocketModels, Has.Length.EqualTo(4));
            Assert.That(config.RocketModels.All(x => x != null), Is.True);
            Assert.That(config.LauncherModels, Has.Length.EqualTo(4));
            Assert.That(config.LauncherModels.All(x => x != null), Is.True);
            Assert.That(config.EnvironmentHardware, Is.Not.Null);
            var presenter = config.EnvironmentHardware.GetComponent<DesertHardwarePresenter>();
            Assert.That(presenter, Is.Not.Null);
            Assert.That(presenter.targetPrefab, Is.Not.Null);
            Assert.That(presenter.debrisPrefab, Is.Not.Null);
            Assert.That(presenter.hardwareCore, Is.Not.Null);
            Assert.That(config.EnvironmentHardware.GetComponentsInChildren<Transform>(true).Length, Is.GreaterThan(30));
            Assert.That(config.EnvironmentHardware.GetComponentsInChildren<Collider>(true), Is.Empty, "Hardware overlay must not add gameplay colliders");
        }

        [Test]
        public void AllHardwarePrefabsAreAuthoredMeshesWithMappedMaterialsAndNoColliders()
        {
            string[] guids = AssetDatabase.FindAssets("t:Prefab", new[] { Root + "Prefabs" });
            Assert.That(guids.Length, Is.GreaterThanOrEqualTo(25));
            foreach (string guid in guids)
            {
                string path = AssetDatabase.GUIDToAssetPath(guid);
                if (path.EndsWith("DesertHardwareOverlay.prefab")) continue;
                GameObject prefab = AssetDatabase.LoadAssetAtPath<GameObject>(path);
                Assert.That(prefab, Is.Not.Null, path);
                Renderer[] renderers = prefab.GetComponentsInChildren<Renderer>(true);
                Assert.That(renderers.Length, Is.GreaterThan(0), path + " has no renderers");
                foreach (Renderer r in renderers)
                    Assert.That(r.sharedMaterials.All(m => m != null && AllowedMaterials.Contains(m.name)), Is.True, path + " has unmapped material");
                foreach (MeshFilter mf in prefab.GetComponentsInChildren<MeshFilter>(true))
                    Assert.That(mf.sharedMesh.name.StartsWith("Generated_") || mf.sharedMesh.name.Contains("UV Box"), Is.False, path + " still uses legacy generated mesh");
                Assert.That(prefab.GetComponentsInChildren<Collider>(true), Is.Empty, path + " must be visual-only");
                LODGroup lodGroup = prefab.GetComponentInChildren<LODGroup>(true);
                Assert.That(lodGroup, Is.Not.Null, path + " missing LODGroup");
                Assert.That(lodGroup.GetLODs().Length, Is.InRange(2, 3), path + " unexpected LOD count");
            }
        }

        private static float DistanceToMeshSurface(Vector3 point, Vector3[] vertices, int[] triangles)
        {
            float best = float.MaxValue;
            for (int i = 0; i < triangles.Length; i += 3)
            {
                Vector3 cp = ClosestPointOnTriangle(point, vertices[triangles[i]], vertices[triangles[i + 1]], vertices[triangles[i + 2]]);
                float d = (point - cp).sqrMagnitude;
                if (d < best) best = d;
            }
            return Mathf.Sqrt(best);
        }

        private static Vector3 ClosestPointOnTriangle(Vector3 p, Vector3 a, Vector3 b, Vector3 c)
        {
            Vector3 ab = b - a, ac = c - a, ap = p - a;
            float d1 = Vector3.Dot(ab, ap), d2 = Vector3.Dot(ac, ap);
            if (d1 <= 0f && d2 <= 0f) return a;
            Vector3 bp = p - b;
            float d3 = Vector3.Dot(ab, bp), d4 = Vector3.Dot(ac, bp);
            if (d3 >= 0f && d4 <= d3) return b;
            float vc = d1 * d4 - d3 * d2;
            if (vc <= 0f && d1 >= 0f && d3 <= 0f)
            {
                float v = d1 / (d1 - d3);
                return a + ab * v;
            }
            Vector3 cp = p - c;
            float d5 = Vector3.Dot(ab, cp), d6 = Vector3.Dot(ac, cp);
            if (d6 >= 0f && d5 <= d6) return c;
            float vb = d5 * d2 - d1 * d6;
            if (vb <= 0f && d2 >= 0f && d6 <= 0f)
            {
                float w = d2 / (d2 - d6);
                return a + ac * w;
            }
            float va = d3 * d6 - d5 * d4;
            if (va <= 0f && (d4 - d3) >= 0f && (d5 - d6) >= 0f)
            {
                float w = (d4 - d3) / ((d4 - d3) + (d5 - d6));
                return b + (c - b) * w;
            }
            float denom = 1f / (va + vb + vc);
            float v2 = vb * denom;
            float w2 = vc * denom;
            return a + ab * v2 + ac * w2;
        }

        [Test]
        public void WreckThreeMastAndSailCoverLegacyColliderCrossSections()
        {
            GameObject legacyPrefab = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Game/Levels/Stage01_DesertOutpost/Prefabs/Generated_Environment.prefab");
            var config = AssetDatabase.LoadAssetAtPath<StageDefinition>("Assets/Game/Levels/Stage01_DesertOutpost/Stage01_DesertOutpost_Config.asset");
            GameObject legacy = Object.Instantiate(legacyPrefab);
            GameObject overlay = Object.Instantiate(config.EnvironmentHardware);
            try
            {
                Transform wreck = FindDeep(legacy.transform, "Shipwreck 3 and mast");
                Assert.That(wreck, Is.Not.Null);
                Collider mast = wreck.GetComponentsInChildren<Collider>(true).First(c => c.gameObject.name == "Tall mast");
                Collider sail = wreck.GetComponentsInChildren<Collider>(true).First(c => c.gameObject.name == "Ragged sail");
                Transform hw = FindDeep(overlay.transform, "Wreck_3");
                Assert.That(hw, Is.Not.Null);
                MeshFilter lod0 = hw.GetComponentsInChildren<MeshFilter>(true).First(f => f.name.Contains("LOD0"));
                Vector3[] meshVerts = lod0.sharedMesh.vertices;
                int[] tris = lod0.sharedMesh.triangles;
                Vector3[] worldVerts = meshVerts.Select(v => lod0.transform.TransformPoint(v)).ToArray();

                // Mast collider centerline cross-sections (especially upper mast near world Y=30 m) must lie on visible geometry.
                float[] ts = { -0.45f, -0.30f, -0.15f, 0f, 0.15f, 0.30f, 0.40f, 0.47f };
                foreach (float t in ts)
                {
                    Vector3 p = mast.transform.TransformPoint(new Vector3(0f, t, 0f));
                    float d = DistanceToMeshSurface(p, worldVerts, tris);
                    Assert.That(d, Is.LessThan(.95f), $"Tall mast collider centerline at localY {t:F2} (world {p.x:F1},{p.y:F1},{p.z:F1}) has no visible mast within 0.95 m (closest {d:F2} m)");
                }
                Vector3 p0 = mast.transform.TransformPoint(new Vector3(0f, -0.5f, 0f));
                Vector3 p1 = mast.transform.TransformPoint(new Vector3(0f, 0.5f, 0f));
                float frac = (30f - p0.y) / (p1.y - p0.y);
                Vector3 at30 = Vector3.Lerp(p0, p1, frac);
                float d30 = DistanceToMeshSurface(at30, worldVerts, tris);
                Assert.That(d30, Is.LessThan(.95f), $"Visible mast at world Y=30 m is {d30:F2} m from the collider centerline");

                // Sail collider mid-plane grid: visible sail cloth should cover the collider envelope (torn gaps allowed).
                float[] us = { -0.38f, -0.19f, 0f, 0.19f, 0.38f };
                float[] vs = { -0.38f, -0.19f, 0f, 0.19f, 0.38f };
                int total = 0, near = 0;
                float worst = 0f, worstTop = 0f;
                foreach (float u in us)
                foreach (float v in vs)
                {
                    Vector3 p = sail.transform.TransformPoint(new Vector3(u, v, 0f));
                    float d = DistanceToMeshSurface(p, worldVerts, tris);
                    total++;
                    if (d <= 1.5f) near++;
                    worst = Mathf.Max(worst, d);
                    if (v > 0.3f) worstTop = Mathf.Max(worstTop, d);
                }
                Assert.That(near / (float)total, Is.GreaterThanOrEqualTo(.85f), $"Visible sail covers only {near}/{total} sampled collider sections (worst {worst:F2} m)");
                Assert.That(worstTop, Is.LessThan(1.8f), $"Sail collider top sits up to {worstTop:F2} m from visible sail cloth");
            }
            finally
            {
                Object.DestroyImmediate(legacy);
                Object.DestroyImmediate(overlay);
            }
        }

        [Test]
        public void DesertUiVfxAndAudioArtifactsAreWiredIntoTheGame()
        {
            string[] icons =
            {
                "UI/upgrade_missile", "UI/upgrade_fuel", "UI/upgrade_profit",
                "UI/shop_skin_glacier", "UI/shop_exhaust_cyan", "UI/shop_launcher_olive"
            };
            foreach (string icon in icons)
            {
                Sprite sprite = Resources.Load<Sprite>(icon);
                Assert.That(sprite, Is.Not.Null, icon + " sprite missing");
                Assert.That(sprite.texture.width, Is.GreaterThanOrEqualTo(256));
            }
            string[] textures =
            {
                "Vfx/DesertExhaust", "Vfx/DesertLaunchDust", "Vfx/ExplosionFire", "Vfx/ExplosionSmoke",
                "Vfx/WaterSplash", "Vfx/ShockwaveRing", "Vfx/Spark"
            };
            foreach (string texture in textures)
                Assert.That(Resources.Load<Texture2D>(texture), Is.Not.Null, texture + " texture missing");

            var config = AssetDatabase.LoadAssetAtPath<StageDefinition>("Assets/Game/Levels/Stage01_DesertOutpost/Stage01_DesertOutpost_Config.asset");
            Assert.That(config, Is.Not.Null);
            Assert.That(config.EngineLoop, Is.Not.Null);
            Assert.That(config.LaunchServo, Is.Not.Null);
            Assert.That(config.ImpactClip, Is.Not.Null);
            Assert.That(config.AmbientLoop, Is.Not.Null);
            Assert.That(config.EngineLoop.name, Does.Contain("engine_rocket"));
            Assert.That(config.LaunchServo.name, Does.Contain("launch_servo"));
            Assert.That(config.ImpactClip.name, Does.Contain("impact_explosion"));
            Assert.That(config.AmbientLoop.name, Does.Contain("ambience_desert_outpost"));

            var catalog = AssetDatabase.LoadAssetAtPath<StageCatalog>("Assets/Game/GeneratedCore/StageCatalog.asset");
            Assert.That(catalog, Is.Not.Null);
            Assert.That(catalog.Stages[0].Thumbnail, Is.Not.Null, "Desert map thumbnail sprite missing");
            Assert.That(catalog.Stages[0].Thumbnail.texture.width, Is.GreaterThanOrEqualTo(512));
            // The regenerated hardware thumbnail is not the legacy pixel-gradient placeholder.
            Assert.That(AssetDatabase.GetAssetPath(catalog.Stages[0].Thumbnail.texture), Does.Contain("Stage01_DesertOutpost"));
        }

        [Test]
        public void OverlayObstacleBoundsMatchLegacyCollidersAndContainLaunchSiteColliders()
        {
            GameObject legacyPrefab = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Game/Levels/Stage01_DesertOutpost/Prefabs/Generated_Environment.prefab");
            var config = AssetDatabase.LoadAssetAtPath<StageDefinition>("Assets/Game/Levels/Stage01_DesertOutpost/Stage01_DesertOutpost_Config.asset");
            Assert.That(legacyPrefab, Is.Not.Null);
            Assert.That(config.EnvironmentHardware, Is.Not.Null);
            GameObject legacy = Object.Instantiate(legacyPrefab);
            GameObject overlay = Object.Instantiate(config.EnvironmentHardware);
            try
            {
                var fitted = new (string legacyName, string overlayName)[]
                {
                    ("Sea stack 1", "Rock_SeaStack_A_1"), ("Sea stack 2", "Rock_SeaStack_B_2"),
                    ("Sea stack 3", "Rock_SeaStack_C_3"), ("Sea stack 4", "Rock_SeaStack_A_4"),
                    ("Sea stack 5", "Rock_SeaStack_B_5"),
                    ("Sandstone arch 1", "SandstoneArch_1"), ("Sandstone arch 2", "SandstoneArch_2"),
                    ("Rock needle", "RockNeedle"),
                    ("Shipwreck 1", "Wreck_1"), ("Shipwreck 2", "Wreck_2"), ("Shipwreck 3 and mast", "Wreck_3"),
                    ("Rock tooth 1", "Rock_Tooth_A_1"), ("Rock tooth 2", "Rock_Tooth_B_2"), ("Rock tooth 3", "Rock_Tooth_C_3"),
                };
                foreach (var pair in fitted)
                {
                    Transform src = FindDeep(legacy.transform, pair.legacyName);
                    Transform dst = FindDeep(overlay.transform, pair.overlayName);
                    Assert.That(src, Is.Not.Null, "Legacy obstacle missing: " + pair.legacyName);
                    Assert.That(dst, Is.Not.Null, "Overlay replacement missing: " + pair.overlayName);
                    Bounds cb = ColliderBounds(src);
                    Bounds rb = RendererBounds(dst);
                    Assert.That(rb.center.x, Is.EqualTo(cb.center.x).Within(.25f), pair.overlayName + " center X");
                    Assert.That(rb.center.y, Is.EqualTo(cb.center.y).Within(.25f), pair.overlayName + " center Y");
                    Assert.That(rb.center.z, Is.EqualTo(cb.center.z).Within(.25f), pair.overlayName + " center Z");
                    Assert.That(rb.size.x, Is.EqualTo(cb.size.x).Within(.25f), pair.overlayName + " size X");
                    Assert.That(rb.size.y, Is.EqualTo(cb.size.y).Within(.25f), pair.overlayName + " size Y");
                    Assert.That(rb.size.z, Is.EqualTo(cb.size.z).Within(.25f), pair.overlayName + " size Z");
                }

                void ContainsCollider(string legacyPath, string overlayName, float minYSlack = 0f)
                {
                    Transform src = FindDeep(legacy.transform, legacyPath);
                    Transform dst = FindDeep(overlay.transform, overlayName);
                    Assert.That(src, Is.Not.Null, legacyPath);
                    Assert.That(dst, Is.Not.Null, overlayName);
                    Bounds cb = ColliderBounds(src);
                    Bounds rb = RendererBounds(dst);
                    Assert.That(rb.min.x, Is.LessThanOrEqualTo(cb.min.x + .25f), overlayName + " minX doesn't cover collider");
                    Assert.That(rb.max.x, Is.GreaterThanOrEqualTo(cb.max.x - .25f), overlayName + " maxX doesn't cover collider");
                    Assert.That(rb.min.z, Is.LessThanOrEqualTo(cb.min.z + .25f), overlayName + " minZ doesn't cover collider");
                    Assert.That(rb.max.z, Is.GreaterThanOrEqualTo(cb.max.z - .25f), overlayName + " maxZ doesn't cover collider");
                    Assert.That(rb.min.y, Is.LessThanOrEqualTo(cb.min.y + minYSlack + .25f), overlayName + " minY doesn't cover collider");
                    Assert.That(rb.max.y, Is.GreaterThanOrEqualTo(cb.max.y - .25f), overlayName + " maxY doesn't cover collider");
                }

                // Main building is seated on the apron (legacy box starts 1.1 m below apron top), so allow ground slack.
                ContainsCollider("Launch operations", "LaunchOperations", 1.2f);
                ContainsCollider("Radar pedestal", "RadarArray", 0.8f);

                Collider[] cabins = legacy.GetComponentsInChildren<Collider>(true).Where(c => c.gameObject.name == "Lookout cabin").ToArray();
                Assert.That(cabins.Length, Is.EqualTo(4), "Expected 4 legacy lookout cabin colliders");
                for (int i = 0; i < cabins.Length; i++)
                {
                    Bounds cb = cabins[i].bounds;
                    Transform tower = FindDeep(overlay.transform, "LookoutTower_" + (i + 1));
                    Assert.That(tower, Is.Not.Null, "LookoutTower_" + (i + 1));
                    Bounds rb = RendererBounds(tower);
                    Assert.That(rb.min.x, Is.LessThanOrEqualTo(cb.min.x + .25f), tower.name + " minX");
                    Assert.That(rb.max.x, Is.GreaterThanOrEqualTo(cb.max.x - .25f), tower.name + " maxX");
                    Assert.That(rb.min.z, Is.LessThanOrEqualTo(cb.min.z + .25f), tower.name + " minZ");
                    Assert.That(rb.max.z, Is.GreaterThanOrEqualTo(cb.max.z - .25f), tower.name + " maxZ");
                    Assert.That(rb.min.y, Is.LessThanOrEqualTo(cb.min.y + .25f), tower.name + " minY");
                    Assert.That(rb.max.y, Is.GreaterThanOrEqualTo(cb.max.y - .25f), tower.name + " maxY");
                }
            }
            finally
            {
                Object.DestroyImmediate(legacy);
                Object.DestroyImmediate(overlay);
            }
        }
    }
}
