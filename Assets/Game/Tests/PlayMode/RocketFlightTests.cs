using System.Collections;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.TestTools;

namespace RocketGame.Tests
{
    public class RocketFlightTests
    {
        [TestCase(0, "Ivory fuselage", "Teal skimmer canopy")]
        [TestCase(1, "Frost Pike hull", "Pitot probe")]
        [TestCase(2, "Cinder Hauler hull", "Copper heat shield nose")]
        [TestCase(3, "Skyline Dart hull", "Ionic nozzle ring")]
        public void CosmeticPaintPreservesTheStageRocketAndTierHardware(int stage, string hull, string signature)
        {
            var models = new GameObject("Rocket paint check");
            var art = new ArcadeArt(Shader.Find("Universal Render Pipeline/Lit"));
            try
            {
                for (int tier = 0; tier < 4; tier++)
                {
                    Transform standard = art.Group("Standard", models.transform).transform;
                    Transform cosmetic = art.Group("Cosmetic", models.transform).transform;
                    Transform firstNozzle = art.Rocket(standard, tier, false, stage);
                    Transform paintedNozzle = art.Rocket(cosmetic, tier, true, stage);
                    Assert.That(cosmetic.Find(signature), Is.Not.Null);
                    Assert.That(paintedNozzle.localPosition, Is.EqualTo(firstNozzle.localPosition));
                    Assert.That(cosmetic.Find(hull).GetComponent<Renderer>().sharedMaterial.color,
                        Is.Not.EqualTo(standard.Find(hull).GetComponent<Renderer>().sharedMaterial.color));
                    Assert.That(cosmetic.Find("Twin booster") != null, Is.EqualTo(tier == 1));
                    Assert.That(cosmetic.Find("Reinforced collar") != null, Is.EqualTo(tier == 3));
                }
            }
            finally
            {
                Object.Destroy(models);
                art.Dispose();
            }
        }

        [UnityTest]
        public IEnumerator FuelDepletesAndStopsPoweredFlight()
        {
            var rocket = new GameObject("Flight test");
            var stage = ScriptableObject.CreateInstance<StageDefinition>();
            try
            {
                stage.FuelSeconds = 0.02f;
                stage.LaunchPosition = Vector3.up * 200;
                var flight = rocket.AddComponent<RocketController>();
                bool depleted = false;
                flight.FuelDepleted += () => depleted = true;
                flight.Launch(stage, new CampaignData(), 1);
                yield return new WaitForFixedUpdate();
                yield return new WaitForFixedUpdate();
                Assert.That(depleted, Is.True);
                Assert.That(flight.FuelFraction, Is.Zero);
                Assert.That(flight.Velocity.z, Is.GreaterThan(0));
            }
            finally
            {
                Object.Destroy(rocket);
                Object.Destroy(stage);
            }
        }

        [UnityTest]
        public IEnumerator SweptCollisionReportsAThinObstacleOnce()
        {
            var rocket = new GameObject("Collision test");
            var obstacle = GameObject.CreatePrimitive(PrimitiveType.Cube);
            var stage = ScriptableObject.CreateInstance<StageDefinition>();
            try
            {
                stage.LaunchPitch = 0;
                stage.LaunchPosition = Vector3.up * 90;
                stage.StartingSpeed = 120;
                stage.MaxSpeed = 145;
                obstacle.transform.position = stage.LaunchPosition + Vector3.forward * 3;
                obstacle.transform.localScale = new Vector3(8, 8, 0.06f);
                Physics.SyncTransforms();
                var flight = rocket.AddComponent<RocketController>();
                int hits = 0;
                flight.Impacted += (collider, point) =>
                {
                    Assert.That(collider, Is.EqualTo(obstacle.GetComponent<Collider>()));
                    hits++;
                };
                flight.Launch(stage, new CampaignData(), 1);
                for (int i = 0; i < 6; i++) yield return new WaitForFixedUpdate();
                Assert.That(hits, Is.EqualTo(1));
            }
            finally
            {
                Object.Destroy(rocket);
                Object.Destroy(obstacle);
                Object.Destroy(stage);
            }
        }

