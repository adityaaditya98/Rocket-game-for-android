using System;
using System.IO;
using System.Text;
using UnityEditor;
using UnityEngine;

namespace RocketGame.Editor
{
    internal static class StageAudioAssets
    {
        private const int Rate = 22050;

        public static void Generate(string folder, StageDefinition stage)
        {
            // Always keep the procedural fallback assets present, but never overwrite authored hardware-phase
            // assignments (Desert Phase 0.5 / Phase 3 stage ambience, Phase 4 PickupClip) when ProjectSetup runs
            // GenerateStages again during repeat-generation / Initialize.
            AudioClip generatedAmbience = Create(folder + "/Generated_Ambience.wav", 3, (time, sample) =>
            {
                double envelope = Math.Pow(Math.Sin(Math.PI * time / 3), 2);
                double drift = Math.Sin(2 * Math.PI * (38 + stage.Id * 9) * time) * 0.12;
                double texture = Noise(sample + 13 * stage.Id) * 0.22;
                double rhythm = 0.65 + 0.35 * Math.Cos((stage.Id + 1) * 2 * Math.PI * time / 3);
                return (drift + texture * rhythm) * envelope;
            });
            AudioClip generatedVictory = Create(folder + "/Generated_ClearTone.wav", 0.85, (time, sample) =>
            {
                double pitch = 180 + stage.Id * 36;
                double tone = Math.Sin(2 * Math.PI * time * pitch) + 0.36 * Math.Sin(2 * Math.PI * time * pitch * 1.51);
                return (tone * 0.32 + Noise(sample) * 0.23) * Math.Exp(-(4.8 + stage.Id * 0.4) * time);
            });
            if (stage.AmbientLoop == null) stage.AmbientLoop = generatedAmbience;
            if (stage.VictoryCue == null) stage.VictoryCue = generatedVictory;
        }

        private static AudioClip Create(string path, double duration, Func<double, int, double> sample)
        {
            AudioClip existing = AssetDatabase.LoadAssetAtPath<AudioClip>(path);
            if (existing != null) return existing;
            int samples = (int)Math.Ceiling(Rate * duration);
            using (var writer = new BinaryWriter(File.Create(path), Encoding.ASCII))
            {
                WriteTag("RIFF"); writer.Write(36 + samples * 2);
                WriteTag("WAVE");
                WriteTag("fmt ");
                writer.Write(16); writer.Write((short)1); writer.Write((short)1);
                writer.Write(Rate); writer.Write(Rate * 2); writer.Write((short)2); writer.Write((short)16);
                WriteTag("data"); writer.Write(samples * 2);
                for (int i = 0; i < samples; i++)
                    writer.Write((short)(Math.Max(-1, Math.Min(1, sample(i / (double)Rate, i))) * short.MaxValue));

                void WriteTag(string tag) => writer.Write(Encoding.ASCII.GetBytes(tag));
            }
            AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceSynchronousImport);
            return AssetDatabase.LoadAssetAtPath<AudioClip>(path);
        }

        private static double Noise(int sample)
        {
            unchecked
            {
                uint value = ((uint)sample + 739U) * 3266489917U;
                value = (value ^ (value >> 16)) * 2246822519U;
                return (value & 65535U) / 32767.5 - 1;
            }
        }
    }
}
