using System;
using UnityEngine;

namespace RocketGame
{
    /// <summary>Phase 0.5 authored effects: Desert exhaust/launch dust, impact explosion, target destruction,
    /// water splash, plus the existing per-stage particles. Uses original procedural VFX textures from Resources/Vfx.</summary>
    public sealed class FlightEffects : IDisposable
    {
        private readonly Material softMat, exhaustMat, launchDustMat, fireMat, smokeMat, splashMat, sparkMat, ringMat;
        private readonly Material arcticExhaustMat, launchVaporMat, volcanicExhaustMat, ionExhaustMat;
        private readonly Material iceCrackMat, iceDustMat, iceSprayMat, geyserSteamMat, geyserLavaMat, geyserEmberMat;
        private readonly Texture2D fallbackPuff;
        private readonly bool ownsFallback;
        private readonly ParticleSystem[] fire = new ParticleSystem[3];
        private readonly ParticleSystem[] smoke = new ParticleSystem[3];
        private readonly ParticleSystem dust, sandSpray, vapor, embers, launchSmoke;
        private readonly ParticleSystem splash, splashMist, sparks, shockwave;
        private readonly ParticleSystem iceCrack, iceDust, iceSpray, geyserSteam, geyserLava, geyserEmber;
        private int next;

        public FlightEffects(Transform parent, Shader shader)
        {
            Shader particleShader = shader != null ? shader : Shader.Find("Universal Render Pipeline/Particles/Unlit");
            fallbackPuff = Resources.Load<Texture2D>("Surfaces/VfxSoftPuff");
            if (fallbackPuff == null)
            {
                ownsFallback = true;
                const int size = 32;
                fallbackPuff = new Texture2D(size, size, TextureFormat.RGBA32, false);
                var pixels = new Color32[size * size];
                for (int y = 0; y < size; y++)
                for (int x = 0; x < size; x++)
                {
                    float d = Vector2.Distance(new Vector2(x, y), Vector2.one * 15.5f) / 15.5f;
                    pixels[y * size + x] = new Color32(255, 255, 255, (byte)(255 * Mathf.Clamp01(1 - d * d)));
                }
                fallbackPuff.SetPixels32(pixels);
                fallbackPuff.Apply(false, true);
            }
            softMat = MakeMaterial(particleShader, "Surfaces/VfxSoftPuff", 3000);
            exhaustMat = MakeMaterial(particleShader, "Vfx/DesertExhaust", 3001);
            launchDustMat = MakeMaterial(particleShader, "Vfx/DesertLaunchDust", 3002);
            fireMat = MakeMaterial(particleShader, "Vfx/ExplosionFire", 3003);
            smokeMat = MakeMaterial(particleShader, "Vfx/ExplosionSmoke", 3004);
            splashMat = MakeMaterial(particleShader, "Vfx/WaterSplash", 3005);
            sparkMat = MakeMaterial(particleShader, "Vfx/Spark", 3006);
            ringMat = MakeMaterial(particleShader, "Vfx/ShockwaveRing", 3007);
            // Phase 1 stage-authored exhaust / launch vapor sheets (original procedural textures in Resources/Vfx).
            arcticExhaustMat = MakeMaterial(particleShader, "Vfx/ArcticExhaust", 3008);
            launchVaporMat = MakeMaterial(particleShader, "Vfx/ArcticLaunchVapor", 3009);
            volcanicExhaustMat = MakeMaterial(particleShader, "Vfx/VolcanicExhaust", 3010);
            ionExhaustMat = MakeMaterial(particleShader, "Vfx/MegapolisIonExhaust", 3011);
            // Phase 3 authored hazard FX sheets (original procedural textures in Resources/Vfx).
            iceCrackMat = MakeMaterial(particleShader, "Vfx/IceCrack", 3012);
            iceDustMat = MakeMaterial(particleShader, "Vfx/IceDust", 3013);
            iceSprayMat = MakeMaterial(particleShader, "Vfx/IceSpray", 3014);
            geyserSteamMat = MakeMaterial(particleShader, "Vfx/GeyserSteam", 3015);
            geyserLavaMat = MakeMaterial(particleShader, "Vfx/GeyserLava", 3016);
            geyserEmberMat = MakeMaterial(particleShader, "Vfx/GeyserEmber", 3017);

            dust = Create(parent, "Desert liftoff dust", false, 34, launchDustMat, new Color(.88f, .67f, .46f, .58f),
                1.0f, 2.9f, .40f, 1.25f, 1.4f, 4.4f, ParticleSystemShapeType.Sphere, 1.1f, 18f, .10f, 1.55f);
            sandSpray = Create(parent, "Desert sand spray", false, 28, launchDustMat, new Color(.93f, .76f, .52f, .46f),
                1.5f, 3.8f, .75f, 1.75f, 3.2f, 8.5f, ParticleSystemShapeType.Cone, .55f, 26f, .42f, 1.35f);
            vapor = Create(parent, "Arctic launch vapor", false, 48, launchVaporMat, new Color(.86f, .97f, 1f, .82f),
                1.4f, 3.2f, 1.0f, 2.6f, 1.4f, 3.6f, ParticleSystemShapeType.Sphere, 1.9f, 15f, 0f, 1.25f);
            embers = Create(parent, "Volcanic ignition embers", false, 18, sparkMat, new Color(1f, .46f, .12f),
                .22f, .55f, .32f, .85f, 2.8f, 5.5f, ParticleSystemShapeType.Sphere, 1.0f, 25f, .55f, 1f);
            launchSmoke = Create(parent, "Volcanic launch smoke", false, 12, smokeMat, new Color(.23f, .19f, .18f, .58f),
                1.3f, 3.1f, .55f, 1.3f, 1.6f, 4f, ParticleSystemShapeType.Sphere, 1.1f, 18f, .05f, 1.5f);

            for (int i = 0; i < fire.Length; i++)
            {
                fire[i] = Create(parent, "Impact fire", false, 70, fireMat, ArcadeArt.Amber,
                    1.4f, 4.0f, .45f, .95f, 8f, 24f, ParticleSystemShapeType.Sphere, 1.4f, 25f, .25f, .72f);
                smoke[i] = Create(parent, "Impact smoke", false, 46, smokeMat, new Color(.26f, .23f, .22f, .50f),
                    3.2f, 7.4f, 1.0f, 2.4f, 3.5f, 12f, ParticleSystemShapeType.Sphere, 2.0f, 20f, -.08f, 1.65f);
            }
            sparks = Create(parent, "Impact sparks", false, 150, sparkMat, new Color(1f, .72f, .28f),
                .16f, .34f, .35f, 1.0f, 7f, 24f, ParticleSystemShapeType.Sphere, 1.1f, 45f, 1.15f, .55f);
            shockwave = Create(parent, "Impact shockwave", false, 2, ringMat, new Color(1f, .88f, .62f, .55f),
                1f, 1f, .34f, .52f, 0f, 0f, ParticleSystemShapeType.Sphere, .01f, 0f, 0f, 1.9f, false);
            splash = Create(parent, "Water splash spray", false, 80, splashMat, new Color(.86f, .95f, 1f, .80f),
                .45f, 1.35f, .42f, 1.05f, 4.5f, 12.5f, ParticleSystemShapeType.Cone, .75f, 32f, 1.35f, .8f);
            splashMist = Create(parent, "Water splash mist", false, 34, splashMat, new Color(.88f, .95f, 1f, .42f),
                2.0f, 4.8f, .75f, 1.75f, 1.5f, 4.5f, ParticleSystemShapeType.Sphere, 1.3f, 20f, .12f, 1.45f);
            // Phase 3 hazard FX: bounded particle counts keep them mobile-friendly and readable in Low quality.
            iceCrack = Create(parent, "Ice calving crack sheets", false, 8, iceCrackMat, new Color(.82f, .97f, 1f, .95f),
                4.5f, 9.0f, .40f, .75f, .2f, 1.1f, ParticleSystemShapeType.Sphere, 2.2f, 18f, .12f, 1.8f);
            iceDust = Create(parent, "Ice calving dust cloud", false, 44, iceDustMat, new Color(.86f, .96f, 1f, .78f),
                1.8f, 4.6f, .85f, 1.85f, .7f, 3.0f, ParticleSystemShapeType.Sphere, 2.6f, 16f, .10f, 2.1f);
            iceSpray = Create(parent, "Ice calving falling spray", false, 36, iceSprayMat, new Color(.80f, .96f, 1f, .90f),
                .55f, 1.55f, .50f, 1.05f, 3.6f, 8.5f, ParticleSystemShapeType.Cone, .85f, 30f, 1.15f, .85f);
            geyserSteam = Create(parent, "Lava geyser pressure steam", false, 36, geyserSteamMat, new Color(.82f, .77f, .72f, .70f),
                2.2f, 5.2f, 1.0f, 2.0f, 2.6f, 7.5f, ParticleSystemShapeType.Cone, 1.6f, 12f, -.16f, 2.0f);
            geyserLava = Create(parent, "Lava geyser molten burst", false, 28, geyserLavaMat, new Color(1f, .72f, .34f, .95f),
                1.4f, 3.2f, .70f, 1.35f, 4.0f, 10.5f, ParticleSystemShapeType.Cone, 1.1f, 14f, .70f, 1.55f);
            geyserEmber = Create(parent, "Lava geyser ember spray", false, 40, geyserEmberMat, new Color(1f, .80f, .42f, .95f),
                .35f, .82f, .55f, 1.25f, 3.8f, 10.5f, ParticleSystemShapeType.Cone, 1.3f, 20f, .78f, .85f);
        }

