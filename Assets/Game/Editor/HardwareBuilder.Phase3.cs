using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEngine;

namespace RocketGame.Editor
{
    /// <summary>Phase 3 builder: Arctic Harbor / Volcanic Canyon / Megapolis Atoll authored world landmarks,
    /// repeat props, moving-hazard hardware bodies, cliffs/city backdrop and launch-site kits. Creates wrapper
    /// prefabs (collider-free, per-entry LODs/material budgets) plus the per-stage overlay children fitted to
    /// the untouched legacy colliders/renderer bounds and wires Stage02/03/04 EnvironmentHardware.</summary>
    public static partial class HardwareBuilder
    {
        private const string Phase3LogPath = "docs/real-hardware/phase3/unity-build-log.txt";
        private const string Phase3StatsPath = "docs/real-hardware/phase3/unity-mesh-stats.json";

        private sealed class Phase3Budget
        {
            public int Lods, Lod0Tris, Lod1Tris, Lod2Tris, MaterialsMax, ShadowLodMax;
        }

        private static readonly Phase3Budget HeroBudget = new Phase3Budget { Lods = 3, Lod0Tris = 45000, Lod1Tris = 12000, Lod2Tris = 3000, MaterialsMax = 4, ShadowLodMax = 1 };
        private static readonly Phase3Budget MidBudget = new Phase3Budget { Lods = 2, Lod0Tris = 20000, Lod1Tris = 5000, Lod2Tris = 0, MaterialsMax = 3, ShadowLodMax = 1 };
        private static readonly Phase3Budget RepeatBudget = new Phase3Budget { Lods = 2, Lod0Tris = 8000, Lod1Tris = 2000, Lod2Tris = 0, MaterialsMax = 2, ShadowLodMax = 0 };

        private sealed class Phase3ModelSpec
        {
            public string Stage, Title, Name, Entry, Category;
            public Phase3Budget Budget;
            public string PrefabRelPath;
            public GameObject Prefab;
        }

        private sealed class Phase3StageSpec
        {
            public string Key, Title, Root, ConfigPath, LegacyEnvPath, TargetPrefabPath, DebrisPrefabPath;
            public float LaunchY, GroundY;
        }

        [Serializable]
        private sealed class Phase3ModelStats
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
        private sealed class Phase3OverlayStats
        {
            public string stage;
            public string overlayPath;
            public int childCount;
            public int movingHazardChildren;
            public int detailsChildren;
            public string[] childNames;
        }

        [Serializable]
        private sealed class Phase3StatsFile
        {
            public string generatedBy = "RocketGame.Editor.HardwareBuilder.BuildPhase3Worlds";
            public Phase3ModelStats[] models;
            public Phase3OverlayStats[] overlays;
        }

        private static List<Phase3StageSpec> Phase3Stages() => new List<Phase3StageSpec>
        {
            new Phase3StageSpec
            {
                Key = "arctic", Title = "Arctic", Root = "Assets/Game/Content/Hardware/Arctic",
                ConfigPath = "Assets/Game/Levels/Stage02_ArcticHarbor/Stage02_ArcticHarbor_Config.asset",
                LegacyEnvPath = "Assets/Game/Levels/Stage02_ArcticHarbor/Prefabs/Generated_Environment.prefab",
                TargetPrefabPath = "Assets/Game/Content/Hardware/Arctic/Prefabs/Targets/IceboundFortress.prefab",
                DebrisPrefabPath = "Assets/Game/Content/Hardware/Arctic/Prefabs/Targets/IceboundFortressDebris.prefab",
                LaunchY = 9f, GroundY = 9f - 2.4f,
            },
            new Phase3StageSpec
            {
                Key = "volcanic", Title = "Volcanic", Root = "Assets/Game/Content/Hardware/Volcanic",
                ConfigPath = "Assets/Game/Levels/Stage03_VolcanicCanyon/Stage03_VolcanicCanyon_Config.asset",
                LegacyEnvPath = "Assets/Game/Levels/Stage03_VolcanicCanyon/Prefabs/Generated_Environment.prefab",
                TargetPrefabPath = "Assets/Game/Content/Hardware/Volcanic/Prefabs/Targets/MagmaStronghold.prefab",
                DebrisPrefabPath = "Assets/Game/Content/Hardware/Volcanic/Prefabs/Targets/MagmaStrongholdDebris.prefab",
                LaunchY = 12f, GroundY = 12f - 2.4f,
            },
            new Phase3StageSpec
            {
                Key = "megapolis", Title = "Megapolis", Root = "Assets/Game/Content/Hardware/Megapolis",
                ConfigPath = "Assets/Game/Levels/Stage04_MegapolisAtoll/Stage04_MegapolisAtoll_Config.asset",
                LegacyEnvPath = "Assets/Game/Levels/Stage04_MegapolisAtoll/Prefabs/Generated_Environment.prefab",
                TargetPrefabPath = "Assets/Game/Content/Hardware/Megapolis/Prefabs/Targets/OffshoreCommandCitadel.prefab",
                DebrisPrefabPath = "Assets/Game/Content/Hardware/Megapolis/Prefabs/Targets/OffshoreCommandCitadelDebris.prefab",
                LaunchY = 12f, GroundY = 12f - 2.4f,
            },
        };

