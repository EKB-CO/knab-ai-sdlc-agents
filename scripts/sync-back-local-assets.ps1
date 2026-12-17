<#
.SYNOPSIS
  Finds installed agents/skills that were edited in place and copies them back into the library checkout.

.DESCRIPTION
  install-local-assets records a fingerprint per bundle in <target>\.knab-agents-state. A bundle whose
  installed fingerprint differs from that record was edited after install. This script lists those
  bundles and, with -Apply, copies them into this checkout so the normal branch + PR flow applies.

  Default is a no-write preview. -Apply refuses to run on main/master.
  A bundle is a conflict (skipped unless -Force) when the checkout copy also changed since install.
  Installed bundles without a record (not installed by the script) are listed as unmanaged and never copied.
  After -Apply, rerun install-local-assets: the edited bundles then match the checkout and the records refresh.

.EXAMPLE
  .\sync-back-local-assets.ps1 -Scope User
  .\sync-back-local-assets.ps1 -Scope User -Apply
  .\sync-back-local-assets.ps1 -Scope Repository -RepositoryPath C:\work\my-app -Apply
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [ValidateSet('User', 'Repository')]
    [string]$Scope,
    [string]$RepositoryPath,
    [switch]$Apply,
    # Branch from origin/<Base> in a temporary worktree, commit, push and open a DRAFT PR (needs git + gh auth).
    [switch]$Publish,
    [string]$Base = 'main',
    [string]$Branch,
    [string]$Title,
    [switch]$Force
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
$state = Join-Path $target '.knab-agents-state'
if (-not (Test-Path -LiteralPath $state -PathType Container)) {
    throw "No install records at $state. Nothing was installed here by install-local-assets."
}

# Same fingerprint algorithm as install-local-assets.ps1 (keep in sync).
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
    try { return ([System.BitConverter]::ToString($hash.ComputeHash($bytes))).Replace('-', '').ToLowerInvariant() }
    finally { $hash.Dispose() }
}
function Assert-NoLinks([string]$Path) {
    if (-not (Test-Path -LiteralPath $Path)) { return }
    $items = @(Get-Item -LiteralPath $Path -Force)
    if (Test-Path -LiteralPath $Path -PathType Container) { $items += @(Get-ChildItem -LiteralPath $Path -Recurse -Force) }
    foreach ($i in $items) {
        if ($i.Attributes -band [System.IO.FileAttributes]::ReparsePoint) { throw "Linked paths are not supported: $($i.FullName)" }
    }
}

$modified = @(); $conflicts = @(); $unmanaged = @(); $unchanged = 0; $removedLocally = @()
foreach ($group in 'agents', 'skills') {
    $installedRoot = Join-Path $target $group
    $libraryRoot = Join-Path $library ".github\$group"
    if (-not (Test-Path -LiteralPath $installedRoot)) { continue }
    $items = if ($group -eq 'agents') {
        @(Get-ChildItem -LiteralPath $installedRoot -Filter '*.agent.md' -File)
    } else {
        @(Get-ChildItem -LiteralPath $installedRoot -Directory)
    }
    foreach ($item in $items) {
        $marker = Join-Path (Join-Path $state $group) ($item.Name + '.sha256')
        $name = "$group/$($item.Name)"
        if (-not (Test-Path -LiteralPath $marker)) { $unmanaged += $name; continue }
        $recorded = (Get-Content -LiteralPath $marker -Raw).Trim()
        if ($recorded -cnotmatch '^[0-9a-f]{64}$') { throw "Invalid ownership record: $marker" }
        Assert-NoLinks $item.FullName
        if ((Get-Fingerprint $item.FullName) -ceq $recorded) { $unchanged++; continue }

        $libraryPath = Join-Path $libraryRoot $item.Name
        $entry = [pscustomobject]@{ Name = $name; From = $item.FullName; To = $libraryPath }
        if ((Test-Path -LiteralPath $libraryPath) -and (Get-Fingerprint $libraryPath) -cne $recorded) {
            $conflicts += $entry   # checkout moved on since install as well
        } else {
            $modified += $entry
        }
    }
}

Write-Output "Install: $target"
Write-Output "Library: $library"
Write-Output "Unchanged: $unchanged bundle(s)"
foreach ($m in $modified) { Write-Output "Modified locally: $($m.Name)" }
foreach ($c in $conflicts) { Write-Output "CONFLICT (also changed in checkout): $($c.Name)" }
foreach ($u in $unmanaged) { Write-Output "Unmanaged (no install record, never copied): $u" }
if (-not $modified.Count -and -not $conflicts.Count) { Write-Output 'Nothing to sync back.'; exit 0 }

