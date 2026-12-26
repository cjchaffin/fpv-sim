# Following the delayed quad

In **Maps**, choose **Violet City**. Leave the map with **Esc**, open **Settings → Latency lab** and choose **Neon chute**. The example stops at **10.260 s** during the recovery from the dive. Stay on **Trail**. Switch from 15 to 35 to 55 ms. Press **V** and **Tab** to compare the actual lens views.

| Video age | Distance to the current pose | Rotation |
| ---: | ---: | ---: |
| 15 ms | 0.42 m | 5.0° |
| 35 ms | 0.99 m | 11.5° |
| 55 ms | 1.57 m | 17.9° |

The [contributor review](https://github.com/cjchaffin/fpv-sim/pull/6#issuecomment-8088159903) identified a contrast problem at 15 ms. The selected quad crossed a luminous pink strip. In the revised inspector the amber silhouette has a dark border. A narrow backing on each pin helps track the two labels. The grey history markers retain their original tint.

The [inspector](../game/video/DelayView.gd) shares each populated aircraft mesh with the preview. The [border shader](../game/video/Contour.gdshader) projects eight offsets behind the selected pose. A constant pixel offset avoids a heavier outline at short range. The preview respects scene depth. Its geometry exists only while inspecting a flight.

[DelayTest](../game/video/DelayTest.gd) checks the camera, the displayed shift, the seven occupied mesh slots of the stock quad and the fixed flight tick. In an isolated graphical run with `--test-delay`, compare `Violet-catch-15.png`, `Violet-1.png` and `Violet-catch-55.png`. The test returns to the pilot's original delays. No cue, controller setting, flight sample or map geometry changes for this comparison.
