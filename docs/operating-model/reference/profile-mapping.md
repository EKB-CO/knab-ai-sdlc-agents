# Reference: complete profile mapping

**Complete mapping.** The repository currently has **50 agents and 38 skills**. Every one of them appears in at
least one profile below. Duplication across profiles is intended: an asset used by several roles is listed
in each of them. Names are exact; `(+ ...)` after an agent lists the other members of its family.

**`core`** (everyone)
- Skills: `ai-context-engineering`, `conv-lessons`
- Instructions: `common.instructions.md`, `common/scope_and_git_hygiene.md`

**`appian-analysis`** (Alina)
- Agents: `appian-discovery`, `appian-analyser`, `appian-interface-capture`, `appian-inventory` (+ `-coordinator`,
  `-analyzer`, `-data`, `-security`, `-reviewer`), `appian-verification-coordinator` (+ `appian-verify-inventory`,
  `-structure`, `-correctness`, `-consistency`, `-cross-application`)
- Skills: `appian-ba-analysis`, `appian-to-java-angular-migration`, `conv-intake-router`, `conv-prerequisites`,
  `conv-planning`, `conv-workflow`

**`ba`** (Anton)
- Agents: `business-analyst`, `appian-stories-coordinator` (+ `-behavior`, `-data`, `-integration`), `appian-inventory`
  (+ coordinator, analyzer, data, security, reviewer), `appian-verification-coordinator` (+ the five verifiers),
  `appian-interface-capture`, `conv-discovery`, `conv-reporter`
- Skills: `appian-ba-analysis`, `appian-to-java-angular-migration`, `sdlc-tracker-integrations`,
  `conv-intake-router`, `conv-decisions`, `conv-review-report`, `conv-workflow`

**`architecture`** (Eduardo)
- Agents: `solutions-architect`, `technical-lead`, `devops-engineer`, `appian-migration-reviewer`,
  `net-to-java-migration`, `conv-lead`, `conv-planner`, `conv-decision-analyst`,
  `conv-discovery`, `conv-reviewer`, `conv-reporter`
- Skills: `appian-to-java-angular-migration`, `net-to-java-migration`, `client-repo-onboarding`,
  `sdlc-tracker-integrations`, `github-actions-sdlc-pipeline`, `ai-sdlc-security-governance`, `conv-intake-router`,
  `conv-prerequisites`, `conv-planning`, `conv-decisions`, `conv-workflow`, `conv-review-report`,
  `conv-verify-triage`, `conv-target-spring-gradle`, `conv-target-angular`
- Instructions: `iac.instructions.md`, `java.instructions.md` and `java/`

**`qa`** (Oleksii, Oleksandr)
- Agents: `qa-engineer`, `appian-qa-design-coordinator` (+ `-scenario-writer`, `-scenario-verifier`,
  `-automation-engineer`, `-automation-reviewer`, `-execution-orchestrator`, `-failure-analyst`),
  `appian-interface-capture`, `conv-test-author`, `conv-oracle-author`
- Skills: `appian-qa-testing`, `appian-ba-analysis` (required dependency of the QA skill), `conv-quality-oracle`,
  `conv-quality-tests`, `conv-verify-triage`, `conv-workflow`
- Instructions: `testing.instructions.md`, `conv-state.instructions.md`

**`java-dev`** (Mindia, Gaziz, Natan)
- Agents: `java-developer`, `java-reviewer`, `net-to-java-migration`,
  `conv-backend-converter`, `conv-test-author`, `conv-reviewer`, `appian-migration-reviewer`, `devops-engineer`
- Skills: `java-best-practices`, `net-to-java-migration`,
  `conv-appian-logic-to-spring`, `conv-dotnet-to-spring`, `conv-node-to-spring`, `conv-target-spring-gradle`,
  `conv-convert-loop`, `conv-quality-tests`, `conv-verify-triage`, `conv-review-report`, `conv-intake-router`,
  `conv-prerequisites`, `conv-workflow`, `github-actions-sdlc-pipeline`
- Instructions: `java.instructions.md` and `java/`, `testing`, `conv-state`, `conv-sources`

**`angular-dev`** (Norbert, Stefan)
- Agents: `angular-developer`, `appian-component-creator`, `appian-interface-converter`, `appian-interface-capture`,
  `conv-frontend-converter`, `conv-test-author`, `conv-reviewer`, `appian-migration-reviewer`
- Skills: `appian-style-library`, `appian-to-java-angular-migration`, `conv-appian-ui-to-angular`,
  `conv-react-to-angular`, `conv-target-angular`, `conv-convert-loop`, `conv-quality-tests`, `conv-verify-triage`,
  `conv-review-report`, `conv-intake-router`, `conv-prerequisites`, `conv-workflow`
- Instructions: `testing`, `conv-state`, `conv-sources`

**`factory`** (maintainers; matches `.github/headless-excluded.txt` for the local-only part)
- Agents: `ai-sdlc-factory-agent`
- Skills: `dmtools-dart`, `dmtools-java`, `dmtools-factory-architecture`, `dmtools-agent-authoring`,
  `agent-repo-scaffolding`, `agentic-orchestration-patterns`, `ai-sdlc-security-governance`,
  `github-actions-sdlc-pipeline`, `sdlc-tracker-integrations`, `factory-ops-troubleshooting`,
  `token-burn-monitoring`, `token-spend-tracking`, `client-repo-onboarding`
- Instructions: `native-assets.instructions.md`

**Dependencies added to the lists above.** The dependency check found skills that the lists in this section
left out. They are in the manifests, each marked `# dependency of ...`. Review them with the role owners;
each one adds context to that role, so the alternative is to change the agent that needs it.

| Profile | Added skill | Needed by |
|---|---|---|
| `angular-dev` | `conv-decisions`, `conv-target-spring-gradle` | `conv-workflow`, `conv-test-author` |
| `appian-analysis` | `conv-decisions` | `conv-workflow` |
| `architecture` | `conv-convert-loop`, `java-best-practices` | `conv-verify-triage`, `net-to-java-migration` |
| `ba` | `conv-prerequisites`, `java-best-practices`, `net-to-java-migration` | `conv-discovery`, `business-analyst`, `net-to-java-migration` |
| `java-dev` | `conv-decisions`, `conv-target-angular` | `conv-workflow`, `conv-test-author` |
| `qa` | `appian-to-java-angular-migration`, `conv-convert-loop`, `conv-decisions`, `conv-target-angular`, `conv-target-spring-gradle` | `appian-interface-capture`, `conv-verify-triage`, `conv-workflow`, `conv-test-author` |
