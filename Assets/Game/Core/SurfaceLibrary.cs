using System.Collections.Generic;
using UnityEngine;

namespace RocketGame
{
    /// <summary>Material surface families used by the procedural art pipeline.</summary>
    public enum SurfaceId
    {
        None = 0,
        Sandstone,
        Sand,
        Timber,
        Concrete,
        Ice,
        Snow,
        Basalt,
        CharredRock,
        LavaCrust,
        DarkSteel,
        BrushedSteel,
        Gunmetal,
        CorrugatedSteel,
        Painted,
        Glass,
        CityFacade,
    }

    public readonly struct SurfaceDefinition
    {
        public readonly string Name;
        public readonly string Texture;
        public readonly float Tiling;
        public readonly Color Tint;
        public readonly float Smoothness;
        public readonly float Metallic;
        public readonly float NormalScale;
        public readonly float Occlusion;
        public readonly Color EmissionTint;
        public readonly float EmissionStrength;

        public SurfaceDefinition(string name, string texture, float tiling, Color tint, float smoothness,
            float metallic, float normalScale, float occlusion, Color emissionTint = default, float emissionStrength = 0f)
        {
            Name = name;
            Texture = texture;
            Tiling = tiling;
            Tint = tint;
            Smoothness = smoothness;
            Metallic = metallic;
            NormalScale = normalScale;
            Occlusion = occlusion;
            EmissionTint = emissionTint;
            EmissionStrength = emissionStrength;
        }
    }

    /// <summary>
    /// Maps surface families to packed URP/Lit texture sets in Resources/Surfaces.
    /// Texture contract: _BaseColor (sRGB), _Normal (GL +Y, linear), _Mask (R=Metallic, G=AO, A=Smoothness), _Emission.
    /// </summary>
    public static class SurfaceLibrary
    {
        private static readonly Dictionary<SurfaceId, SurfaceDefinition> Definitions = Build();
        private static readonly Dictionary<string, Texture2D> TextureCache = new Dictionary<string, Texture2D>();

        private static Dictionary<SurfaceId, SurfaceDefinition> Build()
        {
            var w = Color.white;
            return new Dictionary<SurfaceId, SurfaceDefinition>
            {
                [SurfaceId.Sandstone] = new SurfaceDefinition("Sandstone", "Rock029", 1f / 11.0f, w, 1f, 0f, 1.15f, 1f),
                [SurfaceId.Sand] = new SurfaceDefinition("Sand", "Ground054", 1f / 7.0f, w, 1f, 0f, 1f, 1f),
                [SurfaceId.Timber] = new SurfaceDefinition("Timber", "Planks037A", 1f / 3.8f, new Color(0.93f, 0.9f, 0.86f), 1f, 0f, 1.15f, 1f),
                [SurfaceId.Concrete] = new SurfaceDefinition("Concrete", "Concrete049", 1f / 6.0f, w, 1f, 0f, 1f, 1f),
                [SurfaceId.Ice] = new SurfaceDefinition("Ice", "Ice003", 1f / 14.0f, new Color(0.74f, 0.94f, 1f), 1.08f, 0f, 1.25f, 1f,
                    new Color(0.2f, 0.65f, 0.85f), 0.08f),
                [SurfaceId.Snow] = new SurfaceDefinition("Snow", "Snow014", 1f / 6.0f, new Color(0.97f, 0.99f, 1f), 1f, 0f, 0.9f, 1f),
                [SurfaceId.Basalt] = new SurfaceDefinition("Basalt", "Rock035", 1f / 11.0f, new Color(1f, 0.97f, 0.98f), 1f, 0f, 1.25f, 1f),
                [SurfaceId.CharredRock] = new SurfaceDefinition("CharredRock", "Rock031", 1f / 12.0f, new Color(0.85f, 0.8f, 0.82f), 1f, 0f, 1.15f, 1f),
                [SurfaceId.LavaCrust] = new SurfaceDefinition("LavaCrust", "Lava001", 1f / 10.0f, w, 1f, 0f, 1.2f, 1f, w, 2.1f),
                [SurfaceId.DarkSteel] = new SurfaceDefinition("DarkSteel", "Metal046B", 1f / 3.5f, w, 1f, 0f, 1f, 1f),
                [SurfaceId.BrushedSteel] = new SurfaceDefinition("BrushedSteel", "Metal055A", 1f / 4.0f, w, 1f, 0f, 1f, 1f),
                [SurfaceId.Gunmetal] = new SurfaceDefinition("Gunmetal", "Metal027", 1f / 3.0f, w, 1f, 0f, 1f, 1f),
                [SurfaceId.CorrugatedSteel] = new SurfaceDefinition("CorrugatedSteel", "CorrugatedSteel009", 1f / 3.5f, w, 1f, 0f, 1f, 1f),
                [SurfaceId.Painted] = new SurfaceDefinition("Painted", "RocketHull", 1f / 2.4f, w, 1f, 0f, 1.25f, 1f),
                [SurfaceId.Glass] = new SurfaceDefinition("Glass", null, 1f, w, 0.92f, 0.12f, 1f, 1f),
                [SurfaceId.CityFacade] = new SurfaceDefinition("CityFacade", "CityFacade", 1f / 12.0f, w, 1f, 0f, 1f, 1f, w, 1.25f),
            };
        }

