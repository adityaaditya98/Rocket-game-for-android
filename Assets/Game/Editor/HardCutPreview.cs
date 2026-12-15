using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using Object = UnityEngine.Object;

namespace RocketGame.Editor
{
    internal static class HardCutPreview
    {
        private static bool warmedUp;

        internal static byte[] Render(StageDefinition stage, string environmentPath, string rocketPath)
        {
            if (!warmedUp)
            {
                // The first camera render in a fresh editor/batch process can pick up stale material state
                // (rocket previews came out dark/blue). Render one throwaway frame so shaders, textures and
                // material properties settle before the real stage captures.
                warmedUp = true;
                const string warmEnv = "Assets/Game/Levels/Stage01_DesertOutpost/Prefabs/Generated_Environment.prefab";
                const string warmRocket = "Assets/Game/GeneratedCore/Vehicles/Prefabs/DuneRunner_4.prefab";
                var warmStage = AssetDatabase.LoadAssetAtPath<StageDefinition>("Assets/Game/Levels/Stage01_DesertOutpost/Stage01_DesertOutpost_Config.asset");
                if (warmStage != null && AssetDatabase.LoadAssetAtPath<GameObject>(warmEnv) != null &&
                    AssetDatabase.LoadAssetAtPath<GameObject>(warmRocket) != null)
                    RenderInternal(warmStage, warmEnv, warmRocket);
            }
            return RenderInternal(stage, environmentPath, rocketPath);
        }

        private static byte[] RenderInternal(StageDefinition stage, string environmentPath, string rocketPath)
        {
            Scene previous = SceneManager.GetActiveScene();
            Scene scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Additive);
            SceneManager.SetActiveScene(scene);
            var rig = new GameObject("Hard Cut preview rig");
            var target = new RenderTexture(1280, 720, 24, RenderTextureFormat.ARGB32);
            RenderTexture previousTarget = RenderTexture.active;
            Material oldSky = RenderSettings.skybox;
            bool oldFog = RenderSettings.fog;
            AmbientMode oldAmbientMode = RenderSettings.ambientMode;
            Color oldAmbientLight = RenderSettings.ambientLight;
            Color oldAmbientSky = RenderSettings.ambientSkyColor;
            Color oldAmbientEquator = RenderSettings.ambientEquatorColor;
            Color oldAmbientGround = RenderSettings.ambientGroundColor;
            DefaultReflectionMode oldReflectionMode = RenderSettings.defaultReflectionMode;
            int oldReflectionResolution = RenderSettings.defaultReflectionResolution;
            float oldReflectionIntensity = RenderSettings.reflectionIntensity;
            int oldReflectionBounces = RenderSettings.reflectionBounces;
            Texture2D pixels = null;
            VolumeProfile previewProfile = null;

            try
            {
                var environment = AssetDatabase.LoadAssetAtPath<GameObject>(environmentPath);
                Object.Instantiate(environment, rig.transform);
                var camera = new GameObject("Preview camera").AddComponent<Camera>();
                camera.transform.SetParent(rig.transform);
                camera.scene = scene;
                float z = new[] { 501, 1360, 2060, 2670 }[stage.Id];
                Vector3 site = new Vector3(0, 35 + 6 * stage.Id, z);
                Vector3 angle = stage.Id switch
                {
                    1 => new Vector3(106, 75, -154),
                    2 => new Vector3(90, 112, -178),
                    3 => new Vector3(-202, 61, -142),
                    _ => new Vector3(109, 60, -132)
                };
                camera.transform.position = site + angle;
                camera.transform.LookAt(site);
                camera.fieldOfView = 53;
                camera.nearClipPlane = .25f;
                camera.farClipPlane = 2700;
                camera.targetTexture = target;
                camera.clearFlags = CameraClearFlags.Skybox;
                camera.allowHDR = false;
                camera.GetUniversalAdditionalCameraData().renderPostProcessing = true;

                var light = new GameObject("Preview daylight").AddComponent<Light>();
                light.transform.SetParent(rig.transform);
                light.type = LightType.Directional;
                light.transform.rotation = Quaternion.Euler(43, -36, 0);
                ArcadeLook.ApplyStageEnvironment(stage, light);
                light.intensity = 1.0f;
                light.color = Color.Lerp(stage.LightColor, Color.white, .42f);
                RenderSettings.fog = false;

                // Keyed camera-side fill keeps the hero rocket readable even when the stage sun is blocked
                // by a landmark in the preview composition.
                var fill = new GameObject("Camera-side fill").AddComponent<Light>();
                fill.transform.SetParent(rig.transform);
                fill.type = LightType.Directional;
                fill.intensity = .82f;
                fill.color = Color.Lerp(stage.LightColor, Color.white, .35f);
                fill.transform.rotation = camera.transform.rotation;

                previewProfile = ArcadeLook.CreatePostProfile();
                var volume = rig.AddComponent<Volume>();
                volume.isGlobal = true;
                volume.priority = 10f;
                volume.sharedProfile = previewProfile;

                GameObject prefab = AssetDatabase.LoadAssetAtPath<GameObject>(rocketPath);
                GameObject rocket = Object.Instantiate(prefab, rig.transform);
                rocket.transform.position = camera.ViewportToWorldPoint(new Vector3(.30f, .48f, 16f));
                rocket.transform.rotation = camera.transform.rotation * Quaternion.Euler(-12, 71, -18);
                Transform nozzle = rocket.transform.Find("Nozzle anchor");
                var art = new ArcadeArt(Shader.Find("Universal Render Pipeline/Lit"));
                Color glow = stage.Id switch
                {
                    1 => new Color32(105, 224, 255, 255),
                    2 => new Color32(255, 122, 61, 255),
                    3 => new Color32(90, 184, 255, 255),
                    _ => new Color32(255, 209, 102, 255)
                };

                if (stage.Id == 3)
                {
                    Plume(-.24f, .23f, 2.05f);
                    Plume(.24f, .23f, 2.05f);
                }
                else Plume(0, stage.Id == 2 ? .61f : .42f, 1.98f);

                camera.Render();
                RenderTexture.active = target;
                pixels = new Texture2D(target.width, target.height, TextureFormat.RGB24, false);
                pixels.ReadPixels(new Rect(0, 0, target.width, target.height), 0, 0);
                pixels.Apply();
                return pixels.EncodeToPNG();

                void Plume(float x, float width, float length)
                {
                    GameObject flame = art.Ringed("Stage exhaust", nozzle, Vector3.right * x,
                        new[] { new Vector2(.01f, width * .83f), new Vector2(length * .37f, width),
                            new Vector2(length, .035f) }, 7, glow);
                    flame.transform.localRotation = Quaternion.Euler(90, 0, 0);
                    Material material = flame.GetComponent<MeshRenderer>().sharedMaterial;
                    material.EnableKeyword("_EMISSION");
                    material.SetColor("_EmissionColor", glow * 1.4f);
                }
            }
            finally
            {
                RenderTexture.active = previousTarget;
                if (pixels != null) Object.DestroyImmediate(pixels);
                Object.DestroyImmediate(rig);
                Object.DestroyImmediate(target);
                if (previewProfile != null) Object.DestroyImmediate(previewProfile);
                RenderSettings.skybox = oldSky;
                RenderSettings.fog = oldFog;
                RenderSettings.ambientMode = oldAmbientMode;
                RenderSettings.ambientLight = oldAmbientLight;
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
