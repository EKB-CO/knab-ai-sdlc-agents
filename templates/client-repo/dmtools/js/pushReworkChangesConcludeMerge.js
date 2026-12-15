/**
 * Project wrapper around the pack's pushReworkChanges.js (rework leg postJSAction).
 *
 * Why: when the PR conflicts with main, the pack starts `git merge origin/main --no-commit`
 * and tells the agent to resolve and stage, not commit. The pack only commits when the
 * staged result DIFFERS from HEAD. If the agent resolves every conflict in favour of the
 * branch (`git checkout --ours`), the staged tree equals HEAD, no commit is made, MERGE_HEAD
 * stays, and the pack's own base-branch sync then refuses with
 * "A merge is already in progress (MERGE_HEAD exists)" - the leg fails and the PR stays
 * conflicting.
 *
 * What: before delegating, if a merge is in progress and no paths are unmerged, conclude it
 * with `git commit --no-edit`. Anything else (still-unmerged paths, no merge) is left to the
 * pack untouched, so its existing refusal/diagnostics still apply.
 *
 * Remove this file, and the postJSAction override in .dmtools/runners/java/copilot-rework.json,
 * once the pack concludes a resolved merge whose result equals HEAD.
 */

var FALLBACK_IDENTITY = '-c user.name="ai-teammate" -c user.email="ai-teammate@users.noreply.github.com"';

function git(command) {
    return cli_execute_command({ command: command });
}

function mergeInProgress(run) {
    try {
        return String(run('git rev-parse --quiet --verify MERGE_HEAD') || '').trim() !== '';
    } catch (e) {
        return false; // exit 1: no MERGE_HEAD, the normal case
    }
}

function hasUnmergedPaths(run) {
    return String(run('git diff --name-only --diff-filter=U') || '').trim() !== '';
}

/**
 * Concludes a fully resolved merge left open in the working tree.
 * Returns 'concluded' | 'no-merge' | 'unmerged-paths' | 'failed'.
 * `run` executes a git command string and throws on a non-zero exit.
 */
function concludeResolvedMerge(run) {
    if (!mergeInProgress(run)) return 'no-merge';
    if (hasUnmergedPaths(run)) return 'unmerged-paths';
    try {
        run('git ' + FALLBACK_IDENTITY + ' commit --no-edit');
        return 'concluded';
    } catch (e) {
        return 'failed';
    }
}

// dmtools-dart resolves './x' against THIS file's directory (.dmtools/js), where the pack's module
// is not. The pack is checked out at agents/ in the workspace, so reach it relatively; the plain
// './' form is kept as the first try for runtimes that resolve it from the pack bundle.
function requirePackModule() {
    try {
        return require('./pushReworkChanges.js');
    } catch (e) {
        return require('../../agents/js/pushReworkChanges.js');
    }
}

function action(params) {
    var outcome = concludeResolvedMerge(git);
    if (outcome === 'concluded') {
        console.log('Concluded the resolved base-branch merge (staged result equalled HEAD, so the pack would have left MERGE_HEAD open).');
    } else if (outcome === 'unmerged-paths') {
        console.warn('Merge still has unmerged paths; leaving it to the pack.');
    } else if (outcome === 'failed') {
        console.warn('Could not conclude the merge; leaving it to the pack.');
    }
    return requirePackModule().action(params);
}

if (typeof module !== 'undefined' && module.exports) {
    module.exports = { action: action, concludeResolvedMerge: concludeResolvedMerge };
}
