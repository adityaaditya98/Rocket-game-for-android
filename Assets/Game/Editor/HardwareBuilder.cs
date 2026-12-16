using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEngine;

namespace RocketGame.Editor
{
    /// <summary>Builds the Phase 0.5 Desert Outpost hardware prefabs from Blender-authored FBX files,
    /// wires them into StageDefinition and assembles the visual overlay prefab.</summary>
    public static partial class HardwareBuilder
    {
        private const string Root = "Assets/Game/Content/Hardware/Desert";
        private const string Models = Root + "/Models";
        private const string Mats = Root + "/Materials";
        private const string Prefabs = Root + "/Prefabs";
        private const string LogPath = "docs/real-hardware/phase0.5/unity-build-log.txt";
        private static readonly StringBuilder Log = new StringBuilder();
        private static readonly Dictionary<string, Material> MaterialMap = new Dictionary<string, Material>();
        private static Shader urpLit;

        private static void EnsureFolder(string assetPath)
        {
            string[] parts = assetPath.Split('/');
            string current = parts[0];
            for (int i = 1; i < parts.Length; i++)
            {
                string next = current + "/" + parts[i];
                if (!AssetDatabase.IsValidFolder(next)) AssetDatabase.CreateFolder(current, parts[i]);
                current = next;
            }
        }

        private static Material PutMaterial(Material incoming, string name)
        {
            EnsureFolder(Mats);
            incoming.name = name;
            string path = Mats + "/" + name + ".mat";
            Material existing = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (existing == null)
            {
                AssetDatabase.CreateAsset(incoming, path);
                existing = incoming;
            }
            else
            {
                EditorUtility.CopySerialized(incoming, existing);
                UnityEngine.Object.DestroyImmediate(incoming);
                existing.name = name;
                EditorUtility.SetDirty(existing);
            }
            return existing;
        }

        private static Material Painted(string name, Color32 tint)
        {
            Material m = SurfaceLibrary.CreateMaterial(urpLit, SurfaceId.Painted, (Color)tint);
            return PutMaterial(m, name);
        }

        private static Material Surface(string name, SurfaceId id, Color? tint = null)
        {
            Material m = SurfaceLibrary.CreateMaterial(urpLit, id, tint);
            return PutMaterial(m, name);
        }

        private static Material Flat(string name, Color color, float metallic, float smoothness)
        {
            var m = new Material(urpLit) { name = name };
            m.SetColor("_BaseColor", color);
            m.SetFloat("_Metallic", metallic);
            m.SetFloat("_Smoothness", smoothness);
            return PutMaterial(m, name);
        }

        private static Material Emissive(string name, Color baseColor, Color emission, float intensity)
        {
            var m = new Material(urpLit) { name = name };
            m.SetColor("_BaseColor", baseColor);
            m.SetFloat("_Smoothness", .35f);
            m.SetColor("_EmissionColor", emission * intensity);
            m.EnableKeyword("_EMISSION");
            m.globalIlluminationFlags = MaterialGlobalIlluminationFlags.RealtimeEmissive;
            return PutMaterial(m, name);
        }

