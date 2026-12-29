[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [ValidateSet('User', 'Repository', 'Headless')]
    [string]$Scope,
    [string]$RepositoryPath,
    [string[]]$Exclude = @(),
    [switch]$DryRun
)

$ErrorActionPreference = 'Stop'
$library = Split-Path -Parent $PSScriptRoot
if ($Scope -eq 'User') {
    if ($RepositoryPath) { throw 'RepositoryPath is only valid for Repository scope.' }
    $target = Join-Path $HOME '.copilot'
} else {
    if (-not $RepositoryPath -or -not (Test-Path -LiteralPath $RepositoryPath -PathType Container)) {
        throw 'Repository and Headless scopes require an existing project directory via -RepositoryPath.'
    }
    $target = Join-Path (Get-Item -LiteralPath $RepositoryPath).FullName '.github'
}

# The catalog is .github plus the Java team's java folder (absent in a vendored library). Both install to the same places.
$roots = @(Join-Path $library '.github')
if (Test-Path -LiteralPath (Join-Path $library 'java') -PathType Container) { $roots += Join-Path $library 'java' }
if ([System.IO.Path]::GetFullPath($target) -eq [System.IO.Path]::GetFullPath($roots[0])) {
    throw "The library itself cannot be the target project: $library"
}

# Source path of a catalog unit such as skills/convert. A unit exists in one root only.
function Get-AssetSource([string]$Rel) {
    $found = @($roots | ForEach-Object { Join-Path $_ ($Rel -replace '/', '\') } | Where-Object { Test-Path -LiteralPath $_ })
    if ($found.Count -gt 1) { throw "Asset exists in both .github/ and java/: $Rel. Keep only one." }
    if (-not $found.Count) { throw "Missing source asset: $Rel" }
    return $found[0]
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

# Not Get-FileHash: Windows PowerShell 5.1 cannot load it when a process started by PowerShell 7 starts this script,
# because it then inherits the module path of PowerShell 7. The Windows runners of GitHub Actions do that.
function Get-FileSha256([string]$FullName) {
    $sha = [System.Security.Cryptography.SHA256]::Create()
    try {
        $stream = [System.IO.File]::OpenRead($FullName)
        try { return [System.BitConverter]::ToString($sha.ComputeHash($stream)).Replace('-', '').ToLowerInvariant() }
        finally { $stream.Dispose() }
    } finally { $sha.Dispose() }
}

function Get-Signature([string]$Path) {
    $root = Get-Item -LiteralPath $Path -Force
    if (-not $root.PSIsContainer) { return 'F:' + (Get-FileSha256 $root.FullName) }
    $entries = [string[]]@(foreach ($item in Get-ChildItem -LiteralPath $Path -Recurse -Force) {
        $relative = $item.FullName.Substring($root.FullName.Length).TrimStart('\').Replace('\', '/')
        if ($relative -match '[\r\n\t]') { throw "Unsupported asset filename: $($item.FullName)" }
        if ($item.PSIsContainer) { 'D:' + $relative } else {
            'F:' + $relative + ':' + (Get-FileSha256 $item.FullName)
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

# ---- headless mode ------------------------------------------------------------------
# Copies the shared catalog (agents, skills, instructions) into PROJECT/.github for a CI run,
# minus .github/headless-excluded.txt and -Exclude entries. Git-tracked project paths win and are
# skipped. Copied paths are git-excluded; stale copies from earlier runs are removed via the manifest.
if ($Scope -eq 'Headless') {
    $project = (Get-Item -LiteralPath $RepositoryPath).FullName
    $src = Join-Path $library '.github'
    $manifest = Join-Path $target '.knab-headless-manifest'
    $beginMark = '# knab-headless begin'
    $endMark = '# knab-headless end'
    $utf8 = New-Object System.Text.UTF8Encoding($false)
    function Invoke-Git { & git -C $project @args }
    $savedPreference = $ErrorActionPreference; $ErrorActionPreference = 'Continue'
    $null = Invoke-Git rev-parse --git-dir 2>$null
    $ErrorActionPreference = $savedPreference
    if ($LASTEXITCODE -ne 0) { throw "Not a git work tree: $project" }
    foreach ($root in $roots) {
        foreach ($d in 'agents', 'skills', 'instructions') {
            if (Test-Path -LiteralPath (Join-Path $root $d)) { Assert-NoLinks (Join-Path $root $d) }
        }
    }
    if ((Test-Path -LiteralPath $target) -and ((Get-Item -LiteralPath $target -Force).Attributes -band [System.IO.FileAttributes]::ReparsePoint)) {
        throw "Linked paths are not supported: $target"
    }

    $excludes = New-Object System.Collections.Generic.List[string]
    $listFile = Join-Path $src 'headless-excluded.txt'
    $entries = @()
    if (Test-Path -LiteralPath $listFile) { $entries += Get-Content -LiteralPath $listFile }
    $entries += $Exclude
    foreach ($entry in $entries) {
        $e = (($entry -split '#')[0]).Trim()
        if (-not $e) { continue }
        $e = $e.Replace('\', '/')
        if ($e.StartsWith('./')) { $e = $e.Substring(2) }
        if ($e.StartsWith('.github/')) { $e = $e.Substring(8) }
        $excludes.Add($e.TrimEnd('/'))
    }

    $units = New-Object System.Collections.Generic.List[string]
    foreach ($root in $roots) {
        $agentRoot = Join-Path $root 'agents'
        $skillRoot = Join-Path $root 'skills'
        $agentFiles = @(); $skillDirs = @()
        if (Test-Path -LiteralPath $agentRoot) { $agentFiles = @(Get-ChildItem -LiteralPath $agentRoot -Filter '*.agent.md' -File | Sort-Object { $_.Name } -CaseSensitive) }
        if (Test-Path -LiteralPath $skillRoot) { $skillDirs = @(Get-ChildItem -LiteralPath $skillRoot -Directory | Sort-Object { $_.Name } -CaseSensitive) }
        if ($root -eq $src -and -not $agentFiles.Count) { throw 'The source catalog must contain native agents.' }
        if ($root -eq $src -and -not $skillDirs.Count) { throw 'The source catalog must contain skills.' }
        foreach ($a in $agentFiles) { $units.Add("agents/$($a.Name)") }
        foreach ($sk in $skillDirs) {
            if (-not (Test-Path -LiteralPath (Join-Path $sk.FullName 'SKILL.md') -PathType Leaf)) { throw "Missing SKILL.md: $($sk.FullName)" }
            $units.Add("skills/$($sk.Name)")
        }
        $instrRoot = Join-Path $root 'instructions'
        if (Test-Path -LiteralPath $instrRoot) {
            $instrFiles = [string[]]@(Get-ChildItem -LiteralPath $instrRoot -Recurse -File | ForEach-Object {
                'instructions/' + $_.FullName.Substring($instrRoot.Length).TrimStart('\').Replace('\', '/')
            })
            [System.Array]::Sort($instrFiles, [System.StringComparer]::Ordinal)
            foreach ($f in $instrFiles) { $units.Add($f) }
        }
    }
    foreach ($rel in $units) { $null = Get-AssetSource $rel }

    $prev = @()
    if (Test-Path -LiteralPath $manifest) {
        $prev = @(Get-Content -LiteralPath $manifest | Where-Object { $_ -and -not $_.StartsWith('#') })
    }
    $excludePath = (Invoke-Git rev-parse --git-path info/exclude | Select-Object -First 1)
    if (-not [System.IO.Path]::IsPathRooted($excludePath)) { $excludePath = Join-Path $project $excludePath }
    $excludeLines = @()
    if (Test-Path -LiteralPath $excludePath) { $excludeLines = @(Get-Content -LiteralPath $excludePath) }

    function Test-Owned([string]$Rel) {
        if ($prev -ccontains $Rel) { return $true }
        $p = ".github/$Rel"
        while ($p -and $p -ne '.github') {
            if ($excludeLines -ccontains "/$p") { return $true }
            $p = [System.IO.Path]::GetDirectoryName($p)
            if ($p) { $p = $p.Replace('\', '/') }
        }
        return $false
    }
    function Test-Tracked([string]$Rel) { return [bool](Invoke-Git ls-files -- ".github/$Rel") }

    $used = @{}
    $keep = @(); $skipped = @(); $excluded = @(); $removed = @(); $copied = @()
    foreach ($rel in $units) {
        $names = @()
        if ($rel -like 'agents/*') { $leaf = $rel.Substring(7); $names = @($leaf.Substring(0, $leaf.Length - 9), $leaf) }
        elseif ($rel -like 'skills/*') { $names = @($rel.Substring(7)) }
        $hit = $false
        for ($i = 0; $i -lt $excludes.Count -and -not $hit; $i++) {
            $e = $excludes[$i]
            if ($rel -ceq $e -or $names -ccontains $e -or $rel.StartsWith("$e/", [System.StringComparison]::Ordinal)) {
                $hit = $true; $used[$i] = $true
            }
        }
        if ($hit) { $excluded += $rel; continue }
        $dest = Join-Path $target $rel
        if (Test-Tracked $rel) {
            $skipped += $rel
            Write-Output "::warning::install-local-assets: project-owned (tracked) .github/$rel wins; shared copy skipped"
            continue
        }
        if ((Test-Path -LiteralPath $dest) -and -not (Test-Owned $rel)) {
            $skipped += $rel
            Write-Output "::warning::install-local-assets: untracked project file .github/$rel exists; shared copy skipped"
            continue
        }
        $keep += $rel
    }
    for ($i = 0; $i -lt $excludes.Count; $i++) {
        if (-not $used.ContainsKey($i)) { Write-Output "::warning::install-local-assets: exclusion matches nothing: $($excludes[$i])" }
    }
    foreach ($rel in $prev) {
        if ($keep -ccontains $rel) { continue }
        if (-not (Test-Path -LiteralPath (Join-Path $target $rel))) { continue }
        if (Test-Tracked $rel) { continue }
        $removed += $rel
    }
    foreach ($rel in $removed) {
        $path = Join-Path $target $rel
        if ($DryRun) { Write-Output "Would Remove stale: $path"; continue }
        Assert-NoLinks $path
        Remove-Item -LiteralPath $path -Recurse -Force
        $dir = Split-Path -Parent $path
        while ($dir.Length -gt $target.Length -and (Test-Path -LiteralPath $dir) -and -not (Get-ChildItem -LiteralPath $dir -Force)) {
            Remove-Item -LiteralPath $dir -Force
            $dir = Split-Path -Parent $dir
        }
        Write-Output "Removed stale: $path"
    }
    foreach ($rel in $keep) {
        $dest = Join-Path $target $rel
        if ($DryRun) { Write-Output "Would Copy: $dest"; $copied += $rel; continue }
        Assert-NoLinks $dest
        if (Test-Path -LiteralPath $dest) { Remove-Item -LiteralPath $dest -Recurse -Force }
        New-Item -ItemType Directory -Force -Path (Split-Path -Parent $dest) | Out-Null
        $from = Get-AssetSource $rel
        Copy-Item -LiteralPath $from -Destination $dest -Recurse
        if ((Get-Fingerprint $dest) -cne (Get-Fingerprint $from)) { throw "Copy verification failed: $dest" }
        $copied += $rel
        Write-Output "Copied: $dest"
    }
    $agentCount = @($copied | Where-Object { $_ -like 'agents/*' }).Count
    $skillCount = @($copied | Where-Object { $_ -like 'skills/*' }).Count
    $fileCount = $copied.Count - $agentCount - $skillCount

    if (-not $DryRun) {
        $revision = $null
        $savedPreference = $ErrorActionPreference; $ErrorActionPreference = 'Continue'
        try { $revision = (& git -C $library -c safe.directory='*' rev-parse HEAD 2>$null | Select-Object -First 1) } catch { $revision = $null }
        $ErrorActionPreference = $savedPreference
        if ($LASTEXITCODE -ne 0) { $revision = $null }
        if (-not $revision) { $revision = 'unknown' }
        $legacy = Join-Path $target '.knab-materialized'
        if ((Test-Path -LiteralPath $legacy) -and -not (Invoke-Git ls-files -- .github/.knab-materialized)) { Remove-Item -LiteralPath $legacy -Force }
        New-Item -ItemType Directory -Force -Path $target | Out-Null
        $lines = @('# knab-ai-sdlc-agents headless materialization (managed; do not edit)', "# library=$library", "# revision=$revision") + $copied
        [System.IO.File]::WriteAllText($manifest, (($lines -join "`n") + "`n"), $utf8)
        New-Item -ItemType Directory -Force -Path (Split-Path -Parent $excludePath) | Out-Null
        $kept = New-Object System.Collections.Generic.List[string]
        $skip = $false
        foreach ($l in $excludeLines) {
            if ($l -ceq $beginMark) { $skip = $true; continue }
            if ($l -ceq $endMark) { $skip = $false; continue }
            if (-not $skip) { $kept.Add($l) }
        }
        $kept.Add($beginMark); $kept.Add('/.github/.knab-headless-manifest')
        foreach ($rel in $copied) { $kept.Add("/.github/$rel") }
        $kept.Add($endMark)
        [System.IO.File]::WriteAllText($excludePath, (($kept -join "`n") + "`n"), $utf8)
        if ($copied.Count) {
            $paths = @('.github/.knab-headless-manifest') + @($copied | ForEach-Object { ".github/$_" })
            $dirty = Invoke-Git status --porcelain --untracked-files=all -- @paths
            if ($dirty) { throw "Copied assets show up in git status:`n$dirty" }
        }
        Write-Output "Revision: $revision"
    }
    Write-Output "Headless: $agentCount agent(s), $skillCount skill(s), $fileCount instruction file(s) copied; $($skipped.Count) skipped (project-owned), $($excluded.Count) excluded, $($removed.Count) stale removed. Destination: $target. Dry run: $(if ($DryRun) { 'true' } else { 'false' })"
    exit 0
}

$state = Join-Path $target '.knab-agents-state'
Assert-NoLinks $state
$agents = @(); $skills = @()
foreach ($root in $roots) {
    $agentSource = Join-Path $root 'agents'
    $skillSource = Join-Path $root 'skills'
    Assert-NoLinks $agentSource
    Assert-NoLinks $skillSource
    if (Test-Path -LiteralPath $agentSource) { $agents += @(Get-ChildItem -LiteralPath $agentSource -Filter '*.agent.md' -File) }
    if (Test-Path -LiteralPath $skillSource) { $skills += @(Get-ChildItem -LiteralPath $skillSource -Directory) }
    if (-not $agents.Count -or -not $skills.Count) { throw 'The source catalog must contain agents and skills.' }
}
foreach ($agent in $agents) { $null = Get-AssetSource "agents/$($agent.Name)" }
foreach ($skill in $skills) { $null = Get-AssetSource "skills/$($skill.Name)" }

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
