using System;
using UnityEngine;

namespace RocketGame
{
    public sealed class ArcadeAudio : MonoBehaviour
    {
        private const int Rate = 22050;
        private AudioSource engine, sounds, music, ambience;
        private AudioClip click, impact, victory, engineLoop, musicLoop, stageCue;
        private AudioClip impactClip, servoClip;
        private AudioClip pickupClip, pickupFallback;
        private float effectVolume, speed = .6f;
        private bool engineOn, suspended;

        /// <summary>Diagnostics for tests: number of Pickup() triggers since the component was created.</summary>
        public int PickupCount { get; private set; }
        public AudioClip ActivePickupClip => pickupClip;

        private void Awake()
        {
            engine = Source(true);
            sounds = Source(false);
            music = Source(true);
            ambience = Source(true);
            engineLoop = Clip("Rocket rumble", 1, (time, index) =>
                (Mathf.Sin(2 * Mathf.PI * 64 * time) * .30f + Noise(index) * .32f) * (.82f + Mathf.Sin(18.85f * time) * .18f));
            click = Clip("Menu click", .115f, (time, index) => Mathf.Sin(2 * Mathf.PI * (680 - time * 1400) * time) * Mathf.Exp(-34 * time) * .42f);
            impact = Clip("Impact", .7f, (time, index) => (Noise(index) * .44f + Mathf.Sin(260 * time) * .28f) * Mathf.Exp(-6.4f * time));
            victory = Clip("Victory", 1.15f, (time, index) => (Mathf.Sin(2 * Mathf.PI * 392 * time) +
                Mathf.Sin(2 * Mathf.PI * 494 * time) + Mathf.Sin(2 * Mathf.PI * 587 * time)) * .12f * Mathf.Exp(-2.8f * time));
            musicLoop = Clip("Hangar ambience", 8, (time, index) => (Mathf.Sin(2 * Mathf.PI * 110 * time) +
                Mathf.Sin(2 * Mathf.PI * 165 * time) * .6f) * .055f * Mathf.Pow(Mathf.Sin(Mathf.PI * time / 8), 2));
            engine.clip = engineLoop;
            music.clip = musicLoop;
            impactClip = impact;
            pickupFallback = Clip("Pickup fallback", .52f, (time, index) =>
            {
                float first = Mathf.Sin(2 * Mathf.PI * 1174.66f * time) * Mathf.Exp(-8.2f * time);
                float d = Mathf.Max(0f, time - .08f);
                float second = time >= .08f ? Mathf.Sin(2 * Mathf.PI * 1567.98f * d) * Mathf.Exp(-7.6f * d) * .9f : 0f;
                return (first + second + first * .22f * Mathf.Sin(2 * Mathf.PI * 2349.32f * time)) * .7f;
            });
            pickupClip = pickupFallback;
        }

        public void Configure(CampaignData data)
        {
            AudioListener.volume = data.Volume;
            effectVolume = data.Effects;
            engine.volume = effectVolume * speed;
            music.volume = data.Music;
            ambience.volume = effectVolume * .35f;
            if (!music.isPlaying && music.volume > 0) music.Play();
            if (music.volume == 0) music.Stop();
        }

        public void SetStage(StageDefinition stage)
        {
            ambience.Stop();
            sounds.Stop();
            ambience.clip = stage != null ? stage.AmbientLoop : null;
            stageCue = stage != null ? stage.VictoryCue : null;
            engine.clip = stage != null && stage.EngineLoop != null ? stage.EngineLoop : engineLoop;
            impactClip = stage != null && stage.ImpactClip != null ? stage.ImpactClip : impact;
            servoClip = stage != null ? stage.LaunchServo : null;
            pickupClip = stage != null && stage.PickupClip != null ? stage.PickupClip : pickupFallback;
            if (ambience.clip != null) ambience.Play();
        }

        public void LaunchServo()
        {
            if (servoClip != null) sounds.PlayOneShot(servoClip, effectVolume);
        }

        /// <summary>Plays the shared authored pickup chime once per collected Cash Core. Null-safe: falls back to
        /// the built-in procedural chime when a stage has no PickupClip assigned.</summary>
        public void Pickup()
        {
            if (sounds == null) return;
            if (pickupClip == null) pickupClip = pickupFallback;
            if (pickupClip == null) return;
            sounds.PlayOneShot(pickupClip, effectVolume);
            PickupCount++;
        }

        public void SetEngine(bool active)
        {
            engineOn = active;
            if (engineOn && !suspended && !engine.isPlaying) engine.Play();
            if (!engineOn) engine.Stop();
        }

        public void SuspendEngine(bool suspend)
        {
            suspended = suspend;
            if (suspend) engine.Pause();
            else if (engineOn) engine.UnPause();
        }

        public void SetSpeed(float velocity)
        {
            speed = Mathf.Clamp(.32f + velocity * .003f, .32f, .8f);
            engine.volume = speed * effectVolume;
            engine.pitch = Mathf.Clamp(.72f + velocity * .0035f, .72f, 1.6f);
        }

        public void Click() => sounds.PlayOneShot(click, effectVolume);
        public void Impact(bool won)
        {
            sounds.PlayOneShot(impactClip != null ? impactClip : impact, effectVolume);
            if (won) sounds.PlayOneShot(stageCue != null ? stageCue : victory, effectVolume * .78f);
        }

        private AudioSource Source(bool loop)
        {
            AudioSource source = gameObject.AddComponent<AudioSource>();
            source.playOnAwake = false;
            source.loop = loop;
            return source;
        }

        private static AudioClip Clip(string name, float duration, Func<float, int, float> sample)
        {
            var samples = new float[Mathf.CeilToInt(duration * Rate)];
            for (int i = 0; i < samples.Length; i++) samples[i] = sample(i / (float)Rate, i);
            AudioClip clip = AudioClip.Create(name, samples.Length, 1, Rate, false);
            clip.SetData(samples, 0);
            return clip;
        }

        private static float Noise(int index)
        {
            unchecked
            {
                uint hash = ((uint)index + 97) * 1664525 + 1013904223;
                hash ^= hash >> 11;
                hash *= 2246822519U;
                return (hash & 65535) / 32767.5f - 1;
            }
        }

        private void OnDestroy()
        {
            Destroy(click);
            Destroy(impact);
            Destroy(victory);
            Destroy(engineLoop);
            Destroy(musicLoop);
            Destroy(pickupFallback);
        }
    }
}
