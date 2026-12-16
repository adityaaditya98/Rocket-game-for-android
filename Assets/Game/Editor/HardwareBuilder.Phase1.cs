using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEngine;

namespace RocketGame.Editor
{
    /// <summary>Phase 1 stage-generalized vehicle builder: Arctic Harbor / Volcanic Canyon / Megapolis Atoll
    /// rockets (4 tiers each) and launchers (4 tiers each). Reuses the Desert helpers in HardwareBuilder.cs
    /// (ImportModel, CountTriangles, CombinedBounds, FindDeep, EnsureFolder) and builds stage-local material
    /// palettes, FBX import/remap, LODGroup wrapper prefabs and Stage02/03/04 config wiring.
    /// Desert Phase 0.5 build path in HardwareBuilder.BuildDesertPhase05 is untouched.</summary>
    public static partial class HardwareBuilder
    {
        private const string Phase1LogPath = "docs/real-hardware/phase1/unity-build-log.txt";

        private enum MatKind { Painted, Surface, Flat, Emissive }

        private sealed class MatSpec
        {
            public string Name;
            public MatKind Kind;
            public SurfaceId Surface;
            public Color32 Color;
            public Color? Tint;
            public float Metallic;
            public float Smoothness;
            public Color BaseColor;
            public Color Emission;
            public float Intensity;

            public static MatSpec Paint(string name, Color32 c) => new MatSpec { Name = name, Kind = MatKind.Painted, Color = c };
            public static MatSpec Surf(string name, SurfaceId id, Color? tint = null) => new MatSpec { Name = name, Kind = MatKind.Surface, Surface = id, Tint = tint };
            public static MatSpec Concrete(string name) => new MatSpec { Name = name, Kind = MatKind.Surface, Surface = SurfaceId.Concrete, Tint = null };
            public static MatSpec FlatMat(string name, Color c, float metallic, float smooth) => new MatSpec { Name = name, Kind = MatKind.Flat, BaseColor = c, Metallic = metallic, Smoothness = smooth };
            public static MatSpec Emit(string name, Color baseColor, Color emission, float intensity) => new MatSpec { Name = name, Kind = MatKind.Emissive, BaseColor = baseColor, Emission = emission, Intensity = intensity };
        }

        private sealed class StageContext
        {
            public string Key;
            public string Root;
            public string Models => Root + "/Models";
            public string Mats => Root + "/Materials";
            public string Prefabs => Root + "/Prefabs";
            public string RocketModelPrefix;
            public string LauncherModelPrefix;
            public string RocketRootPrefix;
            public string LauncherRootPrefix;
            public string ConfigPath;
            public string SourceLabel;
            public readonly Dictionary<string, Material> MaterialMap = new Dictionary<string, Material>();
            public readonly List<MatSpec> Palette = new List<MatSpec>();
            public Shader UrpLit;
            public StringBuilder Log;
        }

        [Serializable]
        private sealed class Phase1LodStats
        {
            public int level;
            public int triangles;
            public int materialSlots;
            public string[] materials;
        }

        [Serializable]
        private sealed class Phase1ModelStats
        {
            public string stage;
            public string model;
            public bool rocket;
            public string prefabPath;
            public float[] boundsSize;
            public float[] boundsCenter;
            public Phase1LodStats[] lods;
            public float[] nozzleLocalPosition;
            public float[] nozzleLocalEuler;
        }

        [Serializable]
        private sealed class Phase1StatsFile
        {
            public string generatedBy = "RocketGame.Editor.HardwareBuilder.BuildPhase1Vehicles";
            public Phase1ModelStats[] models;
        }

        private static readonly Color ArcticFrost = new Color(0.88f, 0.96f, 1.04f);
        private static readonly Color WarmDarkMetal = new Color(0.46f, 0.43f, 0.42f);
        private static readonly Color CopperTint = new Color(1.0f, 0.56f, 0.34f);

