# Desktop local race preview

This development slice pairs two game sessions on one computer. Use a staged
copy with a disposable profile, keyboard input and a synthetic partner. Leave
installed builds and normal pilot data alone. Keep the existing profile lock
and focus-loss pause enabled.

## Try a race

1. In the staged game hangar choose Northbank and the 5-inch Freestyle class.
   Press **K**, select **Northbank Apron Circuit** and click **Host local**.
2. Within 30 seconds run the headless partner command below in another
   disposable profile. The partner uses scripted positions and the same race
   menu as **Join local**. It moves forward after GO and exits after a minute.
3. Watch for the shared countdown and the other pilot's craft. Both players
   normally spawn on the same pad, so the avatar hides within half a metre.
   **Esc** cancels a waiting room. Pause, reset or disconnect ends the shared
   race. After a disconnect the local game can continue in free flight.

From the checkout root, set `GAME` to an imported scratch copy of `game`.
Set a fresh `XDG_DATA_HOME` on Linux or `APPDATA` on Windows for each process.
Use the matching Godot executable and native extension for the full game.
The following shell commands exercise the game scripts without native flight.

```sh
godot --headless --path "$GAME" -s "$PWD/tests/mp/LobbyCheck.gd" -- --partner
```

## Regression checks

Run each command separately with a fresh disposable profile. Keep the test
tree together because LobbyCheck reuses RaceCheck's mouse and menu fixtures.

```sh
godot --headless --path "$GAME" -s "$PWD/tests/mp/LobbyCheck.gd"
godot --headless --path "$GAME" -s "$PWD/tests/mp/MpPrepCheck.gd"
godot --headless --path "$GAME" -s "$PWD/tests/race/RaceCheck.gd"
```

The default lobby check clicks both menu buttons with simulated input on an
ephemeral loopback port. It checks session timing at different update rates,
avatar poses, cancellation, class mismatch, stale and malformed data, timeout
and disconnect cleanup. For a two-process check run LobbyCheck with
`-- --test-host` first, then `-- --partner` in a second terminal. The synthetic
host disconnects half a second after GO. Expect zero failures in both processes.

## Integration and limits

- Only the desktop hangar race hub exposes the controls. Main polls the lobby
  while waiting and during flight. RaceController uses the existing launch
  checks and race loop. Local races skip personal-best writes and PB ghost
  selection. Normal game launch and practice behavior still apply.
- Host binds TCP on `127.0.0.1:38461` and stops listening after accepting one
  peer. Join uses that same fixed address. Any local process can connect.
  Use a trusted computer. The matching digest checks the versioned map,
  aircraft class and stock course content. It provides no authentication.
- After both launches the host supplies a GO time on the shared system clock.
  Each process converts it once to monotonic time for the countdown, timers
  and remote rendering. KMP1 snapshots run at up to 40 Hz. Invalid frames,
  repeated sequences, backwards timestamps, excessive age or two seconds
  of silence end the session. Remote motion only feeds RemoteFleet.
- This preview has no discovery, remote networking, custom tracks, shared
  wind settings, standings, split comparison or authoritative race results.
  The headless checks cover the race UI and game scripts with a simulated
  launch. Native flight and visual quality still require a staged Windows run.
