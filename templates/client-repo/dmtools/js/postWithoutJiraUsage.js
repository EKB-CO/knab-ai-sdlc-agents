/**
 * Project wrapper around a pack postJSAction that keeps token usage OFF the Jira ticket.
 *
 * Why: the pack's post-actions post a `[<agent>]: {...usage json...}` comment to the ticket for every
 * leg. Those comments are machine noise that the next leg reads back as ticket context (comments.md),
 * so each round pays tokens to re-read the previous round's usage. Usage is reported only as the
 * GitHub job summary (report-copilot-usage.js reads outputs/*_usage.json, not the manifest below).
 *
 * What: the pack finds usage files through the manifest outputs/token_usage_files.json. Before
 * delegating, overwrite that manifest with an empty list so the pack finds nothing to post. The
 * *_usage.json files themselves stay untouched for the job summary and the artifact.
 *
 * The wrapped pack module comes from customParams.jsPath (the runner lists the pack file there and
 * dmtools rewrites it to the absolute path inside the unpacked pack); if that is not rewritten, the
 * newest unpacked pack under ~/.dmtools/packs that contains the same file name is used.
 *
 * Remove this file and the postJSAction/jsPath overrides in the runners once the pack can skip the
 * Jira usage comment (for example a customParams switch).
 */

var MANIFEST = 'outputs/token_usage_files.json';

function silenceUsageManifest(write) {
    try {
        write({ path: MANIFEST, content: '[]' });
        return true;
    } catch (e) {
        console.warn('Could not clear ' + MANIFEST + ' (usage comment may still be posted): ' + (e.message || e));
        return false;
    }
}

function baseName(p) {
    return String(p || '').split('/').pop();
}

function findPackModule(name) {
    if (!name) return '';
    try {
        var out = String(cli_execute_command({
            command: 'bash -c \'ls -dt "$HOME"/.dmtools/packs/*/js/' + name + ' 2>/dev/null | head -1\''
        }) || '').trim();
        return out.split('\n')[0].trim();
    } catch (e) {
        return '';
    }
}

function requirePackModule(params) {
    var jp = (params && params.jobParams) || params || {};
    var cp = jp.customParams || {};
    var packPath = cp.jsPath;
    if (!packPath || packPath.charAt(0) !== '/') {
        console.warn('customParams.jsPath not resolved by dmtools (got: ' + JSON.stringify(packPath) +
            '); searching ~/.dmtools/packs');
        packPath = findPackModule(baseName(packPath)) || packPath;
    }
    if (!packPath) throw new Error('postWithoutJiraUsage: customParams.jsPath is not set in the runner config');
    return require(packPath);
}

function action(params) {
    silenceUsageManifest(function (args) { return file_write(args.path, args.content); });
    return requirePackModule(params).action(params);
}

if (typeof module !== 'undefined' && module.exports) {
    module.exports = { action: action, silenceUsageManifest: silenceUsageManifest, MANIFEST: MANIFEST };
}
