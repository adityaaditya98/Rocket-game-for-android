#if DEVELOPMENT_BUILD
using System;
using System.Collections.Generic;
using System.Globalization;
using System.Text;
using UnityEngine;

namespace RocketGame
{
    /// <summary>Development-build-only frame timing probe. Logs ROCKET_FRAME_PROBE summaries to logcat every 5 s.</summary>
    public sealed class Phase0FrameProbe : MonoBehaviour
    {
        private const float WindowSeconds = 5f;
        private readonly FrameTiming[] latest = new FrameTiming[1];
        private readonly List<float> frame = new List<float>(512);
        private readonly List<float> cpu = new List<float>(512);
        private float windowStart;
        private float nextStatePoll;
        private int windowFramesFlying;
        private bool flying;
        private RocketController rocket;
        private ulong lastCpuComplete, lastFrameStart;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        private static void Install()
        {
            if (GameObject.Find("Phase0FrameProbe") != null) return;
            var host = new GameObject("Phase0FrameProbe");
            DontDestroyOnLoad(host);
            host.AddComponent<Phase0FrameProbe>();
        }

        private void Start()
        {
            windowStart = Time.unscaledTime;
            nextStatePoll = Time.unscaledTime + .1f;
        }

        private void Update()
        {
            if (Time.unscaledTime >= nextStatePoll)
            {
                nextStatePoll = Time.unscaledTime + .1f;
                rocket = FindFirstObjectByType<RocketController>();
                bool flyingNow = rocket != null && rocket.Flying;
                if (flyingNow != flying)
                {
                    flying = flyingNow;
                    Debug.Log("ROCKET_FRAME_PROBE event=" + (flying ? "flight_start" : "flight_end") +
                              " t=" + Time.unscaledTime.ToString("F2", CultureInfo.InvariantCulture));
                }
            }

            float dtMs = Time.unscaledDeltaTime * 1000f;
            if (dtMs > 0f && dtMs < 2000f)
            {
                frame.Add(dtMs);
                if (flying) windowFramesFlying++;
            }

            // Ask for the newest frame timing only; deduplicate by frame-complete/start timestamps so
            // histories returned on consecutive Updates cannot inflate the sample set.
            FrameTimingManager.CaptureFrameTimings();
            uint count = FrameTimingManager.GetLatestTimings(1u, latest);
            if (count > 0)
            {
                FrameTiming timing = latest[0];
                bool isNew = timing.cpuTimeFrameComplete != lastCpuComplete || timing.frameStartTimestamp != lastFrameStart;
                if (isNew)
                {
                    lastCpuComplete = timing.cpuTimeFrameComplete;
                    lastFrameStart = timing.frameStartTimestamp;
                    cpu.Add((float)timing.cpuFrameTime);
                }
            }

            if (Time.unscaledTime - windowStart >= WindowSeconds) Flush("periodic");
        }

        private void OnApplicationQuit() => Flush("quit");

        private void OnDisable()
        {
            if (flying)
            {
                flying = false;
                Debug.Log("ROCKET_FRAME_PROBE event=flight_end t=" + Time.unscaledTime.ToString("F2", CultureInfo.InvariantCulture));
            }
        }

        private void Flush(string reason)
        {
            if (frame.Count > 0)
            {
                float flightPct = 100f * windowFramesFlying / frame.Count;
                string context = flightPct >= 99.5f ? "flight" : flightPct <= .5f ? "hangar" : "mixed";
                var line = new StringBuilder();
                line.Append("ROCKET_FRAME_PROBE reason=").Append(reason)
                    .Append(" t=").Append(Time.unscaledTime.ToString("F2", CultureInfo.InvariantCulture))
                    .Append(" context=").Append(context)
                    .Append(" flightPct=").Append(flightPct.ToString("F1", CultureInfo.InvariantCulture))
                    .Append(" dtAvg=").Append(Avg(frame).ToString("F2", CultureInfo.InvariantCulture))
                    .Append(" jank17=").Append(Over(frame, 17.0f).ToString("F1", CultureInfo.InvariantCulture))
                    .Append(" jank33=").Append(Over(frame, 33.34f).ToString("F1", CultureInfo.InvariantCulture))
                    .Append(" jank50=").Append(Over(frame, 50f).ToString("F1", CultureInfo.InvariantCulture))
                    .Append(" frameN=").Append(frame.Count).Append(" frame=").Append(Triplet(frame))
                    .Append(" cpuN=").Append(cpu.Count).Append(" cpu=").Append(Triplet(cpu));
                Debug.Log(line.ToString());
            }
            frame.Clear();
            cpu.Clear();
            windowFramesFlying = 0;
            windowStart = Time.unscaledTime;
        }

        private static string Triplet(List<float> values)
        {
            if (values.Count == 0) return "n/a";
            values.Sort();
            return string.Format(CultureInfo.InvariantCulture, "{0:F1}/{1:F1}/{2:F1}",
                Percentile(values, .50f), Percentile(values, .90f), Percentile(values, .99f));
        }

        private static float Percentile(List<float> sorted, float p)
        {
            int index = Mathf.Clamp(Mathf.CeilToInt(p * sorted.Count) - 1, 0, sorted.Count - 1);
            return sorted[index];
        }

        private static float Avg(List<float> values)
        {
            if (values.Count == 0) return 0f;
            float sum = 0f;
            for (int i = 0; i < values.Count; i++) sum += values[i];
            return sum / values.Count;
        }

        private static float Over(List<float> values, float ms)
        {
            if (values.Count == 0) return 0f;
            int count = 0;
            for (int i = 0; i < values.Count; i++) if (values[i] > ms) count++;
            return 100f * count / values.Count;
        }
    }
}
#endif
