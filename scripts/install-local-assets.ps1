[CmdletBinding()]
param(
    [ValidateSet('User', 'Repository', 'Headless')]
    [string]$Scope,
    [string]$RepositoryPath,
    [string[]]$Exclude = @(),
    [Alias('Profile')]
    [string[]]$RoleProfile = @(),
    [switch]$ListProfiles,
    [switch]$DryRun
)

$ErrorActionPreference = 'Stop'
$library = Split-Path -Parent $PSScriptRoot
$profilesDir = Join-Path (Join-Path $library '.github') 'profiles'

function Get-ProfileNames {
    if (-not (Test-Path -LiteralPath $profilesDir -PathType Container)) { return @() }
    return @(Get-ChildItem -LiteralPath $profilesDir -Filter '*.profile' -File | ForEach-Object { $_.BaseName } | Sort-Object { $_ } -CaseSensitive)
}

# Reads .github/profiles/NAME.profile: description plus agent, skill and instruction entries.
function Read-RoleProfile([string]$Name) {
    if ($Name -cnotmatch '^[a-z0-9][a-z0-9-]*$') { throw "Invalid profile name: $Name" }
    $file = Join-Path $profilesDir "$Name.profile"
    if (-not (Test-Path -LiteralPath $file -PathType Leaf)) {
        throw "Unknown profile: $Name. Available: $((Get-ProfileNames) -join ', '), all"
    }
    $result = @{ Description = ''; Agent = @(); Skill = @(); Instruction = @() }
    foreach ($raw in Get-Content -LiteralPath $file) {
        $line = (($raw -split '#')[0]).Trim()
        if (-not $line) { continue }
        $at = $line.IndexOf(':')
        if ($at -lt 1) { throw "Invalid line in ${file}: $line" }
        $key = $line.Substring(0, $at).Trim()
        $value = $line.Substring($at + 1).Trim()
        if (-not $value) { throw "Invalid line in ${file}: $line" }
        switch -CaseSensitive ($key) {
            'description' { $result.Description = $value }
            'agent' { $result.Agent += $value }
            'skill' { $result.Skill += $value }
            'instruction' { $result.Instruction += $value }
            default { throw "Invalid line in ${file}: $line" }
        }
    }
    return $result
}

function Show-Profiles {
    $names = Get-ProfileNames
    if (-not $names.Count) { throw "No role profiles in this library: $profilesDir" }
    foreach ($name in $names) {
        $p = Read-RoleProfile $name
        '{0,-18} {1} ({2} agent(s), {3} skill(s), {4} instruction {5})' -f $name, $p.Description, $p.Agent.Count, $p.Skill.Count, $p.Instruction.Count, $(if ($p.Instruction.Count -eq 1) { 'entry' } else { 'entries' })
    }
    '{0,-18} {1}' -f 'all', 'The whole catalog (default when no -Profile is given on a fresh target)'
    "'core' is always installed together with the chosen profile(s). Combine roles with -Profile a,b."
}

if ($ListProfiles) { Show-Profiles; exit 0 }
if (-not $Scope) { throw 'Specify -Scope User, Repository or Headless, or use -ListProfiles.' }
if ($Scope -eq 'Headless' -and $RoleProfile.Count) { throw '-Profile is not supported in Headless scope.' }

