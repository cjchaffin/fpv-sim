# Cold restart of the virtual controller

A repeatable flight needs an identical starting controller, aircraft, map and input sequence. The [Acro correction](Acro-Reset.md) restores stock flight motion on a resident reset. The virtual scheduler still carries timing between flights, which can change assisted control or battery warnings. A fresh mapping of the same approved DLL reproduced those cases in isolation.

**Require `bf_can_reload() == 1` on every mapping.** Ordinary builds must stay resident. See [Controller shutdown](Controller-Shutdown.md) for the ownership contract, storage recovery and the opt-in build.

## Restart sequence

1. Require exclusive controller ownership. A host that directly imports the DLL can keep it mapped. Use a single validated dynamic owner or an isolated process. Check the trusted image identity and the entire 18-name ABI. Never release a borrowed reference.
2. Keep the original profile locked. Stop all calls, inputs, service activity and callbacks. Verify the selected layout and the recorded profile files before closing. Preserve the distinction between an in-memory `:demo:` and a saved profile.
3. On the owner thread call `bf_close()`, then `bf_shutdown()`. On refusal stop the retry, keep the mapping and inhibit flight. A failed save requires explicit recovery at the original destination. On success discard every address and borrowed string, join any dedicated owner thread and release only the owned reference. Confirm the mapping is gone.
4. Recheck the file fingerprint and layout before opening a new image. A missing EEPROM normally creates a fresh profile and a layout change can write a bank. Reject those changes before opening. Load the same trusted absolute DLL, resolve the interface again and require its capability again.
5. **Open once and reset once** in the same order as the recorded start. Recheck the profile, sim settings and layout. Replay the exact inputs and compare outputs. Reject any mismatch or failed check. Keep the divergence guard even on a verified build.

In a 24-case check across six input seeds, PAL and HD, and stock and 860 degrees/s roll tunes, every single-reset repeat matched all outputs and both displays. Omitting reset changed 20 endpoint displays and resetting twice changed 16, even though the 68-byte controller outputs matched in those cases. The display checks compared raw glyph cells and rendered pixels. Profile contents and modification times stayed fixed during these trials.

## Reproduce the isolated checks

Use 64-bit Windows Python with assertions enabled, a trusted absolute DLL built with `-ExperimentalStaticCleanup` and a dedicated local work directory. Run the commands in separate processes from the repository root.

```powershell
python -B firmware\tests\cold_restart.py --dll "$work\b\bf_flight.dll" --work $work
python -B firmware\tests\cold_restart.py --dll "$work\b\bf_flight.dll" --work $work --dedicated
python -B firmware\tests\cold_restart.py --dll "$work\b\bf_flight.dll" --work $work --loader-only
```

[The replay diagnostic](../firmware/tests/cold_restart.py) contains its own seeded virtual flights. It uses six short-lived processes. Within each process it reuses one file and one synthetic profile for the reference and 13 retries. Intervening flights vary mode, receiver phase, motor demand and sensor input. Each retry compares 2,305 one-millisecond outputs, all endpoint HD glyph cells and a digest of the 1280 × 720 CPU raster. Every profile comparison includes file contents and modification times. The guards check an absent DLL, invalid EEPROM, armed profile switch and retained second module reference.

The default test binds everything on the simulation thread. The dedicated variant joins a fresh owner thread before each unload. The loader control uses no profile and still calls close and checked shutdown on every cycle. Inspect its memory deltas independently. A flat handle count alone cannot demonstrate bounded memory.

## Isolated 0.9 measurements

The opt-in image was `7af87ddb8869b09377ac1c173cb702e74ddf9003f0d33226881ce4d5d3df7703`. Each ownership arrangement matched 179,790 full controller outputs and 78 endpoint displays. All six reference flight hashes matched the earlier shutdown prototype. The following timings include close, checked shutdown, unload, load, symbol resolution, open and reset. They also include owner thread startup and join where applicable. They exclude replay, UI, rendering and process startup.

| Owner | Median | 95th percentile | Maximum | Added handles per seed over 12 restarts |
| --- | ---: | ---: | ---: | ---: |
| Same simulation thread | 55.3 ms | 74.3 ms | 77.6 ms | 0 |
| Dedicated thread per image | 53.7 ms | 73.6 ms | 76.9 ms | 0 |

The loader-only control measured no additional handles or private commit after 256 checked loads. A separate native MSVC harness ran 128 flights per layout using non-ASCII synthetic profile paths. All 355,600 repeated outputs, 254 raw canvases and 254 rendered displays matched the respective first flights. Handles stayed flat. Private commit ended 312 KiB above baseline for analog and 348 KiB above baseline for HD. These finite observations describe the tested processes.

Both the resident and opt-in builds preserved the 0.8.1 warm and cold outputs on four 1,400 ms motion tests. Ordinary repeat runs still showed the known first motor differences at 478 ms in Horizon and 550 ms on a mixed-mode flight. A separate native stock K5 replay with synthetic launch surfaces reproduced all 171,500 Harbour ticks after a 76,500 ms interruption on both warm and cold paths. On Mesa chimney after 10,550 ms the resident reset produced an extra 200 ms low-voltage warning. The cold restart reproduced every reference byte.

The checks ran with a closed listener and no game process, graphics driver, hardware or real profile. Host ownership, progress UI and package verification require separate integration tests. Allow for a visible restart pause and keep replay work off the normal flight tick.
