$ErrorActionPreference = 'Stop'
Add-Type -TypeDefinition 'internal class RocketGameRoslynLoad { }'
$root = Split-Path -Parent $PSScriptRoot
[Microsoft.CodeAnalysis.Diagnostic[]] $errors = @()
foreach ($file in Get-ChildItem -LiteralPath (Join-Path $root 'Assets') -Recurse -Filter '*.cs') {
    $source = Get-Content -Raw -LiteralPath $file.FullName
    $tree = [Microsoft.CodeAnalysis.CSharp.CSharpSyntaxTree]::ParseText($source)
    $errors += $tree.GetDiagnostics() | Where-Object Severity -eq Error | ForEach-Object {
        Write-Host $file.FullName $_
        $_
    }
}
if ($errors.Count -gt 0) { throw "$($errors.Count) C# syntax errors" }
Write-Output 'C# syntax check passed.'
