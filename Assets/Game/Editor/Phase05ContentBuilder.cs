using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEngine.SceneManagement;
using Object = UnityEngine.Object;

namespace RocketGame.Editor
{
    /// <summary>Builds and imports Phase 0.5 UI icon renders from real hardware prefabs, the Desert hardware
    /// map thumbnail render, authored audio assignments and VFX texture import settings.</summary>
    public static class Phase05ContentBuilder
    {
        private const string Hardware = "Assets/Game/Content/Hardware/Desert";
        private const string UiDir = "Assets/Game/Resources/UI";
        private const string VfxDir = "Assets/Game/Resources/Vfx";
        private const string AudioDir = Hardware + "/Audio";
        private const string LogPath = "docs/real-hardware/phase0.5/content-build-log.txt";
        private static readonly StringBuilder Log = new StringBuilder();

        private static string PathOf(string resource)
        {
            string[] parts = resource.Split('/');
            string current = parts[0];
            for (int i = 1; i < parts.Length; i++)
            {
                string next = current + "/" + parts[i];
                if (!AssetDatabase.IsValidFolder(next)) AssetDatabase.CreateFolder(current, parts[i]);
                current = next;
            }
            return current;
        }

        [MenuItem("Rocket Game/Build Phase 0.5 Hardware Content")]
        public static void BuildPhase05Content()
        {
            Log.Clear();
            Directory.CreateDirectory(Path.GetDirectoryName(LogPath));
            try
            {
                const string bootstrapScene = "Assets/Game/Bootstrap/Scene_Bootstrap.unity";
                if (File.Exists(bootstrapScene) && SceneManager.GetActiveScene().path != bootstrapScene)
                    EditorSceneManager.OpenScene(bootstrapScene, OpenSceneMode.Single);
                ImportVfxTextures();
                ImportAudio(out AudioClip engine, out AudioClip servo, out AudioClip impact, out AudioClip ambience);
                AssignStageAudio(engine, servo, impact, ambience);
                RenderAllUiArt();
                AssetDatabase.SaveAssets();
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
            Debug.Log("Phase05ContentBuilder complete. Log: " + LogPath);
        }

        private static void ImportVfxTextures()
        {
            PathOf(VfxDir);
            foreach (string file in Directory.GetFiles(VfxDir, "*.png"))
            {
                string path = file.Replace('\\', '/');
                AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceSynchronousImport);
                if (AssetImporter.GetAtPath(path) is TextureImporter imp)
                {
                    imp.textureType = TextureImporterType.Default;
                    imp.alphaIsTransparency = true;
                    imp.mipmapEnabled = true;
                    imp.wrapMode = TextureWrapMode.Clamp;
                    imp.filterMode = FilterMode.Bilinear;
                    imp.maxTextureSize = 256;
                    imp.textureCompression = TextureImporterCompression.Uncompressed;
                    imp.sRGBTexture = true;
                    imp.SaveAndReimport();
                }
                Log.AppendLine("VFX texture imported: " + path);
            }
        }

        private static void ImportAudio(out AudioClip engine, out AudioClip servo, out AudioClip impact, out AudioClip ambience)
        {
            string[] names = { "engine_rocket.wav", "launch_servo.wav", "impact_explosion.wav", "ambience_desert_outpost.wav" };
            foreach (string name in names)
            {
                string path = AudioDir + "/" + name;
                AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceSynchronousImport);
                if (AssetImporter.GetAtPath(path) is AudioImporter imp)
                {
                    AudioImporterSampleSettings settings = imp.defaultSampleSettings;
                    settings.loadType = AudioClipLoadType.DecompressOnLoad;
                    settings.compressionFormat = AudioCompressionFormat.PCM;
                    settings.preloadAudioData = true;
                    imp.defaultSampleSettings = settings;
                    imp.SaveAndReimport();
                }
                Log.AppendLine("Audio imported: " + path);
            }
            engine = AssetDatabase.LoadAssetAtPath<AudioClip>(AudioDir + "/engine_rocket.wav");
            servo = AssetDatabase.LoadAssetAtPath<AudioClip>(AudioDir + "/launch_servo.wav");
            impact = AssetDatabase.LoadAssetAtPath<AudioClip>(AudioDir + "/impact_explosion.wav");
            ambience = AssetDatabase.LoadAssetAtPath<AudioClip>(AudioDir + "/ambience_desert_outpost.wav");
        }