        private static void CreateMaterials()
        {
            urpLit = Shader.Find("Universal Render Pipeline/Lit");
            if (urpLit == null) throw new InvalidOperationException("URP/Lit shader missing");
            MaterialMap.Clear();
            // Painted hardware
            MaterialMap["Hull_Ivory"] = Painted("Hull_Ivory", new Color32(232, 226, 212, 255));
            MaterialMap["Hull_Orange"] = Painted("Hull_Orange", new Color32(190, 76, 38, 255));
            MaterialMap["Launcher_Sand"] = Painted("Launcher_Sand", new Color32(150, 124, 82, 255));
            MaterialMap["Launcher_Olive"] = Painted("Launcher_Olive", new Color32(70, 82, 52, 255));
            MaterialMap["Launcher_Dark"] = Painted("Launcher_Dark", new Color32(40, 42, 40, 255));
            MaterialMap["Ship_Hull"] = Painted("Ship_Hull", new Color32(168, 180, 190, 255));
            MaterialMap["Ship_Deck"] = Painted("Ship_Deck", new Color32(82, 91, 101, 255));
            MaterialMap["Ship_Dark"] = Surface("Ship_Dark", SurfaceId.Gunmetal, new Color(.80f, .84f, .88f));
            MaterialMap["Ship_Red"] = Painted("Ship_Red", new Color32(142, 54, 44, 255));
            MaterialMap["Wood_Wreck"] = Surface("Wood_Wreck", SurfaceId.Timber, new Color(.72f, .62f, .50f));
            MaterialMap["Wood_Dark"] = Surface("Wood_Dark", SurfaceId.Timber, new Color(.38f, .31f, .25f));
            MaterialMap["Canvas"] = Surface("Canvas", SurfaceId.Painted, new Color(.68f, .62f, .50f));
            // Metals
            MaterialMap["Metal_Dark"] = Surface("Metal_Dark", SurfaceId.Gunmetal, new Color(.45f, .46f, .48f));
            MaterialMap["Metal_Steel"] = Surface("Metal_Steel", SurfaceId.BrushedSteel, null);
            MaterialMap["Metal_Rust"] = Surface("Metal_Rust", SurfaceId.DarkSteel, new Color(1f, .62f, .44f));
            MaterialMap["Core_Dark"] = Surface("Core_Dark", SurfaceId.Gunmetal, new Color(.35f, .38f, .44f));
            MaterialMap["Core_Gold"] = Surface("Core_Gold", SurfaceId.BrushedSteel, new Color(1f, .78f, .36f));
            // Dielectrics
            MaterialMap["Glass_Teal"] = Surface("Glass_Teal", SurfaceId.Glass, new Color32(34, 117, 130, 255));
            MaterialMap["Glass_Dark"] = Surface("Glass_Dark", SurfaceId.Glass, new Color32(24, 43, 58, 255));
            MaterialMap["Rubber_Tire"] = Flat("Rubber_Tire", new Color(.022f, .022f, .024f), 0f, .16f);
            MaterialMap["Concrete_Base"] = Surface("Concrete_Base", SurfaceId.Concrete, null);
            MaterialMap["Concrete_Dark"] = Surface("Concrete_Dark", SurfaceId.Concrete, new Color(.64f, .63f, .60f));
            // Rock
            MaterialMap["Rock_Sandstone"] = Surface("Rock_Sandstone", SurfaceId.Sandstone, null);
            MaterialMap["Rock_Light"] = Surface("Rock_Light", SurfaceId.Sandstone, new Color(1.12f, 1.02f, .90f));
            MaterialMap["Rock_Dark"] = Surface("Rock_Dark", SurfaceId.Sandstone, new Color(.70f, .58f, .47f));
            // Emissives
            MaterialMap["Emit_Amber"] = Emissive("Emit_Amber", new Color(.28f, .14f, .03f), new Color(1f, .55f, .12f), 7f);
            MaterialMap["Emit_Engine"] = Emissive("Emit_Engine", new Color(.30f, .10f, .03f), new Color(1f, .40f, .10f), 10f);
            MaterialMap["Emit_White"] = Emissive("Emit_White", new Color(.35f, .35f, .32f), new Color(1f, .95f, .84f), 6f);
            // Lower intensity keeps the ship command beacon visibly gold instead of clipping to white under bloom.
            MaterialMap["Emit_Gold"] = Emissive("Emit_Gold", new Color(.30f, .16f, .03f), new Color(1f, .47f, .07f), 2.8f);
            MaterialMap["Emit_Red"] = Emissive("Emit_Red", new Color(.30f, .03f, .02f), new Color(1f, .10f, .04f), 6f);
            AssetDatabase.SaveAssets();
            Log.AppendLine("Materials created: " + MaterialMap.Count + " in " + Mats);
        }

        private static Material ResolveMaterial(Material source)
        {
            if (source == null) return MaterialMap["Metal_Dark"];
            string n = source.name.Replace(" (Instance)", "");
            if (MaterialMap.TryGetValue(n, out Material hit)) return hit;
            Log.AppendLine("WARN unmapped FBX material: " + n);
            return MaterialMap["Metal_Dark"];
        }

        private static void RemapMaterials(GameObject root)
        {
            foreach (Renderer renderer in root.GetComponentsInChildren<Renderer>(true))
            {
                Material[] mats = renderer.sharedMaterials;
                for (int i = 0; i < mats.Length; i++) mats[i] = ResolveMaterial(mats[i]);
                renderer.sharedMaterials = mats;
            }
        }

