# Flight audio

Kiln synthesizes a five-inch quad from the perspective of a microphone near the front of its frame. [Rotors](../src/Sound.hpp) uses the live [flight plant](../src/flight/Flight.hpp), so the same path works for Betaflight and the local Acro controller. All audio is procedural. The whine, pressure, turbulence and impact levels are **estimates**. This development pass has no microphone calibration or pilot recording.

## Reading the sound

- Each motor has its own integrated shaft phase, initialized at a fixed offset. At 12,000 RPM a shaft turns 200 times per second. A three-blade propeller crosses its arm 600 times per second. The synth adds the shaft, four blade orders and filtered noise. It tapers high orders between 0.36 and 0.46 times the sample rate. Small independent irregularities keep equal rotor speeds from producing a single phase-locked tone.
- Diameter and RPM set a proxy for tip speed. Thrust changes the level and prop pitch changes the rasp. Filtered simulated phase current strengthens the seventh and fourteenth shaft orders. A fast current envelope and its slower average distinguish a punch, steady power and braking. Seven pole pairs are an assumption. The motor catalog does not specify winding harmonics or acoustic resonances.
- Ground speed drives microphone buffeting and wind rush. Powered downwash adds pressure even in hover. The plant's descent disturbance increases flutter and irregular bursts of broad noise. The sound API lacks the local wind vector, so a stationary craft in a crosswind only reflects what the plant reports through its motors and wake. A body-mounted microphone travels with the rotors. There is no fly-by Doppler effect.
- Right motors favor the right channel, with front motors slightly nearer than the rear pair. Low pressure and impact remain centered. [KilnCore](../src/Kiln.cpp) passes the closing speed of contacts above 1 m/s with a 220 ms cooldown. A strike produces a dropping frame resonance, brief higher modes and filtered grit. The host provides no surface identity, scrape duration or impact direction.
- A 29 Hz low cut limits drift. A soft knee above 0.60 keeps peaks below 0.934 full scale before the pilot volume control. Values refer to digital levels. No conversion to sound pressure in pascals or dB SPL has been established.

On a new physics endpoint, shaft speed interpolates over the elapsed number of physics ticks, capped at 20 ms. Current can affect the tone sooner than the shaft spins up.

## Live playback and capture clocks

The [live player](../game/Main.gd) fills the available space in a 48 kHz stereo generator after a frame of simulation. It requests 36 ms of buffering. In Godot 4.8 on Win64 the empty generator exposed 2,047 source frames, equivalent to 42.65 ms. That is the available queue capacity. Occupancy changes during playback. Mixing, resampling and the output device add other timing effects. Speaker latency remains unmeasured.

Each live fill uses one aircraft state. A brief change between fills can disappear, and a change near the end of an interval can influence the beginning of the synthesized block. This limits the timing precision of cues during a hitch. The queue delays when that block reaches the listener. A successful refill alone cannot establish continuous playback. A late refill can succeed after an underrun. Kiln tracks rejected pushes separately from generator skips and adds retired playback counts before replacing the stream. Flight and demo restarts stop the old player before the flight controller resets.

The scene thread owns the mutable aircraft and synthesizer. It calls physics, strike, reset and sample generation in order and hands stereo buffers to Godot. The mixer has no callback into the aircraft. Concurrent calls into the same native core would require a different ownership scheme. This conclusion follows from the current call paths, without a thread sanitizer run.

The [offline recorder](../game/Film.gd) leaves the live player stopped. [FlightDemo](../game/FlightDemo.gd) advances one physics tick, then reads 48 stereo frames from the native mixer. A 60 Hz picture clock rounds to 17, 16 and 17 ms intervals, repeating. That gives 816, 768 and 816 stereo frames. Cumulative audio follows the simulated tick exactly and differs from the ideal picture boundary by at most 16 samples, one third of a millisecond. Every three pictures span 2,400 stereo frames. All three current routes end on a whole picture. The recorder verifies the byte position after each block and the total length at completion.

## Reproduce the timing checks

Run from the repository root with the matching native DLLs in `BIN` and a portable Win64 Godot 4.8 console executable in `GODOT`. Set `KILN_AUDIO_SCRATCH` as in the bench instructions. The [launcher](../tests/audio/timing.py) creates a new local project and redirects its profile and logs. It forces headless mode and the Dummy audio driver.

```powershell
$output = Join-Path $env:KILN_AUDIO_SCRATCH ("timing-" + [guid]::NewGuid().ToString('N'))
python -B tests/audio/timing.py --godot $env:GODOT --bin $env:BIN --scratch $output
```

The [timing fixture](../tests/audio/Timing.gd) passed 266 checks on 26 December 2026 UTC with host SHA-256 prefix `8E0F8B94F2FF7D95` and companion DLL `20DB87CB98A01B54`. It uses the local Acro solver, synthetic inputs and counters in place of the view. It opens no controller profile or physical playback device.

- **Late throttle step.** Two otherwise identical runs differ only in the last millisecond, when one arms at 80% throttle. With 48 samples per tick, the earlier samples stayed identical and the response began within the final millisecond. With one endpoint for the whole block, the first difference above 0.00001 in stereo-vector length appeared at sample zero in both cases. The stereo RMS difference before the command was 0.00299 over the first 768 samples of a 17 ms block and 0.00433 over the first 1,536 samples of a 33 ms block. These are signal comparisons before playback.
- **Offline extraction.** A one-second run through the production offline loop made 60 view updates, one final stop and 48,000 stereo frames. A second run read the same physics intervals in chunks of 13 and 35 frames. All stereo samples matched after reset. Resetting an active source also returned a silent first block.
- **Queue behavior.** A disconnected full generator rejected a second buffer without recording a skip. A deliberately starved live Dummy generator accepted a refill after reporting skips. Stopping and starting produced a fresh playback object. The Dummy mixer ran at 44.1 kHz. Its skip count depends on scheduling and is unsuitable for estimating hardware latency.

