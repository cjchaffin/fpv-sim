# Video kits on each aircraft

Kiln 0.7 remembers one HD kit and one analog kit per aircraft. A kit holds the camera, video transmitter (VTX) and goggles. Each camera keeps its own tilt and horizontal field of view. The video antenna, action camera, radio and pilot display settings stay independent.

## Switching formats

1. On a disposable aircraft, choose HD sprint, the HD short buffer transmitter and the HD fast display. Set 41° tilt and 121° field of view.
2. Choose the analog nano camera. The first switch fills in matching analog accessories. Choose the analog pico transmitter and buffered goggles, then set 17° tilt and 94° field of view.
3. Switch format through Settings. Expect the three earlier HD choices and the 41° / 121° view. Switch again to restore the analog kit and 17° / 94° view.
4. From analog, explicitly pick the standard HD goggles. Expect HD sprint and the short buffer transmitter to return with the **standard goggles**. That explicit choice takes precedence over the saved fast display. A subsequent format round trip should bring back the standard goggles.
5. Change only the camera within the same format. Compatible accessories stay in place. A new lens starts at its catalog tilt and field of view. Returning to a previously used lens restores its own settings.

These are integration checks for the menus. The isolated script below exercises the model behind them.

## Storage and recovery

The current `parts` remain authoritative. The optional `video_kits` field stores just the *inactive* kit, preventing a stale duplicate from replacing the active selection. A version 1 aircraft flying HD might contain this additional field.

```json
{
  "video_kits": {
    "sd": {
      "camera": "sd_nano",
      "vtx": "sd_pico",
      "goggles": "sd_box"
    }
  }
}
```

When analog is current, the inactive row uses `hd`. Each row must have exactly those three slots, each containing a recognized string ID of the right slot and format. Missing, mismatched or malformed rows are ignored as a unit. The active format is determined by the selected camera. A mixed outgoing setup cannot become a remembered kit. A supplied row for the active format cannot override live parts.

For older saves the existing `last_hd` field can name any recognized HD camera, including HD compact or HD sprint. When the inactive HD kit is valid, its camera takes priority. With no usable history, the first matching catalog parts supply the defaults. Stock aircraft and non-video edits create no kit row. Per-camera `optics` remain separate from the accessory IDs. The existing aircraft copy operation should deep-copy these dictionaries along with the other fields.

## Integration contract

- After normalizing parts, tilt, field of view and optics on read, call `Kit.restore(aircraft, entry)` in [Profiles](../game/Profiles.gd). It replaces the older single-camera allowlist and updates only `last_hd` and optional `video_kits`.
- Settings uses `Kit.other_camera(aircraft)` as the desired camera ID. Pass it to `BuildEdit.preview(aircraft, "camera", id)`. The Workbench can request any slot through that same preview.
- [BuildEdit](../game/aircraft/BuildEdit.gd) returns the [catalog preview](../game/catalog/Catalog.gd) fields `before`, `after`, `changed`, `linked`, `valid`, `compatible` and `warnings`. Both `before` and `after` contain part selections. The extra `aircraft` field is a detached complete candidate with optics, accessory memory and updated flight inputs. `cleared` lists only the Match inputs actually removed.
- Replacing any onboard component clears `grams`. Changing the battery directly or through a linked part also clears `charge` and `milliohm`. A same-format goggle swap leaves all three inputs alone. A goggle change that also replaces the onboard camera or transmitter clears matched mass.
- An invalid request returns `valid == false` and an unchanged copy. An unchanged selection has no side effects. Review linked changes and compatibility before committing. Keep the original aircraft until the candidate can be saved. Cancel or roll back by discarding the candidate. Neither [Kit](../game/catalog/Kit.gd) nor BuildEdit writes a file or opens a controller.

## Isolated test

Use a fresh local scratch project, a private user directory and the expanded catalog. Put `config_version=5` in `project.godot`. Copy `game/catalog/{Catalog,PartsData,Kit}.gd` under `catalog/` and `game/aircraft/BuildEdit.gd` under `aircraft/`. Place [KitCheck.gd](../tests/catalog/KitCheck.gd) at the root. From a shell with an isolated Godot 4.8 console executable, run

```bat
"%GODOT%" --headless --audio-driver Dummy --path "%SCRATCH%" --log-file "%SCRATCH%\kit.log" --script res://KitCheck.gd
```

Check the process exit code, the `KIT PASS` summary and an error-free log. The test uses synthetic dictionaries and JSON round trips. It covers all catalog options from stock, format changes through every video slot, individual lens settings, damaged memory, deep-copy isolation and linked battery or frame substitutions. The real hangar file rotation, menu flow and renderer require separate integration checks.

Godot 4.8 stable `6b1d9928d` passed **11,756 checks** with zero failures on the isolated draft. The test exercised all 68 stock part requests. It also paired 12 HD kits with 8 analog kits in both directions and tried 13 video selections per pair, giving **2,496 requests**. Each checked the selected parts, the inactive kit, the next Settings camera and the active view.
