#if UNITY_EDITOR
using System.Collections;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;
using UnityEngine.TestTools;

namespace RocketGame.Tests
{
    /// <summary>Phase 4 PlayMode contract: the shared authored pickup chime (StageDefinition.PickupClip) is selected
    /// by ArcadeAudio.SetStage, plays exactly once per StageWorld CoreCollectedEvent transition, re-arms after
    /// ResetCourse, and falls back safely to the built-in procedural chime when a stage has no PickupClip.
    /// Audible quality itself requires human playtest; these tests cover asset load, wiring and no-exception playback.</summary>
    public sealed class Phase4PickupAudioPlayModeTests
    {
        private const string ArcticConfig = "Assets/Game/Levels/Stage02_ArcticHarbor/Stage02_ArcticHarbor_Config.asset";

        [UnityTest]
        public IEnumerator PickupChimePlaysOncePerCoreCollectionRearmsOnResetAndFallsBackSafely()
        {
            var audioGo = new GameObject("Phase4 pickup audio probe");
            var worldGo = new GameObject("Phase4 pickup world probe");
            StageDefinition blank = null;
            try
            {
                ArcadeAudio audio = audioGo.AddComponent<ArcadeAudio>();
                yield return null; // Awake builds procedural sources/fallback clips in play mode.
                Assert.That(audio.ActivePickupClip, Is.Not.Null, "procedural fallback pickup clip should exist before SetStage");
                audio.Configure(new CampaignData());

                StageDefinition arctic = AssetDatabase.LoadAssetAtPath<StageDefinition>(ArcticConfig);
                Assert.That(arctic, Is.Not.Null, "Missing Arctic stage config");
                Assert.That(arctic.PickupClip, Is.Not.Null, "Arctic PickupClip not wired");
                audio.SetStage(arctic);
                Assert.That(audio.ActivePickupClip, Is.SameAs(arctic.PickupClip), "SetStage must select the stage's shared PickupClip");

                int baseline = audio.PickupCount;
                Assert.DoesNotThrow(() => audio.Pickup(), "Pickup() must play without exception");
                Assert.That(audio.PickupCount, Is.EqualTo(baseline + 1));

                StageWorld world = worldGo.AddComponent<StageWorld>();
                world.CashCore = new GameObject("Core").transform;
                world.CashCore.SetParent(worldGo.transform, false);
                world.CashCore.localScale = Vector3.one * 1.5f; // legacy pickup radius = 3.72
                world.CoreCollectedEvent += audio.Pickup;
                Vector3 c = world.CashCore.position;

                world.CollectCore(c - Vector3.forward * 5f, c + Vector3.forward * 5f);
                Assert.That(world.CoreCollected, Is.True);
                yield return null;
                Assert.That(audio.PickupCount, Is.EqualTo(baseline + 2), "CoreCollectedEvent must trigger the pickup chime once");
                // Repeated collect attempts across frames must not double-play.
                world.CollectCore(c - Vector3.forward * 5f, c + Vector3.forward * 5f);
                yield return null;
                yield return null;
                Assert.That(audio.PickupCount, Is.EqualTo(baseline + 2), "pickup chime must not double-play on later frames");

                world.ResetCourse();
                world.CollectCore(c - Vector3.forward * 5f, c + Vector3.forward * 5f);
                yield return null;
                Assert.That(audio.PickupCount, Is.EqualTo(baseline + 3), "ResetCourse must re-arm the pickup chime for the next flight");

                // Missing PickupClip on a stage (or null stage) falls back to the built-in procedural clip safely.
                blank = ScriptableObject.CreateInstance<StageDefinition>();
                audio.SetStage(blank);
                Assert.That(audio.ActivePickupClip, Is.Not.Null, "stage without PickupClip must fall back to procedural chime");
                Assert.DoesNotThrow(() => audio.Pickup());
                audio.SetStage(null);
                Assert.That(audio.ActivePickupClip, Is.Not.Null, "null stage must fall back to procedural chime");
                Assert.DoesNotThrow(() => audio.Pickup());
                yield return null;
                Assert.That(audio.PickupCount, Is.EqualTo(baseline + 5));
            }
            finally
            {
                if (blank != null) Object.DestroyImmediate(blank);
                Object.DestroyImmediate(audioGo);
                Object.DestroyImmediate(worldGo);
            }
        }
    }
}
#endif
