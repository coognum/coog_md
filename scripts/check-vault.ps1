param(
    [string]$VaultRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
)

$ErrorActionPreference = "Stop"
$failures = [System.Collections.Generic.List[string]]::new()
$utf8 = [System.Text.UTF8Encoding]::new($false, $true)
$ignoredParts = @(".git", ".obsidian\plugins", ".obsidian\themes", ".secrets")
$vaultPrefix = [System.IO.Path]::GetFullPath($VaultRoot).TrimEnd('\') + '\'

function Get-VaultRelativePath([string]$Path) {
    $fullPath = [System.IO.Path]::GetFullPath($Path)
    if (-not $fullPath.StartsWith($vaultPrefix, [System.StringComparison]::OrdinalIgnoreCase)) {
        throw "Path is outside the vault: $Path"
    }
    return $fullPath.Substring($vaultPrefix.Length)
}

$markdownFiles = Get-ChildItem -LiteralPath $VaultRoot -Recurse -File -Filter "*.md" | Where-Object {
    $relative = Get-VaultRelativePath $_.FullName
    -not ($ignoredParts | Where-Object { $relative.StartsWith($_, [System.StringComparison]::OrdinalIgnoreCase) })
}

foreach ($file in $markdownFiles) {
    $relative = Get-VaultRelativePath $file.FullName
    try {
        $content = $utf8.GetString([System.IO.File]::ReadAllBytes($file.FullName))
    } catch {
        $failures.Add("UTF-8 decode failed: $relative")
        continue
    }

    $matches = [regex]::Matches($content, '(?m)!?\[[^\]]*\]\(<([^>]+)>\)|!?\[[^\]]*\]\(([^)\s]+)(?:\s+"[^"]*")?\)')
    foreach ($match in $matches) {
        $target = if ($match.Groups[1].Success) { $match.Groups[1].Value } else { $match.Groups[2].Value }
        $target = [System.Uri]::UnescapeDataString(($target -split '#', 2)[0])
        if ([string]::IsNullOrWhiteSpace($target) -or $target -match '^(https?|mailto|obsidian):') { continue }
        if ([System.IO.Path]::IsPathRooted($target)) {
            $failures.Add("Absolute local link: $relative -> $target")
            continue
        }
        $resolved = Join-Path $file.DirectoryName $target
        if (-not (Test-Path -LiteralPath $resolved)) {
            $failures.Add("Missing link target: $relative -> $target")
        }
    }
}

$trackedRiskNames = Get-ChildItem -LiteralPath $VaultRoot -Recurse -File | Where-Object {
    $_.Name -match '(^\.env($|\.)|\.pem$|\.key$|token|password|credential)' -and
    $_.FullName -notmatch '[\\/]\.git[\\/]'
}
foreach ($item in $trackedRiskNames) {
    $relative = Get-VaultRelativePath $item.FullName
    $failures.Add("Potentially sensitive filename; review manually: $relative")
}

if ($failures.Count -gt 0) {
    Write-Host "Vault check failed:" -ForegroundColor Red
    $failures | Sort-Object -Unique | ForEach-Object { Write-Host "- $_" }
    exit 1
}

Write-Host "Vault check passed: $($markdownFiles.Count) Markdown files; UTF-8 and local links are valid." -ForegroundColor Green
