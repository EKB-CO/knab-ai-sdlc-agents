---
name: agent-repo-scaffolding
description: Structure native Copilot agents, skills, references and scoped instructions with ownership-safe updates, while separating local assets from headless dmtools/CI configuration. Use when adding a shared capability, preparing consumer integration or scaffolding factory files.
---

# Native agent repository scaffolding

1. Identify requested assets, local versus headless use, project ownership and
   existing instructions/files. The factory specialist is local-only.
2. Read [layout and ownership](references/layout.md) when generating or syncing
   files. Use native formats, not fa-specific metadata or YAML profiles.
3. Create lean agent entrypoints and unique named skill directories; package all
   referenced templates/scripts/licenses. Keep broad knowledge demand-loaded.
4. Refuse conflicts, preserve manual files and project instructions, and show
   scoped changes. Keep headless configs/runtime locks out of local prerequisites.
5. Validate metadata, relative links, dependency closure and repeat-update behavior.
   Provider discovery still requires selected-client evidence. Do not run
   dmtools locally or enable live automation as part of scaffolding.

Output: native file tree, ownership/dependency manifest or proposal, scoped files
and validation handoff. No installer or runtime capability is implied by folders.
