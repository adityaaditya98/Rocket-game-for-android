using System;
using System.Collections;
using UnityEngine;
using UnityEngine.AddressableAssets;
using UnityEngine.ResourceManagement.AsyncOperations;
using UnityEngine.ResourceManagement.ResourceProviders;
using UnityEngine.SceneManagement;

namespace RocketGame
{
    public sealed class StageLoader
    {
        private AsyncOperationHandle<StageDefinition> config;
        private AsyncOperationHandle<SceneInstance> scene;
        public StageDefinition Definition { get; private set; }
        public StageWorld World { get; private set; }
        public string Error { get; private set; }
        public bool Busy { get; private set; }

        public IEnumerator Load(StageCatalog.Entry entry)
        {
            if (Busy) yield break;
            Busy = true;
            Error = null;
            World = null;
            Definition = null;
            yield return Release();
            yield return Resources.UnloadUnusedAssets();

            try { config = Addressables.LoadAssetAsync<StageDefinition>(entry.ConfigKey); }
            catch (Exception exception) { Error = exception.Message; }
            if (config.IsValid())
            {
                yield return config;
                if (config.Status == AsyncOperationStatus.Succeeded) Definition = config.Result;
                else Error = "Stage configuration could not be opened.";
            }
            if (Definition != null)
            {
                try { scene = Addressables.LoadSceneAsync(entry.SceneKey, LoadSceneMode.Additive); }
                catch (Exception exception) { Error = exception.Message; }
                if (scene.IsValid())
                {
                    yield return scene;
                    if (scene.Status == AsyncOperationStatus.Succeeded)
                    {
                        foreach (var root in scene.Result.Scene.GetRootGameObjects())
                        {
                            if (!root.TryGetComponent(out StageWorld world)) continue;
                            World = world;
                            World.Target.position = Definition.TargetPosition;
                            break;
                        }
                    }
                }
            }
            if (World == null)
            {
                Error ??= "This map could not be loaded.";
                yield return Release();
                Definition = null;
            }
            Busy = false;
        }

        public IEnumerator Unload()
        {
            if (Busy) yield break;
            Busy = true;
            World = null;
            Definition = null;
            Error = null;
            yield return Release();
            Busy = false;
        }

        private IEnumerator Release()
        {
            if (scene.IsValid())
            {
                if (scene.Status == AsyncOperationStatus.Succeeded) yield return Addressables.UnloadSceneAsync(scene);
                else Addressables.Release(scene);
                scene = default;
            }
            if (config.IsValid())
            {
                Addressables.Release(config);
                config = default;
            }
        }
    }
}
