using System;
using System.Collections.Generic;
using System.IO;
using System.Text;
using UnityEditor;
using UnityEngine;

namespace RocketGame.Editor
{
    /// <summary>Phase 4 shared content builder: imports the original procedural pickup chime
    /// (Assets/Game/Content/Hardware/Shared/Audio/ui_pickup.wav) with PCM/DecompressOnLoad/preload settings and
    /// assigns it as StageDefinition.PickupClip on all four stage configs (Stage01-04) so every stage's Cash Core
    /// pickup plays the same shared authored clip. Preserves all other config fields (rockets, launchers,
    /// EnvironmentHardware, AmbientLoop, VictoryCue, Desert Phase 0.5 audio).</summary>
    public static class Phase4ContentBuilder
    {
        private const string LogPath = "docs/real-hardware/phase4/content-build-log.txt";
        private const string PickupWav = "Assets/Game/Content/Hardware/Shared/Audio/ui_pickup.wav";

        private static readonly string[] ConfigPaths =
        {
            "Assets/Game/Levels/Stage01_DesertOutpost/Stage01_DesertOutpost_Config.asset",
            "Assets/Game/Levels/Stage02_ArcticHarbor/Stage02_ArcticHarbor_Config.asset",
            "Assets/Game/Levels/Stage03_VolcanicCanyon/Stage03_VolcanicCanyon_Config.asset",
            "Assets/Game/Levels/Stage04_MegapolisAtoll/Stage04_MegapolisAtoll_Config.asset",
        };

        private static readonly StringBuilder Log = new StringBuilder();

        [MenuItem("Rocket Game/Build Phase 4 Content")]
        public static void BuildPhase4Content() => BatchPhase4AssetsOnly();

        /// <summary>Data-only entry point (no graphics device needed):
        /// Batch: -batchmode -nographics -quit -executeMethod RocketGame.Editor.Phase4ContentBuilder.BatchPhase4AssetsOnly</summary>
        public static void BatchPhase4AssetsOnly()
        {
            Log.Clear();
            Directory.CreateDirectory(Path.GetDirectoryName(LogPath));
            try
            {
                if (!File.Exists(Path.Combine(Application.dataPath, "..", PickupWav)))
                    throw new FileNotFoundException("Missing Phase 4 pickup WAV: " + PickupWav + " (run build_phase4_audio.py)");
                AssetDatabase.ImportAsset(PickupWav, ImportAssetOptions.ForceSynchronousImport);
                if (AssetImporter.GetAtPath(PickupWav) is AudioImporter imp)
                {
                    AudioImporterSampleSettings settings = imp.defaultSampleSettings;
                    settings.loadType = AudioClipLoadType.DecompressOnLoad;
                    settings.compressionFormat = AudioCompressionFormat.PCM;
                    settings.preloadAudioData = true;
                    imp.defaultSampleSettings = settings;
                    imp.SaveAndReimport();
                }
                AudioClip clip = AssetDatabase.LoadAssetAtPath<AudioClip>(PickupWav);
                if (clip == null) throw new InvalidOperationException("Pickup WAV failed to import as AudioClip: " + PickupWav);
                string guid = AssetDatabase.AssetPathToGUID(PickupWav);
                Log.AppendLine($"Imported {PickupWav} guid={guid} length={clip.length:F3}s freq={clip.frequency} ch={clip.channels} loadType={clip.loadType} preload={clip.preloadAudioData}");

                foreach (string path in ConfigPaths)
                {
                    StageDefinition cfg = AssetDatabase.LoadAssetAtPath<StageDefinition>(path);
                    if (cfg == null) throw new InvalidOperationException("Stage config missing: " + path);
                    cfg.PickupClip = clip;
                    EditorUtility.SetDirty(cfg);
                    AssetDatabase.SaveAssetIfDirty(cfg);
                    Log.AppendLine($"Wired {path}: PickupClip={PickupWav} guid={guid} (stage Id={cfg.Id})");
                }
                AssetDatabase.SaveAssets();
                Log.AppendLine("RESULT: PASS");
            }
            catch (Exception ex)
            {
                Log.AppendLine("EXCEPTION: " + ex);
                Log.AppendLine("RESULT: FAIL");
                File.WriteAllText(LogPath, Log.ToString());
                throw;
            }
            File.WriteAllText(LogPath, Log.ToString());
            Debug.Log("Phase4ContentBuilder complete. Log: " + LogPath);
        }
    }
}
