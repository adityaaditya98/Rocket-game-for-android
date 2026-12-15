using System;

namespace RocketGame
{
    public enum Upgrade { Missile, Fuel, Profit }
    public enum GameState { Boot, Loading, Hangar, Countdown, Powered, Glide, Impact, Victory, Reward, Transition, Paused }

    public sealed class FlightStateMachine
    {
        public GameState Current { get; private set; }
        public event Action<GameState> Changed;
        private GameState pausedState;

        public bool Move(GameState next)
        {
            bool valid = Current switch
            {
                GameState.Boot => next == GameState.Loading,
                GameState.Loading => next == GameState.Hangar,
                GameState.Hangar => next == GameState.Countdown || next == GameState.Transition,
                GameState.Countdown => next == GameState.Powered || next == GameState.Paused,
                GameState.Powered => next == GameState.Glide || next == GameState.Impact
                    || next == GameState.Victory || next == GameState.Paused,
                GameState.Glide => next == GameState.Impact || next == GameState.Victory || next == GameState.Paused,
                GameState.Impact => next == GameState.Reward,
                GameState.Victory => next == GameState.Reward,
                GameState.Reward => next == GameState.Hangar || next == GameState.Transition,
                GameState.Transition => next == GameState.Loading,
                GameState.Paused => next == pausedState,
                _ => false
            };
            if (!valid) return false;
            if (next == GameState.Paused) pausedState = Current;
            Current = next;
            Changed?.Invoke(next);
            return true;
        }

        public bool Resume() => Current == GameState.Paused && Move(pausedState);
    }

    [Serializable]
    public sealed class FlightRecord
    {
        public int Meters, CrashMeters;
        public bool HasCrash => CrashMeters > 0;
        public float X, Y, Z;
    }

    [Serializable]
    public sealed class CampaignData
    {
        public const int StageCount = 4;
        public const int LatestVersion = 1;
        public int Version = LatestVersion;
        public long Cash = 250;
        public int Missile = 1, Fuel = 1, Profit = 1;
        public int CurrentStage, UnlockedStage, CompletedStages;
        public int Flights, Purchases, NewRecords, ClaimedMissions, OwnedCosmetics, EquippedCosmetics;
        public long LifetimeMeters;
        public bool InvertPitch, Challenge;
        public bool Vibration = true, FixedJoystick, ShowGuides = true;
        public float Sensitivity = 1, Volume = 1, Music = 0.7f, Effects = 1;
        public int Quality, FrameRate;
        public FlightRecord[] Records = NewRecordsArray();

        public int Level(Upgrade upgrade) => upgrade switch
        {
            Upgrade.Missile => Missile, Upgrade.Fuel => Fuel, Upgrade.Profit => Profit, _ => 0
        };

        public static long Cost(Upgrade upgrade, int level)
        {
            if ((uint)upgrade > 2 || level < 1 || level >= 80) return long.MaxValue;
            return (long)Math.Ceiling((upgrade == Upgrade.Profit ? 150 : 100) * Math.Pow(1.19, level - 1));
        }

        public bool Buy(Upgrade upgrade)
        {
            int level = Level(upgrade);
            long cost = Cost(upgrade, level);
            if (cost == long.MaxValue || Cash < cost) return false;
            Cash -= cost;
            switch (upgrade)
            {
                case Upgrade.Missile: Missile++; break;
                case Upgrade.Fuel: Fuel++; break;
                case Upgrade.Profit: Profit++; break;
            }
            Purchases = AddOne(Purchases);
            return true;
        }

        public bool HasCompleted(int stage) => stage >= 0 && stage < StageCount && (CompletedStages & (1 << stage)) != 0;

        public long MissionProgress(int mission) => mission switch
        {
            0 => Flights, 1 => LifetimeMeters, 2 => Purchases, 3 => NewRecords, 4 => CompletedStages != 0 ? 1 : 0, _ => 0
        };

        public static int MissionGoal(int mission) => mission switch { 0 => 3, 1 => 2000, 2 => 3, _ => 1 };
        public static int MissionReward(int mission) => 250 + mission * 125;

        public bool Claim(int mission)
        {
            if ((uint)mission >= 5 || (ClaimedMissions & (1 << mission)) != 0 || MissionProgress(mission) < MissionGoal(mission))
                return false;
            ClaimedMissions |= 1 << mission;
            Cash = Add(Cash, MissionReward(mission));
            return true;
        }

        public bool BuyOrEquipCosmetic(int cosmetic)
        {
            if ((uint)cosmetic >= 3) return false;
            int mask = 1 << cosmetic;
            if ((OwnedCosmetics & mask) == 0)
            {
                int cost = 500 + cosmetic * 300;
                if (Cash < cost) return false;
                Cash -= cost;
                OwnedCosmetics |= mask;
                EquippedCosmetics |= mask;
                return true;
            }
            EquippedCosmetics ^= mask;
            return true;
        }

