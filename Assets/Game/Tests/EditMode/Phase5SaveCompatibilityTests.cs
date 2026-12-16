using System;
using System.IO;
using NUnit.Framework;
using UnityEngine;

namespace RocketGame.Tests
{
    /// <summary>Phase 5 old-save compatibility contracts: save schema stays Version 1; pre-version and older
    /// partial saves load with safe defaults, the campaign-complete device save loads without data loss,
    /// round-trips are lossless, and newer-version saves stay read-only (temporary progress, never overwritten).</summary>
    public sealed class Phase5SaveCompatibilityTests
    {
        private static string NewDirectory()
        {
            string directory = Path.Combine(Path.GetTempPath(), "RocketSaveP5_" + Guid.NewGuid().ToString("N"));
            Directory.CreateDirectory(directory);
            return directory;
        }

        private static void Cleanup(string directory)
        {
            if (Directory.Exists(directory)) Directory.Delete(directory, true);
        }

        [Test]
        public void PreVersionSaveWithCashLoadsWithDefaultsAndRoundTrips()
        {
            string directory = NewDirectory();
            try
            {
                // Older save written before the Version field existed: only Cash/Missile and an empty Records list.
                File.WriteAllText(Path.Combine(directory, "campaign.json"),
                    "{\"Cash\":1234,\"Missile\":3,\"Records\":[]}");
                var saves = new SaveManager(directory);
                CampaignData data = saves.Read();
                Assert.That(saves.IsReadOnly, Is.False);
                Assert.That(data.Version, Is.EqualTo(CampaignData.LatestVersion));
                Assert.That(data.Cash, Is.EqualTo(1234));
                Assert.That(data.Missile, Is.EqualTo(3));
                Assert.That(data.Fuel, Is.EqualTo(1), "missing upgrade field keeps default level 1");
                Assert.That(data.Profit, Is.EqualTo(1));
                Assert.That(data.Records.Length, Is.EqualTo(4), "missing record slots are rebuilt");
                Assert.That(data.ShowGuides, Is.True, "older saves keep route guides enabled");
                Assert.That(data.FixedJoystick, Is.False, "older saves keep the floating joystick");
                Assert.That(data.Quality, Is.EqualTo(0));
                Assert.That(data.FrameRate, Is.EqualTo(0));
                Assert.That(saves.Write(data), Is.True);
                CampaignData reread = new SaveManager(directory).Read();
                Assert.That(reread.Cash, Is.EqualTo(1234));
                Assert.That(reread.Missile, Is.EqualTo(3));
                Assert.That(reread.Version, Is.EqualTo(1));
            }
            finally { Cleanup(directory); }
        }

        [Test]
        public void OlderSchemaMissingNewerSettingsPreservesAllKnownFields()
        {
            string directory = NewDirectory();
            try
            {
                File.WriteAllText(Path.Combine(directory, "campaign.json"),
                    "{\"Version\":1,\"Cash\":250,\"Missile\":2,\"Fuel\":3,\"Profit\":4,\"CurrentStage\":1," +
                    "\"UnlockedStage\":2,\"CompletedStages\":1,\"Flights\":12,\"Purchases\":2,\"NewRecords\":1," +
                    "\"LifetimeMeters\":9500,\"InvertPitch\":true,\"Vibration\":false,\"Sensitivity\":1.25," +
                    "\"Records\":[{\"Meters\":1200,\"CrashMeters\":900,\"X\":1,\"Y\":2,\"Z\":3}]}");
                var saves = new SaveManager(directory);
                CampaignData data = saves.Read();
                Assert.That(data.Cash, Is.EqualTo(250));
                Assert.That(data.Missile, Is.EqualTo(2));
                Assert.That(data.Fuel, Is.EqualTo(3));
                Assert.That(data.Profit, Is.EqualTo(4));
                Assert.That(data.CompletedStages, Is.EqualTo(1));
                Assert.That(data.UnlockedStage, Is.EqualTo(2));
                Assert.That(data.Records[0].Meters, Is.EqualTo(1200));
                Assert.That(data.Records[0].CrashMeters, Is.EqualTo(900));
                Assert.That(data.Records[0].Z, Is.EqualTo(3f));
                Assert.That(data.Records[1].Meters, Is.EqualTo(0));
                Assert.That(data.ShowGuides, Is.True);
                Assert.That(data.FixedJoystick, Is.False);
                Assert.That(data.Challenge, Is.False, "challenge stays locked until all four stages are complete");
                Assert.That(saves.Write(data), Is.True);
                CampaignData reread = new SaveManager(directory).Read();
                Assert.That(reread.InvertPitch, Is.True);
                Assert.That(reread.Vibration, Is.False);
                Assert.That(reread.Sensitivity, Is.EqualTo(1.25f).Within(0.0001f));
                Assert.That(reread.Records[0].Meters, Is.EqualTo(1200));
                Assert.That(reread.UnlockedStage, Is.EqualTo(2));
            }
            finally { Cleanup(directory); }
        }

