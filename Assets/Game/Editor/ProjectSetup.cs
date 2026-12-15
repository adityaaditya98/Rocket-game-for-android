using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using TMPro;
using UnityEditor;
using UnityEditor.AddressableAssets;
using UnityEditor.AddressableAssets.Build;
using UnityEditor.AddressableAssets.Settings;
using UnityEditor.AddressableAssets.Settings.GroupSchemas;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEditor.SceneManagement;
using UnityEditor.TestTools.TestRunner.Api;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEngine.SceneManagement;
using Object = UnityEngine.Object;

namespace RocketGame.Editor
{
    public static class ProjectSetup
    {
        private const string Game = "Assets/Game";
        private const string Core = Game + "/GeneratedCore";
        private const string Levels = Game + "/Levels";
        private const string Bootstrap = Game + "/Bootstrap/Scene_Bootstrap.unity";
        private const string BuildDir = "Builds/Android";
        private static readonly string[] Ids = { "Stage01_DesertOutpost", "Stage02_ArcticHarbor", "Stage03_VolcanicCanyon", "Stage04_MegapolisAtoll" };
        private static readonly string[] Names = { "Desert Outpost", "Arctic Harbor", "Volcanic Canyon", "Megapolis Atoll" };
        private static readonly string[] Targets = { "Coastal Command Ship", "Icebound Fortress", "Magma Stronghold", "Offshore Command Citadel" };
        private static readonly int[] Distances = { 1200, 2500, 4500, 7000 };
        private static readonly Color[] Sky = { Hex("27A9E7"), Hex("82BCDD"), Hex("E69A70"), Hex("60B0D7") };
        private static readonly Color[] Water = { Hex("0A98AB"), Hex("246F8F"), Hex("E24C19"), Hex("257DAB") };
        private static readonly Color[] Earth = { Hex("C87942"), Hex("9ED4E6"), Hex("382E3D"), Hex("748A88") };
        private static readonly Color[] Accent = { Hex("E5B265"), Hex("E1F4F7"), Hex("724E48"), Hex("AFC2B5") };
        private static readonly Color[] Structure = { Hex("38595C"), Hex("57758B"), Hex("60404B"), Hex("396175") };

        [MenuItem("Rocket Game/Initialize Project")]
        public static void Initialize()
        {
            if (!EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo()) return;
            WithTextResources(InitializeReady);
        }

        public static void InitializeBatch() => WithTextResources(InitializeReady, true);

        private static void InitializeReady()
        {
            GenerateAllAssetsReady();
            ConfigureAndroid();
            Validate();
            if (!Application.isBatchMode) EditorSceneManager.OpenScene(Bootstrap);
        }

        [MenuItem("Rocket Game/Generate All Assets")]
        public static void GenerateAllAssets() => WithTextResources(GenerateAllAssetsReady);

        private static void GenerateAllAssetsReady()
        {
            ConfigureUrp();
            GenerateStages();
            GenerateRocketVariants();
            GenerateUIReady();
            ConfigureAddressables();
            AssetDatabase.SaveAssets();
            CleanupGeneratedAssets();
        }

        [MenuItem("Rocket Game/Generate Stage Presentation")]
        public static void GenerateStagePresentation()
        {
            GenerateStages();
            GenerateRocketVariants();
            AssetDatabase.SaveAssets();
            CleanupGeneratedAssets();
            AssetDatabase.Refresh();
            for (int stage = 0; stage < Ids.Length; stage++)
                DrawThumbnail(Core + "/Thumbnails/" + Ids[stage] + ".png", stage);
            AssetDatabase.SaveAssets();
            Validate();
        }

        /// <summary>
        /// Removes stale Generated_* materials and meshes left behind by older generator runs. Only assets that are
        /// not referenced by the current stage scenes/configs/prefabs or the generated vehicle prefabs are deleted.
        /// </summary>
        private static void CleanupGeneratedAssets()
        {
            var keep = new HashSet<string>(StringComparer.Ordinal);
            for (int i = 0; i < Ids.Length; i++)
            {
                string folder = Levels + "/" + Ids[i];
                foreach (string root in new[] { ScenePath(i), ConfigPath(i), folder + "/Prefabs/Generated_Environment.prefab" })
                foreach (string dependency in AssetDatabase.GetDependencies(root, true))
                    keep.Add(dependency);
                CleanupFolder(folder, keep);
            }

            string vehicles = Core + "/Vehicles";
            if (Directory.Exists(vehicles + "/Prefabs"))
                foreach (string prefab in Directory.GetFiles(vehicles + "/Prefabs", "*.prefab"))
                foreach (string dependency in AssetDatabase.GetDependencies(prefab.Replace('\\', '/'), true))
                    keep.Add(dependency);
            CleanupFolder(vehicles, keep);
            AssetDatabase.SaveAssets();
        }

