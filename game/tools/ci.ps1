<#
.SYNOPSIS
Fachada PowerShell para a CI manual retomavel (CI-RES-01-A) com invalidacao seletiva (CI-RES-01-B).

.EXEMPLOS
  .\game\tools\ci.ps1 start -Reproducible
  .\game\tools\ci.ps1 start -Selective
  .\game\tools\ci.ps1 inputmap
  .\game\tools\ci.ps1 status
  .\game\tools\ci.ps1 pause
  .\game\tools\ci.ps1 resume
  .\game\tools\ci.ps1 reset
#>
[CmdletBinding()]
param(
    [Parameter(Position = 0, Mandatory = $true)]
    [ValidateSet('start', 'pause', 'resume', 'status', 'reset', 'inputmap')]
    [string]$Action,

    [switch]$Reproducible,
    [switch]$Selective,
    [switch]$KeepBaseline,
    [switch]$Immediate,
    [switch]$Json,
    [switch]$VerboseSteps,
    [string]$StateDir = '',
    [int]$MemoryWaitSeconds = 60,
    [string]$PythonExe = '',
    [string]$DotnetExe = '',
    [string]$GodotExe = '',
    [string]$PyDepsDir = ''
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

function Resolve-ConventionalPython {
    param([string]$Explicit)
    if ($Explicit -and (Test-Path $Explicit)) { return (Resolve-Path $Explicit).Path }
    if ($env:REA_PYTHON -and (Test-Path $env:REA_PYTHON)) { return $env:REA_PYTHON }
    $localPy = Join-Path $env:LOCALAPPDATA 'Programs\Python\Python313\python.exe'
    if (Test-Path $localPy) { return $localPy }
    $localPy312 = Join-Path $env:LOCALAPPDATA 'Programs\Python\Python312\python.exe'
    if (Test-Path $localPy312) { return $localPy312 }
    $cmd = Get-Command python.exe -ErrorAction SilentlyContinue
    if ($cmd -and ($cmd.Source -notmatch '\\WindowsApps\\')) { return $cmd.Source }
    throw 'Python convencional nao encontrado. Informe -PythonExe ou defina $env:REA_PYTHON.'
}

$py = Resolve-ConventionalPython -Explicit $PythonExe
$env:REA_PYTHON = $py

if ($DotnetExe) { $env:REA_DOTNET = $DotnetExe }
elseif (-not $env:REA_DOTNET) {
    $dn = Get-Command dotnet.exe -ErrorAction SilentlyContinue
    if ($dn) { $env:REA_DOTNET = $dn.Source }
}

if ($GodotExe) { $env:REA_GODOT = $GodotExe }
if ($PyDepsDir) { $env:REA_PYDEPS = $PyDepsDir }

$repoRoot = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$ciScript = Join-Path $repoRoot 'game\tools\ci.py'

$cliArgs = @('-I', '-B', $ciScript)
switch ($Action) {
    'start' {
        $cliArgs += '--start'
        if ($Reproducible -and $Selective) { throw '-Selective nao pode ser combinado com -Reproducible (a reprodutibilidade executa todas as etapas).' }
        if ($Reproducible) { $cliArgs += '--reproducible' }
        if ($Selective) { $cliArgs += '--selective' }
        if (-not $VerboseSteps) { $cliArgs += '--compact' }
        $cliArgs += @('--memory-wait-seconds', [string]$MemoryWaitSeconds)
    }
    'resume' {
        $cliArgs += '--resume'
        if (-not $VerboseSteps) { $cliArgs += '--compact' }
        $cliArgs += @('--memory-wait-seconds', [string]$MemoryWaitSeconds)
    }
    'pause' {
        if ($Immediate) { $cliArgs += '--pause-immediate' }
        else { $cliArgs += '--pause' }
        if ($Json) { $cliArgs += '--json' }
    }
    'status' {
        $cliArgs += '--status'
        if ($Json) { $cliArgs += '--json' }
    }
    'reset' {
        $cliArgs += '--reset'
        if ($KeepBaseline) { $cliArgs += '--keep-baseline' }
        if ($Json) { $cliArgs += '--json' }
    }
    'inputmap' {
        $cliArgs += '--input-map'
    }
}

if ($StateDir) {
    $cliArgs += @('--state-dir', $StateDir)
}

& $py @cliArgs
exit $LASTEXITCODE
