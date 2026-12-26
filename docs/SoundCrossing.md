# Two passages across Estuary

Choose **Estuary Quays** on the map. Press **5** for **North passage** from Airfield or **6** for **South passage** from Gardens. Each flight crosses 3.8 km on a fresh stock K5 pack, slows beyond the far end and turns to face back along its lane. The two lanes are 400 m apart. Return to the map to switch passages.

Watch for the sign as soon as a prompt appears. At 100 km/h the K5 covers nearly 28 m in a second. As the sign disappears above the camera, follow the painted centreline through the gap.

## North passage

**Keep the terminal roof above you.** Pitch north from Airfield and level off at 6.5 m. Follow the runway beneath **LONGSHORE** at Gull terminal. Keep going north under the suspended propeller at Drydock.

**Carry speed through the lock.** The fastest section is at Beacon lock. At 104 km/h the two yellow hoops are less than two seconds apart. Aim low in the first hoop, cross the cut under the centre span and keep the second hoop in line.

**Turn after Sunwheel.** Take the low opening in the split timing tower at Event pier. Follow the road beneath the **SUNWHEEL** sign. The giant ring above it leads to a higher line. Clear all three low spans and ease off. At 157.3 seconds the camera swings left through west while the quad is still sliding north. Let the bank carry you up over the deck, roll back onto the line and brake facing south.

## South passage

**Climb out of the gardens.** Bank gently right to leave the launch, then sweep back onto the lane. Settle at 6.5 m before Orchid Gate. Aim under the **ORCHID GATE** sign, keep all three archways in line and follow the road to Grandstand.

**Take the low opening.** Build to 99 km/h as you pass Grandstand and approach Ribbon span. Hold the lower line through the span, then ease off for the run to Copper span. The foundry crossing is a straight shot beneath five overhead structures.

**Use the last burst for Sky cradle.** Fly beneath the **SHIFT 03** transfer road at Drydock. Build to 102 km/h and aim below **LIFT 09** on the cradle holding the seaplane. Slow down on the far deck, turn right through west and roll out facing north. This bank is lower and tighter than the turn at the end of North passage.

## Replay marks

Times are measured from the start of each replay. Each crossing marks the first completed millisecond on or beyond the indicated plane. North is negative z.

| North at x = +200 m | z (m) | Time | South at x = −200 m | z (m) | Time |
| --- | ---: | ---: | --- | ---: | ---: |
| Airfield | +1,900 | 0.000 s | Gardens | −1,900 | 0.000 s |
| Gull terminal | +1,540 | 18.406 s | Orchid Gate | −1,490 | 21.013 s |
| Suspended propeller | +750 | 50.156 s | Ribbon span | −748 | 50.615 s |
| Beacon lock | 0 | 79.639 s | Copper span | 0 | 80.296 s |
| Split timing tower | −738 | 108.670 s | Shift 03 | +746 | 110.223 s |
| Sunwheel | −1,360 | 133.572 s | Sky cradle | +1,380 | 134.721 s |
| Far end | −1,900 | 155.138 s | Far end | +1,900 | 155.970 s |
| Northernmost point | −1,940.211 | 159.221 s | Southernmost point | +1,930.727 | 159.701 s |
| South-facing hover | −1,900 | 169.800 s | North-facing hover | +1,900 | 169.400 s |

For survey comparisons, **departure** ends at Gull terminal or Orchid Gate. **First half** ends at the centre span and **second half** ends at Sunwheel or Sky cradle. **Arrival** includes the turn, braking and the final hover.

### Compare the turns

With Estuary active, open **Settings**, press **L** and choose either passage in **Latency lab** to jump to its turn. During a replay, **L** freezes the current moment instead.

At the centre spans the K5 covers roughly a metre in 35 ms with very little change in attitude. Compare that with the turns near the ends of the lanes. The view swings through several degrees while the quad covers less than half a metre. The angles below use the shortest rotation between body attitudes.

