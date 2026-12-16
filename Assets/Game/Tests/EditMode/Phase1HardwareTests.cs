using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;

namespace RocketGame.Tests
{
    /// <summary>Phase 1 contracts for Arctic Harbor, Volcanic Canyon and Megapolis Atoll rockets/launchers:
    /// authored LOD meshes, budgets, nozzle anchor, cosmetic tint slots, launcher seating and stage wiring.</summary>
    public sealed class Phase1HardwareTests
    {
        private static readonly Dictionary<string, HashSet<string>> AllowedByStage = new Dictionary<string, HashSet<string>>
        {
            ["Arctic"] = new HashSet<string>
            {
                "Hull_Ivory", "Hull_Orange", "Hull_Cyan", "Metal_Dark", "Glass_Ice", "Ice_Frost", "Emit_Cyan",
                "Launcher_Sand", "Launcher_Olive", "Launcher_Dark", "Glass_Dark", "Launcher_Ice", "Launcher_Emit"
            },
            ["Volcanic"] = new HashSet<string>
            {
                "Hull_Ivory", "Hull_Orange", "Metal_Copper", "Metal_Dark", "Glass_Dark", "Soot_Charred", "Emit_Ember",
                "Launcher_Sand", "Launcher_Olive", "Launcher_Dark", "Soot_Ash", "Launcher_Emit"
            },
            ["Megapolis"] = new HashSet<string>
            {
                "Hull_Ivory", "Hull_Orange", "Metal_Dark", "Metal_Steel", "Metal_Race", "Glass_Blue", "Emit_Ion",
                "Launcher_Sand", "Launcher_Olive", "Launcher_Dark", "Concrete_Base", "Launcher_Emit"
            },
        };

        private static string PrefabPath(string stage, string model) =>
            $"Assets/Game/Content/Hardware/{stage}/Prefabs/Vehicles/{model}.prefab";

        private static Bounds BoundsOf(GameObject obj)
        {
            Renderer[] rs = obj.GetComponentsInChildren<Renderer>(true);
            Assert.That(rs.Length, Is.GreaterThan(0), obj.name + " has no renderers");
            Bounds b = rs[0].bounds;
            foreach (Renderer r in rs) b.Encapsulate(r.bounds);
            return b;
        }

        private static int TrianglesOf(Renderer r)
        {
            MeshFilter mf = r.GetComponent<MeshFilter>();
            Mesh m = mf != null ? mf.sharedMesh : null;
            if (m == null) return 0;
            int tris = 0;
            for (int s = 0; s < m.subMeshCount; s++) tris += (int)(m.GetIndexCount(s) / 3);
            return tris;
        }

        private static LOD[] LodsOf(GameObject inst)
        {
            LODGroup group = inst.GetComponentInChildren<LODGroup>(true);
            Assert.That(group, Is.Not.Null, inst.name + " missing LODGroup");
            LOD[] lods = group.GetLODs();
            Assert.That(lods.Length, Is.EqualTo(3), inst.name + " must have 3 authored LOD levels");
            foreach (LOD lod in lods) Assert.That(lod.renderers.Length, Is.GreaterThan(0), inst.name + " LOD has no renderers");
            return lods;
        }

        private static int[] LodTriangles(LOD[] lods) => lods.Select(l => l.renderers.Sum(TrianglesOf)).ToArray();
        private static int[] LodSlots(LOD[] lods) => lods.Select(l => l.renderers.Sum(r => r.sharedMaterials.Length)).ToArray();

        private static void AssertAuthoredMeshes(GameObject inst, string stage)
        {
            foreach (MeshFilter mf in inst.GetComponentsInChildren<MeshFilter>(true))
            {
                Assert.That(mf.sharedMesh, Is.Not.Null, inst.name + " has a missing mesh");
                string meshPath = AssetDatabase.GetAssetPath(mf.sharedMesh);
                Assert.That(meshPath, Does.StartWith($"Assets/Game/Content/Hardware/{stage}/Models/"), inst.name + " mesh is not an authored stage FBX: " + meshPath);
                Assert.That(mf.sharedMesh.name.Contains("UV Box"), Is.False, inst.name + " uses a legacy UV Box mesh");
                Assert.That(mf.sharedMesh.name.StartsWith("Generated_"), Is.False, inst.name + " uses a legacy generated mesh");
                Assert.That(mf.sharedMesh.name, Is.Not.EqualTo("Cube").And.Not.EqualTo("Sphere").And.Not.EqualTo("Capsule"), inst.name + " uses a built-in primitive");
            }
        }

