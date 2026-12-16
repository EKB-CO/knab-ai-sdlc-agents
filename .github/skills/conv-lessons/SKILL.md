---
name: conv-lessons
description: Recurring conversion mistakes and their fixes (Angular and Spring Boot 3), and how to record a new lesson when the same failure repeats. Load before converting or repairing units.
---

# Lessons

Seed lessons are in [seed-lessons](references/seed-lessons.md); read the section for the kind you are converting
(frontend or backend). They are short and only applied when they match the failure you see.

## Recording a lesson

When the same error signature appears in two or more units of a slice, or a person had to fix the same thing twice,
append to `.conversion/<slice>/lessons.md`:

```text
- [frontend|backend] [convert|verify|quality] One sentence rule, imperative, with the exact construct.
  Evidence: <error id or file>. Seen: <n> times. Status: candidate
```

A person accepts a lesson by changing `candidate` to `accepted`. Only accepted lessons are copied to the project's
`.conversion/lessons.md` (shared across slices) and are applied by every later slice. Keep all lessons together
under about 800 tokens; retire one that did not apply in three slices. A lesson may never relax a gate or the oracle.

## Using lessons

Before each conversion or repair read the project file `.conversion/lessons.md` (accepted) and the slice file. If a
seed or accepted lesson matches the diagnostic you are fixing, apply it first; do not rediscover it.
