using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace RocketGame.Tests
{
    /// <summary>Phase 3 contracts for Arctic Harbor / Volcanic Canyon / Megapolis Atoll world landmarks, hazards,
    /// environments, FX/audio/thumbnails, overlay fit and presenter hiding rules.</summary>
    public sealed class Phase3HardwareTests
    {
        private sealed class StageInfo
        {
            public string Key, Title, Config, LegacyEnv, ExpectedBeacons, ExpectedQuays;
            public int MovingHazards, CliffCount, OverlayMinChildren;
            public string[] AllowedMaterials;
            public float GroundY;
        }

        private static readonly Dictionary<string, StageInfo> Stages = new Dictionary<string, StageInfo>
        {
            ["arctic"] = new StageInfo
            {
                Key = "arctic", Title = "Arctic",
                Config = "Assets/Game/Levels/Stage02_ArcticHarbor/Stage02_ArcticHarbor_Config.asset",
                LegacyEnv = "Assets/Game/Levels/Stage02_ArcticHarbor/Prefabs/Generated_Environment.prefab",
                MovingHazards = 0, CliffCount = 16, OverlayMinChildren = 42, GroundY = 6.6f,
                AllowedMaterials = new[] { "Arctic_Concrete", "Arctic_Armor", "Arctic_Steel", "Arctic_Ice", "Arctic_IceBlue", "Arctic_IceDeep", "Arctic_Glass", "Arctic_Emit_Warm", "Arctic_Emit_Cool", "Emit_Gold" },
            },
            ["volcanic"] = new StageInfo
            {
                Key = "volcanic", Title = "Volcanic",
                Config = "Assets/Game/Levels/Stage03_VolcanicCanyon/Stage03_VolcanicCanyon_Config.asset",
                LegacyEnv = "Assets/Game/Levels/Stage03_VolcanicCanyon/Prefabs/Generated_Environment.prefab",
                MovingHazards = 3, CliffCount = 40, OverlayMinChildren = 66, GroundY = 9.6f,
                AllowedMaterials = new[] { "Volcanic_Basalt", "Volcanic_Charred", "Volcanic_Concrete", "Volcanic_Armor", "Volcanic_Steel", "Volcanic_Copper", "Volcanic_Glass", "Volcanic_Emit_Ember", "Volcanic_Lava", "Emit_CyanWhite" },
            },
            ["megapolis"] = new StageInfo
            {
                Key = "megapolis", Title = "Megapolis",
                Config = "Assets/Game/Levels/Stage04_MegapolisAtoll/Stage04_MegapolisAtoll_Config.asset",
                LegacyEnv = "Assets/Game/Levels/Stage04_MegapolisAtoll/Prefabs/Generated_Environment.prefab",
                MovingHazards = 2, CliffCount = 0, ExpectedQuays = "60", OverlayMinChildren = 331, GroundY = 9.6f,
                AllowedMaterials = new[] { "Megapolis_Concrete", "Megapolis_Armor", "Megapolis_DeckSteel", "Megapolis_DarkSteel", "Megapolis_Glass", "Megapolis_Facade", "Megapolis_ShipHull", "Megapolis_ContainerOrange", "Megapolis_ContainerTeal", "Megapolis_Emit_Warm", "Megapolis_Emit_Cool", "Emit_Gold" },
            },
        };

        // ------------------------------------------------------------------ helpers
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

        private static List<Transform> FindAll(Transform root, string name)
        {
            var list = new List<Transform>();
            foreach (Transform t in root.GetComponentsInChildren<Transform>(true))
                if (t.name == name) list.Add(t);
            return list;
        }

        private static Bounds BoundsOf(GameObject go)
        {
            Renderer[] rs = go.GetComponentsInChildren<Renderer>(true);
            Assert.That(rs.Length, Is.GreaterThan(0), go.name + " has no renderers");
            Bounds b = rs[0].bounds;
            for (int i = 1; i < rs.Length; i++) b.Encapsulate(rs[i].bounds);
            return b;
        }

        private static Bounds ColliderBounds(Transform root)
        {
            Collider[] cs = root.GetComponentsInChildren<Collider>(true);
            Assert.That(cs.Length, Is.GreaterThan(0), root.name + " has no colliders");
            Bounds b = cs[0].bounds;
            for (int i = 1; i < cs.Length; i++) b.Encapsulate(cs[i].bounds);
            return b;
        }

        private static void AssertBoundsClose(Bounds actual, Bounds expected, float tol, string label)
        {
            Assert.That((actual.min - expected.min).magnitude, Is.LessThanOrEqualTo(tol), label + $" min mismatch: actual {actual.min:F2} expected {expected.min:F2}");
            Assert.That((actual.max - expected.max).magnitude, Is.LessThanOrEqualTo(tol), label + $" max mismatch: actual {actual.max:F2} expected {expected.max:F2}");
        }

        private static void AssertContains(Bounds outer, Bounds inner, float tol, string label)
        {
            Assert.That(inner.min.x, Is.GreaterThanOrEqualTo(outer.min.x - tol), label + " X min not covered");
            Assert.That(inner.max.x, Is.LessThanOrEqualTo(outer.max.x + tol), label + " X max not covered");
            Assert.That(inner.min.y, Is.GreaterThanOrEqualTo(outer.min.y - tol), label + " Y min not covered");
            Assert.That(inner.max.y, Is.LessThanOrEqualTo(outer.max.y + tol), label + " Y max not covered");
            Assert.That(inner.min.z, Is.GreaterThanOrEqualTo(outer.min.z - tol), label + " Z min not covered");
            Assert.That(inner.max.z, Is.LessThanOrEqualTo(outer.max.z + tol), label + " Z max not covered");
        }

        private sealed class StageRig : IDisposable
        {
            public StageDefinition Config;
            public GameObject Root;
            public StageWorld World;
            public GameObject Overlay;
            public StageHardwarePresenter Presenter;
            public void Dispose()
            {
                if (Root != null) UnityEngine.Object.DestroyImmediate(Root);
            }
        }

        private static StageRig BuildRig(string key)
        {
            StageInfo info = Stages[key];
            var rig = new StageRig();
            rig.Config = AssetDatabase.LoadAssetAtPath<StageDefinition>(info.Config);
            Assert.That(rig.Config, Is.Not.Null, "Missing config " + info.Config);
            GameObject legacyPrefab = AssetDatabase.LoadAssetAtPath<GameObject>(info.LegacyEnv);
            Assert.That(legacyPrefab, Is.Not.Null, "Missing legacy environment " + info.LegacyEnv);
            rig.Root = UnityEngine.Object.Instantiate(legacyPrefab);
            rig.Root.transform.position = Vector3.zero;
            rig.World = rig.Root.GetComponent<StageWorld>();
            Assert.That(rig.World, Is.Not.Null);
            rig.World.Target.position = rig.Config.TargetPosition;
            rig.World.Debris.position = rig.Config.TargetPosition;
            rig.Overlay = UnityEngine.Object.Instantiate(rig.Config.EnvironmentHardware, rig.World.transform);
            rig.Overlay.transform.localPosition = Vector3.zero;
            rig.Presenter = rig.Overlay.GetComponent<StageHardwarePresenter>();
            Assert.That(rig.Presenter, Is.Not.Null);
            rig.Presenter.Apply();
            Physics.SyncTransforms();
            return rig;
        }

        private static Mesh LOD0Mesh(Transform hardware)
        {
            LODGroup group = hardware.GetComponentInChildren<LODGroup>(true);
            Assert.That(group, Is.Not.Null, hardware.name + " missing LODGroup");
            Renderer r = group.GetLODs()[0].renderers[0];
            MeshFilter mf = r.GetComponent<MeshFilter>();
            Assert.That(mf, Is.Not.Null);
            Assert.That(mf.sharedMesh, Is.Not.Null);
            return mf.sharedMesh;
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

        private static int ActiveRendererCount(Transform root) => root.GetComponentsInChildren<Renderer>(true).Count(r => r.enabled);

        private static bool IsHardwareRenderer(Renderer r, Transform worldRoot)
        {
            for (Transform t = r.transform; t != null && t != worldRoot; t = t.parent)
            {
                if (t.GetComponent<StageHardwarePresenter>() != null) return true;
                string n = t.name;
                if (n.StartsWith("GeyserPlume_", StringComparison.Ordinal) || n.StartsWith("ChannelBeacon_", StringComparison.Ordinal) || n == "CargoAirship" || n == "MaglevTrain") return true;
            }
            return false;
        }

        // ------------------------------------------------------------------ overlay fit + presenter tests
        [TestCase("arctic")]
        [TestCase("volcanic")]
        [TestCase("megapolis")]
        public void Phase3OverlayFitsLegacyLandmarksAndLaunchColliders(string key)
        {
            StageInfo info = Stages[key];
            using (StageRig rig = BuildRig(key))
            {
                Assert.That(rig.Presenter.Applied, Is.True);
                Assert.That(rig.Overlay.GetComponentsInChildren<Collider>(true), Is.Empty, "Phase 3 overlay must be collider-free");
                var names = new HashSet<string>();
                foreach (Transform child in rig.Overlay.transform)
                    Assert.That(names.Add(child.name), Is.True, "Duplicate overlay child " + child.name);
                Assert.That(rig.Overlay.GetComponentsInChildren<Renderer>(true).Length, Is.GreaterThan(0));

                // Core landmark AABB / collider coverage checks.
                var pairs = new List<(string legacy, string hw, float tol)>();
                if (key == "arctic")
                {
                    for (int i = 1; i <= 3; i++) pairs.Add(("Launch ice needle " + i, "IceNeedle_" + i, 0.3f));
                    for (int i = 1; i <= 6; i++) pairs.Add(("Slalom iceberg " + i, "IcebergSlalom_" + i, 0.3f));
                    pairs.Add(("Calving ice arch", "CalvingArch", 0.45f));
                    pairs.Add(("Frozen trawler and mast", "FrozenTrawler", 0.45f));
                    pairs.Add(("Twin iceberg 1", "TwinBerg_1", 0.3f));
                    pairs.Add(("Twin iceberg 2", "TwinBerg_2", 0.3f));
                }
                else if (key == "volcanic")
                {
                    for (int i = 1; i <= 5; i++) pairs.Add(("Basalt arch " + i, "BasaltArch_" + i, 0.45f));
                    for (int i = 1; i <= 5; i++) pairs.Add(("Basalt tooth " + i, "BasaltTooth_" + i, 0.3f));
                    pairs.Add(("Volcanic Plug and lava tunnel", "VolcanicPlug", 0.45f));
                }
                else
                {
                    pairs.Add(("Cargo ship and gantry crane", "CargoDock", 0.45f));
                    for (int i = 1; i <= 6; i++) pairs.Add(("Bridge deck " + i, "BridgeDeck_" + i, 0.45f));
                    pairs.Add(("Finance skybridge", "FinanceSkybridge", 0.45f));
                    pairs.Add(("Downtown skybridge", "DowntownSkybridge", 0.45f));
                }
                foreach (var (legacy, hw, tol) in pairs)
                {
                    Transform src = FindDeep(rig.Root.transform, legacy);
                    Transform dst = FindDeep(rig.Overlay.transform, hw);
                    Assert.That(src, Is.Not.Null, "legacy missing " + legacy);
                    Assert.That(dst, Is.Not.Null, "hardware missing " + hw);
                    Bounds cb = ColliderBounds(src);
                    Bounds hb = BoundsOf(dst.gameObject);
                    AssertBoundsClose(hb, cb, tol, key + "/" + hw);
                    AssertContains(hb, cb, tol, key + "/" + hw);
                }

                // Launch site colliders are covered by hardware replacements placed on the legacy collider centers.
                foreach (string colliderName in new[] { "Launch operations", "Radar pedestal", "Lookout cabin" })
                {
                    foreach (Transform c in FindAll(rig.Root.transform, colliderName))
                    {
                        Collider col = c.GetComponent<Collider>();
                        if (col == null) continue;
                        Bounds cb = col.bounds;
                        string prefix = key == "arctic"
                            ? (colliderName == "Launch operations" ? "LaunchOperations" : colliderName == "Radar pedestal" ? "RadarArray" : "LookoutTower_")
                            : key == "volcanic"
                                ? (colliderName == "Launch operations" ? "VolcanicLaunchOperations" : colliderName == "Radar pedestal" ? "VolcanicRadarArray" : "LookoutTower_")
                                : (colliderName == "Launch operations" ? "CityLaunchOperations" : colliderName == "Radar pedestal" ? "CityRadarArray" : "LookoutTower_");
                        Transform hw = null;
                        foreach (Transform child in rig.Overlay.transform)
                        {
                            if (!child.name.StartsWith(prefix, StringComparison.Ordinal)) continue;
                            if ((child.position - c.position).magnitude < 0.05f) { hw = child; break; }
                        }
                        Assert.That(hw, Is.Not.Null, $"No hardware replacement near {colliderName} at {c.position}");
                        AssertContains(BoundsOf(hw.gameObject), cb, 0.05f, key + "/" + hw.name);
                    }
                }

                // Cliff / city backdrop replacements.
                int cliffHw = rig.Overlay.transform.Cast<Transform>().Count(t => t.name.StartsWith("IceCliff_", StringComparison.Ordinal) || t.name.StartsWith("BasaltCliff_", StringComparison.Ordinal));
                if (key != "megapolis")
                    Assert.That(cliffHw, Is.EqualTo(info.CliffCount), key + " cliff replacement count");
                else
                {
                    Assert.That(rig.Overlay.transform.Cast<Transform>().Count(t => t.name.StartsWith("CityQuay_", StringComparison.Ordinal)), Is.EqualTo(60));
                    Assert.That(rig.Overlay.transform.Cast<Transform>().Count(t => t.name.StartsWith("CityTower_", StringComparison.Ordinal)), Is.EqualTo(240));
                    // Every authored quay covers its legacy quay renderer bounds.
                    int checkedQuays = 0;
                    foreach (Transform src in rig.Root.transform.Cast<Transform>().Where(t => t.name == "Offshore quay"))
                    {
                        Transform hw = rig.Overlay.transform.Cast<Transform>().FirstOrDefault(t => t.name.StartsWith("CityQuay_", StringComparison.Ordinal) && (t.position - src.position).magnitude < 0.05f);
                        Assert.That(hw, Is.Not.Null, "No CityQuay replacement at " + src.position);
                        AssertContains(BoundsOf(hw.gameObject), src.GetComponent<Renderer>().bounds, 0.1f, "CityQuay at " + src.position);
                        checkedQuays++;
                    }
                    Assert.That(checkedQuays, Is.EqualTo(60));
                }
            }
        }

        [TestCase("arctic")]
        [TestCase("volcanic")]
        [TestCase("megapolis")]
        public void PresenterHidesReplacedLegacyRenderersAndKeepsHelpersWarningsCashCoreAndLowQualityDetails(string key)
        {
            StageInfo info = Stages[key];
            using (StageRig rig = BuildRig(key))
            {
                StageWorld world = rig.World;
                Transform hwTargetRoot = FindDeep(world.Target, "Hardware target");
                Transform hwDebrisRoot = FindDeep(world.Debris, "Hardware debris");
                Assert.That(hwTargetRoot, Is.Not.Null);
                Assert.That(hwDebrisRoot, Is.Not.Null);
                Renderer[] legacyTargetRenderers = world.Target.GetComponentsInChildren<Renderer>(true).Where(r => !r.transform.IsChildOf(hwTargetRoot)).ToArray();
                Renderer[] legacyDebrisRenderers = world.Debris.GetComponentsInChildren<Renderer>(true).Where(r => !r.transform.IsChildOf(hwDebrisRoot)).ToArray();
                Assert.That(legacyTargetRenderers.Length, Is.GreaterThan(4));
                Assert.That(legacyDebrisRenderers.Length, Is.GreaterThan(0));
                Assert.That(legacyTargetRenderers.Any(r => r.enabled), Is.False, "legacy target renderers must be hidden");
                Assert.That(legacyDebrisRenderers.Any(r => r.enabled), Is.False, "legacy debris renderers must be hidden");
                Assert.That(world.Target.GetComponent<BoxCollider>(), Is.Not.Null);
                Assert.That(world.Target.GetComponent<BoxCollider>().size, Is.EqualTo(new Vector3(70, 42, 51)));
                Assert.That(FindDeep(world.Target, "Hardware target"), Is.Not.Null);
                Assert.That(FindDeep(world.Debris, "Hardware debris"), Is.Not.Null);

                // Replaced legacy environment renderers and the legacy Cash Core renderers (replaced by the
                // Phase 4 hardware Cash Core) are disabled; helpers, hazard warnings and kept hazard visuals stay visible.
                var keptNames = new HashSet<string> { "Open water", "Lava basin", "Launch apron", "Painted apron stripe", "Gold dotted route", "Orange risk route" };
                Transform[] warningRoots = world.Hazards.Where(h => h != null && h.Warning != null).Select(h => h.Warning.transform).ToArray();
                Assert.That(warningRoots.Length, Is.GreaterThanOrEqualTo(1));
                int keptHelpers = 0, keptWarnings = 0, hiddenLegacyCore = 0, keptHazardVisuals = 0, hiddenLegacy = 0;
                foreach (Renderer r in world.GetComponentsInChildren<Renderer>(true))
                {
                    if (IsHardwareRenderer(r, world.transform)) continue;
                    if (r.transform.IsChildOf(world.Target) || r.transform.IsChildOf(world.Debris)) continue;
                    bool isWarning = warningRoots.Any(w => r.transform.IsChildOf(w));
                    bool isCore = world.CashCore != null && r.transform.IsChildOf(world.CashCore);
                    if (isWarning)
                    {
                        Assert.That(r.enabled, Is.True, "Hazard warning renderer was hidden: " + r.name);
                        keptWarnings++;
                    }
                    else if (isCore)
                    {
                        Assert.That(r.enabled, Is.False, "Legacy Cash Core renderer must be hidden now that hardware Cash Core exists: " + r.name);
                        hiddenLegacyCore++;
                    }
                    else if (keptNames.Contains(r.name))
                    {
                        Assert.That(r.enabled, Is.True, "Kept helper renderer was hidden: " + r.name);
                        keptHelpers++;
                    }
                    else if (r.name == "Falling ice")
                    {
                        Assert.That(r.enabled, Is.True, "Active-motion Calving chunks visual must remain visible: " + r.name);
                        keptHazardVisuals++;
                    }
                    else
                    {
                        Assert.That(r.enabled, Is.False, "Replaced legacy renderer still enabled: " + r.name);
                        hiddenLegacy++;
                    }
                }
                Assert.That(keptHelpers, Is.GreaterThanOrEqualTo(4), "helpers kept");
                Assert.That(keptWarnings, Is.GreaterThanOrEqualTo(12), "warning telegraph renderers kept (warning lines/dashes/pressure ring)");
                Assert.That(hiddenLegacyCore, Is.GreaterThanOrEqualTo(9), "legacy Cash Core renderers hidden by Phase 4 hardware core");
                Assert.That(rig.Presenter.HardwareCore, Is.Not.Null, "presenter hardwareCore must reference the local overlay CashCore child");
                Assert.That(rig.Presenter.HardwareCore.GetComponentsInChildren<Renderer>(true).Any(r => r.enabled), Is.True, "hardware Cash Core must stay visible");
                Assert.That(keptHazardVisuals, Is.EqualTo(key == "arctic" ? 3 : 0), "Calving chunks Falling ice visuals kept");
                Assert.That(hiddenLegacy, Is.GreaterThan(20), "replaced legacy environment renderers hidden");

                // Warning telegraphs are children of hazard.Warning (unchanged), not replaced by hardware.
                foreach (CourseHazard hazard in world.Hazards)
                {
                    Assert.That(hazard.Warning, Is.Not.Null);
                    Assert.That(hazard.Warning.GetComponentsInChildren<Renderer>(true).Length, Is.GreaterThan(0));
                    hazard.Warning.gameObject.SetActive(true);
                    Assert.That(hazard.Warning.GetComponentsInChildren<Renderer>(true).All(r => r.enabled), Is.True);
                    hazard.Warning.gameObject.SetActive(false);
                }

                // Low quality: world.Details is disabled by QualityManager; details-only hardware follows it, course
                // buoys and all gameplay-critical hardware stay visible.
                if (key == "arctic")
                {
                    Transform beacon1 = FindDeep(world.Details, "ChannelBeacon_1");
                    Transform beacon2 = FindDeep(world.Details, "ChannelBeacon_2");
                    Assert.That(beacon1, Is.Not.Null, "Channel beacon hardware must be reparented under world.Details");
                    Assert.That(beacon2, Is.Not.Null);
                    Transform buoy1 = FindDeep(rig.Overlay.transform, "GuideBuoy_1");
                    Assert.That(buoy1, Is.Not.Null);
                    world.Details.gameObject.SetActive(false);
                    Assert.That(beacon1.gameObject.activeInHierarchy, Is.False, "Details-only channel beacon hardware must hide in Low quality");
                    Assert.That(buoy1.gameObject.activeInHierarchy, Is.True, "Course guide buoys must remain visible in Low quality");
                    Assert.That(world.Target.gameObject.activeInHierarchy, Is.True);
                    Assert.That(FindDeep(rig.Overlay.transform, "CalvingArch").gameObject.activeInHierarchy, Is.True);
                    world.Details.gameObject.SetActive(true);
                    Assert.That(beacon1.gameObject.activeInHierarchy, Is.True);
                }
                else
                {
                    Assert.That(FindDeep(world.Details, "ChannelBeacon_1"), Is.Null);
                    world.Details.gameObject.SetActive(false);
                    Assert.That(FindDeep(rig.Overlay.transform, "Hardware") == null, Is.True);
                    Assert.That(world.Target.gameObject.activeInHierarchy, Is.True);
                    world.Details.gameObject.SetActive(true);
                }

                // Idempotent Apply must not duplicate or re-disable attached hardware.
                int childCount = rig.Overlay.transform.childCount;
                rig.Presenter.Apply();
                rig.Presenter.Apply();
                Assert.That(rig.Overlay.transform.childCount, Is.EqualTo(childCount));
                Assert.That(world.Target.Cast<Transform>().Count(t => t.name == "Hardware target"), Is.EqualTo(1));
                Assert.That(world.Debris.Cast<Transform>().Count(t => t.name == "Hardware debris"), Is.EqualTo(1));
            }
        }

        // ------------------------------------------------------------------ asymmetric / detailed collider coverage
        [Test]
        public void FrozenTrawlerMastAndSailCoverLegacyColliderCrossSections()
        {
            using (StageRig rig = BuildRig("arctic"))
            {
                Transform wreck = FindDeep(rig.Root.transform, "Frozen trawler and mast");
                Assert.That(wreck, Is.Not.Null);
                Collider mast = wreck.GetComponentsInChildren<Collider>(true).First(c => c.gameObject.name == "Tall mast");
                Collider sail = wreck.GetComponentsInChildren<Collider>(true).First(c => c.gameObject.name == "Ragged sail");
                Transform hw = FindDeep(rig.Overlay.transform, "FrozenTrawler");
                Assert.That(hw, Is.Not.Null);
                MeshFilter mf = hw.GetComponentInChildren<LODGroup>(true).GetLODs()[0].renderers[0].GetComponent<MeshFilter>();
                Vector3[] verts = mf.sharedMesh.vertices.Select(v => mf.transform.TransformPoint(v)).ToArray();
                int[] tris = mf.sharedMesh.triangles;

                float[] ts = { -0.45f, -0.30f, -0.15f, 0f, 0.15f, 0.30f, 0.40f, 0.47f };
                foreach (float t in ts)
                {
                    Vector3 p = mast.transform.TransformPoint(new Vector3(0f, t, 0f));
                    float d = DistanceToMeshSurface(p, verts, tris);
                    Assert.That(d, Is.LessThan(0.95f), $"Frozen trawler mast centerline sample t={t:F2} at {p:F1} is {d:F2} m from visible hardware");
                }
                Vector3 p0 = mast.transform.TransformPoint(new Vector3(0f, -0.5f, 0f));
                Vector3 p1 = mast.transform.TransformPoint(new Vector3(0f, 0.5f, 0f));
                Vector3 top = Vector3.Lerp(p0, p1, (41.5f - p0.y) / (p1.y - p0.y));
                Assert.That(DistanceToMeshSurface(top, verts, tris), Is.LessThan(0.95f), "Upper frozen mast near collider top must be covered");
                // Asymmetric lean: legacy mast leans toward Unity +X; upper cross-section must follow +X (not mirrored).
                Assert.That(top.x, Is.GreaterThan(wreck.position.x + 1.5f), "Legacy mast centerline should lean to +X");

                float[] us = { -0.36f, -0.18f, 0f, 0.18f, 0.36f };
                float[] vs = { -0.36f, -0.18f, 0f, 0.18f, 0.36f };
                int total = 0, near = 0;
                float worst = 0f, worstTop = 0f;
                foreach (float u in us)
                foreach (float v in vs)
                {
                    Vector3 p = sail.transform.TransformPoint(new Vector3(u, v, 0f));
                    float d = DistanceToMeshSurface(p, verts, tris);
                    total++;
                    if (d <= 1.5f) near++;
                    worst = Mathf.Max(worst, d);
                    if (v > 0.3f) worstTop = Mathf.Max(worstTop, d);
                }
                Assert.That(near / (float)total, Is.GreaterThanOrEqualTo(0.85f), $"Visible frozen sail covers only {near}/{total} sampled collider sections (worst {worst:F2} m)");
                Assert.That(worstTop, Is.LessThan(1.8f), $"Sail collider top sits up to {worstTop:F2} m from visible frozen sail");
                // Optical asymmetry check: sail lies on Unity +X side of mast (same side as legacy collider).
                Assert.That(sail.bounds.center.x, Is.GreaterThan(mast.bounds.center.x + 1.5f));
            }
        }

        [Test]
        public void CalvingArchCoversPiersArchAndIciclesAndKeepsClearance()
        {
            using (StageRig rig = BuildRig("arctic"))
            {
                Transform arch = FindDeep(rig.Root.transform, "Calving ice arch");
                Transform hw = FindDeep(rig.Overlay.transform, "CalvingArch");
                Bounds cb = ColliderBounds(arch);
                Bounds hb = BoundsOf(hw.gameObject);
                AssertBoundsClose(hb, cb, 0.45f, "CalvingArch");
                AssertContains(hb, cb, 0.45f, "CalvingArch");
                Collider[] legacyCols = arch.GetComponentsInChildren<Collider>(true);
                Assert.That(legacyCols.Count(c => c.name == "Hanging icicle"), Is.EqualTo(5));
                Assert.That(legacyCols.Count(c => c.name == "Solid gate pier"), Is.EqualTo(2));
                MeshFilter mf = LOD0MeshHelper(hw);
                Vector3[] worldVerts = mf.sharedMesh.vertices.Select(v => mf.transform.TransformPoint(v)).ToArray();
                // Keep the 62 m clearance opening free: no hardware vertices inside the opening below clearance 62.
                foreach (Vector3 p in worldVerts)
                {
                    Vector3 local = hw.InverseTransformPoint(p);
                    Assert.That(!(Mathf.Abs(local.x) < 50.5f && local.y < 61.5f && local.y > 0.2f), $"CalvingArch intrudes into 62 m route opening at local {local:F2}");
                }
                // The five solid icicle colliders are covered by hardware icicle geometry (sample centers/edges against LOD0 surface).
                int[] tris = mf.sharedMesh.triangles;
                foreach (Collider c in legacyCols.Where(c => c.name == "Hanging icicle"))
                {
                    foreach (Vector3 p in new[] { c.bounds.center, c.bounds.center + Vector3.up * 4.5f, c.bounds.center + Vector3.down * 4.5f, c.bounds.center + Vector3.left * 1.4f, c.bounds.center + Vector3.right * 1.4f })
                    {
                        float d = DistanceToMeshSurface(p, worldVerts, tris);
                        Assert.That(d, Is.LessThan(0.8f), $"Icicle at {c.bounds.center:F1} not covered at sample {p:F1} (distance {d:F2} m)");
                    }
                }
                // Separate moving Calving chunks hazard remains intact and is NOT part of the static arch overlay.
                CourseHazard chunks = rig.World.Hazards.FirstOrDefault(h => h.name == "Calving chunks");
                Assert.That(chunks, Is.Not.Null);
                Assert.That(chunks.Body, Is.Not.Null);
                Assert.That(chunks.Body.GetComponentsInChildren<Collider>(true).Count(c => c.name == "Falling ice"), Is.EqualTo(3));
                Assert.That(chunks.ActiveSeconds, Is.EqualTo(1.12f).Within(0.001f));
                Assert.That(chunks.Warning, Is.Not.Null);
                Assert.That(FindDeep(hw, "Falling ice"), Is.Null, "Calving chunks hazard must not be baked into the static arch overlay");
            }
        }

        [Test]
        public void ArcticCalvingChunksVisualsRemainVisibleWhileActiveMotionRunsAtAutoAndLowQuality()
        {
            using (StageRig rig = BuildRig("arctic"))
            {
                CourseHazard chunks = rig.World.Hazards.FirstOrDefault(h => h.name == "Calving chunks");
                Assert.That(chunks, Is.Not.Null);
                Assert.That(chunks.Body, Is.Not.Null);
                Renderer[] chunkRenderers = chunks.Body.GetComponentsInChildren<Renderer>(true).Where(r => r.name == "Falling ice").ToArray();
                Collider[] chunkColliders = chunks.Body.GetComponentsInChildren<Collider>(true).Where(c => c.name == "Falling ice").ToArray();
                Assert.That(chunkRenderers.Length, Is.EqualTo(3), "legacy Falling ice renderers");
                Assert.That(chunkColliders.Length, Is.EqualTo(3), "legacy Falling ice colliders");

                float rocketZ = chunks.transform.position.z;
                float warningStart = Mathf.Repeat(-chunks.Offset, chunks.Period) + 0.05f; // inside the 1 s warning phase
                float activeStart = warningStart - 0.05f + CourseHazard.WarningSeconds + 0.05f; // inside active phase
                float activeMid = activeStart + (chunks.ActiveSeconds * 0.5f - 0.05f); // exactly 50% of active travel

                foreach (bool lowQuality in new[] { false, true })
                {
                    rig.World.Details.gameObject.SetActive(!lowQuality);
                    chunks.ResetRun();
                    Physics.SyncTransforms();
                    Assert.That(chunks.Body.gameObject.activeSelf, Is.False);

                    chunks.Step(warningStart, rocketZ);
                    Assert.That(chunks.Body.gameObject.activeSelf, Is.False, "hazard body must stay idle during warning");

                    Vector3 expectedEarly = Vector3.Lerp(chunks.From, chunks.To, (CourseHazard.WarningSeconds + 0.05f - CourseHazard.WarningSeconds) / chunks.ActiveSeconds);
                    Assert.That(chunks.Step(activeStart, rocketZ), Is.True);
                    Assert.That(chunks.Body.gameObject.activeSelf, Is.True, "hazard body active at active-phase start");
                    Assert.That((chunks.Body.localPosition - expectedEarly).magnitude, Is.LessThan(0.05f));

                    Physics.SyncTransforms();
                    Bounds[] earlyColliderBounds = chunkColliders.Select(c => c.bounds).ToArray();
                    foreach (Renderer r in chunkRenderers)
                    {
                        Assert.That(r.enabled, Is.True, "Falling ice renderer disabled at active start (lowQuality=" + lowQuality + ")");
                        Assert.That(r.gameObject.activeInHierarchy, Is.True, "Falling ice renderer inactive at active start (lowQuality=" + lowQuality + ")");
                    }

                    Assert.That(chunks.Step(activeMid, rocketZ), Is.True);
                    Vector3 expectedMid = Vector3.Lerp(chunks.From, chunks.To, 0.5f);
                    Assert.That((chunks.Body.localPosition - expectedMid).magnitude, Is.LessThan(0.05f), "Falling ice body must move through its active phase");
                    Physics.SyncTransforms();
                    Bounds[] midColliderBounds = chunkColliders.Select(c => c.bounds).ToArray();
                    for (int i = 0; i < chunkColliders.Length; i++)
                    {
                        Assert.That(chunkColliders[i].enabled, Is.True, "Falling ice collider disabled");
                        Assert.That(chunkColliders[i].gameObject.activeInHierarchy, Is.True, "Falling ice collider inactive");
                        Vector3 moved = midColliderBounds[i].center - earlyColliderBounds[i].center;
                        Assert.That(moved.magnitude, Is.GreaterThan(5f), "Falling ice collider must travel with the active hazard");
                        Assert.That(chunkRenderers[i].bounds.center, Is.EqualTo(midColliderBounds[i].center).Using(new Vector3Tolerance(0.02f)),
                            "Moving Falling ice visual must stay on its live collider (lowQuality=" + lowQuality + ")");
                        Assert.That(chunkRenderers[i].enabled, Is.True);
                    }

                    chunks.ResetRun();
                    Physics.SyncTransforms();
                    Assert.That(chunks.Body.gameObject.activeSelf, Is.False);
                }
                rig.World.Details.gameObject.SetActive(true);
            }
        }

        private sealed class Vector3Tolerance : IEqualityComparer<Vector3>
        {
            private readonly float tolerance;
            public Vector3Tolerance(float tolerance) { this.tolerance = tolerance; }
            public bool Equals(Vector3 a, Vector3 b) => (a - b).magnitude <= tolerance;
            public int GetHashCode(Vector3 v) => 0;
        }

        private static MeshFilter LOD0MeshHelper(Transform hardware)
        {
            LODGroup group = hardware.GetComponentInChildren<LODGroup>(true);
            Assert.That(group, Is.Not.Null);
            Renderer r = group.GetLODs()[0].renderers[0];
            MeshFilter mf = r.GetComponent<MeshFilter>();
            Assert.That(mf, Is.Not.Null);
            return mf;
        }

        [Test]
        public void VolcanicPlugCoversPortalPeaksAndTunnelLipCollidersAndKeepsOpening()
        {
            using (StageRig rig = BuildRig("volcanic"))
            {
                Transform plug = FindDeep(rig.Root.transform, "Volcanic Plug and lava tunnel");
                Transform hw = FindDeep(rig.Overlay.transform, "VolcanicPlug");
                AssertBoundsClose(BoundsOf(hw.gameObject), ColliderBounds(plug), 0.45f, "VolcanicPlug");
                AssertContains(BoundsOf(hw.gameObject), ColliderBounds(plug), 0.45f, "VolcanicPlug");
                Collider lip = plug.GetComponentsInChildren<Collider>(true).First(c => c.gameObject.name == "Tunnel lip");
                AssertContains(BoundsOf(hw.gameObject), lip.bounds, 0.05f, "Tunnel lip collider");
                Assert.That(lip.bounds.center.y, Is.EqualTo(45f).Within(0.05f));
                Collider west = plug.GetComponentsInChildren<Collider>(true).First(c => c.gameObject.name == "Faceted obstacle" && c.transform.parent.name == "Volcanic Plug west peak");
                Collider east = plug.GetComponentsInChildren<Collider>(true).First(c => c.gameObject.name == "Faceted obstacle" && c.transform.parent.name == "Volcanic Plug east peak");
                AssertContains(BoundsOf(hw.gameObject), west.bounds, 0.05f, "west peak collider");
                AssertContains(BoundsOf(hw.gameObject), east.bounds, 0.05f, "east peak collider");
                Assert.That(west.bounds.max.y, Is.EqualTo(96f).Within(0.1f));
                Assert.That(east.bounds.max.y, Is.EqualTo(105f).Within(0.1f));
                // Centerline route corridor (|x| < 8, 0.6 < y < 39.5) through the tunnel stays open; portal piers/lintel cover colliders.
                MeshFilter mf = LOD0MeshHelper(hw);
                foreach (Vector3 v in mf.sharedMesh.vertices)
                {
                    Vector3 local = mf.transform.TransformPoint(v);
                    Vector3 p = hw.InverseTransformPoint(local);
                    Assert.That(!(Mathf.Abs(p.x) < 8.0f && p.y > 0.6f && p.y < 39.5f), $"VolcanicPlug intrudes into central tunnel opening at local {p:F2}");
                }
                // Tunnel lip is an emissive lava element and root transform remains at legacy gate origin.
                Assert.That((hw.position - plug.position).magnitude, Is.LessThan(0.01f));
                Material[] mats = hw.GetComponentInChildren<LODGroup>(true).GetLODs()[0].renderers[0].sharedMaterials;
                Assert.That(mats.Any(m => m != null && m.name == "Volcanic_Emit_Ember"), Is.True);
            }
        }

        [Test]
        public void CargoDockCoversEveryColliderIncludingCraneBracesBeamAndOrangeContainer()
        {
            using (StageRig rig = BuildRig("megapolis"))
            {
                Transform dock = FindDeep(rig.Root.transform, "Cargo ship and gantry crane");
                Transform hw = FindDeep(rig.Overlay.transform, "CargoDock");
                Bounds hb = BoundsOf(hw.gameObject);
                AssertBoundsClose(hb, ColliderBounds(dock), 0.45f, "CargoDock");
                AssertContains(hb, ColliderBounds(dock), 0.45f, "CargoDock");
                foreach (Collider c in dock.GetComponentsInChildren<Collider>(true))
                {
                    AssertContains(hb, c.bounds, 0.45f, "CargoDock collider " + c.name);
                    Assert.That(hb.Contains(c.bounds.center), Is.True, "CargoDock center not covered for " + c.name);
                }
                // Rotated crane cross braces: sample collider centerline points against visible LOD0 triangles.
                MeshFilter mf = LOD0MeshHelper(hw);
                Vector3[] verts = mf.sharedMesh.vertices.Select(v => mf.transform.TransformPoint(v)).ToArray();
                int[] tris = mf.sharedMesh.triangles;
                foreach (Collider brace in dock.GetComponentsInChildren<Collider>(true).Where(c => c.name == "Crane cross brace"))
                {
                    foreach (float t in new[] { -0.45f, -0.2f, 0f, 0.2f, 0.45f })
                    {
                        Vector3 p = brace.transform.TransformPoint(new Vector3(0f, t, 0f));
                        float d = DistanceToMeshSurface(p, verts, tris);
                        // Collider centerline lies inside the solid 3 x 32 x 3 authored brace (distance to surface <= half thickness 1.5 m).
                        Assert.That(d, Is.LessThan(1.7f), $"Crane cross brace at {p:F1} not inside authored brace envelope (distance {d:F2} m)");
                    }
                }
                // Suspended orange container and beam center are covered.
                Collider suspended = dock.GetComponentsInChildren<Collider>(true).First(c => c.name == "Suspended orange container");
                Collider beam = dock.GetComponentsInChildren<Collider>(true).First(c => c.name == "Crane beam");
                // Solid collider center samples sit inside the authored solid boxes (distance to surface <= half thickness).
                Assert.That(DistanceToMeshSurface(suspended.bounds.center, verts, tris), Is.LessThan(3.8f), "Suspended orange container center not inside authored box");
                Assert.That(DistanceToMeshSurface(beam.bounds.center, verts, tris), Is.LessThan(3.3f), "Crane beam center not inside authored box");
                Material[] mats = mf.GetComponent<Renderer>().sharedMaterials;
                Assert.That(mats.Any(m => m != null && m.name == "Megapolis_ContainerOrange"), Is.True, "Orange container material missing");
                Assert.That(mats.Any(m => m != null && m.name == "Emit_Gold"), Is.True, "Crane warning lamp material missing");
                // Every suspended-container collider sample must lie inside the hardware LOD0 hull volume (distance to surface <= 3.8 m half depth).
                foreach (Vector3 p in new[] { suspended.bounds.center, suspended.bounds.center + Vector3.left * 5.5f, suspended.bounds.center + Vector3.right * 5.5f,
                             suspended.bounds.center + Vector3.up * 3.0f, suspended.bounds.center + Vector3.down * 3.0f })
                {
                    float d = DistanceToMeshSurface(p, verts, tris);
                    Assert.That(d, Is.LessThan(4.2f), $"Suspended orange container sample {p:F1} not inside hardware envelope (surface distance {d:F2} m)");
                }
            }
        }

        [Test]
        public void MegapolisBridgeDecksAndSkybridgesCoverPiersSpansCrownAndHangingSign()
        {
            using (StageRig rig = BuildRig("megapolis"))
            {
                for (int i = 1; i <= 6; i++)
                {
                    Transform gate = FindDeep(rig.Root.transform, "Bridge deck " + i);
                    Transform hw = FindDeep(rig.Overlay.transform, "BridgeDeck_" + i);
                    Bounds hb = BoundsOf(hw.gameObject);
                    Bounds cb = ColliderBounds(gate);
                    AssertBoundsClose(hb, cb, 0.45f, "BridgeDeck_" + i);
                    AssertContains(hb, cb, 0.45f, "BridgeDeck_" + i);
                    // Clearance opening below the overhead span stays open between piers.
                    int clearance = i == 6 ? 83 : 71;
                    var cols = gate.GetComponentsInChildren<Collider>(true);
                    Assert.That(cols.Count(c => c.name == "Solid gate pier"), Is.EqualTo(2));
                    Assert.That(cols.Any(c => c.name == "Overhead span"), Is.True);
                    MeshFilter mf = LOD0MeshHelper(hw);
                    foreach (Vector3 v in mf.sharedMesh.vertices)
                    {
                        Vector3 p = hw.InverseTransformPoint(mf.transform.TransformPoint(v));
                        if (p.y > 0.3f && p.y < clearance - 0.3f)
                            Assert.That(Mathf.Abs(p.x), Is.GreaterThan(62.0f), $"BridgeDeck_{i} geometry intrudes into {clearance} m clearance opening at {p:F2}");
                    }
                    if (i == 6)
                    {
                        Collider crown = cols.First(c => c.name == "Final bridge crown");
                        AssertContains(hb, crown.bounds, 0.05f, "Final bridge crown");
                        Assert.That(crown.bounds.max.y, Is.EqualTo(115f).Within(0.1f));
                        Material[] mats = mf.GetComponent<Renderer>().sharedMaterials;
                        Assert.That(mats.Any(m => m != null && m.name == "Emit_Gold"), Is.True, "Final bridge gold arch light material missing");
                        // Hardware covers the non-solid Final arch light helper location (0,99,-11) inside the gate envelope.
                        AssertContains(hb, new Bounds(gate.TransformPoint(new Vector3(0f, 99f, -11f)), new Vector3(23f, 2f, 2f)), 0.45f, "Final arch light helper location");
                    }
                }
                foreach (string name in new[] { "Finance skybridge", "Downtown skybridge" })
                {
                    Transform gate = FindDeep(rig.Root.transform, name);
                    string hwName = name == "Finance skybridge" ? "FinanceSkybridge" : "DowntownSkybridge";
                    Transform hw = FindDeep(rig.Overlay.transform, hwName);
                    Bounds hb = BoundsOf(hw.gameObject);
                    AssertBoundsClose(hb, ColliderBounds(gate), 0.45f, hwName);
                    AssertContains(hb, ColliderBounds(gate), 0.45f, hwName);
                    if (hwName == "DowntownSkybridge")
                    {
                        Collider sign = gate.GetComponentsInChildren<Collider>(true).First(c => c.name == "Downtown hanging cyan sign");
                        AssertContains(hb, sign.bounds, 0.05f, "Downtown hanging cyan sign collider");
                        MeshFilter signMesh = LOD0MeshHelper(hw);
                        Vector3[] signVerts = signMesh.sharedMesh.vertices.Select(v => signMesh.transform.TransformPoint(v)).ToArray();
                        int[] signTris = signMesh.sharedMesh.triangles;
                        foreach (Vector3 p in new[] { sign.bounds.center, sign.bounds.center + Vector3.left * 7f, sign.bounds.center + Vector3.right * 7f, sign.bounds.center + Vector3.up * 1.1f, sign.bounds.center + Vector3.down * 1.1f })
                            Assert.That(DistanceToMeshSurface(p, signVerts, signTris), Is.LessThan(1.35f), $"Cyan sign collider sample {p:F1} not covered by authored sign box");
                        Material[] mats = signMesh.GetComponent<Renderer>().sharedMaterials;
                        Assert.That(mats.Any(m => m != null && m.name == "Megapolis_Emit_Cool"), Is.True, "Cyan sign/glazing material missing");
                    }
                }
            }
        }

        [Test]
        public void MegapolisSkylineDistrictsCoverQuayTowerCollidersAndAreDistinct()
        {
            using (StageRig rig = BuildRig("megapolis"))
            {
                var names = new[] { "Downtown hero tower", "Skyline cluster 1", "Skyline cluster 3", "Skyline cluster 4", "Skyline cluster 5" };
                var prefabMeshes = new HashSet<string>();
                int placed = 0;
                foreach (string legacyName in names)
                {
                    foreach (Transform src in FindAll(rig.Root.transform, legacyName))
                    {
                        if (src.GetComponentInChildren<Collider>(true) == null) continue;
                        string prefix = "Skyline_" + legacyName.Replace(' ', '_') + "_";
                        Transform hw = rig.Overlay.transform.Cast<Transform>().FirstOrDefault(t => t.name.StartsWith(prefix, StringComparison.Ordinal) && (t.position - src.position).magnitude < 0.01f);
                        Assert.That(hw, Is.Not.Null, "Missing hardware placement for " + legacyName + " at " + src.position);
                        Bounds hb = BoundsOf(hw.gameObject);
                        Bounds cb = ColliderBounds(src);
                        AssertBoundsClose(hb, cb, 0.45f, legacyName + " @" + src.position.z);
                        AssertContains(hb, cb, 0.45f, legacyName + " @" + src.position.z);
                        Assert.That(cb.min.y, Is.EqualTo(-3.5f).Within(0.05f));
                        placed++;
                        foreach (MeshFilter mf in hw.GetComponentsInChildren<MeshFilter>(true))
                            prefabMeshes.Add(mf.sharedMesh.name.Split('_')[0]);
                    }
                }
                Assert.That(placed, Is.EqualTo(10), "10 skyline district placements expected (5 modules x 2 sides)");
                Assert.That(prefabMeshes.Count, Is.GreaterThanOrEqualTo(5), "5 distinct authored district prefabs expected");
            }
        }

        // ------------------------------------------------------------------ moving hazards
        [Test]
        public void VolcanicGeysersSyncHardwareToLegacyBodiesAtBothEndpoints()
        {
            using (StageRig rig = BuildRig("volcanic"))
            {
                var geysers = rig.World.Hazards.Where(h => h.name == "Lava geyser").OrderBy(h => h.transform.position.z).ToList();
                Assert.That(geysers.Count, Is.EqualTo(3));
                Assert.That(geysers[0].transform.position.z, Is.EqualTo(1370f).Within(0.1f));
                Assert.That(geysers[1].transform.position.z, Is.EqualTo(2775f).Within(0.1f));
                Assert.That(geysers[2].transform.position.z, Is.EqualTo(3880f).Within(0.1f));
                for (int i = 0; i < geysers.Count; i++)
                {
                    CourseHazard hazard = geysers[i];
                    Assert.That(hazard.ActiveSeconds, Is.EqualTo(2.1f).Within(0.001f), "geyser active timing must stay 2.1 s");
                    Assert.That(hazard.Period, Is.EqualTo(6f).Within(0.001f));
                    Assert.That(hazard.From.y, Is.EqualTo(-17f).Within(0.01f));
                    Assert.That(hazard.To.y, Is.EqualTo(54f).Within(0.01f));
                    Transform hw = FindDeep(hazard.Body, "GeyserPlume_" + (i + 1));
                    Assert.That(hw, Is.Not.Null, "Geyser plume hardware must be reparented under legacy hazard.Body");
                    Assert.That(hw.GetComponentInChildren<Collider>(true), Is.Null, "moving hazard hardware must be collider-free");
                    // Legacy collider remains on the moving body.
                    MeshCollider legacyPlume = hazard.Body.GetComponentsInChildren<MeshCollider>(true).FirstOrDefault(c => c.gameObject.name == "Erupting lava plume");
                    Assert.That(legacyPlume, Is.Not.Null, "legacy moving geyser collider must remain on Body");
                    // Warning telegraph renderers remain visible/not disabled.
                    Renderer[] warningRenderers = hazard.Warning.GetComponentsInChildren<Renderer>(true);
                    Assert.That(warningRenderers.Length, Is.EqualTo(12));
                    Assert.That(warningRenderers.All(r => r.enabled), Is.True, "geyser pressure ring warning dashes must stay visible");
                    // Hardware bounds cover the legacy collider bounds at both motion endpoints.
                    foreach (float endpointY in new[] { hazard.From.y, hazard.To.y })
                    {
                        hazard.Body.gameObject.SetActive(true);
                        hazard.Body.localPosition = new Vector3(hazard.From.x, endpointY, 0f);
                        Physics.SyncTransforms();
                        Bounds cb = ColliderBounds(hazard.Body);
                        Bounds hb = BoundsOf(hw.gameObject);
                        AssertBoundsClose(hb, cb, 0.35f, $"Geyser {i + 1} endpoint y={endpointY}");
                        AssertContains(hb, cb, 0.35f, $"Geyser {i + 1} endpoint y={endpointY}");
                    }
                    hazard.ResetRun();
                    Assert.That(hazard.Body.gameObject.activeSelf, Is.False, "geyser body resets inactive");
                    // Static vent ring hardware exists at the hazard base (outside Body).
                    Vector3 ventBase = hazard.transform.position + new Vector3(hazard.From.x, 0f, 0f);
                    Transform vent = rig.Overlay.transform.Cast<Transform>().FirstOrDefault(t => t.name == "GeyserVent_" + (i + 1));
                    Assert.That(vent, Is.Not.Null);
                    Assert.That((new Vector2(vent.position.x - ventBase.x, vent.position.z - ventBase.z)).magnitude, Is.LessThan(0.1f));
                }
            }
        }

        [Test]
        public void MegapolisAirshipAndMaglevSyncHardwareAndCoverCollidersAtBothEndpoints()
        {
            using (StageRig rig = BuildRig("megapolis"))
            {
                foreach (string hazardName in new[] { "Cargo airship", "Maglev train" })
                {
                    CourseHazard hazard = rig.World.Hazards.FirstOrDefault(h => h.name == hazardName);
                    Assert.That(hazard, Is.Not.Null, "Missing legacy hazard " + hazardName);
                    Transform hw = hazard.Body.Cast<Transform>().FirstOrDefault(t => t.name == (hazardName == "Cargo airship" ? "CargoAirship" : "MaglevTrain"));
                    Assert.That(hw, Is.Not.Null, "Moving hardware visual must be attached under legacy Body for " + hazardName);
                    Assert.That(hw.GetComponentInChildren<Collider>(true), Is.Null, "moving hazard hardware must be collider-free");
                    Assert.That(hazard.Warning.GetComponentsInChildren<Renderer>(true).Length, Is.EqualTo(12));
                    Assert.That(hazard.Warning.GetComponentsInChildren<Renderer>(true).All(r => r.enabled), Is.True, "warning dashes must remain visible");
                    if (hazardName == "Cargo airship")
                    {
                        Assert.That(hazard.ActiveSeconds, Is.EqualTo(4f).Within(0.001f));
                        Assert.That(hazard.Offset, Is.EqualTo(1.1f).Within(0.001f));
                        Assert.That(hazard.From, Is.EqualTo(new Vector3(-115, 79, 0)));
                        Assert.That(hazard.To, Is.EqualTo(new Vector3(115, 79, 0)));
                    }
                    else
                    {
                        Assert.That(hazard.ActiveSeconds, Is.EqualTo(2.1f).Within(0.001f));
                        Assert.That(hazard.Offset, Is.EqualTo(2.1f).Within(0.001f));
                        Assert.That(hazard.From, Is.EqualTo(new Vector3(-141, 87, 0)));
                        Assert.That(hazard.To, Is.EqualTo(new Vector3(142, 87, 0)));
                    }
                    foreach (Vector3 endpoint in new[] { hazard.From, hazard.To })
                    {
                        hazard.Body.gameObject.SetActive(true);
                        hazard.Body.localPosition = endpoint;
                        Physics.SyncTransforms();
                        Bounds cb = ColliderBounds(hazard.Body);
                        Bounds hb = BoundsOf(hw.gameObject);
                        AssertBoundsClose(hb, cb, 0.35f, hazardName + " endpoint " + endpoint);
                        AssertContains(hb, cb, 0.35f, hazardName + " endpoint " + endpoint);
                    }
                    // Colliders stay on the legacy Body (legacy visual renderers hidden, colliders intact).
                    Collider[] legacyBodyColliders = hazard.Body.GetComponentsInChildren<Collider>(true);
                    Assert.That(legacyBodyColliders.Length, Is.EqualTo(hazardName == "Cargo airship" ? 3 : 2), hazardName + " legacy collider count changed");
                    Assert.That(legacyBodyColliders.All(c => c.enabled && c.gameObject.activeInHierarchy), Is.True);
                    Material[] mats = LOD0MeshHelper(hw).GetComponent<Renderer>().sharedMaterials;
                    Assert.That(mats.Any(m => m != null && m.name == "Megapolis_ContainerOrange"), Is.True, hazardName + " orange tail/cab material missing");
                }
                // Airship orange tail and maglev cab sit on the expected asymmetric local side (-X tail, +X cab).
                CourseHazard airship = rig.World.Hazards.First(h => h.name == "Cargo airship");
                CourseHazard maglev = rig.World.Hazards.First(h => h.name == "Maglev train");
                Collider airTail = airship.Body.GetComponentsInChildren<Collider>(true).First(c => c.gameObject.name == "Orange tail");
                Collider cab = maglev.Body.GetComponentsInChildren<Collider>(true).First(c => c.gameObject.name == "Orange driving cab");
                Assert.That(airship.Body.InverseTransformPoint(airTail.bounds.center).x, Is.LessThan(-18f), "Airship orange tail must sit on Body-local -X side");
                Assert.That(maglev.Body.InverseTransformPoint(cab.bounds.center).x, Is.GreaterThan(20f), "Maglev driving cab must sit on Body-local +X side");
                MeshFilter airMesh = LOD0MeshHelper(FindDeep(airship.Body, "CargoAirship"));
                Vector3[] airLocal = airMesh.sharedMesh.vertices.Select(v => airMesh.transform.TransformPoint(v)).Select(p => airship.Body.InverseTransformPoint(p)).ToArray();
                // Check the orange tail region contains authored hardware vertices (converted into legacy Body local space).
                Bounds tailLocal = new Bounds(airship.Body.InverseTransformPoint(airTail.bounds.center), airTail.bounds.size);
                Assert.That(airLocal.Count(p => tailLocal.Contains(p)), Is.GreaterThan(20), "Airship orange tail region has no visible hardware");
                MeshFilter magMesh = LOD0MeshHelper(FindDeep(maglev.Body, "MaglevTrain"));
                Vector3[] magLocal = magMesh.sharedMesh.vertices.Select(v => magMesh.transform.TransformPoint(v)).Select(p => maglev.Body.InverseTransformPoint(p)).ToArray();
                Bounds cabLocal = new Bounds(maglev.Body.InverseTransformPoint(cab.bounds.center), cab.bounds.size);
                Assert.That(cabLocal.center.x, Is.GreaterThan(20f), "Driving cab collider must stay on +X side");
                Assert.That(magLocal.Count(p => cabLocal.Contains(p)), Is.GreaterThan(100), "Maglev orange driving cab +X region has no visible hardware");
                // Cab region vertices must be on +X (no Blender +X/-X mirror swap).
                Assert.That(magLocal.Where(p => p.x > 23f).Min(p => p.x), Is.GreaterThan(20f));
            }
        }

        // ------------------------------------------------------------------ assets, budgets, wiring
        [Test]
        public void Phase3PrefabsMeetBudgetsLodsMaterialsShadowsAndAreColliderFree()
        {
            var hero = new HashSet<string>();
            var mid = new HashSet<string>();
            var repeat = new HashSet<string>();
            string[] allNames =
            {
                "IceNeedle_A","IceNeedle_B","IceNeedle_C","IcebergSlalom_A","IcebergSlalom_B","IcebergSlalom_C","CalvingArch","TwinBerg_A","TwinBerg_B",
                "IceCliff_A","IceCliff_B","LaunchOperations","RadarArray","LookoutTower","BaseProps",
                "BasaltArch_1","BasaltArch_2","BasaltArch_3","BasaltArch_4","BasaltArch_5","VolcanicPlug","BasaltCliff_A","BasaltCliff_B",
                "VolcanicLaunchOperations","VolcanicRadarArray","VolcanicLookoutTower","VolcanicBaseProps",
                "CargoDock","DowntownHeroTower","SkylineCluster1","SkylineCluster3","SkylineCluster4","SkylineCluster5","FinanceSkybridge","DowntownSkybridge","CargoAirship","MaglevTrain",
                "CityQuay","CityTower_A","CityTower_B","CityLaunchOperations","CityRadarArray","CityLookoutTower","CityBaseProps",
            };
            foreach (string n in allNames) hero.Add(n);
            foreach (string n in new[] { "FrozenTrawler", "BasaltTooth_1", "BasaltTooth_2", "BasaltTooth_3", "BasaltTooth_4", "BasaltTooth_5", "BridgeDeck_1", "BridgeDeck_2", "BridgeDeck_3", "BridgeDeck_4", "BridgeDeck_5", "BridgeDeck_6" }) mid.Add(n);
            foreach (string n in new[] { "GuideBuoy", "ChannelBeacon", "GeyserPlume", "GeyserVent" }) repeat.Add(n);
            int checkedPrefabs = 0;
            foreach (StageInfo stage in Stages.Values)
            {
                string root = "Assets/Game/Content/Hardware/" + stage.Title + "/Prefabs/World";
                string[] guids = AssetDatabase.FindAssets("t:Prefab", new[] { root });
                Assert.That(guids.Length, Is.GreaterThanOrEqualTo(18), stage.Title + " prefabs missing");
                foreach (string guid in guids)
                {
                    string path = AssetDatabase.GUIDToAssetPath(guid);
                    GameObject prefab = AssetDatabase.LoadAssetAtPath<GameObject>(path);
                    string model = Path.GetFileNameWithoutExtension(path);
                    // Phase 4 adds the pickup wrapper Prefabs/World/CashCore.prefab to the same stage folder; it
                    // follows the pickup budget (2 LODs, 3 material slots, 8000/1500 tris) and is verified by
                    // Phase4HardwareTests, not the Phase 3 world landmark budget table.
                    if (model == "CashCore") continue;
                    Assert.That(prefab, Is.Not.Null, path);
                    Assert.That(prefab.GetComponentsInChildren<Collider>(true), Is.Empty, model + " must be collider-free");
                    LODGroup group = prefab.GetComponentInChildren<LODGroup>(true);
                    Assert.That(group, Is.Not.Null, model + " missing LODGroup");
                    LOD[] lods = group.GetLODs();
                    int expectedLods = hero.Contains(model) ? 3 : 2;
                    Assert.That(lods.Length, Is.EqualTo(expectedLods), model + " LOD count");
                    int[] triBudget = hero.Contains(model) ? new[] { 45000, 12000, 3000 } : mid.Contains(model) ? new[] { 20000, 5000 } : new[] { 8000, 2000 };
                    int maxSlots = hero.Contains(model) ? 4 : mid.Contains(model) ? 3 : 2;
                    int shadowMax = repeat.Contains(model) ? 0 : 1;
                    int[] tris = new int[lods.Length];
                    for (int l = 0; l < lods.Length; l++)
                    {
                        foreach (Renderer r in lods[l].renderers)
                        {
                            MeshFilter mf = r.GetComponent<MeshFilter>();
                            Assert.That(mf, Is.Not.Null, model + " LOD" + l + " missing MeshFilter");
                            Mesh mesh = mf.sharedMesh;
                            Assert.That(mesh, Is.Not.Null, model + " LOD" + l + " missing mesh");
                            Assert.That(mesh.name.StartsWith("Generated_") || mesh.name.Contains("UV Box"), Is.False, model + " uses legacy mesh " + mesh.name);
                            int t = 0;
                            for (int s = 0; s < mesh.subMeshCount; s++) t += (int)(mesh.GetIndexCount(s) / 3);
                            tris[l] += t;
                            Assert.That(r.sharedMaterials.Length, Is.LessThanOrEqualTo(maxSlots), model + " LOD" + l + " slots exceed budget");
                            foreach (Material m in r.sharedMaterials)
                            {
                                Assert.That(m, Is.Not.Null, model + " null material");
                                Assert.That(stage.AllowedMaterials.Contains(m.name), Is.True, model + " unexpected material " + m.name);
                            }
                            bool shouldCast = l <= shadowMax;
                            Assert.That(r.shadowCastingMode != ShadowCastingMode.Off, Is.EqualTo(shouldCast), model + " LOD" + l + " shadow policy mismatch");
                        }
                        Assert.That(tris[l], Is.LessThanOrEqualTo(triBudget[l]), model + " LOD" + l + " tris exceed budget");
                    }
                    for (int l = 1; l < tris.Length; l++) Assert.That(tris[l], Is.LessThanOrEqualTo(tris[l - 1]), model + " LOD" + l + " should not increase over LOD" + (l - 1));
                    checkedPrefabs++;
                }
            }
            Assert.That(checkedPrefabs, Is.EqualTo(60), "60 Phase 3 world prefabs expected");
        }

        [Test]
        public void Phase3AudioThumbnailsAndFxArtifactsAreWiredIntoStagesAndCatalog()
        {
            var expected = new Dictionary<string, (string audio, string thumb, string id, string ambience)>
            {
                ["arctic"] = ("Assets/Game/Levels/Stage02_ArcticHarbor/Stage02_ArcticHarbor_Config.asset", "Assets/Game/GeneratedCore/Thumbnails/Stage02_ArcticHarbor.png", "Stage02_ArcticHarbor", "ambience_arctic_harbor.wav"),
                ["volcanic"] = ("Assets/Game/Levels/Stage03_VolcanicCanyon/Stage03_VolcanicCanyon_Config.asset", "Assets/Game/GeneratedCore/Thumbnails/Stage03_VolcanicCanyon.png", "Stage03_VolcanicCanyon", "ambience_volcanic_canyon.wav"),
                ["megapolis"] = ("Assets/Game/Levels/Stage04_MegapolisAtoll/Stage04_MegapolisAtoll_Config.asset", "Assets/Game/GeneratedCore/Thumbnails/Stage04_MegapolisAtoll.png", "Stage04_MegapolisAtoll", "ambience_megapolis_atoll.wav"),
            };
            StageCatalog catalog = AssetDatabase.LoadAssetAtPath<StageCatalog>("Assets/Game/GeneratedCore/StageCatalog.asset");
            Assert.That(catalog, Is.Not.Null);
            int index = 1;
            foreach (var pair in expected)
            {
                StageInfo stage = Stages[pair.Key];
                StageDefinition cfg = AssetDatabase.LoadAssetAtPath<StageDefinition>(pair.Value.audio);
                Assert.That(cfg, Is.Not.Null, pair.Key + " config missing");
                Assert.That(cfg.AmbientLoop, Is.Not.Null, pair.Key + " AmbientLoop not assigned");
                Assert.That(cfg.AmbientLoop.name, Is.EqualTo(Path.GetFileNameWithoutExtension(pair.Value.ambience)), pair.Key + " AmbientLoop clip mismatch");
                Assert.That(AssetDatabase.GetAssetPath(cfg.AmbientLoop), Is.EqualTo("Assets/Game/Content/Hardware/" + stage.Title + "/Audio/" + pair.Value.ambience));
                Assert.That(cfg.VictoryCue, Is.Not.Null, pair.Key + " VictoryCue must be preserved");
                Assert.That(cfg.VictoryCue, Is.Not.SameAs(cfg.AmbientLoop));
                Assert.That(cfg.EnvironmentHardware, Is.Not.Null, pair.Key + " EnvironmentHardware missing");
                Assert.That(cfg.EnvironmentHardware.GetComponent<StageHardwarePresenter>(), Is.Not.Null);
                Assert.That(cfg.EnvironmentHardware.GetComponentsInChildren<Collider>(true), Is.Empty);
                // Thumbnail live asset + dimensions + StageCatalog reference.
                Assert.That(File.Exists(Path.Combine(Application.dataPath, "..", pair.Value.thumb)), Is.True, pair.Value.thumb + " missing");
                byte[] png = File.ReadAllBytes(Path.Combine(Application.dataPath, "..", pair.Value.thumb));
                int w = (png[16] << 24) | (png[17] << 16) | (png[18] << 8) | png[19];
                int h = (png[20] << 24) | (png[21] << 16) | (png[22] << 8) | png[23];
                Assert.That(w, Is.EqualTo(1280));
                Assert.That(h, Is.EqualTo(720));
                Assert.That(catalog.Stages.Length, Is.GreaterThan(index));
                Assert.That(catalog.Stages[index].Id, Is.EqualTo(pair.Value.id));
                Assert.That(catalog.Stages[index].Thumbnail, Is.Not.Null, pair.Key + " StageCatalog thumbnail null");
                Assert.That(AssetDatabase.GetAssetPath(catalog.Stages[index].Thumbnail), Is.EqualTo(pair.Value.thumb), "StageCatalog thumbnail must point to the Phase 3 render");
                // Authored preview copy exists in phase3 docs.
                Assert.That(File.Exists(Path.Combine(Application.dataPath, "..", "docs/real-hardware/phase3/preview-" + pair.Key + "-thumbnail.png")), Is.True);
                index++;
            }
            // Six authored hazard FX textures are original 256 px Resources/Vfx assets loaded by FlightEffects.
            foreach (string tex in new[] { "Vfx/IceCrack", "Vfx/IceDust", "Vfx/IceSpray", "Vfx/GeyserSteam", "Vfx/GeyserLava", "Vfx/GeyserEmber" })
            {
                Texture2D t = Resources.Load<Texture2D>(tex);
                Assert.That(t, Is.Not.Null, "Missing Phase 3 VFX texture " + tex);
                Assert.That(t.width, Is.EqualTo(256));
                Assert.That(t.height, Is.EqualTo(256));
            }
            string flightFx = File.ReadAllText(Path.Combine(Application.dataPath, "Game/Core/FlightEffects.cs"));
            foreach (string token in new[] { "Vfx/IceCrack", "Vfx/IceDust", "Vfx/IceSpray", "Vfx/GeyserSteam", "Vfx/GeyserLava", "Vfx/GeyserEmber", "CalvingBurst", "GeyserBurst" })
                Assert.That(flightFx.Contains(token), Is.True, "FlightEffects missing " + token);
            string presenter = File.ReadAllText(Path.Combine(Application.dataPath, "Game/Core/StageHardwarePresenter.cs"));
            Assert.That(presenter.Contains("Calving chunks") && presenter.Contains("Lava geyser"), Is.True, "Presenter must trigger hazard FX on legacy hazard active phase");
            Assert.That(presenter.Contains("ToDetails::") && presenter.Contains("MoveToBody::"), Is.True);
        }
    }
}
