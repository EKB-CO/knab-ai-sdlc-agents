# Run the conversion workstation (JDK 21, Node, Chromium, Copilot CLI) in a container (Windows, macOS, Linux).
#
#   & conversion-kit\scripts\conv-container.ps1 build
#   & conversion-kit\scripts\conv-container.ps1 up [--profile dotnet] [--profile mocks]
#   & conversion-kit\scripts\conv-container.ps1 run -Repo PATH [-Workspace PATH] [-EnvVar NAME,NAME] [-- command...]
#   & conversion-kit\scripts\conv-container.ps1 down
#
# Same behavior as conv-container.sh: the original repository is mounted read-only at /source, a writable git
# clone of it (default PATH-conv) at /work, the library read-only at /kit. Credentials are passed by variable name only.
# $env:CONV_ENGINE = 'podman' uses Podman instead of Docker. Default command: copilot.
param(
    [Parameter(Position = 0, Mandatory = $true)][ValidateSet('build', 'up', 'down', 'run')][string]$Command,
    [string]$Repo,
    [string]$Workspace,
    [string[]]$EnvVar = @(),
    [Parameter(ValueFromRemainingArguments = $true)][string[]]$Rest
)
$ErrorActionPreference = 'Stop'
$lib = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$dockerDir = (Resolve-Path (Join-Path $PSScriptRoot '../docker')).Path
$engine = if ($env:CONV_ENGINE) { $env:CONV_ENGINE } else { 'docker' }
$image = if ($env:CONV_IMAGE) { $env:CONV_IMAGE } else { 'conv-kit' }
$network = 'conv-net'
if (-not (Get-Command $engine -ErrorAction SilentlyContinue)) { throw "$engine is not installed (set CONV_ENGINE=podman for Podman)" }
$compose = Join-Path $dockerDir 'compose.scratch.yaml'

function Initialize-Network {
    & $engine network inspect $network *> $null
    if ($LASTEXITCODE -ne 0) { & $engine network create $network | Out-Null }
}

switch ($Command) {
    'build' {
        $gradle = $env:GRADLE_VERSION
        if (-not $gradle) { $gradle = (Invoke-RestMethod 'https://services.gradle.org/versions/current').version }
        if (-not $gradle) { throw 'Could not resolve the current Gradle version; set GRADLE_VERSION' }
        # UID and GID of a Windows host are not meaningful; the defaults (1000) are used.
        & $engine build -f (Join-Path $dockerDir 'Dockerfile') --build-arg "GRADLE_VERSION=$gradle" -t $image $dockerDir
    }
    'up' {
        Initialize-Network
        & $engine compose -f $compose @Rest up -d --wait
    }
    'down' {
        & $engine compose -f $compose --profile dotnet --profile mocks down
    }
    'run' {
        if (-not $Repo -or -not (Test-Path -PathType Container $Repo)) { throw '-Repo must be an existing directory' }
        $repoPath = (Resolve-Path $Repo).Path
        if (-not $Workspace) { $Workspace = "$repoPath-conv" }
        if (-not (Test-Path -PathType Container $Workspace)) {
            if (-not (Test-Path (Join-Path $repoPath '.git'))) { throw "$repoPath is not a git repository: create a writable copy yourself and pass -Workspace" }
            & git clone --no-hardlinks $repoPath $Workspace
            Write-Host "created workspace $Workspace (a clone of $repoPath)"
        }
        $workspacePath = (Resolve-Path $Workspace).Path
        if ($workspacePath -eq $repoPath) { throw 'the workspace must not be the original repository' }
        & $engine image inspect $image *> $null
        if ($LASTEXITCODE -ne 0) { throw "image $image not found: run build first" }
        Initialize-Network

        $dockerArgs = @('run', '--rm', '-it', '--network', $network,
            '-v', "${repoPath}:/source:ro", '-v', "${workspacePath}:/work", '-v', "${lib}:/kit:ro",
            '-v', 'conv-copilot-home:/home/conv/.copilot', '-v', 'conv-gradle-cache:/home/conv/.gradle',
            '-v', 'conv-npm-cache:/home/conv/.npm', '-v', 'conv-playwright:/ms-playwright',
            '-e', 'CONV_SOURCE=/source')
        foreach ($name in @('COPILOT_GITHUB_TOKEN', 'GH_TOKEN', 'GITHUB_TOKEN') + $EnvVar) {
            if ($name -and [Environment]::GetEnvironmentVariable($name)) { $dockerArgs += @('-e', $name) }
        }
        $dockerArgs += $image
        $dashes = [Array]::IndexOf($Rest, '--')
        if ($dashes -ge 0 -and $dashes -lt $Rest.Length - 1) { $dockerArgs += $Rest[($dashes + 1)..($Rest.Length - 1)] }
        & $engine @dockerArgs
        Write-Host "Review the result: git -C `"$workspacePath`" status   (branch conv/<slice>, folder .conversion/)"
    }
}