        private static void AssertMaterials(GameObject inst, LOD[] lods, string stage, int maxSlots, params string[] requiredNames)
        {
            int[] slots = LodSlots(lods);
            for (int i = 0; i < slots.Length; i++)
                Assert.That(slots[i], Is.LessThanOrEqualTo(maxSlots), $"{inst.name} LOD{i} uses {slots[i]} material slots > {maxSlots}");
            Renderer lod0 = lods[0].renderers[0];
            Material[] mats = lod0.sharedMaterials;
            Assert.That(mats.Length, Is.LessThanOrEqualTo(maxSlots), inst.name + " LOD0 material slots");
            foreach (Material m in mats)
            {
                Assert.That(m, Is.Not.Null, inst.name + " has a null material slot");
                Assert.That(AllowedByStage[stage].Contains(m.name), Is.True, $"{inst.name} has unmapped material {m.name}");
            }
            foreach (string required in requiredNames)
                Assert.That(mats.Any(m => m != null && m.name == required), Is.True, $"{inst.name} missing required cosmetic material slot {required}");
        }

        private static void AssertCosmeticTintContract(GameObject inst, string[] names, Color[] tints)
        {
            MethodInfo mi = typeof(GameBootstrap).GetMethod("TintHardware", BindingFlags.NonPublic | BindingFlags.Static);
            Assert.That(mi, Is.Not.Null, "GameBootstrap.TintHardware missing");
            for (int k = 0; k < names.Length; k++) mi.Invoke(null, new object[] { inst, names[k], tints[k] });
            var counts = new int[names.Length];
            MaterialPropertyBlock block = new MaterialPropertyBlock();
            foreach (Renderer renderer in inst.GetComponentsInChildren<Renderer>(true))
            {
                Material[] materials = renderer.sharedMaterials;
                for (int i = 0; i < materials.Length; i++)
                {
                    renderer.GetPropertyBlock(block, i);
                    Color c = block.GetColor("_BaseColor");
                    int match = -1;
                    for (int k = 0; k < names.Length; k++)
                        if (materials[i] != null && materials[i].name == names[k]) match = k;
                    if (match >= 0)
                    {
                        counts[match]++;
                        Color t = tints[match];
                        float diff = Mathf.Abs(c.r - t.r) + Mathf.Abs(c.g - t.g) + Mathf.Abs(c.b - t.b);
                        Assert.That(diff, Is.LessThan(.01f), $"{inst.name} slot {materials[i].name} was not tinted at material index {i}");
                    }
                    else
                    {
                        Assert.That(c.r + c.g + c.b + c.a, Is.LessThan(.01f), $"{inst.name} non-cosmetic material slot {materials[i]?.name} was unexpectedly tinted");
                    }
                }
            }
            for (int k = 0; k < names.Length; k++)
                Assert.That(counts[k], Is.GreaterThan(0), $"{inst.name} has no {names[k]} slot for independent cosmetic tint");
        }

