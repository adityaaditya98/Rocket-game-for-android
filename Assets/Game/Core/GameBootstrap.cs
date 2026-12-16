using System.Collections;
using TMPro;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.UI;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace RocketGame
{
    public sealed class GameBootstrap : MonoBehaviour
    {
        [SerializeField] private StageCatalog catalog;
        [SerializeField] private Shader lit;
        [SerializeField] private Shader unlit;
        [SerializeField] private TMP_FontAsset uiFont;

        public StageCatalog Catalog => catalog;
        public CampaignData Data { get; private set; }
        public bool TemporaryProgress => saves.IsReadOnly;
        public bool CanReturnToPreviousStage => requestedStage != Data.CurrentStage;
        public string LastFlightNotice => lastFlightNotice;
        /// <summary>Read-only diagnostic view of the current game state (used by the development-build probe/tests).</summary>
        public GameState State => states.Current;

        private readonly StageLoader loader = new StageLoader();
        private readonly FlightStateMachine states = new FlightStateMachine();
        private SaveManager saves;
        private ArcadeArt art, vehicleArt;
        private ArcadeUI ui;
        private ArcadeAudio audio;
        private QualityManager quality;
        private FlightEffects effects;
        private GameObject stageActors, launcher, model, recordFlag;
        private RocketController rocket;
        private ParticleSystem exhaust, secondExhaust;
        private Rigidbody rocketBody;
        private Camera view;
        private Light sun;
        private Volume arcadeVolume;
        private VolumeProfile arcadeProfile;
        private FlightSettlement settlement;
        private float hudTimer, countdown, shake, unscaledFlightTime;
        private bool dirty, releaseMemory;
        private int requestedStage;
        private Vector3 impactPoint, cameraVelocity;
        private Vector3 hangarFocus;
        private float hangarDistance;
        private bool hangarFramed;
        private string lastFlightNotice = string.Empty;

        private void Awake()
        {
            if (catalog == null || catalog.Stages.Length != CampaignData.StageCount)
            {
                Debug.LogError("Run Rocket Game / Initialize Project to generate the campaign.");
                enabled = false;
                return;
            }
            Application.targetFrameRate = 30;
            Screen.sleepTimeout = SleepTimeout.NeverSleep;
            saves = new SaveManager(Application.persistentDataPath);
            Data = saves.Read();
            art = new ArcadeArt(lit);
            audio = gameObject.AddComponent<ArcadeAudio>();
            quality = gameObject.AddComponent<QualityManager>();
            effects = new FlightEffects(transform, unlit);
            CreateView();
            CreateInput();
            ui = new ArcadeUI(this, uiFont);
            ApplySettings(false);
            Application.lowMemory += OnLowMemory;
        }

        private void Start() => ChangeStage(Data.CurrentStage);

        private void CreateView()
        {
            var cameraObject = new GameObject("Rocket game camera", typeof(Camera), typeof(AudioListener));
            cameraObject.transform.SetParent(transform, false);
            view = cameraObject.GetComponent<Camera>();
            view.clearFlags = CameraClearFlags.SolidColor;
            view.nearClipPlane = .26f;
            view.farClipPlane = 4000;
            view.fieldOfView = 55;
            var sunObject = new GameObject("Sun", typeof(Light));
            sunObject.transform.SetParent(transform, false);
            sunObject.transform.rotation = Quaternion.Euler(47, -34, 0);
            sun = sunObject.GetComponent<Light>();
            sun.type = LightType.Directional;
            sun.intensity = 1.22f;
            sun.shadows = LightShadows.Hard;

            arcadeProfile = ArcadeLook.CreatePostProfile();
            arcadeVolume = gameObject.AddComponent<Volume>();
            arcadeVolume.isGlobal = true;
            arcadeVolume.priority = 10f;
            arcadeVolume.sharedProfile = arcadeProfile;
            UniversalAdditionalCameraData cameraData = view.GetUniversalAdditionalCameraData();
            cameraData.renderPostProcessing = true;
        }

        private void CreateInput()
        {
            var input = new GameObject("Touch event system", typeof(EventSystem));
            input.transform.SetParent(transform, false);
            input.AddComponent<InputSystemUIInputModule>().AssignDefaultActions();
        }

        public void ChangeStage(int stage)
        {
            if ((uint)stage >= Catalog.Stages.Length || stage > Data.UnlockedStage || loader.Busy) return;
            if (states.Current == GameState.Hangar || states.Current == GameState.Reward)
            {
                if (!states.Move(GameState.Transition)) return;
            }
            if (!states.Move(GameState.Loading)) return;
            lastFlightNotice = string.Empty;
            requestedStage = stage;
            StartCoroutine(LoadStage());
        }

        public void RetryStage()
        {
            if (states.Current != GameState.Loading || loader.Busy) return;
            StartCoroutine(LoadStage());
        }

        public void ReturnToPreviousStage()
        {
            if (!CanReturnToPreviousStage || states.Current != GameState.Loading || loader.Busy) return;
            requestedStage = Data.CurrentStage;
            RetryStage();
        }

        private IEnumerator LoadStage()
        {
            Time.timeScale = 1;
            ui.Loading("LOADING " + Catalog.Stages[requestedStage].Name.ToUpperInvariant());
            audio.SetEngine(false);
            if (secondExhaust != null) secondExhaust.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
            audio.SetStage(null);
            effects.Clear();
            if (recordFlag != null) recordFlag.SetActive(false);
            if (stageActors != null)
            {
                stageActors.SetActive(false);
                Destroy(stageActors);
                vehicleArt?.Dispose();
                vehicleArt = null;
            }
            yield return loader.Load(Catalog.Stages[requestedStage]);
            if (loader.Error != null)
            {
                ui.Loading("MAP UNAVAILABLE\n" + loader.Error, true);
                yield break;
            }
            Data.CurrentStage = requestedStage;
            Persist();
            StageDefinition stage = loader.Definition;
            audio.SetStage(stage);
            view.backgroundColor = stage.Sky;
            view.clearFlags = stage.Skybox != null ? CameraClearFlags.Skybox : CameraClearFlags.SolidColor;
            ArcadeLook.ApplyStageEnvironment(stage, sun);
            BuildActors();
            if (stage.EnvironmentHardware != null)
            {
                GameObject overlay = Instantiate(stage.EnvironmentHardware, loader.World.transform);
                StageHardwarePresenter presenter = overlay.GetComponent<StageHardwarePresenter>();
                if (presenter != null) presenter.BindEffects(effects);
            }
            // Shared pickup chime: StageWorld raises CoreCollectedEvent exactly once per false->true pickup
            // transition (ResetCourse re-arms it); listen for cosmetic audio only.
            loader.World.CoreCollectedEvent -= HandleCoreCollected;
            loader.World.CoreCollectedEvent += HandleCoreCollected;
            loader.World.SetGuidesVisible(Data.ShowGuides);
            states.Move(GameState.Hangar);
            Park();
            ui.ShowHangar();
        }

        private void BuildActors()
        {
            stageActors = art.Group("Stage flight actors", transform);
            var craft = art.Group("Rocket", stageActors.transform, loader.Definition.LaunchPosition);
            craft.layer = 2;
            rocketBody = craft.AddComponent<Rigidbody>();
            var hitbox = craft.AddComponent<SphereCollider>();
            hitbox.radius = .72f;
            rocket = craft.AddComponent<RocketController>();
            rocket.Impacted += HandleImpact;
            rocket.FuelDepleted += HandleFuelDepleted;
            exhaust = effects.Exhaust(craft.transform);
            secondExhaust = loader.Definition.Id == 3 ? effects.Exhaust(craft.transform) : null;
            BuildVisuals();
            if (recordFlag == null)
            {
                recordFlag = art.Group("Distance record", transform);
                art.Box("Flag pole", recordFlag.transform, new Vector3(0, 2.4f, 0), new Vector3(.18f, 4.8f, .18f), ArcadeArt.Ivory);
                Color red = new Color(.93f, .12f, .14f);
                art.MeshObject("Red flag", recordFlag.transform, Vector3.up * 4.8f,
                    new[] { Vector3.zero, new Vector3(3.7f, -.85f, 0), new Vector3(0, -1.72f, 0) },
                    new[] { 0, 1, 2, 2, 1, 0 }, red);
            }
            quality.Apply(Data, view, loader.World, sun, true);
        }

        private void BuildVisuals()
        {
            exhaust.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
            exhaust.transform.SetParent(rocket.transform, false);
            if (secondExhaust != null)
            {
                secondExhaust.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
                secondExhaust.transform.SetParent(rocket.transform, false);
            }
            Remove(ref model);
            Remove(ref launcher);
            vehicleArt?.Dispose();
            vehicleArt = new ArcadeArt(lit);
            int level = Data.Missile;
            int tier = level >= 20 ? 3 : level >= 10 ? 2 : level >= 5 ? 1 : 0;
            StageDefinition stage = loader.Definition;
            launcher = art.Group("Launcher", stageActors.transform, stage.LaunchPosition + Vector3.down * .35f);
            bool hasHardwareLauncher = stage.LauncherModels != null && tier < stage.LauncherModels.Length && stage.LauncherModels[tier] != null;
            if (hasHardwareLauncher)
            {
                GameObject hardwareLauncher = Instantiate(stage.LauncherModels[tier], launcher.transform, false);
                hardwareLauncher.name = "Hardware launcher";
                if ((Data.EquippedCosmetics & 4) != 0)
                {
                    TintHardware(hardwareLauncher, "Launcher_Sand", new Color(.36f, .44f, .25f, 1f));
                    TintHardware(hardwareLauncher, "Launcher_Olive", new Color(.39f, .47f, .27f, 1f));
                }
            }
            else vehicleArt.Launcher(launcher.transform, tier, stage.Id, (Data.EquippedCosmetics & 4) != 0);
            model = art.Group("Rocket visuals", rocket.transform);
            bool hasHardwareRocket = stage.RocketModels != null && tier < stage.RocketModels.Length && stage.RocketModels[tier] != null;
            Transform nozzle;
            if (hasHardwareRocket)
            {
                GameObject hardwareRocket = Instantiate(stage.RocketModels[tier], model.transform, false);
                hardwareRocket.name = "Hardware rocket";
                if ((Data.EquippedCosmetics & 1) != 0)
                {
                    TintHardware(hardwareRocket, "Hull_Ivory", new Color(.64f, .80f, .94f, 1f));
                    TintHardware(hardwareRocket, "Hull_Orange", new Color(.30f, .52f, .72f, 1f));
                }
                nozzle = FindDeep(hardwareRocket.transform, "Nozzle anchor");
                if (nozzle == null) nozzle = model.transform;
            }
            else nozzle = vehicleArt.Rocket(model.transform, tier, (Data.EquippedCosmetics & 1) != 0, stage.Id);
            bool exhaustSkin = (Data.EquippedCosmetics & 2) != 0;
            effects.AttachExhaust(exhaust, nozzle, stage.Id, exhaustSkin);
            if (secondExhaust != null)
            {
                effects.AttachExhaust(secondExhaust, nozzle, stage.Id, exhaustSkin);
                exhaust.transform.localPosition = Vector3.left * .23f;
                secondExhaust.transform.localPosition = Vector3.right * .23f;
            }
            if (states.Current == GameState.Hangar) MeasureHangar();
        }

        private static Transform FindDeep(Transform root, string name)
        {
            if (root.name == name) return root;
            for (int i = 0; i < root.childCount; i++)
            {
                Transform hit = FindDeep(root.GetChild(i), name);
                if (hit != null) return hit;
            }
            return null;
        }

        private static void TintHardware(GameObject root, string materialName, Color tint)
        {
            MaterialPropertyBlock block = null;
            foreach (Renderer renderer in root.GetComponentsInChildren<Renderer>(true))
            {
                Material[] materials = renderer.sharedMaterials;
                for (int i = 0; i < materials.Length; i++)
                {
                    if (materials[i] == null || materials[i].name != materialName) continue;
                    block ??= new MaterialPropertyBlock();
                    // Per-material-index block so a second cosmetic tint on another slot does not overwrite the first.
                    renderer.GetPropertyBlock(block, i);
                    block.SetColor("_BaseColor", tint);
                    renderer.SetPropertyBlock(block, i);
                }
            }
        }

        private static void Remove(ref GameObject target)
        {
            if (target == null) return;
            target.SetActive(false);
            Destroy(target);
            target = null;
        }

        private void Park()
        {
            Time.timeScale = 1;
            shake = 0;
            ui.Countdown(0);
            rocket.gameObject.SetActive(true);
            rocket.Park(loader.Definition.LaunchPosition, Quaternion.Euler(-loader.Definition.LaunchPitch, 0, 0));
            rocketBody.Sleep();
            exhaust.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
            audio.SetEngine(false);
            if (secondExhaust != null) secondExhaust.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
            audio.SetStage(loader.Definition);
            effects.Clear();
            loader.World.ResetTarget();
            UpdateFlag();
            if (releaseMemory) ReleaseMemoryInHangar();
            MeasureHangar();
            CameraPose(Time.unscaledDeltaTime, true);
        }

        private void MeasureHangar()
        {
            GameObject subject = model != null ? model : rocket.gameObject;
            MeshRenderer[] renderers = subject.GetComponentsInChildren<MeshRenderer>();
            hangarFramed = renderers.Length > 0;
            if (!hangarFramed) return;
            Bounds bounds = renderers[0].bounds;
            for (int index = 1; index < renderers.Length; index++) bounds.Encapsulate(renderers[index].bounds);
            hangarFocus = bounds.center + Vector3.down * (bounds.extents.y * .35f);
            const float tanHalfFov = .4452f;
            float radius = bounds.extents.magnitude;
            float horizontalFit = radius / (tanHalfFov * view.aspect * .72f);
            hangarDistance = radius + Mathf.Max(horizontalFit, radius / (tanHalfFov * .48f));
        }

        private void UpdateFlag()
        {
            FlightRecord record = Data.Records[Data.CurrentStage];
            recordFlag.SetActive(record.HasCrash);
            recordFlag.transform.position = new Vector3(record.X, record.Y, record.Z) + Vector3.up * .1f;
        }

        public void Launch()
        {
            if (!states.Move(GameState.Countdown)) return;
            audio.Click();
            audio.LaunchServo();
            countdown = 1.75f;
            hudTimer = 0;
            lastFlightNotice = string.Empty;
            settlement = new FlightSettlement(Data, Data.CurrentStage);
            Vector3 target = loader.Definition.TargetPosition;
            Vector3 launch = loader.Definition.LaunchPosition;
            ui.ShowFlight();
            ui.Countdown(2);
            ui.FlightData(TargetRange.Remaining(launch.x, launch.y, launch.z, target.x, target.y, target.z),
                0, 1, target, view);
        }

        private void StartFlight()
        {
            if (!states.Move(GameState.Powered)) return;
            ui.Countdown(0);
            unscaledFlightTime = 0;
            rocket.Launch(loader.Definition, Data, 1, loader.World);
            effects.LaunchBurst(loader.Definition, exhaust.transform.position, quality.Emission);
            var emission = exhaust.emission;
            emission.rateOverTime = (secondExhaust == null ? 120 : 60) * quality.Emission;
            exhaust.Play();
            if (secondExhaust != null)
            {
                var secondEmission = secondExhaust.emission;
                secondEmission.rateOverTime = emission.rateOverTime;
                secondExhaust.Play();
            }
            audio.SetEngine(true);
        }

        private void HandleFuelDepleted()
        {
            if (!states.Move(GameState.Glide)) return;
            audio.SetEngine(false);
            exhaust.Stop();
            if (secondExhaust != null) secondExhaust.Stop();
        }

        private void HandleCoreCollected()
        {
            if (audio != null) audio.Pickup();
        }

        private void HandleImpact(Collider collider, Vector3 point)
        {
            bool victory = loader.World.IsTarget(collider);
            if (!states.Move(victory ? GameState.Victory : GameState.Impact)) return;
            impactPoint = point;
            int distance = victory ? loader.Definition.Distance : rocket.RewardableMeters;
            FlightResult reward = settlement.Finish(distance, victory, point.x, point.y, point.z, loader.World.CoreCollected);
            Persist();
            rocket.gameObject.SetActive(false);
            audio.SetEngine(false);
            audio.Impact(victory);
            int stageId = loader.Definition.Id;
            effects.Burst(point, victory, quality.Emission, stageId);
            string hitName = collider != null ? collider.gameObject.name : string.Empty;
            bool waterHit = hitName == "Open water" || hitName == "Lava basin";
            if (!victory && waterHit) effects.WaterSplash(point, quality.Emission, 13f + stageId * 2f);
            shake = victory ? 1.2f : .7f;
            if (victory)
            {
                effects.Destruction(loader.Definition, loader.Definition.TargetPosition, quality.Emission);
                loader.World.Target.gameObject.SetActive(false);
                loader.World.Debris.gameObject.SetActive(true);
                loader.World.Debris.localPosition = loader.Definition.TargetPosition;
                loader.World.Debris.localRotation = Quaternion.identity;
                Time.timeScale = .38f;
            }
            #if UNITY_ANDROID && !UNITY_EDITOR
            if (Data.Vibration) Handheld.Vibrate();
            #endif
            UpdateFlag();
            StartCoroutine(ShowReward(reward));
        }

        private IEnumerator ShowReward(FlightResult result)
        {
            float elapsed = 0;
            float duration = result.Victory ? 1.2f : .62f;
            Transform debris = loader.World.Debris;
            Vector3 start = debris.localPosition;
            while (elapsed < duration)
            {
                elapsed += Time.unscaledDeltaTime;
                if (result.Victory)
                {
                    float fraction = Mathf.Clamp01(elapsed / duration);
                    int stage = loader.Definition.Id;
                    float descent = stage == 0 ? 19 : stage == 1 ? 9 : stage == 2 ? 13 : 26;
                    debris.localPosition = start + Vector3.down * (descent * fraction);
                    debris.localRotation = Quaternion.Euler(stage == 1 ? 5 * fraction : 0, 0, (stage == 0 ? 16 : -7) * fraction);
                }
                yield return null;
            }
            Time.timeScale = 1;
            if (!states.Move(GameState.Reward)) yield break;
            if (result.AutoReturn)
            {
                lastFlightNotice = $"LAST FLIGHT   +${result.Total:N0}   \u00B7   {result.Distance:N0} m";
                ReturnToHangar();
            }
            else ui.Reward(result);
        }

        public void ReturnToHangar()
        {
            if (!states.Move(GameState.Hangar)) return;
            quality.Apply(Data, view, loader.World, sun, true);
            Park();
            ui.ShowHangar();
        }

        public void RetryFlight()
        {
            if (states.Current != GameState.Reward || loader.Busy) return;
            if (!states.Move(GameState.Hangar)) return;
            quality.Apply(Data, view, loader.World, sun, true);
            Park();
            Launch();
        }

        public void Pause()
        {
            if (!states.Move(GameState.Paused)) return;
            Time.timeScale = 0;
            ui.Joystick.Cancel();
            audio.SuspendEngine(true);
            ui.PauseModal();
        }

        public void Resume()
        {
            if (!states.Resume()) return;
            Time.timeScale = 1;
            audio.SuspendEngine(false);
            ui.HideModal();
        }

        public void BuyUpgrade(Upgrade type)
        {
            if (states.Current != GameState.Hangar || !Data.Buy(type)) return;
            Persist();
            audio.Click();
            BuildVisuals();
            ui.RefreshMenu();
        }

        public void Claim(int mission)
        {
            if (states.Current != GameState.Hangar || !Data.Claim(mission)) return;
            Persist();
            audio.Click();
            ui.RefreshMenu();
        }

        public void Equip(int cosmetic)
        {
            if (states.Current != GameState.Hangar || !Data.BuyOrEquipCosmetic(cosmetic)) return;
            Persist();
            audio.Click();
            BuildVisuals();
            ui.RefreshMenu();
        }

        public void ResetProgress()
        {
            if (states.Current != GameState.Hangar) return;
            Data = new CampaignData();
            lastFlightNotice = string.Empty;
            ApplySettings();
            ChangeStage(0);
        }

        public void ApplySettings() => ApplySettings(true);

        private void ApplySettings(bool persist)
        {
            audio.Configure(Data);
            quality.Apply(Data, view, loader.World, sun, true);
            if (ui != null) ui.Joystick.FixedAnchor = Data.FixedJoystick;
            if (loader.World != null) loader.World.SetGuidesVisible(Data.ShowGuides);
            if (persist) Persist();
        }

        private void HandleBack()
        {
            if (ui.ModalVisible)
            {
                ui.DismissModal();
                return;
            }
            GameState state = states.Current;
            if (state == GameState.Paused) { Resume(); return; }
            if (state == GameState.Reward) { ReturnToHangar(); return; }
            if (state == GameState.Hangar)
            {
                if (!ui.OnHangarTab) { ui.ShowHangar(); return; }
                Application.Quit();
                return;
            }
            if (state == GameState.Countdown || state == GameState.Powered || state == GameState.Glide) Pause();
        }

        private void Update()
        {
            ui.Resize();
            var keyboard = Keyboard.current;
            bool backPressed = keyboard != null && keyboard.escapeKey.wasPressedThisFrame;
#if ENABLE_LEGACY_INPUT_MANAGER
            if (!backPressed) backPressed = Input.GetKeyDown(KeyCode.Escape);
#endif
            if (backPressed) HandleBack();

            GameState state = states.Current;
            if (state == GameState.Countdown)
            {
                countdown -= Time.deltaTime;
                if (countdown <= 0) StartFlight();
                else ui.Countdown(Mathf.CeilToInt(countdown));
            }
            if (state != GameState.Powered && state != GameState.Glide) return;
            unscaledFlightTime += Time.unscaledDeltaTime;
            Vector2 keys = Vector2.zero;
            if (keyboard != null)
            {
                keys.x = (keyboard.dKey.isPressed || keyboard.rightArrowKey.isPressed ? 1 : 0) -
                    (keyboard.aKey.isPressed || keyboard.leftArrowKey.isPressed ? 1 : 0);
                keys.y = (keyboard.wKey.isPressed || keyboard.upArrowKey.isPressed ? 1 : 0) -
                    (keyboard.sKey.isPressed || keyboard.downArrowKey.isPressed ? 1 : 0);
            }
            rocket.Steering = Vector2.ClampMagnitude(ui.Joystick.Value + keys, 1);
            hudTimer -= Time.unscaledDeltaTime;
            if (hudTimer <= 0)
            {
                hudTimer = .125f;
                Vector3 target = loader.Definition.TargetPosition;
                Vector3 position = rocket.transform.position;
                float remaining = TargetRange.Remaining(position.x, position.y, position.z, target.x, target.y, target.z);
                ui.FlightData(remaining, rocket.RewardableMeters, rocket.FuelFraction, target, view,
                    loader.World.CoreCollected);
                audio.SetSpeed(rocket.Velocity.magnitude);
            }
            if (unscaledFlightTime > 1) quality.RecordFrame(Time.unscaledDeltaTime);
        }

        private void LateUpdate()
        {
            if (rocket == null || states.Current == GameState.Paused) return;
            CameraPose(Time.unscaledDeltaTime, false);
        }

        private void CameraPose(float frameTime, bool instant)
        {
            Vector3 pos = rocket.transform.position;
            Vector3 look;
            Vector3 desired;
            float fov;
            GameState state = states.Current;
            if (state == GameState.Hangar || state == GameState.Countdown)
            {
                float blend = state == GameState.Countdown ? Mathf.Clamp01((1.75f - countdown) / 1.55f) : 0;
                float pitch = Mathf.Abs(Mathf.DeltaAngle(0f, rocket.transform.eulerAngles.x));
                bool steep = pitch > 45;
                if (hangarFramed)
                {
                    Vector3 angle = steep ? new Vector3(-.82f, .32f, -.48f) : new Vector3(-.84f, .30f, -.43f);
                    Vector3 hero = hangarFocus + angle.normalized * hangarDistance;
                    Vector3 countdownPosition = steep ? new Vector3(0, 2.5f, -22) : new Vector3(0, 6.8f, -17);
                    desired = Vector3.Lerp(hero, pos + countdownPosition, blend);
                    look = Vector3.Lerp(hangarFocus, pos + Vector3.forward * 35, blend * blend * blend);
                }
                else
                {
                    desired = Vector3.Lerp(pos + new Vector3(-16, 8.5f, -15), pos + new Vector3(0, 6.8f, -17), blend);
                    look = Vector3.Lerp(pos + Vector3.down * .3f, pos + Vector3.forward * 35, blend);
                }
                fov = Mathf.Lerp(48, 57, blend);
            }
            else if (state == GameState.Impact || state == GameState.Victory || state == GameState.Reward)
            {
                desired = impactPoint + new Vector3(-26, 18, -38);
                look = impactPoint + Vector3.up * 2;
                fov = 54;
            }
            else
            {
                Vector3 direction = Quaternion.Euler(0, rocket.transform.eulerAngles.y, 0) * Vector3.forward;
                desired = pos - direction * 17 + Vector3.up * 6.2f;
                look = pos + direction * 32 + Vector3.up * 2.8f;
                fov = 56 + Mathf.Min(13, rocket.Velocity.magnitude * .07f);
            }
            Vector3 obstruction = desired - pos;
            if (Physics.SphereCast(pos + Vector3.up, .45f, obstruction.normalized, out RaycastHit hit,
                obstruction.magnitude, 1, QueryTriggerInteraction.Ignore) &&
                (stageActors == null || !hit.transform.IsChildOf(stageActors.transform)))
                desired = pos + Vector3.up + obstruction.normalized * Mathf.Max(1.7f, hit.distance - .65f);
            if (instant) cameraVelocity = Vector3.zero;
            Transform rig = view.transform;
            rig.position = instant ? desired : Vector3.SmoothDamp(rig.position, desired, ref cameraVelocity, .20f, Mathf.Infinity, frameTime);
            shake = Mathf.MoveTowards(shake, 0, frameTime * 1.8f);
            if (shake > 0) rig.position += Random.insideUnitSphere * shake * frameTime * 18;
            Vector3 viewDirection = look - rig.position;
            if (viewDirection.sqrMagnitude > 0.01f)
            {
                Quaternion rotation = Quaternion.LookRotation(viewDirection, Vector3.up);
                rig.rotation = instant ? rotation : Quaternion.Slerp(rig.rotation, rotation, 1 - Mathf.Exp(-frameTime * 9));
            }
            view.fieldOfView = instant ? fov : Mathf.Lerp(view.fieldOfView, fov, 1 - Mathf.Exp(-frameTime * 5));
        }

        private void Persist() => dirty = !saves.Write(Data);

        private void OnLowMemory()
        {
            releaseMemory = true;
            if (states.Current == GameState.Hangar) ReleaseMemoryInHangar();
        }

        private void ReleaseMemoryInHangar()
        {
            releaseMemory = false;
            effects.Clear();
            if (loader.World != null) loader.World.Details.gameObject.SetActive(false);
            Resources.UnloadUnusedAssets();
        }

        private void OnApplicationPause(bool paused)
        {
            if (!paused || ui == null) return;
            Pause();
            if (dirty) Persist();
        }

        private void OnApplicationFocus(bool focused)
        {
            if (focused || ui == null) return;
            Pause();
        }

        private void OnApplicationQuit()
        {
            Time.timeScale = 1;
            if (dirty && saves != null) Persist();
        }

        private void OnDestroy()
        {
            Application.lowMemory -= OnLowMemory;
            Time.timeScale = 1;
            effects?.Dispose();
            vehicleArt?.Dispose();
            art?.Dispose();
            if (arcadeProfile != null) Destroy(arcadeProfile);
        }
    }
}