        public void Normalize()
        {
            Version = LatestVersion;
            Cash = Math.Max(0, Cash);
            Missile = Clamp(Missile, 1, 80);
            Fuel = Clamp(Fuel, 1, 80);
            Profit = Clamp(Profit, 1, 80);
            CompletedStages &= 15;
            int inferredUnlock = 0;
            for (int stage = 0; stage < StageCount - 1 && HasCompleted(stage); stage++) inferredUnlock++;
            UnlockedStage = Math.Max(inferredUnlock, Clamp(UnlockedStage, 0, StageCount - 1));
            CurrentStage = Clamp(CurrentStage, 0, UnlockedStage);
            Flights = Math.Max(0, Flights);
            Purchases = Math.Max(0, Purchases);
            NewRecords = Math.Max(0, NewRecords);
            LifetimeMeters = Math.Max(0, LifetimeMeters);
            ClaimedMissions &= 31;
            OwnedCosmetics &= 7;
            EquippedCosmetics &= OwnedCosmetics;
            Challenge &= CompletedStages == 15;
            Quality = Clamp(Quality, 0, 3);
            FrameRate = Clamp(FrameRate, 0, 2);
            Volume = FiniteClamp(Volume, 0, 1, 1);
            Music = FiniteClamp(Music, 0, 1, 0.7f);
            Effects = FiniteClamp(Effects, 0, 1, 1);
            Sensitivity = FiniteClamp(Sensitivity, 0.5f, 1.75f, 1);
            var repaired = NewRecordsArray();
            for (int stage = 0; stage < repaired.Length && Records != null && stage < Records.Length; stage++)
            {
                var record = Records[stage];
                if (record != null && record.Meters > 0 && Finite(record.X) && Finite(record.Y) && Finite(record.Z))
                    repaired[stage] = record;
            }
            Records = repaired;
        }

        internal static long Add(long current, long amount) => amount >= long.MaxValue - current ? long.MaxValue : current + amount;
        internal static int AddOne(int count) => count == int.MaxValue ? count : count + 1;
        internal static bool Finite(float value) => !float.IsNaN(value) && !float.IsInfinity(value);
        private static int Clamp(int value, int min, int max) => Math.Min(max, Math.Max(min, value));
        private static float FiniteClamp(float value, float min, float max, float fallback) =>
            Finite(value) ? Math.Min(max, Math.Max(min, value)) : fallback;

        private static FlightRecord[] NewRecordsArray()
        {
            var records = new FlightRecord[StageCount];
            for (int stage = 0; stage < records.Length; stage++) records[stage] = new FlightRecord();
            return records;
        }
    }

    public sealed class FlightProgress
    {
        private readonly float limit;
        private float peak;
        public float Traveled { get; private set; }
        public int RewardableMeters => (int)peak;

        public FlightProgress(float targetDistance) => limit = Math.Max(0, targetDistance);

        public void Step(float forward, float moved)
        {
            if (CampaignData.Finite(forward)) peak = Math.Max(peak, Math.Min(forward, limit));
            if (CampaignData.Finite(moved) && moved > 0) Traveled += moved;
        }
    }

    public static class TargetRange
    {
        public static float Remaining(float x, float y, float z, float targetX, float targetY, float targetZ)
        {
            double dx = x - targetX, dy = y - targetY, dz = z - targetZ;
            return (float)Math.Sqrt(dx * dx + dy * dy + dz * dz);
        }
    }

    public sealed class FlightResult
    {
        public int Distance { get; }
        public double Multiplier { get; }
        public long Income { get; }
        public long Bonus { get; }
        public long RiskBonus { get; }
        public long Total => Income + Bonus + RiskBonus;
        public bool Victory { get; }
        public bool NewRecord { get; }
        public bool AutoReturn => !Victory && !NewRecord;

        internal FlightResult(int distance, double multiplier, long income, long bonus, bool victory, bool record, long riskBonus)
        {
            Distance = distance;
            Multiplier = multiplier;
            Income = income;
            Bonus = bonus;
            RiskBonus = riskBonus;
            Victory = victory;
            NewRecord = record;
        }
    }

    public sealed class FlightSettlement
    {
        private readonly CampaignData data;
        private readonly int stage;
        private FlightResult result;

        public FlightSettlement(CampaignData data, int stage)
        {
            this.data = data ?? throw new ArgumentNullException(nameof(data));
            if ((uint)stage >= CampaignData.StageCount) throw new ArgumentOutOfRangeException(nameof(stage));
            this.stage = stage;
        }

        public FlightResult Finish(int meters, bool victory, float x = 0, float y = 0, float z = 0, bool cashCore = false)
        {
            if (result != null) return result;
            meters = Math.Max(0, meters);
            FlightRecord best = data.Records[stage];
            bool record = meters > best.Meters;
            if (!victory && meters > best.CrashMeters && CampaignData.Finite(x) && CampaignData.Finite(y) && CampaignData.Finite(z))
            {
                best.CrashMeters = meters;
                best.X = x;
                best.Y = y;
                best.Z = z;
            }
            if (record)
            {
                best.Meters = meters;
                data.NewRecords = CampaignData.AddOne(data.NewRecords);
            }
            double multiplier = 1 + 0.15 * (data.Profit - 1);
            long income = (long)(meters * multiplier);
            long bonus = victory ? (data.HasCompleted(stage) ? 300L : 1000L) * (stage + 1) : 0;
            if (victory)
            {
                data.CompletedStages |= 1 << stage;
                data.UnlockedStage = Math.Max(data.UnlockedStage, Math.Min(stage + 1, CampaignData.StageCount - 1));
            }
            result = new FlightResult(meters, multiplier, income, bonus, victory, record, victory && cashCore ? 50L * (stage + 1) : 0);
            data.Cash = CampaignData.Add(data.Cash, result.Total);
            data.LifetimeMeters = CampaignData.Add(data.LifetimeMeters, meters);
            data.Flights = CampaignData.AddOne(data.Flights);
            return result;
        }
    }
}
