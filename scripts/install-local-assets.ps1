[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [ValidateSet('User', 'Repository')]
    [string]$Scope,
    [string]$RepositoryPath,
    [switch]$DryRun
)

$ErrorActionPreference = 'Stop'
$library = Split-Path -Parent $PSScriptRoot
if ($Scope -eq 'User') {
    if ($RepositoryPath) { throw 'RepositoryPath is only valid for Repository scope.' }
    $target = Join-Path $HOME '.copilot'
} else {
    if (-not $RepositoryPath -or -not (Test-Path -LiteralPath $RepositoryPath -PathType Container)) {
        throw 'Repository scope requires an existing project directory via -RepositoryPath.'
    }
    $target = Join-Path (Get-Item -LiteralPath $RepositoryPath).FullName '.github'
}

function Assert-NoLinks([string]$Path) {
    $fullPath = [System.IO.Path]::GetFullPath($Path)
    $ancestor = $fullPath
    while ($ancestor) {
        if (Test-Path -LiteralPath $ancestor) {
            if ((Get-Item -LiteralPath $ancestor -Force).Attributes -band [System.IO.FileAttributes]::ReparsePoint) {
                throw "Linked paths are not supported: $ancestor"
            }
            if ($ancestor -ne $fullPath -and -not (Test-Path -LiteralPath $ancestor -PathType Container)) {
                throw "Parent path is not a directory: $ancestor"
            }
        }
        $ancestor = [System.IO.Path]::GetDirectoryName($ancestor)
    }
    if (Test-Path -LiteralPath $Path -PathType Container) {
        foreach ($item in Get-ChildItem -LiteralPath $Path -Recurse -Force) {
            if ($item.Attributes -band [System.IO.FileAttributes]::ReparsePoint) {
                throw "Linked assets are not supported: $($item.FullName)"
            }
        }
    }
}