        private Material MakeMaterial(Shader shader, string texturePath, int queue)
        {
            var material = new Material(shader);
            material.SetFloat("_Surface", 1);
            material.SetFloat("_SrcBlend", 5);
            material.SetFloat("_DstBlend", 10);
            material.SetFloat("_ZWrite", 0);
            material.EnableKeyword("_SURFACE_TYPE_TRANSPARENT");
            material.renderQueue = queue;
            Texture2D texture = Resources.Load<Texture2D>(texturePath);
            material.SetTexture("_BaseMap", texture != null ? texture : fallbackPuff);
            material.mainTexture = texture != null ? texture : fallbackPuff;
            return material;
        }

        public ParticleSystem Exhaust(Transform parent)
        {
            ParticleSystem effect = Create(parent, "Rocket exhaust", true, 96, softMat, ArcadeArt.Amber,
                .62f, 1.55f, .20f, .40f, 14f, 25f, ParticleSystemShapeType.Cone, .32f, 10f, 0f, 1.2f);
            var emission = effect.emission;
            emission.rateOverTime = 120;
            var main = effect.main;
            main.duration = 4;
            return effect;
        }

        public void AttachExhaust(ParticleSystem effect, Transform nozzle, int stage, bool cosmetic)
        {
            effect.transform.SetParent(nozzle, false);
            effect.transform.SetLocalPositionAndRotation(Vector3.zero, Quaternion.identity);
            var main = effect.main;
            Color tint = stage switch
            {
                1 => new Color(.44f, .90f, 1f),
                2 => new Color(1f, .93f, .84f),
                3 => new Color(1f, .99f, .97f),
                _ => new Color(1f, .66f, .17f)
            };
            Color plume = stage switch
            {
                1 => Color.white,
                2 => new Color(1f, .98f, .92f),
                3 => Color.white,
                _ => new Color32(255, 209, 102, 255)
            };
            // Cyan exhaust cosmetic is a clean independent override on every stage (neutral white texture + cyan tint).
            main.startColor = cosmetic ? new ParticleSystem.MinMaxGradient(new Color(.22f, .88f, 1f))
                : new ParticleSystem.MinMaxGradient(tint, plume);
            main.startSize = stage switch
            {
                1 => new ParticleSystem.MinMaxCurve(.44f, 1.14f),
                2 => new ParticleSystem.MinMaxCurve(.86f, 2.32f),
                3 => new ParticleSystem.MinMaxCurve(.42f, 1.05f),
                _ => new ParticleSystem.MinMaxCurve(.76f, 1.85f)
            };
            var shape = effect.shape;
            shape.angle = stage == 3 ? 4 : stage == 2 ? 17 : 10;
            shape.radius = stage == 3 ? .19f : .32f;
            if (effect.TryGetComponent(out ParticleSystemRenderer renderer))
            {
                Material stageMaterial = stage switch
                {
                    1 => arcticExhaustMat,
                    2 => volcanicExhaustMat,
                    3 => ionExhaustMat,
                    _ => exhaustMat
                };
                // Cosmetic cyan keeps using the neutral Desert exhaust sheet so the tint stays pure cyan on stage 3.
                renderer.sharedMaterial = cosmetic ? exhaustMat : (stageMaterial != null ? stageMaterial : softMat);
            }
        }

