using UnityEngine;

namespace RocketGame
{
    /// <summary>Turns on the authored Desert Outpost hardware overlay and hides the legacy generated renderers only.
    /// Colliders, routes, hazard timing and target hitboxes stay on the untouched legacy objects.</summary>
    public sealed class DesertHardwarePresenter : MonoBehaviour
    {
        public GameObject targetPrefab;
        public GameObject debrisPrefab;
        public GameObject hardwareCore;

        private StageWorld world;
        private bool applied;

        private void Start() => Apply();

        public void Apply()
        {
            if (applied) return;
            applied = true;
            world = GetComponentInParent<StageWorld>();
            if (world == null) world = FindFirstObjectByType<StageWorld>();
            if (world == null) return;

            foreach (Renderer renderer in world.GetComponentsInChildren<Renderer>(true))
            {
                if (renderer == null || renderer.transform.IsChildOf(transform)) continue;
                string objectName = renderer.gameObject.name;
                if (objectName == "Open water" || objectName == "Launch apron" || objectName == "Gold dotted route" ||
                    objectName == "Orange risk route" || objectName == "Painted apron stripe") continue;
                renderer.enabled = false;
            }

            if (targetPrefab != null && world.Target != null)
            {
                GameObject target = Instantiate(targetPrefab, world.Target, false);
                target.transform.localPosition = Vector3.zero;
                target.transform.localRotation = Quaternion.identity;
            }
            if (debrisPrefab != null && world.Debris != null)
            {
                GameObject debris = Instantiate(debrisPrefab, world.Debris, false);
                debris.transform.localPosition = Vector3.zero;
                debris.transform.localRotation = Quaternion.identity;
            }
        }

        private void LateUpdate()
        {
            if (!applied) Apply();
            if (world == null || hardwareCore == null || world.CashCore == null) return;
            bool active = world.CashCore.gameObject.activeSelf;
            if (hardwareCore.activeSelf != active) hardwareCore.SetActive(active);
            if (active) hardwareCore.transform.Rotate(0f, 28f * Time.deltaTime, 0f, Space.World);
        }
    }
}