        private static List<StageContext> BuildStageContexts(StringBuilder log, Shader lit)
        {
            var contexts = new List<StageContext>();
            // ---------------- Arctic Harbor (Stage02) ----------------
            var arctic = new StageContext
            {
                Key = "arctic", Root = "Assets/Game/Content/Hardware/Arctic",
                RocketModelPrefix = "FrostPike", LauncherModelPrefix = "ArcticLauncher",
                RocketRootPrefix = "FrostPike_Hardware_Tier", LauncherRootPrefix = "ArcticLauncher_Hardware_Tier",
                ConfigPath = "Assets/Game/Levels/Stage02_ArcticHarbor/Stage02_ArcticHarbor_Config.asset",
                SourceLabel = "Arctic Harbor", UrpLit = lit, Log = log
            };
            arctic.Palette.AddRange(new[]
            {
                MatSpec.Paint("Hull_Ivory", new Color32(232, 233, 228, 255)),
                MatSpec.Paint("Hull_Orange", new Color32(34, 52, 88, 255)),
                MatSpec.Paint("Hull_Cyan", new Color32(86, 190, 212, 255)),
                MatSpec.Surf("Metal_Dark", SurfaceId.Gunmetal, new Color(0.50f, 0.56f, 0.62f)),
                MatSpec.Surf("Glass_Ice", SurfaceId.Glass, new Color32(66, 176, 208, 255)),
                MatSpec.Surf("Ice_Frost", SurfaceId.Snow, ArcticFrost),
                MatSpec.Emit("Emit_Cyan", new Color(0.20f, 0.52f, 0.60f), new Color(0.30f, 0.86f, 1.0f), 7.0f),
                MatSpec.Paint("Launcher_Sand", new Color32(198, 208, 216, 255)),
                MatSpec.Paint("Launcher_Olive", new Color32(214, 96, 34, 255)),
                MatSpec.Surf("Launcher_Dark", SurfaceId.Gunmetal, new Color(0.42f, 0.47f, 0.52f)),
                MatSpec.Surf("Glass_Dark", SurfaceId.Glass, new Color32(28, 46, 62, 255)),
                MatSpec.Surf("Launcher_Ice", SurfaceId.Snow, ArcticFrost),
                MatSpec.Emit("Launcher_Emit", new Color(0.20f, 0.52f, 0.60f), new Color(0.34f, 0.88f, 1.0f), 6.5f),
            });
            contexts.Add(arctic);

            // ---------------- Volcanic Canyon (Stage03) ----------------
            var volcanic = new StageContext
            {
                Key = "volcanic", Root = "Assets/Game/Content/Hardware/Volcanic",
                RocketModelPrefix = "CinderHauler", LauncherModelPrefix = "VolcanicLauncher",
                RocketRootPrefix = "CinderHauler_Hardware_Tier", LauncherRootPrefix = "VolcanicLauncher_Hardware_Tier",
                ConfigPath = "Assets/Game/Levels/Stage03_VolcanicCanyon/Stage03_VolcanicCanyon_Config.asset",
                SourceLabel = "Volcanic Canyon", UrpLit = lit, Log = log
            };
            volcanic.Palette.AddRange(new[]
            {
                MatSpec.Paint("Hull_Ivory", new Color32(62, 56, 58, 255)),
                MatSpec.Paint("Hull_Orange", new Color32(150, 66, 42, 255)),
                MatSpec.Surf("Metal_Copper", SurfaceId.BrushedSteel, CopperTint),
                MatSpec.Surf("Metal_Dark", SurfaceId.Gunmetal, WarmDarkMetal),
                MatSpec.Surf("Glass_Dark", SurfaceId.Glass, new Color32(52, 34, 26, 255)),
                MatSpec.Surf("Soot_Charred", SurfaceId.DarkSteel, new Color(0.30f, 0.26f, 0.25f)),
                MatSpec.Emit("Emit_Ember", new Color(0.38f, 0.12f, 0.03f), new Color(1.0f, 0.52f, 0.14f), 8.5f),
                MatSpec.Paint("Launcher_Sand", new Color32(60, 54, 55, 255)),
                MatSpec.Paint("Launcher_Olive", new Color32(164, 70, 38, 255)),
                MatSpec.Surf("Launcher_Dark", SurfaceId.Gunmetal, WarmDarkMetal),
                MatSpec.Surf("Soot_Ash", SurfaceId.DarkSteel, new Color(0.30f, 0.27f, 0.26f)),
                MatSpec.Emit("Launcher_Emit", new Color(0.38f, 0.12f, 0.03f), new Color(1.0f, 0.54f, 0.14f), 8.0f),
            });
            contexts.Add(volcanic);

            // ---------------- Megapolis Atoll (Stage04) ----------------
            var megapolis = new StageContext
            {
                Key = "megapolis", Root = "Assets/Game/Content/Hardware/Megapolis",
                RocketModelPrefix = "SkylineDart", LauncherModelPrefix = "MegapolisLauncher",
                RocketRootPrefix = "SkylineDart_Hardware_Tier", LauncherRootPrefix = "MegapolisLauncher_Hardware_Tier",
                ConfigPath = "Assets/Game/Levels/Stage04_MegapolisAtoll/Stage04_MegapolisAtoll_Config.asset",
                SourceLabel = "Megapolis Atoll", UrpLit = lit, Log = log
            };
            megapolis.Palette.AddRange(new[]
            {
                MatSpec.Paint("Hull_Ivory", new Color32(52, 60, 82, 255)),
                MatSpec.Paint("Hull_Orange", new Color32(36, 176, 168, 255)),
                MatSpec.Surf("Metal_Dark", SurfaceId.Gunmetal, new Color(0.42f, 0.46f, 0.54f)),
                MatSpec.Surf("Metal_Steel", SurfaceId.BrushedSteel, null),
                MatSpec.Surf("Metal_Race", SurfaceId.DarkSteel, new Color(0.50f, 0.54f, 0.62f)),
                MatSpec.Surf("Glass_Blue", SurfaceId.Glass, new Color32(66, 138, 176, 255)),
                MatSpec.Emit("Emit_Ion", new Color(0.10f, 0.30f, 0.52f), new Color(0.26f, 0.68f, 1.0f), 8.0f),
                MatSpec.Paint("Launcher_Sand", new Color32(150, 166, 182, 255)),
                MatSpec.Paint("Launcher_Olive", new Color32(225, 176, 42, 255)),
                MatSpec.Surf("Launcher_Dark", SurfaceId.Gunmetal, new Color(0.42f, 0.46f, 0.54f)),
                MatSpec.Concrete("Concrete_Base"),
                MatSpec.Emit("Launcher_Emit", new Color(0.22f, 0.52f, 0.56f), new Color(0.42f, 0.90f, 1.0f), 7.0f),
            });
            contexts.Add(megapolis);
            return contexts;
        }

