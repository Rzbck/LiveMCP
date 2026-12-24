# Device Control and collections

`presets/Device Control.adg` is an empty eight-macro Instrument Rack template. Copy it to your User Library and load it on a MIDI track. Add an instrument inside the rack, enter Live's Macro Map mode, map parameters and rename the macros to match your performance needs. This is not a universal audio-effect rack and does not automatically map arbitrary instruments.

Suggested organization: create a collection named LIVE TOOLS and assign Device Control to it using Live's browser. The core server does not require this collection. APC MIDI Pulse is not distributed with this release.

## Experimental generator

`generate_custom_adg` reads a saved ALS file and a compatible instrument rack template ADG containing a device. Supply the unique track name, source device index, new output path and exactly eight mapping dictionaries with `parameter` (XML tag), `name`, `min`, `max`, and optional zero-based `occurrence`. Ranges must contain the original manual value. It writes a new ADG, not the source set. Test the generated preset in a disposable set; parameter scaling and rack structures vary. It is not a general-purpose automatic mapping engine.

## Collections

`list_collections` reads visible collections from Live. `configure_collection` reads or changes a color ID (1–7), name and visibility in Library.cfg. `manage_collection_preset` reads or changes color IDs for an existing preset relative to User Library. Omit colors for a read; an empty list clears assignments. Offline writes require Live closed and existing compatible metadata. Backups are created. Fresh libraries without metadata are not yet supported by the editor. Restart Live and allow indexing before checking results. Prefer the native UI if metadata discovery fails.
