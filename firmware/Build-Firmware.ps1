# Build the local Win64 virtual controller and its MSVC import library.
# Run in a dedicated, unsynced work directory. All generated files stay there.
[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$WorkDir,
    [switch]$Fetch,
    [switch]$PrepareOnly,
    [switch]$Verify,
    [switch]$ExperimentalStaticCleanup,
    [ValidateRange(1,64)][int]$Jobs = 6
)

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
if ($WorkDir -notmatch '^[A-Za-z]:[\\/]') { throw 'WorkDir must be an absolute local path.' }
$work = [IO.Path]::GetFullPath($WorkDir)
$project = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
if ($work -notmatch '\\work\\[^\\]+' -or $work.StartsWith($project, [StringComparison]::OrdinalIgnoreCase)) {
    throw 'Use a dedicated subdirectory of the current local work folder outside the project.'
}
New-Item -ItemType Directory -Force -Path $work | Out-Null
$env:TEMP = $work
$env:TMP = $work
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:GIT_CONFIG_COUNT = '2'
$env:GIT_CONFIG_KEY_0 = 'core.autocrlf'
$env:GIT_CONFIG_VALUE_0 = 'false'
$env:GIT_CONFIG_KEY_1 = 'core.longpaths'
$env:GIT_CONFIG_VALUE_1 = 'true'
$env:GIT_TERMINAL_PROMPT = '0'
$env:GIT_HTTP_LOW_SPEED_LIMIT = '100'
$env:GIT_HTTP_LOW_SPEED_TIME = '40'
$env:PATH = "$work\mingw64\bin;$work\cmake-3.31.10-windows-x86_64\bin;$work;$env:PATH"

function Assert-NativeSuccess([string]$Label) {
    if ($LASTEXITCODE -ne 0) { throw "$Label failed with exit code $LASTEXITCODE." }
}