        private static void CleanupFolder(string folder, HashSet<string> keep)
        {
            if (Directory.Exists(folder + "/Materials"))
                foreach (string file in Directory.GetFiles(folder + "/Materials", "Generated_*.mat"))
                {
                    string path = file.Replace('\\', '/');
                    if (!keep.Contains(path)) AssetDatabase.DeleteAsset(path);
                }
            if (Directory.Exists(folder + "/Meshes"))
                foreach (string file in Directory.GetFiles(folder + "/Meshes", "Generated_*.asset"))
                {
                    string path = file.Replace('\\', '/');
                    if (!keep.Contains(path)) AssetDatabase.DeleteAsset(path);
                }
        }

        [MenuItem("Rocket Game/Generate All Stages")]
        public static void GenerateStages()
        {
            var shader = Shader.Find("Universal Render Pipeline/Lit");
            if (shader == null) throw new InvalidOperationException("URP/Lit shader could not be located.");
            Shader sky = Shader.Find("Rocket Game/Stage Gradient");
            if (sky == null) throw new InvalidOperationException("Missing stage gradient shader.");
            for (int i = 0; i < Ids.Length; i++)
            {
                string folder = Levels + "/" + Ids[i];
                Folders(folder + "/Meshes");
                Folders(folder + "/Materials");
                Folders(folder + "/Textures");
                Folders(folder + "/VFX");
                Folders(folder + "/Audio");
                Folders(folder + "/Prefabs");
                bool createDefaults = AssetDatabase.LoadAssetAtPath<StageDefinition>(ConfigPath(i)) == null;
                StageDefinition config = Asset<StageDefinition>(ConfigPath(i));
                config.Id = i;
                if (createDefaults)
                {
                    config.Distance = Distances[i];
                    config.LaunchPosition = new Vector3(0, i == 1 ? 9 : 12, 0);
                    config.LaunchPitch = i == 1 ? 82 : 18;
                    config.TargetHeight = i == 0 ? 18 : 24;
                    config.StartingSpeed = 27 + i * 18;
                    config.MaxSpeed = new[] { 78f, 127f, 172f, 211f }[i];
                    config.FuelSeconds = new[] { 9f, 11.5f, 14.5f, 18f }[i];
                    config.Thrust = 44 + i * 18;
                    config.SteeringDegrees = 60;
                    config.Gravity = 12 + i;
                }
                if (createDefaults || HasUnsetPalette(config))
                {
                    config.Sky = Sky[i];
                    config.Water = Water[i];
                    config.Terrain = Earth[i];
                    config.TerrainAccent = Accent[i];
                    config.Structure = Structure[i];
                    config.LightColor = i == 1 ? Hex("E3F2FF") : Hex("FFF2DA");
                }
                Material gradient = CreateSkyMaterial(i, sky, Names[i] + " sky");
                string skyPath = i == 0 ? "DesertSky.mat" : "StageSky.mat";
                config.Skybox = Put(gradient, folder + "/Materials/" + skyPath);
                Object.DestroyImmediate(gradient);
                StageAudioAssets.Generate(folder + "/Audio", config);
                EditorUtility.SetDirty(config);
                AssetDatabase.SaveAssetIfDirty(config);

                Scene scene = OpenForGeneration(ScenePath(i), out bool closeAfter);
                try
                {
                    string generatedName = "Generated " + Names[i];
                    GameObject root = scene.GetRootGameObjects().FirstOrDefault(candidate =>
                        candidate.name == generatedName && candidate.TryGetComponent<StageWorld>(out _));
                    if (root != null) Object.DestroyImmediate(root);
                    root = new GameObject(generatedName);
                    SceneManager.MoveGameObjectToScene(root, scene);
                    StageArt.Populate(config, root.transform, shader);
                    PersistMeshes(root, folder, "HardCutV3");
                    PrefabUtility.SaveAsPrefabAsset(root, folder + "/Prefabs/Generated_Environment.prefab");
                    if (!EditorSceneManager.SaveScene(scene, ScenePath(i)))
                        throw new InvalidOperationException("Could not save " + ScenePath(i));
                }
                finally { if (closeAfter) EditorSceneManager.CloseScene(scene, true); }
            }
            AssetDatabase.SaveAssets();
        }

        [MenuItem("Rocket Game/Generate Rocket Variants")]
        public static void GenerateRocketVariants()
        {
            string folder = Core + "/Vehicles";
            Folders(folder + "/Prefabs");
            var art = new ArcadeArt(Shader.Find("Universal Render Pipeline/Lit"));
            string[] rocketNames = { "DuneRunner", "FrostPike", "CinderHauler", "SkylineDart" };
            for (int tier = 0; tier < 4; tier++)
            {
                for (int stage = 0; stage < rocketNames.Length; stage++)
                {
                    Generate(rocketNames[stage] + "_" + (tier + 1), root => art.Rocket(root, tier, false, stage));
                    Generate(rocketNames[stage] + "_Launcher_" + (tier + 1), root => art.Launcher(root, tier, stage, false));
                }
                Generate("Launcher_" + (tier + 1), root => art.Launcher(root, tier, false, false));
            }
            Generate("Launcher_Arctic", root => art.Launcher(root, 0, true, false));
            AssetDatabase.SaveAssets();

            void Generate(string name, Action<Transform> populate)
            {
                var root = new GameObject(name);
                try
                {
                    populate(root.transform);
                    PersistMeshes(root, folder, name);
                    PrefabUtility.SaveAsPrefabAsset(root, folder + "/Prefabs/" + name + ".prefab");
                }
                finally { Object.DestroyImmediate(root); }
            }
        }

