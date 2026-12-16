const { join } = require('node:path');
const ts = require('typescript');

const root = join(__dirname, '..', '..');
const configPath = join(root, 'tsconfig.json');
const host = {
  getCanonicalFileName: filename => filename,
  getCurrentDirectory: () => root,
  getNewLine: () => ts.sys.newLine,
};

const config = ts.readConfigFile(configPath, ts.sys.readFile);
const parsed = config.error ? undefined : ts.parseJsonConfigFileContent(config.config, ts.sys, root);
const app = process.env.QA_APP;
if (app !== undefined && !/^[A-Z][A-Z0-9]{1,7}$/.test(app)) {
  console.error('Set QA_APP to one released application code');
  process.exitCode = 1;
} else {
  const appSteps = app ? ts.sys.readDirectory(join(root, '..', 'apps', app, 'qa', 'steps'), ['.ts']) : [];
  const diagnostics = config.error ? [config.error] : [
    ...parsed.errors,
    ...ts.getPreEmitDiagnostics(ts.createProgram([...parsed.fileNames, ...appSteps], {
      ...parsed.options, noEmit: true,
    })),
  ];
  if (diagnostics.length) {
    console.error(ts.formatDiagnostics(diagnostics, host));
    process.exitCode = 1;
  }
}
