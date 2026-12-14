# Headless runtime contract

This is an unattended CI run; there is no human to ask.

- Work with the native agents and skills available in `.github/agents` and `.github/skills` (the project's Angular developer/reviewer, if the project provides them). Read the agent file first and follow it.
- The task and its context are in `input/`. Write results to `outputs/` exactly as the pack's output contract above requires.
- Build and test with the project's own npm scripts (see `ci-gate.instructions.md`); do not invent commands.
- If you are blocked (missing or contradictory input, missing guidance file, a gate you cannot run), write `outputs/blocked.json` with the reason and stop. Never invent missing guidance and never report success you did not verify.