Push-Location -LiteralPath $work
try {
    $pin = 'b571cf8322ff321ad8a119b5734130293e736202'
    $modules = [ordered]@{
        'SimITL' = 'c881d55080ca852c8f0b5b219182b87c116526ed'
        'betaflight' = '7bd98d801061575fa24cdb1fb1e468a0294eceda'
        'fmt' = '98699719f85445e0ab4a962c0b1a2a0218289814'
        'libwebsockets' = 'f69835e09c2c2baeb90264066a015330ec2f72b9'
        'zstd' = 'f8745da6ff1ad1e7bab384bd1f9d742439278e99'
    }
    $packages = @(
        @('niXman/mingw-builds-binaries/releases/download/16.2.0-rt_v14-rev1/x86_64-16.2.0-release-posix-seh-ucrt-rt_v14-rev1.7z', '26788998d615856a915e1eeacb0854fce87bc608fa9a0c16f96bcbfdcf3415c0', 'mingw64\bin\gcc.exe'),
        @('Kitware/CMake/releases/download/v3.31.10/cmake-3.31.10-windows-x86_64.zip', '13d1a463d7130df5339baedd63d8ae990aaf385062b2f42f372796143ae94086', 'cmake-3.31.10-windows-x86_64\bin\cmake.exe'),
        @('ninja-build/ninja/releases/download/v1.13.2/ninja-win.zip', '07fc8261b42b20e71d1720b39068c2e14ffcee6396b76fb7a795fb460b78dc65', 'ninja.exe')
    )
    foreach ($item in $packages) {
        $archive = Join-Path $work (Split-Path -Leaf $item[0])
        if (!(Test-Path -LiteralPath $archive)) {
            if (!$Fetch) { throw 'Run once with -Fetch to prepare portable tools.' }
            Invoke-WebRequest -UseBasicParsing -Uri ('https://github.com/' + $item[0]) -OutFile $archive
        }
        if ((Get-FileHash -LiteralPath $archive -Algorithm SHA256).Hash -ne $item[1]) {
            throw "Unexpected SHA256 for $archive."
        }
        if (!(Test-Path -LiteralPath $item[2])) {
            & "$env:ProgramFiles\7-Zip\7z.exe" x $archive "-o$work" -aos -bsp0
            Assert-NativeSuccess 'Portable tool extraction'
        }
    }
    if (!(Test-Path -LiteralPath 'libfpv\.git')) {
        if (!$Fetch) { throw 'Run once with -Fetch to prepare the pinned sources.' }
        if (Test-Path -LiteralPath 'libfpv') { throw 'An unrelated directory already exists at libfpv.' }
        git init -q libfpv
        Assert-NativeSuccess 'git init'
        git -C libfpv remote add origin https://github.com/hammerill/libfpv.git
        Assert-NativeSuccess 'libfpv origin'
    }
    if ($Fetch -and !(Test-Path -LiteralPath 'libfpv\CMakeLists.txt')) {
        git -C libfpv fetch --depth=1 origin $pin
        Assert-NativeSuccess 'libfpv fetch'
        git -C libfpv checkout --detach FETCH_HEAD
        Assert-NativeSuccess 'libfpv checkout'
    }
    if ((git -C libfpv rev-parse HEAD) -ne $pin) { throw 'Unexpected libfpv revision.' }
    # Fetch each exact revision instead of downloading the current default
    # branch first. A network interruption can be resumed with the same command.
    foreach ($name in $modules.Keys) {
        $dir = "libfpv\third_party\$name"
        if (!(Test-Path -LiteralPath "$dir\.git")) {
            if (!$Fetch) { throw "Use -Fetch to initialize $name." }
            if (Get-ChildItem -LiteralPath $dir -Force) { throw "Unexpected files under $dir." }
            $url = git -C libfpv config -f .gitmodules --get "submodule.third_party/$name.url"
            Assert-NativeSuccess "Read $name source"
            if ($url -notmatch '^https://github.com/[\w-]+/[\w-]+\.git$') { throw "Unexpected $name URL." }
            git init -q $dir
            Assert-NativeSuccess "Initialize $name"
            git -C $dir remote add origin $url
            Assert-NativeSuccess "Add $name origin"
        }
        if ($Fetch -and !(git -C $dir rev-parse --quiet --verify HEAD)) {
            git -C $dir fetch --depth=1 origin $modules[$name]
            Assert-NativeSuccess "Fetch $name"
            git -C $dir checkout --detach FETCH_HEAD
            Assert-NativeSuccess "Checkout $name"
        }
        if ((git -C $dir rev-parse HEAD) -ne $modules[$name]) {
            throw "Unexpected revision of $name."
        }
    }
    $cmakeFile = Join-Path $work 'libfpv\CMakeLists.txt'
    $include = 'include("${FPV_SIM_PROJECT}/BfTargets.cmake")'
    if (![IO.File]::ReadAllText($cmakeFile).Contains($include)) {
        [IO.File]::AppendAllText($cmakeFile, [Environment]::NewLine + $include + [Environment]::NewLine)
    }
    if ($PrepareOnly) { return }

    # libfpv's CMake applies its own patches to the isolated dependency trees.
    $cleanup = if ($ExperimentalStaticCleanup) { 'ON' } else { 'OFF' }
    $argsCmake = @(
        "-DKILN_EXPERIMENTAL_STATIC_CLEANUP=$cleanup",
        '-S', 'libfpv', '-B', 'b', '-G', 'Ninja', "-DFPV_SIM_PROJECT=$PSScriptRoot",
        '-DCMAKE_EXPORT_NO_PACKAGE_REGISTRY=ON', '-DLWS_IPV6=OFF',
        '-DLIBFPV_WITH_SDL=OFF', '-DLIBFPV_WITH_OVERLAY=OFF', '-DLIBFPV_BUILD_EXAMPLES=OFF',
        '-DLIBFPV_BUILD_TESTS=ON', '-DCMAKE_BUILD_TYPE=Release',
        '-DCMAKE_C_COMPILER=gcc', '-DCMAKE_CXX_COMPILER=g++', '-DCMAKE_RC_COMPILER=windres',
        '-DCMAKE_EXE_LINKER_FLAGS=-static-libgcc -static-libstdc++ -static -s',
        '-DCMAKE_SHARED_LINKER_FLAGS=-static-libgcc -static-libstdc++ -static -s',
        '-DCMAKE_C_STANDARD=11'
    )
    cmake @argsCmake
    Assert-NativeSuccess 'CMake configuration'
    cmake --build b --target bf_flight --parallel $Jobs
    Assert-NativeSuccess 'Betaflight library'
    if ($ExperimentalStaticCleanup) {
        $image = objdump.exe -p b\bf_flight.dll
        Assert-NativeSuccess 'Inspect experimental controller linkage'
        $dependencies = @($image | Where-Object { $_ -match 'DLL Name:' })
        if (!$dependencies.Count -or $dependencies -match 'DLL Name:\s*(libstdc\+\+|libgcc|libwinpthread)') {
            throw 'Experimental shutdown requires the pinned private static GNU runtime.'
        }
    }
    $tools = Get-ChildItem -Path 'C:\Program Files*\Microsoft Visual Studio\2022\*\VC\Tools\MSVC\*\bin\Hostx64\x64\lib.exe' |
        Sort-Object FullName -Descending | Select-Object -First 1
    if (!$tools) { throw 'Visual Studio 2022 x64 C++ build tools are required.' }
    # MinGW's generated .def attaches a sorted ordinal to every export.
    # lib.exe would then link callers by number. Adding bf_preview shifted
    # the following slots, so use names alone for the MSVC import library.
    $exports = @(Get-Content -LiteralPath b\bf_flight.def | ForEach-Object {
        if ($_ -match '^\s*(bf_[a-z_]+)\s+@[0-9]+\s*$') { $Matches[1] }
        elseif ($_.Trim() -and $_.Trim() -ne 'EXPORTS') { throw 'Unexpected non-ABI DLL export.' }
    })
    if ($exports.Count -ne 18 -or $exports -notcontains 'bf_preview' -or
        $exports -notcontains 'bf_step_mode' -or $exports -notcontains 'bf_shutdown' -or
        $exports -notcontains 'bf_can_reload') {
        throw 'Unexpected C ABI export list. Verify the controller ABI before linking.'
    }
    @('EXPORTS') + $exports | Set-Content -LiteralPath b\bf_flight_msvc.def -Encoding Ascii
    & $tools.FullName /NOLOGO /MACHINE:X64 /DEF:b\bf_flight_msvc.def /NAME:bf_flight.dll /OUT:b\bf_flight.lib
    Assert-NativeSuccess 'MSVC import library'
    Get-FileHash -LiteralPath b\bf_flight.dll -Algorithm SHA256
    if ($Verify) {
        cmake --build b --target fpv_tests --parallel $Jobs
        Assert-NativeSuccess 'Standalone libfpv tests'
        Copy-Item -LiteralPath b\libfpv.dll -Destination b\tests\libfpv.dll
        $env:LIBFPV_DATA_DIR = Join-Path $work ('proof-libfpv-' + [guid]::NewGuid().ToString('N').Substring(0,8))
        & '.\b\tests\fpv_tests.exe' 'arm_disarm,hover,punch_out,flight_realism,high_speed_throttle_cut,wall_crash,thirty_mps_thin_wall,cli,rpm_filter,live_save,axes_y_up_right,osd_profiles,osd_hd_canvas,osd_refresh,terminate_reinit'
        Assert-NativeSuccess 'Standalone libfpv proof'

        $vcvars = [IO.Path]::GetFullPath((Join-Path $tools.DirectoryName '..\..\..\..\..\..\Auxiliary\Build\vcvars64.bat'))
        $source = Join-Path $PSScriptRoot 'tests\controller.cpp'
        $compile = 'call "' + $vcvars + '" >nul && cl.exe /nologo /utf-8 /MT /EHsc /std:c++17 /O2 /W4 /I"' + $PSScriptRoot + '" /Fo:b\controller.obj /Fe:b\controller.exe "' + $source + '" b\bf_flight.lib'
        & $env:ComSpec /d /c $compile
        Assert-NativeSuccess 'MSVC controller tests'
        $imports = objdump.exe -p b\controller.exe
        Assert-NativeSuccess 'Read PE imports'
        foreach ($name in $exports) {
            if (!($imports -match ("\b" + $name + "\b"))) { throw "Missing named import $name." }
        }
        python -B "$PSScriptRoot\tests\verify.py" --dll "$work\b\bf_flight.dll" --work $work
        Assert-NativeSuccess 'Firmware regression tests'
        python -B "$PSScriptRoot\tests\modes.py" --dll "$work\b\bf_flight.dll" --work $work
        Assert-NativeSuccess 'Virtual mode switching'
        python -B "$PSScriptRoot\tests\acro_reset.py" --dll "$work\b\bf_flight.dll"
        Assert-NativeSuccess 'Acro reset after powered stick inputs'
        $shutdown = @('--dll', "$work\b\bf_flight.dll", '--work', $work)
        if ($ExperimentalStaticCleanup) { $shutdown += '--bounded' }
        python -B "$PSScriptRoot\tests\shutdown.py" @shutdown
        Assert-NativeSuccess 'Terminal controller shutdown'
        if ($ExperimentalStaticCleanup) {
            python -B "$PSScriptRoot\tests\cold_restart.py" --dll "$work\b\bf_flight.dll" --work $work
            Assert-NativeSuccess 'Cold replay with a single owner'
        }
    }
} finally {
    Pop-Location
}