        [MenuItem("Rocket Game/Generate UI")]
        public static void GenerateUI() => WithTextResources(GenerateUIReady);

        private static void GenerateUIReady()
        {
            Folders(Core + "/Thumbnails");
            var catalog = Asset<StageCatalog>(Core + "/StageCatalog.asset");
            catalog.Stages = new StageCatalog.Entry[Ids.Length];
            for (int i = 0; i < Ids.Length; i++)
            {
                string path = Core + "/Thumbnails/" + Ids[i] + ".png";
                DrawThumbnail(path, i);
                catalog.Stages[i] = new StageCatalog.Entry
                {
                    Id = Ids[i], Name = Names[i], Target = Targets[i], Accent = Accent[i],
                    Thumbnail = AssetDatabase.LoadAllAssetsAtPath(path).OfType<Sprite>().FirstOrDefault()
                };
            }
            EditorUtility.SetDirty(catalog);
            CreateBootstrap(catalog);
            AssetDatabase.SaveAssets();
        }

        private static void CreateBootstrap(StageCatalog catalog)
        {
            Folders(Game + "/Bootstrap");
            TMP_FontAsset font = AssetDatabase.LoadAssetAtPath<TMP_FontAsset>(FontPath);
            Scene scene = OpenForGeneration(Bootstrap, out bool closeAfter);
            try
            {
                GameObject root = scene.GetRootGameObjects().FirstOrDefault(candidate => candidate.TryGetComponent<GameBootstrap>(out _));
                if (root == null)
                {
                    root = new GameObject("Rocket Game Bootstrap");
                    SceneManager.MoveGameObjectToScene(root, scene);
                    root.AddComponent<GameBootstrap>();
                }
                var data = new SerializedObject(root.GetComponent<GameBootstrap>());
                data.FindProperty("catalog").objectReferenceValue = catalog;
                data.FindProperty("lit").objectReferenceValue = Shader.Find("Universal Render Pipeline/Lit");
                data.FindProperty("unlit").objectReferenceValue = Shader.Find("Universal Render Pipeline/Particles/Unlit");
                data.FindProperty("uiFont").objectReferenceValue = font;
                data.ApplyModifiedPropertiesWithoutUndo();
                if (!EditorSceneManager.SaveScene(scene, Bootstrap)) throw new IOException("Failed to save bootstrap scene.");
            }
            finally { EditorSceneManager.CloseScene(scene, true); }

            var scenes = EditorBuildSettings.scenes.Where(sceneEntry => sceneEntry.path != Bootstrap).ToList();
            scenes.Insert(0, new EditorBuildSettingsScene(Bootstrap, true));
            EditorBuildSettings.scenes = scenes.ToArray();
        }

        private static Scene OpenForGeneration(string path, out bool closeAfter)
        {
            Scene opened = SceneManager.GetSceneByPath(path);
            closeAfter = !opened.IsValid() || !opened.isLoaded;
            if (!closeAfter) return opened;

            bool existing = AssetDatabase.LoadAssetAtPath<SceneAsset>(path) != null;
            Scene active = SceneManager.GetActiveScene();
            if (SceneManager.sceneCount == 1 && string.IsNullOrEmpty(active.path))
            {
                if (active.isDirty && !Application.isBatchMode && !EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo())
                    throw new OperationCanceledException("Scene generation was canceled.");
                closeAfter = false;
                return existing
                    ? EditorSceneManager.OpenScene(path, OpenSceneMode.Single)
                    : EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            }
            return existing
                ? EditorSceneManager.OpenScene(path, OpenSceneMode.Additive)
                : EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Additive);
        }

        private const string FontPath = "Assets/TextMesh Pro/Resources/Fonts & Materials/LiberationSans SDF.asset";

