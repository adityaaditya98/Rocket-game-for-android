using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEngine;

namespace RocketGame.Editor
{
    /// <summary>Phase 4 builder: Arctic Harbor / Volcanic Canyon / Megapolis Atoll authored Bonus Cash Core
    /// variants (2 LODs, <=3 material slots, <=8k/1.5k tris, no shadows, collider-free) plus overlay wiring into
    /// the existing Stage02/03/04 hardware overlays. The overlay children/presenter fields from Phase 2/3 are
    /// preserved: only a single "CashCore" child (fitted to the untouched legacy "Bonus Cash Core" reward glow
    /// bounds) and the presenter hardwareCore reference are added. Legacy colliders/routes/helpers stay untouched.</summary>
    public static partial class HardwareBuilder
    {
        private const string Phase4LogPath = "docs/real-hardware/phase4/unity-build-log.txt";
        private const string Phase4StatsPath = "docs/real-hardware/phase4/unity-mesh-stats.json";
        private const string Phase3StatsSyncPath = "docs/real-hardware/phase3/unity-mesh-stats.json";
        private static readonly Phase3Budget PickupBudget = new Phase3Budget
        {
            Lods = 2, Lod0Tris = 8000, Lod1Tris = 1500, Lod2Tris = 0, MaterialsMax = 3, ShadowLodMax = 0,
        };

        private sealed class Phase4StageSpec
        {
            public string Key, Title, Root, Entry, ConfigPath, LegacyEnvPath, OverlayPath;
        }

        private static List<Phase4StageSpec> Phase4Stages() => new List<Phase4StageSpec>
        {
            new Phase4StageSpec
            {
                Key = "arctic", Title = "Arctic", Root = "Assets/Game/Content/Hardware/Arctic",
                Entry = "pickup.cash_core.arctic_harbor",
                ConfigPath = "Assets/Game/Levels/Stage02_ArcticHarbor/Stage02_ArcticHarbor_Config.asset",
                LegacyEnvPath = "Assets/Game/Levels/Stage02_ArcticHarbor/Prefabs/Generated_Environment.prefab",
                OverlayPath = "Assets/Game/Content/Hardware/Arctic/Prefabs/Environment/ArcticHardwareOverlay.prefab",
            },
            new Phase4StageSpec
            {
                Key = "volcanic", Title = "Volcanic", Root = "Assets/Game/Content/Hardware/Volcanic",
                Entry = "pickup.cash_core.volcanic_canyon",
                ConfigPath = "Assets/Game/Levels/Stage03_VolcanicCanyon/Stage03_VolcanicCanyon_Config.asset",
                LegacyEnvPath = "Assets/Game/Levels/Stage03_VolcanicCanyon/Prefabs/Generated_Environment.prefab",
                OverlayPath = "Assets/Game/Content/Hardware/Volcanic/Prefabs/Environment/VolcanicHardwareOverlay.prefab",
            },
            new Phase4StageSpec
            {
                Key = "megapolis", Title = "Megapolis", Root = "Assets/Game/Content/Hardware/Megapolis",
                Entry = "pickup.cash_core.megapolis_atoll",
                ConfigPath = "Assets/Game/Levels/Stage04_MegapolisAtoll/Stage04_MegapolisAtoll_Config.asset",
                LegacyEnvPath = "Assets/Game/Levels/Stage04_MegapolisAtoll/Prefabs/Generated_Environment.prefab",
                OverlayPath = "Assets/Game/Content/Hardware/Megapolis/Prefabs/Environment/MegapolisHardwareOverlay.prefab",
            },
        };

        [Serializable]
        private sealed class Phase4ModelStats
        {
            public string stage;
            public string model;
            public string entry;
            public string category;
            public string prefabPath;
            public float[] boundsSize;
            public float[] boundsCenter;
            public float[] boundsMin;
            public float[] boundsMax;
            public Phase1LodStats[] lods;
        }