        [Test]
        public void CampaignCompleteDeviceSaveFixtureLoadsWithAllProgressPreserved()
        {
            const string deviceSave =
                "{\"Version\":1,\"Cash\":570638,\"Missile\":9,\"Fuel\":5,\"Profit\":1,\"CurrentStage\":2,\"UnlockedStage\":3," +
                "\"CompletedStages\":15,\"Flights\":205,\"Purchases\":12,\"NewRecords\":6,\"ClaimedMissions\":0," +
                "\"OwnedCosmetics\":1,\"EquippedCosmetics\":1,\"LifetimeMeters\":522110,\"InvertPitch\":false," +
                "\"Challenge\":false,\"Vibration\":true,\"FixedJoystick\":false,\"ShowGuides\":true,\"Sensitivity\":1.0," +
                "\"Volume\":1.0,\"Music\":0.699999988079071,\"Effects\":1.0,\"Quality\":0,\"FrameRate\":0," +
                "\"Records\":[" +
                "{\"Meters\":1200,\"CrashMeters\":1200,\"X\":73.30228424072266,\"Y\":34.97633361816406,\"Z\":1480.189697265625}," +
                "{\"Meters\":2500,\"CrashMeters\":2500,\"X\":0.0,\"Y\":224.33645629882813,\"Z\":2783.23974609375}," +
                "{\"Meters\":4500,\"CrashMeters\":4500,\"X\":0.0,\"Y\":131.73306274414063,\"Z\":4780.974609375}," +
                "{\"Meters\":7000,\"CrashMeters\":7000,\"X\":0.0,\"Y\":-4.76837158203125e-7,\"Z\":7054.03955078125}]}";
            string directory = NewDirectory();
            try
            {
                File.WriteAllText(Path.Combine(directory, "campaign.json"), deviceSave);
                var saves = new SaveManager(directory);
                CampaignData data = saves.Read();
                Assert.That(saves.IsReadOnly, Is.False);
                Assert.That(CampaignData.LatestVersion, Is.EqualTo(1), "save schema version remains 1");
                Assert.That(data.Cash, Is.EqualTo(570638));
                Assert.That(data.Missile, Is.EqualTo(9));
                Assert.That(data.Fuel, Is.EqualTo(5));
                Assert.That(data.Profit, Is.EqualTo(1));
                Assert.That(data.CurrentStage, Is.EqualTo(2));
                Assert.That(data.UnlockedStage, Is.EqualTo(3), "all four maps stay unlocked");
                Assert.That(data.CompletedStages, Is.EqualTo(15), "campaign completion bitmask stays 15");
                Assert.That(data.Flights, Is.EqualTo(205));
                Assert.That(data.Purchases, Is.EqualTo(12));
                Assert.That(data.NewRecords, Is.EqualTo(6));
                Assert.That(data.OwnedCosmetics, Is.EqualTo(1));
                Assert.That(data.EquippedCosmetics, Is.EqualTo(1));
                Assert.That(data.LifetimeMeters, Is.EqualTo(522110));
                Assert.That(data.Quality, Is.EqualTo(0));
                Assert.That(data.FrameRate, Is.EqualTo(0));
                Assert.That(data.ShowGuides, Is.True);
                Assert.That(data.FixedJoystick, Is.False);
                for (int stage = 0; stage < 4; stage++)
                {
                    Assert.That(data.Records[stage].Meters, Is.EqualTo(new[] { 1200, 2500, 4500, 7000 }[stage]));
                    Assert.That(data.HasCompleted(stage), Is.True);
                }
                Assert.That(Path.GetFileName(Path.Combine(directory, "campaign.json")), Is.EqualTo("campaign.json"));
                Assert.That(saves.Write(data), Is.True);
                string written = File.ReadAllText(Path.Combine(directory, "campaign.json"));
                CampaignData reread = new SaveManager(directory).Read();
                Assert.That(reread.Cash, Is.EqualTo(570638));
                Assert.That(reread.CompletedStages, Is.EqualTo(15));
                Assert.That(reread.Records[3].Z, Is.EqualTo(7054.03955078125f).Within(0.05f));
                Assert.That(reread.Records[3].Y, Is.EqualTo(0f).Within(0.01f));
                Assert.That(written, Does.Contain("\"Version\":1"));
            }
            finally { Cleanup(directory); }
        }

