using System;
using System.IO;
using NUnit.Framework;

namespace RocketGame.Tests
{
    public class SaveManagerTests
    {
        [TestCase("{}")]
        [TestCase("{bad json")]
        public void UnrecognizableSavePreservesTheLastValidBackup(string invalid)
        {
            string directory = Path.Combine(Path.GetTempPath(), Guid.NewGuid().ToString("N"));
            try
            {
                var saves = new SaveManager(directory);
                saves.Write(new CampaignData { Cash = 260 });
                saves.Write(new CampaignData { Cash = 750 });
                string primary = Path.Combine(directory, "campaign.json");
                File.WriteAllText(primary, invalid);
                Assert.That(saves.Read().Cash, Is.EqualTo(260));
                saves.Write(new CampaignData { Cash = 410 });
                File.WriteAllText(primary, invalid);
                Assert.That(saves.Read().Cash, Is.EqualTo(260));
            }
            finally
            {
                if (Directory.Exists(directory)) Directory.Delete(directory, true);
            }
        }

        [Test]
        public void ANewerSaveCannotBeOverwrittenByTheCurrentGame()
        {
            string directory = Path.Combine(Path.GetTempPath(), Guid.NewGuid().ToString("N"));
            Directory.CreateDirectory(directory);
            try
            {
                string primary = Path.Combine(directory, "campaign.json");
                const string newer = "{\"Version\":42,\"Cash\":991}";
                File.WriteAllText(primary, newer);
                var saves = new SaveManager(directory);
                CampaignData campaign = saves.Read();
                Assert.That(saves.Write(campaign), Is.False);
                Assert.That(File.ReadAllText(primary), Is.EqualTo(newer));
            }
            finally
            {
                Directory.Delete(directory, true);
            }
        }

        [Test]
        public void OlderSavesUseDefaultGuideAndJoystickSettings()
        {
            string directory = Path.Combine(Path.GetTempPath(), Guid.NewGuid().ToString("N"));
            Directory.CreateDirectory(directory);
            try
            {
                File.WriteAllText(Path.Combine(directory, "campaign.json"),
                    "{\"Version\":1,\"Cash\":250,\"Missile\":2,\"Fuel\":1,\"Profit\":1}");
                CampaignData data = new SaveManager(directory).Read();
                Assert.That(data.Cash, Is.EqualTo(250));
                Assert.That(data.ShowGuides, Is.True, "Older saves keep route guides enabled.");
                Assert.That(data.FixedJoystick, Is.False, "Older saves keep the floating joystick.");
            }
            finally { Directory.Delete(directory, true); }
        }

        [Test]
        public void CorruptionRecoversTheLastValidBackup()
        {
            string directory = Path.Combine(Path.GetTempPath(), Guid.NewGuid().ToString("N"));
            try
            {
                var saves = new SaveManager(directory);
                saves.Write(new CampaignData { Cash = 500 });
                saves.Write(new CampaignData { Cash = 750 });
                File.WriteAllText(Path.Combine(directory, "campaign.json"), "{invalid");
                Assert.That(saves.Read().Cash, Is.EqualTo(500));
                saves.Write(new CampaignData { Cash = 800 });
                Assert.That(saves.Read().Cash, Is.EqualTo(800));
            }
            finally
            {
                if (Directory.Exists(directory)) Directory.Delete(directory, true);
            }
        }
    }
}