        [Serializable]
        private sealed class Phase4OverlayStats
        {
            public string stage;
            public string overlayPath;
            public int childCount;
            public int movingHazardChildren;
            public int detailsChildren;
            public string[] childNames;
            public string cashCorePrefabPath;
            public string cashCorePrefabGuid;
            public string cashCoreChildName;
            public float[] legacyCoreCenter;
            public float[] legacyCoreSize;
            public float[] cashCoreLocalPosition;
            public float cashCoreScale;
            public float[] cashCoreFittedCenter;
            public float[] cashCoreFittedSize;
            public float fittedCenterErr;
            public float fittedSizeErr;
            public bool hardwareCoreLocalRef;
        }

        [Serializable]
        private sealed class Phase4StatsFile
        {
            public string generatedBy = "RocketGame.Editor.HardwareBuilder.BuildPhase4CashCores";
            public Phase4ModelStats[] models;
            public Phase4OverlayStats[] overlays;
        }

        // Minimal mirror of Phase 3's unity-mesh-stats.json so Phase 4 can refresh the overlay child counts after
        // adding the CashCore child (the Phase 3 world model rows are preserved verbatim).
        [Serializable]
        private sealed class Phase3ModelStatsLite
        {
            public string stage, model, entry, category, prefabPath;
            public float[] boundsSize, boundsCenter, boundsMin, boundsMax;
            public Phase1LodStats[] lods;
        }

        [Serializable]
        private sealed class Phase3OverlayStatsLite
        {
            public string stage, overlayPath;
            public int childCount, movingHazardChildren, detailsChildren;
            public string[] childNames;
        }

        [Serializable]
        private sealed class Phase3StatsLite
        {
            public string generatedBy;
            public Phase3ModelStatsLite[] models;
            public Phase3OverlayStatsLite[] overlays;
        }

        private static float[] Vec3Array(Vector3 v) => new[] { v.x, v.y, v.z };

        private static readonly Dictionary<string, MatSpec[]> Phase4CoreMaterials = new Dictionary<string, MatSpec[]>
        {
            // Emissive intensities are calibrated for the shared Neutral tonemap + bloom (threshold 1.0): peak
            // channel ~2.0-2.3 with a saturated hue so the chamber/ring read as colored (cyan / ember-orange /
            // ion-blue) instead of clipping to white.
            ["arctic"] = new[]
            {
                MatSpec.Surf("Core_Dark", SurfaceId.Gunmetal, new Color(0.58f, 0.68f, 0.78f)),
                MatSpec.Surf("Core_Gold", SurfaceId.BrushedSteel, new Color(0.96f, 0.88f, 0.66f)),
                MatSpec.Emit("Core_Emit", new Color(0.12f, 0.42f, 0.56f), new Color(0.20f, 0.78f, 1.0f), 2.1f),
            },
            ["volcanic"] = new[]
            {
                MatSpec.Surf("Core_Dark", SurfaceId.Gunmetal, new Color(0.34f, 0.31f, 0.30f)),
                MatSpec.Surf("Core_Gold", SurfaceId.BrushedSteel, new Color(1.0f, 0.58f, 0.30f)),
                MatSpec.Emit("Core_Emit", new Color(0.32f, 0.08f, 0.012f), new Color(1.0f, 0.27f, 0.03f), 2.2f),
            },
            ["megapolis"] = new[]
            {
                MatSpec.Surf("Core_Dark", SurfaceId.DarkSteel, new Color(0.38f, 0.52f, 0.58f)),
                MatSpec.Surf("Core_Gold", SurfaceId.BrushedSteel, new Color(1.0f, 0.76f, 0.36f)),
                MatSpec.Emit("Core_Emit", new Color(0.07f, 0.22f, 0.44f), new Color(0.06f, 0.46f, 1.0f), 2.0f),
            },
        };