        [Test]
        public void NewerVersionPrimaryOrBackupIsReadOnlyAndNeverOverwritten()
        {
            string directory = NewDirectory();
            try
            {
                string primary = Path.Combine(directory, "campaign.json");
                string backup = Path.Combine(directory, "campaign.json.bak");
                const string newer = "{\"Version\":42,\"Cash\":991}";
                File.WriteAllText(primary, newer);
                var saves = new SaveManager(directory);
                CampaignData campaign = saves.Read();
                Assert.That(saves.IsReadOnly, Is.True, "newer primary save must force temporary/read-only progress");
                Assert.That(campaign.Cash, Is.EqualTo(new CampaignData().Cash), "newer primary is not loaded");
                Assert.That(saves.Write(campaign), Is.False);
                Assert.That(File.ReadAllText(primary), Is.EqualTo(newer), "newer primary save must never be overwritten");
                Assert.That(File.Exists(backup), Is.False, "no backup is written while read-only");

                // Newer backup with missing primary also keeps the session read-only.
                File.Delete(primary);
                File.WriteAllText(backup, newer);
                var saves2 = new SaveManager(directory);
                CampaignData campaign2 = saves2.Read();
                Assert.That(saves2.IsReadOnly, Is.True);
                Assert.That(saves2.Write(campaign2), Is.False);
                Assert.That(File.ReadAllText(backup), Is.EqualTo(newer));
                Assert.That(File.Exists(primary), Is.False);
            }
            finally { Cleanup(directory); }
        }

        [Test]
        public void OldSaveCorruptionStillRecoversLastValidBackup()
        {
            string directory = NewDirectory();
            try
            {
                string primary = Path.Combine(directory, "campaign.json");
                var saves = new SaveManager(directory);
                File.WriteAllText(primary, "{\"Version\":1,\"Cash\":500,\"Missile\":2}");
                CampaignData first = saves.Read();
                Assert.That(saves.Write(first), Is.True);
                first.Cash = 750;
                Assert.That(saves.Write(first), Is.True);
                File.WriteAllText(primary, "{broken");
                var recovered = new SaveManager(directory);
                CampaignData data = recovered.Read();
                Assert.That(recovered.IsReadOnly, Is.False);
                Assert.That(data.Cash, Is.EqualTo(500), "backup from the previous valid save is recovered");
                Assert.That(data.Missile, Is.EqualTo(2));
                Assert.That(recovered.Write(data), Is.True);
                Assert.That(new SaveManager(directory).Read().Cash, Is.EqualTo(500));
            }
            finally { Cleanup(directory); }
        }
    }
}