        private static List<Phase3ModelSpec> Phase3Models(string stageKey, string title)
        {
            var list = new List<Phase3ModelSpec>();
            void Add(string name, string entry, string category)
            {
                list.Add(new Phase3ModelSpec
                {
                    Stage = stageKey, Title = title, Name = name, Entry = entry, Category = category,
                    Budget = category == "hero" ? HeroBudget : category == "mid" ? MidBudget : RepeatBudget,
                    PrefabRelPath = "Assets/Game/Content/Hardware/" + title + "/Prefabs/World/" + name + ".prefab",
                });
            }
            if (stageKey == "arctic")
            {
                Add("IceNeedle_A", "landmark.arctic.ice_needles", "hero");
                Add("IceNeedle_B", "landmark.arctic.ice_needles", "hero");
                Add("IceNeedle_C", "landmark.arctic.ice_needles", "hero");
                Add("IcebergSlalom_A", "landmark.arctic.iceberg_slalom", "hero");
                Add("IcebergSlalom_B", "landmark.arctic.iceberg_slalom", "hero");
                Add("IcebergSlalom_C", "landmark.arctic.iceberg_slalom", "hero");
                Add("CalvingArch", "landmark.arctic.calving_arch", "hero");
                Add("FrozenTrawler", "landmark.arctic.frozen_trawler", "mid");
                Add("TwinBerg_A", "landmark.arctic.twin_bergs", "hero");
                Add("TwinBerg_B", "landmark.arctic.twin_bergs", "hero");
                Add("GuideBuoy", "landmark.arctic.guide_buoys", "repeat");
                Add("ChannelBeacon", "landmark.arctic.guide_buoys", "repeat");
                Add("IceCliff_A", "landmark.arctic.environment", "hero");
                Add("IceCliff_B", "landmark.arctic.environment", "hero");
                Add("LaunchOperations", "landmark.arctic.environment", "hero");
                Add("RadarArray", "landmark.arctic.environment", "hero");
                Add("LookoutTower", "landmark.arctic.environment", "hero");
                Add("BaseProps", "landmark.arctic.environment", "hero");
            }
            else if (stageKey == "volcanic")
            {
                for (int i = 1; i <= 5; i++) Add("BasaltArch_" + i, "landmark.volcanic.basalt_arches", "hero");
                for (int i = 1; i <= 5; i++) Add("BasaltTooth_" + i, "landmark.volcanic.basalt_teeth", "mid");
                Add("VolcanicPlug", "landmark.volcanic.plug_tunnel", "hero");
                Add("GeyserPlume", "landmark.volcanic.geysers", "repeat");
                Add("GeyserVent", "landmark.volcanic.geysers", "repeat");
                Add("BasaltCliff_A", "landmark.volcanic.launch_env", "hero");
                Add("BasaltCliff_B", "landmark.volcanic.launch_env", "hero");
                Add("VolcanicLaunchOperations", "landmark.volcanic.launch_env", "hero");
                Add("VolcanicRadarArray", "landmark.volcanic.launch_env", "hero");
                Add("VolcanicLookoutTower", "landmark.volcanic.launch_env", "hero");
                Add("VolcanicBaseProps", "landmark.volcanic.launch_env", "hero");
            }
            else
            {
                Add("CargoDock", "landmark.megapolis.cargo_dock", "hero");
                for (int i = 1; i <= 6; i++) Add("BridgeDeck_" + i, "landmark.megapolis.bridge_decks", "mid");
                Add("DowntownHeroTower", "landmark.megapolis.skyline", "hero");
                Add("SkylineCluster1", "landmark.megapolis.skyline", "hero");
                Add("SkylineCluster3", "landmark.megapolis.skyline", "hero");
                Add("SkylineCluster4", "landmark.megapolis.skyline", "hero");
                Add("SkylineCluster5", "landmark.megapolis.skyline", "hero");
                Add("FinanceSkybridge", "landmark.megapolis.skybridges", "hero");
                Add("DowntownSkybridge", "landmark.megapolis.skybridges", "hero");
                Add("CargoAirship", "landmark.megapolis.airship", "hero");
                Add("MaglevTrain", "landmark.megapolis.maglev", "hero");
                Add("CityQuay", "landmark.megapolis.launch_env", "hero");
                Add("CityTower_A", "landmark.megapolis.launch_env", "hero");
                Add("CityTower_B", "landmark.megapolis.launch_env", "hero");
                Add("CityLaunchOperations", "landmark.megapolis.launch_env", "hero");
                Add("CityRadarArray", "landmark.megapolis.launch_env", "hero");
                Add("CityLookoutTower", "landmark.megapolis.launch_env", "hero");
                Add("CityBaseProps", "landmark.megapolis.launch_env", "hero");
            }
            return list;
        }

        // ------------------------------------------------------------------ Phase 3 material helpers
        private static StageContext Phase3Context(Phase3StageSpec stage, Shader lit, StringBuilder log)
        {
            var ctx = new StageContext
            {
                Key = stage.Key, Root = stage.Root, ConfigPath = stage.ConfigPath, SourceLabel = stage.Title,
                UrpLit = lit, Log = log,
            };
            return ctx;
        }

        private static Material RequireExistingMaterial(StageContext ctx, string name)
        {
            string path = ctx.Mats + "/" + name + ".mat";
            Material m = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (m == null) throw new InvalidOperationException("Phase 2 material missing: " + path + " (run Phase 2 target build first)");
            ctx.MaterialMap[name] = m;
            return m;
        }

        private static Material EnsureNewPhase3Material(StageContext ctx, MatSpec spec)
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
            ctx.Log.AppendLine($"[{ctx.Key}] New Phase 3 material: {spec.Name} ({path})");
            return existing;
        }