        private static void AssignStageAudio(AudioClip engine, AudioClip servo, AudioClip impact, AudioClip ambience)
        {
            string configPath = "Assets/Game/Levels/Stage01_DesertOutpost/Stage01_DesertOutpost_Config.asset";
            StageDefinition cfg = AssetDatabase.LoadAssetAtPath<StageDefinition>(configPath);
            if (cfg == null) throw new InvalidOperationException("Desert config missing");
            if (engine == null || servo == null || impact == null || ambience == null)
                throw new InvalidOperationException("Authored Desert audio clips failed to import");
            cfg.EngineLoop = engine;
            cfg.LaunchServo = servo;
            cfg.ImpactClip = impact;
            cfg.AmbientLoop = ambience;
            EditorUtility.SetDirty(cfg);
            AssetDatabase.SaveAssets();
            Log.AppendLine("Stage01 audio assigned: engine/servo/impact/ambience");
        }

        private static GameObject FindDeepLocal(Transform root, string name)
        {
            if (root.name == name) return root.gameObject;
            for (int i = 0; i < root.childCount; i++)
            {
                GameObject hit = FindDeepLocal(root.GetChild(i), name);
                if (hit != null) return hit;
            }
            return null;
        }

        private static Bounds RendererBounds(GameObject root)
        {
            Renderer[] renderers = root.GetComponentsInChildren<Renderer>(true);
            if (renderers.Length == 0) return new Bounds(root.transform.position, Vector3.one);
            Bounds b = renderers[0].bounds;
            for (int i = 1; i < renderers.Length; i++) b.Encapsulate(renderers[i].bounds);
            return b;
        }

        private static void TintInstance(GameObject root, Dictionary<string, Color> tints)
        {
            var created = new List<Material>();
            foreach (Renderer renderer in root.GetComponentsInChildren<Renderer>(true))
            {
                Material[] mats = renderer.sharedMaterials;
                bool changed = false;
                for (int i = 0; i < mats.Length; i++)
                {
                    if (mats[i] == null || !tints.TryGetValue(mats[i].name, out Color tint)) continue;
                    var temp = new Material(mats[i]);
                    temp.SetColor("_BaseColor", tint);
                    mats[i] = temp;
                    created.Add(temp);
                    changed = true;
                }
                if (changed) renderer.sharedMaterials = mats;
            }
            if (created.Count > 0)
            {
                // Materials are owned by the temporary scene object; Unity destroys them with the scene.
            }
        }

        private static void AddPlume(GameObject rocket, Color outer, Color inner, float length, float width)
        {
            MakePlumeMesh(rocket.transform, "AI plume outer", outer, length, width, 0f);
            MakePlumeMesh(rocket.transform, "AI plume core", inner, length * .72f, width * .52f, .02f);
        }

