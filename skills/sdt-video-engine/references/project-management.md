# Project management v0.4
## Separation
Keep engine code, skill instructions, validator, model adapters and generic examples in the installed skill. Place all user-specific data outside that directory. New project means a clean namespace with its own project.json, project_uid (UUID), title, canonical assets, episodes and output folder. Never inherit characters, style, templates or project preferences by default; explicit reuse requires the user's choice plus a copy/import with provenance and valid project-local references. A project is not an episode.

## Local workspace layout
```text
SDT_Workspace/
  projects/
    PROJECT_ID/
      project.json
      docs/
        Project_Bible.md
      assets/
        characters/     # versioned JSON
        costumes/
        styles/
        locations/
        props/
        media/
          characters/
          styles/
          locations/
          props/
          audio/
          keyframes/
      templates/
        storyboards/
        scripts/
      episodes/
        EPISODE_ID/
          episode.json
          script/
          storyboard/
          keyframes/
          takes/
          audio/
          edits/
          review/
      runs/
        EPISODE_ID/SCENE_ID/CONTENT_KEY/
      deliverables/
      archive/
```
Use `new-project WORKSPACE PROJECT_ID --title TITLE`; project IDs use ASCII letters/digits/hyphen/underscore with human titles kept in manifest. Refuse duplicates, require explicit existing project selection, and do not nest projects. Use `list-projects WORKSPACE` to discover local projects, and `new-episode PROJECT_DIR EPISODE_ID --title TITLE` for episode folders. Only create episode-specific data under that episode, runs and deliverables use episode identifiers. Use relative paths rooted at project, exact version IDs, checksums, and project_uid on episode plans; compile refuses a plan from a different registered project. Do not symlink other projects into a project or allow path escapes. Resolve output paths under the selected root. Keep credentials outside both project and engine; do not store API tokens in manifests.
 
## Persistent storage (Google Drive/private)
When authorized, use the user's existing production root if discoverable; otherwise ask for the destination or whether to create a private SDT Projects folder. For each genuinely new project, create one named child folder and use its actual returned folder ID, not a guessed path. Never put project files in the engine's skill/install folder. Record the selected Drive folder ID in project.json storage metadata (not tokens). On an existing project, retrieve its latest manifest/assets or project archive from that exact verified folder, and preserve file IDs on authorized edits. Mirror the logical layout if Drive folder creation and upload are available; otherwise save a project archive to the correct project folder and note that physical subfolders were not created. Save existing episode deliverables to that episode's folder if provisioned; do not share or change existing privacy. Verify saves. Follow the user's explicit storage preferences for generated images/videos. Never claim Drive storage if unavailable. Project directories/archives must not include core code or unrelated projects. If local storage is ephemeral, stage in a separate project directory and persist before finishing.
 
## Existing v0.3 projects
Read legacy flat assets/*.json and episodes/*.json as before. Do not move or rename existing Drive files, add a manifest, or rewrite reference paths without the user's explicit migration request. A new project uses new-project; a new episode in a legacy project may continue the old layout pending migration. To migrate safely, work in a separate validated copy first; preserve originals, IDs, versions and relative reference mappings, generate project UID and assign it to every episode, rebuild outputs as needed, compare compile results, obtain approval before replacing originals. Reject duplicate version IDs across legacy and typed asset folders.
