# Project contract
JSON; paths relative to project root; exact IDs as id@revision. Time in integer milliseconds; intervals [start_ms,end_ms). No implicit changes to source assets.
- Asset JSON files live in the typed directories in project-management.md; legacy assets/*.json remain readable. Duplicate IDs across typed/legacy folders are errors. Asset format: {id, revision, type, approved, attributes, references}. Types character, costume, style, location, prop, storyboard, script. Attributes are arbitrary JSON object; character may set lock_paths (list of top-level attribute keys). Storyboard template attributes may contain cut_mode, shots (ordered list of camera framing, angle, movement, start_ms/end_ms). Script template attributes may contain beat_pattern. Reference records: {id, role, file, sha256}; file must exist, hash must match, and content must pass a PNG/JPEG/GIF/WebP container check. Convert unsupported formats to a supported still-image container and register the new file/hash; do not silently alter originals. Container screening does not decode pixels or verify visual identity. Supported roles identity, outfit, style, location_geometry, prop, composition, color_lighting, start_frame, end_frame, continuity_frame.
- Episode JSON in episodes/EPISODE_ID/episode.json: {id, project_uid, scenes:[{id, duration_ms, aspect_ratio, cut_mode, assets:{alias:"id@revision"}, storyboard_mode, shots:[{id,start_ms,end_ms,framing,angle,movement,beats:[{start_ms,end_ms,actor,action,dialogue?}]}], dialogue:[{id,speaker,text}], references:[{asset:"alias",id:"reference-id"}], state_in:{}, state_out:{}, overrides:{alias:{attribute:value}}, audio:{ambience,music}}]}.
- project_uid must equal the UUID in project.json for newly initialized projects. Older projects without a manifest keep their prior format; do not assign a new UUID silently.
- dialogue in beat is an ID, not new text. Every dialogue ID must be used exactly once; speaker must equal actor. Actor aliases must resolve to character assets.
- storyboard_mode locked/adaptive/new: unknown modes are errors; locked checks shot count and template fields if supplied; adaptive/new still preserve canonical identity.
- state_in/out record explicit tracked states; consecutive scenes default to continuous unless transition is explicitly discontinuous. Unknown fields are not guessed. If an expected state is set and differs, block.
- Reference file IDs must exist in selected assets; roles and hashes must match. Reference ordering equals prompt order. No explicit references is a warning, not proof of visual identity.
- Overrides of locked values are errors, not auto-repaired. Other overrides are included in the prompt; new canonical revisions require user approval.
- Output run directory is content-addressed by the complete rendered output and validation record (including model, compiler version, scene, resolved assets and exact reference hashes). Mapping key order is normalized; array order is preserved. Both check and compile preflight all scenes before creating outputs. Audio must be an object if supplied. Request records are not provider API payloads.

## Optional v0.5 extension
See [shared direction and storyboard contract](storyboard-engine.md) for scene, shot and beat direction fields, anime motion/art style, storyboard and motion image roles, validation and output. Legacy scene JSON remains supported.

## v0.5.3 shot and action checks
A `one_take` scene requires exactly one shot; `multi_cut` requires at least two. An absent, null, or blank beat action emits warning W009 (dialogue-only, performance-only, or intentional stillness may be valid); a non-string action other than null is an error. Keep explicit stillness as a normal action string. Empty beat lists remain permitted for scenery or establishing shots. Compilation does not invent missing movement or alter dialogue.

## v0.6.0 optional anime extension

See [anime continuity](anime-continuity.md) for versioned cast performance, stage layout, reference roles and planned dialogue clocks. These fields are not required for existing projects.
