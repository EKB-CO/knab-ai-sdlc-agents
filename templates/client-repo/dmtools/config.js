// Project config for the dmtools Jira SM and agents (runners in .dmtools/runners/).
// Work is driven by Jira ticket status; GitHub is used for PRs only. Project-owned after install.
module.exports = {
  // Jira status names (override the pack defaults).
  // - The SM moves a ticket to IN_PROGRESS when it starts dev.
  // - The dev agent moves it to IN_REVIEW when it opens the PR; the SM then starts review.
  // - A review asking for changes, a CI failure or a merge conflict moves it to IN_REWORK;
  //   the rework agent returns it to IN_REVIEW.
  // - After merge the pack moves it to READY_FOR_TESTING.
  jira: {
    statuses: {
      IN_PROGRESS: '{{STATUS_IN_PROGRESS}}',
      IN_REVIEW: '{{STATUS_IN_REVIEW}}',
      IN_REWORK: '{{STATUS_IN_REWORK}}',
      READY_FOR_TESTING: '{{STATUS_READY_FOR_TESTING}}'
    }
  }
};
