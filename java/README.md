# Java team module

The Java team's agents, skills and instructions live here, and only here. The installers combine this folder with
`.github/`, so an installed project or `~/.copilot` gets everything together:

```bash
bash scripts/install-local-assets.sh user
bash scripts/install-local-assets.sh repository "$HOME/repos/payments-service"
```

| Folder | Installed as |
|---|---|
| `agents/<name>.agent.md` | `agents/<name>.agent.md` |
| `skills/<name>/` | `skills/<name>/` |
| `instructions/` | `.github/instructions/`, headless (CI) mode only |

- **Change something:** edit it here, then run the installer again. There is no sync step.
- **New agent or skill:** name it `java-<purpose>` and add it here. The installers find it by themselves.
- **One place only:** the installers stop when the same asset is also in `.github/`.
- **Check your change:** `python3 scripts/check_library.py` installs both folders into a temporary project and runs all tests there.
- **Working in this library with Copilot:** Copilot does not read `java/`. Run the user-level install to use these assets here.
- **Links to `convert`** (`../convert/...`, `<skill>/...`) work after installation, not in this folder.

What belongs to the module, and what to agree with others first: [docs/JAVA_MODULE.md](../docs/JAVA_MODULE.md).
