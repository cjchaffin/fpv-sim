# Match the aircraft in Workbench

Choose the closest parts in **Workbench** and duplicate the aircraft to keep a baseline. Select the copy and open **Match**. From the hangar, press **B** and then **M**.

**Catalog** shows the selected parts with a full battery. **Current** shows the saved aircraft. **Draft** shows what **Save match** will apply. Amber marks a change. **Pilot input** means someone entered a value. The simulator cannot verify it. **Estimate** and **Full pack** identify the defaults.

| Row | Range | Fine step | Coarse step |
| --- | ---: | ---: | ---: |
| All-up weight including the battery | 250–1,800 g | 1 g | 50 g |
| Resistance of the whole pack including leads | 3–100 mΩ | 1 mΩ | 5 mΩ |
| Charge at each reset | 10–100% | 1 point | 10 points |

Click a row or use **↑ ↓** to select it. Use **← →** for fine steps and **Shift + ← →** for coarse steps. The inner buttons take fine steps and the outer buttons take coarse steps. A fractional estimate stays intact until you edit that row. From 19.5 mΩ, one fine step takes you to 19 or 20 mΩ.

- **Reset** or **Backspace** removes the selected input. **Reset all** returns the draft to the catalog. Entering the catalog number manually keeps the pilot input label.
- **Save match** or **Enter** applies the draft to this aircraft. **Cancel** or **Esc** discards the entire draft, including any resets. In read-only mode you can preview changes and cancel.
- Changing an onboard part clears the saved weight. Switching packs also clears resistance and starting charge. Revisit **Match** after a part change.

## Read the three examples

On a stock K5 copy, try **+50 g**, **+1 mΩ** and **−10** charge points. The draft should show **720 g**, **25 mΩ** and **90%**.

1. Body inertia scales by 720 ÷ 670, about **1.075×**. The model holds balance, shape and rotor inertia fixed. Each body moment stays within the [model limits](Aircraft-Match.md#how-the-model-uses-the-settings).
2. The resistance example shows **0.50 V at 20 A** from 20 × 0.025 Ω. Actual simulated voltage sag also depends on load history and state of charge.
3. The 1,300 mAh pack starts each reset with **1,170 mAh**. Nominal capacity stays the same.

Cancel this example before a flight comparison. Change one row at a time and keep the pad, tune, weather and stick inputs consistent. See [the comparison procedure](Aircraft-Match.md#compare-one-change).

## Verify the page

From the checkout on Windows, set `$work` to the absolute local work folder containing the project's portable Godot 4.8. This runs the [synthetic view check](../tests/pilot/MatchViewCheck.gd) in a new headless project with isolated settings.

```powershell
& {
    $base = Join-Path $work ('match-view-' + [Guid]::NewGuid().ToString('N').Substring(0, 8))
    $game = Join-Path $base 'game'
    $saved = @{}
    try {
        foreach ($name in 'APPDATA','LOCALAPPDATA','TEMP','TMP') {
            $saved[$name] = [Environment]::GetEnvironmentVariable($name)
            $dir = New-Item -ItemType Directory -Path (Join-Path $base $name) -Force
            [Environment]::SetEnvironmentVariable($name, $dir.FullName)
        }
        New-Item -ItemType Directory -Path (Join-Path $game 'aircraft') -Force | Out-Null
        New-Item -ItemType Directory -Path (Join-Path $game 'catalog') -Force | Out-Null
        Copy-Item game/aircraft/Match.gd (Join-Path $game 'aircraft')
        Copy-Item game/catalog/Catalog.gd, game/catalog/PartsData.gd (Join-Path $game 'catalog')
        Copy-Item game/MatchView.gd $game
        Copy-Item tests/pilot/MatchViewCheck.gd $game
        'config_version=5' | Set-Content (Join-Path $game 'project.godot') -Encoding ascii
        $engine = Join-Path $work 'engine/Godot_v4.8-stable_win64_console.exe'
        & $engine --headless --audio-driver Dummy --path $game --script res://MatchViewCheck.gd --log-file (Join-Path $base 'check.log') --quit-after 120
        if ($LASTEXITCODE -or -not (Select-String -Path (Join-Path $base 'check.log') -Pattern 'MATCH_VIEW PASS' -Quiet)) {
            throw 'Aircraft matching checks failed'
        }
    } finally {
        foreach ($name in $saved.Keys) { [Environment]::SetEnvironmentVariable($name, $saved[$name]) }
    }
}
```

On 26 December 2026, the [draft](../game/MatchView.gd) passed 6,641 checks covering keyboard controls, bounds, resets, input labels, read-only behavior, long names and target spacing. A separate headless run used the deck's text routines and bundled fonts. All 3,072 labels fit across 48 draws at 1600 × 900, 1600 × 1000, 1600 × 1200 and 2100 × 900 logical pixels, including space for a save error.

The [profile fixture](../tests/profiles/matching.py) separately checks aircraft settings through save, copy, restart and backup recovery. It includes `ModesView.gd` for switch defaults. A rendered release check should also verify the workbench shortcut, save and cancel paths, part changes and return to flight.
