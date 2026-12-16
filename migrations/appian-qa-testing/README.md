# Appian migration QA

Install the local assets (or use this checkout's native agents and skills).
Keep the client project and all QA outputs outside the library. You need the
`appian-ba-analysis` and `appian-qa-testing` skills, Python 3.9+ and, for
automation, Node 20+ and a Playwright Chromium installation.

In Copilot, say **“Use `appian-qa-testing` to check QA status for `<APP>` in
`<PROJECT>`.”** Start after BA releases the application at S8. Copilot
shows what is ready and the next action, from scenario review through target
comparison. Ask it to show the scenario, automation or Appian reference review;
after you make a decision, Copilot records it without asking you to edit JSON
or copy hashes. Authorize each non-production run separately.

See the [QA conversation guide](../../.github/skills/appian-qa-testing/docs/qa-user-flow.md)
for example requests, review decisions and evidence.

See the [run sequence](../../.github/skills/appian-qa-testing/RUN-SEQUENCE.md)
and [contract](../../.github/skills/appian-qa-testing/docs/QA-CONTRACT.md).
The prior export-only examples informed catalog rendering and evidence status;
they were not imported as a verified or executable baseline.
