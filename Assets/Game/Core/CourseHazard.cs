using UnityEngine;

namespace RocketGame
{
    public sealed class CourseHazard : MonoBehaviour
    {
        public GameObject Warning;
        public Transform Body;
        public Vector3 From, To;
        public float Period = 6, ActiveSeconds = 1.7f, Offset;
        public const float WarningSeconds = 1;
        private float warningStarted = float.PositiveInfinity;

        public void ResetRun()
        {
            warningStarted = float.PositiveInfinity;
            Warning.SetActive(false);
            Body.gameObject.SetActive(false);
            Body.localPosition = From;
        }

        public bool Step(float elapsed, float rocketZ, float visibilityDistance = 850)
        {
            // Keep distant moving colliders asleep while the rocket is elsewhere on the course.
            if (Mathf.Abs(rocketZ - transform.position.z) > visibilityDistance)
            {
                if (Body.gameObject.activeSelf || Warning.activeSelf) ResetRun();
                return false;
            }

            float phase = Mathf.Repeat(elapsed + Offset, Period);
            bool scheduledWarning = phase < WarningSeconds;
            bool scheduledActive = !scheduledWarning && phase < WarningSeconds + ActiveSeconds;
            if (scheduledWarning && float.IsPositiveInfinity(warningStarted)) warningStarted = elapsed;
            bool warned = elapsed - warningStarted >= WarningSeconds - .0001f;
            bool active = scheduledActive && warned;
            bool warning = scheduledWarning || (scheduledActive && !warned && !float.IsPositiveInfinity(warningStarted));
            if (!scheduledWarning && !scheduledActive) warningStarted = float.PositiveInfinity;
            bool changed = Body.gameObject.activeSelf != active;
            if (Warning.activeSelf != warning) Warning.SetActive(warning);
            if (changed) Body.gameObject.SetActive(active);
            if (active) Body.localPosition = Vector3.Lerp(From, To, (phase - WarningSeconds) / ActiveSeconds);
            return active || changed;
        }
    }
}