$toCopy = @($modified)
if ($Force) { $toCopy += $conflicts }
elseif ($conflicts.Count) { Write-Output 'Conflicts are skipped. Merge them by hand, or pass -Force to overwrite the checkout copy.' }

if (-not $Apply -and -not $Publish) {
    Write-Output 'Preview only. Rerun with -Apply to copy into the checkout, or -Publish to branch, push and open a PR.'
    exit 0
}

if ($Publish) {
    if (-not $toCopy.Count) { Write-Output 'Only conflicts found; nothing to publish.'; exit 0 }
    foreach ($tool in 'git', 'gh') {
        if (-not (Get-Command $tool -ErrorAction SilentlyContinue)) { throw "$tool is required for -Publish." }
    }
    & git -C $library fetch origin $Base --quiet
    if ($LASTEXITCODE -ne 0) { throw "git fetch origin $Base failed." }
    if (-not $Branch) { $Branch = "sync/$($env:USERNAME.ToLowerInvariant())-$(Get-Date -Format 'yyyyMMdd-HHmmss')" }
    $worktree = Join-Path ([System.IO.Path]::GetTempPath()) ("knab-sync-" + [guid]::NewGuid().ToString('N'))
    & git -C $library worktree add -b $Branch $worktree "origin/$Base" --quiet
    if ($LASTEXITCODE -ne 0) { throw "Could not create worktree for branch $Branch." }
    try {
        $published = @()
        foreach ($c in $toCopy) {
            $rel = $c.To.Substring($library.Length).TrimStart('\')
            $dest = Join-Path $worktree $rel
            $recorded = (Get-Content -LiteralPath (Join-Path (Join-Path $state ($c.Name -split '/')[0]) (($c.Name -split '/')[1] + '.sha256')) -Raw).Trim()
            if ((Test-Path -LiteralPath $dest) -and (Get-Fingerprint $dest) -cne $recorded -and -not $Force) {
                Write-Output "Skipped (origin/$Base changed it since install): $($c.Name)"
                continue
            }
            if (Test-Path -LiteralPath $dest) { Remove-Item -LiteralPath $dest -Recurse -Force }
            New-Item -ItemType Directory -Force -Path (Split-Path -Parent $dest) | Out-Null
            Copy-Item -LiteralPath $c.From -Destination $dest -Recurse
            $published += $c.Name
            & git -C $worktree add -A -- $rel
        }
        if (-not $published.Count) { Write-Output 'Nothing to publish.'; return }
        if (-not $Title) { $Title = "Sync local improvements: $($published -join ', ')" }
        $msg = "$Title`n`nBundles synced back from $target by sync-back-local-assets.ps1:`n" + (($published | ForEach-Object { "- $_" }) -join "`n")
        & git -C $worktree commit -m $msg --quiet
        if ($LASTEXITCODE -ne 0) { throw 'git commit failed (no diff against base?).' }
        & git -C $worktree push -u origin $Branch --quiet
        if ($LASTEXITCODE -ne 0) { throw 'git push failed.' }
        $template = Join-Path $worktree '.github\PULL_REQUEST_TEMPLATE.md'
        $body = if (Test-Path -LiteralPath $template) { Get-Content -LiteralPath $template -Raw } else { '' }
        $body = "Auto-raised from local edits. Fill in the sections below before requesting review.`n`nSynced: " + ($published -join ', ') + "`n`n$body"
        Push-Location $worktree
        try { & gh pr create --base $Base --head $Branch --title $Title --body $body --draft } finally { Pop-Location }
        if ($LASTEXITCODE -ne 0) { throw "gh pr create failed. Branch $Branch is already pushed." }
        Write-Output 'Draft PR created. Rerun install-local-assets after it merges (or after you pull the branch).'
    } finally {
        & git -C $library worktree remove --force $worktree
    }
    return
}

$branch = (& git -C $library rev-parse --abbrev-ref HEAD).Trim()
if ($branch -in 'main', 'master', 'HEAD') {
    throw "Checkout is on '$branch'. Create a branch first, e.g.: git -C `"$library`" switch -c feature/<role>-<topic>"
}
foreach ($c in $toCopy) {
    Assert-NoLinks $c.To
    if (Test-Path -LiteralPath $c.To) { Remove-Item -LiteralPath $c.To -Recurse -Force }
    Copy-Item -LiteralPath $c.From -Destination $c.To -Recurse
    if ((Get-Fingerprint $c.To) -cne (Get-Fingerprint $c.From)) { throw "Copy verification failed: $($c.To)" }
    Write-Output "Copied back: $($c.Name)"
}
Write-Output "Done on branch '$branch'. Review with git diff, commit, rerun install-local-assets, then open a PR."