## Why these ingredients

[Wang and Cavallaro's onboard microphone study](https://www.eecs.qmul.ac.uk/~andrea/papers/2016_AVSS_EarInTheSky_WangCavallaro.pdf) separates narrow harmonic content from broadband noise in aircraft recordings. [NASA's rotor and support interaction study](https://ntrs.nasa.gov/citations/20240015223) describes an impulse when a blade passes an arm. [NASA's small quadcopter motor measurements](https://ntrs.nasa.gov/citations/20180005580) link electrical loading and installation to emitted motor noise. Those experiments informed the choice of components. The gain curves, phase offsets, filter cutoffs, modal frequencies and stereo width here are original synthesis settings for Kiln.

## Reproduce the bench pass

Use an x64 Visual Studio developer PowerShell at the repository root. Set `KILN_AUDIO_SCRATCH` to the **absolute path of this thread's local work folder**. The following example creates a new isolated subfolder for compiler output, analysis and one WAV. It does not play or capture audio.

```powershell
$source = (Get-Location).Path
$run = New-Item -ItemType Directory -Path (Join-Path $env:KILN_AUDIO_SCRATCH ("sound-" + [guid]::NewGuid().ToString('N')))
$oldTemp = $env:TEMP
$oldTmp = $env:TMP
Push-Location $run.FullName
try {
    $env:TEMP = $run.FullName
    $env:TMP = $run.FullName
    $flags = '/nologo','/MT','/EHsc','/std:c++17','/permissive-','/utf-8','/O2','/W4','/WX','/DNOMINMAX',"/I$source\src"
    cl.exe @flags "$source\tests\AudioTests.cpp"
    if ($LASTEXITCODE) { throw 'Test compile failed' }
    & .\AudioTests.exe
    if ($LASTEXITCODE) { throw 'Audio checks failed' }
    cl.exe @flags "$source\tests\audio\Render.cpp"
    if ($LASTEXITCODE) { throw 'Renderer compile failed' }
    & .\Render.exe $run.FullName 16 | Out-File -Encoding ascii pass.csv
    if ($LASTEXITCODE) { throw 'Render failed' }
    Get-FileHash .\onboard.wav
} finally {
    Pop-Location
    $env:TEMP = $oldTemp
    $env:TMP = $oldTmp
}
```

The [renderer](../tests/audio/Render.cpp) accepts a physics update interval of 1 to 33 ms. It refuses an existing WAV. Its [6.8-second fixture](../tests/audio/Pass.hpp) prescribes speed, attitude, clearance and motor commands. The plant computes rotor speeds, current, thrust and wash. This is a repeatable synthetic rig. It bypasses the flight controller and injects the contact explicitly.

| Time, s | Listening cue |
| --- | --- |
| 0.00–0.94 | Arm, idle and rise to hover power |
| 0.94–1.50 | Small changes in collective |
| 1.50–2.24 | Fast throttle climb |
| 2.24–2.97 | Left and right motors split as the airspeed reaches 33 m/s |
| 2.97–3.66 | Power cut, wind and recovery |
| 3.66–4.48 | Descending at 6.3 m/s into the powered wake |
| 4.48–6.05 | Catch and fast approach |
| 6.05–6.80 | Injected 7 m/s strike, disarm and spin-down |

## 0.4 development evidence

[AudioTests.cpp](../tests/AudioTests.cpp) passed 44 checks on Win64 with MSVC 14.44 and GCC 16.2 at optimization level 2. Both compilers emitted the same stereo 48 kHz 16-bit WAV at a 16 ms endpoint interval, SHA-256 `62BBFB45C4A622E2F0B80A0158C938FFCD01BD1435156FE72C0AE1BD60039414`. Reset reproduced all 326,400 floating-point stereo frames within the same build at that cadence. Different block sizes sample different craft states and need not match sample by sample.

| Check | Result |
| --- | --- |
| 1, 8, 16 and 33 ms intervals | RMS 0.0854–0.0862, peak at most 0.704 |
| 16 ms fixture | RMS 0.08547 (−21.4 dBFS), peak 0.68548 |
| 12,000 RPM, two through five blades | 400, 600, 800 and 1,000 Hz components exceeded adjacent reference bins by at least 8× |
| Small speed change | 1% RPM step, first eight frames differed by at most 0.0000011. Final 117 frames differed by 0.01037 RMS |
| Current change at constant RPM | A 25 A step changed the 2–5 ms segment by 0.00836 RMS |
| Constant 12,000 RPM on four rotors | Clean 0.0381 RMS, maximum wake 0.0963 RMS |
| Contact on a quiet craft | Peak 0.060 at 1.2 m/s and 0.730 at 14 m/s |
| Extreme input | Bounded peaks on 16, 22.05, 44.1, 48 and 96 kHz paths |

A native run measured a median 158 ns per 48 kHz stereo frame with MSVC and 185 ns with GCC, using five three-second batches with changing tick counts, wash and recurring strikes. That is about 0.127 ms per 800 frames in MSVC, or 0.76% of a single thread. Work per sample is bounded, with four fixed voices, no heap allocation or locks and coefficient updates only on sample-rate changes. The benchmark excludes Godot, device I/O and buffer scheduling.

Next validation needs a known microphone location and gain, synchronized rotor RPM and recordings of hover, cut, catch and hard contact. Compare spectra and envelopes before tuning level or making physical accuracy claims.
