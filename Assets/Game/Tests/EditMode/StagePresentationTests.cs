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

        [TestCase("Stage01_DesertOutpost", 14, 0)]
        [TestCase("Stage02_ArcticHarbor", 13, 1)]
        [TestCase("Stage03_VolcanicCanyon", 14, 3)]
        [TestCase("Stage04_MegapolisAtoll", 11, 2)]
        public void GeneratedCourseHasACompleteRouteAndResetHazards(string stageId, int budget, int movers)
        {
            string path = $"Assets/Game/Levels/{stageId}/Prefabs/Generated_Environment.prefab";
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(path);
            Assert.That(prefab, Is.Not.Null);
            StageWorld world = prefab.GetComponent<StageWorld>();
            Assert.That(world.Hazards, Has.Length.EqualTo(movers));
            Assert.That(world.GoldRoute.Length, Is.GreaterThan(8));
            Assert.That(world.GoldRoute[^1], Is.EqualTo(world.Target.localPosition));
            Assert.That(world.CashCore.GetComponentsInChildren<Collider>(), Is.Empty);
            Transform course = world.transform.Find("Hard Cut V3 course");
            int counted = 0;
            foreach (Transform landmark in course)
            {
                if (landmark.GetComponentInChildren<Collider>(true) == null) continue;
                if (stageId == "Stage04_MegapolisAtoll" && (landmark.name.StartsWith("Skyline cluster") ||
                    landmark.GetComponent<CourseHazard>() != null)) continue;
                if (stageId == "Stage02_ArcticHarbor" && landmark.GetComponent<CourseHazard>() != null) continue;
                counted++;
            }
            Assert.That(counted, Is.EqualTo(budget));
            foreach (CourseHazard hazard in world.Hazards)
            {
                Assert.That(hazard.Warning.activeSelf, Is.False);
                Assert.That(hazard.Body.gameObject.activeSelf, Is.False);
                Assert.That(hazard.Body.GetComponentsInChildren<Collider>(true), Is.Not.Empty);
            }
        }

        [Test]
        public void RouteGuidesCanBeHiddenWithoutRemovingTheCourse()
        {
            var root = new GameObject("Guide toggle test");
            try
            {
                StageWorld world = root.AddComponent<StageWorld>();
                var course = new GameObject("Hard Cut V3 course").transform;
                course.SetParent(root.transform);
                var gold = new GameObject("Gold dotted route").transform;
                gold.SetParent(course);
                var orange = new GameObject("Orange risk route").transform;
                orange.SetParent(course);
                world.SetGuidesVisible(false);
                Assert.That(gold.gameObject.activeSelf, Is.False);
                Assert.That(orange.gameObject.activeSelf, Is.False);
                world.SetGuidesVisible(true);
                Assert.That(gold.gameObject.activeSelf, Is.True);
                Assert.That(orange.gameObject.activeSelf, Is.True);
            }
            finally { Object.DestroyImmediate(root); }
        }

        [Test]
        public void HazardTelegraphsForASecondAndResetsOnRetry()
        {
            var root = new GameObject("Test hazard");
            try
            {
                CourseHazard hazard = root.AddComponent<CourseHazard>();
                hazard.Warning = new GameObject("Cue");
                hazard.Warning.transform.SetParent(root.transform);
                hazard.Body = GameObject.CreatePrimitive(PrimitiveType.Cube).transform;
                hazard.Body.SetParent(root.transform);
                hazard.From = Vector3.left * 18;
                hazard.To = Vector3.right * 18;
                hazard.ResetRun();
                hazard.Step(1.15f, 0);
                Assert.That(hazard.Body.gameObject.activeSelf, Is.False, "A late arrival missed the warning.");
                hazard.ResetRun();
                hazard.Step(0, 0);
                hazard.Step(.99f, 0);
                Assert.That(hazard.Warning.activeSelf, Is.True);
                Assert.That(hazard.Body.gameObject.activeSelf, Is.False);
                hazard.Step(1.01f, 0);
                Assert.That(hazard.Warning.activeSelf, Is.False);
                Assert.That(hazard.Body.gameObject.activeSelf, Is.True);
                hazard.ResetRun();
                Assert.That(hazard.Body.gameObject.activeSelf, Is.False);
                Assert.That(hazard.Body.localPosition, Is.EqualTo(hazard.From));
            }
            finally { Object.DestroyImmediate(root); }
        }

        [Test]
        public void FastCourseSweepCanCollectTheCoreAndRetryRestoresIt()
        {
            var root = new GameObject("Test course");
            try
            {
                StageWorld world = root.AddComponent<StageWorld>();
                world.CashCore = new GameObject("Core").transform;
                world.CashCore.SetParent(root.transform);
                world.CollectCore(Vector3.back * 25, Vector3.forward * 25);
                Assert.That(world.CoreCollected, Is.True);
                Assert.That(world.CashCore.gameObject.activeSelf, Is.False);
                world.ResetCourse();
                Assert.That(world.CoreCollected, Is.False);
                Assert.That(world.CashCore.gameObject.activeSelf, Is.True);
            }
            finally { Object.DestroyImmediate(root); }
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