        private static void WithTextResources(Action generate, bool exitAfter = false)
        {
            if (AssetDatabase.LoadAssetAtPath<TMP_FontAsset>(FontPath) != null)
            {
                RunGeneration();
                return;
            }

            var package = UnityEditor.PackageManager.PackageInfo.GetAllRegisteredPackages()
                .FirstOrDefault(item => item.name == "com.unity.ugui");
            string resources = package == null ? null :
                Path.Combine(package.resolvedPath, "Package Resources", "TMP Essential Resources.unitypackage");
            if (resources == null || !File.Exists(resources))
            {
                Fail(new FileNotFoundException("TextMesh Pro Essential Resources could not be located in the installed uGUI package."));
                return;
            }

            double deadline = EditorApplication.timeSinceStartup + 120;
            EditorApplication.update += WaitForTextResources;
            try { AssetDatabase.ImportPackage(resources, false); }
            catch (Exception exception)
            {
                EditorApplication.update -= WaitForTextResources;
                Fail(exception);
            }

            void WaitForTextResources()
            {
                if (AssetDatabase.LoadAssetAtPath<TMP_FontAsset>(FontPath) != null)
                {
                    EditorApplication.update -= WaitForTextResources;
                    RunGeneration();
                }
                else if (EditorApplication.timeSinceStartup >= deadline)
                {
                    EditorApplication.update -= WaitForTextResources;
                    Fail(new TimeoutException("TextMesh Pro Essential Resources did not finish importing."));
                }
            }

            void RunGeneration()
            {
                try
                {
                    generate();
                    if (exitAfter) EditorApplication.Exit(0);
                }
                catch (Exception exception) { Fail(exception); }
            }

            void Fail(Exception exception)
            {
                Debug.LogException(exception);
                if (exitAfter) EditorApplication.Exit(1);
            }
        }

        private static void ConfigureUrp()
        {
            Folders(Core);
            const string rendererPath = Core + "/ArcadeRenderer.asset";
            const string pipelinePath = Core + "/ArcadePipeline.asset";
            var renderer = Asset<UniversalRendererData>(rendererPath);
            var pipeline = AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>(pipelinePath);
            if (pipeline == null)
            {
                pipeline = UniversalRenderPipelineAsset.Create(renderer);
                AssetDatabase.CreateAsset(pipeline, pipelinePath);
            }
            pipeline.useSRPBatcher = true;
            pipeline.shadowDistance = 180;
            GraphicsSettings.defaultRenderPipeline = pipeline;
            EditorUtility.SetDirty(pipeline);
        }

        [MenuItem("Rocket Game/Configure Addressables")]
        public static void ConfigureAddressables()
        {
            AddressableAssetSettings settings = AddressableAssetSettingsDefaultObject.GetSettings(true);
            if (settings == null) throw new InvalidOperationException("Unity could not initialize Addressables.");
            Group(settings, "Core_Shared");
            for (int i = 0; i < Ids.Length; i++)
            {
                AddressableAssetGroup group = Group(settings, Ids[i]);
                Entry(settings, group, ScenePath(i), Ids[i] + "/scene");
                Entry(settings, group, ConfigPath(i), Ids[i] + "/config");
            }
            EditorUtility.SetDirty(settings);
            AssetDatabase.SaveAssets();
        }

        private static AddressableAssetGroup Group(AddressableAssetSettings settings, string name)
        {
            var group = settings.FindGroup(name);
            if (group == null)
                group = settings.CreateGroup(name, false, false, true, null, typeof(BundledAssetGroupSchema), typeof(ContentUpdateGroupSchema));
            var schema = group.GetSchema<BundledAssetGroupSchema>();
            schema.BundleMode = BundledAssetGroupSchema.BundlePackingMode.PackTogether;
            schema.BuildPath.SetVariableByName(settings, AddressableAssetSettings.kLocalBuildPath);
            schema.LoadPath.SetVariableByName(settings, AddressableAssetSettings.kLocalLoadPath);
            EditorUtility.SetDirty(schema);
            return group;
        }

        private static void Entry(AddressableAssetSettings settings, AddressableAssetGroup group, string path, string address)
        {
            string guid = AssetDatabase.AssetPathToGUID(path);
            if (string.IsNullOrEmpty(guid)) throw new InvalidOperationException("Missing asset " + path);
            settings.CreateOrMoveEntry(guid, group).address = address;
        }

        [MenuItem("Rocket Game/Configure Android")]
        public static void ConfigureAndroid()
        {
            if (string.IsNullOrWhiteSpace(PlayerSettings.companyName) || PlayerSettings.companyName == "DefaultCompany")
            {
                PlayerSettings.companyName = "Rocket Arcade";
                PlayerSettings.productName = "Rocket Arcade";
                PlayerSettings.bundleVersion = "0.1.0";
            }
            PlayerSettings.defaultInterfaceOrientation = UIOrientation.Portrait;
            PlayerSettings.SetScriptingBackend(NamedBuildTarget.Android, ScriptingImplementation.IL2CPP);
            PlayerSettings.SetManagedStrippingLevel(NamedBuildTarget.Android, ManagedStrippingLevel.Medium);
            PlayerSettings.Android.targetArchitectures = AndroidArchitecture.ARM64;
            PlayerSettings.Android.minSdkVersion = AndroidSdkVersions.AndroidApiLevel26;
            PlayerSettings.Android.targetSdkVersion = (AndroidSdkVersions)36;
            string packageId = PlayerSettings.GetApplicationIdentifier(NamedBuildTarget.Android);
            if (string.IsNullOrWhiteSpace(packageId) || packageId.StartsWith("com.DefaultCompany.", StringComparison.OrdinalIgnoreCase))
                PlayerSettings.SetApplicationIdentifier(NamedBuildTarget.Android, "com.rocketarcade.game");
            PlayerSettings.Android.textureCompressionFormats = new[] { TextureCompressionFormat.ETC2, TextureCompressionFormat.ASTC };
            PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android, false);
            PlayerSettings.SetGraphicsAPIs(BuildTarget.Android, new[] { GraphicsDeviceType.Vulkan, GraphicsDeviceType.OpenGLES3 });
            Folders(Core);
            string icon = Core + "/AppIcon.png";
            DrawThumbnail(icon, -1);
            var texture = AssetDatabase.LoadAssetAtPath<Texture2D>(icon);
            int[] iconSizes = PlayerSettings.GetIconSizesForTargetGroup(BuildTargetGroup.Android);
            if (texture != null && iconSizes.Length > 0)
                PlayerSettings.SetIconsForTargetGroup(BuildTargetGroup.Android, iconSizes.Select(_ => texture).ToArray());
            foreach (Object asset in AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/ProjectSettings.asset"))
            {
                var serialized = new SerializedObject(asset);
                var input = serialized.FindProperty("activeInputHandler");
                if (input != null)
                {
                    input.intValue = 2;
                    serialized.ApplyModifiedPropertiesWithoutUndo();
                    break;
                }
            }
            AssetDatabase.SaveAssets();
        }