        private static void CreateStageMaterials(StageContext ctx)
        {
            EnsureFolder(ctx.Mats);
            ctx.MaterialMap.Clear();
            foreach (MatSpec spec in ctx.Palette)
            {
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
                ctx.MaterialMap[spec.Name] = existing;
            }
            AssetDatabase.SaveAssets();
            ctx.Log.AppendLine($"[{ctx.Key}] Materials created: {ctx.MaterialMap.Count} in {ctx.Mats}");
        }

        private static Material ResolveStageMaterial(StageContext ctx, Material source)
        {
            if (source == null) return ctx.MaterialMap["Metal_Dark"];
            string n = source.name.Replace(" (Instance)", "");
            if (ctx.MaterialMap.TryGetValue(n, out Material hit)) return hit;
            ctx.Log.AppendLine($"[{ctx.Key}] WARN unmapped FBX material: {n}");
            return ctx.MaterialMap.TryGetValue("Metal_Dark", out Material fallback) ? fallback : ctx.MaterialMap.Values.First();
        }

        private static void RemapStageMaterials(StageContext ctx, GameObject root)
        {
            foreach (Renderer renderer in root.GetComponentsInChildren<Renderer>(true))
            {
                Material[] mats = renderer.sharedMaterials;
                for (int i = 0; i < mats.Length; i++) mats[i] = ResolveStageMaterial(ctx, mats[i]);
                renderer.sharedMaterials = mats;
            }
        }

        private static int CountRendererSlots(GameObject model)
        {
            int slots = 0;
            foreach (Renderer r in model.GetComponentsInChildren<Renderer>(true)) slots += r.sharedMaterials.Length;
            return slots;
        }

