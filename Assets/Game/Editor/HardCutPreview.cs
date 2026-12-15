using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.Rendering;
using Object = UnityEngine.Object;

namespace RocketGame.Editor
{
    internal static class HardCutPreview
    {
        internal static byte[] Render(StageDefinition stage, string environmentPath, string rocketPath)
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
            Texture2D pixels = null;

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

                RenderSettings.skybox = stage.Skybox;
                RenderSettings.fog = false;
                RenderSettings.ambientMode = AmbientMode.Flat;
                RenderSettings.ambientLight = new Color(.42f, .46f, .53f);

                var light = new GameObject("Preview daylight").AddComponent<Light>();
                light.transform.SetParent(rig.transform);
                light.type = LightType.Directional;
                light.intensity = 1.08f;
                light.color = Color.Lerp(stage.LightColor, Color.white, .62f);
                light.transform.rotation = Quaternion.Euler(43, -36, 0);
                var fill = new GameObject("Camera-side fill").AddComponent<Light>();
                fill.transform.SetParent(rig.transform);
                fill.type = LightType.Directional;
                fill.intensity = .60f;
                fill.color = new Color(.79f, .87f, 1);
                fill.transform.rotation = camera.transform.rotation;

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
                RenderSettings.skybox = oldSky;
                RenderSettings.fog = oldFog;
                RenderSettings.ambientMode = oldAmbientMode;
                RenderSettings.ambientLight = oldAmbientLight;
                SceneManager.SetActiveScene(previous);
                EditorSceneManager.CloseScene(scene, true);
            }
        }
    }
}
