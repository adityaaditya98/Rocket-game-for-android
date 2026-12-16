using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEngine;

namespace RocketGame.Editor
{
    /// <summary>Phase 2 builder: Arctic Icebound Fortress / Volcanic Magma Stronghold / Megapolis Offshore
    /// Command Citadel target + authored debris prefabs (3 LODs each, collider-free) and their stage overlay
    /// wiring via StageHardwarePresenter. Reuses the shared stage material/prefab helpers in
    /// HardwareBuilder(.Phase1).cs; Desert Phase 0.5 and Phase 1 vehicle assets are untouched.</summary>
    public static partial class HardwareBuilder
    {
        private const string Phase2LogPath = "docs/real-hardware/phase2/unity-build-log.txt";
        private const string Phase2StatsPath = "docs/real-hardware/phase2/unity-mesh-stats.json";

        private sealed class Phase2Stage
        {
            public string Key;
            public string Title;
            public string Root => "Assets/Game/Content/Hardware/" + Title;
            public string TargetModel;
            public string DebrisModel;
            public string TargetRootName;
            public string DebrisRootName;
            public string ConfigPath;
            public string BeaconMaterial;
            public string BeaconColorHex;
            public StageContext Context;
        }

        [Serializable]
        private sealed class Phase2ModelStats
        {
            public string stage;
            public string model;
            public string kind;
            public string prefabPath;
            public float[] boundsSize;
            public float[] boundsCenter;
            public float[] boundsMin;
            public float[] boundsMax;
            public Phase1LodStats[] lods;
        }

        [Serializable]
        private sealed class Phase2StatsFile
        {
            public string generatedBy = "RocketGame.Editor.HardwareBuilder.BuildPhase2Targets";
            public Phase2ModelStats[] models;
        }