        private static string ImportModel(string fbxAssetPath)
        {
            if (!File.Exists(fbxAssetPath)) throw new FileNotFoundException(fbxAssetPath);
            AssetDatabase.ImportAsset(fbxAssetPath, ImportAssetOptions.ForceSynchronousImport);
            var importer = AssetImporter.GetAtPath(fbxAssetPath) as ModelImporter;
            if (importer != null)
            {
                importer.importAnimation = false;
                importer.importBlendShapes = false;
                importer.importCameras = false;
                importer.importLights = false;
                importer.animationType = ModelImporterAnimationType.None;
                importer.isReadable = false;
                importer.SaveAndReimport();
            }
            return fbxAssetPath;
        }

        private static Bounds CombinedBounds(GameObject root)
        {
            Renderer[] renderers = root.GetComponentsInChildren<Renderer>(true);
            if (renderers.Length == 0) return new Bounds(root.transform.position, Vector3.zero);
            Bounds b = renderers[0].bounds;
            foreach (Renderer r in renderers) b.Encapsulate(r.bounds);
            return b;
        }

        private static int CountTriangles(GameObject model)
        {
            int tris = 0;
            foreach (MeshFilter mf in model.GetComponentsInChildren<MeshFilter>(true))
            {
                Mesh m = mf.sharedMesh;
                if (m == null) continue;
                for (int sub = 0; sub < m.subMeshCount; sub++) tris += (int)(m.GetIndexCount(sub) / 3);
            }
            return tris;
        }

