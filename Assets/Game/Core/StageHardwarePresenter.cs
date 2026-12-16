using UnityEngine;

namespace RocketGame
{
    /// <summary>Phase 2 presenter for Arctic Harbor / Volcanic Canyon / Megapolis Atoll: replaces ONLY the legacy
    /// target and destruction-debris visuals with authored hardware. Legacy water, apron, route guides, hazards,
    /// landmarks, launch site and Cash Core stay visible and untouched until Phase 3/4. Colliders (including the
    /// world.Target hitbox) remain on the untouched legacy objects; hardware prefabs are visual-only.</summary>
    public sealed class StageHardwarePresenter : MonoBehaviour
    {
        public GameObject targetPrefab;
        public GameObject debrisPrefab;

        private StageWorld world;
        private bool applied;

        public bool Applied => applied;

        private void Start() => Apply();

        public void Apply()
        {
            if (applied) return;
            world = GetComponentInParent<StageWorld>();
            if (world == null) world = FindFirstObjectByType<StageWorld>();
            if (world == null) return;
            applied = true;

            // Disable legacy target + debris renderers only (includes the procedural fortress and the
            // HardCutCourse target mast/lens/beam/windows which all live under world.Target).
            DisableRenderers(world.Target);
            DisableRenderers(world.Debris);

            if (targetPrefab != null && world.Target != null)
            {
                GameObject target = Instantiate(targetPrefab, world.Target, false);
                target.name = "Hardware target";
                target.transform.localPosition = Vector3.zero;
                target.transform.localRotation = Quaternion.identity;
            }
            if (debrisPrefab != null && world.Debris != null)
            {
                GameObject debris = Instantiate(debrisPrefab, world.Debris, false);
                debris.name = "Hardware debris";
                debris.transform.localPosition = Vector3.zero;
                debris.transform.localRotation = Quaternion.identity;
            }
        }

        private static void DisableRenderers(Transform root)
        {
            if (root == null) return;
            foreach (Renderer renderer in root.GetComponentsInChildren<Renderer>(true))
            {
                if (renderer != null) renderer.enabled = false;
            }
        }
    }
}
