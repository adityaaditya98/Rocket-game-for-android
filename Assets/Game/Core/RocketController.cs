using System;
using UnityEngine;

namespace RocketGame
{
    [RequireComponent(typeof(Rigidbody))]
    public sealed class RocketController : MonoBehaviour
    {
        public event Action FuelDepleted;
        public event Action<Collider, Vector3> Impacted;
        public Vector2 Steering { private get; set; }
        public Vector3 Velocity => body.linearVelocity;
        public float FuelFraction => duration > 0 ? Mathf.Clamp01(fuel / duration) : 0;
        public int RewardableMeters => progress?.RewardableMeters ?? 0;
        public float Distance => progress?.Traveled ?? 0;
        public bool Flying { get; private set; }

        private Rigidbody body;
        private StageDefinition stage;
        private StageWorld course;
        private FlightProgress progress;
        private int collisionMask;
        private float fuel, duration, elapsed, thrust, speed, yaw, pitch, turn, inputScale, pitchSign;
        private Vector3 previous;

        private void Awake()
        {
            body = GetComponent<Rigidbody>();
            body.useGravity = false;
            body.interpolation = RigidbodyInterpolation.Interpolate;
            body.collisionDetectionMode = CollisionDetectionMode.ContinuousDynamic;
            body.maxAngularVelocity = 4;
            body.isKinematic = true;
        }

        public void Park(Vector3 point, Quaternion rotation)
        {
            Stop();
            body.position = point;
            body.rotation = rotation;
            transform.SetPositionAndRotation(point, rotation);
            previous = point;
        }

        public void Launch(StageDefinition definition, CampaignData data, int mask, StageWorld world = null)
        {
            stage = definition;
            course = world;
            yaw = 0;
            pitch = stage.LaunchPitch;
            Park(stage.LaunchPosition, Quaternion.Euler(-pitch, 0, 0));
            inputScale = data.Sensitivity;
            pitchSign = data.InvertPitch ? -1 : 1;
            turn = stage.SteeringDegrees + Mathf.Min(20, data.Missile - 1) * 0.9f;
            float challenge = data.Challenge ? 0.84f : 1;
            fuel = duration = stage.FuelSeconds * (1 + 0.14f * (data.Fuel - 1)) * challenge;
            speed = stage.MaxSpeed * (1 + 0.075f * (data.Missile - 1)) * challenge;
            thrust = stage.Thrust * (1 + 0.055f * (data.Missile - 1));
            elapsed = 0;
            progress = new FlightProgress(stage.Distance);
            collisionMask = mask;
            body.isKinematic = false;
            body.linearVelocity = transform.forward * stage.StartingSpeed;
            Flying = true;
        }

        public void Stop()
        {
            Flying = false;
            Steering = Vector2.zero;
            if (!body.isKinematic)
            {
                body.linearVelocity = Vector3.zero;
                body.angularVelocity = Vector3.zero;
                body.isKinematic = true;
            }
        }

        private void FixedUpdate()
        {
            if (!Flying) return;
            float dt = Time.fixedDeltaTime;
            elapsed += dt;
            Vector3 position = body.position;
            Record(position);

            bool powered = fuel > 0;
            if (powered)
            {
                fuel = Mathf.Max(0, fuel - dt);
                if (fuel == 0) FuelDepleted?.Invoke();
            }

            if (elapsed > Mathf.Min(100, duration + stage.GlideSeconds) || position.y < -70 || position.y > 400 ||
                Mathf.Abs(position.x) > 600 || position.z > stage.Distance + 280 || position.z < -230)
            {
                Finish(null, position);
                return;
            }

            float authority = powered ? 1 : 0.47f;
            float targetPitch = powered ? 1.2f : -11;
            float launchAssist = 1 - Mathf.Clamp01(elapsed / (stage.LaunchPitch > 45 ? 2.25f : 0.8f));
            targetPitch = Mathf.Lerp(targetPitch, stage.LaunchPitch, launchAssist);
            targetPitch = Mathf.Clamp(targetPitch + Steering.y * 30f * inputScale * pitchSign * authority, -38, 86);
            float targetYaw = Mathf.Clamp(Steering.x * 49f * inputScale, -62, 62);
            pitch = Mathf.MoveTowards(pitch, targetPitch, turn * authority * dt);
            yaw = Mathf.MoveTowards(yaw, targetYaw, turn * authority * dt);
            Quaternion rotation = Quaternion.Euler(-pitch, yaw, -Steering.x * 17);
            body.MoveRotation(rotation);
            Vector3 velocity = body.linearVelocity;
            Vector3 heading = rotation * Vector3.forward;
            Vector3 acceleration = powered
                ? heading * thrust - velocity * (thrust / Mathf.Max(1, speed))
                    + (heading * velocity.magnitude - velocity) * 2.2f
                : Vector3.down * stage.GlideGravity - velocity * stage.GlideDrag + (heading * velocity.magnitude - velocity) * 0.48f;
            Vector3 nextVelocity = Vector3.ClampMagnitude(velocity + acceleration * dt, speed * 1.08f);
            Vector3 travel = nextVelocity * dt;
            if (course != null) course.StepHazards(elapsed, position.z, nextVelocity.z);
            if (travel.sqrMagnitude > 0.0001f &&
                Physics.SphereCast(position, 0.72f, travel.normalized, out RaycastHit hit, travel.magnitude, collisionMask, QueryTriggerInteraction.Ignore))
            {
                Finish(hit.collider, hit.point);
                return;
            }
            if (course != null) course.CollectCore(position, position + travel);
            body.linearVelocity = nextVelocity;
        }

        private void OnCollisionEnter(Collision collision)
        {
            if (!Flying || (collisionMask & (1 << collision.gameObject.layer)) == 0) return;
            Finish(collision.collider, collision.GetContact(0).point);
        }

        private void Record(Vector3 point)
        {
            progress.Step(point.z - stage.LaunchPosition.z, Vector3.Distance(point, previous));
            previous = point;
        }

        private void Finish(Collider collider, Vector3 point)
        {
            Record(point);
            Stop();
            Impacted?.Invoke(collider, point);
        }
    }
}