        public void LaunchBurst(StageDefinition stage, Vector3 nozzlePosition, float strength)
        {
            if (stage == null) return;
            Vector3 pad = stage.LaunchPosition + new Vector3(0, -1.05f, -1.65f);
            if (stage.Id == 0)
            {
                EmitAt(dust, pad, Mathf.RoundToInt(26 * strength), .12f);
                EmitAt(sandSpray, pad + Vector3.up * .15f, Mathf.RoundToInt(30 * strength), .20f);
                EmitRing(pad + Vector3.up * .25f, new Color(.96f, .82f, .58f, .34f), 9.5f, 0f);
                return;
            }
            if (stage.Id == 1)
            {
                // Steep Arctic launch buries the nozzle anchor below the apron plane; emit the authored frost condensation
                // vapor at the visible launch bay / deck height around the crawler so ignition vapor reads in flight framing.
                Vector3 vent = stage.LaunchPosition + new Vector3(0f, 0.25f, -0.35f);
                EmitAt(vapor, vent, Mathf.RoundToInt(vapor.main.maxParticles * Mathf.Max(.65f, strength)), 0f);
                return;
            }
            if (stage.Id != 2) return;
            EmitAt(embers, nozzlePosition, Mathf.RoundToInt(embers.main.maxParticles * strength), 0f);
            launchSmoke.transform.position = nozzlePosition;
            launchSmoke.Play();
            launchSmoke.Emit(Mathf.RoundToInt(launchSmoke.main.maxParticles * strength));
        }