function Get-Signature([string]$Path) {
    $root = Get-Item -LiteralPath $Path -Force
    if (-not $root.PSIsContainer) { return 'F:' + (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant() }
    $entries = [string[]]@(foreach ($item in Get-ChildItem -LiteralPath $Path -Recurse -Force) {
        $relative = $item.FullName.Substring($root.FullName.Length).TrimStart('\').Replace('\', '/')
        if ($relative -match '[\r\n\t]') { throw "Unsupported asset filename: $($item.FullName)" }
        if ($item.PSIsContainer) { 'D:' + $relative } else {
            'F:' + $relative + ':' + (Get-FileHash -LiteralPath $item.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
        }
    })
    [System.Array]::Sort($entries, [System.StringComparer]::Ordinal)
    return ($entries -join "`n")
}

function Get-Fingerprint([string]$Path) {
    $bytes = [System.Text.Encoding]::UTF8.GetBytes((Get-Signature $Path))
    $hash = [System.Security.Cryptography.SHA256]::Create()
    try {
        return ([System.BitConverter]::ToString($hash.ComputeHash($bytes))).Replace('-', '').ToLowerInvariant()
    } finally { $hash.Dispose() }
}

$state = Join-Path $target '.knab-agents-state'
Assert-NoLinks $state
$agentSource = Join-Path $library '.github\agents'
$skillSource = Join-Path $library '.github\skills'
Assert-NoLinks $agentSource
Assert-NoLinks $skillSource
$agents = @(Get-ChildItem -LiteralPath $agentSource -Filter '*.agent.md' -File)
$skills = @(Get-ChildItem -LiteralPath $skillSource -Directory)
if (-not $agents.Count -or -not $skills.Count) { throw 'The source catalog must contain agents and skills.' }

$copies = @(
    foreach ($agent in $agents) {
        [pscustomobject]@{ Source = $agent.FullName; Destination = Join-Path (Join-Path $target 'agents') $agent.Name }
    }
    foreach ($skill in $skills) {
        if (-not (Test-Path -LiteralPath (Join-Path $skill.FullName 'SKILL.md') -PathType Leaf)) {
            throw "Missing SKILL.md: $($skill.FullName)"
        }
        [pscustomobject]@{ Source = $skill.FullName; Destination = Join-Path (Join-Path $target 'skills') $skill.Name }
    }
)

# Preflight every bundle before creating any destination files.
foreach ($copy in $copies) {
    Assert-NoLinks $copy.Destination
    $group = Split-Path -Leaf (Split-Path -Parent $copy.Destination)
    $marker = Join-Path (Join-Path $state $group) ((Split-Path -Leaf $copy.Destination) + '.sha256')
    Assert-NoLinks $marker
    $previous = $null
    if (Test-Path -LiteralPath $marker) {
        $previous = (Get-Content -LiteralPath $marker -Raw).Trim()
        if ($previous -cnotmatch '^[0-9a-f]{64}$') { throw "Invalid ownership record: $marker" }
    }
    $copy | Add-Member NoteProperty Marker $marker
    $copy | Add-Member NoteProperty Expected (Get-Fingerprint $copy.Source)
    $copy | Add-Member NoteProperty Current $null
    $copy | Add-Member NoteProperty Action 'Install'
    if (Test-Path -LiteralPath $copy.Destination) {
        $copy.Current = Get-Fingerprint $copy.Destination
        if ($copy.Expected -ceq $copy.Current) {
            $copy.Action = 'Unchanged'
        } elseif ($previous -and $previous -ceq $copy.Current) {
            $copy.Action = 'Update'
        } else {
            throw "Conflict: $($copy.Destination). Preserve existing files and resolve differences before retrying."
        }
    }
}
foreach ($copy in $copies) {
    if ($DryRun) {
        Write-Output "Would $($copy.Action.ToLowerInvariant()): $($copy.Destination)"
        continue
    }
    Assert-NoLinks $copy.Destination
    Assert-NoLinks $copy.Marker
    if ($copy.Current) {
        if (-not (Test-Path -LiteralPath $copy.Destination) -or
            (Get-Fingerprint $copy.Destination) -cne $copy.Current) {
            throw "Destination changed during installation: $($copy.Destination)"
        }
    } elseif (Test-Path -LiteralPath $copy.Destination) {
        throw "Destination appeared during installation: $($copy.Destination)"
    }
    if ($copy.Action -ne 'Unchanged') {
        $parent = Split-Path -Parent $copy.Destination
        New-Item -ItemType Directory -Force -Path $parent | Out-Null
        New-Item -ItemType Directory -Force -Path $state | Out-Null
        $stage = Join-Path $state ('stage-' + [guid]::NewGuid().ToString('N'))
        $backup = Join-Path $state ('backup-' + [guid]::NewGuid().ToString('N'))
        Copy-Item -LiteralPath $copy.Source -Destination $stage -Recurse
        if ((Get-Fingerprint $stage) -cne $copy.Expected) { throw "Staged copy verification failed: $stage" }
        if ($copy.Action -eq 'Update') { Move-Item -LiteralPath $copy.Destination -Destination $backup }
        try {
            Move-Item -LiteralPath $stage -Destination $copy.Destination
        } catch {
            if (Test-Path -LiteralPath $backup) {
                Move-Item -LiteralPath $backup -Destination $copy.Destination -ErrorAction Stop
            }
            throw
        }
        if ((Get-Fingerprint $copy.Destination) -cne $copy.Expected) {
            throw "Final copy verification failed: $($copy.Destination). Backup, if present: $backup"
        }
        if (Test-Path -LiteralPath $backup) { Remove-Item -LiteralPath $backup -Recurse -ErrorAction Stop }
    }
    $markerParent = Split-Path -Parent $copy.Marker
    New-Item -ItemType Directory -Force -Path $markerParent | Out-Null
    $temporaryMarker = Join-Path $markerParent ([guid]::NewGuid().ToString('N') + '.tmp')
    [System.IO.File]::WriteAllText($temporaryMarker, $copy.Expected, [System.Text.Encoding]::ASCII)
    Move-Item -LiteralPath $temporaryMarker -Destination $copy.Marker -Force
    Write-Output "$($copy.Action): $($copy.Destination)"
}
Write-Output "Catalog: $($agents.Count) agent(s), $($skills.Count) skill(s). Destination: $target. Dry run: $DryRun"
