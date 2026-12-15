using NUnit.Framework;

namespace RocketGame.Tests
{
    public class CampaignTests
    {
        [Test]
        public void RepeatedAndBackwardMovementCannotIncreasePayout()
        {
            var progress = new FlightProgress(100);
            progress.Step(40, 42);
            progress.Step(20, 45);
            progress.Step(40, 25);
            Assert.That(progress.RewardableMeters, Is.EqualTo(40));
            Assert.That(progress.Traveled, Is.EqualTo(112));
        }

        [Test]
        public void VictoryUnlocksTheNextStageAndPaysOnlyOnce()
        {
            var data = new CampaignData();
            var run = new FlightSettlement(data, 0);
            var result = run.Finish(1200, true);
            Assert.That(data.UnlockedStage, Is.EqualTo(1));
            Assert.That(data.CompletedStages, Is.EqualTo(1));
            Assert.That(run.Finish(1200, true), Is.SameAs(result));
            Assert.That(data.Cash, Is.EqualTo(250 + result.Total));
            Assert.That(data.Flights, Is.EqualTo(1));
        }

        [Test]
        public void CashCoreSettlesOnlyOnVictoryAndOnlyOnce()
        {
            var data = new CampaignData { Cash = 0, Profit = 12 };
            var crash = new FlightSettlement(data, 3).Finish(120, false, cashCore: true);
            Assert.That(crash.RiskBonus, Is.Zero);
            var run = new FlightSettlement(data, 3);
            FlightResult result = run.Finish(7000, true, cashCore: true);
            Assert.That(result.RiskBonus, Is.EqualTo(200));
            Assert.That(run.Finish(7000, true), Is.SameAs(result));
            Assert.That(data.Cash, Is.EqualTo(crash.Total + result.Total));
            Assert.That(data.Records[3].Meters, Is.EqualTo(7000));
        }

        [Test]
        public void ARecordStoresTheImpactLocation()
        {
            var data = new CampaignData();
            new FlightSettlement(data, 0).Finish(400, false, 1, 2, 3);
            new FlightSettlement(data, 0).Finish(300, false, 8, 8, 8);
            Assert.That(data.Records[0].Meters, Is.EqualTo(400));
            Assert.That(data.Records[0].Z, Is.EqualTo(3));
        }

        [Test]
        public void UpgradePurchasesCheckFundsAndCurrencySaturates()
        {
            var data = new CampaignData { Cash = 99 };
            Assert.That(data.Buy(Upgrade.Missile), Is.False);
            data.Cash = 100;
            Assert.That(data.Buy(Upgrade.Missile), Is.True);
            Assert.That(data.Missile, Is.EqualTo(2));
            Assert.That(data.Cash, Is.Zero);
            data.Cash = long.MaxValue - 1;
            new FlightSettlement(data, 0).Finish(1200, true);
            Assert.That(data.Cash, Is.EqualTo(long.MaxValue));
        }

        [Test]
        public void NormalizationRepairsOlderOrIncompleteSaves()
        {
            var data = new CampaignData { Records = null, Missile = -8, CurrentStage = 3, Cash = -10 };
            data.Normalize();
            Assert.That(data.Records, Has.Length.EqualTo(4));
            Assert.That(data.Missile, Is.EqualTo(1));
            Assert.That(data.Cash, Is.Zero);
            Assert.That(data.CurrentStage, Is.Zero);
        }

        [Test]
        public void AFlightCannotSkipTheGlideOrRewardSequence()
        {
            var state = new FlightStateMachine();
            Assert.That(state.Move(GameState.Impact), Is.False);
            Assert.That(state.Move(GameState.Loading), Is.True);
            Assert.That(state.Move(GameState.Hangar), Is.True);
            Assert.That(state.Move(GameState.Countdown), Is.True);
            Assert.That(state.Move(GameState.Powered), Is.True);
            Assert.That(state.Move(GameState.Glide), Is.True);
            Assert.That(state.Move(GameState.Impact), Is.True);
            Assert.That(state.Move(GameState.Reward), Is.True);
            Assert.That(state.Move(GameState.Hangar), Is.True);
        }
    }
}
