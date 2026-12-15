using System.Collections.Generic;
using System.Linq;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;

namespace RocketGame.Tests
{
    /// <summary>Guards the texture/material upgrade: generated meshes need UVs + tangents, every stage/rocket must
    /// reference textured PBR materials, and the packed surface textures must keep their import contract.</summary>
    public sealed class TextureUpgradeTests
    {
        private const string Stage1 = "Stage01_DesertOutpost";
        private const string Stage2 = "Stage02_ArcticHarbor";
        private const string Stage3 = "Stage03_VolcanicCanyon";
        private const string Stage4 = "Stage04_MegapolisAtoll";

        private static string StagePrefab(string stageId) => $"Assets/Game/Levels/{stageId}/Prefabs/Generated_Environment.prefab";

        private static List<Material> Materials(GameObject root) =>
            root.GetComponentsInChildren<Renderer>(true)
                .Select(renderer => renderer.sharedMaterial)
                .Where(material => material != null)
                .Distinct()
                .ToList();

        private static Material FindMaterial(GameObject root, string name) =>
            Materials(root).FirstOrDefault(material => material.name == name);

        [TestCase(Stage1)]
        [TestCase(Stage2)]
        [TestCase(Stage3)]
        [TestCase(Stage4)]
        public void GeneratedStageMeshesHaveUv0AndTangents(string stageId)
        {
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(StagePrefab(stageId));
            Assert.That(prefab, Is.Not.Null, "Run Rocket Game / Initialize Project first.");
            int meshCount = 0;
            foreach (MeshFilter filter in prefab.GetComponentsInChildren<MeshFilter>(true))
            {
                Mesh mesh = filter.sharedMesh;
                if (mesh == null) continue;
                meshCount++;
                Assert.That(mesh.uv, Is.Not.Null.And.Length.EqualTo(mesh.vertexCount), $"{filter.name}: missing UV0");
                Assert.That(mesh.tangents, Is.Not.Null.And.Length.EqualTo(mesh.vertexCount), $"{filter.name}: missing tangents");
                Assert.That(mesh.normals, Is.Not.Null.And.Length.EqualTo(mesh.vertexCount), $"{filter.name}: missing normals");
                Vector2[] uvs = mesh.uv;
                float minU = uvs.Min(uv => uv.x), maxU = uvs.Max(uv => uv.x);
                float minV = uvs.Min(uv => uv.y), maxV = uvs.Max(uv => uv.y);
                Assert.That(maxU - minU + maxV - minV, Is.GreaterThan(0.001f), $"{filter.name}: degenerate UVs");
            }
            Assert.That(meshCount, Is.GreaterThan(30), "Expected generated environment meshes to be UV-mapped.");
        }

        [TestCase(Stage1, "Sandstone", "Stage water")]
        [TestCase(Stage2, "Ice", "Stage water")]
        [TestCase(Stage3, "Basalt", "Stage water")]
        [TestCase(Stage4, "CityFacade", "Stage water")]
        public void GeneratedStageUsesTexturedSurfaceFamilies(string stageId, string signatureSurface, string waterName)
        {
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(StagePrefab(stageId));
            Assert.That(prefab, Is.Not.Null);
            List<Material> materials = Materials(prefab);
            Assert.That(materials.Count, Is.LessThanOrEqualTo(40), $"{stageId}: material count grew instead of consolidating");

            foreach (Material material in materials)
            {
                Assert.That(material.shader, Is.Not.Null, material.name);
                Assert.That(material.shader.name, Is.Not.EqualTo("Hidden/InternalErrorShader"), material.name);
            }

            Material signature = FindMaterial(prefab, signatureSurface);
            Assert.That(signature, Is.Not.Null, $"{signatureSurface} material missing from {stageId}");
            Assert.That(signature.GetTexture("_BaseMap"), Is.Not.Null, signatureSurface + " BaseColor missing");
            Assert.That(signature.GetTexture("_BumpMap"), Is.Not.Null, signatureSurface + " Normal missing");
            Assert.That(signature.GetTexture("_MetallicGlossMap"), Is.Not.Null, signatureSurface + " Mask missing");
            Assert.That(signature.IsKeywordEnabled("_NORMALMAP"), Is.True);
            Assert.That(signature.IsKeywordEnabled("_METALLICSPECGLOSSMAP"), Is.True);

            int textured = materials.Count(material =>
                material.HasProperty("_BaseMap") && material.GetTexture("_BaseMap") != null &&
                material.HasProperty("_BumpMap") && material.GetTexture("_BumpMap") != null);
            Assert.That(textured, Is.GreaterThanOrEqualTo(6), $"{stageId}: too few textured PBR materials");

            Material water = FindMaterial(prefab, waterName);
            Assert.That(water, Is.Not.Null, "Stage water material missing");
            Assert.That(water.GetTexture("_NormalMap"), Is.Not.Null, "Water normal missing");
            if (stageId == Stage3)
            {
                Assert.That(water.GetFloat("_Lava"), Is.EqualTo(1f).Within(0.01f), "Lava mode not enabled");
                Assert.That(water.GetTexture("_EmissionMap"), Is.Not.Null, "Lava emission map missing");
            }
            else
            {
                Assert.That(water.GetFloat("_Lava"), Is.LessThan(0.5f), "Water stage accidentally in lava mode");
            }
        }