        [TestCase("Arctic", 0, "FrostPike_Tier0", 5.10f, 3.00f, 2.25f)]
        [TestCase("Arctic", 1, "FrostPike_Tier1", 5.10f, 3.00f, 2.25f)]
        [TestCase("Arctic", 2, "FrostPike_Tier2", 5.10f, 3.00f, 2.25f)]
        [TestCase("Arctic", 3, "FrostPike_Tier3", 5.10f, 3.00f, 2.25f)]
        [TestCase("Volcanic", 0, "CinderHauler_Tier0", 5.35f, 3.50f, 2.80f)]
        [TestCase("Volcanic", 1, "CinderHauler_Tier1", 5.35f, 3.50f, 2.80f)]
        [TestCase("Volcanic", 2, "CinderHauler_Tier2", 5.35f, 3.50f, 2.80f)]
        [TestCase("Volcanic", 3, "CinderHauler_Tier3", 5.35f, 3.50f, 2.80f)]
        [TestCase("Megapolis", 0, "SkylineDart_Tier0", 6.10f, 3.60f, 2.20f)]
        [TestCase("Megapolis", 1, "SkylineDart_Tier1", 6.10f, 3.60f, 2.20f)]
        [TestCase("Megapolis", 2, "SkylineDart_Tier2", 6.10f, 3.60f, 2.20f)]
        [TestCase("Megapolis", 3, "SkylineDart_Tier3", 6.10f, 3.60f, 2.20f)]
        public void RocketHardwareKeepsNozzleContractBudgetsAndTint(string stage, int tier, string model, float length, float width, float height)
        {
            GameObject prefab = AssetDatabase.LoadAssetAtPath<GameObject>(PrefabPath(stage, model));
            Assert.That(prefab, Is.Not.Null, PrefabPath(stage, model));
            GameObject inst = Object.Instantiate(prefab);
            try
            {
                // Nozzle anchor contract: exactly one anchor at (0, 0.02, -2.97), Euler(0,180,0), forward -Z.
                Transform[] anchors = inst.GetComponentsInChildren<Transform>(true).Where(t => t.name == "Nozzle anchor").ToArray();
                Assert.That(anchors.Length, Is.EqualTo(1), model + " must expose exactly one Nozzle anchor (LOD0)");
                Transform anchor = anchors[0];
                Assert.That((anchor.localPosition - new Vector3(0f, .02f, -2.97f)).sqrMagnitude, Is.LessThan(1e-5f), model + " anchor local position");
                Assert.That(Quaternion.Angle(anchor.localRotation, Quaternion.Euler(0f, 180f, 0f)), Is.LessThan(.5f), model + " anchor local rotation");
                Assert.That(Vector3.Dot(anchor.forward, Vector3.back), Is.GreaterThan(.999f), model + " anchor forward must be -Z");

                Bounds b = BoundsOf(inst);
                Assert.That(b.size.z, Is.EqualTo(length).Within(.25f), model + " length");
                Assert.That(b.size.x, Is.EqualTo(width).Within(.25f), model + " width");
                Assert.That(b.size.y, Is.EqualTo(height).Within(.25f), model + " height");
                Assert.That(b.min.z, Is.EqualTo(-2.97f).Within(.06f), model + " tail/nozzle plane must sit at -2.97 (nose +Z)");
                Assert.That(b.max.z, Is.GreaterThan(1.8f), model + " nose must extend along +Z");
                Assert.That(b.center.x, Is.EqualTo(0f).Within(.08f), model + " should be centred on X");

                LOD[] lods = LodsOf(inst);
                Renderer[] rs = inst.GetComponentsInChildren<Renderer>(true);
                Assert.That(rs.Length, Is.EqualTo(3), model + " should have LOD0/LOD1/LOD2 renderers");
                int[] tris = LodTriangles(lods);
                Assert.That(tris[0], Is.LessThanOrEqualTo(45000), model + " LOD0 tri budget");
                Assert.That(tris[1], Is.LessThanOrEqualTo(15000), model + " LOD1 tri budget");
                Assert.That(tris[2], Is.LessThanOrEqualTo(5000), model + " LOD2 tri budget");
                AssertMaterials(inst, lods, stage, 8, "Hull_Ivory", "Hull_Orange");
                Assert.That(inst.GetComponentsInChildren<Collider>(true), Is.Empty, model + " must be collider-free");
                AssertAuthoredMeshes(inst, stage);
                AssertCosmeticTintContract(inst, new[] { "Hull_Ivory", "Hull_Orange" },
                    new[] { new Color(.64f, .80f, .94f, 1f), new Color(.30f, .52f, .72f, 1f) });
            }
            finally { Object.DestroyImmediate(inst); }
        }

