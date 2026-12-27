param(
    [Parameter(Mandatory = $true)][string]$WorkDir,
    [switch]$Probe
)

$ErrorActionPreference = 'Stop'
if (-not [IO.Path]::IsPathRooted($WorkDir)) { throw 'Pass an absolute local scratch directory.' }
$project = (Resolve-Path -LiteralPath "$PSScriptRoot\..\..").Path
$work = [IO.Path]::GetFullPath($WorkDir).TrimEnd('\')
if (($work + '\').StartsWith($project + '\', [StringComparison]::OrdinalIgnoreCase)) {
    throw 'Choose the current thread''s local work directory outside the project.'
}
$vcvars = "${env:ProgramFiles(x86)}\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat"
if (-not (Test-Path -LiteralPath $vcvars)) {
    $vswhere = "${env:ProgramFiles(x86)}\Microsoft Visual Studio\Installer\vswhere.exe"
    $vs = & $vswhere -latest -products '*' -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath
    $vcvars = Join-Path $vs 'VC\Auxiliary\Build\vcvars64.bat'
}
if (-not (Test-Path -LiteralPath $vcvars)) { throw 'No MSVC x64 toolchain found.' }

New-Item -ItemType Directory -Path $work -Force | Out-Null
$priorTemp = $env:TEMP
$priorTmp = $env:TMP
Push-Location -LiteralPath $work
try {
    $env:TEMP = $work
    $env:TMP = $work
    $compile = 'call "' + $vcvars + '" > nul && cl.exe /nologo /std:c++17 /EHsc /permissive- /O2 /MT /W4 /WX /utf-8 /Zc:__cplusplus /external:anglebrackets /external:W0 /I"' + $project + '\src" "' + $PSScriptRoot
    & cmd.exe /d /s /c ($compile + '\ReceiverChecks.cpp" /Fe:receiver-check.exe')
    if ($LASTEXITCODE -ne 0) { throw 'Portable receiver build failed.' }
    & (Join-Path $work 'receiver-check.exe')
    if ($LASTEXITCODE -ne 0) { throw 'Portable receiver test failed.' }
    $build = $compile + '\RadioChecks.cpp" /Fe:radio-check.exe'
    & cmd.exe /d /s /c $build
    if ($LASTEXITCODE -ne 0) { throw 'Radio test build failed.' }
    $exe = Join-Path $work 'radio-check.exe'
    if ($Probe) { & $exe --probe } else { & $exe }
    if ($LASTEXITCODE -ne 0) { throw 'Radio test failed.' }
}
finally {
    $env:TEMP = $priorTemp
    $env:TMP = $priorTmp
    Pop-Location
}
