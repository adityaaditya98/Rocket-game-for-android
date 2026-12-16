using System.Collections;
using System.Linq;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.TestTools;

namespace RocketGame.Tests
{
    /// <summary>Phase 3 hazard FX PlayMode contract: authored ice-calving and lava-geyser particle bursts emit bounded
    /// particles using the original procedural VFX textures, and the presenter binds to FlightEffects.</summary>
    public sealed class Phase3FxPlayModeTests
    {
        private static ParticleSystem Find(Transform root, string name) =>
            root.GetComponentsInChildren<ParticleSystem>(true).FirstOrDefault(p => p.name == name);

        [UnityTest]
        public IEnumerator IceCalvingBurstEmitsCrackDustSprayAndWaterSplashWithAuthoredTextures()
        {
            var root = new GameObject("Phase3 ice FX probe");
            try
            {
                Shader shader = Shader.Find("Universal Render Pipeline/Particles/Unlit");
                Assert.That(shader, Is.Not.Null, "Particles/Unlit shader missing");
                var fx = new FlightEffects(root.transform, shader);
                try
                {
                    fx.CalvingBurst(new Vector3(24f, 85f, 1360f), new Vector3(24f, 0f, 1360f));
                    yield return null;
                    var crack = Find(root.transform, "Ice calving crack sheets");
                    var dust = Find(root.transform, "Ice calving dust cloud");
                    var spray = Find(root.transform, "Ice calving falling spray");
                    var splash = Find(root.transform, "Water splash spray");
                    var ring = Find(root.transform, "Impact shockwave");
                    Assert.That(crack, Is.Not.Null);
                    Assert.That(dust, Is.Not.Null);
                    Assert.That(spray, Is.Not.Null);
                    Assert.That(splash, Is.Not.Null);
                    Assert.That(ring, Is.Not.Null);
                    Assert.That(crack.particleCount, Is.GreaterThan(0), "ice crack particles missing");
                    Assert.That(dust.particleCount, Is.GreaterThan(0), "ice dust particles missing");
                    Assert.That(spray.particleCount, Is.GreaterThan(0), "ice spray particles missing");
                    Assert.That(splash.particleCount + Find(root.transform, "Water splash mist").particleCount, Is.GreaterThan(0), "water splash particles missing");
                    Assert.That(ring.particleCount, Is.GreaterThan(0), "ice calving shockwave ring missing");
                    Assert.That(dust.GetComponent<ParticleSystemRenderer>().sharedMaterial.GetTexture("_BaseMap")?.name, Does.Contain("IceDust"));
                    Assert.That(crack.GetComponent<ParticleSystemRenderer>().sharedMaterial.GetTexture("_BaseMap")?.name, Does.Contain("IceCrack"));
                    Assert.That(spray.GetComponent<ParticleSystemRenderer>().sharedMaterial.GetTexture("_BaseMap")?.name, Does.Contain("IceSpray"));
                    // Bounded mobile-friendly budgets.
                    Assert.That(crack.main.maxParticles, Is.LessThanOrEqualTo(16));
                    Assert.That(dust.main.maxParticles, Is.LessThanOrEqualTo(64));
                    Assert.That(spray.main.maxParticles, Is.LessThanOrEqualTo(48));
                    fx.Clear();
                    Assert.That(crack.particleCount, Is.EqualTo(0), "Clear must stop hazard FX");
                }
                finally { fx.Dispose(); }
            }
            finally { Object.DestroyImmediate(root); }
        }

        [UnityTest]
        public IEnumerator LavaGeyserBurstEmitsSteamLavaAndEmbersWithAuthoredTextures()
        {
            var root = new GameObject("Phase3 geyser FX probe");
            try
            {
                Shader shader = Shader.Find("Universal Render Pipeline/Particles/Unlit");
                Assert.That(shader, Is.Not.Null, "Particles/Unlit shader missing");
                var fx = new FlightEffects(root.transform, shader);
                try
                {
                    fx.GeyserBurst(new Vector3(24f, 1.2f, 1370f));
                    yield return null;
                    var steam = Find(root.transform, "Lava geyser pressure steam");
                    var lava = Find(root.transform, "Lava geyser molten burst");
                    var embers = Find(root.transform, "Lava geyser ember spray");
                    Assert.That(steam, Is.Not.Null);
                    Assert.That(lava, Is.Not.Null);
                    Assert.That(embers, Is.Not.Null);
                    Assert.That(steam.particleCount, Is.GreaterThan(0), "geyser steam particles missing");
                    Assert.That(lava.particleCount, Is.GreaterThan(0), "geyser lava particles missing");
                    Assert.That(embers.particleCount, Is.GreaterThan(0), "geyser ember particles missing");
                    Assert.That(steam.GetComponent<ParticleSystemRenderer>().sharedMaterial.GetTexture("_BaseMap")?.name, Does.Contain("GeyserSteam"));
                    Assert.That(lava.GetComponent<ParticleSystemRenderer>().sharedMaterial.GetTexture("_BaseMap")?.name, Does.Contain("GeyserLava"));
                    Assert.That(embers.GetComponent<ParticleSystemRenderer>().sharedMaterial.GetTexture("_BaseMap")?.name, Does.Contain("GeyserEmber"));
                    Assert.That(steam.main.maxParticles, Is.LessThanOrEqualTo(48));
                    Assert.That(lava.main.maxParticles, Is.LessThanOrEqualTo(40));
                    Assert.That(embers.main.maxParticles, Is.LessThanOrEqualTo(48));
                    fx.Clear();
                    Assert.That(lava.particleCount, Is.EqualTo(0), "Clear must stop geyser FX");
                }
                finally { fx.Dispose(); }
            }
            finally { Object.DestroyImmediate(root); }
        }

        [Test]
        public void PresenterBindsFlightEffectsAndInitializesHazardFxState()
        {
            var root = new GameObject("Phase3 presenter bind probe");
            try
            {
                var overlay = new GameObject("Overlay");
                overlay.transform.SetParent(root.transform, false);
                var presenter = overlay.AddComponent<StageHardwarePresenter>();
                Shader shader = Shader.Find("Universal Render Pipeline/Particles/Unlit");
                var fx = new FlightEffects(root.transform, shader);
                try
                {
                    presenter.BindEffects(fx);
                    Assert.That(presenter.BoundEffects, Is.SameAs(fx));
                }
                finally { fx.Dispose(); }
            }
            finally { Object.DestroyImmediate(root); }
        }
    }
}
