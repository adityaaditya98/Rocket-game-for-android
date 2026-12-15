using NUnit.Framework;
using UnityEditor;
using UnityEngine;

namespace RocketGame.Tests
{
    public sealed class StagePresentationTests
    {
        [TestCase("Stage01_DesertOutpost")]
        [TestCase("Stage02_ArcticHarbor")]
        [TestCase("Stage03_VolcanicCanyon")]
        [TestCase("Stage04_MegapolisAtoll")]
        public void GeneratedStageHasAVisibleSkyAndLight(string stageId)
        {
            string path = "Assets/Game/Levels/" + stageId + "/" + stageId + "_Config.asset";
            var stage = AssetDatabase.LoadAssetAtPath<StageDefinition>(path);
            Assert.That(stage, Is.Not.Null, "Initialize the project before running these tests.");
            Assert.That(stage.Sky.a, Is.GreaterThan(0), "The sky palette was never saved.");
            Assert.That(stage.LightColor.r + stage.LightColor.g + stage.LightColor.b, Is.GreaterThan(0), "The stage sun is black.");
            Assert.That(stage.Water.a, Is.GreaterThan(0), "The water palette was never saved.");
            Assert.That(stage.Terrain.a, Is.GreaterThan(0), "The terrain palette was never saved.");
            Assert.That(stage.Skybox, Is.Not.Null, "The stage sky gradient was not baked.");
            Assert.That(stage.HazeEnd, Is.GreaterThan(stage.HazeStart));
            var catalog = AssetDatabase.LoadAssetAtPath<StageCatalog>("Assets/Game/GeneratedCore/StageCatalog.asset");
            Assert.That(catalog, Is.Not.Null);
            StageCatalog.Entry entry = System.Array.Find(catalog.Stages, item => item.Id == stageId);
            Assert.That(entry.Thumbnail, Is.Not.Null, "The map preview sprite was not imported.");
        }

        [TestCase("DuneRunner", "Ivory fuselage", -2.42f)]
        [TestCase("FrostPike", "Frost Pike hull", -2.40f)]
        [TestCase("CinderHauler", "Cinder Hauler hull", -2.45f)]
        [TestCase("SkylineDart", "Skyline Dart hull", -2.79f)]
        public void SignaturePreviewHasItsHullAndRearNozzleAtEveryTier(string rocket, string hull, float tail)
        {
            for (int level = 1; level <= 4; level++)
            {
                string path = $"Assets/Game/GeneratedCore/Vehicles/Prefabs/{rocket}_{level}.prefab";
                var preview = AssetDatabase.LoadAssetAtPath<GameObject>(path);
                Assert.That(preview, Is.Not.Null, path);
                Assert.That(preview.transform.Find(hull), Is.Not.Null);
                Transform nozzle = preview.transform.Find("Nozzle anchor");
                Assert.That(nozzle, Is.Not.Null);
                Assert.That(nozzle.localPosition.z, Is.EqualTo(tail).Within(.001f));
                Assert.That(Vector3.Dot(nozzle.forward, Vector3.back), Is.GreaterThan(.999f));
                Assert.That(preview.GetComponentsInChildren<Collider>(), Is.Empty);
            }
        }
    }
}