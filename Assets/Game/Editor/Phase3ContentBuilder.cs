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
    /// <summary>Phase 3 content builder: imports the six authored hazard FX textures and three procedural
    /// ambience WAV loops, wires Stage02/03/04 AmbientLoop (preserving VictoryCue), then renders 1280x720 map
    /// thumbnails from the actual legacy scene + upgraded hardware overlay + authored rocket into StageCatalog.
    /// These are Unity graphics-enabled hardware renders (not device captures).</summary>
    public static class Phase3ContentBuilder
    {
        private const string LogPath = "docs/real-hardware/phase3/content-build-log.txt";
        private const string ThumbnailDir = "Assets/Game/GeneratedCore/Thumbnails";
        private const string Phase3Dir = "docs/real-hardware/phase3";
        private static readonly StringBuilder Log = new StringBuilder();

        private static readonly string[] Phase3Vfx =
        {
            "IceCrack.png", "IceDust.png", "IceSpray.png", "GeyserSteam.png", "GeyserLava.png", "GeyserEmber.png",
        };

        private sealed class ThumbStage
        {
            public string Key, Title, Id, ConfigPath, EnvPath, ThumbPath, ThumbDocPath, AudioPath;
            public int CatalogIndex;
            public Vector3 CameraPos, LookAt;
            public float Fov;
            public Color PlumeOuter, PlumeCore;
        }

        private static readonly ThumbStage[] Stages =
        {
            new ThumbStage
            {
                Key = "arctic", Title = "Arctic", Id = "Stage02_ArcticHarbor", CatalogIndex = 1,
                ConfigPath = "Assets/Game/Levels/Stage02_ArcticHarbor/Stage02_ArcticHarbor_Config.asset",
                EnvPath = "Assets/Game/Levels/Stage02_ArcticHarbor/Prefabs/Generated_Environment.prefab",
                ThumbPath = ThumbnailDir + "/Stage02_ArcticHarbor.png",
                ThumbDocPath = Phase3Dir + "/preview-arctic-thumbnail.png",
                AudioPath = "Assets/Game/Content/Hardware/Arctic/Audio/ambience_arctic_harbor.wav",
                CameraPos = new Vector3(82f, 80f, 640f), LookAt = new Vector3(-6f, 46f, 1140f), Fov = 55f,
                PlumeOuter = new Color(.30f, .86f, 1f, 1f), PlumeCore = new Color(.88f, .98f, 1f, 1f),
            },
            new ThumbStage
            {
                Key = "volcanic", Title = "Volcanic", Id = "Stage03_VolcanicCanyon", CatalogIndex = 2,
                ConfigPath = "Assets/Game/Levels/Stage03_VolcanicCanyon/Stage03_VolcanicCanyon_Config.asset",
                EnvPath = "Assets/Game/Levels/Stage03_VolcanicCanyon/Prefabs/Generated_Environment.prefab",
                ThumbPath = ThumbnailDir + "/Stage03_VolcanicCanyon.png",
                ThumbDocPath = Phase3Dir + "/preview-volcanic-thumbnail.png",
                AudioPath = "Assets/Game/Content/Hardware/Volcanic/Audio/ambience_volcanic_canyon.wav",
                CameraPos = new Vector3(72f, 96f, 1590f), LookAt = new Vector3(0f, 50f, 2070f), Fov = 56f,
                PlumeOuter = new Color(1f, .50f, .10f, 1f), PlumeCore = new Color(1f, .93f, .74f, 1f),
            },
            new ThumbStage
            {
                Key = "megapolis", Title = "Megapolis", Id = "Stage04_MegapolisAtoll", CatalogIndex = 3,
                ConfigPath = "Assets/Game/Levels/Stage04_MegapolisAtoll/Stage04_MegapolisAtoll_Config.asset",
                EnvPath = "Assets/Game/Levels/Stage04_MegapolisAtoll/Prefabs/Generated_Environment.prefab",
                ThumbPath = ThumbnailDir + "/Stage04_MegapolisAtoll.png",
                ThumbDocPath = Phase3Dir + "/preview-megapolis-thumbnail.png",
                AudioPath = "Assets/Game/Content/Hardware/Megapolis/Audio/ambience_megapolis_atoll.wav",
                CameraPos = new Vector3(84f, 104f, 1900f), LookAt = new Vector3(0f, 58f, 2720f), Fov = 56f,
                PlumeOuter = new Color(.26f, .64f, 1f, 1f), PlumeCore = new Color(.88f, .97f, 1f, 1f),
            },
        };

        [MenuItem("Rocket Game/Build Phase 3 Content")]
        public static void BuildPhase3Content()
        {
            Log.Clear();
            Directory.CreateDirectory(Phase3Dir);
            try
            {
                const string bootstrapScene = "Assets/Game/Bootstrap/Scene_Bootstrap.unity";
                if (File.Exists(bootstrapScene) && SceneManager.GetActiveScene().path != bootstrapScene)
                    EditorSceneManager.OpenScene(bootstrapScene, OpenSceneMode.Single);
                ImportPhase3Vfx();
                ImportAndAssignAmbience();
                foreach (ThumbStage stage in Stages) RenderStageThumbnail(stage);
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
            Debug.Log("Phase3ContentBuilder complete. Log: " + LogPath);
        }

        /// <summary>Imports/assigns audio + FX only (no graphics device needed). Useful for batch runs where
        /// thumbnails are done separately. Entry point: BatchPhase3AssetsOnly().</summary>
        public static void BatchPhase3AssetsOnly()
        {
            Log.Clear();
            Directory.CreateDirectory(Phase3Dir);
            try
            {
                ImportPhase3Vfx();
                ImportAndAssignAmbience();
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
        }

        private static void ImportPhase3Vfx()
        {
            const string vfxDir = "Assets/Game/Resources/Vfx";
            foreach (string file in Phase3Vfx)
            {
                string path = vfxDir + "/" + file;
                if (!File.Exists(Path.Combine(Application.dataPath, "..", path)))
                    throw new FileNotFoundException("Missing Phase 3 VFX texture: " + path + " (run build_phase3_fx_textures.py)");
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
                Log.AppendLine("VFX imported: " + path);
            }
        }

        private static void ImportAndAssignAmbience()
        {
            foreach (ThumbStage stage in Stages)
            {
                if (!File.Exists(Path.Combine(Application.dataPath, "..", stage.AudioPath)))
                    throw new FileNotFoundException("Missing Phase 3 ambience WAV: " + stage.AudioPath + " (run build_phase3_audio.py)");
                AssetDatabase.ImportAsset(stage.AudioPath, ImportAssetOptions.ForceSynchronousImport);
                if (AssetImporter.GetAtPath(stage.AudioPath) is AudioImporter imp)
                {
                    AudioImporterSampleSettings settings = imp.defaultSampleSettings;
                    settings.loadType = AudioClipLoadType.DecompressOnLoad;
                    settings.compressionFormat = AudioCompressionFormat.PCM;
                    settings.preloadAudioData = true;
                    imp.defaultSampleSettings = settings;
                    imp.SaveAndReimport();
                }
                AudioClip clip = AssetDatabase.LoadAssetAtPath<AudioClip>(stage.AudioPath);
                StageDefinition cfg = AssetDatabase.LoadAssetAtPath<StageDefinition>(stage.ConfigPath);
                if (clip == null || cfg == null) throw new InvalidOperationException("Missing ambience clip or stage config for " + stage.Key);
                AudioClip victoryBefore = cfg.VictoryCue;
                cfg.AmbientLoop = clip;
                EditorUtility.SetDirty(cfg);
                AssetDatabase.SaveAssets();
                Log.AppendLine($"AUDIO {stage.Id}: AmbientLoop={AssetDatabase.GetAssetPath(clip)} guid={AssetDatabase.AssetPathToGUID(stage.AudioPath)} VictoryCuePreserved={(cfg.VictoryCue == victoryBefore)}");
            }
        }

        private static void ImportSprite(string path, int maxSize)
        {
            AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceSynchronousImport);
            if (AssetImporter.GetAtPath(path) is TextureImporter imp)
            {
                imp.textureType = TextureImporterType.Sprite;
                imp.spriteImportMode = SpriteImportMode.Single;
                imp.alphaIsTransparency = true;
                imp.mipmapEnabled = false;
                imp.maxTextureSize = maxSize;
                imp.textureCompression = TextureImporterCompression.CompressedHQ;
                imp.SaveAndReimport();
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

        private static void AddPlume(GameObject rocket, Color outer, Color inner, float length, float width)
        {
            MakePlumeMesh(rocket.transform, "Thumbnail plume outer", outer, length, width, 0f);
            MakePlumeMesh(rocket.transform, "Thumbnail plume core", inner, length * .72f, width * .52f, .02f);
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

        private static void RenderStageThumbnail(ThumbStage stage)
        {
            Scene previous = SceneManager.GetActiveScene();
            Scene scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Additive);
            SceneManager.SetActiveScene(scene);
            var rig = new GameObject("Phase 3 thumbnail rig");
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
                StageDefinition stageDef = AssetDatabase.LoadAssetAtPath<StageDefinition>(stage.ConfigPath);
                GameObject envPrefab = AssetDatabase.LoadAssetAtPath<GameObject>(stage.EnvPath);
                if (stageDef == null || envPrefab == null) throw new InvalidOperationException(stage.Key + ": stage config/environment missing");
                if (stageDef.EnvironmentHardware == null) throw new InvalidOperationException(stage.Key + ": EnvironmentHardware overlay not wired");
                GameObject env = Object.Instantiate(envPrefab, rig.transform);
                env.transform.position = Vector3.zero;
                StageWorld world = env.GetComponentInChildren<StageWorld>(true);
                if (world == null) throw new InvalidOperationException(stage.Key + ": generated env missing StageWorld");
                world.Target.position = stageDef.TargetPosition;
                world.Debris.position = stageDef.TargetPosition;
                GameObject overlay = Object.Instantiate(stageDef.EnvironmentHardware, world.transform);
                overlay.transform.localPosition = Vector3.zero;
                StageHardwarePresenter presenter = overlay.GetComponent<StageHardwarePresenter>();
                if (presenter == null) throw new InvalidOperationException(stage.Key + ": overlay missing StageHardwarePresenter");
                presenter.Apply();
                int hardwareChildren = overlay.transform.childCount;
                Log.AppendLine($"THUMB WORLD {stage.Key}: presenterApplied={presenter.Applied} overlayChildren={hardwareChildren} legacyTargetRenderers={world.Target.GetComponentsInChildren<Renderer>(true).Count(r => r.enabled)}");

                // Hardware launcher at the launch pad (for scene authenticity) and the hero rocket flying the corridor.
                if (stageDef.LauncherModels != null && stageDef.LauncherModels.Length > 3 && stageDef.LauncherModels[3] != null)
                {
                    GameObject launcher = Object.Instantiate(stageDef.LauncherModels[3], rig.transform);
                    launcher.transform.position = stageDef.LaunchPosition + Vector3.down * .35f;
                    launcher.transform.rotation = Quaternion.Euler(-stageDef.LaunchPitch, 0f, 0f);
                }
                var camera = new GameObject("Thumbnail camera").AddComponent<Camera>();
                camera.transform.SetParent(rig.transform);
                camera.scene = scene;
                camera.transform.position = stage.CameraPos;
                camera.transform.LookAt(stage.LookAt);
                camera.fieldOfView = stage.Fov;
                camera.nearClipPlane = .3f;
                camera.farClipPlane = 4200f;
                camera.targetTexture = target;
                camera.clearFlags = CameraClearFlags.Skybox;
                camera.allowHDR = true;
                camera.GetUniversalAdditionalCameraData().renderPostProcessing = true;

                var sun = new GameObject("Thumbnail sun").AddComponent<Light>();
                sun.transform.SetParent(rig.transform);
                sun.type = LightType.Directional;
                sun.transform.rotation = Quaternion.Euler(42f, -34f, 0f);
                // Keep the stage's sky/skybox/ambient and authored post profile, like the Desert hardware thumbnail.
                (Color horizon, Color zenith) = StageArt.SkyGradient(stageDef.Id);
                RenderSettings.skybox = stageDef.Skybox;
                RenderSettings.fog = true;
                RenderSettings.fogMode = FogMode.Linear;
                RenderSettings.fogColor = stageDef.Skybox != null ? stageDef.Skybox.GetColor("_Horizon") : horizon;
                RenderSettings.fogStartDistance = stageDef.HazeStart * 1.4f;
                RenderSettings.fogEndDistance = stageDef.HazeEnd * 1.45f;
                RenderSettings.ambientMode = AmbientMode.Trilight;
                RenderSettings.ambientSkyColor = Color.Lerp(zenith, new Color(.84f, .87f, .92f), .55f) * .95f;
                RenderSettings.ambientEquatorColor = Color.Lerp(stageDef.Sky, new Color(.80f, .78f, .74f), .55f) * .88f;
                RenderSettings.ambientGroundColor = Color.Lerp(horizon, new Color(.12f, .13f, .15f), .68f) * .9f;
                RenderSettings.defaultReflectionMode = DefaultReflectionMode.Skybox;
                RenderSettings.defaultReflectionResolution = 128;
                RenderSettings.reflectionIntensity = .9f;
                RenderSettings.reflectionBounces = 1;
                sun.color = stageDef.LightColor;
                sun.intensity = 1.28f;
                sun.shadows = LightShadows.Soft;
                sun.shadowStrength = .55f;
                var fill = AddDirectional(rig.transform, "Thumbnail fill", camera.transform.rotation, Color.Lerp(stageDef.LightColor, Color.white, .45f), .42f);
                fill.shadows = LightShadows.None;
                profile = ArcadeLook.CreatePostProfile();
                var volume = rig.AddComponent<Volume>();
                volume.isGlobal = true;
                volume.priority = 10f;
                volume.sharedProfile = profile;

                // Hero rocket (tier 3) flying the upgraded corridor, composed like the Desert map thumbnail.
                if (stageDef.RocketModels != null && stageDef.RocketModels.Length > 3 && stageDef.RocketModels[3] != null)
                {
                    GameObject rocket = Object.Instantiate(stageDef.RocketModels[3], rig.transform);
                    rocket.transform.position = camera.ViewportToWorldPoint(new Vector3(.27f, .43f, 42f));
                    rocket.transform.rotation = camera.transform.rotation * Quaternion.Euler(-10f, 74f, -22f);
                    AddPlume(rocket, stage.PlumeOuter, stage.PlumeCore, 4.4f, .66f);
                }

                camera.Render();
                RenderTexture.active = target;
                pixels = new Texture2D(target.width, target.height, TextureFormat.RGB24, false);
                pixels.ReadPixels(new Rect(0, 0, target.width, target.height), 0, 0);
                pixels.Apply();
                byte[] png = pixels.EncodeToPNG();
                Directory.CreateDirectory(ThumbnailDir);
                File.WriteAllBytes(stage.ThumbPath, png);
                Directory.CreateDirectory(Phase3Dir);
                File.WriteAllBytes(stage.ThumbDocPath, png);
                ImportSprite(stage.ThumbPath, 1024);
                Sprite sprite = AssetDatabase.LoadAllAssetsAtPath(stage.ThumbPath).OfType<Sprite>().FirstOrDefault();
                StageCatalog catalog = AssetDatabase.LoadAssetAtPath<StageCatalog>("Assets/Game/GeneratedCore/StageCatalog.asset");
                if (catalog == null || catalog.Stages == null || catalog.Stages.Length <= stage.CatalogIndex)
                    throw new InvalidOperationException("StageCatalog missing entry " + stage.CatalogIndex);
                if (catalog.Stages[stage.CatalogIndex].Id != stage.Id)
                    throw new InvalidOperationException($"StageCatalog index {stage.CatalogIndex} is {catalog.Stages[stage.CatalogIndex].Id}, expected {stage.Id}");
                catalog.Stages[stage.CatalogIndex].Thumbnail = sprite;
                EditorUtility.SetDirty(catalog);
                AssetDatabase.SaveAssets();
                Log.AppendLine($"THUMBNAIL {stage.Id}: {stage.ThumbPath} bytes={png.Length} 1280x720 sprite={(sprite != null)} guid={AssetDatabase.AssetPathToGUID(stage.ThumbPath)} preview={stage.ThumbDocPath}");
                AssetDatabase.ImportAsset(stage.ThumbPath, ImportAssetOptions.ForceSynchronousImport);
                _ = AssetDatabase.LoadAssetAtPath<Sprite>(stage.ThumbPath) ?? AssetDatabase.LoadAllAssetsAtPath(stage.ThumbPath).OfType<Sprite>().FirstOrDefault();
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