        private static void MakePlumeMesh(Transform rocket, string name, Color color, float length, float width, float zOffset)
        {
            const int sides = 12;
            float[] zs = { 0f, -length * .35f, -length * .72f, -length };
            float[] radii = { width, width * .85f, width * .42f, width * .04f };
            var verts = new List<Vector3>();
            var tris = new List<int>();
            for (int r = 0; r < zs.Length; r++)
                for (int i = 0; i < sides; i++)
                {
                    float a = i * Mathf.PI * 2f / sides;
                    verts.Add(new Vector3(Mathf.Cos(a) * radii[r], Mathf.Sin(a) * radii[r], zs[r]));
                }
            for (int r = 0; r < zs.Length - 1; r++)
                for (int i = 0; i < sides; i++)
                {
                    int a = r * sides + i, b = r * sides + (i + 1) % sides;
                    int c = (r + 1) * sides + (i + 1) % sides, d = (r + 1) * sides + i;
                    tris.AddRange(new[] { a, b, c, a, c, d });
                }
            var mesh = new Mesh { name = name };
            mesh.SetVertices(verts);
            mesh.SetTriangles(tris, 0);
            mesh.RecalculateNormals();
            var go = new GameObject(name);
            go.transform.SetParent(rocket.transform, false);
            go.transform.localPosition = new Vector3(0f, .02f, -2.95f - zOffset);
            go.transform.localRotation = Quaternion.identity;
            go.AddComponent<MeshFilter>().sharedMesh = mesh;
            var renderer = go.AddComponent<MeshRenderer>();
            var mat = new Material(Shader.Find("Universal Render Pipeline/Unlit")) { name = name };
            mat.SetColor("_BaseColor", color);
            renderer.sharedMaterial = mat;
            renderer.shadowCastingMode = ShadowCastingMode.Off;
            renderer.receiveShadows = false;
        }

        private static void RenderAllUiArt()
        {
            PathOf(UiDir);
            RenderPrefabIcon(Hardware + "/Prefabs/Vehicles/DuneRunner_Tier3.prefab", UiDir + "/upgrade_missile.png",
                new Vector3(1.0f, .32f, .82f), -16f, 0f, null, null);
            RenderPrefabIcon(Hardware + "/Prefabs/Vehicles/DesertLauncher_Tier1.prefab", UiDir + "/upgrade_fuel.png",
                new Vector3(1.0f, .36f, .72f), -24f, 0f, null, null);
            RenderPrefabIcon(Hardware + "/Prefabs/World/CashCore.prefab", UiDir + "/upgrade_profit.png",
                new Vector3(.95f, .36f, 1.0f), 0f, 0f, null, null);
            RenderPrefabIcon(Hardware + "/Prefabs/Vehicles/DuneRunner_Tier2.prefab", UiDir + "/shop_skin_glacier.png",
                new Vector3(1.0f, .32f, .82f), -18f, 0f,
                new Dictionary<string, Color> { ["Hull_Ivory"] = new Color(.64f, .80f, .94f), ["Hull_Orange"] = new Color(.30f, .52f, .72f) }, null);
            RenderPrefabIcon(Hardware + "/Prefabs/Vehicles/DuneRunner_Tier1.prefab", UiDir + "/shop_exhaust_cyan.png",
                new Vector3(.86f, .32f, -.9f), 12f, 0f, null,
                root => AddPlume(root, new Color(.16f, .78f, 1f, 1f), new Color(.80f, .98f, 1f, 1f), 2.7f, .48f));
            RenderPrefabIcon(Hardware + "/Prefabs/Vehicles/DesertLauncher_Tier0.prefab", UiDir + "/shop_launcher_olive.png",
                new Vector3(-1.0f, .36f, .78f), 22f, 0f,
                new Dictionary<string, Color> { ["Launcher_Sand"] = new Color(.36f, .44f, .25f), ["Launcher_Olive"] = new Color(.39f, .47f, .27f) }, null);
            RenderDesertThumbnail();
        }