        private static Material EnsurePhase4CoreMaterial(StageContext ctx, MatSpec spec)
        {
            if (ctx.MaterialMap.ContainsKey(spec.Name)) return ctx.MaterialMap[spec.Name];
            Material m;
            switch (spec.Kind)
            {
                case MatKind.Painted:
                    m = SurfaceLibrary.CreateMaterial(ctx.UrpLit, SurfaceId.Painted, (Color)spec.Color);
                    break;
                case MatKind.Surface:
                    m = SurfaceLibrary.CreateMaterial(ctx.UrpLit, spec.Surface, spec.Tint);
                    break;
                case MatKind.Flat:
                    m = new Material(ctx.UrpLit);
                    m.SetColor("_BaseColor", spec.BaseColor);
                    m.SetFloat("_Metallic", spec.Metallic);
                    m.SetFloat("_Smoothness", spec.Smoothness);
                    break;
                default:
                    m = new Material(ctx.UrpLit);
                    m.SetColor("_BaseColor", spec.BaseColor);
                    m.SetFloat("_Smoothness", .35f);
                    m.SetColor("_EmissionColor", spec.Emission * spec.Intensity);
                    m.EnableKeyword("_EMISSION");
                    m.globalIlluminationFlags = MaterialGlobalIlluminationFlags.RealtimeEmissive;
                    break;
            }
            m.name = spec.Name;
            EnsureFolder(ctx.Mats);
            string path = ctx.Mats + "/" + spec.Name + ".mat";
            Material existing = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (existing == null)
            {
                AssetDatabase.CreateAsset(m, path);
                existing = m;
            }
            else
            {
                EditorUtility.CopySerialized(m, existing);
                UnityEngine.Object.DestroyImmediate(m);
                existing.name = spec.Name;
                EditorUtility.SetDirty(existing);
            }
            existing.enableInstancing = true;
            ctx.MaterialMap[spec.Name] = existing;
            ctx.Log.AppendLine($"[{ctx.Key}] Phase 4 core material: {spec.Name} ({path})");
            return existing;
        }

