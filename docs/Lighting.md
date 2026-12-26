# Kiln FPV · daylight and visibility

Open **Settings → Daylight**. Use the arrows to pick a light, then choose **Done**. Choose a daylight area with **M** and start a flight. The same choice follows you to the next area and survives a restart. Violet City keeps its own night sky and lamps.

| Setting | Where to try it | What to watch |
| --- | --- | --- |
| Late sun | Northbank Works, **1** for Turbine loop | Follow the long crane shadow from the yard, pass under the beam and pick out the door at the far end. |
| High cloud | Red Mesa, **1** for Double arch | Follow the sandy wash under the first arch. Look for the darker central bay under the railway as the distance closes. |
| Blue hour | Tideway Docks, **2** for the ship line | Watch the sun cross the water during the roll. The lower exit is beside the bow. |
| Blue hour | Meridian Plaza, **2** for the tower line | The gold and orange rings change silhouette against the pale horizon. |
| All three | Estuary Quays, **1** for Quay circuit | Compare the foreground hoop with the one beyond Beacon lock at 50.5 seconds. |

Press **Tab** during a demonstration for half speed. **B** toggles the simulated video link. **Esc** takes you back to the map. Compare the same demonstration after changing the light. The stick commands, weather forces, pilot aircraft and delays stay the same.

## Light and surfaces

[Day.gd](../game/site/Day.gd) sets a fixed exposure and a different direction, sky, ambient fill and fog for each preset. The [sky shader](../game/site/Cloud.gdshader) uses the existing Industrial Sunset 02 Pure Sky panorama for cloud structure and colors. The disc uses the same direction as the scene's main light. The sky follows world directions as the quad rolls. These are artistic lighting presets. They do not change the time of day continuously or drive the wind model.

Factory glazing catches more indirect light under cloud. Painted bands and small pools of light mark the garage pillars. At Tideway, the original flat collision surface remains in place beneath the water shading. High and Ultra can reflect visible objects in the water. Low removes screen-space reflections and ambient occlusion. Reflections near an edge of the image can disappear as the reflected objects go off screen. The [surface changes](Daylight.md) and [camera review](Sky-Review.md) give the material and comparison details.

## Repeat the checks

Use an external work directory and disposable profiles as described in [Building](Building.md). Pass different tags for each pair of runs. Keep the same user tag for the two commands in a pair. This example uses a local Windows package.

```powershell
$exe = (Resolve-Path 'outputs/Play/0.6.0/Kiln.exe').Path
python -B tools/run.py $work daylight01 --exe $exe --clean-path --user lighttest01 --size 1920x1080 --seconds 200 -- --test-light
python -B tools/run.py $work reopen01 --exe $exe --clean-path --user lighttest01 --headless -- --test-light --restore-light
```

The [lighting test](../game/LightTest.gd) clicks the settings controls, cycles graphics quality, replays actual virtual-controller inputs and holds the aircraft still for each paired HD and analog comparison. The first pass refuses an existing hangar. The second pass looks for a completion receipt and the saved Blue hour preference. A separate [route survey](Survey.md) measures real-time flight without saving pictures during the sample.

For scripted captures use one of `--sky=sun`, `--sky=cloud` or `--sky=blue` alongside `--shots`, `--video`, `--film` or `--benchmark` in the isolated runner. The override applies only to that run. The restart test refuses these overrides.