        public void Burst(Vector3 position, bool victory, float strength, int stageId = 0)
        {
            int index = next++ % fire.Length;
            float fireScale = victory ? 1.25f : 1f;
            if (stageId == 0)
            {
                // warm desert dust mixes into the fireball smoke
                var smokeMain = smoke[index].main;
                smokeMain.startColor = new ParticleSystem.MinMaxGradient(new Color(.34f, .27f, .21f, .52f), new Color(.48f, .39f, .30f, .38f));
            }
            EmitAt(fire[index], position, Mathf.RoundToInt((victory ? 68 : 46) * strength), .22f);
            EmitAt(smoke[index], position, Mathf.RoundToInt((victory ? 40 : 24) * strength), .35f);
            EmitAt(sparks, position, Mathf.RoundToInt((victory ? 74 : 42) * strength), .08f);
            EmitRing(position, victory ? new Color(1f, .86f, .55f, .62f) : new Color(1f, .72f, .38f, .52f),
                victory ? 27f : 17f, 0f);
        }

        public void Destruction(StageDefinition stage, Vector3 targetPosition, float strength)
        {
            Vector3 center = targetPosition + new Vector3(0f, 1.5f, 0f);
            Vector3[] offsets =
            {
                new Vector3(0f, 0f, 0f), new Vector3(-8f, 5f, 12f), new Vector3(8f, -1f, -13f),
                new Vector3(-2f, 7f, -5f), new Vector3(4f, -4f, 6f)
            };
            for (int i = 0; i < offsets.Length; i++)
            {
                int index = next++ % fire.Length;
                EmitAt(fire[index], center + offsets[i], Mathf.RoundToInt(54 * strength), .25f + i * .03f);
                EmitAt(smoke[index], center + offsets[i] + Vector3.up * 3f, Mathf.RoundToInt(34 * strength), .38f + i * .04f);
            }
            EmitAt(sparks, center + Vector3.up * 4f, Mathf.RoundToInt(140 * strength), .10f);
            EmitAt(sparks, center + new Vector3(-8f, 1f, 10f), Mathf.RoundToInt(70 * strength), .14f);
            EmitRing(center, new Color(1f, .88f, .58f, .70f), 44f, 0f);
            WaterSplash(new Vector3(targetPosition.x, 1.0f, targetPosition.z), strength * .8f, 26f);
            // late secondary blasts appear around the sinking wreck
            EmitAt(fire[(next++) % fire.Length], center + new Vector3(6f, -2f, 15f), Mathf.RoundToInt(38 * strength), .55f);
            EmitAt(smoke[(next++) % smoke.Length], center + new Vector3(-5f, 6f, -14f), Mathf.RoundToInt(28 * strength), .65f);
        }