        [TestCase(Stage1)]
        [TestCase(Stage2)]
        [TestCase(Stage3)]
        [TestCase(Stage4)]
        public void StageSkyMaterialsUseCloudAtmosphere(string stageId)
        {
            var stage = AssetDatabase.LoadAssetAtPath<StageDefinition>($"Assets/Game/Levels/{stageId}/{stageId}_Config.asset");
            Assert.That(stage, Is.Not.Null);
            Assert.That(stage.Skybox, Is.Not.Null);
            Assert.That(stage.Skybox.shader.name, Is.EqualTo("Rocket Game/Stage Gradient"));
            Assert.That(stage.Skybox.GetTexture("_CloudTex"), Is.Not.Null, "Cloud noise texture missing from sky");
            Color horizon = stage.Skybox.GetColor("_Horizon");
            Color zenith = stage.Skybox.GetColor("_Zenith");
            Assert.That(Vector4.Distance(horizon, zenith), Is.GreaterThan(0.1f));
        }

        [TestCase("DuneRunner", "Ivory fuselage")]
        [TestCase("FrostPike", "Frost Pike hull")]
        [TestCase("CinderHauler", "Cinder Hauler hull")]
        [TestCase("SkylineDart", "Skyline Dart hull")]
        public void RocketPrefabsUseTexturedHullAndHardwareMaterials(string rocket, string hullName)
        {
            for (int level = 1; level <= 4; level++)
            {
                string path = $"Assets/Game/GeneratedCore/Vehicles/Prefabs/{rocket}_{level}.prefab";
                var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(path);
                Assert.That(prefab, Is.Not.Null, path);

                Transform hull = prefab.transform.Find(hullName);
                Assert.That(hull, Is.Not.Null, path + " hull missing");
                Material hullMaterial = hull.GetComponent<Renderer>().sharedMaterial;
                Assert.That(hullMaterial, Is.Not.Null);
                Assert.That(hullMaterial.GetTexture("_BaseMap"), Is.Not.Null, path + " hull BaseColor missing");
                Assert.That(hullMaterial.GetTexture("_BumpMap"), Is.Not.Null, path + " hull normal missing");
                Assert.That(hullMaterial.GetTexture("_MetallicGlossMap"), Is.Not.Null, path + " hull mask missing");

                foreach (Material material in Materials(prefab))
                {
                    Assert.That(material.shader, Is.Not.Null, path + " null shader on " + material.name);
                    Assert.That(material.shader.name, Is.Not.EqualTo("Hidden/InternalErrorShader"), path + " broken shader on " + material.name);
                }
                Assert.That(Materials(prefab).Count, Is.LessThanOrEqualTo(8), path + " material count");
                foreach (MeshFilter filter in prefab.GetComponentsInChildren<MeshFilter>(true))
                {
                    if (filter.sharedMesh == null) continue;
                    Assert.That(filter.sharedMesh.uv, Is.Not.Null.And.Length.EqualTo(filter.sharedMesh.vertexCount), filter.name + " UV0 missing");
                    Assert.That(filter.sharedMesh.tangents, Is.Not.Null.And.Length.EqualTo(filter.sharedMesh.vertexCount), filter.name + " tangents missing");
                }
            }
        }

        [TestCase("Launcher_1", "Painted")]
        [TestCase("Launcher_Arctic", "Painted")]
        [TestCase("DuneRunner_Launcher_4", "Painted")]
        public void LauncherPrefabsUseTexturedSurfaces(string prefabName, string expectedMaterial)
        {
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>($"Assets/Game/GeneratedCore/Vehicles/Prefabs/{prefabName}.prefab");
            Assert.That(prefab, Is.Not.Null, prefabName);
            Material material = Materials(prefab).FirstOrDefault(m => m.name.StartsWith(expectedMaterial));
            Assert.That(material, Is.Not.Null, prefabName + " has no " + expectedMaterial + " material");
            Assert.That(material.GetTexture("_BaseMap"), Is.Not.Null);
            Assert.That(material.GetTexture("_BumpMap"), Is.Not.Null);
        }

