# Project management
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
 
## Persistent storage
Use a user-authorized persistent location. Ask for the destination when unknown; never assume a particular cloud provider or folder. Keep projects separate from the installed engine, preserve verified IDs and paths when editing, and verify saves. If local staging is ephemeral, persist the project at the authorized destination before delivery. Do not expose user media, credentials, project-specific workflows, or logs in the public repository. A private edition may add user-specific storage and production instructions independently.

## Existing v0.3 projects
Read legacy flat assets/*.json and episodes/*.json as before. Do not move or rename existing project files, add a manifest, or rewrite reference paths without the user's explicit migration request. A new project uses new-project; a new episode in a legacy project may continue the old layout pending migration. To migrate safely, work in a separate validated copy first; preserve originals, IDs, versions and relative reference mappings, generate project UID and assign it to every episode, rebuild outputs as needed, compare compile results, obtain approval before replacing originals. Reject duplicate version IDs across legacy and typed asset folders.