        private static GameObject CreateStageVehiclePrefab(StageContext ctx, string modelName, bool rocket, string rootName, string label, List<Phase1ModelStats> stats)
        {
            string fbxPath = ctx.Models + "/Vehicles/" + modelName + ".fbx";
            string prefabRelPath = ctx.Prefabs + "/Vehicles/" + modelName + ".prefab";
            if (!File.Exists(Path.Combine(Application.dataPath, "..", fbxPath)))
                throw new FileNotFoundException("Missing phase 1 model: " + fbxPath);
            var lodPaths = new List<string> { fbxPath };
            for (int lod = 1; lod <= 2; lod++)
            {
                string candidate = ctx.Models + "/LODs/" + modelName + "_LOD" + lod + ".fbx";
                if (!File.Exists(Path.Combine(Application.dataPath, "..", candidate)))
                    throw new FileNotFoundException("Missing phase 1 LOD model: " + candidate);
                lodPaths.Add(candidate);
            }

            GameObject root = new GameObject(rootName);
            var lodRenderers = new List<Renderer[]>();
            var lodTris = new List<int>();
            for (int lod = 0; lod < lodPaths.Count; lod++)
            {
                string path = lodPaths[lod];
                ImportModel(path);
                GameObject fbx = AssetDatabase.LoadAssetAtPath<GameObject>(path);
                if (fbx == null) throw new InvalidOperationException("FBX failed to load: " + path);
                GameObject inst = UnityEngine.Object.Instantiate(fbx);
                inst.name = "Model_LOD" + lod;
                inst.transform.position = Vector3.zero;
                inst.transform.rotation = Quaternion.identity;
                inst.transform.localScale = Vector3.one;
                RemapStageMaterials(ctx, inst);
                if (rocket && lod == 0)
                {
                    Transform anchor = FindDeep(inst.transform, "Nozzle anchor");
                    if (anchor == null)
                    {
                        var go = new GameObject("Nozzle anchor");
                        anchor = go.transform;
                        anchor.SetParent(inst.transform, false);
                    }
                    anchor.localPosition = new Vector3(0f, 0.02f, -2.97f);
                    anchor.localRotation = Quaternion.Euler(0f, 180f, 0f);
                }
                if (rocket && lod > 0)
                {
                    // Keep the nozzle anchor contract single-valued: only LOD0 exposes the anchor.
                    Transform stale = FindDeep(inst.transform, "Nozzle anchor");
                    if (stale != null) UnityEngine.Object.DestroyImmediate(stale.gameObject);
                }
                if (!rocket)
                {
                    // Non-rocket FBX exports keep Blender Z-up on the mesh node; convert to Unity Y-up like Desert launchers.
                    inst.transform.localRotation = Quaternion.Euler(-90f, 0f, 0f);
                }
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
            ctx.Log.AppendLine($"[{ctx.Key}] {label}: {modelName} bounds center={b.center:F2} size={b.size:F2} renderers={root.GetComponentsInChildren<Renderer>(true).Length} lods={lodRenderers.Count} tris={string.Join("/", lodTris)} lod0Slots={lodRenderers[0].FirstOrDefault()?.sharedMaterials.Length ?? 0}");
            Transform anchorTransform = rocket ? FindDeep(root.transform, "Nozzle anchor") : null;
            if (anchorTransform != null)
            {
                ctx.Log.AppendLine($"[{ctx.Key}]   Nozzle anchor localPosition={anchorTransform.localPosition:F2} localEuler={anchorTransform.localEulerAngles:F0}");
            }
            if (stats != null)
            {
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
                    }
                    names.Sort(StringComparer.Ordinal);
                    lodStats.Add(new Phase1LodStats { level = lod, triangles = lodTris[lod], materialSlots = slots, materials = names.ToArray() });
                }
                stats.Add(new Phase1ModelStats
                {
                    stage = ctx.Key, model = modelName, rocket = rocket, prefabPath = prefabRelPath,
                    boundsSize = new[] { b.size.x, b.size.y, b.size.z },
                    boundsCenter = new[] { b.center.x, b.center.y, b.center.z },
                    lods = lodStats.ToArray(),
                    nozzleLocalPosition = anchorTransform != null ? new[] { anchorTransform.localPosition.x, anchorTransform.localPosition.y, anchorTransform.localPosition.z } : null,
                    nozzleLocalEuler = anchorTransform != null ? new[] { anchorTransform.localEulerAngles.x, anchorTransform.localEulerAngles.y, anchorTransform.localEulerAngles.z } : null,
                });
            }
            EnsureFolder(Path.GetDirectoryName(prefabRelPath).Replace('\\', '/'));
            GameObject prefab = PrefabUtility.SaveAsPrefabAsset(root, prefabRelPath);
            UnityEngine.Object.DestroyImmediate(root);
            return prefab;
        }