        [Test]
        public void PackedSurfaceTexturesHaveUrpImportSettings()
        {
            var baseColor = (TextureImporter)AssetImporter.GetAtPath("Assets/Game/Resources/Surfaces/Rock029_BaseColor.jpg");
            Assert.That(baseColor, Is.Not.Null);
            Assert.That(baseColor.sRGBTexture, Is.True);
            Assert.That(baseColor.mipmapEnabled, Is.True);
            Assert.That(baseColor.wrapMode, Is.EqualTo(TextureWrapMode.Repeat));
            Assert.That(baseColor.alphaSource, Is.EqualTo(TextureImporterAlphaSource.None));
            Assert.That(baseColor.GetDefaultPlatformTextureSettings().maxTextureSize, Is.EqualTo(1024));
            Assert.That(baseColor.textureCompression, Is.Not.EqualTo(TextureImporterCompression.Uncompressed));

            var normal = (TextureImporter)AssetImporter.GetAtPath("Assets/Game/Resources/Surfaces/Rock029_Normal.jpg");
            Assert.That(normal.textureType, Is.EqualTo(TextureImporterType.NormalMap));
            Assert.That(normal.sRGBTexture, Is.False);
            Assert.That(normal.mipmapEnabled, Is.True);

            var mask = (TextureImporter)AssetImporter.GetAtPath("Assets/Game/Resources/Surfaces/Rock029_Mask.png");
            Assert.That(mask.textureType, Is.EqualTo(TextureImporterType.Default));
            Assert.That(mask.sRGBTexture, Is.False);
            Assert.That(mask.alphaSource, Is.EqualTo(TextureImporterAlphaSource.FromInput));
            Assert.That(mask.alphaIsTransparency, Is.False);
            Assert.That(mask.mipmapEnabled, Is.True);

            var emission = (TextureImporter)AssetImporter.GetAtPath("Assets/Game/Resources/Surfaces/Lava001_Emission.jpg");
            Assert.That(emission.sRGBTexture, Is.True);
            Assert.That(emission.mipmapEnabled, Is.True);

            var halfSize = (TextureImporter)AssetImporter.GetAtPath("Assets/Game/Resources/Surfaces/Metal046B_BaseColor.jpg");
            Assert.That(halfSize.GetDefaultPlatformTextureSettings().maxTextureSize, Is.EqualTo(512));

            var waterNormal = (TextureImporter)AssetImporter.GetAtPath("Assets/Game/Resources/Surfaces/WaterNormal.png");
            Assert.That(waterNormal.textureType, Is.EqualTo(TextureImporterType.Default));
            Assert.That(waterNormal.sRGBTexture, Is.False);
            Assert.That(waterNormal.mipmapEnabled, Is.True);

            var vfx = (TextureImporter)AssetImporter.GetAtPath("Assets/Game/Resources/Surfaces/VfxSoftPuff.png");
            Assert.That(vfx.alphaSource, Is.EqualTo(TextureImporterAlphaSource.FromInput));
            Assert.That(vfx.maxTextureSize, Is.EqualTo(256));
            Assert.That(vfx.wrapMode, Is.EqualTo(TextureWrapMode.Clamp));
        }

        [Test]
        public void SurfaceLibraryReferencesAllPackedMaps()
        {
            foreach (SurfaceId id in System.Enum.GetValues(typeof(SurfaceId)))
            {
                if (id == SurfaceId.None) continue;
                SurfaceDefinition definition = SurfaceLibrary.Definition(id);
                Assert.That(definition.Name, Is.Not.Null.And.Not.Empty, id + " has no definition");
                if (string.IsNullOrEmpty(definition.Texture)) continue;
                Assert.That(Resources.Load<Texture2D>($"Surfaces/{definition.Texture}_BaseColor"), Is.Not.Null, id + " BaseColor missing");
                Assert.That(Resources.Load<Texture2D>($"Surfaces/{definition.Texture}_Normal"), Is.Not.Null, id + " Normal missing");
                Assert.That(Resources.Load<Texture2D>($"Surfaces/{definition.Texture}_Mask"), Is.Not.Null, id + " Mask missing");
            }
        }
    }
}