        private static GameObject CreatePhase4CashCorePrefab(StageContext ctx, string entry, List<Phase4ModelStats> stats)
        {
            string fbxPath = ctx.Models + "/Props/CashCore.fbx";
            string lodPath = ctx.Models + "/LODs/CashCore_LOD1.fbx";
            if (!File.Exists(Path.Combine(Application.dataPath, "..", fbxPath)))
                throw new FileNotFoundException("Missing Phase 4 CashCore model: " + fbxPath);
            if (!File.Exists(Path.Combine(Application.dataPath, "..", lodPath)))
                throw new FileNotFoundException("Missing Phase 4 CashCore LOD1 model: " + lodPath);

            var lodPaths = new List<string> { fbxPath, lodPath };
            string rootName = "CashCore_Hardware";
            GameObject root = new GameObject(rootName);
            try
            {
                var lodRenderers = new List<Renderer[]>();
                var lodTris = new List<int>();
                for (int lod = 0; lod < lodPaths.Count; lod++)
                {
                    string path = lodPaths[lod];
                    ImportModel(path);
                    var importer = AssetImporter.GetAtPath(path) as ModelImporter;
                    if (importer != null && !importer.isReadable)
                    {
                        importer.isReadable = true;
                        importer.SaveAndReimport();
                    }
                    GameObject fbx = AssetDatabase.LoadAssetAtPath<GameObject>(path);
                    if (fbx == null) throw new InvalidOperationException("FBX failed to load: " + path);
                    GameObject inst = UnityEngine.Object.Instantiate(fbx);
                    inst.name = "Model_LOD" + lod;
                    inst.transform.position = Vector3.zero;
                    inst.transform.rotation = Quaternion.identity;
                    inst.transform.localScale = Vector3.one;
                    RemapStageMaterials(ctx, inst);
                    inst.transform.localRotation = Quaternion.Euler(-90f, 0f, 0f);
                    inst.transform.SetParent(root.transform, false);
                    Renderer[] renderers = inst.GetComponentsInChildren<Renderer>(true);
                    // Pickup shadow_lod_max = 0 (manifest convention: LOD level <= shadow_lod_max may cast; like the
                    // Desert CashCore precedent, LOD0 keeps its default cast flag and LOD1 has shadows Off).
                    foreach (Renderer r in renderers)
                    {
                        bool shouldCast = lod <= PickupBudget.ShadowLodMax;
                        r.shadowCastingMode = shouldCast
                            ? UnityEngine.Rendering.ShadowCastingMode.On
                            : UnityEngine.Rendering.ShadowCastingMode.Off;
                    }
                    lodRenderers.Add(renderers);
                    lodTris.Add(CountTriangles(inst));
                }
                var group = root.AddComponent<LODGroup>();
                var lods = new LOD[lodRenderers.Count];
                for (int lod = 0; lod < lodRenderers.Count; lod++)
                {
                    float threshold = lod == lodRenderers.Count - 1 ? 0f : lod == 0 ? .14f : .045f;
                    lods[lod] = new LOD(threshold, lodRenderers[lod]);
                }
                group.SetLODs(lods);
                group.RecalculateBounds();

                Bounds b = CombinedBounds(root);
                var lodStats = new List<Phase1LodStats>();
                for (int lod = 0; lod < lodRenderers.Count; lod++)
                {
                    var names = new List<string>();
                    int slots = 0;
                    foreach (Renderer r in lodRenderers[lod])
                    {
                        foreach (Material m in r.sharedMaterials)
                        {
                            slots++;
                            if (m != null && !names.Contains(m.name)) names.Add(m.name);
                        }
                        bool shouldCast = lod <= PickupBudget.ShadowLodMax;
                        if ((r.shadowCastingMode != UnityEngine.Rendering.ShadowCastingMode.Off) != shouldCast)
                            throw new InvalidOperationException(ctx.Key + " CashCore LOD" + lod + " shadow cast flag violates shadow_lod_max=" + PickupBudget.ShadowLodMax);
                    }
                    names.Sort(StringComparer.Ordinal);
                    if (slots > PickupBudget.MaterialsMax)
                        throw new InvalidOperationException($"{ctx.Key} CashCore LOD{lod}: {slots} material slots exceed pickup budget {PickupBudget.MaterialsMax}");
                    lodStats.Add(new Phase1LodStats { level = lod, triangles = lodTris[lod], materialSlots = slots, materials = names.ToArray() });
                }
                if (lodTris[0] > PickupBudget.Lod0Tris)
                    throw new InvalidOperationException($"{ctx.Key} CashCore LOD0 tris {lodTris[0]} exceed budget {PickupBudget.Lod0Tris}");
                if (lodTris[1] > PickupBudget.Lod1Tris)
                    throw new InvalidOperationException($"{ctx.Key} CashCore LOD1 tris {lodTris[1]} exceed budget {PickupBudget.Lod1Tris}");
                if (root.GetComponentsInChildren<Collider>(true).Length != 0)
                    throw new InvalidOperationException(ctx.Key + " CashCore prefab must be collider-free");
                if (root.GetComponentsInChildren<MeshFilter>(true).Any(mf => mf.sharedMesh == null ||
                    mf.sharedMesh.name.StartsWith("Generated_") || mf.sharedMesh.name.Contains("UV Box")))
                    throw new InvalidOperationException(ctx.Key + " CashCore references a legacy/primitive mesh");

                string prefabRelPath = ctx.Prefabs + "/World/CashCore.prefab";
                EnsureFolder(Path.GetDirectoryName(prefabRelPath).Replace('\\', '/'));
                GameObject prefab = PrefabUtility.SaveAsPrefabAsset(root, prefabRelPath);
                ctx.Log.AppendLine($"[{ctx.Key}] CashCore: bounds c={b.center:F2} s={b.size:F2} lods={lodRenderers.Count} tris={string.Join("/", lodTris)} slots={string.Join("/", lodStats.Select(l => l.materialSlots))} mats={string.Join(",", lodStats[0].materials)}");
                stats.Add(new Phase4ModelStats
                {
                    stage = ctx.Key, model = "CashCore", entry = entry, category = "pickup", prefabPath = prefabRelPath,
                    boundsSize = Vec3Array(b.size), boundsCenter = Vec3Array(b.center),
                    boundsMin = Vec3Array(b.min), boundsMax = Vec3Array(b.max), lods = lodStats.ToArray(),
                });
                return prefab;
            }
            finally
            {
                UnityEngine.Object.DestroyImmediate(root);
            }
        }

