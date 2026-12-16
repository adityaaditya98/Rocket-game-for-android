using UnityEngine;

namespace RocketGame
{
    public sealed class StageWorld : MonoBehaviour
    {
        public Transform Target;
        public Transform Debris;
        public Transform Details;
        public CourseHazard[] Hazards = System.Array.Empty<CourseHazard>();
        public Vector3[] GoldRoute = System.Array.Empty<Vector3>();
        public Vector3[] RiskRoute = System.Array.Empty<Vector3>();
        public Transform CashCore;
        public bool CoreCollected { get; private set; }

        /// <summary>Raised exactly once when CollectCore transitions CoreCollected false -> true (reset by ResetCourse).
        /// Cosmetic listeners (pickup chime) only; pickup radius/timing/settlement are unchanged.</summary>
        public event System.Action CoreCollectedEvent;

        public bool IsTarget(Collider collider) => collider != null && collider.transform.IsChildOf(Target);

        public void ResetTarget()
        {
            Target.gameObject.SetActive(true);
            Debris.gameObject.SetActive(false);
            ResetCourse();
        }

        public void ResetCourse()
        {
            foreach (CourseHazard hazard in Hazards) hazard.ResetRun();
            CoreCollected = false;
            if (CashCore != null) CashCore.gameObject.SetActive(true);
        }

        public void SetGuidesVisible(bool visible)
        {
            foreach (Transform child in GetComponentsInChildren<Transform>(true))
            {
                if (child.name == "Gold dotted route" || child.name == "Orange risk route")
                    child.gameObject.SetActive(visible);
            }
        }

        public void StepHazards(float elapsed, float rocketZ, float forwardSpeed)
        {
            bool moved = false;
            float preview = Mathf.Max(850, forwardSpeed * 2.6f);
            foreach (CourseHazard hazard in Hazards) moved |= hazard.Step(elapsed, rocketZ, preview);
            if (moved) Physics.SyncTransforms();
        }

        public void CollectCore(Vector3 start, Vector3 end)
        {
            if (CoreCollected || CashCore == null) return;
            Vector3 travel = end - start;
            Vector3 toCore = CashCore.position - start;
            float fraction = Mathf.Clamp01(Vector3.Dot(toCore, travel) / Mathf.Max(travel.sqrMagnitude, .0001f));
            float radius = 2 * CashCore.localScale.x + .72f;
            if ((toCore - travel * fraction).sqrMagnitude > radius * radius) return;
            CoreCollected = true;
            CashCore.gameObject.SetActive(false);
            CoreCollectedEvent?.Invoke();
        }
    }
}
