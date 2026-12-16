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
    /// <summary>Graphics-enabled Unity capture of the Phase 4 Cash Core variants for art-direction review.
    /// Produces, per stage:
    ///   preview-&lt;key&gt;-cashcore-scene.png (1080x2340): the real Generated_Environment scene + Phase 4 hardware
    ///     overlay presenter (legacy Cash Core renderers hidden, authored CashCore prefab child active at its real
    ///     risk-route position) rendered with the stage sky/ambient/post profile.
    ///   preview-&lt;key&gt;-cashcore-asset.png (1080x1350): studio close-up of the authored Cash Core prefab using
    ///     its real stage materials under neutral 3-point lighting.
    /// These are Unity graphics-enabled renders, NOT device captures. Batch entry:
    ///   -executeMethod RocketGame.Editor.Phase4PreviewCapture.CapturePhase4Previews (no -nographics).</summary>
    public static class Phase4PreviewCapture
    {
        private const string Phase4Dir = "docs/real-hardware/phase4";
        private const string LogPath = "docs/real-hardware/phase4/preview-capture-log.txt";
        private static readonly StringBuilder Log = new StringBuilder();

        private sealed class PreviewStage
        {
            public string Key, Title, ConfigPath, EnvPath, LegacyCoreName;
            public Color Background, RimColor;
        }

        private static readonly PreviewStage[] Stages =
        {
            new PreviewStage
            {
                Key = "arctic", Title = "Arctic",
                ConfigPath = "Assets/Game/Levels/Stage02_ArcticHarbor/Stage02_ArcticHarbor_Config.asset",
                EnvPath = "Assets/Game/Levels/Stage02_ArcticHarbor/Prefabs/Generated_Environment.prefab",
                LegacyCoreName = "Bonus Cash Core",
                Background = new Color(.035f, .075f, .11f, 1f), RimColor = new Color(.42f, .86f, 1f, 1f),
            },
            new PreviewStage
            {
                Key = "volcanic", Title = "Volcanic",
                ConfigPath = "Assets/Game/Levels/Stage03_VolcanicCanyon/Stage03_VolcanicCanyon_Config.asset",
                EnvPath = "Assets/Game/Levels/Stage03_VolcanicCanyon/Prefabs/Generated_Environment.prefab",
                LegacyCoreName = "Bonus Cash Core",
                Background = new Color(.075f, .04f, .032f, 1f), RimColor = new Color(1f, .52f, .16f, 1f),
            },
            new PreviewStage
            {
                Key = "megapolis", Title = "Megapolis",
                ConfigPath = "Assets/Game/Levels/Stage04_MegapolisAtoll/Stage04_MegapolisAtoll_Config.asset",
                EnvPath = "Assets/Game/Levels/Stage04_MegapolisAtoll/Prefabs/Generated_Environment.prefab",
                LegacyCoreName = "Bonus Cash Core",
                Background = new Color(.045f, .055f, .10f, 1f), RimColor = new Color(.34f, .70f, 1f, 1f),
            },
        };

        [MenuItem("Rocket Game/Capture Phase 4 Previews")]
        public static void CapturePhase4Previews()
        {
            Log.Clear();
            Directory.CreateDirectory(Phase4Dir);
            try
            {
                const string bootstrapScene = "Assets/Game/Bootstrap/Scene_Bootstrap.unity";
                if (File.Exists(Path.Combine(Application.dataPath, "..", bootstrapScene)) &&
                    SceneManager.GetActiveScene().path != bootstrapScene)
                    EditorSceneManager.OpenScene(bootstrapScene, OpenSceneMode.Single);
                foreach (PreviewStage stage in Stages)
                {
                    RenderSceneCapture(stage);
                    RenderAssetCapture(stage);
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
            Debug.Log("Phase4PreviewCapture complete. Log: " + LogPath);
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

        private static void ApplyStageEnvironment(StageDefinition stageDef, Light sun, bool fog)
        {
            (Color horizon, Color zenith) = StageArt.SkyGradient(stageDef.Id);
            RenderSettings.skybox = stageDef.Skybox;
            RenderSettings.fog = fog;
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
        }

        private static byte[] RenderToPng(Transform rig, Camera camera, int width, int height)
        {
            var target = new RenderTexture(width, height, 24, RenderTextureFormat.ARGB32);
            RenderTexture previousTarget = RenderTexture.active;
            Texture2D pixels = null;
            try
            {
                camera.targetTexture = target;
                camera.Render();
                RenderTexture.active = target;
                pixels = new Texture2D(width, height, TextureFormat.RGB24, false);
                pixels.ReadPixels(new Rect(0, 0, width, height), 0, 0);
                pixels.Apply();
                return pixels.EncodeToPNG();
            }
            finally
            {
                RenderTexture.active = previousTarget;
                camera.targetTexture = null;
                if (pixels != null) Object.DestroyImmediate(pixels);
                Object.DestroyImmediate(target);
            }
        }

        private static void RenderSceneCapture(PreviewStage stage)
        {
            Scene previous = SceneManager.GetActiveScene();
            Scene scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Additive);
            SceneManager.SetActiveScene(scene);
            var rig = new GameObject("Phase 4 scene preview rig");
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
            VolumeProfile profile = null;
            try
            {
                StageDefinition stageDef = AssetDatabase.LoadAssetAtPath<StageDefinition>(stage.ConfigPath);
                GameObject envPrefab = AssetDatabase.LoadAssetAtPath<GameObject>(stage.EnvPath);
                if (stageDef == null || envPrefab == null || stageDef.EnvironmentHardware == null)
                    throw new InvalidOperationException(stage.Key + ": stage config / environment / overlay missing");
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
                if (presenter.HardwareCore == null) throw new InvalidOperationException(stage.Key + ": presenter hardwareCore not wired");
                GameObject core = presenter.HardwareCore;
                core.transform.Rotate(0f, 22f, 0f, Space.World);
                foreach (LODGroup group in core.GetComponentsInChildren<LODGroup>(true)) group.ForceLOD(0);
                Bounds coreBounds = RendererBounds(core);
                int legacyEnabled = world.CashCore.GetComponentsInChildren<Renderer>(true).Count(r => r.enabled);
                int hwEnabled = core.GetComponentsInChildren<Renderer>(true).Count(r => r.enabled);
                Log.AppendLine($"SCENE {stage.Key}: legacyCoreRenderersEnabled={legacyEnabled} hardwareCoreRenderersEnabled={hwEnabled} coreCenter={coreBounds.center:F2} coreSize={coreBounds.size:F2} overlayChildren={overlay.transform.childCount}");

                Vector3 center = coreBounds.center;
                Vector3 cameraPos = center + new Vector3(-8.4f, 4.0f, -28.5f);
                Vector3 lookAt = center + new Vector3(0f, -0.3f, 2.5f);

                var camera = new GameObject("Phase 4 preview camera").AddComponent<Camera>();
                camera.transform.SetParent(rig.transform);
                camera.scene = scene;
                camera.transform.position = cameraPos;
                camera.transform.LookAt(lookAt);
                camera.fieldOfView = 58f;
                camera.nearClipPlane = .3f;
                camera.farClipPlane = 4600f;
                camera.clearFlags = CameraClearFlags.Skybox;
                camera.allowHDR = true;
                camera.GetUniversalAdditionalCameraData().renderPostProcessing = true;

                var sun = new GameObject("Phase 4 preview sun").AddComponent<Light>();
                sun.transform.SetParent(rig.transform);
                sun.type = LightType.Directional;
                sun.transform.rotation = Quaternion.Euler(42f, -34f, 0f);
                ApplyStageEnvironment(stageDef, sun, true);
                var fill = AddDirectional(rig.transform, "Phase 4 preview fill", camera.transform.rotation,
                    Color.Lerp(stageDef.LightColor, Color.white, .45f), .42f);
                profile = ArcadeLook.CreatePostProfile();
                var volume = rig.AddComponent<Volume>();
                volume.isGlobal = true;
                volume.priority = 10f;
                volume.sharedProfile = profile;

                byte[] png = RenderToPng(rig.transform, camera, 1080, 2340);
                string outPath = Phase4Dir + "/preview-" + stage.Key + "-cashcore-scene.png";
                File.WriteAllBytes(outPath, png);
                Log.AppendLine($"WROTE {outPath} bytes={png.Length} 1080x2340 camera={cameraPos:F1} lookAt={lookAt:F1} (Unity graphics-enabled in-scene render of real env + overlay presenter; not a device capture)");
            }
            finally
            {
                Object.DestroyImmediate(rig);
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

        private static void RenderAssetCapture(PreviewStage stage)
        {
            Scene previous = SceneManager.GetActiveScene();
            Scene scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Additive);
            SceneManager.SetActiveScene(scene);
            var rig = new GameObject("Phase 4 asset preview rig");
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
            VolumeProfile profile = null;
            try
            {
                StageDefinition stageDef = AssetDatabase.LoadAssetAtPath<StageDefinition>(stage.ConfigPath);
                GameObject corePrefab = AssetDatabase.LoadAssetAtPath<GameObject>(
                    "Assets/Game/Content/Hardware/" + stage.Title + "/Prefabs/World/CashCore.prefab");
                if (stageDef == null || corePrefab == null) throw new InvalidOperationException(stage.Key + ": stage config / CashCore prefab missing");
                GameObject core = Object.Instantiate(corePrefab, rig.transform);
                core.transform.position = Vector3.zero;
                core.transform.rotation = Quaternion.Euler(0f, 24f, 0f);
                foreach (LODGroup group in core.GetComponentsInChildren<LODGroup>(true)) group.ForceLOD(0);
                Bounds b = RendererBounds(core);
                float radius = b.extents.magnitude;
                Vector3 center = b.center;
                Vector3 dir = new Vector3(0.60f, 0.30f, -0.74f).normalized;
                float distance = Mathf.Max(radius * 3.55f, 3.0f);
                Vector3 cameraPos = center + dir * distance;

                var camera = new GameObject("Phase 4 asset preview camera").AddComponent<Camera>();
                camera.transform.SetParent(rig.transform);
                camera.scene = scene;
                camera.transform.position = cameraPos;
                camera.transform.LookAt(center + Vector3.up * .05f);
                camera.fieldOfView = 30f;
                camera.nearClipPlane = .1f;
                camera.farClipPlane = 200f;
                camera.clearFlags = CameraClearFlags.SolidColor;
                camera.backgroundColor = stage.Background;
                camera.allowHDR = true;
                camera.GetUniversalAdditionalCameraData().renderPostProcessing = true;

                RenderSettings.skybox = null;
                RenderSettings.fog = false;
                RenderSettings.ambientMode = AmbientMode.Trilight;
                RenderSettings.ambientSkyColor = Color.Lerp(stage.Background, Color.white, .26f);
                RenderSettings.ambientEquatorColor = Color.Lerp(stage.Background, stage.RimColor, .16f);
                RenderSettings.ambientGroundColor = stage.Background * .55f;
                RenderSettings.defaultReflectionMode = DefaultReflectionMode.Custom;
                RenderSettings.reflectionIntensity = .55f;
                var key = AddDirectional(rig.transform, "Key", Quaternion.Euler(34f, -38f, 0f), stageDef.LightColor, 1.55f);
                key.shadows = LightShadows.None;
                AddDirectional(rig.transform, "Fill", camera.transform.rotation * Quaternion.Euler(4f, -26f, 0f), Color.Lerp(stageDef.LightColor, stage.RimColor, .35f), .55f);
                AddDirectional(rig.transform, "Rim", Quaternion.Euler(18f, 152f, 0f), stage.RimColor, 1.25f);
                profile = ArcadeLook.CreatePostProfile();
                var volume = rig.AddComponent<Volume>();
                volume.isGlobal = true;
                volume.priority = 10f;
                volume.sharedProfile = profile;

                byte[] png = RenderToPng(rig.transform, camera, 1080, 1350);
                string outPath = Phase4Dir + "/preview-" + stage.Key + "-cashcore-asset.png";
                File.WriteAllBytes(outPath, png);
                Log.AppendLine($"WROTE {outPath} bytes={png.Length} 1080x1350 boundsSize={b.size:F2} camera={cameraPos:F1} (Unity graphics-enabled authored-asset preview; not a device capture)");
            }
            finally
            {
                Object.DestroyImmediate(rig);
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

        private static Bounds RendererBounds(GameObject go)
        {
            Renderer[] rs = go.GetComponentsInChildren<Renderer>(true);
            if (rs.Length == 0) throw new InvalidOperationException(go.name + " has no renderers");
            Bounds b = rs[0].bounds;
            for (int i = 1; i < rs.Length; i++) b.Encapsulate(rs[i].bounds);
            return b;
        }
    }
}