        private static void ImportSprite(string path, int maxSize, bool uncompressed)
        {
            AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceSynchronousImport);
            if (AssetImporter.GetAtPath(path) is TextureImporter imp)
            {
                imp.textureType = TextureImporterType.Sprite;
                imp.spriteImportMode = SpriteImportMode.Single;
                imp.alphaIsTransparency = true;
                imp.mipmapEnabled = false;
                imp.maxTextureSize = maxSize;
                imp.textureCompression = uncompressed ? TextureImporterCompression.Uncompressed : TextureImporterCompression.CompressedHQ;
                imp.SaveAndReimport();
            }
        }

        private static void RenderPrefabIcon(string prefabPath, string outputPath, Vector3 cameraDir, float yaw, float pitch,
            Dictionary<string, Color> tints, Action<GameObject> customizer)
        {
            Scene previous = SceneManager.GetActiveScene();
            Scene scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Additive);
            SceneManager.SetActiveScene(scene);
            const int size = 512;
            var rig = new GameObject("Phase 0.5 icon rig");
            var target = new RenderTexture(size, size, 24, RenderTextureFormat.ARGB32);
            RenderTexture previousTarget = RenderTexture.active;
            AmbientMode oldAmbientMode = RenderSettings.ambientMode;
            Color oldAmbientLight = RenderSettings.ambientLight;
            Color oldAmbientSky = RenderSettings.ambientSkyColor;
            Color oldAmbientEquator = RenderSettings.ambientEquatorColor;
            Color oldAmbientGround = RenderSettings.ambientGroundColor;
            bool oldFog = RenderSettings.fog;
            Texture2D pixels = null;
            try
            {
                GameObject prefab = AssetDatabase.LoadAssetAtPath<GameObject>(prefabPath);
                if (prefab == null) throw new InvalidOperationException("Prefab missing: " + prefabPath);
                GameObject model = Object.Instantiate(prefab, rig.transform);
                model.transform.position = Vector3.zero;
                model.transform.rotation = Quaternion.Euler(pitch, yaw, 0f);
                if (tints != null) TintInstance(model, tints);
                customizer?.Invoke(model);
                Bounds b = RendererBounds(model);
                Vector3 dir = cameraDir.normalized;
                float fov = 28f;
                float radius = Mathf.Max(.5f, b.extents.magnitude);
                float distance = radius / Mathf.Tan(fov * .5f * Mathf.Deg2Rad) * .82f;
                var camera = new GameObject("Icon camera").AddComponent<Camera>();
                camera.transform.SetParent(rig.transform);
                camera.scene = scene;
                camera.transform.position = b.center + dir * distance;
                camera.transform.LookAt(b.center);
                camera.fieldOfView = fov;
                camera.nearClipPlane = .1f;
                camera.farClipPlane = 200f;
                camera.clearFlags = CameraClearFlags.SolidColor;
                camera.backgroundColor = new Color(0f, 0f, 0f, 0f);
                camera.allowHDR = false;
                camera.allowMSAA = false;
                camera.targetTexture = target;
                camera.GetUniversalAdditionalCameraData().renderPostProcessing = false;

                RenderSettings.fog = false;
                RenderSettings.ambientMode = AmbientMode.Trilight;
                RenderSettings.ambientSkyColor = new Color(.84f, .87f, .92f);
                RenderSettings.ambientEquatorColor = new Color(.70f, .72f, .74f);
                RenderSettings.ambientGroundColor = new Color(.42f, .38f, .33f);
                AddDirectional(rig.transform, "Key light", Quaternion.Euler(42f, -32f, 0f), new Color(1f, .96f, .88f), 1.30f);
                AddDirectional(rig.transform, "Fill light", Quaternion.Euler(16f, 118f, 0f), new Color(.78f, .88f, 1f), .55f);
                AddDirectional(rig.transform, "Rim light", Quaternion.Euler(-8f, 205f, 0f), new Color(1f, .88f, .72f), .48f);

                camera.Render();
                RenderTexture.active = target;
                pixels = new Texture2D(target.width, target.height, TextureFormat.RGBA32, false);
                pixels.ReadPixels(new Rect(0, 0, target.width, target.height), 0, 0);
                pixels.Apply();
                Color32 corner = pixels.GetPixel(0, 0);
                byte[] png = pixels.EncodeToPNG();
                File.WriteAllBytes(outputPath, png);
                ImportSprite(outputPath, 512, true);
                Log.AppendLine($"ICON {Path.GetFileName(outputPath)} <- {Path.GetFileNameWithoutExtension(prefabPath)} bytes={png.Length} cornerAlpha={corner.a} boundsSize={b.size:F1}");
            }
            finally
            {
                RenderTexture.active = previousTarget;
                if (pixels != null) Object.DestroyImmediate(pixels);
                Object.DestroyImmediate(rig);
                Object.DestroyImmediate(target);
                RenderSettings.ambientMode = oldAmbientMode;
                RenderSettings.ambientLight = oldAmbientLight;
                RenderSettings.ambientSkyColor = oldAmbientSky;
                RenderSettings.ambientEquatorColor = oldAmbientEquator;
                RenderSettings.ambientGroundColor = oldAmbientGround;
                RenderSettings.fog = oldFog;
                SceneManager.SetActiveScene(previous);
                EditorSceneManager.CloseScene(scene, true);
            }
        }

        private static Light AddDirectional(Transform parent, string name, Quaternion rotation, Color color, float intensity)
        {
            var light = new GameObject(name).AddComponent<Light>();
            light.transform.SetParent(parent);
            light.type = LightType.Directional;
            light.transform.rotation = rotation;
            light.color = color;
            light.intensity = intensity;
            light.shadows = LightShadows.None;
            return light;
        }

        private static void RenderDesertThumbnail()
        {
            Scene previous = SceneManager.GetActiveScene();
            Scene scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Additive);
            SceneManager.SetActiveScene(scene);
            var rig = new GameObject("Phase 0.5 thumbnail rig");
            var target = new RenderTexture(1280, 720, 24, RenderTextureFormat.ARGB32);
            RenderTexture previousTarget = RenderTexture.active;
            Material oldSky = RenderSettings.skybox;
            bool oldFog = RenderSettings.fog;
            AmbientMode oldAmbientMode = RenderSettings.ambientMode;
            Color oldAmbientSky = RenderSettings.ambientSkyColor;
            Color oldAmbientEquator = RenderSettings.ambientEquatorColor;
            Color oldAmbientGround = RenderSettings.ambientGroundColor;
            DefaultReflectionMode oldReflectionMode = RenderSettings.defaultReflectionMode;
            int oldReflectionResolution = RenderSettings.defaultReflectionResolution;
            float oldReflectionIntensity = RenderSettings.reflectionIntensity;
            int oldReflectionBounces = RenderSettings.reflectionBounces;
            Texture2D pixels = null;
            VolumeProfile profile = null;
            try
            {
                StageDefinition stage = AssetDatabase.LoadAssetAtPath<StageDefinition>("Assets/Game/Levels/Stage01_DesertOutpost/Stage01_DesertOutpost_Config.asset");
                GameObject envPrefab = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Game/Levels/Stage01_DesertOutpost/Prefabs/Generated_Environment.prefab");
                if (stage == null || envPrefab == null) throw new InvalidOperationException("Desert environment/config missing");
                GameObject env = Object.Instantiate(envPrefab, rig.transform);
                StageWorld world = env.GetComponentInChildren<StageWorld>(true);
                if (world == null) throw new InvalidOperationException("Generated_Environment prefab has no StageWorld component");
                world.Target.position = stage.TargetPosition;
                world.Debris.position = stage.TargetPosition;
                if (stage.EnvironmentHardware != null)
                {
                    GameObject overlay = Object.Instantiate(stage.EnvironmentHardware, world.transform);
                    DesertHardwarePresenter presenter = overlay.GetComponent<DesertHardwarePresenter>();
                    if (presenter != null) presenter.Apply();
                }

                var camera = new GameObject("Thumbnail camera").AddComponent<Camera>();
                camera.transform.SetParent(rig.transform);
                camera.scene = scene;
                Vector3 site = new Vector3(0f, 35f, 520f);
                camera.transform.position = site + new Vector3(104f, 52f, -128f);
                camera.transform.LookAt(site);
                camera.fieldOfView = 53f;
                camera.nearClipPlane = .25f;
                camera.farClipPlane = 2800f;
                camera.targetTexture = target;
                camera.clearFlags = CameraClearFlags.Skybox;
                camera.allowHDR = false;
                camera.GetUniversalAdditionalCameraData().renderPostProcessing = true;

                var sun = new GameObject("Thumbnail sun").AddComponent<Light>();
                sun.transform.SetParent(rig.transform);
                sun.type = LightType.Directional;
                sun.transform.rotation = Quaternion.Euler(43f, -36f, 0f);
                ArcadeLook.ApplyStageEnvironment(stage, sun);
                sun.intensity = 1.12f;
                var fill = AddDirectional(rig.transform, "Thumbnail fill", camera.transform.rotation, Color.Lerp(stage.LightColor, Color.white, .45f), .55f);
                fill.shadows = LightShadows.None;
                profile = ArcadeLook.CreatePostProfile();
                var volume = rig.AddComponent<Volume>();
                volume.isGlobal = true;
                volume.priority = 10f;
                volume.sharedProfile = profile;

                // Hero Dune Runner flying the hardware course (composed like the other stage thumbnails).
                if (stage.RocketModels != null && stage.RocketModels.Length > 3 && stage.RocketModels[3] != null)
                {
                    GameObject rocket = Object.Instantiate(stage.RocketModels[3], rig.transform);
                    rocket.transform.position = camera.ViewportToWorldPoint(new Vector3(.28f, .47f, 17f));
                    rocket.transform.rotation = camera.transform.rotation * Quaternion.Euler(-12f, 71f, -18f);
                    AddPlume(rocket, new Color(1f, .62f, .18f, 1f), new Color(1f, .95f, .76f, 1f), 3.4f, .52f);
                }

                camera.Render();
                RenderTexture.active = target;
                pixels = new Texture2D(target.width, target.height, TextureFormat.RGB24, false);
                pixels.ReadPixels(new Rect(0, 0, target.width, target.height), 0, 0);
                pixels.Apply();
                byte[] png = pixels.EncodeToPNG();
                string thumbPath = "Assets/Game/GeneratedCore/Thumbnails/Stage01_DesertOutpost.png";
                File.WriteAllBytes(thumbPath, png);
                ImportSprite(thumbPath, 1024, false);
                Directory.CreateDirectory("docs/real-hardware/phase0.5");
                File.WriteAllBytes("docs/real-hardware/phase0.5/preview-desert-hardware.png", png);
                Sprite sprite = AssetDatabase.LoadAllAssetsAtPath(thumbPath).OfType<Sprite>().FirstOrDefault();
                StageCatalog catalog = AssetDatabase.LoadAssetAtPath<StageCatalog>("Assets/Game/GeneratedCore/StageCatalog.asset");
                if (catalog != null && catalog.Stages.Length > 0)
                {
                    if (catalog.Stages[0].Thumbnail != null && catalog.Stages[0].Thumbnail != sprite)
                    {
                        // keep the updated Desert sprite reference on the catalog entry
                        catalog.Stages[0].Thumbnail = sprite;
                        EditorUtility.SetDirty(catalog);
                    }
                    else
                    {
                        catalog.Stages[0].Thumbnail = sprite;
                        EditorUtility.SetDirty(catalog);
                    }
                }
                Log.AppendLine($"THUMBNAIL {thumbPath} bytes={png.Length} sprite={(sprite != null)} world={(world != null)}");
            }
            finally
            {
                RenderTexture.active = previousTarget;
                if (pixels != null) Object.DestroyImmediate(pixels);
                Object.DestroyImmediate(rig);
                Object.DestroyImmediate(target);
                if (profile != null) Object.DestroyImmediate(profile);
                RenderSettings.skybox = oldSky;
                RenderSettings.fog = oldFog;
                RenderSettings.ambientMode = oldAmbientMode;
                RenderSettings.ambientSkyColor = oldAmbientSky;
                RenderSettings.ambientEquatorColor = oldAmbientEquator;
                RenderSettings.ambientGroundColor = oldAmbientGround;
                RenderSettings.defaultReflectionMode = oldReflectionMode;
                RenderSettings.defaultReflectionResolution = oldReflectionResolution;
                RenderSettings.reflectionIntensity = oldReflectionIntensity;
                RenderSettings.reflectionBounces = oldReflectionBounces;
                SceneManager.SetActiveScene(previous);
                EditorSceneManager.CloseScene(scene, true);
            }
        }
    }
}
