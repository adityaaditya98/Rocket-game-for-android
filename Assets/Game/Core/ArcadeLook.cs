using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace RocketGame
{
    /// <summary>Shared stage atmosphere + URP post-processing profile for gameplay and preview captures.</summary>
    public static class ArcadeLook
    {
        public static VolumeProfile CreatePostProfile()
        {
            var profile = ScriptableObject.CreateInstance<VolumeProfile>();
            profile.name = "Arcade Post";
            Tonemapping tone = profile.Add<Tonemapping>(true);
            tone.mode.Override(TonemappingMode.Neutral);

            ColorAdjustments color = profile.Add<ColorAdjustments>(true);
            color.postExposure.Override(-0.08f);
            color.contrast.Override(14f);
            color.saturation.Override(8f);

            Bloom bloom = profile.Add<Bloom>(true);
            bloom.threshold.Override(1.0f);
            bloom.intensity.Override(0.38f);
            bloom.scatter.Override(0.6f);
            bloom.highQualityFiltering.Override(false);

            Vignette vignette = profile.Add<Vignette>(true);
            vignette.intensity.Override(0.16f);
            vignette.smoothness.Override(0.4f);
            return profile;
        }

        /// <summary>Applies per-stage sun, trilight ambient, fog, skybox and cheap skybox reflection settings.</summary>
        public static void ApplyStageEnvironment(StageDefinition stage, Light sun)
        {
            if (stage == null) return;
            if (sun != null)
            {
                sun.color = stage.LightColor;
                sun.intensity = 1.18f;
            }
            (Color horizon, Color zenith) = StageArt.SkyGradient(stage.Id);
            Color ground = Color.Lerp(horizon, new Color(0.12f, 0.13f, 0.15f, 1f), 0.68f);
            RenderSettings.ambientMode = AmbientMode.Trilight;
            // Slightly neutralised sky/bounce ambient keeps shadowed sides of painted hulls (hangar view, under-wing
            // sides) reading as their real livery colour instead of sinking into blue sky reflection.
            RenderSettings.ambientSkyColor = Color.Lerp(zenith, new Color(0.84f, 0.87f, 0.92f, 1f), 0.58f) * 0.92f;
            RenderSettings.ambientEquatorColor = Color.Lerp(stage.Sky, new Color(0.80f, 0.77f, 0.72f, 1f), 0.62f) * 0.84f;
            RenderSettings.ambientGroundColor = ground * 0.95f;
            RenderSettings.skybox = stage.Skybox;
            RenderSettings.fog = true;
            RenderSettings.fogMode = FogMode.Linear;
            RenderSettings.fogColor = stage.Skybox != null ? stage.Skybox.GetColor("_Horizon") : stage.Sky;
            RenderSettings.fogStartDistance = stage.HazeStart;
            RenderSettings.fogEndDistance = stage.HazeEnd;
            RenderSettings.defaultReflectionMode = DefaultReflectionMode.Skybox;
            RenderSettings.defaultReflectionResolution = 128;
            RenderSettings.reflectionIntensity = 0.85f;
            RenderSettings.reflectionBounces = 1;
        }
    }
}
