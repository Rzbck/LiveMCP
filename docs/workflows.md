# Example workflows

Start with a saved disposable Live Set. All track, device, clip-slot and scene indices are zero-based. Refresh indices after structural changes. Beats are musical beats, not seconds.

## Inspect before changing

Ask: “List the tracks, scenes and mixer state. Do not modify anything.” Use `get_session_info`, `get_scenes`, `get_mixer`.

## Edit a sound

Ask: “Inspect the bass instrument, show its parameters in device order, then adjust only the cutoff after I confirm.” Use `get_device_parameters`, then `set_device_parameter` with the exact returned device and parameter names and a native value inside the reported range. Nested devices use `chain_path`, a sequence of `[chain_index, device_index]` pairs. Read back the result. Do not assume displayed Hz or dB equals the raw value.

## MIDI variation

Create a MIDI clip in an empty slot, populate notes, duplicate to another empty slot, read notes and edit selected note IDs. `add_notes_to_clip` replaces existing notes; use `edit_notes` for targeted edits. Re-read the clip after mutation.

## Scene organization

Read scenes, create a scene, rename it with the expected current name, duplicate or move clips to empty slots, then fire the scene only when playback is desired. Deletion requires explicit confirmation and stopped playback.

## Arrangement

Build Session clips and copy them using `duplicate_to_arrangement` with a destination in beats. Inspect arrangement clips to verify placement.

## Save

Use `save_project` only with an existing ALS file and exact project name. Currently the implementation recognizes the Live 12 Suite Windows title format. It uses Ctrl+S and checks timestamp/title; it is not Save As and cannot independently prove the full path of the open set before sending the shortcut. Avoid duplicate project names and inspect any failure manually.
