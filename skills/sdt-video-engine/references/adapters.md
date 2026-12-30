# Model adapters
manual: unrestricted text handoff; report that duration, resolution, references and audio are not verified against a service. No external tool calls.
higgsfield: public Anime Studio help describes 3–45 s, 480p/1080p, max 10 reference images, start/end frames and Japanese/English dialogue. Enforce confirmed numeric limits only; keep start/end handling manual because actual combined limits and live tool schema are not verified. Check live capability before dispatch. These are not official API parameters. Other models require a verified capability profile and adapter; use manual until then.
Reference: https://higgsfield.ai/creator-hub/help-center/tools/how-do-i-use-anime-studio

## Shared generation prompt profiles (v0.5)
All use the same direction/shot/beat renderer with physical actions, distinct reference roles, short quoted dialogue, camera and audio, and separate anime art/motion descriptions. The new profiles are offline generation handoffs, not API clients. Only image references are currently registered; video/audio input, edit and extend APIs are not implemented. UI labels use @Image1 etc.; on BytePlus API surfaces translate to the platform's documented reference syntax, and verify actual upload order and supported settings.
- seedance-2.0: ordered shots by default, concrete action/camera, one primary motion; no guessed numeric limits.
- seedance-2.5: ordered shots by default; checks standard single-pass max 30 s and 30 image references. Other service/mode-specific limits must be verified.
- muse-video-2: timed shot/beat blocks by default; checks Meta Model API 4–30 whole seconds, 720p, documented aspect ratios, up to 20 image references.
- manual/higgsfield: legacy behavior for existing scenes; new direction fields opt in to common rendering.

Primary references (reviewed 2026-12-31):
- ByteDance/BytePlus Seedance 2.0 prompt guide: https://ai.byteplus.com/ark/region:ap-southeast-1/docs/seedance-2-0-prompt-guide
- ByteDance Seedance 2.5 model announcement: https://seed.bytedance.com/en/blog/one-take-creation-flexible-referencing-introducing-seedance-2-5
- Seedance 2.5 official guide as republished by Higgsfield: https://higgsfield.ai/enterprise-help-center/platform/seedance-prompt-guides
- Meta Muse Video 2 API: https://dev.meta.ai/docs/muse-video
- Higgsfield Muse Video 2 prompting guidance: https://higgsfield.ai/blog/muse-2-0-on-higgsfield

These are deliberately not a feature parity claim. Keep reference binding and scene intent portable, adapt timing and documented limits only. Test on the actual provider before paid generation.
