#if UNITY_EDITOR
using System.Collections;
using NUnit.Framework;
using UnityEditor;
using UnityEngine.TestTools;

namespace RocketGame.Tests
{
    public sealed class StageLoaderTests
    {
        [UnityTest]
        public IEnumerator AllFourMapsLoadAndReleaseTheirPreviousScene()
        {
            var catalog = AssetDatabase.LoadAssetAtPath<StageCatalog>("Assets/Game/GeneratedCore/StageCatalog.asset");
            Assert.That(catalog, Is.Not.Null, "Run Rocket Game / Initialize Project first.");
            var loader = new StageLoader();
            int[] route = { 0, 1, 2, 3, 0 };
            var errors = new string[route.Length];
            var ids = new int[route.Length];
            var released = new bool[route.Length];
            var validTarget = new bool[route.Length];
            StageWorld previous = null;
            for (int step = 0; step < route.Length; step++)
            {
                yield return loader.Load(catalog.Stages[route[step]]);
                errors[step] = loader.Error;
                ids[step] = loader.Definition != null ? loader.Definition.Id : -1;
                released[step] = previous == null;
                validTarget[step] = loader.World != null && loader.World.Target != null
                    && loader.World.Target.position == loader.Definition.TargetPosition;
                previous = loader.World;
            }
            yield return loader.Unload();
            for (int step = 0; step < route.Length; step++)
            {
                Assert.That(errors[step], Is.Null, "Load failed at step " + step);
                Assert.That(ids[step], Is.EqualTo(route[step]));
                Assert.That(released[step], Is.True, "Old stage remained loaded at step " + step);
                Assert.That(validTarget[step], Is.True, "Primary target is missing or misplaced at step " + step);
            }
            Assert.That(previous == null, Is.True, "Closing the loader should release its last loaded scene.");
        }
    }
}
#endif
