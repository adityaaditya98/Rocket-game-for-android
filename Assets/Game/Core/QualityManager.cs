using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace RocketGame
{
    public sealed class QualityManager : MonoBehaviour
    {
        private const float WindowSeconds = 3;
        private float elapsed;
        private int frames;
        private bool reduce;
        private int tier = -1;
        private int lastPreference;
        private float nextChange;
        private UniversalRenderPipelineAsset instance;
        private RenderPipelineAsset previous;
        public float Emission => tier <= 0 ? .35f : tier == 1 ? .70f : 1f;
        /// <summary>Read-only diagnostic view of the resolved quality tier (-1 before first Apply, 0 LOW, 1 MEDIUM, 2 HIGH).</summary>
        public int Tier => tier;

        public void Apply(CampaignData data, Camera view, StageWorld world, Light sun, bool betweenFlights)
        {
            if (tier < 0 || (lastPreference > 0 && data.Quality == 0)) tier = Classify(SystemInfo.systemMemorySize, SystemInfo.processorCount,
                SystemInfo.graphicsDeviceType == GraphicsDeviceType.Vulkan);
            lastPreference = data.Quality;
            if (data.Quality > 0)
            {
                tier = data.Quality - 1;
                reduce = false;
            }
            else if (betweenFlights && reduce && tier > 0 && Time.unscaledTime >= nextChange)
            {
                tier--;
                reduce = false;
                nextChange = Time.unscaledTime + 12;
            }

            if (view != null)
            {
                view.farClipPlane = tier == 0 ? 2500 : 4000;
                CameraClipping(view, tier);
            }
            if (world != null) world.Details.gameObject.SetActive(tier != 0);
            if (sun != null) sun.shadows = tier == 0 ? LightShadows.None : LightShadows.Hard;
            if (instance == null && GraphicsSettings.currentRenderPipeline is UniversalRenderPipelineAsset original)
            {
                previous = QualitySettings.renderPipeline;
                instance = Instantiate(original);
                QualitySettings.renderPipeline = instance;
            }
            if (instance != null)
            {
                instance.renderScale = tier == 0 ? .65f : tier == 1 ? .85f : 1;
                instance.shadowDistance = tier == 0 ? 0 : tier == 1 ? 120 : 260;
                instance.msaaSampleCount = tier == 2 ? 2 : 1;
            }

            QualitySettings.globalTextureMipmapLimit = 2 - tier;
            QualitySettings.lodBias = tier == 0 ? .45f : tier == 1 ? .8f : 1.2f;
            Application.targetFrameRate = data.FrameRate == 1 ? 30 : data.FrameRate == 2 ? 60 : tier == 0 ? 30 : 60;
            elapsed = 0;
            frames = 0;
        }

        public static int Classify(int memoryMb, int processors, bool vulkan)
        {
            if (memoryMb < 3400 || processors < 6) return 0;
            return memoryMb >= 6500 && vulkan ? 2 : 1;
        }

        public void RecordFrame(float seconds)
        {
            elapsed += seconds;
            frames++;
            if (elapsed < WindowSeconds) return;
            if (frames / elapsed < (Application.targetFrameRate >= 60 ? 45 : 27)) reduce = true;
            elapsed = 0;
            frames = 0;
        }

        private static void CameraClipping(Camera camera, int quality)
        {
            camera.allowMSAA = quality == 2;
            camera.allowHDR = quality == 2;
            UniversalAdditionalCameraData cameraData = camera.GetUniversalAdditionalCameraData();
            cameraData.renderPostProcessing = quality > 0;
        }

        private void OnDestroy()
        {
            if (instance == null) return;
            if (QualitySettings.renderPipeline == instance) QualitySettings.renderPipeline = previous;
            Destroy(instance);
        }
    }
}