        private static void BuildPhase3MaterialMap(Phase3StageSpec stage, StageContext ctx)
        {
            ctx.MaterialMap.Clear();
            if (stage.Key == "arctic")
            {
                foreach (string n in new[] { "Arctic_Ice", "Arctic_Concrete", "Arctic_Armor", "Arctic_Steel", "Arctic_Glass", "Arctic_Emit_Warm", "Arctic_Emit_Cool", "Emit_Gold" })
                    RequireExistingMaterial(ctx, n);
                EnsureNewPhase3Material(ctx, MatSpec.Surf("Arctic_IceBlue", SurfaceId.Ice, new Color(0.56f, 0.80f, 1.0f)));
                EnsureNewPhase3Material(ctx, MatSpec.Surf("Arctic_IceDeep", SurfaceId.Ice, new Color(0.20f, 0.42f, 0.72f)));
            }
            else if (stage.Key == "volcanic")
            {
                foreach (string n in new[] { "Volcanic_Basalt", "Volcanic_Concrete", "Volcanic_Armor", "Volcanic_Steel", "Volcanic_Copper", "Volcanic_Glass", "Volcanic_Emit_Ember", "Emit_CyanWhite" })
                    RequireExistingMaterial(ctx, n);
                EnsureNewPhase3Material(ctx, MatSpec.Surf("Volcanic_Charred", SurfaceId.CharredRock, new Color(0.56f, 0.53f, 0.52f)));
                EnsureNewPhase3Material(ctx, MatSpec.Surf("Volcanic_Lava", SurfaceId.LavaCrust, null));
            }
            else
            {
                foreach (string n in new[] { "Megapolis_Concrete", "Megapolis_Armor", "Megapolis_DeckSteel", "Megapolis_DarkSteel", "Megapolis_Glass", "Megapolis_Emit_Warm", "Megapolis_Emit_Cool", "Emit_Gold" })
                    RequireExistingMaterial(ctx, n);
                EnsureNewPhase3Material(ctx, MatSpec.Surf("Megapolis_Facade", SurfaceId.CityFacade, new Color(0.72f, 0.80f, 0.94f)));
                EnsureNewPhase3Material(ctx, MatSpec.Paint("Megapolis_ShipHull", new Color32(66, 82, 106, 255)));
                EnsureNewPhase3Material(ctx, MatSpec.Paint("Megapolis_ContainerOrange", new Color32(232, 96, 28, 255)));
                EnsureNewPhase3Material(ctx, MatSpec.Paint("Megapolis_ContainerTeal", new Color32(20, 148, 148, 255)));
            }
            ctx.Log.AppendLine($"[{ctx.Key}] Phase 3 material palette resolved: {ctx.MaterialMap.Count} materials");
            // Phase 5 release hardening: repeated Megapolis city-kit instances share meshes/materials; enabling
            // GPU instancing on their materials keeps draw calls inside the flight budget on device. Repro: a clean
            // generator run sets the same flag as Phase5ContentBuilder.EnableBackdropInstancing.
            foreach (string instancedName in Phase5ContentBuilder.InstancedMegapolisMaterials)
            {
                if (ctx.MaterialMap.TryGetValue(instancedName, out Material instancedMaterial) && instancedMaterial != null
                    && !instancedMaterial.enableInstancing)
                {
                    instancedMaterial.enableInstancing = true;
                    EditorUtility.SetDirty(instancedMaterial);
                }
            }
        }

        // ------------------------------------------------------------------ Phase 3 world prefab creation
        private static GameObject CreatePhase3WorldPrefab(StageContext ctx, Phase3ModelSpec spec, List<Phase3ModelStats> stats)
        {
            string fbxPath = ctx.Models + "/World/" + spec.Name + ".fbx";
            if (!File.Exists(Path.Combine(Application.dataPath, "..", fbxPath)))
                throw new FileNotFoundException("Missing Phase 3 model: " + fbxPath);
            var lodPaths = new List<string> { fbxPath };
            for (int lod = 1; lod < spec.Budget.Lods; lod++)
            {
                string candidate = ctx.Models + "/LODs/" + spec.Name + "_LOD" + lod + ".fbx";
                if (!File.Exists(Path.Combine(Application.dataPath, "..", candidate)))
                    throw new FileNotFoundException("Missing Phase 3 LOD model: " + candidate);
                lodPaths.Add(candidate);
            }
            string rootName = spec.Name + "_Hardware";
            GameObject root = new GameObject(rootName);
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
                if (lod > spec.Budget.ShadowLodMax)
                    foreach (Renderer r in renderers) r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                lodRenderers.Add(renderers);
                int tri = CountTriangles(inst);
                lodTris.Add(tri);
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
            if (slots > spec.Budget.MaterialsMax)
                throw new InvalidOperationException($"{spec.Name}: {slots} material slots exceed budget {spec.Budget.MaterialsMax}");
            if (lodTris[0] > spec.Budget.Lod0Tris)
                throw new InvalidOperationException($"{spec.Name}: LOD0 tris {lodTris[0]} exceed budget {spec.Budget.Lod0Tris}");
            if (lodTris.Count > 1 && lodTris[1] > spec.Budget.Lod1Tris)
                throw new InvalidOperationException($"{spec.Name}: LOD1 tris {lodTris[1]} exceed budget {spec.Budget.Lod1Tris}");
            if (lodTris.Count > 2 && lodTris[2] > spec.Budget.Lod2Tris && spec.Budget.Lod2Tris > 0)
                throw new InvalidOperationException($"{spec.Name}: LOD2 tris {lodTris[2]} exceed budget {spec.Budget.Lod2Tris}");
            ctx.Log.AppendLine($"[{ctx.Key}] {spec.Category} {spec.Name}: bounds c={b.center:F2} s={b.size:F2} lods={lodRenderers.Count} tris={string.Join("/", lodTris)} slots={slots} mats={string.Join(",", names)}");
            if (stats != null)
            {
                var lodStats = new List<Phase1LodStats>();
                for (int lod = 0; lod < lodRenderers.Count; lod++)
                {
                    var lodNames = new List<string>();
                    int lodSlots = 0;
                    foreach (Renderer r in lodRenderers[lod])
                        foreach (Material m in r.sharedMaterials)
                        {
                            lodSlots++;
                            if (m != null && !lodNames.Contains(m.name)) lodNames.Add(m.name);
                        }
                    lodNames.Sort(StringComparer.Ordinal);
                    lodStats.Add(new Phase1LodStats { level = lod, triangles = lodTris[lod], materialSlots = lodSlots, materials = lodNames.ToArray() });
                }
                stats.Add(new Phase3ModelStats
                {
                    stage = spec.Stage, model = spec.Name, entry = spec.Entry, category = spec.Category, prefabPath = spec.PrefabRelPath,
                    boundsSize = new[] { b.size.x, b.size.y, b.size.z },
                    boundsCenter = new[] { b.center.x, b.center.y, b.center.z },
                    boundsMin = new[] { b.min.x, b.min.y, b.min.z },
                    boundsMax = new[] { b.max.x, b.max.y, b.max.z },
                    lods = lodStats.ToArray(),
                });
            }
            EnsureFolder(Path.GetDirectoryName(spec.PrefabRelPath).Replace('\\', '/'));
            GameObject prefab = PrefabUtility.SaveAsPrefabAsset(root, spec.PrefabRelPath);
            UnityEngine.Object.DestroyImmediate(root);
            return prefab;
        }

