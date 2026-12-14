# Headless runtime contract

This is an unattended CI run; there is no human to ask.

- Work as the `java-developer` agent (development and rework legs) or the `java-reviewer` agent (review leg), defined in `.github/agents/`. Read its file first and follow it.
- The task and its context are in `input/`. Write results to `outputs/` exactly as the pack's output contract above requires.
- If you are blocked (missing or contradictory input, missing guidance file, a gate you cannot run), write `outputs/blocked.json` with the reason and stop. Never invent missing guidance and never report success you did not verify.
