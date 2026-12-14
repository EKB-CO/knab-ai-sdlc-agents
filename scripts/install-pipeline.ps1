# Wrapper: .\install-pipeline.ps1 PROJECT_PATH --values FILE [--mode vendored|referenced] [--stack java|angular] [--dry-run]
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
foreach ($c in @(@('py', '-3'), @('python3'), @('python'))) {
    if (Get-Command $c[0] -ErrorAction SilentlyContinue) {
        $extra = @($c | Select-Object -Skip 1)
        & $c[0] @extra (Join-Path $here 'install_pipeline.py') @args
        exit $LASTEXITCODE
    }
}
Write-Error 'Python 3 is required for the pipeline installer'
exit 1