        [MenuItem("Rocket Game/Validate Project")]
        public static void Validate()
        {
            List<string> errors = new List<string>();
            var settings = AddressableAssetSettingsDefaultObject.Settings;
            if (settings == null) errors.Add("Addressables settings are missing.");
            for (int i = 0; i < Ids.Length; i++)
            {
                string folder = Levels + "/" + Ids[i] + "/";
                CheckDependencies(ScenePath(i), folder);
                CheckDependencies(ConfigPath(i), folder);
                StageDefinition config = AssetDatabase.LoadAssetAtPath<StageDefinition>(ConfigPath(i));
                if (config != null && HasUnsetPalette(config))
                    errors.Add(Names[i] + " has an unset color palette. Run Generate All Stages.");
                CheckDependencies(folder + "Prefabs/Generated_Environment.prefab", folder);
                if (settings == null) continue;
                var group = settings.FindGroup(Ids[i]);
                if (group == null) errors.Add("Missing Addressables group " + Ids[i]);
                else if (!group.entries.Any(entry => entry.address == Ids[i] + "/scene") ||
                    !group.entries.Any(entry => entry.address == Ids[i] + "/config"))
                    errors.Add("Missing Addressables entries for " + Ids[i]);
            }
            CheckDependencies(Core + "/StageCatalog.asset", null);
            StageCatalog catalog = AssetDatabase.LoadAssetAtPath<StageCatalog>(Core + "/StageCatalog.asset");
            if (catalog != null && (catalog.Stages == null || catalog.Stages.Length != Ids.Length ||
                catalog.Stages.Any(stage => stage.Thumbnail == null)))
                errors.Add("The stage catalog is missing a map thumbnail. Run Generate UI.");
            CheckDependencies(Bootstrap, null);
            if (errors.Count > 0) throw new InvalidOperationException(string.Join("\n", errors));
            Debug.Log("Rocket Game: stage dependency and Addressables validation passed.");

            void CheckDependencies(string asset, string allowedFolder)
            {
                if (string.IsNullOrEmpty(AssetDatabase.AssetPathToGUID(asset)))
                {
                    errors.Add("Missing " + asset);
                    return;
                }
                foreach (string dependency in AssetDatabase.GetDependencies(asset, true))
                    if (dependency.StartsWith(Levels + "/", StringComparison.Ordinal) &&
                        (allowedFolder == null || !dependency.StartsWith(allowedFolder, StringComparison.Ordinal)))
                        errors.Add(asset + " depends on " + dependency);
            }
        }

        [MenuItem("Rocket Game/Run Tests")]
        public static void RunTests()
        {
            var runner = ScriptableObject.CreateInstance<TestRunnerApi>();
            runner.Execute(new ExecutionSettings(new Filter { testMode = TestMode.EditMode }, new Filter { testMode = TestMode.PlayMode }));
        }

        [MenuItem("Rocket Game/Build Android APK")]
        public static void BuildApk() => Build(false);

        [MenuItem("Rocket Game/Build Android AAB")]
        public static void BuildBundle() => Build(true);