        // ------------------------------------------------------------------ Phase 3 overlay placement helpers
        private static Bounds Phase3Bounds(GameObject go) => CombinedBounds(go);

        private static List<Transform> FindAllTransforms(Transform root, string name)
        {
            var result = new List<Transform>();
            foreach (Transform t in root.GetComponentsInChildren<Transform>(true))
                if (t.name == name) result.Add(t);
            return result;
        }

        private static string BoundText(Bounds b) => $"c={b.center:F2} s={b.size:F2} min={b.min:F2} max={b.max:F2}";

        private static void VerifyPlacement(string name, Bounds actual, Bounds expected, float tolerance, StringBuilder log)
        {
            float dMin = (actual.min - expected.min).magnitude;
            float dMax = (actual.max - expected.max).magnitude;
            log.AppendLine($"  CHECK {name}: actual {BoundText(actual)} | expected {BoundText(expected)} | dMin={dMin:F2} dMax={dMax:F2}");
            if (dMin > tolerance || dMax > tolerance)
                throw new InvalidOperationException($"{name}: hardware bounds mismatch vs legacy target (dMin={dMin:F2}, dMax={dMax:F2}, tol={tolerance:F2})");
        }

        private static GameObject Phase3PlaceExact(GameObject prefab, Transform parent, string name, Vector3 position, StringBuilder log, Bounds? expected = null, float tolerance = 0.8f)
        {
            var go = (GameObject)PrefabUtility.InstantiatePrefab(prefab, parent);
            go.name = name;
            go.transform.localPosition = position;
            go.transform.localRotation = Quaternion.identity;
            go.transform.localScale = Vector3.one;
            Bounds actual = Phase3Bounds(go);
            log.AppendLine($"PLACE {name} <- {prefab.name} pos={position:F2} bounds {BoundText(actual)}");
            if (expected.HasValue) VerifyPlacement(name, actual, expected.Value, tolerance, log);
            return go;
        }

        private static GameObject Phase3PlaceFitted(GameObject prefab, Transform parent, string name, Bounds target, StringBuilder log, float tolerance = 0.2f)
        {
            var go = (GameObject)PrefabUtility.InstantiatePrefab(prefab, parent);
            go.name = name;
            go.transform.localPosition = Vector3.zero;
            go.transform.localRotation = Quaternion.identity;
            go.transform.localScale = Vector3.one;
            Bounds unit = Phase3Bounds(go);
            if (unit.size.x < .001f || unit.size.y < .001f || unit.size.z < .001f)
                throw new InvalidOperationException("Degenerate prefab bounds for " + name);
            Vector3 scale = new Vector3(target.size.x / unit.size.x, target.size.y / unit.size.y, target.size.z / unit.size.z);
            go.transform.localScale = scale;
            Vector3 localCenter = Vector3.Scale(unit.center, scale);
            go.transform.localPosition = target.center - localCenter;
            Bounds fitted = Phase3Bounds(go);
            log.AppendLine($"FIT {name} <- {prefab.name} target {BoundText(target)} | scale={scale:F3} fitted {BoundText(fitted)}");
            if ((fitted.center - target.center).magnitude > tolerance || (fitted.size - target.size).magnitude > tolerance)
                throw new InvalidOperationException($"{name}: fitted bounds mismatch (center err {(fitted.center - target.center).magnitude:F3}, size err {(fitted.size - target.size).magnitude:F3})");
            return go;
        }

        private static Bounds Phase3BodyLocalColliderBounds(CourseHazard hazard)
        {
            if (hazard == null || hazard.Body == null) throw new InvalidOperationException("Hazard body missing");
            bool wasActive = hazard.Body.gameObject.activeSelf;
            hazard.Body.gameObject.SetActive(true);
            Physics.SyncTransforms();
            Bounds world = ColliderBounds(hazard.Body);
            Vector3 origin = hazard.Body.position;
            Bounds local = new Bounds(world.center - origin, world.size);
            hazard.ResetRun();
            if (wasActive) hazard.Body.gameObject.SetActive(true);
            return local;
        }

        private static void Phase3PlaceLaunchKit(Phase3StageSpec stage, GameObject legacy, Transform overlay, Dictionary<string, GameObject> prefabs, string opsName, string radarName, string lookoutName, string propsName, StringBuilder log)
        {
            // Launch operations building: prefab origin = legacy collider center, exact 18 x 7 x 13 envelope.
            Transform ops = FindDeep(legacy.transform, "Launch operations");
            if (ops == null) throw new InvalidOperationException(stage.Key + ": legacy Launch operations missing");
            Bounds opsCollider = ColliderBounds(ops);
            GameObject opsGo = Phase3PlaceExact(prefabs[opsName], overlay, opsName, ops.position, log, opsCollider, 0.9f);
            Bounds opsBounds = Phase3Bounds(opsGo);
            if (!Contains(opsBounds, opsCollider, 0.05f))
                throw new InvalidOperationException($"{stage.Key}: {opsName} does not cover Launch operations collider");
            // Radar pedestal: fitted to the 3.5 x 9.6 x 3.5 collider box center; dish crown extends above it.
            Transform radar = FindDeep(legacy.transform, "Radar pedestal");
            if (radar == null) throw new InvalidOperationException(stage.Key + ": legacy Radar pedestal missing");
            Bounds radarCollider = ColliderBounds(radar);
            GameObject radarGo = Phase3PlaceExact(prefabs[radarName], overlay, radarName, radar.position, log);
            if (!Contains(Phase3Bounds(radarGo), radarCollider, 0.05f))
                throw new InvalidOperationException($"{stage.Key}: {radarName} does not cover Radar pedestal collider");
            // Four lookout towers placed on the legacy Lookout cabin collider centers; cabin body covers the collider.
            int towerIndex = 0;
            foreach (Transform t in FindAllTransforms(legacy.transform, "Lookout cabin"))
            {
                Collider c = t.GetComponent<Collider>();
                if (c == null) continue;
                Bounds cb = c.bounds;
                GameObject tower = Phase3PlaceExact(prefabs[lookoutName], overlay, $"LookoutTower_{towerIndex + 1}", t.position, log);
                if (!Contains(Phase3Bounds(tower), cb, 0.05f))
                    throw new InvalidOperationException($"{stage.Key}: {lookoutName} does not cover Lookout cabin collider {towerIndex + 1}");
                towerIndex++;
            }
            if (towerIndex != 4) throw new InvalidOperationException($"{stage.Key}: expected 4 Lookout cabin colliders, placed {towerIndex}");
            // Base prop clusters on the apron (presentation-only, no colliders).
            Vector3[] propPositions =
            {
                new Vector3(12f, stage.GroundY, -6f), new Vector3(13f, stage.GroundY, 7f), new Vector3(-13f, stage.GroundY, -10f),
            };
            for (int i = 0; i < propPositions.Length; i++)
                Phase3PlaceExact(prefabs[propsName], overlay, "BaseProps_" + (i + 1), propPositions[i], log);
        }

