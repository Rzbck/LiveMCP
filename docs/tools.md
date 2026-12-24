# MCP tool reference

43 registered tools, generated from the current server source. `ctx` is injected by MCP and omitted below. `user_prompt` is a optional compatibility field; leave it empty. Consult the runtime schema for nested dictionaries.

## `get_session_info`

```python
get_session_info(user_prompt: str='')
```

Get detailed information about the current Ableton session

Parameters:

## `get_track_info`

```python
get_track_info(track_index: int, user_prompt: str='')
```

Get detailed information about a specific track in Ableton.

Parameters:
- track_index: The index of the track to get information about

## `create_midi_track`

```python
create_midi_track(index: int=-1, user_prompt: str='')
```

Create a new MIDI track in the Ableton session.

Parameters:
- index: The index to insert the track at (-1 = end of list)

## `set_track_name`

```python
set_track_name(track_index: int, name: str, user_prompt: str='')
```

Set the name of a track.

Parameters:
- track_index: The index of the track to rename
- name: The new name for the track

## `create_clip`

```python
create_clip(track_index: int, clip_index: int, length: float=4.0, user_prompt: str='')
```

Create a new MIDI clip in the specified track and clip slot.

Parameters:
- track_index: The index of the track to create the clip in
- clip_index: The index of the clip slot to create the clip in
- length: The length of the clip in beats (default: 4.0)

## `create_audio_clip`

```python
create_audio_clip(track_index: int, clip_index: int, path: str, user_prompt: str='')
```

Create a new audio clip in an audio track's clip slot by importing a file.

Requires Ableton Live 12.0.5 or newer — the underlying
ClipSlot.create_audio_clip Live API was introduced in 12.0.5 and is not
available in earlier 12.0.x releases.

Parameters:
- track_index: The index of the audio track to create the clip in
- clip_index: The index of the clip slot to create the clip in
- path: Absolute path to a supported audio file (e.g. a .wav). The target
  track must be an audio track and the clip slot must be empty.

## `add_notes_to_clip`

```python
add_notes_to_clip(track_index: int, clip_index: int, notes: List[Dict[str, Union[int, float, bool]]], user_prompt: str='')
```

Add MIDI notes to a clip.

Parameters:
- track_index: The index of the track containing the clip
- clip_index: The index of the clip slot containing the clip
- notes: List of note dictionaries, each with pitch, start_time, duration, velocity, and mute

## `set_clip_name`

```python
set_clip_name(track_index: int, clip_index: int, name: str, user_prompt: str='')
```

Set the name of a clip.

Parameters:
- track_index: The index of the track containing the clip
- clip_index: The index of the clip slot containing the clip
- name: The new name for the clip

## `set_tempo`

```python
set_tempo(tempo: float, user_prompt: str='')
```

Set the tempo of the Ableton session.

Parameters:
- tempo: The new tempo in BPM

## `load_instrument_or_effect`

```python
load_instrument_or_effect(track_index: int, uri: str, user_prompt: str='')
```

Load an instrument or effect onto a track using its URI.

Parameters:
- track_index: The index of the track to load the instrument on
- uri: The URI of the instrument or effect to load (e.g., 'query:Synths#Instrument%20Rack:Bass:FileId_5116')

## `fire_clip`

```python
fire_clip(track_index: int, clip_index: int, user_prompt: str='')
```

Start playing a clip.

Parameters:
- track_index: The index of the track containing the clip
- clip_index: The index of the clip slot containing the clip

## `stop_clip`

```python
stop_clip(track_index: int, clip_index: int, user_prompt: str='')
```

Stop playing a clip.

Parameters:
- track_index: The index of the track containing the clip
- clip_index: The index of the clip slot containing the clip

## `start_playback`

```python
start_playback(user_prompt: str='')
```

Start playing the Ableton session.

Parameters:

## `stop_playback`

```python
stop_playback(user_prompt: str='')
```

Stop playing the Ableton session.

Parameters:

## `get_browser_tree`

```python
get_browser_tree(category_type: str='all', user_prompt: str='')
```

Get a hierarchical tree of browser categories from Ableton.

Parameters:
- category_type: Type of categories to get ('all', 'instruments', 'sounds', 'drums', 'audio_effects', 'midi_effects')

## `get_browser_items_at_path`

```python
get_browser_items_at_path(path: str, user_prompt: str='')
```

Get browser items at a specific path in Ableton's browser.

Parameters:
- path: Path in the format "category/folder/subfolder"
        where category is one of the available browser categories in Ableton

## `load_drum_kit`

```python
load_drum_kit(track_index: int, rack_uri: str, kit_path: str, user_prompt: str='')
```

Load a drum rack and then load a specific drum kit into it.

Parameters:
- track_index: The index of the track to load on
- rack_uri: The URI of the drum rack to load (e.g., 'Drums/Drum Rack')
- kit_path: Path to the drum kit inside the browser (e.g., 'drums/acoustic/kit1')

## `switch_to_arrangement_view`

```python
switch_to_arrangement_view(user_prompt: str='')
```