        private static GameObject CreatePrefab(string fbxRelPath, string prefabRelPath, string rootName, bool rocketAnchor = false, string label = null, Vector3? rootScale = null)
        {
            string fbxPath = Models + "/" + fbxRelPath;
            string baseName = Path.GetFileNameWithoutExtension(fbxRelPath);
            var lodPaths = new List<string> { fbxPath };
            for (int lod = 1; lod <= 2; lod++)
            {
                string candidate = Models + "/LODs/" + baseName + "_LOD" + lod + ".fbx";
                if (File.Exists(Path.Combine(Application.dataPath, "..", candidate))) lodPaths.Add(candidate);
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
                RemapMaterials(inst);
                if (rocketAnchor && lod == 0)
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
                if (!rocketAnchor)
                {
                    // Single-mesh FBX exports keep Blender's Z-up axes on the mesh node; convert to Unity Y-up
                    // consistently with the rocket exports whose FBX root already carries the -90 X axis node.
                    inst.transform.localRotation = Quaternion.Euler(-90f, 0f, 0f);
                }
                inst.transform.SetParent(root.transform, false);
                Renderer[] renderers = inst.GetComponentsInChildren<Renderer>(true);
                if (lod > 0)
                {
                    foreach (Renderer r in renderers)
                    {
                        // Cheaper distant LODs stop casting shadows; pickup LODs and second LODs never cast.
                        if (lod >= 2 || (baseName == "CashCore" && lod >= 1)) r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                    }
                }
                lodRenderers.Add(renderers);
                lodTris.Add(CountTriangles(inst));
            }
            if (rootScale.HasValue) root.transform.localScale = rootScale.Value;

            if (lodRenderers.Count > 1)
            {
                var group = root.AddComponent<LODGroup>();
                var lods = new LOD[lodRenderers.Count];
                for (int lod = 0; lod < lodRenderers.Count; lod++)
                {
                    float threshold = lod == lodRenderers.Count - 1 ? 0f : lod == 0 ? .14f : .045f;
                    lods[lod] = new LOD(threshold, lodRenderers[lod]);
                }
                group.SetLODs(lods);
                group.RecalculateBounds();
            }

            Bounds b = CombinedBounds(root);
            Log.AppendLine($"{label ?? rootName}: FBX bounds center={b.center:F2} size={b.size:F2} renderers={root.GetComponentsInChildren<Renderer>(true).Length} lods={lodRenderers.Count} tris={string.Join("/", lodTris)}");
            if (rocketAnchor)
            {
                Transform anchor = FindDeep(root.transform, "Nozzle anchor");
                if (anchor != null)
                {
                    Log.AppendLine($"  Nozzle anchor localPosition={anchor.localPosition:F2} localEuler={anchor.localEulerAngles:F0}");
                }
            }
            EnsureFolder(Path.GetDirectoryName(prefabRelPath).Replace('\\', '/'));
            GameObject prefab = PrefabUtility.SaveAsPrefabAsset(root, prefabRelPath);
            UnityEngine.Object.DestroyImmediate(root);
            return prefab;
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

        private static Bounds? FindNamedBounds(GameObject legacyRoot, string name)
        {
            foreach (Transform t in legacyRoot.GetComponentsInChildren<Transform>(true))
            {
                if (t.gameObject.name != name) continue;
                Renderer[] rs = t.GetComponentsInChildren<Renderer>(true);
                if (rs.Length == 0) continue;
                Bounds b = rs[0].bounds;
                foreach (Renderer r in rs) b.Encapsulate(r.bounds);
                return b;
            }
            return null;
        }

        private static GameObject InstantiateChild(GameObject prefab, Transform parent, Vector3 pos, Quaternion rot, Vector3? scale = null, string name = null)
        {
            GameObject go = (GameObject)PrefabUtility.InstantiatePrefab(prefab, parent);
            if (!string.IsNullOrEmpty(name)) go.name = name;
            go.transform.localPosition = pos;
            go.transform.localRotation = rot;
            go.transform.localScale = scale ?? Vector3.one;
            return go;
        }

        private static Bounds ColliderBounds(Transform root)
        {
            Collider[] colliders = root.GetComponentsInChildren<Collider>(true);
            if (colliders.Length == 0) throw new InvalidOperationException("No legacy collider found under " + root.name);
            Bounds b = colliders[0].bounds;
            for (int i = 1; i < colliders.Length; i++) b.Encapsulate(colliders[i].bounds);
            return b;
        }

        /// <summary>Instantiates a hardware prefab and fits its renderer AABB exactly onto the legacy collider bounds.
        /// Yaw is solved with anisotropic XZ scale so rotated rocks/wrecks still match their collider envelope exactly.</summary>
        private static GameObject InstantiateFitted(GameObject prefab, Transform parent, string name, Bounds target, float yawDeg)
        {
            GameObject go = (GameObject)PrefabUtility.InstantiatePrefab(prefab, parent);
            go.name = name;
            go.transform.localPosition = Vector3.zero;
            go.transform.localRotation = Quaternion.identity;
            go.transform.localScale = Vector3.one;
            Bounds unit = CombinedBounds(go);
            float yaw = yawDeg * Mathf.Deg2Rad;
            float a = Mathf.Abs(Mathf.Cos(yaw));
            float s = Mathf.Abs(Mathf.Sin(yaw));
            float det = a * a - s * s;
            if (Mathf.Abs(det) < .25f)
            {
                yawDeg = 0f;
                yaw = 0f; a = 1f; s = 0f; det = 1f;
            }
            Vector3 size = unit.size;
            if (size.x < .001f || size.y < .001f || size.z < .001f) throw new InvalidOperationException("Degenerate prefab bounds: " + name);
            float sx = (a * target.size.x - s * target.size.z) / (det * size.x);
            float sz = (a * target.size.z - s * target.size.x) / (det * size.z);
            float sy = target.size.y / size.y;
            Vector3 scale = new Vector3(sx, sy, sz);
            Quaternion rot = Quaternion.Euler(0f, yawDeg, 0f);
            go.transform.localRotation = rot;
            go.transform.localScale = scale;
            Vector3 localCenter = Vector3.Scale(unit.center, scale);
            go.transform.localPosition = target.center - rot * localCenter;
            Bounds fitted = CombinedBounds(go);
            Log.AppendLine($"FIT {name} <- target center={target.center:F1} size={target.size:F1} | scale={scale:F2} yaw={yawDeg:F0} | fitted centerErr={(fitted.center - target.center).magnitude:F3} sizeErr={(fitted.size - target.size).magnitude:F3}");
            return go;
        }

        public static void BuildDesertPhase05()
        {
            Directory.CreateDirectory(Path.GetDirectoryName(LogPath));
            Log.Clear();
            try
            {
                AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
                CreateMaterials();
                EnsureFolder(Prefabs + "/Vehicles");
                EnsureFolder(Prefabs + "/Targets");
                EnsureFolder(Prefabs + "/World");
                EnsureFolder(Prefabs + "/Environment");

                // Vehicles
                var rockets = new GameObject[4];
                var launchers = new GameObject[4];
                for (int t = 0; t < 4; t++)
                {
                    rockets[t] = CreatePrefab("Vehicles/DuneRunner_Tier" + t + ".fbx", Prefabs + "/Vehicles/DuneRunner_Tier" + t + ".prefab", "DuneRunner_Hardware_Tier" + t, true, "Rocket tier " + t);
                    launchers[t] = CreatePrefab("Vehicles/DesertLauncher_Tier" + t + ".fbx", Prefabs + "/Vehicles/DesertLauncher_Tier" + t + ".prefab", "DesertLauncher_Hardware_Tier" + t, false, "Launcher tier " + t);
                }

                // Targets + items
                GameObject ship = CreatePrefab("Targets/CoastalCommandShip.fbx", Prefabs + "/Targets/CoastalCommandShip.prefab", "CoastalCommandShip_Hardware", false, "Command ship", new Vector3(1.2f, 1f, 1.05f));
                GameObject debris = CreatePrefab("Targets/CommandShipDebris.fbx", Prefabs + "/Targets/CommandShipDebris.prefab", "CommandShipDebris_Hardware", false, "Debris");
                GameObject core = CreatePrefab("Props/CashCore.fbx", Prefabs + "/World/CashCore.prefab", "CashCore_Hardware", false, "Cash core");

                // World pieces
                var world = new Dictionary<string, GameObject>();
                foreach (string name in new[] {
                    "Rocks/Rock_SeaStack_A", "Rocks/Rock_SeaStack_B", "Rocks/Rock_SeaStack_C", "Rocks/Rock_Needle",
                    "Rocks/Rock_Tooth_A", "Rocks/Rock_Tooth_B", "Rocks/Rock_Tooth_C", "Rocks/Rock_Arch", "Rocks/Rock_SurveyArch",
                    "Rocks/Cliff_A", "Rocks/Cliff_B", "Wrecks/Wreck_Trawler_A", "Wrecks/Wreck_Trawler_B", "Wrecks/Wreck_Trawler_Mast",
                    "LaunchSite/LaunchOperations", "LaunchSite/RadarArray", "LaunchSite/LookoutTower", "LaunchSite/BaseProps"
                })
                {
                    string shortName = name.Split('/').Last();
                    world[shortName] = CreatePrefab("World/" + name + ".fbx", Prefabs + "/World/" + shortName + ".prefab", shortName + "_Hardware", false, "World " + shortName);
                }

                // Stage config
                string configPath = "Assets/Game/Levels/Stage01_DesertOutpost/Stage01_DesertOutpost_Config.asset";
                StageDefinition desert = AssetDatabase.LoadAssetAtPath<StageDefinition>(configPath);
                if (desert == null) throw new InvalidOperationException("Desert config missing: " + configPath);

                // Legacy layout bounds for matching replacement scale/placement
                string legacyPath = "Assets/Game/Levels/Stage01_DesertOutpost/Prefabs/Generated_Environment.prefab";
                GameObject legacyAsset = AssetDatabase.LoadAssetAtPath<GameObject>(legacyPath);
                GameObject legacy = UnityEngine.Object.Instantiate(legacyAsset);

                var overlay = new GameObject("DesertHardwareOverlay");
                try
                {
                    // Every course obstacle is fitted exactly onto its unchanged legacy collider bounds.
                    string[] stacks = { "Sea stack 1", "Sea stack 2", "Sea stack 3", "Sea stack 4", "Sea stack 5" };
                    string[] stackPrefs = { "Rock_SeaStack_A", "Rock_SeaStack_B", "Rock_SeaStack_C", "Rock_SeaStack_A", "Rock_SeaStack_B" };
                    float[] stackYaw = { 16f, -20f, 12f, -17f, 22f };
                    for (int i = 0; i < stacks.Length; i++)
                    {
                        Transform src = FindDeep(legacy.transform, stacks[i]);
                        if (src == null) continue;
                        InstantiateFitted(world[stackPrefs[i]], overlay.transform, stackPrefs[i] + "_" + (i + 1), ColliderBounds(src), stackYaw[i]);
                    }
                    // arches (two gate piers + overhead span collider union)
                    for (int i = 1; i <= 2; i++)
                    {
                        Transform src = FindDeep(legacy.transform, "Sandstone arch " + i);
                        if (src == null) continue;
                        InstantiateFitted(world["Rock_Arch"], overlay.transform, "SandstoneArch_" + i, ColliderBounds(src), 0f);
                    }
                    // needle
                    Transform needleSrc = FindDeep(legacy.transform, "Rock needle");
                    if (needleSrc != null)
                        InstantiateFitted(world["Rock_Needle"], overlay.transform, "RockNeedle", ColliderBounds(needleSrc), 17f);
                    // wrecks (hull + cabin + mast/sail collider union)
                    var wreckNames = new[] { "Shipwreck 1", "Shipwreck 2", "Shipwreck 3 and mast" };
                    var wreckPrefs = new[] { "Wreck_Trawler_A", "Wreck_Trawler_B", "Wreck_Trawler_Mast" };
                    for (int i = 0; i < wreckNames.Length; i++)
                    {
                        Transform src = FindDeep(legacy.transform, wreckNames[i]);
                        if (src == null) continue;
                        InstantiateFitted(world[wreckPrefs[i]], overlay.transform, "Wreck_" + (i + 1), ColliderBounds(src), 0f);
                    }
                    // rock teeth
                    float[] toothYaw = { 12f, -18f, 20f };
                    for (int i = 1; i <= 3; i++)
                    {
                        Transform src = FindDeep(legacy.transform, "Rock tooth " + i);
                        if (src == null) continue;
                        string pref = i == 1 ? "Rock_Tooth_A" : i == 2 ? "Rock_Tooth_B" : "Rock_Tooth_C";
                        InstantiateFitted(world[pref], overlay.transform, pref + "_" + i, ColliderBounds(src), toothYaw[i - 1]);
                    }
                    // survey arch
                    Transform survey = FindDeep(legacy.transform, "Sandstone survey arch");
                    if (survey != null)
                        InstantiateChild(world["Rock_SurveyArch"], overlay.transform, new Vector3(survey.position.x, 0f, survey.position.z), Quaternion.Euler(0f, 24f, 0f), Vector3.one * 1.15f);
                    // faceted cliffs: replace each top-level cliff in place, scaled to legacy bounds
                    int cliffIndex = 0;
                    foreach (Transform child in legacy.transform)
                    {
                        if (child.name != "Faceted cliff") continue;
                        Renderer[] rs = child.GetComponentsInChildren<Renderer>(true);
                        if (rs.Length == 0) continue;
                        Bounds lb = rs[0].bounds; foreach (Renderer r in rs) lb.Encapsulate(r.bounds);
                        string prefName = cliffIndex % 2 == 0 ? "Cliff_A" : "Cliff_B";
                        GameObject mb = world[prefName];
                        GameObject temp = UnityEngine.Object.Instantiate(mb);
                        Bounds mbnd = CombinedBounds(temp); UnityEngine.Object.DestroyImmediate(temp);
                        Vector3 scale = new Vector3(lb.size.x / Mathf.Max(.1f, mbnd.size.x), lb.size.y / Mathf.Max(.1f, mbnd.size.y), lb.size.z / Mathf.Max(.1f, mbnd.size.z));
                        Vector3 pos = new Vector3(lb.center.x, 0f, lb.center.z);
                        InstantiateChild(mb, overlay.transform, pos, Quaternion.Euler(0f, cliffIndex * 47f, 0f), scale);
                        cliffIndex++;
                    }
                    Log.AppendLine("Cliffs replaced: " + cliffIndex);

                    // launch site hardware (apron top at LaunchPosition.y - 2.4 = 9.6)
                    float ground = desert.LaunchPosition.y - 2.4f;
                    // Main building body (18 x 13 m) aligns with the legacy Launch operations box collider.
                    InstantiateChild(world["LaunchOperations"], overlay.transform, new Vector3(-27f, ground, 22f), Quaternion.Euler(0, 180f, 0), Vector3.one, "LaunchOperations");
                    // Radar pedestal (3.5 m square) centred on the legacy Radar pedestal collider at (-35, 9).
                    InstantiateChild(world["RadarArray"], overlay.transform, new Vector3(-35f, ground, 9f), Quaternion.Euler(0, 0f, 0), Vector3.one, "RadarArray");
                    // Four lookout towers at the legacy collider positions; cabin body (3.9 x 2.25 x 3.9 raw)
                    // scaled to each 5.2 x 2.5 x 5.2 Lookout cabin collider with the cabin centred on it.
                    int towerIndex = 0;
                    foreach (Collider legacyCollider in legacy.GetComponentsInChildren<Collider>(true))
                    {
                        if (legacyCollider.gameObject.name != "Lookout cabin") continue;
                        Bounds cb = legacyCollider.bounds;
                        float sxz = cb.size.x / 3.9f;
                        float sy = cb.size.y / 2.25f;
                        float baseY = cb.center.y - 10.35f * sy;
                        InstantiateChild(world["LookoutTower"], overlay.transform, new Vector3(cb.center.x, baseY, cb.center.z),
                            Quaternion.identity, new Vector3(sxz, sy, sxz), "LookoutTower_" + (towerIndex + 1));
                        Log.AppendLine($"FIT LookoutTower_{towerIndex + 1} cabin target center={cb.center:F1} size={cb.size:F1} scale=({sxz:F2},{sy:F2},{sxz:F2}) baseY={baseY:F2}");
                        towerIndex++;
                    }
                    Log.AppendLine("Lookout towers placed: " + towerIndex);
                    InstantiateChild(world["BaseProps"], overlay.transform, new Vector3(11f, ground, -4f), Quaternion.Euler(0, -22f, 0), Vector3.one, "BaseProps_1");
                    InstantiateChild(world["BaseProps"], overlay.transform, new Vector3(10f, ground, 8f), Quaternion.Euler(0, 156f, 0), Vector3.one, "BaseProps_2");
                    InstantiateChild(world["BaseProps"], overlay.transform, new Vector3(-12f, ground, -10f), Quaternion.Euler(0, 14f, 0), Vector3.one, "BaseProps_3");

                    // Cash Core at the existing Desert risk-route mid point, scaled to cover the legacy reward glow bounds.
                    Transform legacyCore = FindDeep(legacy.transform, "Bonus Cash Core");
                    Bounds legacyCoreBounds = legacyCore != null ? CombinedBounds(legacyCore.gameObject) : new Bounds(new Vector3(1f, 62f, 505f), new Vector3(6.4f, 6.4f, 6.4f));
                    GameObject coreProbe = InstantiateChild(core, overlay.transform, Vector3.zero, Quaternion.identity, Vector3.one);
                    Bounds coreRaw = CombinedBounds(coreProbe);
                    float coreScale = Mathf.Max(legacyCoreBounds.size.x / Mathf.Max(.01f, coreRaw.size.x), legacyCoreBounds.size.z / Mathf.Max(.01f, coreRaw.size.z));
                    coreProbe.transform.localPosition = legacyCoreBounds.center;
                    coreProbe.transform.localScale = Vector3.one * coreScale;
                    coreProbe.name = "CashCore";
                    GameObject coreInstance = coreProbe;
                    Log.AppendLine($"FIT CashCore target center={legacyCoreBounds.center:F1} size={legacyCoreBounds.size:F1} scale={coreScale:F2}");

                    var presenter = overlay.AddComponent<DesertHardwarePresenter>();
                    presenter.targetPrefab = ship;
                    presenter.debrisPrefab = debris;
                    presenter.hardwareCore = coreInstance;

                    GameObject overlayPrefab = PrefabUtility.SaveAsPrefabAsset(overlay, Prefabs + "/Environment/DesertHardwareOverlay.prefab");
                    desert.RocketModels = rockets;
                    desert.LauncherModels = launchers;
                    desert.EnvironmentHardware = overlayPrefab;
                    EditorUtility.SetDirty(desert);
                    AssetDatabase.SaveAssets();
                    Log.AppendLine("Overlay saved with " + overlay.transform.childCount + " placed children.");
                }
                finally
                {
                    UnityEngine.Object.DestroyImmediate(legacy);
                    UnityEngine.Object.DestroyImmediate(overlay);
                }
                Log.AppendLine("RESULT: PASS");
            }
            catch (Exception ex)
            {
                Log.AppendLine("EXCEPTION: " + ex);
                Log.AppendLine("RESULT: FAIL");
                File.WriteAllText(LogPath, Log.ToString());
                throw;
            }
            File.WriteAllText(LogPath, Log.ToString());
            Debug.Log("HardwareBuilder: Desert Phase 0.5 build completed. Log: " + LogPath);
        }
    }
}
