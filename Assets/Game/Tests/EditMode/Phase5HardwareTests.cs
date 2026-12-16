using System.Collections.Generic;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;

namespace RocketGame.Tests
{
    /// <summary>Phase 5 release-hardening contracts: Megapolis city-kit materials keep GPU instancing enabled
    /// (draw-call budget) and the presenter retunes CityTower/CityQuay overlay instances to authored lower LODs
    /// earlier (visible triangle budget) without editing prefab assets, gameplay, colliders or the legacy world.</summary>
    public sealed class Phase5HardwareTests
    {
        private static readonly string[] InstancedMaterials =
        {
            "Megapolis_Concrete", "Megapolis_DeckSteel", "Megapolis_Emit_Warm", "Megapolis_Glass",
            "Megapolis_Facade", "Megapolis_Emit_Cool"
        };

        [Test]
        public void MegapolisBackdropMaterialsHaveGpuInstancingEnabled()
        {
            foreach (string name in InstancedMaterials)
            {
                string path = "Assets/Game/Content/Hardware/Megapolis/Materials/" + name + ".mat";
                Material material = AssetDatabase.LoadAssetAtPath<Material>(path);
                Assert.That(material, Is.Not.Null, "Missing Megapolis backdrop material " + path);
                Assert.That(material.enableInstancing, Is.True, name + " must keep GPU instancing enabled for repeated city-kit instances");
                Assert.That(material.shader.name, Is.EqualTo("Universal Render Pipeline/Lit"), name + " must stay URP/Lit");
            }
        }

        [Test]
        public void PresenterRetunesCityBackdropLodThresholdsOnOverlayInstances()
        {
            var worldGo = new GameObject("Phase5 presenter lod probe world");
            var overlayGo = new GameObject("Phase5 presenter lod probe overlay");
            var towerGo = new GameObject("CityTower_0");
            var quayGo = new GameObject("CityQuay_0");
            var otherGo = new GameObject("CargoDock");
            try
            {
                var world = worldGo.AddComponent<StageWorld>();
                world.Details = new GameObject("Details").transform;
                world.Details.SetParent(worldGo.transform, false);
                overlayGo.transform.SetParent(worldGo.transform, false);
                var presenter = overlayGo.AddComponent<StageHardwarePresenter>();

                LODGroup tower = MakeLodGroup(towerGo, overlayGo.transform, .14f, .045f, 0f);
                LODGroup quay = MakeLodGroup(quayGo, overlayGo.transform, .14f, .045f, 0f);
                LODGroup other = MakeLodGroup(otherGo, overlayGo.transform, .14f, .045f, 0f);

                // EditMode has no active SRP render loop, so seed the runtime default (true under URP) before Apply.
                UnityEngine.Rendering.GraphicsSettings.useScriptableRenderPipelineBatching = true;
                presenter.Apply();

                LOD[] towerLods = tower.GetLODs();
                Assert.That(towerLods.Length, Is.EqualTo(3));
                Assert.That(towerLods[0].screenRelativeTransitionHeight, Is.EqualTo(.95f).Within(0.0001f));
                Assert.That(towerLods[1].screenRelativeTransitionHeight, Is.EqualTo(.45f).Within(0.0001f));
                Assert.That(towerLods[2].screenRelativeTransitionHeight, Is.EqualTo(0f).Within(0.0001f));
                LOD[] quayLods = quay.GetLODs();
                Assert.That(quayLods[0].screenRelativeTransitionHeight, Is.EqualTo(.95f).Within(0.0001f));
                Assert.That(quayLods[1].screenRelativeTransitionHeight, Is.EqualTo(.45f).Within(0.0001f));
                foreach (LOD lod in towerLods)
                    foreach (Renderer r in lod.renderers) Assert.That(r.shadowCastingMode, Is.EqualTo(UnityEngine.Rendering.ShadowCastingMode.Off), "city-kit backdrop instances never cast shadows");
                foreach (LOD lod in quayLods)
                    foreach (Renderer r in lod.renderers) Assert.That(r.shadowCastingMode, Is.EqualTo(UnityEngine.Rendering.ShadowCastingMode.Off), "city-kit quay backdrop instances never cast shadows");
                Assert.That(UnityEngine.Rendering.GraphicsSettings.useScriptableRenderPipelineBatching, Is.False, "SRP Batcher must be paused while city backdrop overlay is active so GPU instancing can batch it");
                // Other authored landmarks keep their prefab-authored LOD thresholds.
                LOD[] otherLods = other.GetLODs();
                Assert.That(otherLods[0].screenRelativeTransitionHeight, Is.EqualTo(.14f).Within(0.0001f));
                Assert.That(otherLods[1].screenRelativeTransitionHeight, Is.EqualTo(.045f).Within(0.0001f));
                presenter.ReleaseRuntimeOverrides();
                Assert.That(UnityEngine.Rendering.GraphicsSettings.useScriptableRenderPipelineBatching, Is.True, "SRP Batcher restored when the stage override is released");
            }
            finally
            {
                Object.DestroyImmediate(overlayGo);
                Object.DestroyImmediate(worldGo);
                Object.DestroyImmediate(towerGo);
                Object.DestroyImmediate(quayGo);
                Object.DestroyImmediate(otherGo);
            }
            UnityEngine.Rendering.GraphicsSettings.useScriptableRenderPipelineBatching = true;
        }

        [Test]
        public void DevelopmentProbeSourceIsFullyGuardedByDevelopmentBuild()
        {
            string path = PathOf("Assets/Game/Core/Phase0FrameProbe.cs");
            string[] raw = System.IO.File.ReadAllLines(path);
            var lines = new List<string>();
            foreach (string line in raw)
                if (!string.IsNullOrWhiteSpace(line)) lines.Add(line.Trim());
            Assert.That(lines[0], Is.EqualTo("#if DEVELOPMENT_BUILD"), "probe must start inside DEVELOPMENT_BUILD");
            Assert.That(lines[lines.Count - 1], Is.EqualTo("#endif"), "probe must end with #endif");
            Assert.That(string.Join("\n", lines), Does.Not.Contain("#else"), "probe must have no non-development branch");
        }

        private static string PathOf(string relative) =>
            System.IO.Path.GetFullPath(System.IO.Path.Combine(Application.dataPath, "..", relative));

        private static LODGroup MakeLodGroup(GameObject go, Transform parent, params float[] thresholds)
        {
            go.transform.SetParent(parent, false);
            var group = go.AddComponent<LODGroup>();
            Mesh mesh = Resources.GetBuiltinResource<Mesh>("Cube.fbx");
            var lods = new LOD[thresholds.Length];
            for (int i = 0; i < thresholds.Length; i++)
            {
                var child = new GameObject("LOD" + i);
                child.transform.SetParent(go.transform, false);
                child.AddComponent<MeshFilter>().sharedMesh = mesh;
                child.AddComponent<MeshRenderer>();
                lods[i] = new LOD(thresholds[i], new Renderer[] { child.GetComponent<Renderer>() });
            }
            group.SetLODs(lods);
            group.RecalculateBounds();
            return group;
        }
    }
}
