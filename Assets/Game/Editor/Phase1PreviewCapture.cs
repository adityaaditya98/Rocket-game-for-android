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

namespace RocketGame.Editor
{
    /// <summary>Unity graphics-enabled preview renders for Phase 1 (base livery, no cosmetic override):
    /// per-stage hangar-pose hardware shot, all four rocket tiers and all four launcher tiers.
    /// These are Unity batch previews written to docs/real-hardware/phase1/ (not device captures).</summary>
    public static class Phase1PreviewCapture
    {
        private const string OutDir = "docs/real-hardware/phase1";
        private const string LogPath = OutDir + "/preview-capture-log.txt";
        private static readonly StringBuilder Log = new StringBuilder();

        [MenuItem("Rocket Game/Capture Phase 1 Previews")]
        public static void CapturePhase1Previews()
        {
            Directory.CreateDirectory(OutDir);
            Log.Clear();
            try
            {
                CaptureStage("arctic", "Assets/Game/Levels/Stage02_ArcticHarbor/Stage02_ArcticHarbor_Config.asset", new Color(0.42f, 0.55f, 0.66f));
                CaptureStage("volcanic", "Assets/Game/Levels/Stage03_VolcanicCanyon/Stage03_VolcanicCanyon_Config.asset", new Color(0.36f, 0.25f, 0.22f));
                CaptureStage("megapolis", "Assets/Game/Levels/Stage04_MegapolisAtoll/Stage04_MegapolisAtoll_Config.asset", new Color(0.28f, 0.30f, 0.46f));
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
            Debug.Log("Phase1PreviewCapture completed: " + LogPath);
        }

        private static void CaptureStage(string key, string configPath, Color backdrop)
        {
            StageDefinition config = AssetDatabase.LoadAssetAtPath<StageDefinition>(configPath);
            if (config == null) throw new InvalidOperationException("Stage config missing: " + configPath);
            if (config.RocketModels == null || config.RocketModels.Length < 4 || config.LauncherModels == null || config.LauncherModels.Length < 4)
                throw new InvalidOperationException("Stage config is missing Phase 1 vehicle prefabs: " + key);

            // Hero hangar-pose shot (tier 1 = heavy tier on the device save; base livery, no cosmetics).
            RenderScene($"{OutDir}/preview-{key}-hardware.png", key, config, backdrop, rig =>
            {
                GameObject hero = new GameObject("Phase 1 hero");
                hero.transform.SetParent(rig, false);
                GameObject launcher = (GameObject)PrefabUtility.InstantiatePrefab(config.LauncherModels[1], hero.transform);
                launcher.transform.localPosition = Vector3.zero;
                launcher.transform.localRotation = Quaternion.identity;
                GameObject rocket = (GameObject)PrefabUtility.InstantiatePrefab(config.RocketModels[1], hero.transform);
                rocket.transform.localPosition = new Vector3(0f, 0.35f, 0f);
                rocket.transform.localRotation = Quaternion.Euler(-config.LaunchPitch, 0f, 0f);
                Bounds b = BoundsOf(hero);
                AddGround(hero.transform.parent, b.min.y - 0.02f, key);
                Vector3 focus = new Vector3(b.center.x, b.center.y, b.center.z);
                Vector3 dir = new Vector3(-.82f, .24f, -.48f).normalized;
                return new RenderPose(focus, dir, Mathf.Max(6f, b.extents.magnitude) * 0.94f, 42f, 0f, true);
            }, "hero t1 launcher + rocket");

            // All four rocket tiers in a row (base hull/fin palettes + tier hardware).
            RenderScene($"{OutDir}/preview-{key}-rockets.png", key, config, backdrop, rig =>
            {
                var row = new GameObject("Rocket tier row");
                row.transform.SetParent(rig, false);
                float spacing = key == "megapolis" ? 4.3f : key == "volcanic" ? 4.1f : 3.9f;
                for (int t = 0; t < 4; t++)
                {
                    GameObject r = (GameObject)PrefabUtility.InstantiatePrefab(config.RocketModels[t], row.transform);
                    r.transform.localPosition = new Vector3((t - 1.5f) * spacing, 0f, 0f);
                    r.transform.localRotation = Quaternion.identity;
                }
                Bounds b = BoundsOf(row);
                float ground = b.min.y - 0.06f;
                AddGround(rig, ground, key);
                Vector3 focus = b.center + Vector3.up * 0.1f;
                float dist = FitDistance(b, 34f, 16f / 9f, 1.12f);
                Vector3 dir = new Vector3(0.55f, 0.24f, 0.78f).normalized;
                return new RenderPose(focus, dir, dist, 34f, ground, false);
            }, "rockets T0-T3");

            // All four launcher tiers in a row.
            RenderScene($"{OutDir}/preview-{key}-launchers.png", key, config, backdrop, rig =>
            {
                var row = new GameObject("Launcher tier row");
                row.transform.SetParent(rig, false);
                for (int t = 0; t < 4; t++)
                {
                    GameObject l = (GameObject)PrefabUtility.InstantiatePrefab(config.LauncherModels[t], row.transform);
                    l.transform.localPosition = new Vector3((t - 1.5f) * 7.3f, 2.05f, 0f);
                    l.transform.localRotation = Quaternion.identity;
                }
                Bounds b = BoundsOf(row);
                AddGround(rig, 0f, key);
                float dist = FitDistance(b, 34f, 16f / 9f, 1.12f);
                Vector3 dir = new Vector3(0.52f, 0.26f, 0.78f).normalized;
                return new RenderPose(b.center, dir, dist, 34f, 0f, false);
            }, "launchers T0-T3");
        }

        private struct RenderPose
        {
            public Vector3 Focus;
            public Vector3 Dir;
            public float DistanceOrRadius;
            public float Fov;
            public float GroundY;
            public bool RadiusMode;
            public RenderPose(Vector3 focus, Vector3 dir, float value, float fov, float groundY, bool radiusMode)
            {
                Focus = focus; Dir = dir; DistanceOrRadius = value; Fov = fov; GroundY = groundY; RadiusMode = radiusMode;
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
            plane.transform.localScale = new Vector3(60f, 1f, 60f);
            Color groundColor = key == "arctic" ? new Color(0.22f, 0.28f, 0.34f)
                : key == "volcanic" ? new Color(0.13f, 0.105f, 0.095f)
                : new Color(0.13f, 0.15f, 0.21f);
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

        private static void RenderScene(string outputPath, string key, StageDefinition config, Color backdrop, PoseBuilder builder, string label)
        {
            Scene scene = SceneManager.GetActiveScene();
            const int width = 1280, height = 720;
            var rig = new GameObject("Phase 1 preview rig");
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
                float distance = pose.RadiusMode
                    ? Mathf.Max(.5f, pose.DistanceOrRadius) / Mathf.Tan(fov * .5f * Mathf.Deg2Rad) * .90f
                    : pose.DistanceOrRadius;
                camera.transform.position = pose.Focus + pose.Dir * distance;
                camera.transform.LookAt(pose.Focus);
                camera.fieldOfView = fov;
                camera.nearClipPlane = .1f;
                camera.farClipPlane = 400f;
                camera.clearFlags = CameraClearFlags.SolidColor;
                camera.backgroundColor = backdrop;
                camera.allowHDR = false;
                camera.allowMSAA = true;
                camera.targetTexture = target;
                camera.GetUniversalAdditionalCameraData().renderPostProcessing = false;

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
                Log.AppendLine($"PREVIEW {outputPath} [{label}] stage={key} bytes={png.Length} fov={fov:F0} camera={camera.transform.position:F1} focus={pose.Focus:F1}");
            }
            finally
            {
                RenderTexture.active = previousTarget;
                if (pixels != null) UnityEngine.Object.DestroyImmediate(pixels);
                UnityEngine.Object.DestroyImmediate(rig);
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