        private static bool Contains(Bounds outer, Bounds inner, float tolerance)
        {
            return inner.min.x >= outer.min.x - tolerance && inner.max.x <= outer.max.x + tolerance &&
                   inner.min.y >= outer.min.y - tolerance && inner.max.y <= outer.max.y + tolerance &&
                   inner.min.z >= outer.min.z - tolerance && inner.max.z <= outer.max.z + tolerance;
        }

        private static void Phase3ArcticOverlay(Phase3StageSpec stage, GameObject legacy, Transform overlay, Dictionary<string, GameObject> prefabs, StageWorld legacyWorld, StringBuilder log)
        {
            string[] needles = { "IceNeedle_A", "IceNeedle_B", "IceNeedle_C" };
            for (int i = 0; i < 3; i++)
            {
                Transform src = FindDeep(legacy.transform, "Launch ice needle " + (i + 1));
                if (src == null) throw new InvalidOperationException("Missing Launch ice needle " + (i + 1));
                Phase3PlaceFitted(prefabs[needles[i]], overlay, "IceNeedle_" + (i + 1), ColliderBounds(src), log);
            }
            string[] icebergs = { "IcebergSlalom_A", "IcebergSlalom_B", "IcebergSlalom_C" };
            for (int i = 0; i < 6; i++)
            {
                Transform src = FindDeep(legacy.transform, "Slalom iceberg " + (i + 1));
                if (src == null) throw new InvalidOperationException("Missing Slalom iceberg " + (i + 1));
                Phase3PlaceFitted(prefabs[icebergs[i % 3]], overlay, "IcebergSlalom_" + (i + 1), ColliderBounds(src), log);
            }
            Transform arch = FindDeep(legacy.transform, "Calving ice arch");
            if (arch == null) throw new InvalidOperationException("Missing Calving ice arch");
            Phase3PlaceExact(prefabs["CalvingArch"], overlay, "CalvingArch", arch.position, log, ColliderBounds(arch), 0.45f);
            Transform trawler = FindDeep(legacy.transform, "Frozen trawler and mast");
            if (trawler == null) throw new InvalidOperationException("Missing Frozen trawler and mast");
            Phase3PlaceExact(prefabs["FrozenTrawler"], overlay, "FrozenTrawler", trawler.position, log, ColliderBounds(trawler), 0.45f);
            for (int i = 0; i < 2; i++)
            {
                Transform src = FindDeep(legacy.transform, "Twin iceberg " + (i + 1));
                if (src == null) throw new InvalidOperationException("Missing Twin iceberg " + (i + 1));
                Phase3PlaceFitted(prefabs[i == 0 ? "TwinBerg_A" : "TwinBerg_B"], overlay, "TwinBerg_" + (i + 1), ColliderBounds(src), log);
            }
            int buoyIndex = 0;
            foreach (Transform src in FindAllTransforms(legacy.transform, "Amber guide buoy"))
            {
                buoyIndex++;
                Phase3PlaceExact(prefabs["GuideBuoy"], overlay, "GuideBuoy_" + buoyIndex, src.position, log);
            }
            int beaconIndex = 0;
            foreach (Transform src in FindAllTransforms(legacy.transform, "Harbor channel beacon"))
            {
                beaconIndex++;
                // Details-only hardware: presenter reparents this under world.Details (Low quality hides Details).
                Phase3PlaceExact(prefabs["ChannelBeacon"], overlay, "ToDetails::ChannelBeacon_" + beaconIndex, src.position, log);
            }
            if (buoyIndex != 2 || beaconIndex != 2) throw new InvalidOperationException($"Arctic guide buoy/beacon placement count mismatch: buoys={buoyIndex} beacons={beaconIndex}");
            // Cliffs: replace each legacy Ice formation cliff at its legacy renderer bounds.
            int cliffIndex = 0;
            foreach (Transform child in legacy.transform)
            {
                if (child.name != "Ice formation") continue;
                Bounds lb = BoundsOfNonEmpty(child);
                cliffIndex++;
                Phase3PlaceFitted(prefabs[cliffIndex % 2 == 1 ? "IceCliff_A" : "IceCliff_B"], overlay, "IceCliff_" + cliffIndex, lb, log, 0.3f);
            }
            log.AppendLine($"[arctic] Replaced {cliffIndex} Ice formation cliffs");
            Phase3PlaceLaunchKit(stage, legacy, overlay, prefabs, "LaunchOperations", "RadarArray", "LookoutTower", "BaseProps", log);
        }