        private static void Build(bool bundle)
        {
            if (!BuildPipeline.IsBuildTargetSupported(BuildTargetGroup.Android, BuildTarget.Android))
                throw new InvalidOperationException("Install Android Build Support, SDK/NDK Tools and OpenJDK for this Unity Editor.");
            if (EditorUserBuildSettings.activeBuildTarget != BuildTarget.Android)
                throw new InvalidOperationException("Switch the active build profile to Android, or pass -buildTarget Android in batch mode.");
            ConfigureAndroid();
            Validate();
            AddressableAssetSettings.BuildPlayerContent(out AddressablesPlayerBuildResult addresses);
            if (!string.IsNullOrEmpty(addresses.Error)) throw new InvalidOperationException(addresses.Error);
            Directory.CreateDirectory(BuildDir);
            string path = BuildDir + (bundle ? "/RocketGame-Release.aab" : "/RocketGame-Development.apk");
            bool previous = EditorUserBuildSettings.buildAppBundle;
            try
            {
                EditorUserBuildSettings.buildAppBundle = bundle;
                BuildReport report = BuildPipeline.BuildPlayer(new BuildPlayerOptions
                {
                    scenes = new[] { Bootstrap }, target = BuildTarget.Android, locationPathName = path,
                    options = (bundle ? BuildOptions.None : BuildOptions.Development) |
                        (Environment.GetEnvironmentVariable("ROCKET_ARCADE_CLEAN_BUILD") == "1" ? BuildOptions.CleanBuildCache : BuildOptions.None)
                });
                File.WriteAllText(BuildDir + (bundle ? "/aab-report.txt" : "/apk-report.txt"),
                    report.summary.result + "\n" + report.summary.totalSize + " bytes\n" + report.summary.totalErrors + " errors");
                if (report.summary.result != BuildResult.Succeeded) throw new InvalidOperationException("Android build failed. See the Unity build log.");
                Debug.Log("Android build saved at " + path);
            }
            finally { EditorUserBuildSettings.buildAppBundle = previous; }
        }

        private static void PersistMeshes(GameObject root, string folder, string prefix = "World")
        {
            Folders(folder + "/Meshes");
            Folders(folder + "/Materials");
            var stored = new Dictionary<Mesh, Mesh>();
            int index = 0;
            foreach (var filter in root.GetComponentsInChildren<MeshFilter>(true))
            {
                Mesh mesh = filter.sharedMesh;
                if (mesh == null || AssetDatabase.Contains(mesh) || mesh.name == "Cube") continue;
                if (!stored.TryGetValue(mesh, out Mesh original))
                {
                    original = Put(mesh, folder + "/Meshes/Generated_" + prefix + "_" + (index++).ToString("D3") + ".asset");
                    stored.Add(mesh, original);
                }
                filter.sharedMesh = original;
                if (filter.TryGetComponent(out MeshCollider collision)) collision.sharedMesh = original;
            }
            foreach (var renderer in root.GetComponentsInChildren<MeshRenderer>(true))
            {
                Material material = renderer.sharedMaterial;
                if (material == null || AssetDatabase.Contains(material)) continue;
                Material saved = Put(material, folder + "/Materials/Generated_" + material.name + ".mat");
                // CopySerialized over an existing material asset can drop enabled shader keywords
                // (emission toggle, lava shader feature, ...). Merge the source keywords explicitly.
                string[] sourceKeywords = material.shaderKeywords;
                if (sourceKeywords != null && sourceKeywords.Length > 0)
                {
                    var merged = new HashSet<string>(saved.shaderKeywords ?? System.Array.Empty<string>());
                    foreach (string keyword in sourceKeywords) merged.Add(keyword);
                    saved.shaderKeywords = new List<string>(merged).ToArray();
                    EditorUtility.SetDirty(saved);
                }
                renderer.sharedMaterial = saved;
            }
        }

        private static T Put<T>(T incoming, string path) where T : Object
        {
            var asset = AssetDatabase.LoadAssetAtPath<T>(path);
            if (asset == null)
            {
                var copy = Object.Instantiate(incoming);
                copy.name = incoming.name;
                AssetDatabase.CreateAsset(copy, path);
                return copy;
            }
            EditorUtility.CopySerialized(incoming, asset);
            return asset;
        }

        private static T Asset<T>(string path) where T : ScriptableObject
        {
            Folders(Path.GetDirectoryName(path).Replace('\\', '/'));
            var existing = AssetDatabase.LoadAssetAtPath<T>(path);
            if (existing != null) return existing;
            var asset = ScriptableObject.CreateInstance<T>();
            AssetDatabase.CreateAsset(asset, path);
            return asset;
        }

        private static void Folders(string path)
        {
            string[] names = path.Split('/');
            string folder = names[0];
            for (int i = 1; i < names.Length; i++)
            {
                string next = folder + "/" + names[i];
                if (!AssetDatabase.IsValidFolder(next)) AssetDatabase.CreateFolder(folder, names[i]);
                folder = next;
            }
        }

        // Batch-mode entry point: open a saved scene first so HardCutPreview can create its additive
        // preview rig without hitting Unity's "untitled scene unsaved" limitation.
        public static void CaptureStagePreviewsBatch()
        {
            if (EditorSceneManager.GetActiveScene().path != Bootstrap)
                EditorSceneManager.OpenScene(Bootstrap, OpenSceneMode.Single);
            CaptureStagePreviews();
        }