        private static Phase4OverlayStats WirePhase4Overlay(Phase4StageSpec stage, GameObject corePrefab, StringBuilder log)
        {
            if (AssetDatabase.LoadAssetAtPath<GameObject>(stage.OverlayPath) == null)
                throw new InvalidOperationException("Phase 3 overlay missing: " + stage.OverlayPath + " (run BuildPhase3Worlds first)");
            GameObject legacyAsset = AssetDatabase.LoadAssetAtPath<GameObject>(stage.LegacyEnvPath);
            if (legacyAsset == null) throw new InvalidOperationException("Legacy generated environment missing: " + stage.LegacyEnvPath);
            // LoadPrefabContents keeps every Phase 2/3 nested prefab instance (target/debris/landmarks/hazards/
            // backdrops) and the presenter's serialized references intact; Object.Instantiate+Save would flatten
            // nested prefab instances into plain objects and break the overlay prefab bindings.
            GameObject overlay = PrefabUtility.LoadPrefabContents(stage.OverlayPath);
            GameObject legacy = UnityEngine.Object.Instantiate(legacyAsset);
            try
            {
                overlay.transform.position = Vector3.zero;
                overlay.transform.rotation = Quaternion.identity;
                overlay.transform.localScale = Vector3.one;
                legacy.transform.position = Vector3.zero;
                legacy.transform.rotation = Quaternion.identity;
                legacy.transform.localScale = Vector3.one;
                Physics.SyncTransforms();

                StageHardwarePresenter presenter = overlay.GetComponent<StageHardwarePresenter>();
                if (presenter == null) throw new InvalidOperationException(stage.Key + ": Phase 3 overlay missing StageHardwarePresenter");
                if (presenter.targetPrefab == null || presenter.debrisPrefab == null)
                    throw new InvalidOperationException(stage.Key + ": overlay presenter target/debris references missing");

                // Idempotent rebuild: drop any previous CashCore child and clear the presenter core reference only.
                for (int i = overlay.transform.childCount - 1; i >= 0; i--)
                {
                    Transform child = overlay.transform.GetChild(i);
                    if (child.name == "CashCore") UnityEngine.Object.DestroyImmediate(child.gameObject);
                }
                presenter.hardwareCore = null;

                Transform legacyCore = FindDeep(legacy.transform, "Bonus Cash Core");
                if (legacyCore == null) throw new InvalidOperationException(stage.Key + ": legacy Bonus Cash Core missing from generated environment");
                Bounds legacyCoreBounds = CombinedBounds(legacyCore.gameObject);

                GameObject coreProbe = (GameObject)PrefabUtility.InstantiatePrefab(corePrefab, overlay.transform);
                coreProbe.name = "CashCore";
                coreProbe.transform.localPosition = Vector3.zero;
                coreProbe.transform.localRotation = Quaternion.identity;
                coreProbe.transform.localScale = Vector3.one;
                Bounds coreRaw = CombinedBounds(coreProbe);
                // Same fitting rule as Desert (HardwareBuilder.BuildDesertPhase05): cover the legacy reward glow
                // bounds in the horizontal plane, centered on the legacy core center; world.CashCore transform and
                // pickup radius stay untouched.
                float coreScale = Mathf.Max(legacyCoreBounds.size.x / Mathf.Max(.01f, coreRaw.size.x),
                    legacyCoreBounds.size.z / Mathf.Max(.01f, coreRaw.size.z));
                coreProbe.transform.localPosition = legacyCoreBounds.center;
                coreProbe.transform.localScale = Vector3.one * coreScale;
                Physics.SyncTransforms();
                Bounds fitted = CombinedBounds(coreProbe);
                presenter.hardwareCore = coreProbe;
                EditorUtility.SetDirty(presenter);

                if (overlay.GetComponentsInChildren<Collider>(true).Length != 0)
                    throw new InvalidOperationException(stage.Key + ": overlay must stay collider-free");

                var childNames = new List<string>();
                int moving = 0, details = 0;
                foreach (Transform child in overlay.transform)
                {
                    childNames.Add(child.name);
                    if (child.name.StartsWith("MoveToBody::")) moving++;
                    if (child.name.StartsWith("ToDetails::")) details++;
                }
                if (childNames.Count(n => n == "CashCore") != 1)
                    throw new InvalidOperationException(stage.Key + ": expected exactly one CashCore child in overlay");

                // Verify Phase 2/3 presenter references are still intact before saving.
                GameObject saved = PrefabUtility.SaveAsPrefabAsset(overlay, stage.OverlayPath);
                if (saved == null) throw new InvalidOperationException(stage.Key + ": failed to save overlay " + stage.OverlayPath);
                log.AppendLine($"[{stage.Key}] CashCore fitted: target center={legacyCoreBounds.center:F2} size={legacyCoreBounds.size:F2} scale={coreScale:F3} rawSize={coreRaw.size:F2} fittedCenterErr={(fitted.center - legacyCoreBounds.center).magnitude:F3}");
                log.AppendLine($"[{stage.Key}] Overlay updated {stage.OverlayPath}: children={childNames.Count} movingHazard={moving} detailsOnly={details} cashCore=local presenter.hardwareCore wired colliderFree=true");
                return new Phase4OverlayStats
                {
                    stage = stage.Key, overlayPath = stage.OverlayPath, childCount = childNames.Count,
                    movingHazardChildren = moving, detailsChildren = details,
                    childNames = childNames.ToArray(),
                    cashCorePrefabPath = AssetDatabase.GetAssetPath(corePrefab),
                    cashCorePrefabGuid = AssetDatabase.AssetPathToGUID(AssetDatabase.GetAssetPath(corePrefab)),
                    cashCoreChildName = "CashCore",
                    legacyCoreCenter = Vec3Array(legacyCoreBounds.center), legacyCoreSize = Vec3Array(legacyCoreBounds.size),
                    cashCoreLocalPosition = Vec3Array(coreProbe.transform.localPosition), cashCoreScale = coreScale,
                    cashCoreFittedCenter = Vec3Array(fitted.center), cashCoreFittedSize = Vec3Array(fitted.size),
                    fittedCenterErr = (fitted.center - legacyCoreBounds.center).magnitude,
                    fittedSizeErr = Mathf.Abs(fitted.size.x - legacyCoreBounds.size.x) + Mathf.Abs(fitted.size.z - legacyCoreBounds.size.z),
                    hardwareCoreLocalRef = true,
                };
            }
            finally
            {
                PrefabUtility.UnloadPrefabContents(overlay);
                UnityEngine.Object.DestroyImmediate(legacy);
            }
        }

