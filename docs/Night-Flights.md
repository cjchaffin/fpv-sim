# Violet City · Kiln 0.4.4-night

Select **M → Violet City → 1** to follow the avenue. Try **2** for Neon chute. **Tab** slows the run, **Space** pauses and **Enter** puts your own aircraft on the pad, disarmed. To see how the view changes during the pull-out, choose **Settings → Latency lab → Neon chute**, set **35 ms** and switch between the current and delayed picture. The sample at 10.260 s spans roughly one metre and 11.5° of rotation.

The [location guide](Locations.md) describes the approaches. See the [dive timings](VioletDive.md), [city construction](Violet.md), [delay controls](Latency.md) and [independent flight audit](Route-Contacts.md).

## Installed build

The [Windows installation](../outputs/Play/0.4.4-night/Kiln.exe) and its [checksums](../outputs/Play/0.4.4-night/Checksums.sha256) are local to the development machine. Candidate C used a clean export. The audit checked 122 inputs, 30 staged files including 25 notices, 217 project resources, 412 companion members and 15 native calls. The installed folder has 31 checksummed files plus its manifest. The SHA-256 prefixes identify these exact inputs.

| File | SHA-256 prefix |
| --- | --- |
| Kiln.pck | `3376f0146b25d9ec` |
| Native host | `dc6c0eda6d54c1b9` |
| Virtual Betaflight | `20db87cb98a01b54` |
| Expanded Violet.site | `81529d97fc9a181b` |

The first export revealed repetitive dark patches on the road and an ambiguous skybridge cue. The second had clearer lighting and a revised cue, but an automated video check unexpectedly opened the inspector. The final version isolates automated input, prevents the capture window from taking focus and lets mouse clicks pass through. Ordinary pilot windows keep their controls. The audit also caught 11 notices with different checkout line endings. Installation used the exact frozen source and licences from the export.

## Timed flights

Windows, Core i5-13600K, RTX 4070 Ti, Vulkan, High at 1920 × 1080, 165 fps limit, WASAPI. Each line reported 165.0 fps in the measured window. The frame columns cover **32,560 warmed intervals**. Loading, changing maps, taking screenshots and starting the line fall outside that window. The tick counts include the entire flight at 1 kHz. All runs recorded zero dropped simulation ticks, clamped time, impacts or sampled audio skips.

| Route | Ticks | Intervals | p95 ms | p99 ms | Max ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| Northbank · Turbine loop | 15,200 | 2,401 | 6.085 | 6.171 | 6.508 |
| Northbank · Tower dive | 14,750 | 2,327 | 6.086 | 6.196 | 6.450 |
| Northbank · Dispatch roll | 23,200 | 3,721 | 6.087 | 6.201 | 6.889 |
| Tideway · Crane alley | 15,300 | 2,418 | 6.086 | 6.189 | 6.526 |
| Tideway · Vesper loop | 27,000 | 4,348 | 6.084 | 6.187 | 6.756 |
| Red Mesa · Double arch | 17,300 | 2,748 | 6.083 | 6.148 | 6.319 |
| Red Mesa · Window loop | 21,100 | 3,375 | 6.083 | 6.173 | 7.370 |
| Meridian · Art walk | 11,900 | 1,857 | 6.091 | 6.183 | 6.693 |
| Meridian · Crown dive | 21,200 | 3,391 | 6.085 | 6.205 | 7.178 |
| Violet · Prism pass | 15,300 | 2,418 | 6.087 | 6.202 | 6.549 |
| Violet · Neon chute | 22,200 | 3,556 | 6.087 | 6.211 | 6.672 |

The independent native replay counted 5,263 support contacts during 4,228 launch ticks across 204,450 simulated milliseconds. No rotor strike or later contact occurred. The largest distance between the native and printed Windows endpoints was 0.0393 mm. These are synthetic comparisons. They do not establish a match to a physical aircraft or end-to-end video latency.

## Other checks

- The package passed 245 rendered map checks with 98 stills, 224 headless checks and three restart checks. The dive passed 8,332 playback samples and two interrupted resets. A separate switch fixture passed 223 checks. Pilot pages passed 58,840 checks at four aspect ratios.
- The latency lab passed 69,095 checks per run in headless mode and at 1920 × 1080 and 1440 × 1080. The installed headless rerun passed too. Shutdown released the audio stream. The video interruption, line, settings write and settings restore checks passed.
- A separate drive and reset test recorded 165 frames in 1.001152 s. Reset took 57.412 ms. Neither steady window lost audio buffers. A synchronous reset screenshot was followed by 165 skipped buffers. This is a capture stall to investigate separately. A release smoke reset took 38.608 ms.
- Thirty deliberately refused test starts and one valid geometry run left 155 synthetic pilot files unchanged. All checks used disposable profiles without hardware or private saves.
- The [local movie](../outputs/Footage/Violet-City-0.4.4-night.mp4) contains Prism pass and Neon chute at Ultra, 1920 × 1080, with in-engine motor audio. The decoder verified 2,250 frames over 37.5 s. Offline capture steps the physics at fixed times and is separate from the performance test. The [skyline](../outputs/Previews/0.4.4-night/Skyline.png), [dive](../outputs/Previews/0.4.4-night/Spire-dive.png) and [lab view](../outputs/Previews/0.4.4-night/Latency-lab.png) are local too.