        [MenuItem("Rocket Game/Capture Hard Cut Stage Previews")]
        public static void CaptureStagePreviews()
        {
            if (SystemInfo.graphicsDeviceType == GraphicsDeviceType.Null)
                throw new InvalidOperationException("A graphics device is required to capture stage previews.");
            for (int stage = 0; stage < Ids.Length; stage++)
                DrawThumbnail(Core + "/Thumbnails/" + Ids[stage] + ".png", stage);
            AssetDatabase.SaveAssets();
            Validate();
        }

        private static void DrawThumbnail(string path, int stage)
        {
            if (stage >= 0)
            {
                string[] names = { "DuneRunner", "FrostPike", "CinderHauler", "SkylineDart" };
                if (SystemInfo.graphicsDeviceType != GraphicsDeviceType.Null)
                {
                    var definition = AssetDatabase.LoadAssetAtPath<StageDefinition>(ConfigPath(stage));
                    string rocket = Core + "/Vehicles/Prefabs/" + names[stage] + "_4.prefab";
                    string environment = Levels + "/" + Ids[stage] + "/Prefabs/Generated_Environment.prefab";
                    byte[] image = HardCutPreview.Render(definition, environment, rocket);
                    Directory.CreateDirectory("docs/previews");
                    File.WriteAllBytes("docs/previews/" + Ids[stage] + ".png", image);
                    File.WriteAllBytes(path, image);
                    ImportThumbnail(path);
                    return;
                }
                if (File.Exists("docs/previews/" + Ids[stage] + ".png"))
                {
                    File.Copy("docs/previews/" + Ids[stage] + ".png", path, true);
                    ImportThumbnail(path);
                    return;
                }
            }
            int width = stage < 0 ? 256 : 320, height = stage < 0 ? 256 : 160;
            var texture = new Texture2D(width, height, TextureFormat.RGB24, false);
            var (horizon, zenith) = StageArt.SkyGradient(stage);
            Color surface = stage >= 0 ? StageArt.SurfaceColor(stage, Water[stage]) : Color.clear;
            for (int y = 0; y < height; y++)
            for (int x = 0; x < width; x++)
            {
                float u = x / (float)width, v = y / (float)height;
                Color color = stage >= 0 ? StagePreviewPixel(stage, u, v, horizon, zenith, surface) : ArcadeArt.Teal;
                if (stage < 0)
                {
                    float forward = (u + v - 1) * .707f;
                    float side = Mathf.Abs(u - v) * .707f;
                    color = ArcadeArt.Teal;
                    if (forward > -.11f && forward < .36f && side < Mathf.Min(.11f, (.36f - forward) * .75f))
                        color = forward > .09f && forward < .18f ? ArcadeArt.Amber : ArcadeArt.Ivory;
                    if (forward < -.11f && forward > -.32f && side < (forward + .32f) * .49f) color = ArcadeArt.Amber;
                }
                texture.SetPixel(x, y, color);
            }
            texture.Apply();
            File.WriteAllBytes(path, texture.EncodeToPNG());
            Object.DestroyImmediate(texture);
            if (stage >= 0) ImportThumbnail(path);
            else AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceSynchronousImport);
        }

        private static void ImportThumbnail(string path)
        {
            AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceSynchronousImport);
            if (AssetImporter.GetAtPath(path) is TextureImporter import)
            {
                import.maxTextureSize = 512;
                import.textureType = TextureImporterType.Sprite;
                import.spriteImportMode = SpriteImportMode.Single;
                import.mipmapEnabled = false;
                import.SaveAndReimport();
            }
        }

        private static Color StagePreviewPixel(int stage, float u, float v, Color horizon, Color zenith, Color surface)
        {
            const float coast = .34f;
            Color color = Color.Lerp(horizon, zenith, Mathf.Clamp01((v - coast) / .56f));
            if (v < coast)
                color = Color.Lerp(surface, horizon, Mathf.Pow(v / coast, 3) * .55f);
            if (stage == 3)
            {
                float block = Mathf.Floor(u * 14);
                float height = .12f + Mathf.Abs(Mathf.Sin(block * 2.47f)) * .28f;
                if (v > coast && v < coast + height && Mathf.Repeat(u * 14, 1) < .81f)
                    color = Color.Lerp(new Color32(44, 50, 83, 255), horizon, height * .42f);
                if (u > .67f && u < .74f && v > coast && v < .82f) color = Hex("343959");
                if (u > .685f && u < .725f && v >= .79f && v < .81f) color = Hex("D8A480");
                return color;
            }

            float leftBluff = Mathf.Max(0, .29f - Mathf.Abs(u - .16f) * 1.45f);
            float rightBluff = Mathf.Max(0, .18f - Mathf.Abs(u - .91f) * 1.30f);
            if (v >= coast && v < coast + Mathf.Max(leftBluff, rightBluff))
                color = Color.Lerp(Earth[stage], horizon, u * .28f);
            float landmarkX = u - .70f;
            if (stage == 1)
            {
                if (Mathf.Abs(landmarkX) < .051f && v > .30f && v < .38f) color = Hex("C3DDE3");
                if (Mathf.Abs(landmarkX) < .014f && v > .37f && v < .63f) color = Hex("35587C");
                if (Mathf.Abs(landmarkX) < .025f && v > .61f && v < .66f) color = Hex("DEA05F");
            }
            else if (stage == 2)
            {
                float column = Mathf.Floor(landmarkX * 50);
                if (landmarkX > -.10f && landmarkX < .04f && v > .32f && v < .48f + .16f * Mathf.Abs(Mathf.Sin(column * 2.11f)))
                    color = Mathf.Repeat(landmarkX * 50, 1) < .46f ? Hex("5B4447") : Hex("382F36");
                if (v < coast && Mathf.Abs(v - (.14f + .045f * Mathf.Sin(u * 18))) < .013f)
                    color = Color.Lerp(surface, Hex("E18646"), .78f);
            }
            else
            {
                bool outer = Mathf.Abs(landmarkX) < .105f - Mathf.Max(0, v - .44f) * .36f && v > .31f && v < .64f;
                bool opening = Mathf.Abs(landmarkX) < .047f - Mathf.Max(0, v - .49f) * .29f && v < .56f;
                if (outer && !opening)
                    color = Color.Lerp(new Color32(174, 102, 66, 255), new Color32(215, 148, 89, 255), v);
            }
            return color;
        }

        private static Color Hex(string text)
        {
            ColorUtility.TryParseHtmlString("#" + text, out Color value);
            return value;
        }

        public static Material CreateSkyMaterial(int stage, Shader sky, string name)
        {
            var (horizon, zenith) = StageArt.SkyGradient(stage);
            Color mid = stage switch
            {
                1 => new Color32(132, 178, 205, 255),
                2 => new Color32(128, 84, 92, 255),
                3 => new Color32(128, 102, 146, 255),
                _ => new Color32(118, 166, 196, 255)
            };
            Color sun = stage switch
            {
                1 => new Color32(232, 244, 255, 255),
                2 => new Color32(255, 188, 130, 255),
                3 => new Color32(255, 206, 190, 255),
                _ => new Color32(255, 232, 186, 255)
            };
            Color cloud = stage switch
            {
                1 => new Color32(206, 224, 236, 255),
                2 => new Color32(104, 80, 90, 255),
                3 => new Color32(162, 148, 176, 255),
                _ => new Color32(244, 212, 178, 255)
            };
            Vector4 sunDirection = stage switch
            {
                1 => new Vector4(0.22f, 0.16f, 0.80f, 0f),
                2 => new Vector4(-0.16f, 0.09f, 0.86f, 0f),
                3 => new Vector4(0.18f, 0.08f, 0.85f, 0f),
                _ => new Vector4(0.28f, 0.12f, 0.82f, 0f)
            };
            Vector4 cloudSpeed = stage switch
            {
                1 => new Vector4(0.006f, 0.0025f, 0f, 0f),
                2 => new Vector4(0.004f, 0.002f, 0f, 0f),
                3 => new Vector4(0.005f, 0.0015f, 0f, 0f),
                _ => new Vector4(0.0035f, 0.0012f, 0f, 0f)
            };
            var material = new Material(sky) { name = name };
            material.SetColor("_Horizon", horizon);
            material.SetColor("_MidColor", mid);
            material.SetColor("_Zenith", zenith);
            material.SetColor("_SunColor", sun);
            material.SetVector("_SunDirection", sunDirection);
            material.SetFloat("_SunSize", stage == 2 ? 0.05f : 0.042f);
            material.SetFloat("_SunHalo", stage == 2 ? 0.14f : 0.24f);
            Texture2D clouds = Resources.Load<Texture2D>("Surfaces/CloudNoise");
            if (clouds != null) material.SetTexture("_CloudTex", clouds);
            material.SetFloat("_CloudTiling", 0.5f);
            material.SetVector("_CloudSpeed", cloudSpeed);
            material.SetColor("_CloudColor", cloud);
            material.SetFloat("_CloudOpacity", stage switch { 1 => 0.46f, 2 => 0.58f, 3 => 0.42f, _ => 0.4f });
            material.SetFloat("_CloudCoverage", stage switch { 3 => 0.58f, 1 => 0.5f, 2 => 0.5f, _ => 0.42f });
            material.SetColor("_HazeColor", Color.Lerp(horizon, Color.white, 0.06f));
            material.SetFloat("_HazeStrength", stage == 1 ? 0.22f : 0.16f);
            return material;
        }

        private static bool HasUnsetPalette(StageDefinition stage) =>
            stage.Sky.a == 0 && stage.LightColor.a == 0 && stage.Water.a == 0 &&
            stage.Terrain.a == 0 && stage.TerrainAccent.a == 0 && stage.Structure.a == 0;

        private static string ScenePath(int i) => Levels + "/" + Ids[i] + "/Scene_" + Ids[i] + ".unity";
        private static string ConfigPath(int i) => Levels + "/" + Ids[i] + "/" + Ids[i] + "_Config.asset";
    }
}
