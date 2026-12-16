using System;
using System.Collections.Generic;
using System.IO;
using System.Text;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEngine.SceneManagement;

namespace RocketGame.Editor
{
    /// <summary>Unity graphics-enabled renders for Phase 2 capital targets (hero 16:9, portrait gameplay-distance
    /// approach 1080x2340, and in-scene integration over the untouched legacy generated environment with the
    /// StageHardwarePresenter overlay applied). These are Unity batch renders written to docs/real-hardware/phase2/
    /// (not device captures; Megapolis device capture is tracked separately).</summary>
    public static class Phase2PreviewCapture
    {
        private const string OutDir = "docs/real-hardware/phase2";
        private const string LogPath = OutDir + "/preview-capture-log.txt";
        private static readonly StringBuilder Log = new StringBuilder();

        [MenuItem("Rocket Game/Capture Phase 2 Previews")]
        public static void CapturePhase2Previews()
        {
            Directory.CreateDirectory(OutDir);
            Log.Clear();
            try
            {
                CaptureStage("arctic", "Arctic", "IceboundFortress", new Color(0.50f, 0.62f, 0.70f),
                    "Assets/Game/Levels/Stage02_ArcticHarbor/Stage02_ArcticHarbor_Config.asset",
                    "Assets/Game/Content/Hardware/Arctic/Prefabs/Targets/IceboundFortress.prefab",
                    "Assets/Game/Levels/Stage02_ArcticHarbor/Prefabs/Generated_Environment.prefab");
                CaptureStage("volcanic", "Volcanic", "MagmaStronghold", new Color(0.36f, 0.25f, 0.22f),
                    "Assets/Game/Levels/Stage03_VolcanicCanyon/Stage03_VolcanicCanyon_Config.asset",
                    "Assets/Game/Content/Hardware/Volcanic/Prefabs/Targets/MagmaStronghold.prefab",
                    "Assets/Game/Levels/Stage03_VolcanicCanyon/Prefabs/Generated_Environment.prefab");
                CaptureStage("megapolis", "Megapolis", "OffshoreCommandCitadel", new Color(0.30f, 0.30f, 0.46f),
                    "Assets/Game/Levels/Stage04_MegapolisAtoll/Stage04_MegapolisAtoll_Config.asset",
                    "Assets/Game/Content/Hardware/Megapolis/Prefabs/Targets/OffshoreCommandCitadel.prefab",
                    "Assets/Game/Levels/Stage04_MegapolisAtoll/Prefabs/Generated_Environment.prefab");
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
            Debug.Log("Phase2PreviewCapture completed: " + LogPath);
        }

        private static void CaptureStage(string key, string title, string model, Color backdrop, string configPath, string targetPrefabPath, string legacyEnvPath)
        {
            StageDefinition config = AssetDatabase.LoadAssetAtPath<StageDefinition>(configPath);
            if (config == null) throw new InvalidOperationException("Stage config missing: " + configPath);
            GameObject targetPrefab = AssetDatabase.LoadAssetAtPath<GameObject>(targetPrefabPath);
            if (targetPrefab == null) throw new InvalidOperationException("Target prefab missing: " + targetPrefabPath);

            // 1. Hero 16:9 render of the authored target prefab (approach-side 3/4 view).
            RenderScene($"{OutDir}/preview-{key}-target.png", 1280, 720, key, config, backdrop, rig =>
            {
                GameObject inst = (GameObject)PrefabUtility.InstantiatePrefab(targetPrefab, rig);
                inst.transform.localPosition = Vector3.zero;
                inst.transform.localRotation = Quaternion.identity;
                Bounds b = BoundsOf(inst);
                AddGround(rig, b.min.y - 0.03f, key);
                float dist = FitDistance(b, 34f, 16f / 9f, 1.12f);
                Vector3 dir = new Vector3(-0.48f, 0.30f, -0.82f).normalized;
                return new RenderPose(b.center + Vector3.up * 0.6f, dir, dist, 34f, false);
            }, "hero 3/4 approach view");

            // 2. Portrait gameplay-distance approach render (1080x2340, matches phone aspect; Unity render, not device).
            RenderScene($"{OutDir}/preview-{key}-target-approach.png", 1080, 2340, key, config, backdrop, rig =>
            {
                GameObject inst = (GameObject)PrefabUtility.InstantiatePrefab(targetPrefab, rig);
                inst.transform.localPosition = Vector3.zero;
                inst.transform.localRotation = Quaternion.identity;
                // ~122 m out from the target centre, slightly above eyeline, looking at the approach face + beacon.
                Vector3 cameraPos = new Vector3(0f, 5.0f, -122f);
                Vector3 lookAt = new Vector3(0f, 1.2f, 0f);
                return new RenderPose(lookAt, (cameraPos - lookAt).normalized, (cameraPos - lookAt).magnitude, 58f, false);
            }, "portrait approach ~122 m (Unity render)");

            // 3. In-scene integration: untouched legacy generated environment + StageHardwarePresenter overlay applied.
            RenderScene($"{OutDir}/preview-{key}-target-world.png", 1280, 720, key, config, backdrop, rig =>
            {
                GameObject legacyPrefab = AssetDatabase.LoadAssetAtPath<GameObject>(legacyEnvPath);
                if (legacyPrefab == null) throw new InvalidOperationException("Legacy generated environment missing: " + legacyEnvPath);
                GameObject worldRoot = (GameObject)PrefabUtility.InstantiatePrefab(legacyPrefab, rig);
                worldRoot.transform.position = Vector3.zero;
                StageWorld world = worldRoot.GetComponent<StageWorld>();
                if (world == null) throw new InvalidOperationException("Generated environment missing StageWorld: " + legacyEnvPath);
                world.Target.position = config.TargetPosition;
                if (config.EnvironmentHardware == null) throw new InvalidOperationException("EnvironmentHardware overlay not wired for " + key);
                GameObject overlay = (GameObject)PrefabUtility.InstantiatePrefab(config.EnvironmentHardware, world.transform);
                overlay.transform.localPosition = Vector3.zero;
                StageHardwarePresenter presenter = overlay.GetComponent<StageHardwarePresenter>();
                if (presenter == null) throw new InvalidOperationException("Overlay missing StageHardwarePresenter for " + key);
                presenter.Apply();
                Log.AppendLine($"WORLD {key}: overlay applied={presenter.Applied} targetChildren={world.Target.childCount} debrisChildren={world.Debris.childCount}");
                Vector3 t = config.TargetPosition;
                Vector3 focus = t + new Vector3(0f, 0.5f, 0f);
                Vector3 cameraPos = t + new Vector3(0f, 6.5f, -92f);
                return new RenderPose(focus, (cameraPos - focus).normalized, (cameraPos - focus).magnitude, 56f, false);
            }, "in-scene legacy environment + hardware overlay (Unity render)");
        }

        private struct RenderPose
        {
            public Vector3 Focus;
            public Vector3 Dir;
            public float Value;
            public float Fov;
            public bool RadiusMode;
            public RenderPose(Vector3 focus, Vector3 dir, float value, float fov, bool radiusMode)
            {
                Focus = focus; Dir = dir.normalized; Value = value; Fov = fov; RadiusMode = radiusMode;
            }
        }

        private delegate RenderPose PoseBuilder(Transform rig);

        private static float FitDistance(Bounds b, float fov, float aspect, float margin)
        {
            float halfV = Mathf.Tan(fov * 0.5f * Mathf.Deg2Rad);
            float halfH = halfV * aspect;
            float r = b.extents.magnitude;
            float dh = (Mathf.Max(r, Mathf.Abs(b.extents.x) * 1.05f + Mathf.Abs(b.extents.z) * 0.55f)) / halfH;
            float dv = Mathf.Max(b.extents.y * 1.25f, 2.0f) / halfV;
            return Mathf.Max(dh, dv) * margin + Mathf.Abs(b.extents.z) * 0.6f;
        }

        private static void AddGround(Transform rig, float y, string key)
        {
            GameObject plane = GameObject.CreatePrimitive(PrimitiveType.Plane);
            plane.name = "Preview ground";
            plane.transform.SetParent(rig, false);
            plane.transform.position = new Vector3(0f, y, 0f);
            plane.transform.localScale = new Vector3(90f, 1f, 90f);
            Color groundColor = key == "arctic" ? new Color(0.20f, 0.26f, 0.32f)
                : key == "volcanic" ? new Color(0.12f, 0.095f, 0.088f)
                : new Color(0.12f, 0.14f, 0.20f);
            var mat = new Material(Shader.Find("Universal Render Pipeline/Lit"));
            mat.SetColor("_BaseColor", groundColor);
            mat.SetFloat("_Metallic", 0f);
            mat.SetFloat("_Smoothness", 0.22f);
            plane.GetComponent<MeshRenderer>().sharedMaterial = mat;
            plane.GetComponent<MeshRenderer>().shadowCastingMode = ShadowCastingMode.Off;
            UnityEngine.Object.DestroyImmediate(plane.GetComponent<Collider>());
        }

        private static Bounds BoundsOf(GameObject root)
        {
            Renderer[] rs = root.GetComponentsInChildren<Renderer>(true);
            if (rs.Length == 0) return new Bounds(root.transform.position, Vector3.one);
            Bounds b = rs[0].bounds;
            for (int i = 1; i < rs.Length; i++) b.Encapsulate(rs[i].bounds);
            return b;
        }

        private static void RenderScene(string outputPath, int width, int height, string key, StageDefinition config, Color backdrop, PoseBuilder builder, string label)
        {
            Scene scene = SceneManager.GetActiveScene();
            var rig = new GameObject("Phase 2 preview rig");
            var target = new RenderTexture(width, height, 24, RenderTextureFormat.ARGB32);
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
                RenderPose pose = builder(rig.transform);
                var camera = new GameObject("Preview camera").AddComponent<Camera>();
                camera.transform.SetParent(rig.transform);
                camera.scene = scene;
                float fov = pose.Fov;
                float distance = pose.Value;
                camera.transform.position = pose.Focus + pose.Dir * distance;
                camera.transform.LookAt(pose.Focus);
                camera.fieldOfView = fov;
                camera.nearClipPlane = 0.2f;
                camera.farClipPlane = 9000f;
                camera.clearFlags = CameraClearFlags.SolidColor;
                camera.backgroundColor = backdrop;
                // Render with the game's authored post profile (Neutral tonemapping + restrained bloom) so the
                // previews reflect in-game beacon colours/clipping behaviour rather than untonemapped clipping.
                camera.allowHDR = true;
                camera.allowMSAA = true;
                camera.targetTexture = target;
                VolumeProfile previewProfile = ArcadeLook.CreatePostProfile();
                var previewVolume = new GameObject("Preview post volume").AddComponent<Volume>();
                previewVolume.transform.SetParent(rig.transform, false);
                previewVolume.isGlobal = true;
                previewVolume.priority = 10f;
                previewVolume.sharedProfile = previewProfile;
                camera.GetUniversalAdditionalCameraData().renderPostProcessing = true;

                RenderSettings.fog = false;
                RenderSettings.ambientMode = AmbientMode.Trilight;
                RenderSettings.ambientSkyColor = new Color(.82f, .86f, .92f) * 0.85f;
                RenderSettings.ambientEquatorColor = new Color(.64f, .67f, .72f) * 0.75f;
                RenderSettings.ambientGroundColor = new Color(.38f, .35f, .32f) * 0.65f;
                Light keyLight = AddDirectional(rig.transform, "Key light", Quaternion.Euler(42f, -32f, 0f), Color.Lerp(config.LightColor, new Color(1f, .96f, .88f), 0.5f), 1.35f);
                keyLight.shadows = LightShadows.Soft;
                keyLight.shadowStrength = 0.55f;
                keyLight.shadowBias = 0.05f;
                AddDirectional(rig.transform, "Fill light", Quaternion.Euler(16f, 118f, 0f), new Color(.78f, .88f, 1f), .55f);
                AddDirectional(rig.transform, "Rim light", Quaternion.Euler(-8f, 205f, 0f), new Color(1f, .88f, .72f), .48f);

                camera.Render();
                RenderTexture.active = target;
                pixels = new Texture2D(target.width, target.height, TextureFormat.RGB24, false);
                pixels.ReadPixels(new Rect(0, 0, target.width, target.height), 0, 0);
                pixels.Apply();
                byte[] png = pixels.EncodeToPNG();
                File.WriteAllBytes(outputPath, png);
                Log.AppendLine($"PREVIEW {outputPath} [{label}] {width}x{height} stage={key} bytes={png.Length} fov={fov:F0} camera={camera.transform.position:F1} focus={pose.Focus:F1}");
            }
            finally
            {
                RenderTexture.active = previousTarget;
                if (pixels != null) UnityEngine.Object.DestroyImmediate(pixels);
                Volume previewVolume = rig != null ? rig.GetComponentInChildren<Volume>() : null;
                VolumeProfile previewProfile = previewVolume != null ? previewVolume.sharedProfile : null;
                UnityEngine.Object.DestroyImmediate(rig);
                if (previewProfile != null) UnityEngine.Object.DestroyImmediate(previewProfile);
                UnityEngine.Object.DestroyImmediate(target);
                RenderSettings.ambientMode = oldAmbientMode;
                RenderSettings.ambientLight = oldAmbientLight;
                RenderSettings.ambientSkyColor = oldAmbientSky;
                RenderSettings.ambientEquatorColor = oldAmbientEquator;
                RenderSettings.ambientGroundColor = oldAmbientGround;
                RenderSettings.fog = oldFog;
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
    }
}