        private static List<Phase2Stage> BuildPhase2Stages(StringBuilder log, Shader lit)
        {
            var stages = new List<Phase2Stage>();

            var arctic = new Phase2Stage
            {
                Key = "arctic", Title = "Arctic", TargetModel = "IceboundFortress", DebrisModel = "IceboundFortressDebris",
                TargetRootName = "IceboundFortress_Hardware", DebrisRootName = "IceboundFortressDebris_Hardware",
                ConfigPath = "Assets/Game/Levels/Stage02_ArcticHarbor/Stage02_ArcticHarbor_Config.asset",
                BeaconMaterial = "Emit_Gold", BeaconColorHex = "gold",
            };
            arctic.Context = new StageContext
            {
                Key = "arctic", Root = arctic.Root, ConfigPath = arctic.ConfigPath,
                SourceLabel = "Arctic Harbor", UrpLit = lit, Log = log
            };
            arctic.Context.Palette.AddRange(new[]
            {
                MatSpec.Surf("Arctic_Concrete", SurfaceId.Concrete, new Color(0.78f, 0.86f, 0.94f)),
                MatSpec.Paint("Arctic_Armor", new Color32(56, 80, 104, 255)),
                MatSpec.Surf("Arctic_Steel", SurfaceId.Gunmetal, new Color(0.50f, 0.56f, 0.62f)),
                MatSpec.Surf("Arctic_Ice", SurfaceId.Snow, ArcticFrost),
                MatSpec.Surf("Arctic_Glass", SurfaceId.Glass, new Color32(34, 72, 98, 255)),
                MatSpec.Emit("Arctic_Emit_Warm", new Color(0.34f, 0.17f, 0.06f), new Color(1.0f, 0.58f, 0.22f), 3.0f),
                MatSpec.Emit("Arctic_Emit_Cool", new Color(0.14f, 0.36f, 0.46f), new Color(0.34f, 0.84f, 1.0f), 3.2f),
                // Same tuned gold as Desert: saturated amber-gold that stays gold under bloom instead of clipping white.
                MatSpec.Emit("Emit_Gold", new Color(0.30f, 0.16f, 0.03f), new Color(1f, 0.47f, 0.07f), 2.8f),
            });
            stages.Add(arctic);

            var volcanic = new Phase2Stage
            {
                Key = "volcanic", Title = "Volcanic", TargetModel = "MagmaStronghold", DebrisModel = "MagmaStrongholdDebris",
                TargetRootName = "MagmaStronghold_Hardware", DebrisRootName = "MagmaStrongholdDebris_Hardware",
                ConfigPath = "Assets/Game/Levels/Stage03_VolcanicCanyon/Stage03_VolcanicCanyon_Config.asset",
                BeaconMaterial = "Emit_CyanWhite", BeaconColorHex = "cyan-white",
            };
            volcanic.Context = new StageContext
            {
                Key = "volcanic", Root = volcanic.Root, ConfigPath = volcanic.ConfigPath,
                SourceLabel = "Volcanic Canyon", UrpLit = lit, Log = log
            };
            volcanic.Context.Palette.AddRange(new[]
            {
                MatSpec.Surf("Volcanic_Basalt", SurfaceId.Basalt, null),
                MatSpec.Surf("Volcanic_Concrete", SurfaceId.Concrete, new Color(0.62f, 0.58f, 0.56f)),
                MatSpec.Paint("Volcanic_Armor", new Color32(46, 42, 42, 255)),
                MatSpec.Surf("Volcanic_Steel", SurfaceId.DarkSteel, new Color(0.46f, 0.43f, 0.43f)),
                MatSpec.Surf("Volcanic_Copper", SurfaceId.BrushedSteel, CopperTint),
                MatSpec.Surf("Volcanic_Glass", SurfaceId.Glass, new Color32(52, 34, 26, 255)),
                MatSpec.Emit("Volcanic_Emit_Ember", new Color(0.42f, 0.12f, 0.03f), new Color(1.0f, 0.34f, 0.05f), 3.2f),
                // Stage-specific exception: cyan-white command beacon contrasting orange lava/route/warning accents (never gold).
                // Cyan-white tuning after the Gate 2 finding: the previous (0.30, 0.82, 1.0) x 3.2 clipped every channel
                // and rendered pure white on device. Moderate radiance with clearly cyan-dominant G/B and a small red
                // floor keeps a bright pale cyan-white lamp/beam after Neutral tonemapping + bloom.
                MatSpec.Emit("Emit_CyanWhite", new Color(0.06f, 0.36f, 0.50f), new Color(0.16f, 0.74f, 1.0f), 1.75f),
            });
            stages.Add(volcanic);

            var megapolis = new Phase2Stage
            {
                Key = "megapolis", Title = "Megapolis", TargetModel = "OffshoreCommandCitadel", DebrisModel = "OffshoreCommandCitadelDebris",
                TargetRootName = "OffshoreCommandCitadel_Hardware", DebrisRootName = "OffshoreCommandCitadelDebris_Hardware",
                ConfigPath = "Assets/Game/Levels/Stage04_MegapolisAtoll/Stage04_MegapolisAtoll_Config.asset",
                BeaconMaterial = "Emit_Gold", BeaconColorHex = "gold",
            };
            megapolis.Context = new StageContext
            {
                Key = "megapolis", Root = megapolis.Root, ConfigPath = megapolis.ConfigPath,
                SourceLabel = "Megapolis Atoll", UrpLit = lit, Log = log
            };
            megapolis.Context.Palette.AddRange(new[]
            {
                MatSpec.Surf("Megapolis_Concrete", SurfaceId.Concrete, new Color(0.64f, 0.74f, 0.88f)),
                MatSpec.Paint("Megapolis_Armor", new Color32(56, 72, 104, 255)),
                MatSpec.Surf("Megapolis_DeckSteel", SurfaceId.BrushedSteel, new Color(0.72f, 0.78f, 0.86f)),
                MatSpec.Surf("Megapolis_DarkSteel", SurfaceId.Gunmetal, new Color(0.42f, 0.46f, 0.54f)),
                MatSpec.Surf("Megapolis_Glass", SurfaceId.Glass, new Color32(44, 86, 130, 255)),
                MatSpec.Emit("Megapolis_Emit_Warm", new Color(0.34f, 0.17f, 0.06f), new Color(1.0f, 0.58f, 0.22f), 3.0f),
                MatSpec.Emit("Megapolis_Emit_Cool", new Color(0.14f, 0.36f, 0.46f), new Color(0.34f, 0.82f, 1.0f), 3.2f),
                MatSpec.Emit("Emit_Gold", new Color(0.30f, 0.16f, 0.03f), new Color(1f, 0.47f, 0.07f), 2.8f),
            });
            stages.Add(megapolis);
            return stages;
        }

