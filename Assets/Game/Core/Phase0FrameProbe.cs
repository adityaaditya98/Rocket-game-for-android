#if DEVELOPMENT_BUILD
using System;
using System.Collections.Generic;
using System.Globalization;
using System.Text;
using Unity.Profiling;
using UnityEngine;

namespace RocketGame
{
    /// <summary>Development-build-only frame timing and rendering/memory diagnostics probe. Logs ROCKET_FRAME_PROBE
    /// summaries to logcat every 5 s. The whole file is excluded from non-development builds by DEVELOPMENT_BUILD.
    /// The rendering/memory counters are diagnostic only; they never change gameplay, quality settings or assets.</summary>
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
        private GameBootstrap bootstrap;
        private QualityManager quality;
        private GameState lastLoggedState = (GameState)(-1);
        private int lastLoggedStage = -2;
        private ulong lastCpuComplete, lastFrameStart;
        private ProfilerRecorder drawRecorder, setPassRecorder, triangleRecorder, textureMemoryRecorder;
        private double drawSum, setPassSum, triangleSum;
        private long drawMax, setPassMax, triangleMax, textureMemoryMax;
        private int drawSamples, setPassSamples, triangleSamples;
        private readonly List<string> spikes = new List<string>(16);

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
            drawRecorder = ProfilerRecorder.StartNew(ProfilerCategory.Render, "Draw Calls Count");
            setPassRecorder = ProfilerRecorder.StartNew(ProfilerCategory.Render, "SetPass Calls Count");
            triangleRecorder = ProfilerRecorder.StartNew(ProfilerCategory.Render, "Triangles Count");
            textureMemoryRecorder = ProfilerRecorder.StartNew(ProfilerCategory.Memory, "Texture Memory");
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
                if (bootstrap == null) bootstrap = FindFirstObjectByType<GameBootstrap>();
                if (bootstrap != null)
                {
                    GameState state = bootstrap.State;
                    int stage = bootstrap.Data != null ? bootstrap.Data.CurrentStage : -1;
                    if (state != lastLoggedState || stage != lastLoggedStage)
                    {
                        lastLoggedState = state;
                        lastLoggedStage = stage;
                        Debug.Log("ROCKET_FRAME_PROBE event=state t=" + Time.unscaledTime.ToString("F2", CultureInfo.InvariantCulture) +
                                  " state=" + state + " stage=" + stage);
                    }
                }
            }

            float dtMs = Time.unscaledDeltaTime * 1000f;
            if (dtMs > 0f && dtMs < 2000f)
            {
                frame.Add(dtMs);
                if (flying) windowFramesFlying++;
                if (dtMs > 25f && spikes.Count < 12)
                {
                    spikes.Add(dtMs.ToString("F0", CultureInfo.InvariantCulture) + "@" +
                               Time.unscaledTime.ToString("F2", CultureInfo.InvariantCulture));
                }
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

            // Rendering counters are per-frame values exposed through native profiler recorders. They are read
            // once per Update and averaged/maxed per 5 s window; invalid/unavailable recorders are logged as n/a.
            if (drawRecorder.Valid)
            {
                long v = drawRecorder.LastValue;
                if (v > 0) { drawSum += v; if (v > drawMax) drawMax = v; drawSamples++; }
            }
            if (setPassRecorder.Valid)
            {
                long v = setPassRecorder.LastValue;
                if (v > 0) { setPassSum += v; if (v > setPassMax) setPassMax = v; setPassSamples++; }
            }
            if (triangleRecorder.Valid)
            {
                long v = triangleRecorder.LastValue;
                if (v > 0) { triangleSum += v; if (v > triangleMax) triangleMax = v; triangleSamples++; }
            }
            if (textureMemoryRecorder.Valid)
            {
                long v = textureMemoryRecorder.LastValue;
                if (v > textureMemoryMax) textureMemoryMax = v;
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

        private void OnDestroy()
        {
            RenderProfilerRecorder(ref drawRecorder);
            RenderProfilerRecorder(ref setPassRecorder);
            RenderProfilerRecorder(ref triangleRecorder);
            RenderProfilerRecorder(ref textureMemoryRecorder);
        }

        private static void RenderProfilerRecorder(ref ProfilerRecorder recorder)
        {
            if (recorder.Valid) recorder.Dispose();
            recorder = default;
        }

        private void Flush(string reason)
        {
            if (frame.Count > 0)
            {
                float flightPct = 100f * windowFramesFlying / frame.Count;
                string context = flightPct >= 99.5f ? "flight" : flightPct <= .5f ? "hangar" : "mixed";
                if (bootstrap == null) bootstrap = FindFirstObjectByType<GameBootstrap>();
                if (quality == null) quality = FindFirstObjectByType<QualityManager>();
                int stage = bootstrap != null && bootstrap.Data != null ? bootstrap.Data.CurrentStage : -1;
                int tier = quality != null ? quality.Tier : -1;
                const float bytesToMb = 1f / (1024f * 1024f);
                float textureMb = textureMemoryRecorder.Valid ? textureMemoryMax * bytesToMb : 0f;
                float graphicsMb = UnityEngine.Profiling.Profiler.GetAllocatedMemoryForGraphicsDriver() * bytesToMb;
                float unityAllocatedMb = UnityEngine.Profiling.Profiler.GetTotalAllocatedMemoryLong() * bytesToMb;
                float unityReservedMb = UnityEngine.Profiling.Profiler.GetTotalReservedMemoryLong() * bytesToMb;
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
                    .Append(" cpuN=").Append(cpu.Count).Append(" cpu=").Append(Triplet(cpu))
                    .Append(" stage=").Append(stage)
                    .Append(" tier=").Append(tier)
                    .Append(" rate=").Append(Application.targetFrameRate)
                    .Append(" draw=").Append(Pair(drawSum, drawSamples, drawMax))
                    .Append(" setpass=").Append(Pair(setPassSum, setPassSamples, setPassMax))
                    .Append(" tris=").Append(Pair(triangleSum, triangleSamples, triangleMax))
                    .Append(" texMB=").Append(textureMb.ToString("F1", CultureInfo.InvariantCulture))
                    .Append(" gfxMB=").Append(graphicsMb.ToString("F1", CultureInfo.InvariantCulture))
                    .Append(" unityMB=").Append(unityAllocatedMb.ToString("F1", CultureInfo.InvariantCulture))
                    .Append(" reservedMB=").Append(unityReservedMb.ToString("F1", CultureInfo.InvariantCulture))
                    .Append(" spikes=").Append(spikes.Count == 0 ? "none" : string.Join("|", spikes));
                Debug.Log(line.ToString());
            }
            frame.Clear();
            cpu.Clear();
            windowFramesFlying = 0;
            windowStart = Time.unscaledTime;
            drawSum = setPassSum = triangleSum = 0;
            drawMax = setPassMax = triangleMax = textureMemoryMax = 0;
            drawSamples = setPassSamples = triangleSamples = 0;
            spikes.Clear();
        }

        private static string Pair(double sum, int samples, long max)
        {
            if (samples <= 0) return "n/a";
            return Math.Round(sum / samples).ToString("F0", CultureInfo.InvariantCulture) + "/" +
                   max.ToString(CultureInfo.InvariantCulture);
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
