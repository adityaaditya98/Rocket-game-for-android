param(
    [Parameter(Mandatory = $true)][string] $Editor,
    [ValidateSet('Initialize','EditMode','PlayMode','APK','AAB')][string] $Action = 'Initialize'
)
$ErrorActionPreference = 'Stop'
if (!(Test-Path -LiteralPath $Editor -PathType Leaf)) { throw "Unity Editor was not found at $Editor" }
$project = Split-Path -Parent $PSScriptRoot
$results = Join-Path $project 'TestResults'
[IO.Directory]::CreateDirectory($results) | Out-Null
$log = Join-Path $results "$Action.log"
$arguments = @('-batchmode', '-nographics', '-projectPath', "`"$project`"", '-logFile', "`"$log`"")
switch ($Action) {
    'Initialize' { $arguments += @('-executeMethod', 'RocketGame.Editor.ProjectSetup.InitializeBatch') }
    'APK' { $arguments += @('-quit', '-buildTarget', 'Android', '-executeMethod', 'RocketGame.Editor.ProjectSetup.BuildApk') }
    'AAB' { $arguments += @('-quit', '-buildTarget', 'Android', '-executeMethod', 'RocketGame.Editor.ProjectSetup.BuildBundle') }
    default {
        $xml = Join-Path $results "$Action.xml"
        $arguments += @('-runTests', '-testPlatform', $Action, '-testResults', "`"$xml`"")
    }
}
$process = Start-Process -FilePath $Editor -WorkingDirectory $project -ArgumentList $arguments -PassThru -WindowStyle Hidden
$process.WaitForExit()
if ($process.ExitCode -ne 0 -and (Test-Path -LiteralPath $log)) {
    Get-Content -LiteralPath $log -Tail 70
}
if ($process.ExitCode -ne 0) { throw "Unity $Action failed with exit code $($process.ExitCode). Log $log" }
Write-Output "Unity $Action finished. Log $log"