        private static Bounds BoundsOfNonEmpty(Transform root)
        {
            Renderer[] rs = root.GetComponentsInChildren<Renderer>(true);
            if (rs.Length == 0) throw new InvalidOperationException("No renderer under " + root.name);
            Bounds b = rs[0].bounds;
            for (int i = 1; i < rs.Length; i++) b.Encapsulate(rs[i].bounds);
            return b;
        }

        private static void Phase3VolcanicOverlay(Phase3StageSpec stage, GameObject legacy, Transform overlay, Dictionary<string, GameObject> prefabs, StageWorld legacyWorld, StringBuilder log)
        {
            for (int i = 1; i <= 5; i++)
            {
                Transform src = FindDeep(legacy.transform, "Basalt arch " + i);
                if (src == null) throw new InvalidOperationException("Missing Basalt arch " + i);
                Phase3PlaceExact(prefabs["BasaltArch_" + i], overlay, "BasaltArch_" + i, src.position, log, ColliderBounds(src), 0.45f);
            }
            for (int i = 1; i <= 5; i++)
            {
                Transform src = FindDeep(legacy.transform, "Basalt tooth " + i);
                if (src == null) throw new InvalidOperationException("Missing Basalt tooth " + i);
                Phase3PlaceFitted(prefabs["BasaltTooth_" + i], overlay, "BasaltTooth_" + i, ColliderBounds(src), log);
            }
            Transform plug = FindDeep(legacy.transform, "Volcanic Plug and lava tunnel");
            if (plug == null) throw new InvalidOperationException("Missing Volcanic Plug and lava tunnel");
            Phase3PlaceExact(prefabs["VolcanicPlug"], overlay, "VolcanicPlug", plug.position, log, ColliderBounds(plug), 0.45f);

            // Lava geysers: plume hardware fitted in legacy Body-local space and attached to Body; static vent ring at base.
            var geysers = legacyWorld != null ? legacyWorld.Hazards.Where(h => h != null && h.name == "Lava geyser").OrderBy(h => h.transform.position.z).ToList() : new List<CourseHazard>();
            if (geysers.Count != 3) throw new InvalidOperationException("Expected 3 legacy Lava geyser hazards, found " + geysers.Count);
            for (int i = 0; i < geysers.Count; i++)
            {
                CourseHazard hazard = geysers[i];
                Bounds local = Phase3BodyLocalColliderBounds(hazard);
                log.AppendLine($"GEYSER [{i + 1}] root={hazard.transform.position:F2} From={hazard.From:F2} To={hazard.To:F2} localCollider={BoundText(local)}");
                Phase3PlaceFitted(prefabs["GeyserPlume"], overlay, $"MoveToBody::Lava geyser::GeyserPlume_{i + 1}", local, log, 0.1f);
                Vector3 ventPos = hazard.transform.position + new Vector3(hazard.From.x, 0.5f, hazard.From.z);
                Phase3PlaceExact(prefabs["GeyserVent"], overlay, "GeyserVent_" + (i + 1), ventPos, log);
            }
            // Cliffs: replace each legacy Faceted cliff at its legacy renderer bounds.
            int cliffIndex = 0;
            foreach (Transform child in legacy.transform)
            {
                if (child.name != "Faceted cliff") continue;
                Bounds lb = BoundsOfNonEmpty(child);
                cliffIndex++;
                Phase3PlaceFitted(prefabs[cliffIndex % 2 == 1 ? "BasaltCliff_A" : "BasaltCliff_B"], overlay, "BasaltCliff_" + cliffIndex, lb, log, 0.3f);
            }
            log.AppendLine($"[volcanic] Replaced {cliffIndex} Faceted cliff backdrops");
            Phase3PlaceLaunchKit(stage, legacy, overlay, prefabs, "VolcanicLaunchOperations", "VolcanicRadarArray", "VolcanicLookoutTower", "VolcanicBaseProps", log);
        }