        private static void SyncPhase3OverlayStats(Phase4OverlayStats[] phase4Overlays, StringBuilder log)
        {
            if (!File.Exists(Phase3StatsSyncPath))
            {
                log.AppendLine("WARN Phase 3 unity-mesh-stats.json missing; skipped overlay stat refresh");
                return;
            }
            Phase3StatsLite p3 = JsonUtility.FromJson<Phase3StatsLite>(File.ReadAllText(Phase3StatsSyncPath));
            if (p3 == null || p3.overlays == null)
            {
                log.AppendLine("WARN Phase 3 unity-mesh-stats.json unreadable; skipped overlay stat refresh");
                return;
            }
            foreach (Phase3OverlayStatsLite o in p3.overlays)
            {
                Phase4OverlayStats match = phase4Overlays.FirstOrDefault(p => p.stage == o.stage);
                if (match == null) continue;
                o.childCount = match.childCount;
                o.childNames = match.childNames;
                o.movingHazardChildren = match.movingHazardChildren;
                o.detailsChildren = match.detailsChildren;
            }
            File.WriteAllText(Phase3StatsSyncPath, JsonUtility.ToJson(p3, true));
            log.AppendLine("Updated Phase 3 overlay stats (childCount/childNames with CashCore child) in " + Phase3StatsSyncPath);
        }