        private static GameObject CreateStageTargetPrefab(StageContext ctx, string modelName, string rootName, string label, List<Phase2ModelStats> stats)
        {
            string fbxPath = ctx.Models + "/Targets/" + modelName + ".fbx";
            string prefabRelPath = ctx.Prefabs + "/Targets/" + modelName + ".prefab";
            if (!File.Exists(Path.Combine(Application.dataPath, "..", fbxPath)))
                throw new FileNotFoundException("Missing Phase 2 model: " + fbxPath);
            var lodPaths = new List<string> { fbxPath };
            for (int lod = 1; lod <= 2; lod++)
            {
                string candidate = ctx.Models + "/LODs/" + modelName + "_LOD" + lod + ".fbx";
                if (!File.Exists(Path.Combine(Application.dataPath, "..", candidate)))
                    throw new FileNotFoundException("Missing Phase 2 LOD model: " + candidate);
                lodPaths.Add(candidate);
            }

            GameObject root = new GameObject(rootName);
            var lodRenderers = new List<Renderer[]>();
            var lodTris = new List<int>();
            for (int lod = 0; lod < lodPaths.Count; lod++)
            {
                string path = lodPaths[lod];
                ImportModel(path);
                // Read/Write enabled so EditMode contract tests can inspect authored submesh/beacon vertex bounds.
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
                // Targets/debris are non-rocket FBX exports (Blender Z-up on the mesh node) -> Unity Y-up wrapper.
                inst.transform.localRotation = Quaternion.Euler(-90f, 0f, 0f);
                inst.transform.SetParent(root.transform, false);
                Renderer[] renderers = inst.GetComponentsInChildren<Renderer>(true);
                if (lod >= 2)
                {
                    foreach (Renderer r in renderers) r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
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
            var names = new List<string>();
            int slots = 0;
            foreach (Renderer r in lodRenderers[0])
            {
                foreach (Material m in r.sharedMaterials)
                {
                    slots++;
                    if (m != null && !names.Contains(m.name)) names.Add(m.name);
                }
            }
            names.Sort(StringComparer.Ordinal);
            ctx.Log.AppendLine($"[{ctx.Key}] {label}: {modelName} bounds center={b.center:F2} size={b.size:F2} min={b.min:F2} max={b.max:F2} renderers={root.GetComponentsInChildren<Renderer>(true).Length} lods={lodRenderers.Count} tris={string.Join("/", lodTris)} lod0Slots={slots} materials={string.Join(",", names)}");
            if (stats != null)
            {
                var lodStats = new List<Phase1LodStats>();
                for (int lod = 0; lod < lodRenderers.Count; lod++)
                {
                    var lodNames = new List<string>();
                    int lodSlots = 0;
                    foreach (Renderer r in lodRenderers[lod])
                    {
                        foreach (Material m in r.sharedMaterials)
                        {
                            lodSlots++;
                            if (m != null && !lodNames.Contains(m.name)) lodNames.Add(m.name);
                        }
                    }
                    lodNames.Sort(StringComparer.Ordinal);
                    lodStats.Add(new Phase1LodStats { level = lod, triangles = lodTris[lod], materialSlots = lodSlots, materials = lodNames.ToArray() });
                }
                stats.Add(new Phase2ModelStats
                {
                    stage = ctx.Key, model = modelName, kind = modelName.EndsWith("Debris") ? "debris" : "target",
                    prefabPath = prefabRelPath,
                    boundsSize = new[] { b.size.x, b.size.y, b.size.z },
                    boundsCenter = new[] { b.center.x, b.center.y, b.center.z },
                    boundsMin = new[] { b.min.x, b.min.y, b.min.z },
                    boundsMax = new[] { b.max.x, b.max.y, b.max.z },
                    lods = lodStats.ToArray(),
                });
            }
            EnsureFolder(Path.GetDirectoryName(prefabRelPath).Replace('\\', '/'));
            GameObject prefab = PrefabUtility.SaveAsPrefabAsset(root, prefabRelPath);
            UnityEngine.Object.DestroyImmediate(root);
            return prefab;
        }

        private static GameObject BuildPhase2Overlay(Phase2Stage stage, GameObject targetPrefab, GameObject debrisPrefab)
        {
            string folder = stage.Context.Prefabs + "/Environment";
            EnsureFolder(folder);
            string overlayPath = folder + "/" + stage.Title + "HardwareOverlay.prefab";
            var overlay = new GameObject(stage.Title + "HardwareOverlay");
            try
            {
                var presenter = overlay.AddComponent<StageHardwarePresenter>();
                presenter.targetPrefab = targetPrefab;
                presenter.debrisPrefab = debrisPrefab;
                return PrefabUtility.SaveAsPrefabAsset(overlay, overlayPath);
            }
            finally
            {
                UnityEngine.Object.DestroyImmediate(overlay);
            }
        }

        private static void WirePhase2StageConfig(Phase2Stage stage, GameObject overlayPrefab)
        {
            StageDefinition config = AssetDatabase.LoadAssetAtPath<StageDefinition>(stage.ConfigPath);
            if (config == null) throw new InvalidOperationException("Stage config missing: " + stage.ConfigPath);
            if (config.RocketModels == null || config.RocketModels.Length != 4 || config.RocketModels.Any(r => r == null) ||
                config.LauncherModels == null || config.LauncherModels.Length != 4 || config.LauncherModels.Any(l => l == null))
                throw new InvalidOperationException("Phase 1 vehicle wiring missing from " + stage.ConfigPath + "; run BuildPhase1Vehicles first");
            config.EnvironmentHardware = overlayPrefab;
            EditorUtility.SetDirty(config);
            AssetDatabase.SaveAssets();
            stage.Context.Log.AppendLine($"[{stage.Key}] Wired {stage.ConfigPath}: EnvironmentHardware={overlayPrefab.name} ({AssetDatabase.GetAssetPath(overlayPrefab)}); RocketModels[4]/LauncherModels[4] preserved");
        }

        /// <summary>Phase 2 entry point: builds 3 target + 3 debris prefabs (3 LODs each), stage target materials,
        /// per-stage overlay presenter prefabs and wires Stage02/03/04 EnvironmentHardware.
        /// Batch: -batchmode -nographics -quit -executeMethod RocketGame.Editor.HardwareBuilder.BuildPhase2Targets</summary>
        public static void BuildPhase2Targets()
        {
            Directory.CreateDirectory(Path.GetDirectoryName(Phase2LogPath));
            var log = new StringBuilder();
            try
            {
                AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
                Shader lit = Shader.Find("Universal Render Pipeline/Lit");
                if (lit == null) throw new InvalidOperationException("URP/Lit shader missing");
                List<Phase2Stage> stages = BuildPhase2Stages(log, lit);
                var allStats = new List<Phase2ModelStats>();
                foreach (Phase2Stage stage in stages)
                {
                    CreateStageMaterials(stage.Context);
                    EnsureFolder(stage.Context.Prefabs + "/Targets");
                    GameObject targetPrefab = CreateStageTargetPrefab(stage.Context, stage.TargetModel, stage.TargetRootName, "Target", allStats);
                    GameObject debrisPrefab = CreateStageTargetPrefab(stage.Context, stage.DebrisModel, stage.DebrisRootName, "Debris", allStats);
                    GameObject overlayPrefab = BuildPhase2Overlay(stage, targetPrefab, debrisPrefab);
                    log.AppendLine($"[{stage.Key}] Overlay: {AssetDatabase.GetAssetPath(overlayPrefab)} targetPrefab={targetPrefab.name} debrisPrefab={debrisPrefab.name}");
                    WirePhase2StageConfig(stage, overlayPrefab);
                }
                if (allStats.Count == 6)
                {
                    var statsFile = new Phase2StatsFile { models = allStats.ToArray() };
                    File.WriteAllText(Phase2StatsPath, JsonUtility.ToJson(statsFile, true));
                    log.AppendLine("Wrote " + Phase2StatsPath + " (" + allStats.Count + " models)");
                }
                else
                {
                    throw new InvalidOperationException("Expected 6 Phase 2 models, built " + allStats.Count);
                }
                AssetDatabase.SaveAssets();
                log.AppendLine("RESULT: PASS");
            }
            catch (Exception ex)
            {
                log.AppendLine("EXCEPTION: " + ex);
                log.AppendLine("RESULT: FAIL");
                File.WriteAllText(Phase2LogPath, log.ToString());
                throw;
            }
            File.WriteAllText(Phase2LogPath, log.ToString());
            Debug.Log("HardwareBuilder: Phase 2 targets build completed. Log: " + Phase2LogPath);
        }
    }
}