        [TestCase("Arctic", 0, "ArcticLauncher_Tier0", 6.5f, 4.2f, 4.5f, 9f)]
        [TestCase("Arctic", 1, "ArcticLauncher_Tier1", 6.5f, 4.2f, 4.5f, 9f)]
        [TestCase("Arctic", 2, "ArcticLauncher_Tier2", 6.5f, 4.2f, 4.5f, 9f)]
        [TestCase("Arctic", 3, "ArcticLauncher_Tier3", 6.5f, 4.2f, 4.5f, 9f)]
        [TestCase("Volcanic", 0, "VolcanicLauncher_Tier0", 6.5f, 4.2f, 4.5f, 12f)]
        [TestCase("Volcanic", 1, "VolcanicLauncher_Tier1", 6.5f, 4.2f, 4.5f, 12f)]
        [TestCase("Volcanic", 2, "VolcanicLauncher_Tier2", 6.5f, 4.2f, 4.5f, 12f)]
        [TestCase("Volcanic", 3, "VolcanicLauncher_Tier3", 6.5f, 4.2f, 4.5f, 12f)]
        [TestCase("Megapolis", 0, "MegapolisLauncher_Tier0", 6.5f, 4.2f, 4.5f, 12f)]
        [TestCase("Megapolis", 1, "MegapolisLauncher_Tier1", 6.5f, 4.2f, 4.5f, 12f)]
        [TestCase("Megapolis", 2, "MegapolisLauncher_Tier2", 6.5f, 4.2f, 4.5f, 12f)]
        [TestCase("Megapolis", 3, "MegapolisLauncher_Tier3", 6.5f, 4.2f, 4.5f, 12f)]
        public void LauncherHardwareIsSeatedOnPadWithBudgetsAndTint(string stage, int tier, string model, float length, float width, float height, float launchY)
        {
            GameObject prefab = AssetDatabase.LoadAssetAtPath<GameObject>(PrefabPath(stage, model));
            Assert.That(prefab, Is.Not.Null, PrefabPath(stage, model));
            GameObject inst = Object.Instantiate(prefab);
            try
            {
                Bounds b = BoundsOf(inst);
                Assert.That(b.size.z, Is.EqualTo(length).Within(.35f), model + " length");
                Assert.That(b.size.x, Is.EqualTo(width).Within(.35f), model + " width");
                Assert.That(b.size.y, Is.EqualTo(height).Within(.35f), model + " height");
                // GameBootstrap places the launcher root at LaunchPosition + (0,-0.35,0) and the launch apron/pad top is
                // LaunchPosition.y - 2.4, so the launcher base must sit at local y = -2.05 to rest on the pad without moving gameplay anchors.
                Assert.That(b.min.y, Is.EqualTo(-2.05f).Within(.20f), model + " base must sit on the launch pad");
                float padTop = launchY - 2.4f;
                float worldBase = (launchY - 0.35f) + b.min.y;
                Assert.That(worldBase, Is.EqualTo(padTop).Within(.20f), model + " seating relative to LaunchPosition");
                Assert.That(b.max.y, Is.LessThanOrEqualTo(2.60f), model + " top exceeds launcher envelope");
                Assert.That(b.center.x, Is.EqualTo(0f).Within(.15f), model + " should straddle the rocket axis on X");

                LOD[] lods = LodsOf(inst);
                Renderer[] rs = inst.GetComponentsInChildren<Renderer>(true);
                Assert.That(rs.Length, Is.EqualTo(3), model + " should have LOD0/LOD1/LOD2 renderers");
                int[] tris = LodTriangles(lods);
                Assert.That(tris[0], Is.LessThanOrEqualTo(40000), model + " LOD0 tri budget");
                Assert.That(tris[1], Is.LessThanOrEqualTo(12000), model + " LOD1 tri budget");
                Assert.That(tris[2], Is.LessThanOrEqualTo(4000), model + " LOD2 tri budget");
                AssertMaterials(inst, lods, stage, 6, "Launcher_Sand", "Launcher_Olive");
                Assert.That(inst.GetComponentsInChildren<Collider>(true), Is.Empty, model + " must be collider-free");
                AssertAuthoredMeshes(inst, stage);
                Assert.That(inst.GetComponentsInChildren<Transform>(true).Any(t => t.name == "Nozzle anchor"), Is.False, model + " launcher must not carry a rocket nozzle anchor");
                AssertCosmeticTintContract(inst, new[] { "Launcher_Sand", "Launcher_Olive" },
                    new[] { new Color(.36f, .44f, .25f, 1f), new Color(.39f, .47f, .27f, 1f) });
            }
            finally { Object.DestroyImmediate(inst); }
        }

        [TestCase("Stage02_ArcticHarbor", "Arctic", "FrostPike", "ArcticLauncher")]
        [TestCase("Stage03_VolcanicCanyon", "Volcanic", "CinderHauler", "VolcanicLauncher")]
        [TestCase("Stage04_MegapolisAtoll", "Megapolis", "SkylineDart", "MegapolisLauncher")]
        public void StageConfigsWireAllFourRocketAndLauncherTiers(string configName, string stage, string rocketPrefix, string launcherPrefix)
        {
            var config = AssetDatabase.LoadAssetAtPath<StageDefinition>($"Assets/Game/Levels/{configName}/{configName}_Config.asset");
            Assert.That(config, Is.Not.Null, configName);
            Assert.That(config.RocketModels, Has.Length.EqualTo(4), configName + " RocketModels");
            Assert.That(config.LauncherModels, Has.Length.EqualTo(4), configName + " LauncherModels");
            for (int t = 0; t < 4; t++)
            {
                Assert.That(config.RocketModels[t], Is.Not.Null, $"{configName} rocket tier {t} null");
                Assert.That(config.RocketModels[t].name, Is.EqualTo(rocketPrefix + "_Tier" + t));
                Assert.That(AssetDatabase.GetAssetPath(config.RocketModels[t]), Is.EqualTo(PrefabPath(stage, rocketPrefix + "_Tier" + t)));
                Assert.That(config.LauncherModels[t], Is.Not.Null, $"{configName} launcher tier {t} null");
                Assert.That(config.LauncherModels[t].name, Is.EqualTo(launcherPrefix + "_Tier" + t));
                Assert.That(AssetDatabase.GetAssetPath(config.LauncherModels[t]), Is.EqualTo(PrefabPath(stage, launcherPrefix + "_Tier" + t)));
            }
            // Phase 1 itself left EnvironmentHardware legacy/null; Phase 2 now wires the target/debris overlay
            // through StageHardwarePresenter (never the Desert hide-except-whitelist presenter).
            if (config.EnvironmentHardware != null)
            {
                Assert.That(config.EnvironmentHardware.GetComponent<DesertHardwarePresenter>(), Is.Null,
                    configName + " must not use the Desert presenter");
                StageHardwarePresenter presenter = config.EnvironmentHardware.GetComponent<StageHardwarePresenter>();
                Assert.That(presenter, Is.Not.Null, configName + " EnvironmentHardware overlay must use StageHardwarePresenter");
                Assert.That(presenter.targetPrefab, Is.Not.Null, configName + " presenter targetPrefab");
                Assert.That(presenter.debrisPrefab, Is.Not.Null, configName + " presenter debrisPrefab");
                Assert.That(config.EnvironmentHardware.GetComponentsInChildren<Collider>(true), Is.Empty,
                    configName + " overlay must be collider-free");
            }
        }