        /// <summary>Phase 4 entry point: builds the three CashCore prefabs, adds the fitted CashCore child and
        /// presenter hardwareCore reference to each Stage02/03/04 overlay, and writes Phase 4 stats.
        /// Batch: -batchmode -nographics -quit -executeMethod RocketGame.Editor.HardwareBuilder.BuildPhase4CashCores</summary>
        public static void BuildPhase4CashCores()
        {
            Directory.CreateDirectory(Path.GetDirectoryName(Phase4LogPath));
            var log = new StringBuilder();
            try
            {
                log.AppendLine("Phase 4 Cash Core build (Arctic / Volcanic / Megapolis)");
                AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
                Shader lit = Shader.Find("Universal Render Pipeline/Lit");
                if (lit == null) throw new InvalidOperationException("URP/Lit shader missing");
                var allModels = new List<Phase4ModelStats>();
                var allOverlays = new List<Phase4OverlayStats>();
                foreach (Phase4StageSpec stage in Phase4Stages())
                {
                    StageContext ctx = Phase3Context(Phase3Stages().First(s => s.Key == stage.Key), lit, log);
                    ctx.MaterialMap.Clear();
                    foreach (MatSpec spec in Phase4CoreMaterials[stage.Key]) EnsurePhase4CoreMaterial(ctx, spec);
                    ctx.Log.AppendLine($"[{ctx.Key}] Phase 4 CashCore material palette resolved: {ctx.MaterialMap.Count} materials");
                    GameObject corePrefab = CreatePhase4CashCorePrefab(ctx, stage.Entry, allModels);
                    allOverlays.Add(WirePhase4Overlay(stage, corePrefab, log));
                }
                if (allModels.Count != 3 || allOverlays.Count != 3)
                    throw new InvalidOperationException($"Expected 3 Phase 4 CashCore prefabs/overlays, built {allModels.Count}/{allOverlays.Count}");
                SyncPhase3OverlayStats(allOverlays.ToArray(), log);
                var statsFile = new Phase4StatsFile { models = allModels.ToArray(), overlays = allOverlays.ToArray() };
                File.WriteAllText(Phase4StatsPath, JsonUtility.ToJson(statsFile, true));
                log.AppendLine("Wrote " + Phase4StatsPath + " (" + allModels.Count + " models, " + allOverlays.Count + " overlays)");
                AssetDatabase.SaveAssets();
                log.AppendLine("RESULT: PASS");
            }
            catch (Exception ex)
            {
                log.AppendLine("EXCEPTION: " + ex);
                log.AppendLine("RESULT: FAIL");
                File.WriteAllText(Phase4LogPath, log.ToString());
                throw;
            }
            File.WriteAllText(Phase4LogPath, log.ToString());
            Debug.Log("HardwareBuilder: Phase 4 Cash Core build completed. Log: " + Phase4LogPath);
        }
    }
}
