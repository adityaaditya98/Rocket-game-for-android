using System.IO;
using UnityEditor;
using UnityEngine;

namespace RocketGame.Editor
{
    /// <summary>
    /// Applies consistent import settings to the packed PBR surfaces under Assets/Game/Resources/Surfaces.
    /// BaseColor / Emission are sRGB colour, Normal is a linear normal map (OpenGL +Y), Mask is linear data
    /// (R=Metallic, G=Occlusion, A=Smoothness). Every world texture keeps mipmaps so QualityManager's
    /// globalTextureMipmapLimit actually reduces memory and bandwidth on low tiers.
    /// </summary>
    public sealed class ArcadeTexturePostprocessor : AssetPostprocessor
    {
        private const string Root = "Assets/Game/Resources/Surfaces/";

        private static readonly string[] HalfSize = { "Planks037A", "Metal046B", "Metal055A", "Metal027", "CorrugatedSteel009" };

        private void OnPreprocessTexture()
        {
            if (!assetPath.StartsWith(Root, System.StringComparison.Ordinal)) return;
            if (!(assetImporter is TextureImporter importer)) return;

            string name = Path.GetFileNameWithoutExtension(assetPath);
            importer.textureType = TextureImporterType.Default;
            importer.textureShape = TextureImporterShape.Texture2D;
            importer.isReadable = false;
            importer.mipmapEnabled = true;
            importer.mipmapFilter = TextureImporterMipFilter.KaiserFilter;
            importer.filterMode = FilterMode.Bilinear;
            importer.anisoLevel = 4;
            importer.wrapMode = TextureWrapMode.Repeat;
            importer.alphaSource = TextureImporterAlphaSource.None;
            importer.alphaIsTransparency = false;
            importer.npotScale = TextureImporterNPOTScale.None;
            importer.streamingMipmaps = false;

            if (name == "VfxSoftPuff")
            {
                importer.textureType = TextureImporterType.Default;
                importer.sRGBTexture = true;
                importer.alphaSource = TextureImporterAlphaSource.FromInput;
                importer.alphaIsTransparency = true;
                importer.wrapMode = TextureWrapMode.Clamp;
                importer.maxTextureSize = 256;
                importer.textureCompression = TextureImporterCompression.Uncompressed;
                return;
            }

            if (name == "WaterNormal" || name == "CloudNoise")
            {
                importer.sRGBTexture = false;
                importer.maxTextureSize = 512;
                importer.textureCompression = TextureImporterCompression.Compressed;
                return;
            }

            importer.maxTextureSize = IsHalfSize(name) ? 512 : 1024;
            importer.textureCompression = TextureImporterCompression.Compressed;

            if (name.EndsWith("_BaseColor"))
            {
                importer.sRGBTexture = true;
                importer.alphaSource = TextureImporterAlphaSource.None;
            }
            else if (name.EndsWith("_Emission"))
            {
                importer.sRGBTexture = true;
                importer.alphaSource = TextureImporterAlphaSource.None;
            }
            else if (name.EndsWith("_Normal"))
            {
                importer.textureType = TextureImporterType.NormalMap;
                importer.sRGBTexture = false;
                importer.alphaSource = TextureImporterAlphaSource.None;
            }
            else if (name.EndsWith("_Mask"))
            {
                importer.sRGBTexture = false;
                importer.alphaSource = TextureImporterAlphaSource.FromInput;
                importer.alphaIsTransparency = false;
            }
        }

        private static bool IsHalfSize(string name)
        {
            foreach (string key in HalfSize)
                if (name == key + "_BaseColor" || name == key + "_Normal" || name == key + "_Mask" || name == key + "_Emission")
                    return true;
            return false;
        }
    }
}
