#if UNITY_EDITOR
using System.Collections;
using System.Collections.Generic;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;
using UnityEngine.TestTools;

namespace RocketGame.Tests
{
    public sealed class StageLoaderTests
    {
        private static readonly int[] FlightCases = {
            0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15,
            16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27
        };

        [UnityTest]
        public IEnumerator GeneratedRoutesReachTheirTargets([ValueSource(nameof(FlightCases))] int testCase)
        {
            int stageIndex = testCase % 4;
            int mode = testCase / 4;
            bool challenge = mode is 1 or 5 or 6;
            bool risk = mode is 4 or 6;
            int level = mode switch { 2 or 5 or 6 => 20, 3 => 80, _ => 1 };
            var catalog = AssetDatabase.LoadAssetAtPath<StageCatalog>("Assets/Game/GeneratedCore/StageCatalog.asset");
            var loader = new StageLoader();
            yield return loader.Load(catalog.Stages[stageIndex]);
            Assert.That(loader.Error, Is.Null);
            StageWorld world = loader.World;
            StageDefinition stage = loader.Definition;
            Vector3[] route = risk ? JoinRiskRoute(world.GoldRoute, world.RiskRoute) : world.GoldRoute;
            var craft = new GameObject("Course route verification");
            craft.layer = 2;
            var sphere = craft.AddComponent<SphereCollider>();
            sphere.radius = .72f;
            var pilot = craft.AddComponent<RocketController>();
            var body = craft.GetComponent<Rigidbody>();
            Collider hit = null;
            Vector3 stopped = default;
            float coreMiss = float.PositiveInfinity;
            Vector3 nearestCore = default;
            pilot.Impacted += (collider, point) => { hit = collider; stopped = point; };
            var campaign = new CampaignData { Challenge = challenge, Fuel = level, Missile = level };
            world.ResetCourse();
            pilot.Launch(stage, campaign, 1, world);
            float oldScale = Time.timeScale;
            Time.timeScale = 10;
            try
            {
                for (int tick = 0; pilot.Flying && tick < 5000; tick++)
                {
                    var p = body.position;
                    var velocity = pilot.Velocity;
                    float coreDistance = Vector3.Distance(p, world.CashCore.position);
                    if (coreDistance < coreMiss) { coreMiss = coreDistance; nearestCore = p; }
                    bool glide = pilot.FuelFraction <= 0;
                    float speed = Mathf.Max(20, velocity.z);
                    float lead = speed * (glide ? .85f : .40f);
                    var guide = ReadRoute(route, p.z + lead);
                    var near = ReadRoute(route, p.z);
                    float verticalGain = Mathf.Clamp(speed / Mathf.Max(80, stage.Distance - p.z), .45f, 3f);
                    float desiredY = (guide.y - near.y) / (lead / speed) + (near.y - p.y) * verticalGain;
                    float desiredX = (guide.x - near.x) / (lead / speed) + (near.x - p.x) * .62f;
                    float pitch = Mathf.Atan2(desiredY, speed) * Mathf.Rad2Deg;
                    float yaw = Mathf.Atan2(desiredX, speed) * Mathf.Rad2Deg;
                    if (glide) pitch += 11f + 1.4f + .19f * (desiredY - velocity.y);
                    else pitch += -1.2f + .12f * (desiredY - velocity.y);
                    pilot.Steering = Vector2.ClampMagnitude(
                        new Vector2(yaw / 49f, pitch / (glide ? 14.1f : 30f)), 1);
                    yield return new WaitForFixedUpdate();
                }
            }
            finally
            {
                Time.timeScale = oldScale;
                Object.Destroy(craft);
            }

            bool won = world.IsTarget(hit);
            bool core = world.CoreCollected;
            Vector3 corePosition = world.CashCore.position;
            string contact = hit == null ? "none" : hit.transform.parent.name + "/" + hit.name;
            yield return loader.Unload();
            string context = $"Stage {stageIndex + 1}, Level {level}, Challenge {challenge}, risk route {risk}";
            Assert.That(won, Is.True, $"{context}: {contact} at {stopped}.");
            if (risk) Assert.That(core, Is.True, $"{context}: missed core at {corePosition}. Closest position {nearestCore} ({coreMiss:F1} m).");
        }

        private static Vector3[] JoinRiskRoute(Vector3[] gold, Vector3[] risk)
        {
            var joined = new List<Vector3>();
            foreach (Vector3 point in gold)
                if (point.z < risk[0].z) joined.Add(point);
            joined.AddRange(risk);
            foreach (Vector3 point in gold)
                if (point.z > risk[^1].z) joined.Add(point);
            return joined.ToArray();
        }

        private static Vector3 ReadRoute(Vector3[] route, float z)
        {
            for (int step = 1; step < route.Length; step++)
            {
                if (route[step].z < z) continue;
                float t = Mathf.InverseLerp(route[step - 1].z, route[step].z, z);
                return Vector3.Lerp(route[step - 1], route[step], t);
            }
            return route[^1];
        }

        [UnityTest]
        public IEnumerator AllFourMapsLoadAndReleaseTheirPreviousScene()
        {
            var catalog = AssetDatabase.LoadAssetAtPath<StageCatalog>("Assets/Game/GeneratedCore/StageCatalog.asset");
            Assert.That(catalog, Is.Not.Null, "Run Rocket Game / Initialize Project first.");
            var loader = new StageLoader();
            int[] route = { 0, 1, 2, 3, 0 };
            var errors = new string[route.Length];
            var ids = new int[route.Length];
            var released = new bool[route.Length];
            var validTarget = new bool[route.Length];
            StageWorld previous = null;
            for (int step = 0; step < route.Length; step++)
            {
                yield return loader.Load(catalog.Stages[route[step]]);
                errors[step] = loader.Error;
                ids[step] = loader.Definition != null ? loader.Definition.Id : -1;
                released[step] = previous == null;
                validTarget[step] = loader.World != null && loader.World.Target != null
                    && loader.World.Target.position == loader.Definition.TargetPosition;
                previous = loader.World;
            }
            yield return loader.Unload();
            for (int step = 0; step < route.Length; step++)
            {
                Assert.That(errors[step], Is.Null, "Load failed at step " + step);
                Assert.That(ids[step], Is.EqualTo(route[step]));
                Assert.That(released[step], Is.True, "Old stage remained loaded at step " + step);
                Assert.That(validTarget[step], Is.True, "Primary target is missing or misplaced at step " + step);
            }
            Assert.That(previous == null, Is.True, "Closing the loader should release its last loaded scene.");
        }
    }
}
#endif