        public void WaterSplash(Vector3 position, float strength, float ringSize = 13f)
        {
            EmitAt(splash, position + Vector3.up * .25f, Mathf.RoundToInt(60 * strength), .12f);
            EmitAt(splashMist, position + Vector3.up * .7f, Mathf.RoundToInt(26 * strength), .25f);
            EmitRing(position + Vector3.up * .15f, new Color(.86f, .96f, 1f, .42f), ringSize, 0f);
        }

        /// <summary>fx.ice_calving: authored crack sheets, falling spray/dust and water splash emitted when the
        /// legacy Calving chunks hazard becomes active. Cosmetic only (timing/collider untouched).</summary>
        public void CalvingBurst(Vector3 chunkPosition, Vector3 basePosition)
        {
            EmitAt(iceCrack, chunkPosition, 6, 0f);
            EmitAt(iceDust, chunkPosition + Vector3.down * .6f, 38, .05f);
            EmitAt(iceSpray, chunkPosition + Vector3.down * 1.0f, 30, .08f);
            Vector3 splashPoint = new Vector3(basePosition.x, .8f, basePosition.z + 3.0f);
            WaterSplash(splashPoint, .95f, 22f);
            EmitRing(basePosition + new Vector3(0f, 1.0f, 0f), new Color(.78f, .94f, 1f, .58f), 19f, 0f);
        }

        /// <summary>fx.lava_geyser: authored pressure steam, molten lava burst and ember spray emitted when a
        /// legacy Lava geyser hazard becomes active. Cosmetic only; warning telegraph and active timing untouched.</summary>
        public void GeyserBurst(Vector3 basePosition)
        {
            Vector3 mid = basePosition + Vector3.up * 7.0f;
            EmitAt(geyserSteam, mid + Vector3.up * 4.0f, 30, .04f);
            EmitAt(geyserLava, basePosition + Vector3.up * 1.5f, 24, .08f);
            EmitAt(geyserEmber, basePosition + Vector3.up * 3.0f, 34, .10f);
            EmitRing(basePosition + Vector3.up * .7f, new Color(1f, .52f, .16f, .58f), 21f, 0f);
        }

        private static void EmitAt(ParticleSystem system, Vector3 position, int count, float delay)
        {
            if (system == null || count <= 0) return;
            system.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
            system.transform.position = position;
            system.Play();
            system.Emit(count);
        }

        private void EmitRing(Vector3 position, Color color, float size, float delay)
        {
            if (shockwave == null) return;
            shockwave.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
            shockwave.transform.position = position;
            var main = shockwave.main;
            main.startColor = new ParticleSystem.MinMaxGradient(color);
            main.startSize = new ParticleSystem.MinMaxCurve(size * .65f, size);
            shockwave.Play();
            shockwave.Emit(1);
        }

