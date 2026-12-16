using System.Collections;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.TestTools;

namespace RocketGame.Tests
{
    /// <summary>Phase 1 launch-vapor PlayMode contract: the steep Arctic launch buries the parked nozzle anchor below
    /// the apron plane, so the frozen launch burst must emit the authored vapor above the apron/deck with particles.</summary>
    public sealed class Phase1FxPlayModeTests
    {
        [UnityTest]
        public IEnumerator ArcticLaunchBurstEmitsVisibleFrostVaporAboveApron()
        {
            var root = new GameObject("Phase1 FX vapor probe");
            try
            {
                Shader shader = Shader.Find("Universal Render Pipeline/Particles/Unlit");
                Assert.That(shader, Is.Not.Null, "Particles/Unlit shader missing");
                var fx = new FlightEffects(root.transform, shader);
                try
                {
                    StageDefinition stage = ScriptableObject.CreateInstance<StageDefinition>();
                    stage.Id = 1;
                    stage.LaunchPosition = new Vector3(0f, 9f, 0f);
                    // Parked nozzle anchor world Y for Arctic is ~6.06, i.e. 0.54 m below the 6.60 apron top.
                    fx.LaunchBurst(stage, new Vector3(0f, 6.06f, 0f), 1f);
                    yield return null;
                    ParticleSystem vapor = null;
                    foreach (ParticleSystem ps in root.GetComponentsInChildren<ParticleSystem>(true))
                        if (ps.name == "Arctic launch vapor") vapor = ps;
                    Assert.That(vapor, Is.Not.Null, "Arctic launch vapor system missing");
                    Assert.That(vapor.particleCount, Is.GreaterThan(0), "Arctic launch burst emitted no vapor particles");
                    Assert.That(vapor.transform.position.y, Is.GreaterThanOrEqualTo(8.6f), "Arctic launch vapor must emit above the apron/deck, not at the buried nozzle anchor");
                    var renderer = vapor.GetComponent<ParticleSystemRenderer>();
                    Assert.That(renderer.sharedMaterial, Is.Not.Null);
                    Assert.That(renderer.sharedMaterial.GetTexture("_BaseMap")?.name, Does.Contain("ArcticLaunchVapor"));
                    Object.DestroyImmediate(stage);
                }
                finally { fx.Dispose(); }
            }
            finally { Object.DestroyImmediate(root); }
        }
    }
}