| Replay moment | 15 ms earlier | 35 ms earlier | 120 ms earlier |
| --- | ---: | ---: | ---: |
| North at 157.300 s | 4.50° over 0.180 m | 10.47° over 0.420 m | 34.73° over 1.449 m |
| South at 158.400 s | 3.25° over 0.124 m | 7.59° over 0.290 m | 25.07° over 1.016 m |

## Reproduce the flights

Both recordings use original simulated stick inputs for roll, pitch, yaw and throttle. They contain no recorded pilot data. The virtual Betaflight controller drives the stock K5 flight model in 1 ms steps. Positions, turns and battery draw come from the simulation. Both flights use still air and the stock HD view with 25° tilt.

From the checkout, run `python -B tests/site/sound_crossing.py "$work" --project "$project" --godot "$engine"`. Use an absolute work directory outside the checkout, a 4 km expanded import under that directory and a Godot 4.8 executable. The test uses headless mode, dummy audio, a temporary profile and one volatile virtual controller.

| Stock 6S 1,300 mAh pack | North | South |
| --- | ---: | ---: |
| Stick settings | 1,968 | 2,000 |
| Total distance including turn | 3,899.16 m | 3,872.71 m |
| Peak height | 11.37 m | 8.75 m |
| Lowest voltage under load | 21.37 V | 21.29 V |
| Charge used | 986.68 mAh | 975.30 mAh |
| Charge remaining | 24.10% | 24.98% |
| Travel during final second | 7.63 mm | 5.44 mm |

Watch the voltage as South passage slows down. The simulated pack reaches 21.29 V at 137.758 s, then shows 21.86 V at the final hover. The motors draw less current during the hover, so voltage rises even as the remaining charge falls.

### Verification

On 26 December 2026, isolated Godot 4.8 checks used the frozen 0.8.2 A Estuary scene on seed 198604. Both the 0.8.1 reference host and the 0.8.2 A host reproduced the same flights. SHA-256 prefixes identify the scene (`6128d1ecdcc2e5f5`), hosts (`7067ed8411fee139` and `20bf6397ecab025d`) and virtual Betaflight (`513e0892743b55c7`).

- All 1,461 site probes and 12 pad checks passed on 923,493 collision triangles. From the stock lens, a 5 cm radius line to each of 34 target points was clear one second before crossing. The largest angles to a target were 20.17° on North and 18.56° on South.
- All 1 ms flight segments cleared a 0.20 m radius from 800 ms and 5.30 m from 3 s. North came closest to the second yellow hoop at Beacon lock with 5.32 m of clearance. The climbing turn at the far end cleared 6.46 m.
- Native instrumentation counted 501 launch support contacts on each pad, ending at 447 ms. Neither flight recorded a rotor strike, a later contact or a dropped tick.
- North spent 90.219 s beyond the former ±1,005 m limits and South spent 90.159 s beyond them. Neither flight triggered the new ±2,005 m boundary warning. On each host all 200,058 frame poses matched, as did the final states after six interruptions.
- In a separate interruption check the same controller switched between passages at takeoff, mid-course, the turn, the climb and the hover. All 29 telemetry fields matched fresh starts at 160 checkpoints across the ten switches.

The test compares each reference with playback at 30, 60, 120, 144 and 165 Hz, in 47 ms blocks and in uneven blocks of 1–60 ms. It pauses each guide at the centre crossing, during the turn and in the final hover. After resuming at half speed, it restarts the demo. It compares every telemetry field at each of the first 2,200 ticks and again at 15 seconds, then verifies the full replay. Starting another replay must put the quad back on its pad, disarmed, with a fresh pack.

The test checks the stick rows separately from the guidance text. At 1,900 m, default vector formatting can round away tenths of a millimetre. These two benchmark entries keep seven decimal places in metres to compare the game and native contact results within 0.1 mm.
