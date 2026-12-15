$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$source = Join-Path $root 'Assets/Game/Core/Rules/Campaign.cs'
if (Test-Path -LiteralPath $source) {
    Add-Type -TypeDefinition (Get-Content -Raw -LiteralPath $source)
}
$assembly = 'RocketGame.CampaignData' -as [type]
if ($null -eq $assembly) { throw 'FAIL: the campaign rules are missing.' }
function Assert-Value($label, $actual, $expected) {
    if ($actual -ne $expected) { throw "FAIL $label. Expected $expected, got $actual" }
    Write-Output "PASS $label"
}
$data = [RocketGame.CampaignData]::new()
$none = [RocketGame.Upgrade]::Missile
$data.Cash = 99
Assert-Value 'insufficient cash' $data.Buy($none) $false
$data.Cash = 250
Assert-Value 'purchase' $data.Buy($none) $true
Assert-Value 'upgrade cost' $data.Cash 150
Assert-Value 'upgrade level' $data.Missile 2
$run = [RocketGame.FlightSettlement]::new($data, 0)
$first = $run.Finish(1200, $true, 10, 20, 30)
Assert-Value 'unlock' $data.UnlockedStage 1
Assert-Value 'complete' $data.CompletedStages 1
Assert-Value 'pay once' $run.Finish(900, $false).Total $first.Total
Assert-Value 'flight count once' $data.Flights 1
Assert-Value 'wins do not place a crash checkpoint' $data.Records[0].HasCrash $false
$crash = [RocketGame.FlightSettlement]::new($data, 0)
[void] $crash.Finish(600, $false, 7, 1, 605)
Assert-Value 'crash flag can follow a completed stage' $data.Records[0].HasCrash $true
Assert-Value 'crash flag uses the actual impact point' $data.Records[0].Z 605
Assert-Value 'victory preserves best progress' $data.Records[0].Meters 1200
Assert-Value 'mission claim' $data.Claim(4) $true
Assert-Value 'mission claim once' $data.Claim(4) $false
$progress = [RocketGame.FlightProgress]::new(1200)
$progress.Step(600, 605)
$progress.Step(500, 101)
$progress.Step(599, 100)
Assert-Value 'forward reward' $progress.RewardableMeters 600
Assert-Value 'actual travel' $progress.Traveled 806
$machine = [RocketGame.FlightStateMachine]::new()
Assert-Value 'disallow invalid state' $machine.Move([RocketGame.GameState]::Reward) $false
Assert-Value 'allow loading' $machine.Move([RocketGame.GameState]::Loading) $true
Assert-Value 'allow hangar' $machine.Move([RocketGame.GameState]::Hangar) $true
Assert-Value 'allow countdown' $machine.Move([RocketGame.GameState]::Countdown) $true
$data.Records = $null
$data.Missile = -100
$data.Normalize()
Assert-Value 'save repairs records' $data.Records.Length 4
Assert-Value 'save repairs upgrades' $data.Missile 1
$data.Cash = [long]::MaxValue - 1
$saturation = [RocketGame.FlightSettlement]::new($data, 0)
[void] $saturation.Finish(500, $false)
Assert-Value 'currency saturation' $data.Cash ([long]::MaxValue)
$launchRange = [RocketGame.TargetRange]::Remaining(0, 12, 0, 0, 18, 1200)
Assert-Value 'target range ignores detour length' ([Math]::Round($launchRange, 3)) 1200.015
Assert-Value 'climbing away does not fake target progress' (([RocketGame.TargetRange]::Remaining(0, 500, 0, 0, 18, 1200)) -gt 1200) $true
Assert-Value 'target range straight ahead' ([Math]::Round([RocketGame.TargetRange]::Remaining(0, 18, 600, 0, 18, 1200), 3)) 600
$autoData = [RocketGame.CampaignData]::new()
$autoRecord = [RocketGame.FlightSettlement]::new($autoData, 0).Finish(500, $false, 0, 0, 500)
Assert-Value 'new crash record keeps the ledger' $autoRecord.AutoReturn $false
$autoOrdinary = [RocketGame.FlightSettlement]::new($autoData, 0).Finish(300, $false, 0, 0, 300)
Assert-Value 'ordinary crash auto returns' $autoOrdinary.AutoReturn $true
$autoVictory = [RocketGame.FlightSettlement]::new($autoData, 0).Finish(1200, $true)
Assert-Value 'victory keeps the reward modal' $autoVictory.AutoReturn $false
$campaign = [RocketGame.CampaignData]::new()
$distances = @(1200,2500,4500,7000)
for ($stage = 0; $stage -lt $distances.Count; $stage++) {
    if ($campaign.UnlockedStage -ne $stage) { throw "Stage $stage did not unlock on schedule." }
    for ($attempt = 1; $attempt -le 4; $attempt++) {
        $flight = [RocketGame.FlightSettlement]::new($campaign, $stage)
        $meters = $distances[$stage] * $attempt / 5
        [void] $flight.Finish($meters, $false, 0, 0, $meters)
    }
    $flight = [RocketGame.FlightSettlement]::new($campaign, $stage)
    [void] $flight.Finish($distances[$stage], $true)
}
Assert-Value 'twenty unique flight settlements' $campaign.Flights 20
Assert-Value 'all four stage clears' $campaign.CompletedStages 15
Assert-Value 'record survives twenty settlements' $campaign.Records[3].Meters 7000
Assert-Value 'last failed flight retains its crash location after victory' $campaign.Records[3].Z 5600
$coreRun = [RocketGame.FlightSettlement]::new($campaign, 3)
$coreResult = $coreRun.Finish(7000, $true, 0, 0, 0, $true)
Assert-Value 'risk route bonus' $coreResult.RiskBonus 200
$cashAfterCore = $campaign.Cash
[void] $coreRun.Finish(7000, $true, 0, 0, 0, $true)
Assert-Value 'risk route bonus settles once' $campaign.Cash $cashAfterCore
$crashWithCore = [RocketGame.FlightSettlement]::new($campaign, 3)
Assert-Value 'risk route requires victory' ($crashWithCore.Finish(900, $false, 0, 0, 900, $true)).RiskBonus 0
