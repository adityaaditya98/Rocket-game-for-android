using System.Collections;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.TestTools;

namespace RocketGame.Tests
{
    public class RocketFlightTests
    {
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
