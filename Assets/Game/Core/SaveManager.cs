using System;
using System.IO;
using UnityEngine;

namespace RocketGame
{
    public sealed class SaveManager
    {
        private enum ReadStatus { Missing, Valid, Invalid, Unavailable, Newer }
        private readonly string path;
        private readonly string backup;
        private readonly string temporary;
        private bool warned;
        public bool IsReadOnly { get; private set; }

        public SaveManager(string directory)
        {
            path = Path.Combine(directory, "campaign.json");
            backup = path + ".bak";
            temporary = path + ".tmp";
        }

        public CampaignData Read()
        {
            ReadStatus current = ReadFile(path, out CampaignData data);
            if (current == ReadStatus.Valid) return data;
            ReadStatus previous = ReadFile(backup, out CampaignData recovered);
            IsReadOnly = current == ReadStatus.Newer || previous == ReadStatus.Newer;
            if (IsReadOnly) ReportReadOnly();
            return previous == ReadStatus.Valid ? recovered : new CampaignData();
        }

        public bool Write(CampaignData data)
        {
            ReadStatus current = ReadFile(path, out _);
            ReadStatus previous = ReadFile(backup, out _);
            IsReadOnly = IsReadOnly || current == ReadStatus.Newer || previous == ReadStatus.Newer;
            if (IsReadOnly)
            {
                ReportReadOnly();
                return false;
            }
            if (current == ReadStatus.Unavailable || previous == ReadStatus.Unavailable) return false;
            try
            {
                Directory.CreateDirectory(Path.GetDirectoryName(path));
                using (var stream = new FileStream(temporary, FileMode.Create, FileAccess.Write, FileShare.None))
                using (var writer = new StreamWriter(stream))
                {
                    writer.Write(JsonUtility.ToJson(data));
                    writer.Flush();
                    stream.Flush(true);
                }
                if (current == ReadStatus.Missing) File.Move(temporary, path);
                else File.Replace(temporary, path, current == ReadStatus.Valid ? backup : null);
                return true;
            }
            catch (Exception exception) when (exception is IOException || exception is UnauthorizedAccessException)
            {
                Debug.LogWarning("Campaign save failed: " + exception.Message);
                return false;
            }
        }

        private void ReportReadOnly()
        {
            if (warned) return;
            warned = true;
            Debug.LogWarning("The existing campaign was saved by a newer version. Progress in this session will not replace it.");
        }

        private static ReadStatus ReadFile(string filename, out CampaignData data)
        {
            data = null;
            try
            {
                string json = File.ReadAllText(filename).Trim();
                if (!json.StartsWith("{", StringComparison.Ordinal) || !json.EndsWith("}", StringComparison.Ordinal))
                    return ReadStatus.Invalid;
                var header = new SaveHeader();
                JsonUtility.FromJsonOverwrite(json, header);
                if (header.Version > CampaignData.LatestVersion) return ReadStatus.Newer;
                if (header.Version < 0 && header.Cash == long.MinValue) return ReadStatus.Invalid;
                data = new CampaignData();
                JsonUtility.FromJsonOverwrite(json, data);
                data.Normalize();
                return ReadStatus.Valid;
            }
            catch (FileNotFoundException) { return ReadStatus.Missing; }
            catch (DirectoryNotFoundException) { return ReadStatus.Missing; }
            catch (Exception exception) when (exception is IOException || exception is UnauthorizedAccessException)
            {
                return ReadStatus.Unavailable;
            }
            catch (Exception exception) when (exception is ArgumentException || exception is UnityException)
            {
                return ReadStatus.Invalid;
            }
        }

        [Serializable]
        private sealed class SaveHeader
        {
            public int Version = -1;
            public long Cash = long.MinValue;
        }
    }
}