        [Test]
        public void Phase1StageExhaustTexturesAreAuthoredAndBoundToFlightEffects()
        {
            var expected = new (int stage, string texture, bool cosmeticUsesDesert)[]
            {
                (1, "ArcticExhaust", false),
                (2, "VolcanicExhaust", false),
                (3, "MegapolisIonExhaust", false),
            };
            foreach (string name in new[] { "ArcticExhaust", "ArcticLaunchVapor", "VolcanicExhaust", "MegapolisIonExhaust" })
            {
                Texture2D tex = Resources.Load<Texture2D>("Vfx/" + name);
                Assert.That(tex, Is.Not.Null, "Vfx/" + name + " missing");
                Assert.That(tex.width, Is.InRange(64, 512), name + " width budget");
                Assert.That(tex.height, Is.InRange(64, 512), name + " height budget");
            }

            var root = new GameObject("Phase1 exhaust test");
            try
            {
                Shader shader = Shader.Find("Universal Render Pipeline/Particles/Unlit");
                Assert.That(shader, Is.Not.Null, "Particles/Unlit shader missing");
                var effects = new FlightEffects(root.transform, shader);
                try
                {
                    foreach (var item in expected)
                    {
                        ParticleSystem ps = effects.Exhaust(root.transform);
                        ParticleSystem second = item.stage == 3 ? effects.Exhaust(root.transform) : null;
                        effects.AttachExhaust(ps, root.transform, item.stage, false);
                        if (second != null)
                        {
                            effects.AttachExhaust(second, root.transform, item.stage, false);
                            second.transform.localPosition = Vector3.right * .23f;
                        }
                        var renderer = ps.GetComponent<ParticleSystemRenderer>();
                        Assert.That(renderer.sharedMaterial, Is.Not.Null, "stage " + item.stage + " exhaust material");
                        Assert.That(renderer.sharedMaterial.GetTexture("_BaseMap")?.name, Does.Contain(item.texture), "stage " + item.stage + " authored exhaust texture");
                        if (second != null)
                        {
                            var r2 = second.GetComponent<ParticleSystemRenderer>();
                            Assert.That(r2.sharedMaterial.GetTexture("_BaseMap")?.name, Does.Contain(item.texture), "stage 3 twin exhaust must share the ion texture");
                            Assert.That(second.transform.localPosition.x, Is.EqualTo(.23f).Within(1e-4f));
                        }
                        // Independent Covenant cyan cosmetic override: neutral sheet + cyan start colour on every stage (incl. twin stage 3).
                        ParticleSystem cosmetic = effects.Exhaust(root.transform);
                        effects.AttachExhaust(cosmetic, root.transform, item.stage, true);
                        var cr = cosmetic.GetComponent<ParticleSystemRenderer>();
                        Assert.That(cr.sharedMaterial.GetTexture("_BaseMap")?.name, Does.Contain("DesertExhaust"), "cyan cosmetic override texture stage " + item.stage);
                        ParticleSystem.MainModule cmain = cosmetic.main;
                        Color c = cmain.startColor.color;
                        Assert.That(c.g, Is.GreaterThan(.7f), "cyan cosmetic tint green channel");
                        Assert.That(c.b, Is.GreaterThan(.8f), "cyan cosmetic tint blue channel");
                    }
                }
                finally { effects.Dispose(); }
            }
            finally { Object.DestroyImmediate(root); }
        }
    }
}
