using System;
using UnityEngine;

namespace RocketGame
{
    public sealed class FlightEffects : IDisposable
    {
        private readonly Material material;
        private readonly Texture2D texture;
        private readonly ParticleSystem[] fire = new ParticleSystem[3];
        private readonly ParticleSystem[] smoke = new ParticleSystem[3];
        private readonly ParticleSystem dust, vapor, embers, launchSmoke;
        private int next;

        public FlightEffects(Transform parent, Shader shader)
        {
            material = new Material(shader != null ? shader : Shader.Find("Universal Render Pipeline/Particles/Unlit"));
            material.SetFloat("_Surface", 1);
            material.SetFloat("_SrcBlend", 5);
            material.SetFloat("_DstBlend", 10);
            material.SetFloat("_ZWrite", 0);
            material.EnableKeyword("_SURFACE_TYPE_TRANSPARENT");
            material.renderQueue = 3000;
            const int size = 32;
            texture = new Texture2D(size, size, TextureFormat.RGBA32, false);
            var pixels = new Color32[size * size];
            for (int y = 0; y < size; y++)
            for (int x = 0; x < size; x++)
            {
                float d = Vector2.Distance(new Vector2(x, y), Vector2.one * 15.5f) / 15.5f;
                pixels[y * size + x] = new Color32(255, 255, 255, (byte)(255 * Mathf.Clamp01(1 - d * d)));
            }
            texture.SetPixels32(pixels);
            texture.Apply(false, true);
            material.SetTexture("_BaseMap", texture);
            dust = Create(parent, "Desert liftoff dust", false, 18, new Color(.85f, .63f, .43f, .55f), 1.9f, .43f, 3.8f);
            vapor = Create(parent, "Arctic launch vapor", false, 14, new Color(.80f, .94f, 1f, .58f), 2.05f, .52f, 4.3f);
            embers = Create(parent, "Volcanic ignition embers", false, 18, new Color(1f, .46f, .12f), .27f, .52f, 5.5f);
            launchSmoke = Create(parent, "Volcanic launch smoke", false, 12, new Color(.23f, .19f, .18f, .58f), 1.5f, .8f, 4);
            for (int i = 0; i < fire.Length; i++)
            {
                fire[i] = Create(parent, "Impact fire", false, 78, ArcadeArt.Amber, 3.1f, .68f, 27);
                smoke[i] = Create(parent, "Impact smoke", false, 42, new Color(.24f, .21f, .21f, .48f), 5.7f, 1.6f, 13);
            }
        }

        public ParticleSystem Exhaust(Transform parent)
        {
            return Create(parent, "Rocket exhaust", true, 96, ArcadeArt.Amber, 1.3f, .34f, 23);
        }

        public static void AttachExhaust(ParticleSystem effect, Transform nozzle, int stage, bool cosmetic)
        {
            effect.transform.SetParent(nozzle, false);
            effect.transform.SetLocalPositionAndRotation(Vector3.zero, Quaternion.identity);
            var main = effect.main;
            Color tint = stage switch
            {
                1 => new Color(.41f, .88f, 1f),
                2 => new Color(1f, .48f, .16f),
                3 => new Color(.35f, .73f, 1f),
                _ => new Color(1f, .66f, .17f)
            };
            Color plume = stage switch
            {
                1 => Color.white,
                2 => new Color32(255, 243, 196, 255),
                3 => new Color32(215, 243, 255, 255),
                _ => new Color32(255, 209, 102, 255)
            };
            main.startColor = cosmetic ? new ParticleSystem.MinMaxGradient(new Color(.22f, .88f, 1))
                : new ParticleSystem.MinMaxGradient(tint, plume);
            main.startSize = stage switch
            {
                1 => new ParticleSystem.MinMaxCurve(.42f, 1.09f),
                2 => new ParticleSystem.MinMaxCurve(.86f, 2.32f),
                3 => new ParticleSystem.MinMaxCurve(.31f, .80f),
                _ => new ParticleSystem.MinMaxCurve(.62f, 1.55f)
            };
            var shape = effect.shape;
            shape.angle = stage == 3 ? 4 : stage == 2 ? 17 : 10;
            shape.radius = stage == 3 ? .19f : .32f;
        }

        public void LaunchBurst(StageDefinition stage, Vector3 nozzlePosition, float strength)
        {
            ParticleSystem burst = stage.Id switch { 0 => dust, 1 => vapor, 2 => embers, _ => null };
            if (burst == null) return;
            burst.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
            burst.transform.position = stage.Id == 0
                ? stage.LaunchPosition + new Vector3(0, -1.05f, -1.65f) : nozzlePosition;
            burst.Play();
            burst.Emit(Mathf.RoundToInt(burst.main.maxParticles * strength));
            if (stage.Id == 2)
            {
                launchSmoke.transform.position = nozzlePosition;
                launchSmoke.Play();
                launchSmoke.Emit(Mathf.RoundToInt(launchSmoke.main.maxParticles * strength));
            }
        }

        public void Burst(Vector3 position, bool victory, float strength)
        {
            int index = next++ % fire.Length;
            Emit(fire[index], Mathf.RoundToInt((victory ? 75 : 48) * strength));
            Emit(smoke[index], Mathf.RoundToInt((victory ? 40 : 23) * strength));

            void Emit(ParticleSystem system, int count)
            {
                system.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
                system.transform.position = position;
                system.Play();
                system.Emit(count);
            }
        }

        public void Clear()
        {
            dust.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
            vapor.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
            embers.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
            launchSmoke.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
            foreach (ParticleSystem effect in fire) effect.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
            foreach (ParticleSystem effect in smoke) effect.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
        }

        private ParticleSystem Create(Transform parent, string name, bool loop, int max, Color color, float size, float age, float speed)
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
            main.startSize = new ParticleSystem.MinMaxCurve(size * .5f, size * 1.4f);
            main.startLifetime = new ParticleSystem.MinMaxCurve(age * .55f, age);
            main.startSpeed = new ParticleSystem.MinMaxCurve(speed * .42f, speed);
            main.simulationSpace = ParticleSystemSimulationSpace.World;
            var emission = effect.emission;
            emission.enabled = loop;
            emission.rateOverTime = 120;
            var shape = effect.shape;
            shape.shapeType = loop ? ParticleSystemShapeType.Cone : ParticleSystemShapeType.Sphere;
            shape.angle = 12;
            shape.radius = loop ? .32f : 1.8f;
            var fade = effect.colorOverLifetime;
            fade.enabled = true;
            var gradient = new Gradient();
            gradient.SetKeys(new[] { new GradientColorKey(Color.white, 0), new GradientColorKey(Color.gray, 1) },
                new[] { new GradientAlphaKey(.95f, 0), new GradientAlphaKey(.62f, .4f), new GradientAlphaKey(0, 1) });
            fade.color = gradient;
            effect.GetComponent<ParticleSystemRenderer>().sharedMaterial = material;
            return effect;
        }

        public void Dispose()
        {
            UnityEngine.Object.Destroy(material);
            UnityEngine.Object.Destroy(texture);
        }
    }
}
