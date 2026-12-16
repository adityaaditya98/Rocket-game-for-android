using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace RocketGame
{
    /// <summary>Presenter for Arctic Harbor / Volcanic Canyon / Megapolis Atoll. Replaces the legacy
    /// target/debris visuals and every replaced course landmark, moving-hazard body, launch-site, cliff and city
    /// backdrop renderer with authored hardware prefabs placed in the overlay prefab. Phase 4 adds the authored
    /// hardware Cash Core: when wired, the legacy Cash Core renderers are hidden while the untouched legacy
    /// world.CashCore transform (position/scale/active state) keeps owning pickup radius and collection state;
    /// LateUpdate syncs the hardware core's visibility and spins it 28 deg/s like the Desert presenter.
    /// Colliders, routes, launch helpers, hazard warning telegraphs and the visible legacy Calving chunks
    /// (Falling ice) visuals stay untouched on the legacy objects.
    /// Moving-hazard hardware is reparented onto the legacy CourseHazard.Body transforms; Details-only hardware
    /// (harbor channel beacons) is reparented under world.Details so Low quality hides it naturally.</summary>
    public sealed class StageHardwarePresenter : MonoBehaviour
    {
        private const string MoveToBodyPrefix = "MoveToBody::";
        private const string ToDetailsPrefix = "ToDetails::";

        public GameObject targetPrefab;
        public GameObject debrisPrefab;
        public GameObject hardwareCore;

        private StageWorld world;
        private bool applied;
        private bool srpBatchingDisabled;
        private const float CityBackdropRange = 1300f;
        private readonly List<Transform> cityBackdrop = new List<Transform>();
        private Camera cachedCamera;
        private Vector3 lastCullPosition;
        private bool cullInitialized;
        private readonly List<CourseHazard> hazards = new List<CourseHazard>();
        private bool[] hazardWasActive;
        private FlightEffects effects;

        public bool Applied => applied;
        public FlightEffects BoundEffects => effects;
        public Transform RuntimeDetails => world != null && world.Details != null ? world.Details : null;
        public GameObject HardwareCore => hardwareCore;

        private void Start() => Apply();

        /// <summary>Late-bound by GameBootstrap after LoadStage so rising-edge hazard FX can be emitted without
        /// changing gameplay timers or CourseHazard state.</summary>
        public void BindEffects(FlightEffects flightEffects) => effects = flightEffects;

        /// <summary>Phase 4 Cash Core sync: mirrors legacy world.CashCore visibility onto the hardware core and
        /// spins the hardware core about world Y while active. Does not touch world.CashCore transform/scale,
        /// pickup radius, collection timing, HUD or settlement. Public so EditMode/PlayMode tests can step it
        /// deterministically.</summary>
        public void TickHardwareCore(float deltaTime)
        {
            if (world == null || hardwareCore == null || world.CashCore == null) return;
            bool active = world.CashCore.gameObject.activeSelf;
            if (hardwareCore.activeSelf != active) hardwareCore.SetActive(active);
            if (active) hardwareCore.transform.Rotate(0f, 28f * deltaTime, 0f, Space.World);
        }

        public void Apply()
        {
            if (applied) return;
            world = GetComponentInParent<StageWorld>();
            if (world == null) world = FindFirstObjectByType<StageWorld>();
            if (world == null) return;
            applied = true;

            RefreshHazards();
            var warningRoots = new List<Transform>();
            foreach (CourseHazard hazard in hazards)
                if (hazard != null && hazard.Warning != null) warningRoots.Add(hazard.Warning.transform);

            // Disable legacy target/debris + every replaced environment/landmark/hazard-body renderer. Keep helpers
            // and hazard warning telegraphs (all quality tiers). Phase 4: once the authored hardware Cash Core is
            // wired into the overlay, also hide only the legacy Cash Core renderers; the legacy world.CashCore
            // object/transform stays untouched and active-state driven so pickup radius/collection are unchanged.
            DisableLegacyRenderers(warningRoots);
            if (hardwareCore != null && world.CashCore != null)
                hardwareCore.SetActive(world.CashCore.gameObject.activeSelf);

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

            // Attach placed overlay children: moving hazards follow legacy Body transforms; Details-only items
            // move under world.Details (Low quality hides that whole hierarchy).
            var childSnapshot = new List<Transform>();
            foreach (Transform child in transform) childSnapshot.Add(child);
            bool hasCityBackdrop = false;
            cityBackdrop.Clear();
            foreach (Transform child in childSnapshot)
                if (TuneCityBackdropLods(child))
                {
                    hasCityBackdrop = true;
                    cityBackdrop.Add(child);
                }
            // GPU instancing (enabled on the Megapolis city-kit materials) batches the 300 repeated CityTower /
            // CityQuay prefab instances into a handful of instanced draws, but Unity's SRP Batcher takes priority
            // over instancing while enabled. Disable SRP batching only while a city-backdrop overlay (Megapolis)
            // is active; every other stage keeps the SRP Batcher and its existing draw-call profile. Restored in
            // OnDestroy when the stage unloads.
            if (hasCityBackdrop && GraphicsSettings.useScriptableRenderPipelineBatching)
            {
                GraphicsSettings.useScriptableRenderPipelineBatching = false;
                srpBatchingDisabled = true;
            }
            var hazardCursor = new Dictionary<string, int>();
            foreach (Transform child in childSnapshot)
            {
                string childName = child.name;
                if (childName.StartsWith(MoveToBodyPrefix, System.StringComparison.Ordinal))
                {
                    string[] parts = childName.Split(new[] { "::" }, System.StringSplitOptions.None);
                    string hazardName = parts.Length > 1 ? parts[1] : string.Empty;
                    CourseHazard target = NextHazard(hazards, hazardName, hazardCursor);
                    if (target == null || target.Body == null)
                    {
                        Debug.LogWarning("StageHardwarePresenter: no legacy CourseHazard body for " + childName);
                        continue;
                    }
                    // Overlay-local transforms were authored in the legacy Body's local space; reparenting with
                    // worldPositionStays=false preserves that exact fitted local pose relative to Body.
                    child.SetParent(target.Body, false);
                    if (parts.Length > 2) child.name = parts[2];
                }
                else if (childName.StartsWith(ToDetailsPrefix, System.StringComparison.Ordinal))
                {
                    if (world.Details == null) continue;
                    string cleanName = childName.Substring(ToDetailsPrefix.Length);
                    child.SetParent(world.Details, true);
                    child.name = cleanName;
                }
            }

            hazardWasActive = new bool[hazards.Count];
            for (int i = 0; i < hazards.Count; i++)
                hazardWasActive[i] = hazards[i] != null && hazards[i].Body != null && hazards[i].Body.gameObject.activeSelf;
        }

        /// <summary>Phase 5 distance culling for the Megapolis city backdrop: repeated CityTower/CityQuay
        /// instances farther than 1300 m from the flight camera are deactivated (haze-obscured districts) so the
        /// flight camera draws only the nearest district plus the authored skyline/bridges/landmarks. Purely
        /// visual, re-evaluated only when the camera moves >24 m; colliders/routes/hazards are untouched.</summary>
        private void UpdateCityBackdropCulling()
        {
            if (cityBackdrop.Count == 0) return;
            if (cachedCamera == null)
                cachedCamera = Camera.allCamerasCount > 0 ? Camera.allCameras[0] : null;
            if (cachedCamera == null) return;
            Vector3 position = cachedCamera.transform.position;
            if (cullInitialized && (position - lastCullPosition).sqrMagnitude < 576f) return;
            lastCullPosition = position;
            cullInitialized = true;
            for (int i = 0; i < cityBackdrop.Count; i++)
            {
                Transform child = cityBackdrop[i];
                if (child == null) continue;
                bool show = Mathf.Abs(child.position.z - position.z) <= CityBackdropRange;
                if (child.gameObject.activeSelf != show) child.gameObject.SetActive(show);
            }
        }

        /// <summary>Phase 5 performance hardening for the Megapolis city backdrop: the 240 CityTower + 60 CityQuay
        /// instances keep their authored meshes/materials/LODs, but switch to the authored lower LODs earlier
        /// (LOD0 only when large on screen, LOD2 for distant silhouettes) so flight-camera visible triangles stay
        /// inside the 450k budget. Applied at runtime to overlay instances only; prefab LOD assets are untouched.</summary>
        private static bool TuneCityBackdropLods(Transform child)
        {
            if (child == null) return false;
            string n = child.name;
            bool cityKit = n.StartsWith("CityTower_", System.StringComparison.Ordinal) ||
                           n.StartsWith("CityQuay_", System.StringComparison.Ordinal);
            if (!cityKit) return false;
            LODGroup group = child.GetComponent<LODGroup>();
            if (group == null) return true;
            LOD[] lods = group.GetLODs();
            if (lods.Length >= 2)
            {
                if (lods.Length >= 3)
                {
                    lods[0].screenRelativeTransitionHeight = .95f;
                    lods[1].screenRelativeTransitionHeight = .45f;
                    lods[2].screenRelativeTransitionHeight = 0f;
                }
                else
                {
                    lods[0].screenRelativeTransitionHeight = .95f;
                    lods[1].screenRelativeTransitionHeight = 0f;
                }
                group.SetLODs(lods);
                group.RecalculateBounds();
            }
            // Repeated city-kit backdrop instances never cast shadows (heavy shadows stay near heroes/obstacles/
            // target). Authored meshes/materials/LODs are unchanged.
            for (int lod = 0; lod < lods.Length; lod++)
            {
                Renderer[] renderers = lods[lod].renderers ?? new Renderer[0];
                foreach (Renderer r in renderers)
                    if (r != null) r.shadowCastingMode = ShadowCastingMode.Off;
            }
            return true;
        }

        /// <summary>Collects the legacy CourseHazard list once when the overlay is applied. LateUpdate reuses the
        /// cached list so per-frame hazard/FX polling allocates nothing during flight (avoids periodic GC hitches).</summary>
        private void RefreshHazards()
        {
            hazards.Clear();
            if (world == null) return;
            if (world.Hazards != null && world.Hazards.Length > 0)
            {
                foreach (CourseHazard hazard in world.Hazards)
                    if (hazard != null) hazards.Add(hazard);
            }
            if (hazards.Count == 0)
            {
                foreach (CourseHazard hazard in world.GetComponentsInChildren<CourseHazard>(true))
                    if (hazard != null) hazards.Add(hazard);
            }
        }

        private static CourseHazard NextHazard(List<CourseHazard> hazards, string hazardName, Dictionary<string, int> cursor)
        {
            cursor.TryGetValue(hazardName, out int start);
            for (int i = start; i < hazards.Count; i++)
            {
                if (hazards[i] != null && hazards[i].name == hazardName)
                {
                    cursor[hazardName] = i + 1;
                    return hazards[i];
                }
            }
            return null;
        }

        private void DisableLegacyRenderers(List<Transform> warningRoots)
        {
            Transform overlayRoot = transform;
            Transform cashCore = world.CashCore;
            foreach (Renderer renderer in world.GetComponentsInChildren<Renderer>(true))
            {
                if (renderer == null) continue;
                Transform rt = renderer.transform;
                if (rt.IsChildOf(overlayRoot)) continue;
                if (IsKeptHelper(rt)) continue;
                if (IsKeptHazardVisual(rt)) continue;
                if (hardwareCore == null && cashCore != null && rt.IsChildOf(cashCore)) continue;
                bool isWarning = false;
                foreach (Transform warning in warningRoots)
                {
                    if (warning != null && rt.IsChildOf(warning)) { isWarning = true; break; }
                }
                if (isWarning) continue;
                renderer.enabled = false;
            }
        }

        private static bool IsKeptHelper(Transform t)
        {
            string name = t.name;
            return name == "Open water" || name == "Lava basin" || name == "Launch apron" ||
                   name == "Painted apron stripe" || name == "Gold dotted route" || name == "Orange risk route";
        }

        // Arctic Calving chunks keep their legacy Falling ice box visuals: those renderers are the only visuals
        // for the three moving solid colliders, so disabling them would hide live collision geometry in AUTO and
        // Low quality (hazard bodies are never parented under world.Details).
        private static bool IsKeptHazardVisual(Transform t) => t.name == "Falling ice";

        /// <summary>Restores global rendering state changed for the Megapolis city backdrop (called from OnDestroy
        /// when the stage unloads; public so EditMode tests can clean up deterministic runtime overrides).</summary>
        public void ReleaseRuntimeOverrides()
        {
            if (srpBatchingDisabled)
            {
                GraphicsSettings.useScriptableRenderPipelineBatching = true;
                srpBatchingDisabled = false;
            }
        }

        private void OnDestroy()
        {
            ReleaseRuntimeOverrides();
            if (hazards != null) hazards.Clear();
            cityBackdrop.Clear();
        }

        private void LateUpdate()
        {
            if (!applied) Apply();
            TickHardwareCore(Time.deltaTime);
            UpdateCityBackdropCulling();
            if (effects == null || world == null) return;
            if (hazardWasActive == null || hazardWasActive.Length != hazards.Count) hazardWasActive = new bool[hazards.Count];
            for (int i = 0; i < hazards.Count; i++)
            {
                CourseHazard hazard = hazards[i];
                if (hazard == null || hazard.Body == null) continue;
                bool active = hazard.Body.gameObject.activeSelf;
                bool rising = active && !hazardWasActive[i];
                hazardWasActive[i] = active;
                if (!rising) continue;
                Vector3 basePoint = hazard.transform.position;
                if (hazard.name == "Calving chunks")
                {
                    // FX is cosmetic only: the legacy Falling ice colliders/timing continue untouched.
                    basePoint += new Vector3(hazard.Body.localPosition.x, 0f, 0f);
                    effects.CalvingBurst(hazard.Body.position, basePoint);
                }
                else if (hazard.name == "Lava geyser")
                {
                    // Emit at the lava surface below the moving plume body; timing matches the legacy hazard active phase.
                    basePoint += new Vector3(hazard.Body.localPosition.x, 1.2f, 0f);
                    effects.GeyserBurst(basePoint);
                }
            }
        }
    }
}
