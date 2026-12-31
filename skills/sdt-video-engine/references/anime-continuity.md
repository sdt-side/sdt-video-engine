# Anime performance & continuity (v0.6.0)

Optional Storyboard planning extension. Activate only with `direction.medium: "anime"`.
It does not merge separate engine repositories, change live-action direction, or connect to video or voice services.

## Canonical cast and stage

In an approved character asset's `attributes`:

```json
{
  "performance": {
    "voice_register": "Warm, mid-range voice",
    "speech_style": "Short, careful sentences",
    "acting_notes": "Wait a beat before responding"
  }
}
```

All three fields are optional; supplied values must be nonempty strings. Unknown fields are errors. This describes enduring performance, not a specific take. Beat-level `performance.delivery`, gaze, pose and expression remain momentary instructions. An override cannot change canonical performance: register an approved asset revision. Voice directions are notes for casting or ADR, not an actual voice selection, imitation, or audio synthesis.

In an approved location asset's `attributes`, optionally set `"stage_layout": "Window left; bench right."`. The same text is reproduced verbatim in each anime clip that binds that revision, regardless of profile. Alternatively set `direction.stage_layout`; with a single bound location, the compiler shares that exact string across anime scenes of the same location revision in this episode. Different texts for the same revision are errors. With no bound location, repeat the text explicitly per clip; bind one location for automatic sharing. Multiple conflicting canonical layouts are errors. Use `environment` for atmosphere and `state_in/out` for intentional prop changes rather than silently changing the layout. New layout or performance revisions require explicit approval.

## References

`model_sheet` belongs to a character and establishes design; `cast_sheet` establishes the cast design. Neither is an opening frame. Use a story still with the `start_frame` role or omit the opening image. The compiler rejects an opening frame with identical bytes (SHA-256) to a sheet registered on any asset bound in this episode. It cannot detect a differently encoded or mislabeled sheet by visual content. Inspect images before handoff. The original storyboard-grid rule still applies.

## Two clocks and voice handoff

Beat times in storyboard remain clip-local in milliseconds. Each clip starts on the planned episode clock at the previous planned clip end by default, including preceding live-action scenes. An anime scene may specify integer `timeline_start_ms` to insert a gap, never overlap or move backwards. Ordered model prompts stay ordered; timed model prompts use clip-local time. Neither uses absolute episode time as a provider instruction.

Anime compile runs add `dialogue_guide.json` (exact original text, both start/end clocks, cast performance and beat delivery) and `dialogue_guide.md` (human-readable HH:MM:SS.mmm table). Even a silent clip has a cast guide with zero dialogue rows. Both clocks are estimates from planned beats, not recorded speech, final edit, dubbing or subtitle alignment. Review actual timing after editing.

Without optional fields, existing anime input is valid. Live-action prompts do not receive canonical anime performance or layouts, sheet roles or dialogue guide files. Sheet roles, scene stage layout and explicit offsets require anime. All five existing profiles retain their existing capabilities; no prospective Kling profile or unverified provider limits are introduced.