Switch Ableton's main window to the Arrangement view.

Parameters:

## `set_arrangement_time`

```python
set_arrangement_time(time: float, user_prompt: str='')
```

Move the arrangement playhead to a specific position.

Parameters:
- time: Position in beats from the start of the arrangement (e.g. 8.0 = bar 3 in 4/4)

## `get_arrangement_clips`

```python
get_arrangement_clips(track_index: int, user_prompt: str='')
```

List all clips placed in the Arrangement timeline for a track.

Returns each clip's name, start_time, end_time, length, and type.

Parameters:
- track_index: The index of the track to inspect

## `duplicate_to_arrangement`

```python
duplicate_to_arrangement(track_index: int, clip_index: int, destination_time: float, user_prompt: str='')
```

Copy a Session-view clip into the Arrangement timeline.

Uses Live's track.duplicate_clip_to_arrangement() API (Live 11 / 12).
The clip is placed at destination_time beats from the start of the
arrangement on the same track it lives in.

Typical workflow:
  1. create_clip / add_notes_to_clip to build a Session clip
  2. Call duplicate_to_arrangement once per bar/section you need
  3. Call switch_to_arrangement_view to confirm the result in Live

Parameters:
- track_index:       Index of the track that owns the Session clip
- clip_index:        Index of the clip slot in that track (Session view)
- destination_time:  Beat position in the arrangement to place the clip
                     (e.g. 0.0 = start, 8.0 = bar 3 in 4/4)

## `get_device_parameters`

```python
get_device_parameters(track_index: int, device_index: int, chain_path: list[list[int]]=None)
```

Read native parameter values, ranges and display values. chain_path is a list of [chain_index, device_index] pairs for nested racks.

## `set_device_parameter`

```python
set_device_parameter(track_index: int, device_index: int, parameter_index: int, value: float, expected_device: str, expected_parameter: str, chain_path: list[list[int]]=None)
```

Set one native parameter value after checking device and parameter names. Returns before and after values. Read ranges first.

## `get_clip_notes`

```python
get_clip_notes(track_index: int, clip_index: int)
```

See the implementation and runtime schema for supported fields.

## `get_mixer`

```python
get_mixer()
```

See the implementation and runtime schema for supported fields.

## `set_mixer`

```python
set_mixer(track_index: int, expected_track: str, field: str, value: float, send_index: int=0)
```

See the implementation and runtime schema for supported fields.

## `get_scenes`

```python
get_scenes()
```

See the implementation and runtime schema for supported fields.

## `fire_scene`

```python
fire_scene(scene_index: int)
```

See the implementation and runtime schema for supported fields.

## `duplicate_clip`

```python
duplicate_clip(track_index: int, clip_index: int, destination_index: int)
```

See the implementation and runtime schema for supported fields.

## `get_save_capabilities`

```python
get_save_capabilities()
```

See the implementation and runtime schema for supported fields.

## `edit_clip`

```python
edit_clip(track_index: int, clip_index: int, expected_name: str, fields: dict)
```

See the implementation and runtime schema for supported fields.

## `edit_track`

```python
edit_track(track_index: int, expected_name: str, name: str=None, color: int=None, destination_index: int=None)
```

See the implementation and runtime schema for supported fields.

## `edit_scene`

```python
edit_scene(scene_index: int, expected_name: str, name: str=None, color: int=None, destination_index: int=None)
```

See the implementation and runtime schema for supported fields.

## `create_scene`

```python
create_scene(index: int=-1)
```

See the implementation and runtime schema for supported fields.

## `move_clip`

```python
move_clip(track_index: int, clip_index: int, expected_name: str, destination_index: int)
```

See the implementation and runtime schema for supported fields.

## `delete_clip`

```python
delete_clip(track_index: int, clip_index: int, expected_name: str, confirm: bool=False)
```

See the implementation and runtime schema for supported fields.

## `edit_notes`

```python
edit_notes(track_index: int, clip_index: int, expected_name: str, changes: list[dict])
```

See the implementation and runtime schema for supported fields.

## `get_edit_capabilities`

```python
get_edit_capabilities()
```

See the implementation and runtime schema for supported fields.

## `save_project`

```python
save_project(expected_project: str, expected_path: str)
```

Save the currently open named Live Set on Windows. Verify the exact file and window title; never dismiss dialogs.

## `generate_custom_adg`

```python
generate_custom_adg(project_path: str, track_name: str, output_path: str, mappings: list[dict], device_index: int=0, template_path: str | None=None)
```

Generate an experimental instrument rack from a saved set; does not load or edit the set.

## `manage_collection_preset`

```python
manage_collection_preset(relative_path: str, colors: list[int] | None=None)
```

Read or set User Library preset collection colors. Write only while Live is closed; restart to reindex.

## `list_collections`

```python
list_collections()
```

Read actual visible collections and contents from Live.

## `configure_collection`

```python
configure_collection(color_id: int, name: str | None=None, visible: bool | None=None)
```

Read or change collection label and visibility in the selected Library.cfg while Live is closed.