        private static void Phase3MegapolisOverlay(Phase3StageSpec stage, GameObject legacy, Transform overlay, Dictionary<string, GameObject> prefabs, StageWorld legacyWorld, StringBuilder log)
        {
            Transform dock = FindDeep(legacy.transform, "Cargo ship and gantry crane");
            if (dock == null) throw new InvalidOperationException("Missing Cargo ship and gantry crane");
            Phase3PlaceExact(prefabs["CargoDock"], overlay, "CargoDock", dock.position, log, ColliderBounds(dock), 0.45f);
            for (int i = 1; i <= 6; i++)
            {
                Transform src = FindDeep(legacy.transform, "Bridge deck " + i);
                if (src == null) throw new InvalidOperationException("Missing Bridge deck " + i);
                Phase3PlaceExact(prefabs["BridgeDeck_" + i], overlay, "BridgeDeck_" + i, src.position, log, ColliderBounds(src), 0.45f);
            }
            var skylineMap = new Dictionary<string, string>
            {
                ["Downtown hero tower"] = "DowntownHeroTower",
                ["Skyline cluster 1"] = "SkylineCluster1",
                ["Skyline cluster 3"] = "SkylineCluster3",
                ["Skyline cluster 4"] = "SkylineCluster4",
                ["Skyline cluster 5"] = "SkylineCluster5",
            };
            var skylineOrder = new List<string> { "Downtown hero tower", "Skyline cluster 1", "Skyline cluster 3", "Skyline cluster 4", "Skyline cluster 5" };
            int skylineCount = 0;
            foreach (string legacyName in skylineOrder)
            {
                foreach (Transform src in FindAllTransforms(legacy.transform, legacyName))
                {
                    if (src.GetComponentInChildren<Collider>(true) == null) continue;
                    skylineCount++;
                    Phase3PlaceExact(prefabs[skylineMap[legacyName]], overlay, $"Skyline_{legacyName.Replace(' ', '_')}_{skylineCount}", src.position, log, ColliderBounds(src), 0.45f);
                }
            }
            if (skylineCount != 10) throw new InvalidOperationException("Expected 10 skyline landmark placements, placed " + skylineCount);
            Transform finance = FindDeep(legacy.transform, "Finance skybridge");
            Transform downtown = FindDeep(legacy.transform, "Downtown skybridge");
            if (finance == null || downtown == null) throw new InvalidOperationException("Missing Megapolis skybridge(s)");
            Phase3PlaceExact(prefabs["FinanceSkybridge"], overlay, "FinanceSkybridge", finance.position, log, ColliderBounds(finance), 0.45f);
            Phase3PlaceExact(prefabs["DowntownSkybridge"], overlay, "DowntownSkybridge", downtown.position, log, ColliderBounds(downtown), 0.45f);

            // Moving hazards: airship + maglev hardware fitted in legacy Body-local collider space.
            var hazards = legacyWorld != null ? legacyWorld.Hazards.Where(h => h != null).ToList() : new List<CourseHazard>();
            CourseHazard airship = hazards.FirstOrDefault(h => h.name == "Cargo airship");
            CourseHazard maglev = hazards.FirstOrDefault(h => h.name == "Maglev train");
            if (airship == null || maglev == null) throw new InvalidOperationException("Missing Cargo airship or Maglev train legacy hazard");
            Bounds airshipLocal = Phase3BodyLocalColliderBounds(airship);
            Bounds maglevLocal = Phase3BodyLocalColliderBounds(maglev);
            log.AppendLine($"AIRSHIP localCollider={BoundText(airshipLocal)} From={airship.From:F2} To={airship.To:F2} Active={airship.ActiveSeconds:F2}");
            log.AppendLine($"MAGLEV localCollider={BoundText(maglevLocal)} From={maglev.From:F2} To={maglev.To:F2} Active={maglev.ActiveSeconds:F2}");
            Phase3PlaceFitted(prefabs["CargoAirship"], overlay, "MoveToBody::Cargo airship::CargoAirship", airshipLocal, log, 0.1f);
            Phase3PlaceFitted(prefabs["MaglevTrain"], overlay, "MoveToBody::Maglev train::MaglevTrain", maglevLocal, log, 0.1f);

            // City backdrop: replace every legacy quay + skyline building with shared authored kit prefabs (fitted).
            int quayIndex = 0, towerIndex = 0, cliffDuskIndex = 0;
            foreach (Transform child in legacy.transform)
            {
                if (child.name == "Offshore quay")
                {
                    quayIndex++;
                    GameObject quay = Phase3PlaceExact(prefabs["CityQuay"], overlay, $"CityQuay_{quayIndex}", child.position, log);
                    Bounds legacyB = child.GetComponent<Renderer>() != null ? child.GetComponent<Renderer>().bounds : BoundsOfNonEmpty(child);
                    if (!Contains(Phase3Bounds(quay), legacyB, 0.1f))
                        throw new InvalidOperationException($"CityQuay_{quayIndex} does not cover legacy quay bounds");
                }
                else if (child.name == "Skyline building")
                {
                    towerIndex++;
                    Renderer r = child.GetComponent<Renderer>();
                    if (r == null) continue;
                    GameObject tower = Phase3PlaceFitted(prefabs[towerIndex % 3 == 0 ? "CityTower_B" : "CityTower_A"], overlay, $"CityTower_{towerIndex}", r.bounds, log, 0.15f);
                    Renderer[] trs = tower.GetComponentsInChildren<Renderer>(true);
                    if (trs.Length == 0) throw new InvalidOperationException("CityTower has no renderers");
                }
            }
            log.AppendLine($"[megapolis] Replaced {quayIndex} Offshore quay blocks and {towerIndex} Skyline building blocks with authored city kit prefabs");
            if (quayIndex != 60 || towerIndex != 240) throw new InvalidOperationException($"Unexpected Megapolis city block counts: quays={quayIndex} towers={towerIndex}");
            // Dusk skyline spire detail (legacy out-of-route detail) replaced with a fitted authored tower.
            Transform dusk = FindDeep(legacy.transform, "Dusk skyline spire");
            if (dusk != null)
            {
                Bounds db = BoundsOfNonEmpty(dusk);
                Phase3PlaceFitted(prefabs["CityTower_A"], overlay, "Skyline_DuskSpire", db, log, 0.2f);
                cliffDuskIndex++;
            }
            log.AppendLine($"[megapolis] Replaced {cliffDuskIndex} Dusk skyline spire detail");
            Phase3PlaceLaunchKit(stage, legacy, overlay, prefabs, "CityLaunchOperations", "CityRadarArray", "CityLookoutTower", "CityBaseProps", log);
        }

        private static GameObject BuildPhase3Overlay(Phase3StageSpec stage, GameObject legacyAsset, GameObject targetPrefab, GameObject debrisPrefab, Dictionary<string, GameObject> prefabs, List<Phase3OverlayStats> overlayStats, StringBuilder log)
        {
            string folder = stage.Root + "/Prefabs/Environment";
            EnsureFolder(folder);
            string overlayPath = folder + "/" + stage.Title + "HardwareOverlay.prefab";
            GameObject legacy = UnityEngine.Object.Instantiate(legacyAsset);
            StageWorld legacyWorld = legacy.GetComponent<StageWorld>();
            if (legacyWorld == null) throw new InvalidOperationException("Legacy environment missing StageWorld: " + stage.LegacyEnvPath);
            legacy.transform.position = Vector3.zero;
            Physics.SyncTransforms();
            var overlay = new GameObject(stage.Title + "HardwareOverlay");
            try
            {
                var presenter = overlay.AddComponent<StageHardwarePresenter>();
                presenter.targetPrefab = targetPrefab;
                presenter.debrisPrefab = debrisPrefab;
                if (stage.Key == "arctic") Phase3ArcticOverlay(stage, legacy, overlay.transform, prefabs, legacyWorld, log);
                else if (stage.Key == "volcanic") Phase3VolcanicOverlay(stage, legacy, overlay.transform, prefabs, legacyWorld, log);
                else Phase3MegapolisOverlay(stage, legacy, overlay.transform, prefabs, legacyWorld, log);

                // Structure audit: deterministic names, no duplicate names among direct children, no colliders.
                var seen = new HashSet<string>();
                int moving = 0, details = 0;
                var childNames = new List<string>();
                foreach (Transform child in overlay.transform)
                {
                    if (!seen.Add(child.name)) throw new InvalidOperationException($"{stage.Key}: duplicate overlay child name {child.name}");
                    childNames.Add(child.name);
                    if (child.name.StartsWith("MoveToBody::")) moving++;
                    if (child.name.StartsWith("ToDetails::")) details++;
                }
                if (overlay.GetComponentsInChildren<Collider>(true).Length != 0)
                    throw new InvalidOperationException(stage.Key + ": overlay hardware must be collider-free");
                if (presenter.targetPrefab == null || presenter.debrisPrefab == null)
                    throw new InvalidOperationException(stage.Key + ": target/debris prefab references missing");
                GameObject saved = PrefabUtility.SaveAsPrefabAsset(overlay, overlayPath);
                log.AppendLine($"[{stage.Key}] SAVED overlay {overlayPath}: children={overlay.transform.childCount} movingHazard={moving} detailsOnly={details} colliderFree=true");
                overlayStats.Add(new Phase3OverlayStats
                {
                    stage = stage.Key, overlayPath = overlayPath, childCount = overlay.transform.childCount,
                    movingHazardChildren = moving, detailsChildren = details, childNames = childNames.ToArray(),
                });
                return saved;
            }
            finally
            {
                UnityEngine.Object.DestroyImmediate(legacy);
                UnityEngine.Object.DestroyImmediate(overlay);
            }
        }