        public void Clear()
        {
            dust.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
            sandSpray.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
            vapor.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
            embers.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
            launchSmoke.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
            foreach (ParticleSystem effect in fire) effect.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
            foreach (ParticleSystem effect in smoke) effect.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
            splash.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
            splashMist.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
            sparks.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
            shockwave.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
            iceCrack.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
            iceDust.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
            iceSpray.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
            geyserSteam.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
            geyserLava.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
            geyserEmber.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
        }

        private ParticleSystem Create(Transform parent, string name, bool loop, int max, Material material, Color color,
            float sizeMin, float sizeMax, float ageMin, float ageMax, float speedMin, float speedMax,
            ParticleSystemShapeType shapeType = ParticleSystemShapeType.Sphere, float radius = 1.8f, float angle = 12f,
            float gravity = 0f, float growth = 1f, bool fadeOut = true)
        {
            var container = new GameObject(name);
            container.transform.SetParent(parent, false);
            var effect = container.AddComponent<ParticleSystem>();
            effect.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
            var main = effect.main;
            main.playOnAwake = false;
            main.loop = loop;
            main.duration = loop ? 4 : 2;
            main.maxParticles = max;
            main.startColor = color;
            main.startSize = new ParticleSystem.MinMaxCurve(sizeMin, sizeMax);
            main.startLifetime = new ParticleSystem.MinMaxCurve(ageMin, ageMax);
            main.startSpeed = new ParticleSystem.MinMaxCurve(speedMin, speedMax);
            main.startRotation = new ParticleSystem.MinMaxCurve(0f, Mathf.PI * 2f);
            main.gravityModifier = gravity;
            main.simulationSpace = ParticleSystemSimulationSpace.World;
            var emission = effect.emission;
            emission.enabled = loop;
            emission.rateOverTime = 120;
            var shape = effect.shape;
            shape.shapeType = shapeType;
            shape.angle = angle;
            shape.radius = radius;
            if (fadeOut)
            {
                var fade = effect.colorOverLifetime;
                fade.enabled = true;
                var gradient = new Gradient();
                gradient.SetKeys(new[] { new GradientColorKey(Color.white, 0), new GradientColorKey(Color.gray, 1) },
                    new[] { new GradientAlphaKey(.95f, 0), new GradientAlphaKey(.62f, .4f), new GradientAlphaKey(0, 1) });
                fade.color = gradient;
            }
            if (Mathf.Abs(growth - 1f) > .01f)
            {
                var sol = effect.sizeOverLifetime;
                sol.enabled = true;
                sol.size = new ParticleSystem.MinMaxCurve(1f, new AnimationCurve(new Keyframe(0f, 1f), new Keyframe(1f, growth)));
            }
            var renderer = effect.GetComponent<ParticleSystemRenderer>();
            renderer.sharedMaterial = material;
            renderer.renderMode = ParticleSystemRenderMode.Billboard;
            return effect;
        }

        private static void Release(UnityEngine.Object obj)
        {
            if (obj == null) return;
            if (Application.isPlaying) UnityEngine.Object.Destroy(obj);
            else UnityEngine.Object.DestroyImmediate(obj);
        }

        public void Dispose()
        {
            Release(softMat); Release(exhaustMat);
            Release(launchDustMat); Release(fireMat);
            Release(smokeMat); Release(splashMat);
            Release(sparkMat); Release(ringMat);
            Release(arcticExhaustMat); Release(launchVaporMat);
            Release(volcanicExhaustMat); Release(ionExhaustMat);
            Release(iceCrackMat); Release(iceDustMat); Release(iceSprayMat);
            Release(geyserSteamMat); Release(geyserLavaMat); Release(geyserEmberMat);
            if (ownsFallback) Release(fallbackPuff);
        }
    }
}