if ($Scope -eq 'User') {
    if ($RepositoryPath) { throw 'RepositoryPath is only valid for Repository scope.' }
    $target = Join-Path $HOME '.copilot'
} else {
    if (-not $RepositoryPath -or -not (Test-Path -LiteralPath $RepositoryPath -PathType Container)) {
        throw 'Repository and Headless scopes require an existing project directory via -RepositoryPath.'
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
        $relative = $item.FullName.Substring($root.FullName.Length).TrimStart('\', '/').Replace('\', '/')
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
    foreach ($d in 'agents', 'skills', 'instructions') {
        if (Test-Path -LiteralPath (Join-Path $src $d)) { Assert-NoLinks (Join-Path $src $d) }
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
    $agentFiles = @(Get-ChildItem -LiteralPath (Join-Path $src 'agents') -Filter '*.agent.md' -File | Sort-Object { $_.Name } -CaseSensitive)
    if (-not $agentFiles.Count) { throw 'The source catalog must contain native agents.' }
    foreach ($a in $agentFiles) { $units.Add("agents/$($a.Name)") }
    $skillDirs = @(Get-ChildItem -LiteralPath (Join-Path $src 'skills') -Directory | Sort-Object { $_.Name } -CaseSensitive)
    if (-not $skillDirs.Count) { throw 'The source catalog must contain skills.' }
    foreach ($sk in $skillDirs) {
        if (-not (Test-Path -LiteralPath (Join-Path $sk.FullName 'SKILL.md') -PathType Leaf)) { throw "Missing SKILL.md: $($sk.FullName)" }
        $units.Add("skills/$($sk.Name)")
    }
    $instrRoot = Join-Path $src 'instructions'
    if (Test-Path -LiteralPath $instrRoot) {
        $instrFiles = @(Get-ChildItem -LiteralPath $instrRoot -Recurse -File | ForEach-Object {
            'instructions/' + $_.FullName.Substring($instrRoot.Length).TrimStart('\', '/').Replace('\', '/')
        })
        [System.Array]::Sort($instrFiles, [System.StringComparer]::Ordinal)
        foreach ($f in $instrFiles) { $units.Add($f) }
    }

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
        $from = Join-Path $src $rel.Replace('/', [string][System.IO.Path]::DirectorySeparatorChar)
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
$record = Join-Path $state 'profile'
$agentSource = Join-Path (Join-Path $library '.github') 'agents'
$skillSource = Join-Path (Join-Path $library '.github') 'skills'
$instrRoot = Join-Path (Join-Path $library '.github') 'instructions'
Assert-NoLinks $state
Assert-NoLinks $agentSource
Assert-NoLinks $skillSource
if (Test-Path -LiteralPath $instrRoot) { Assert-NoLinks $instrRoot }

# Profile selection: names given with -Profile (comma lists allowed); 'all' = whole catalog.
$selected = @($RoleProfile | ForEach-Object { $_ -split ',' } | ForEach-Object { $_.Trim() } | Where-Object { $_ })
$mode = 'full'
if ($selected.Count) {
    $mode = 'profile'
    if ($selected -ccontains 'all') {
        if ($selected.Count -ne 1) { throw "'-Profile all' cannot be combined with other profiles." }
        $mode = 'full'
    }
} elseif (Test-Path -LiteralPath $record) {
    throw "This target was installed with role profile(s): $((Get-Content -LiteralPath $record) -join ' ')`nRerun with -Profile NAME to update or change the selection, or -Profile all to install the whole catalog."
}

$copies = New-Object System.Collections.Generic.List[object]
function Add-Unit($Source, $Destination, $Marker) {
    $copies.Add([pscustomobject]@{ Source = $Source; Destination = $Destination; Marker = $Marker })
}
$agentCount = 0; $skillCount = 0; $instrCount = 0; $instrSkipped = 0

if ($mode -eq 'full') {
    $agentFiles = @(Get-ChildItem -LiteralPath $agentSource -Filter '*.agent.md' -File)
    $skillDirs = @(Get-ChildItem -LiteralPath $skillSource -Directory)
    if (-not $agentFiles.Count -or -not $skillDirs.Count) { throw 'The source catalog must contain agents and skills.' }
    foreach ($agent in $agentFiles) {
        Add-Unit $agent.FullName (Join-Path (Join-Path $target 'agents') $agent.Name) (Join-Path (Join-Path $state 'agents') ($agent.Name + '.sha256'))
        $agentCount++
    }
    foreach ($skill in $skillDirs) {
        if (-not (Test-Path -LiteralPath (Join-Path $skill.FullName 'SKILL.md') -PathType Leaf)) {
            throw "Missing SKILL.md: $($skill.FullName)"
        }
        Add-Unit $skill.FullName (Join-Path (Join-Path $target 'skills') $skill.Name) (Join-Path (Join-Path $state 'skills') ($skill.Name + '.sha256'))
        $skillCount++
    }
} else {
    $profileList = @('core') + @($selected | Where-Object { $_ -cne 'core' })
    $seen = @{}
    foreach ($part in $profileList) {
        $p = Read-RoleProfile $part
        foreach ($name in $p.Agent) {
            if ($seen.ContainsKey("agents/$name")) { continue }
            $source = Join-Path $agentSource "$name.agent.md"
            if (-not (Test-Path -LiteralPath $source -PathType Leaf)) { throw "Profile '$part' names an agent that is not in the catalog: $name" }
            $seen["agents/$name"] = $true
            Add-Unit $source (Join-Path (Join-Path $target 'agents') "$name.agent.md") (Join-Path (Join-Path $state 'agents') "$name.agent.md.sha256")
            $agentCount++
        }
        foreach ($name in $p.Skill) {
            if ($seen.ContainsKey("skills/$name")) { continue }
            $source = Join-Path $skillSource $name
            if (-not (Test-Path -LiteralPath (Join-Path $source 'SKILL.md') -PathType Leaf)) { throw "Missing SKILL.md: $source (profile '$part')" }
            $seen["skills/$name"] = $true
            Add-Unit $source (Join-Path (Join-Path $target 'skills') $name) (Join-Path (Join-Path $state 'skills') "$name.sha256")
            $skillCount++
        }
        foreach ($name in $p.Instruction) {
            $files = @()
            if ($name.EndsWith('/')) {
                $dir = Join-Path $instrRoot $name.TrimEnd('/').Replace('/', [string][System.IO.Path]::DirectorySeparatorChar)
                if (-not (Test-Path -LiteralPath $dir -PathType Container)) { throw "Profile '$part' names an instruction folder that is not in the catalog: $name" }
                $files = [string[]]@(Get-ChildItem -LiteralPath $dir -Recurse -File | ForEach-Object {
                    $_.FullName.Substring($instrRoot.Length).TrimStart('\', '/').Replace('\', '/')
                })
                [System.Array]::Sort($files, [System.StringComparer]::Ordinal)
            } else {
                if (-not (Test-Path -LiteralPath (Join-Path $instrRoot $name.Replace('/', [string][System.IO.Path]::DirectorySeparatorChar)) -PathType Leaf)) {
                    throw "Profile '$part' names an instruction file that is not in the catalog: $name"
                }
                $files = @($name)
            }
            foreach ($rel in $files) {
                if ($seen.ContainsKey("instructions/$rel")) { continue }
                $seen["instructions/$rel"] = $true
                if ($Scope -eq 'User') { $instrSkipped++; continue }
                $relWin = $rel.Replace('/', [string][System.IO.Path]::DirectorySeparatorChar)
                Add-Unit (Join-Path $instrRoot $relWin) (Join-Path (Join-Path $target 'instructions') $relWin) (Join-Path (Join-Path $state 'instructions') ($relWin + '.sha256'))
                $instrCount++
            }
        }
    }
}

# Preflight every bundle before creating any destination files.
foreach ($copy in $copies) {
    Assert-NoLinks $copy.Destination
    $marker = $copy.Marker
    Assert-NoLinks $marker
    $previous = $null
    if (Test-Path -LiteralPath $marker) {
        $previous = (Get-Content -LiteralPath $marker -Raw).Trim()
        if ($previous -cnotmatch '^[0-9a-f]{64}$') { throw "Invalid ownership record: $marker" }
    }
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

# Profile mode installs exactly the selection: remove bundles this tool installed earlier that are no
# longer selected, but only when they are unmodified. Edited copies are kept and reported.
$prune = New-Object System.Collections.Generic.List[object]
if ($mode -eq 'profile') {
    $selectedDestinations = @{}
    foreach ($copy in $copies) { $selectedDestinations[$copy.Destination] = $true }
    foreach ($group in 'agents', 'skills', 'instructions') {
        $groupRoot = Join-Path $state $group
        if (-not (Test-Path -LiteralPath $groupRoot -PathType Container)) { continue }
        $recordFiles = @(Get-ChildItem -LiteralPath $groupRoot -Recurse -File -Filter '*.sha256' | Sort-Object { $_.FullName } -CaseSensitive)
        foreach ($recordFile in $recordFiles) {
            $rel = $recordFile.FullName.Substring($groupRoot.Length).TrimStart('\', '/')
            $rel = $rel.Substring(0, $rel.Length - '.sha256'.Length)
            $dest = Join-Path (Join-Path $target $group) $rel
            if ($selectedDestinations.ContainsKey($dest)) { continue }
            $recorded = (Get-Content -LiteralPath $recordFile.FullName -Raw).Trim()
            if ($recorded -cnotmatch '^[0-9a-f]{64}$') { throw "Invalid ownership record: $($recordFile.FullName)" }
            Assert-NoLinks $recordFile.FullName
            if (-not (Test-Path -LiteralPath $dest)) {
                $act = 'Forget'
            } else {
                Assert-NoLinks $dest
                $act = if ((Get-Fingerprint $dest) -ceq $recorded) { 'Remove' } else { 'Keep' }
            }
            $prune.Add([pscustomobject]@{ Destination = $dest; Marker = $recordFile.FullName; Action = $act })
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

$removed = 0
foreach ($item in $prune) {
    if ($item.Action -eq 'Keep') {
        Write-Output "Kept (edited locally, not in the selected profile): $($item.Destination)"
        continue
    }
    if ($item.Action -eq 'Remove') {
        $removed++
        if ($DryRun) { Write-Output "Would remove (not in the selected profile): $($item.Destination)"; continue }
        Assert-NoLinks $item.Destination
        Remove-Item -LiteralPath $item.Destination -Recurse -Force
        Write-Output "Removed (not in the selected profile): $($item.Destination)"
        $dir = Split-Path -Parent $item.Destination
        while ($dir.Length -gt $target.Length -and (Test-Path -LiteralPath $dir) -and -not (Get-ChildItem -LiteralPath $dir -Force)) {
            Remove-Item -LiteralPath $dir -Force
            $dir = Split-Path -Parent $dir
        }
    } elseif ($DryRun) {
        continue
    }
    Remove-Item -LiteralPath $item.Marker -Force
}

if (-not $DryRun) {
    if ($mode -eq 'profile') {
        New-Item -ItemType Directory -Force -Path $state | Out-Null
        $temporaryRecord = Join-Path $state ([guid]::NewGuid().ToString('N') + '.tmp')
        [System.IO.File]::WriteAllText($temporaryRecord, ((@($selected | Sort-Object -Unique) -join "`n") + "`n"), [System.Text.Encoding]::ASCII)
        Move-Item -LiteralPath $temporaryRecord -Destination $record -Force
    } elseif (Test-Path -LiteralPath $record) {
        Remove-Item -LiteralPath $record -Force
    }
}

if ($mode -eq 'profile') {
    Write-Output "Profile: $($selected -join ',') (+core). $agentCount agent(s), $skillCount skill(s), $instrCount instruction file(s), $removed removed. Destination: $target. Dry run: $DryRun"
    if ($instrSkipped) {
        Write-Output "Note: $instrSkipped instruction file(s) of the profile were not installed at user scope. Path-scoped instructions apply inside a repository; use the repository scope to install them."
    }
} else {
    Write-Output "Catalog: $agentCount agent(s), $skillCount skill(s). Destination: $target. Dry run: $DryRun"
}