        private static void WirePhase3StageConfig(Phase3StageSpec stage, GameObject overlayPrefab, StringBuilder log)
        {
            StageDefinition config = AssetDatabase.LoadAssetAtPath<StageDefinition>(stage.ConfigPath);
            if (config == null) throw new InvalidOperationException("Stage config missing: " + stage.ConfigPath);
            if (config.RocketModels == null || config.RocketModels.Length != 4 || config.RocketModels.Any(r => r == null) ||
                config.LauncherModels == null || config.LauncherModels.Length != 4 || config.LauncherModels.Any(l => l == null))
                throw new InvalidOperationException("Phase 1 vehicle wiring missing from " + stage.ConfigPath);
            config.EnvironmentHardware = overlayPrefab;
            EditorUtility.SetDirty(config);
            AssetDatabase.SaveAssets();
            log.AppendLine($"[{stage.Key}] Wired {stage.ConfigPath}: EnvironmentHardware={overlayPrefab.name} ({AssetDatabase.GetAssetPath(overlayPrefab)}); RocketModels[4]/LauncherModels[4] preserved");
        }

        /// <summary>Phase 3 entry point: builds 60 authored world prefabs (3/2 LOD wrappers), all stage overlay
        /// children (fitted to legacy colliders/renderers), saves overlays and wires Stage02/03/04 configs.
        /// Batch: -batchmode -nographics -quit -executeMethod RocketGame.Editor.HardwareBuilder.BuildPhase3Worlds</summary>
        public static void BuildPhase3Worlds()
        {
            Directory.CreateDirectory(Path.GetDirectoryName(Phase3LogPath));
            var log = new StringBuilder();
            try
            {
                AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
                Shader lit = Shader.Find("Universal Render Pipeline/Lit");
                if (lit == null) throw new InvalidOperationException("URP/Lit shader missing");
                var allModels = new List<Phase3ModelStats>();
                var allOverlays = new List<Phase3OverlayStats>();
                foreach (Phase3StageSpec stage in Phase3Stages())
                {
                    StageContext ctx = Phase3Context(stage, lit, log);
                    BuildPhase3MaterialMap(stage, ctx);
                    EnsureFolder(ctx.Prefabs + "/World");
                    List<Phase3ModelSpec> specs = Phase3Models(stage.Key, stage.Title);
                    var prefabs = new Dictionary<string, GameObject>();
                    foreach (Phase3ModelSpec spec in specs)
                    {
                        GameObject prefab = CreatePhase3WorldPrefab(ctx, spec, allModels);
                        spec.Prefab = prefab;
                        prefabs[spec.Name] = prefab;
                    }
                    GameObject legacyAsset = AssetDatabase.LoadAssetAtPath<GameObject>(stage.LegacyEnvPath);
                    if (legacyAsset == null) throw new InvalidOperationException("Legacy generated environment missing: " + stage.LegacyEnvPath);
                    GameObject targetPrefab = AssetDatabase.LoadAssetAtPath<GameObject>(stage.TargetPrefabPath);
                    GameObject debrisPrefab = AssetDatabase.LoadAssetAtPath<GameObject>(stage.DebrisPrefabPath);
                    if (targetPrefab == null || debrisPrefab == null) throw new InvalidOperationException("Phase 2 target/debris prefab missing for " + stage.Key);
                    GameObject overlay = BuildPhase3Overlay(stage, legacyAsset, targetPrefab, debrisPrefab, prefabs, allOverlays, log);
                    WirePhase3StageConfig(stage, overlay, log);
                }
                if (allModels.Count != 60) throw new InvalidOperationException("Expected 60 Phase 3 world models, built " + allModels.Count);
                var statsFile = new Phase3StatsFile { models = allModels.ToArray(), overlays = allOverlays.ToArray() };
                File.WriteAllText(Phase3StatsPath, JsonUtility.ToJson(statsFile, true));
                log.AppendLine("Wrote " + Phase3StatsPath + " (" + allModels.Count + " models, " + allOverlays.Count + " overlays)");
                AssetDatabase.SaveAssets();
                log.AppendLine("RESULT: PASS");
            }
            catch (Exception ex)
            {
                log.AppendLine("EXCEPTION: " + ex);
                log.AppendLine("RESULT: FAIL");
                File.WriteAllText(Phase3LogPath, log.ToString());
                throw;
            }
            File.WriteAllText(Phase3LogPath, log.ToString());
            Debug.Log("HardwareBuilder: Phase 3 world build completed. Log: " + Phase3LogPath);
        }
    }
}
