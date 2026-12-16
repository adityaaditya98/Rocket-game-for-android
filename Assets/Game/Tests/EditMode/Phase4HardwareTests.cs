using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.RegularExpressions;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace RocketGame.Tests
{
    /// <summary>Phase 4 contracts: three authored Bonus Cash Core pickup variants (Arctic Harbor / Volcanic Canyon /
    /// Megapolis Atoll), overlay/presenter integration replacing legacy Cash Core visuals without touching the legacy
    /// world.CashCore transform or pickup radius/collection rules, and the shared original pickup chime
    /// (audio.ui_pickup) wired into all four stage configs + fired once per Cash Core collection.</summary>
    public sealed class Phase4HardwareTests
    {
        private const string PickupWav = "Assets/Game/Content/Hardware/Shared/Audio/ui_pickup.wav";
        private const string ManifestPath = "docs/real-hardware/manifest.draft.json";
        private const string CatalogPath = "Assets/Game/GeneratedCore/StageCatalog.asset";

        private sealed class StageInfo
        {
            public string Key, Title, Config, LegacyEnv, Prefab, Overlay, Entry;
            public int StageId;
            public string[] AllowedMaterials;
        }

        private static readonly Dictionary<string, StageInfo> Stages = new Dictionary<string, StageInfo>
        {
            ["arctic"] = new StageInfo
            {
                Key = "arctic", Title = "Arctic", StageId = 1, Entry = "pickup.cash_core.arctic_harbor",
                Config = "Assets/Game/Levels/Stage02_ArcticHarbor/Stage02_ArcticHarbor_Config.asset",
                LegacyEnv = "Assets/Game/Levels/Stage02_ArcticHarbor/Prefabs/Generated_Environment.prefab",
                Prefab = "Assets/Game/Content/Hardware/Arctic/Prefabs/World/CashCore.prefab",
                Overlay = "Assets/Game/Content/Hardware/Arctic/Prefabs/Environment/ArcticHardwareOverlay.prefab",
                AllowedMaterials = new[] { "Core_Dark", "Core_Emit", "Core_Gold" },
            },
            ["volcanic"] = new StageInfo
            {
                Key = "volcanic", Title = "Volcanic", StageId = 2, Entry = "pickup.cash_core.volcanic_canyon",
                Config = "Assets/Game/Levels/Stage03_VolcanicCanyon/Stage03_VolcanicCanyon_Config.asset",
                LegacyEnv = "Assets/Game/Levels/Stage03_VolcanicCanyon/Prefabs/Generated_Environment.prefab",
                Prefab = "Assets/Game/Content/Hardware/Volcanic/Prefabs/World/CashCore.prefab",
                Overlay = "Assets/Game/Content/Hardware/Volcanic/Prefabs/Environment/VolcanicHardwareOverlay.prefab",
                AllowedMaterials = new[] { "Core_Dark", "Core_Emit", "Core_Gold" },
            },
            ["megapolis"] = new StageInfo
            {
                Key = "megapolis", Title = "Megapolis", StageId = 3, Entry = "pickup.cash_core.megapolis_atoll",
                Config = "Assets/Game/Levels/Stage04_MegapolisAtoll/Stage04_MegapolisAtoll_Config.asset",
                LegacyEnv = "Assets/Game/Levels/Stage04_MegapolisAtoll/Prefabs/Generated_Environment.prefab",
                Prefab = "Assets/Game/Content/Hardware/Megapolis/Prefabs/World/CashCore.prefab",
                Overlay = "Assets/Game/Content/Hardware/Megapolis/Prefabs/Environment/MegapolisHardwareOverlay.prefab",
                AllowedMaterials = new[] { "Core_Dark", "Core_Emit", "Core_Gold" },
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

        private static Bounds RendererBounds(GameObject go)
        {
            Renderer[] rs = go.GetComponentsInChildren<Renderer>(true);
            Assert.That(rs.Length, Is.GreaterThan(0), go.name + " has no renderers");
            Bounds b = rs[0].bounds;
            for (int i = 1; i < rs.Length; i++) b.Encapsulate(rs[i].bounds);
            return b;
        }

        private static int MeshTriangles(Renderer r)
        {
            MeshFilter mf = r.GetComponent<MeshFilter>();
            Assert.That(mf, Is.Not.Null, r.name + " missing MeshFilter");
            Assert.That(mf.sharedMesh, Is.Not.Null, r.name + " missing mesh");
            Assert.That(mf.sharedMesh.isReadable, Is.True, r.name + " mesh should be readable for editor tests");
            return mf.sharedMesh.triangles.Length / 3;
        }

        private static string ProjectFile(string relative) =>
            Path.GetFullPath(Path.Combine(Application.dataPath, "..", relative));

        private sealed class Rig : IDisposable
        {
            public StageDefinition Config;
            public GameObject Root;
            public StageWorld World;
            public GameObject Overlay;
            public StageHardwarePresenter Presenter;
            public Bounds LegacyCoreBounds;
            public Renderer[] LegacyCoreRenderers;
            public Vector3 LegacyPosition, LegacyScale, LegacyEuler;
            public void Dispose()
            {
                if (Root != null) UnityEngine.Object.DestroyImmediate(Root);
            }
        }

        private static Rig BuildRig(string key)
        {
            StageInfo info = Stages[key];
            var rig = new Rig();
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
            Physics.SyncTransforms();

            Assert.That(rig.World.CashCore, Is.Not.Null, "legacy world.CashCore missing");
            rig.LegacyPosition = rig.World.CashCore.position;
            rig.LegacyScale = rig.World.CashCore.localScale;
            rig.LegacyEuler = rig.World.CashCore.eulerAngles;
            rig.LegacyCoreRenderers = rig.World.CashCore.GetComponentsInChildren<Renderer>(true);
            Assert.That(rig.LegacyCoreRenderers.Length, Is.GreaterThanOrEqualTo(9), "legacy reward glow hierarchy expected");
            Bounds? legacyBounds = null;
            foreach (Renderer r in rig.LegacyCoreRenderers)
            {
                if (!legacyBounds.HasValue) legacyBounds = r.bounds;
                else { Bounds b = legacyBounds.Value; b.Encapsulate(r.bounds); legacyBounds = b; }
            }
            rig.LegacyCoreBounds = legacyBounds.Value;

            rig.Overlay = UnityEngine.Object.Instantiate(rig.Config.EnvironmentHardware, rig.World.transform);
            rig.Overlay.transform.localPosition = Vector3.zero;
            rig.Overlay.transform.localRotation = Quaternion.identity;
            rig.Overlay.transform.localScale = Vector3.one;
            rig.Presenter = rig.Overlay.GetComponent<StageHardwarePresenter>();
            Assert.That(rig.Presenter, Is.Not.Null);
            rig.Presenter.Apply();
            Physics.SyncTransforms();
            return rig;
        }

        // ------------------------------------------------------------------ prefab budget / family contracts
        [TestCase("arctic")]
        [TestCase("volcanic")]
        [TestCase("megapolis")]
        public void CashCorePrefabMeetsPickupBudgetFamilyAndEnvelope(string key)
        {
            StageInfo info = Stages[key];
            GameObject prefab = AssetDatabase.LoadAssetAtPath<GameObject>(info.Prefab);
            Assert.That(prefab, Is.Not.Null, "Missing Phase 4 CashCore prefab: " + info.Prefab);
            GameObject inst = UnityEngine.Object.Instantiate(prefab);
            try
            {
                LODGroup group = inst.GetComponent<LODGroup>();
                Assert.That(group, Is.Not.Null, info.Key + " CashCore missing LODGroup on root");
                LOD[] lods = group.GetLODs();
                Assert.That(lods.Length, Is.EqualTo(2), info.Key + " CashCore must have exactly 2 LODs (pickup budget lods=2)");
                Assert.That(inst.GetComponentsInChildren<Collider>(true), Is.Empty, info.Key + " CashCore must be collider-free");

                Renderer[] allRenderers = inst.GetComponentsInChildren<Renderer>(true);
                Assert.That(allRenderers.Length, Is.EqualTo(2), info.Key + " CashCore should contain LOD0 + LOD1 renderers");
                int[] tris = new int[2];
                var allMaterialNames = new HashSet<string>();
                for (int lod = 0; lod < 2; lod++)
                {
                    Assert.That(lods[lod].renderers.Length, Is.GreaterThan(0), info.Key + " LOD" + lod + " has no renderers");
                    int lodTris = 0;
                    foreach (Renderer r in lods[lod].renderers)
                    {
                        Assert.That(r, Is.Not.Null);
                        Assert.That(r.name, Is.EqualTo("Model_LOD" + lod), info.Key + " unexpected LOD renderer name " + r.name);
                        MeshFilter mf = r.GetComponent<MeshFilter>();
                        Assert.That(mf, Is.Not.Null);
                        Assert.That(mf.sharedMesh, Is.Not.Null);
                        string meshAssetPath = AssetDatabase.GetAssetPath(mf.sharedMesh);
                        Assert.That(meshAssetPath.StartsWith("Assets/Game/Content/Hardware/" + info.Title + "/Models/"), Is.True,
                            info.Key + " CashCore mesh must come from the stage authored FBX, not a primitive/legacy mesh: " + mf.sharedMesh.name + " (" + meshAssetPath + ")");
                        Assert.That(meshAssetPath.EndsWith(".fbx"), Is.True);
                        Assert.That(mf.sharedMesh.name.Contains("UV Box") || mf.sharedMesh.name.StartsWith("Generated_"), Is.False,
                            info.Key + " legacy mesh name: " + mf.sharedMesh.name);
                        Assert.That(mf.sharedMesh.name, Is.Not.Contains("Cube").And.Not.Contains("Sphere").And.Not.Contains("Cylinder").And.Not.Contains("Quad").And.Not.Contains("Plane"));
                        Material[] mats = r.sharedMaterials;
                        Assert.That(mats.Length, Is.InRange(1, 3), info.Key + " LOD" + lod + " material slots must be <= 3");
                        foreach (Material m in mats)
                        {
                            Assert.That(m, Is.Not.Null, info.Key + " null material slot");
                            Assert.That(info.AllowedMaterials.Contains(m.name), Is.True, info.Key + " unexpected CashCore material " + m.name);
                            string matPath = AssetDatabase.GetAssetPath(m);
                            Assert.That(matPath.StartsWith("Assets/Game/Content/Hardware/" + info.Title + "/Materials/"), Is.True,
                                info.Key + " CashCore materials must be stage-local authored assets: " + matPath);
                            allMaterialNames.Add(m.name);
                        }
                        // Pickup shadow_lod_max = 0 (manifest convention / Desert CashCore precedent): LOD1+ off.
                        if (lod > 0)
                            Assert.That(r.shadowCastingMode, Is.EqualTo(ShadowCastingMode.Off), info.Key + " LOD" + lod + " must not cast shadows");
                        Assert.That(r.GetComponent<Collider>(), Is.Null);
                        lodTris += MeshTriangles(r);
                    }
                    tris[lod] = lodTris;
                }
                Assert.That(tris[0], Is.InRange(500, 8000), info.Key + " CashCore LOD0 triangles must be <= 8000");
                Assert.That(tris[1], Is.InRange(100, 1500), info.Key + " CashCore LOD1 triangles must be <= 1500");
                Assert.That(tris[1], Is.LessThan(tris[0]), info.Key + " LOD1 must be genuinely lighter");
                Assert.That(allMaterialNames.Count, Is.EqualTo(3), info.Key + " CashCore should use its 3-slot palette");
                CollectionAssert.AreEquivalent(info.AllowedMaterials, allMaterialNames, info.Key + " CashCore material palette");
                // Emissive Core_Emit must be colored (not clipped white) and use URP/Lit.
                Material emit = AssetDatabase.LoadAssetAtPath<Material>("Assets/Game/Content/Hardware/" + info.Title + "/Materials/Core_Emit.mat");
                Assert.That(emit, Is.Not.Null, info.Key + " Core_Emit material missing");
                Assert.That(emit.shader.name, Is.EqualTo("Universal Render Pipeline/Lit"));
                Assert.That(emit.IsKeywordEnabled("_EMISSION"), Is.True, info.Key + " Core_Emit must enable emission");
                Color emission = emit.GetColor("_EmissionColor");
                Assert.That(emission.maxColorComponent, Is.GreaterThan(0.5f), info.Key + " Core_Emit emission too weak");
                Assert.That(emission.maxColorComponent, Is.LessThan(8f), info.Key + " Core_Emit emission should stay colored, not clip white under bloom");
                Assert.That(emission.maxColorComponent - Mathf.Min(emission.r, Mathf.Min(emission.g, emission.b)), Is.GreaterThan(0.1f), info.Key + " Core_Emit emission should be chromatic");

                // Collectible envelope ~4x4x4 m incl. ring (raw prefab bounds), centered on its origin.
                Bounds bounds = RendererBounds(inst);
                Assert.That(bounds.center.magnitude, Is.LessThan(0.08f), info.Key + " CashCore prefab should be centered on its origin: " + bounds.center);
                Assert.That(bounds.size.x, Is.InRange(3.2f, 4.4f), info.Key + " CashCore width envelope");
                Assert.That(bounds.size.y, Is.InRange(3.2f, 4.4f), info.Key + " CashCore height envelope");
                Assert.That(bounds.size.z, Is.InRange(3.2f, 4.4f), info.Key + " CashCore depth envelope");
                Assert.That(Mathf.Abs(bounds.size.x - bounds.size.z), Is.LessThan(0.35f), info.Key + " orbit ring envelope should be symmetric in XZ");
            }
            finally { UnityEngine.Object.DestroyImmediate(inst); }
        }

        [TestCase("arctic")]
        [TestCase("volcanic")]
        [TestCase("megapolis")]
        public void OverlayPresenterIntegratesHardwareCashCoreAndPreservesLegacyCorePickupContract(string key)
        {
            StageInfo info = Stages[key];
            using (Rig rig = BuildRig(key))
            {
                StageHardwarePresenter presenter = rig.Presenter;
                Assert.That(presenter.Applied, Is.True);
                Assert.That(presenter.HardwareCore, Is.Not.Null, info.Key + " presenter.hardwareCore not wired");
                GameObject hwCore = presenter.HardwareCore;
                Assert.That(hwCore, Is.SameAs(FindDeep(rig.Overlay.transform, "CashCore").gameObject),
                    info.Key + " presenter.hardwareCore must reference the local overlay CashCore child");
                Assert.That(hwCore.transform.parent, Is.SameAs(rig.Overlay.transform));
                Assert.That(rig.Overlay.GetComponentsInChildren<Collider>(true), Is.Empty, info.Key + " overlay must stay collider-free");
                Assert.That(hwCore.GetComponentsInChildren<Collider>(true), Is.Empty, info.Key + " hardware CashCore must add no collider");
                // Overlay child prefab instance stays bound to the authored CashCore prefab asset.
                string prefabGuid = AssetDatabase.AssetPathToGUID(info.Prefab);
                string overlayText = File.ReadAllText(ProjectFile(info.Overlay));
                Assert.That(overlayText.Contains(prefabGuid), Is.True, info.Key + " overlay does not reference the CashCore prefab GUID");
                Assert.That(overlayText.Contains("hardwareCore: {fileID:"), Is.True);
                Assert.That(FindDeep(rig.World.Target, "Hardware target"), Is.Not.Null, "Phase 2 target hardware must be preserved");
                Assert.That(FindDeep(rig.World.Debris, "Hardware debris"), Is.Not.Null, "Phase 2 debris hardware must be preserved");
                Assert.That(rig.World.Target.GetComponents<BoxCollider>().Any(c => c.size == new Vector3(70f, 42f, 51f)), Is.True, "legacy target hitbox must stay untouched");

                // Legacy Cash Core transform/scale/active state untouched by the presenter; only its renderers are hidden.
                Assert.That(rig.World.CashCore.position, Is.EqualTo(rig.LegacyPosition));
                Assert.That(rig.World.CashCore.localScale, Is.EqualTo(rig.LegacyScale));
                Assert.That(Quaternion.Angle(Quaternion.Euler(rig.World.CashCore.eulerAngles), Quaternion.Euler(rig.LegacyEuler)), Is.LessThan(0.01f));
                Assert.That(rig.World.CashCore.gameObject.activeSelf, Is.True);
                Assert.That(rig.LegacyCoreRenderers.All(r => !r.enabled), Is.True, info.Key + " legacy Cash Core renderers must be hidden after Apply");
                Assert.That(hwCore.activeSelf, Is.True, info.Key + " hardware Cash Core must be active while legacy core is active");
                Assert.That(hwCore.GetComponentsInChildren<Renderer>(true).Any(r => r.enabled), Is.True);

                // Hardware core centered on legacy core and scaled to cover the legacy reward glow bounds.
                Bounds fitted = RendererBounds(hwCore);
                Assert.That(Vector3.Distance(fitted.center, rig.LegacyCoreBounds.center), Is.LessThan(0.05f),
                    info.Key + $" hardware core center {fitted.center} != legacy glow center {rig.LegacyCoreBounds.center}");
                Assert.That(fitted.size.x, Is.GreaterThanOrEqualTo(rig.LegacyCoreBounds.size.x - 0.05f), "fitted width covers legacy glow");
                Assert.That(fitted.size.z, Is.GreaterThanOrEqualTo(rig.LegacyCoreBounds.size.z - 0.05f), "fitted depth covers legacy glow");
                Assert.That(fitted.size.x, Is.LessThanOrEqualTo(rig.LegacyCoreBounds.size.x * 1.1f), "fitted width should not balloon beyond legacy glow");
                Assert.That(Vector3.Distance(hwCore.transform.position, rig.World.CashCore.position), Is.LessThan(0.05f),
                    info.Key + " hardware core must sit on world.CashCore position");

                // Rotation: 28 deg/s about world Y while active; frozen when legacy core is hidden.
                float yawBefore = hwCore.transform.eulerAngles.y;
                presenter.TickHardwareCore(0.5f);
                float delta = Mathf.DeltaAngle(yawBefore, hwCore.transform.eulerAngles.y);
                Assert.That(delta, Is.EqualTo(14f).Within(0.25f), info.Key + " hardware core should spin 28 deg/s about world Y");
                Assert.That(Mathf.Abs(hwCore.transform.eulerAngles.x) + Mathf.Abs(hwCore.transform.eulerAngles.z), Is.LessThan(0.05f),
                    info.Key + " rotation must stay a pure world-Y spin");

                // Visibility sync with legacy active state (pickup sets legacy core inactive).
                rig.World.CashCore.gameObject.SetActive(false);
                presenter.TickHardwareCore(0.5f);
                Assert.That(hwCore.activeSelf, Is.False, info.Key + " hardware core must hide when legacy core is collected/inactive");
                float hiddenYaw = hwCore.transform.eulerAngles.y;
                presenter.TickHardwareCore(0.5f);
                Assert.That(Mathf.DeltaAngle(hiddenYaw, hwCore.transform.eulerAngles.y), Is.EqualTo(0f).Within(0.01f), "inactive core must not spin");
                rig.World.CashCore.gameObject.SetActive(true);
                presenter.TickHardwareCore(0.25f);
                Assert.That(hwCore.activeSelf, Is.True, info.Key + " hardware core must reappear on ResetCourse");
                Assert.That(Mathf.DeltaAngle(hiddenYaw, hwCore.transform.eulerAngles.y), Is.EqualTo(7f).Within(0.25f));

                // Pickup radius/collection contract unchanged: radius = 2 * CashCore.localScale.x + .72f.
                rig.World.ResetCourse();
                Physics.SyncTransforms();
                float radius = 2f * rig.World.CashCore.localScale.x + .72f;
                Vector3 c = rig.World.CashCore.position;
                Assert.That(radius, Is.GreaterThan(4f), "legacy pickup radius sanity");
                // Just outside the radius along +X: segment parallel to Z at distance radius + 0.3 must not collect.
                rig.World.CollectCore(new Vector3(c.x + radius + 0.3f, c.y, c.z - 8f), new Vector3(c.x + radius + 0.3f, c.y, c.z + 8f));
                Assert.That(rig.World.CoreCollected, Is.False, info.Key + " pickup must not trigger outside legacy radius");
                Assert.That(rig.World.CashCore.gameObject.activeSelf, Is.True);
                // Just inside the radius: must collect, fire event once and hide hardware core on next Tick.
                int events = 0;
                rig.World.CoreCollectedEvent += () => events++;
                rig.World.CollectCore(new Vector3(c.x + radius - 0.25f, c.y, c.z - 8f), new Vector3(c.x + radius - 0.25f, c.y, c.z + 8f));
                Assert.That(rig.World.CoreCollected, Is.True, info.Key + " pickup must trigger inside legacy radius");
                Assert.That(events, Is.EqualTo(1), info.Key + " CoreCollectedEvent must fire exactly once");
                Assert.That(rig.World.CashCore.gameObject.activeSelf, Is.False);
                presenter.TickHardwareCore(0.016f);
                Assert.That(hwCore.activeSelf, Is.False, info.Key + " hardware core hides after pickup");
                rig.World.CollectCore(new Vector3(c.x - 20f, c.y, c.z), new Vector3(c.x + 20f, c.y, c.z));
                Assert.That(events, Is.EqualTo(1), info.Key + " repeated CollectCore must not re-fire event");

                // ResetCourse re-arms pickup + hardware core visibility; legacy transform/scale still untouched.
                rig.World.ResetCourse();
                presenter.TickHardwareCore(0.016f);
                Assert.That(rig.World.CoreCollected, Is.False);
                Assert.That(rig.World.CashCore.gameObject.activeSelf, Is.True);
                Assert.That(hwCore.activeSelf, Is.True);
                rig.World.CollectCore(new Vector3(c.x, c.y, c.z - 6f), new Vector3(c.x, c.y, c.z + 6f));
                Assert.That(rig.World.CoreCollected, Is.True);
                Assert.That(events, Is.EqualTo(2), info.Key + " CoreCollectedEvent must re-arm after ResetCourse");
                Assert.That(rig.World.CashCore.position, Is.EqualTo(rig.LegacyPosition));
                Assert.That(rig.World.CashCore.localScale, Is.EqualTo(rig.LegacyScale));
            }
        }

        // ------------------------------------------------------------------ audio + config + manifest contracts
        [Test]
        public void SharedPickupChimeIsImportedValidAndWiredIntoAllFourStageConfigs()
        {
            AudioClip clip = AssetDatabase.LoadAssetAtPath<AudioClip>(PickupWav);
            Assert.That(clip, Is.Not.Null, "audio.ui_pickup clip missing/unimported: " + PickupWav);
            Assert.That(AssetDatabase.GetAssetPath(clip), Is.EqualTo(PickupWav));
            Assert.That(clip.frequency, Is.EqualTo(22050), "pickup chime sample rate");
            Assert.That(clip.channels, Is.EqualTo(1), "pickup chime must be mono");
            Assert.That(clip.length, Is.InRange(0.45f, 0.8f), "pickup chime duration should be a short 0.45-0.8 s chime");
            Assert.That(clip.loadType, Is.EqualTo(AudioClipLoadType.DecompressOnLoad), "pickup chime importer load type");
            Assert.That(clip.preloadAudioData, Is.True, "pickup chime importer preload");
            string pickupGuid = AssetDatabase.AssetPathToGUID(PickupWav);
            Assert.That(pickupGuid, Is.Not.Null.And.Not.Empty);

            string[] configs =
            {
                "Assets/Game/Levels/Stage01_DesertOutpost/Stage01_DesertOutpost_Config.asset",
                "Assets/Game/Levels/Stage02_ArcticHarbor/Stage02_ArcticHarbor_Config.asset",
                "Assets/Game/Levels/Stage03_VolcanicCanyon/Stage03_VolcanicCanyon_Config.asset",
                "Assets/Game/Levels/Stage04_MegapolisAtoll/Stage04_MegapolisAtoll_Config.asset",
            };
            for (int i = 0; i < configs.Length; i++)
            {
                StageDefinition cfg = AssetDatabase.LoadAssetAtPath<StageDefinition>(configs[i]);
                Assert.That(cfg, Is.Not.Null, "Missing stage config " + configs[i]);
                Assert.That(cfg.Id, Is.EqualTo(i));
                Assert.That(cfg.PickupClip, Is.Not.Null, configs[i] + " PickupClip not wired");
                Assert.That(cfg.PickupClip, Is.SameAs(clip), configs[i] + " PickupClip must be the shared authored WAV");
                Assert.That(AssetDatabase.GetAssetPath(cfg.PickupClip), Is.EqualTo(PickupWav));
                string cfgText = File.ReadAllText(ProjectFile(configs[i]));
                Match m = Regex.Match(cfgText, @"^\s*PickupClip:\s*\{([^}]*)\}", RegexOptions.Multiline);
                Assert.That(m.Success, Is.True, configs[i] + " serialized PickupClip field missing");
                Assert.That(m.Groups[1].Value.Contains(pickupGuid), Is.True, configs[i] + " PickupClip GUID mismatch");
                // Prior phase wiring preserved on every stage.
                Assert.That(cfg.EnvironmentHardware, Is.Not.Null, configs[i] + " EnvironmentHardware lost");
                Assert.That(cfg.RocketModels, Has.Length.EqualTo(4));
                Assert.That(cfg.RocketModels.All(r => r != null), Is.True);
                Assert.That(cfg.LauncherModels, Has.Length.EqualTo(4));
                Assert.That(cfg.LauncherModels.All(l => l != null), Is.True);
                Assert.That(cfg.AmbientLoop, Is.Not.Null, configs[i] + " AmbientLoop lost");
                Assert.That(cfg.VictoryCue, Is.Not.Null, configs[i] + " VictoryCue lost");
                Assert.That(cfg.VictoryCue, Is.Not.SameAs(cfg.AmbientLoop));
            }
            // Desert keeps its Phase 0.5 audio and presenter; Stage02-04 keep their Phase 3 ambience paths.
            StageDefinition desert = AssetDatabase.LoadAssetAtPath<StageDefinition>(configs[0]);
            Assert.That(desert.EngineLoop, Is.Not.Null);
            Assert.That(desert.LaunchServo, Is.Not.Null);
            Assert.That(desert.ImpactClip, Is.Not.Null);
            Assert.That(AssetDatabase.GetAssetPath(desert.AmbientLoop), Does.EndWith("Hardware/Desert/Audio/ambience_desert_outpost.wav"));
            Assert.That(desert.EnvironmentHardware.GetComponent<DesertHardwarePresenter>(), Is.Not.Null, "Desert presenter must stay untouched");
            Assert.That(desert.EnvironmentHardware.GetComponent<DesertHardwarePresenter>().hardwareCore, Is.Not.Null);
            Assert.That(desert.EnvironmentHardware.GetComponent<StageHardwarePresenter>(), Is.Null);
            string[] ambienceSuffix =
            {
                "Hardware/Arctic/Audio/ambience_arctic_harbor.wav",
                "Hardware/Volcanic/Audio/ambience_volcanic_canyon.wav",
                "Hardware/Megapolis/Audio/ambience_megapolis_atoll.wav",
            };
            for (int i = 1; i < 4; i++)
            {
                StageDefinition cfg = AssetDatabase.LoadAssetAtPath<StageDefinition>(configs[i]);
                Assert.That(AssetDatabase.GetAssetPath(cfg.AmbientLoop), Does.EndWith(ambienceSuffix[i - 1]), "Phase 3 ambience must stay wired on stage " + i);
                Assert.That(cfg.EnvironmentHardware.GetComponent<StageHardwarePresenter>().hardwareCore, Is.Not.Null, "stage " + i + " presenter hardwareCore");
            }

            // StageCatalog keeps all four map thumbnails wired to the Phase 3 renders.
            StageCatalog catalog = AssetDatabase.LoadAssetAtPath<StageCatalog>(CatalogPath);
            Assert.That(catalog, Is.Not.Null);
            Assert.That(catalog.Stages, Has.Length.EqualTo(4));
            string[] thumbs =
            {
                "Assets/Game/GeneratedCore/Thumbnails/Stage01_DesertOutpost.png",
                "Assets/Game/GeneratedCore/Thumbnails/Stage02_ArcticHarbor.png",
                "Assets/Game/GeneratedCore/Thumbnails/Stage03_VolcanicCanyon.png",
                "Assets/Game/GeneratedCore/Thumbnails/Stage04_MegapolisAtoll.png",
            };
            for (int i = 0; i < 4; i++)
            {
                Assert.That(catalog.Stages[i].Thumbnail, Is.Not.Null, "StageCatalog thumbnail " + i + " null");
                Assert.That(AssetDatabase.GetAssetPath(catalog.Stages[i].Thumbnail), Is.EqualTo(thumbs[i]), "StageCatalog thumbnail " + i + " rewired");
            }
        }

        [Test]
        public void ManifestClosesAll94EntriesWithZeroLegacyPlaceholdersAndPhase4ScopeComplete()
        {
            string path = ProjectFile(ManifestPath);
            Assert.That(File.Exists(path), Is.True, "Manifest missing: " + ManifestPath);
            string text = File.ReadAllText(path);
            Assert.That(Regex.Matches(text, @"""status"":\s*""legacy_placeholder""").Count, Is.EqualTo(0), "zero legacy_placeholder entries expected");
            Assert.That(Regex.Matches(text, @"""status"":\s*""implemented_").Count, Is.EqualTo(94), "all 94 manifest entries must be implemented");
            Assert.That(Regex.IsMatch(text, @"""implemented_total"":\s*94\b"), Is.True, "scopeSummary.implemented_total must be 94");
            Assert.That(Regex.IsMatch(text, @"""phase4_implemented"":\s*4\b"), Is.True, "scopeSummary.phase4_implemented must be 4");
            Assert.That(Regex.IsMatch(text, @"""legacy_remaining"":\s*0\b"), Is.True, "scopeSummary.legacy_remaining must be 0");
            Assert.That(Regex.IsMatch(text, @"""assetCount"":\s*94\b"), Is.True);

            var phase4Ids = new[]
            {
                "pickup.cash_core.arctic_harbor", "pickup.cash_core.volcanic_canyon", "pickup.cash_core.megapolis_atoll",
                "audio.ui_pickup",
            };
            foreach (string id in phase4Ids)
            {
                int start = text.IndexOf("\"id\": \"" + id + "\"", StringComparison.Ordinal);
                Assert.That(start, Is.GreaterThanOrEqualTo(0), "manifest missing id " + id);
                int next = text.IndexOf("\"id\": \"", start + 10, StringComparison.Ordinal);
                string segment = next > start ? text.Substring(start, next - start) : text.Substring(start);
                Assert.That(segment.Contains("\"status\": \"implemented_phase4\""), Is.True, id + " must be implemented_phase4");
                Assert.That(segment.Contains("\"phase\": \"4\""), Is.True, id + " must keep phase 4");
            }
            foreach (StageInfo info in Stages.Values)
            {
                int start = text.IndexOf("\"id\": \"" + info.Entry + "\"", StringComparison.Ordinal);
                int next = text.IndexOf("\"id\": \"", start + 10, StringComparison.Ordinal);
                string segment = next > start ? text.Substring(start, next - start) : text.Substring(start);
                Assert.That(segment.Contains(info.Prefab), Is.True, info.Entry + " hardware binding prefab path missing");
                Assert.That(segment.Contains(AssetDatabase.AssetPathToGUID(info.Prefab)), Is.True, info.Entry + " hardware binding prefab GUID missing");
                Assert.That(segment.Contains("\"lodLevels\": 2"), Is.True, info.Entry + " binding must declare 2 LOD levels");
            }
            int aStart = text.IndexOf("\"id\": \"audio.ui_pickup\"", StringComparison.Ordinal);
            int aEnd = text.IndexOf("\"id\": \"", aStart + 10, StringComparison.Ordinal);
            string audioSegment = aEnd > aStart ? text.Substring(aStart, aEnd - aStart) : text.Substring(aStart);
            Assert.That(audioSegment.Contains(PickupWav), Is.True, "audio.ui_pickup artifact path missing");
            Assert.That(audioSegment.Contains(AssetDatabase.AssetPathToGUID(PickupWav)), Is.True, "audio.ui_pickup GUID missing");
            int scopeStart = text.IndexOf("\"phase4_scope\"", StringComparison.Ordinal);
            Assert.That(scopeStart, Is.GreaterThan(0), "phase4_scope missing");
            string scope = text.Substring(scopeStart, Mathf.Min(text.Length - scopeStart, 1200));
            Assert.That(Regex.IsMatch(scope, @"""required"":\s*4\b"), Is.True);
            Assert.That(Regex.IsMatch(scope, @"""implemented_total"":\s*4\b"), Is.True);
            Assert.That(Regex.IsMatch(scope, @"""pending"":\s*\[\s*\]"), Is.True, "phase4_scope.pending must be empty");
        }

        // ------------------------------------------------------------------ event + audio safety
        [Test]
        public void CoreCollectedEventFiresOncePerPickupAndRearmsOnCourseReset()
        {
            var root = new GameObject("Phase4 core event probe");
            try
            {
                StageWorld world = root.AddComponent<StageWorld>();
                world.CashCore = new GameObject("Core").transform;
                world.CashCore.SetParent(root.transform);
                world.CashCore.localScale = Vector3.one * 2f; // radius = 4.72
                int events = 0;
                world.CoreCollectedEvent += () => events++;
                Vector3 c = world.CashCore.position;
                // Outside radius: no event/state change.
                world.CollectCore(new Vector3(c.x + 6f, c.y, c.z - 5f), new Vector3(c.x + 6f, c.y, c.z + 5f));
                Assert.That(events, Is.EqualTo(0));
                Assert.That(world.CoreCollected, Is.False);
                // Inside: one transition, repeated calls ignored.
                world.CollectCore(new Vector3(c.x, c.y, c.z - 5f), new Vector3(c.x, c.y, c.z + 5f));
                Assert.That(events, Is.EqualTo(1));
                Assert.That(world.CoreCollected, Is.True);
                Assert.That(world.CashCore.gameObject.activeSelf, Is.False);
                for (int i = 0; i < 5; i++) world.CollectCore(new Vector3(c.x, c.y, c.z - 5f), new Vector3(c.x, c.y, c.z + 5f));
                Assert.That(events, Is.EqualTo(1), "event must not double-fire while CoreCollected stays true");
                world.ResetCourse();
                Assert.That(world.CoreCollected, Is.False);
                Assert.That(world.CashCore.gameObject.activeSelf, Is.True);
                world.CollectCore(new Vector3(c.x, c.y, c.z - 5f), new Vector3(c.x, c.y, c.z + 5f));
                Assert.That(events, Is.EqualTo(2), "event must re-arm after ResetCourse");
                // Radius formula still exactly 2 * CashCore.localScale.x + .72f = 4.72.
                world.ResetCourse();
                world.CollectCore(new Vector3(c.x + 4.95f, c.y, c.z - 5f), new Vector3(c.x + 4.95f, c.y, c.z + 5f));
                Assert.That(world.CoreCollected, Is.False, "outside formula radius (4.72) must not collect");
                world.CollectCore(new Vector3(c.x + 4.45f, c.y, c.z - 5f), new Vector3(c.x + 4.45f, c.y, c.z + 5f));
                Assert.That(world.CoreCollected, Is.True, "inside formula radius (4.72) must collect");
            }
            finally { UnityEngine.Object.DestroyImmediate(root); }
        }

        [Test]
        public void ArcadeAudioPickupIsNullSafeInEditMode()
        {
            var go = new GameObject("Phase4 audio probe");
            try
            {
                ArcadeAudio audio = go.AddComponent<ArcadeAudio>();
                Assert.DoesNotThrow(() => audio.Pickup(), "Pickup must be null-safe when audio sources are not initialised");
                Assert.AreEqual(0, audio.PickupCount);
            }
            finally { UnityEngine.Object.DestroyImmediate(go); }
        }
    }
}