        [UnityTest]
        public IEnumerator LevelOneChallengeReachesTheMegapolisTarget()
        {
            var craft = new GameObject("Level 1 range check");
            var target = GameObject.CreatePrimitive(PrimitiveType.Cube);
            var stage = ScriptableObject.CreateInstance<StageDefinition>();
            float previousScale = Time.timeScale;
            try
            {
                stage.Id = 3;
                stage.Distance = 7000;
                stage.TargetHeight = 24;
                stage.StartingSpeed = 81;
                stage.MaxSpeed = 211;
                stage.FuelSeconds = 18;
                stage.Thrust = 98;
                stage.Gravity = 15;
                target.transform.position = stage.TargetPosition;
                target.transform.localScale = new Vector3(70, 42, 51);
                Physics.SyncTransforms();
                var controller = craft.AddComponent<RocketController>();
                Collider impact = null;
                controller.Impacted += (hit, _) => impact = hit;
                controller.Launch(stage, new CampaignData { Challenge = true }, 1);
                Time.timeScale = 12;
                for (int step = 0; controller.Flying && step < 5000; step++)
                {
                    float distance = stage.Distance - craft.transform.position.z;
                    float altitude = Mathf.Lerp(24, 85, Mathf.Clamp01(distance / 1200));
                    float correction = (altitude - craft.transform.position.y) * .42f - controller.Velocity.y * 1.2f;
                    float glideTrim = controller.FuelFraction > 0 ? -1.2f : 11f;
                    float authority = controller.FuelFraction > 0 ? 30f : 30f * .47f;
                    controller.Steering = new Vector2(0, Mathf.Clamp((correction + glideTrim) / authority, -1, 1));
                    yield return new WaitForFixedUpdate();
                }
                Assert.That(impact, Is.EqualTo(target.GetComponent<Collider>()), $"Stopped at {controller.Distance:F0} m.");
            }
            finally
            {
                Time.timeScale = previousScale;
                Object.Destroy(craft);
                Object.Destroy(target);
                Object.Destroy(stage);
            }
        }

        [UnityTest]
        public IEnumerator TwentyFlightsCanReuseTheSameRocketWithoutExtraImpacts()
        {
            var rocket = new GameObject("Reusable rocket");
            var obstacle = GameObject.CreatePrimitive(PrimitiveType.Cube);
            var stage = ScriptableObject.CreateInstance<StageDefinition>();
            try
            {
                stage.LaunchPitch = 0;
                stage.LaunchPosition = Vector3.up * 90;
                stage.StartingSpeed = 120;
                stage.MaxSpeed = 145;
                obstacle.transform.position = stage.LaunchPosition + Vector3.forward * 3;
                obstacle.transform.localScale = new Vector3(8, 8, 0.06f);
                Physics.SyncTransforms();
                var flight = rocket.AddComponent<RocketController>();
                int impacts = 0;
                flight.Impacted += (collider, point) => impacts++;
                for (int run = 0; run < 20; run++)
                {
                    flight.Launch(stage, new CampaignData(), 1);
                    for (int frame = 0; frame < 5 && flight.Flying; frame++)
                        yield return new WaitForFixedUpdate();
                    Assert.That(impacts, Is.EqualTo(run + 1), "Flight " + (run + 1));
                    flight.Park(stage.LaunchPosition, Quaternion.identity);
                    Assert.That(flight.Flying, Is.False);
                    Assert.That(rocket.transform.position, Is.EqualTo(stage.LaunchPosition));
                }
            }
            finally
            {
                Object.Destroy(rocket);
                Object.Destroy(obstacle);
                Object.Destroy(stage);
            }
        }

    }
}