        private static bool StageModelsPresent(StageContext ctx)
        {
            for (int t = 0; t < 4; t++)
            {
                if (!File.Exists(Path.Combine(Application.dataPath, "..", ctx.Models + "/Vehicles/" + ctx.RocketModelPrefix + "_Tier" + t + ".fbx"))) return false;
                if (!File.Exists(Path.Combine(Application.dataPath, "..", ctx.Models + "/Vehicles/" + ctx.LauncherModelPrefix + "_Tier" + t + ".fbx"))) return false;
            }
            return true;
        }

        private static void WireStageVehicleConfig(StageContext ctx, GameObject[] rockets, GameObject[] launchers)
        {
            StageDefinition config = AssetDatabase.LoadAssetAtPath<StageDefinition>(ctx.ConfigPath);
            if (config == null) throw new InvalidOperationException("Stage config missing: " + ctx.ConfigPath);
            config.RocketModels = rockets;
            config.LauncherModels = launchers;
            // Phase 1 scope: EnvironmentHardware, targets and audio remain legacy/untouched until later phases.
            EditorUtility.SetDirty(config);
            AssetDatabase.SaveAssets();
            ctx.Log.AppendLine($"[{ctx.Key}] Wired {ctx.ConfigPath}: RocketModels[4]={string.Join(",", rockets.Select(r => r != null ? r.name : "null"))} LauncherModels[4]={string.Join(",", launchers.Select(l => l != null ? l.name : "null"))}");
        }

        /// <summary>Phase 1 entry point: builds all 12 rockets + 12 launchers (Arctic / Volcanic / Megapolis),
        /// wrapper prefabs with LODGroups, stage materials and Stage02/03/04 config wiring.
        /// Batch: -batchmode -nographics -quit -executeMethod RocketGame.Editor.HardwareBuilder.BuildPhase1Vehicles</summary>
        public static void BuildPhase1Vehicles()
        {
            Directory.CreateDirectory(Path.GetDirectoryName(Phase1LogPath));
            var log = new StringBuilder();
            try
            {
                AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
                Shader lit = Shader.Find("Universal Render Pipeline/Lit");
                if (lit == null) throw new InvalidOperationException("URP/Lit shader missing");
                List<StageContext> contexts = BuildStageContexts(log, lit);
                var allStats = new List<Phase1ModelStats>();
                bool allStagesBuilt = true;
                foreach (StageContext ctx in contexts)
                {
                    CreateStageMaterials(ctx);
                    EnsureFolder(ctx.Prefabs + "/Vehicles");
                    if (!StageModelsPresent(ctx))
                    {
                        log.AppendLine($"[{ctx.Key}] SKIP: Phase 1 vehicle FBX set not present yet; materials staged in {ctx.Mats}");
                        allStagesBuilt = false;
                        continue;
                    }
                    var rockets = new GameObject[4];
                    var launchers = new GameObject[4];
                    for (int t = 0; t < 4; t++)
                    {
                        rockets[t] = CreateStageVehiclePrefab(ctx, ctx.RocketModelPrefix + "_Tier" + t, true, ctx.RocketRootPrefix + t, "Rocket tier " + t, allStats);
                        launchers[t] = CreateStageVehiclePrefab(ctx, ctx.LauncherModelPrefix + "_Tier" + t, false, ctx.LauncherRootPrefix + t, "Launcher tier " + t, allStats);
                    }
                    WireStageVehicleConfig(ctx, rockets, launchers);
                }
                if (allStagesBuilt && allStats.Count == 24)
                {
                    var statsFile = new Phase1StatsFile { models = allStats.ToArray() };
                    File.WriteAllText("docs/real-hardware/phase1/unity-mesh-stats.json", JsonUtility.ToJson(statsFile, true));
                    log.AppendLine("Wrote docs/real-hardware/phase1/unity-mesh-stats.json (" + allStats.Count + " models)");
                }
                AssetDatabase.SaveAssets();
                log.AppendLine("RESULT: PASS");
            }
            catch (Exception ex)
            {
                log.AppendLine("EXCEPTION: " + ex);
                log.AppendLine("RESULT: FAIL");
                File.WriteAllText(Phase1LogPath, log.ToString());
                throw;
            }
            File.WriteAllText(Phase1LogPath, log.ToString());
            Debug.Log("HardwareBuilder: Phase 1 vehicles build completed. Log: " + Phase1LogPath);
        }
    }
}
