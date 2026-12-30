# Storyboard & common direction

The agent authors a proposed scene plan from the source script; the offline compiler validates and exports it. No automatic LLM calls, image generation, or model submission. Preserve approved dialogue and locks. Use a one-take when the scene needs no cut; use cuts only when motivated by story, viewpoint or rhythm. For short clips prefer fewer, clear actions. No fixed shot count is required.

Optional additions to existing scene JSON (all values are nonempty strings):
- `direction`: `medium` (`live_action` or `anime`), `intent` (observable dramatic purpose), `environment`, `lighting`, `visual_style`, `continuity`, `constraints`, `timing` (`ordered` or `timed`).
- `anime`: `art_style`, `motion_style`, `linework`, `shading`, `compositing`, `effects`. Requires anime medium. Describe visual design separately from motion (held poses, limited animation, animation timing, background parallax); physical FPS is not guaranteed.
- Each shot's `direction`: `composition`, `blocking` (screen positions, eyelines), `focus`, `lighting`, `transition` (from previous shot in scene), `sound`. First shot or one-take cannot specify a transition other than continuous.
- Each beat's `performance`: `pose`, `gaze`, `expression`, `delivery`. Keep the existing actor/action/dialogue ID and exact original-language dialogue.
- Reference role `storyboard` binds a registered image to shot order/staging only; `motion` binds an image to pose/implied movement only. The image itself is not generated and is not a finished page or opening frame. Existing image roles and exact hashes remain intact. Order remains upload order.

Example additions (merge into existing validated scene; do not replace required fields):

```json
{
  "direction": {
    "medium": "anime",
    "environment": "Commuter train, seats beside the window",
    "lighting": "Late afternoon light from screen left",
    "timing": "ordered",
    "constraints": "No subtitles or added text"
  },
  "anime": {
    "art_style": "Hand-drawn cel animation, clean contour lines",
    "motion_style": "Held poses with subtle blinking and hair movement",
    "compositing": "Layered scrolling background"
  }
}
```

The compiler writes `storyboard.json` beside existing outputs. It is an editable planning representation with exact millisecond intervals, ordered reference labels, staging, performance, audio, dialogue and continuity. Edit the source episode JSON (not the run output) and recompile for a new content-addressed run. A multimodal agent can use this plan to draw a storyboard grid if requested, then register that grid as a reference with a hash. Do not submit the grid as the opening frame unless explicitly requested.

The new model modes share one prompt renderer; timing defaults to ordered shots for Seedance and timed shots/beats for Muse. Explicit timing overrides the default. A manual/Higgsfield scene without new fields retains the legacy compiler format; new fields opt in to the common renderer. Internal timing is always checked precisely even when the prompt uses approximate order. Static checks cover explicit data contradictions, not arbitrary prose semantics, real speech length, actual visual consistency or exact playback timing.