        public static SurfaceDefinition Definition(SurfaceId id) =>
            Definitions.TryGetValue(id, out SurfaceDefinition definition) ? definition : default;

        public static Texture2D LoadTexture(string key, string suffix)
        {
            string path = "Surfaces/" + key + "_" + suffix;
            if (TextureCache.TryGetValue(path, out Texture2D cached)) return cached;
            Texture2D texture = Resources.Load<Texture2D>(path);
            TextureCache[path] = texture;
            return texture;
        }

        public static void ClearCache() => TextureCache.Clear();

        public static Material CreateMaterial(Shader shader, SurfaceId id, Color? tintOverride)
        {
            if (!Definitions.TryGetValue(id, out SurfaceDefinition def))
                throw new KeyNotFoundException("No surface definition for " + id);

            Color multiplier = tintOverride ?? Color.white;
            Color tint = new Color(def.Tint.r * multiplier.r, def.Tint.g * multiplier.g, def.Tint.b * multiplier.b, 1f);
            // Painted hulls and canopies receive sRGB paint picks; linearise the tint so the colours read as real
            // painted surfaces (charcoal hauler stays dark, burnt orange stays rich) instead of pastel/washed colour.
            if (id == SurfaceId.Painted || id == SurfaceId.Glass) tint = tint.linear;
            string suffix = tintOverride.HasValue && id != SurfaceId.Painted ? "_" + ColorUtility.ToHtmlStringRGB(tintOverride.Value) : "";
            if (id == SurfaceId.Painted && tintOverride.HasValue) suffix = "_" + ColorUtility.ToHtmlStringRGB(tintOverride.Value);
            var material = new Material(shader)
            {
                name = def.Name + suffix,
                color = tint
            };
            material.SetFloat("_WorkflowMode", 1f);
            material.SetFloat("_SpecularHighlights", 1f);
            material.SetFloat("_EnvironmentReflections", 1f);
            material.SetFloat("_GlossyReflections", 1f);
            material.SetFloat("_SmoothnessTextureChannel", 0f);
            material.SetFloat("_ReceiveShadows", 1f);

            bool hasBase = false;
            if (!string.IsNullOrEmpty(def.Texture))
            {
                Texture2D baseMap = LoadTexture(def.Texture, "BaseColor");
                if (baseMap != null)
                {
                    hasBase = true;
                    material.SetTexture("_BaseMap", baseMap);
                    material.SetTextureScale("_BaseMap", new Vector2(def.Tiling, def.Tiling));
                }
                Texture2D normalMap = LoadTexture(def.Texture, "Normal");
                if (normalMap != null)
                {
                    material.SetTexture("_BumpMap", normalMap);
                    material.SetFloat("_BumpScale", def.NormalScale);
                    material.EnableKeyword("_NORMALMAP");
                }
                Texture2D maskMap = LoadTexture(def.Texture, "Mask");
                if (maskMap != null)
                {
                    material.SetTexture("_MetallicGlossMap", maskMap);
                    material.SetTexture("_OcclusionMap", maskMap);
                    material.SetFloat("_Metallic", 1f);
                    material.SetFloat("_Smoothness", def.Smoothness);
                    material.SetFloat("_OcclusionStrength", def.Occlusion);
                    material.EnableKeyword("_METALLICSPECGLOSSMAP");
                    material.EnableKeyword("_OCCLUSIONMAP");
                }
                Texture2D emissionMap = LoadTexture(def.Texture, "Emission");
                if (emissionMap != null) material.SetTexture("_EmissionMap", emissionMap);
            }
            else
            {
                material.SetFloat("_Smoothness", def.Smoothness);
                material.SetFloat("_Metallic", def.Metallic);
                material.SetFloat("_Glossiness", def.Smoothness);
            }

            if (def.EmissionStrength > 0f)
            {
                material.SetColor("_EmissionColor", def.EmissionTint * def.EmissionStrength);
                material.globalIlluminationFlags = MaterialGlobalIlluminationFlags.RealtimeEmissive;
                material.EnableKeyword("_EMISSION");
            }

            if (!hasBase && !string.IsNullOrEmpty(def.Texture))
            {
                Debug.LogWarning("Surface texture set missing for " + id + " (" + def.Texture + "); using flat fallback tint.");
                material.SetFloat("_Smoothness", 0.32f);
            }
            return material;
        }
    }
}
