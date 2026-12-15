---
applyTo: "**/*.sail,**/*.cs,**/*.csproj"
---

If this repository has a `.conversion/` folder and the file is inside a slice's `source.scope`,
it is read-only evidence of the original application: read it, never edit it. Appian and .NET
sources are converted into a separate target folder from `run.json`. Without a `.conversion/`
folder these rules do not apply.
