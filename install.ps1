<#
.SYNOPSIS
  UDO v3.1 "Bassoon" — Idempotent Global Installer for Windows (PowerShell).
.DESCRIPTION
  Installs runtime into $env:USERPROFILE\.local\share\udo-v3\, creates udo.cmd &
  ai-session-export.cmd shims in $env:USERPROFILE\.local\bin\, installs global
  skills into .agents\skills and .claude\skills, safely merges Claude Code hooks
  into ~/.claude/settings.json (with backup), and registers a 1-minute Windows
  Scheduled Task for background multi-harness transcript sync.
#>

$ErrorActionPreference = "Stop"

$KitRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$Version = (Get-Content (Join-Path $KitRoot "VERSION") -Raw).Trim()
$Codename = (Get-Content (Join-Path $KitRoot "CODENAME") -Raw).Trim()

# Locate Python 3
$PyCmd = $null
foreach ($cand in @("python3", "python", "py")) {
    $found = Get-Command $cand -ErrorAction SilentlyContinue
    if ($found) {
        $PyCmd = $found.Source
        break
    }
}
if (-not $PyCmd) {
    throw "Python 3 not found on PATH. Install Python 3.9+ and re-run install.ps1."
}

Write-Host "Installing UDO v$Version `"$Codename`" (Windows) from $KitRoot"

# 1. Copy runtime into ~/.local/share/udo-v3/ and create .cmd shims in ~/.local/bin/
$RuntimeRoot = Join-Path $env:USERPROFILE ".local\share\udo-v3"
$LocalBin    = Join-Path $env:USERPROFILE ".local\bin"
$VaultRoot   = Join-Path $env:USERPROFILE "AI-Sessions"
$CacheDir    = Join-Path $env:USERPROFILE ".cache\udo-v3"

New-Item -ItemType Directory -Force -Path (Join-Path $RuntimeRoot "bin"), (Join-Path $RuntimeRoot "templates"), $LocalBin, $VaultRoot, $CacheDir | Out-Null
Copy-Item (Join-Path $KitRoot "VERSION"), (Join-Path $KitRoot "CODENAME") -Destination $RuntimeRoot -Force
Set-Content -Path (Join-Path $RuntimeRoot "REPO_PATH") -Value $KitRoot -Encoding UTF8
Copy-Item (Join-Path $KitRoot "bin\udo"), (Join-Path $KitRoot "bin\ai-session-export.py") -Destination (Join-Path $RuntimeRoot "bin") -Force
Copy-Item (Join-Path $KitRoot "templates\*") -Destination (Join-Path $RuntimeRoot "templates") -Force

$UdoPy = Join-Path $RuntimeRoot "bin\udo"
$ExpPy = Join-Path $RuntimeRoot "bin\ai-session-export.py"

Set-Content -Path (Join-Path $LocalBin "udo.cmd") -Value "@echo off`r`n`"$PyCmd`" `"$UdoPy`" %*" -Encoding ASCII
Set-Content -Path (Join-Path $LocalBin "ai-session-export.cmd") -Value "@echo off`r`n`"$PyCmd`" `"$ExpPy`" %*" -Encoding ASCII

# Add ~/.local/bin to User PATH if missing
$UserPath = [Environment]::GetEnvironmentVariable("Path", "User")
if (-not ($UserPath -split ";" | Where-Object { $_ -eq $LocalBin })) {
    $NewPath = if ($UserPath) { "$UserPath;$LocalBin" } else { $LocalBin }
    [Environment]::SetEnvironmentVariable("Path", $NewPath, "User")
    Write-Host "  [ok] Added $LocalBin to User PATH (open a new terminal to use 'udo')"
}
Write-Host "  [ok] Installed runtime -> $RuntimeRoot & shims in $LocalBin"

# 2. Install global skills into ~/.agents/skills/ and ~/.claude/skills/
$AgentsSkills = Join-Path $env:USERPROFILE ".agents\skills"
$ClaudeSkills = Join-Path $env:USERPROFILE ".claude\skills"
New-Item -ItemType Directory -Force -Path $AgentsSkills, $ClaudeSkills | Out-Null

Get-ChildItem (Join-Path $KitRoot "skills") -Directory | ForEach-Object {
    $name = $_.Name
    foreach ($destBase in @($AgentsSkills, $ClaudeSkills)) {
        $dest = Join-Path $destBase $name
        if (Test-Path $dest) { Remove-Item -Recurse -Force $dest }
        Copy-Item -Recurse -Force $_.FullName $dest
    }
    Write-Host "  [ok] Installed skill: $name -> .agents\skills & .claude\skills"
}

# 3. Safely merge global hooks into ~/.claude/settings.json (with timestamped backup)
$ClaudeDir = Join-Path $env:USERPROFILE ".claude"
$SettingsPath = Join-Path $ClaudeDir "settings.json"
New-Item -ItemType Directory -Force -Path $ClaudeDir | Out-Null
if (Test-Path $SettingsPath) {
    $Stamp = Get-Date -Format "yyyyMMdd-HHmmss"
    $Backup = "$SettingsPath.bak-$Stamp"
    Copy-Item $SettingsPath $Backup -Force
    Write-Host "  [ok] Backed up existing ~/.claude/settings.json -> $(Split-Path -Leaf $Backup)"
}

$MergeScript = @'
import json, sys
from pathlib import Path

settings_path = Path(sys.argv[1])
runtime_root = Path(sys.argv[2])
py = sys.argv[3]

data = json.loads(settings_path.read_text(encoding="utf-8")) if settings_path.is_file() else {}
hooks = data.setdefault("hooks", {})

def upsert_udo_hook(event, cmd, match_substr, timeout=10, status_msg=""):
    entries = hooks.setdefault(event, [])
    for group in entries:
        for h in group.get("hooks", []):
            if match_substr in h.get("command", "").replace("\\", "/"):
                changed = (h.get("command") != cmd)
                h["command"] = cmd
                h["timeout"] = timeout
                if status_msg:
                    h["statusMessage"] = status_msg
                return "updated" if changed else "unchanged"
    hook_obj = {"type": "command", "command": cmd, "timeout": timeout}
    if status_msg:
        hook_obj["statusMessage"] = status_msg
    entries.append({"hooks": [hook_obj]})
    return "added"

udo_cmd = f'"{py}" "{runtime_root / "bin" / "udo"}" check --hook'
exp_cmd = f'"{py}" "{runtime_root / "bin" / "ai-session-export.py"}" --hook'

changes = []
for ev, cmd, sub, to, msg in [
    ("SessionStart", udo_cmd, "/bin/udo\" check --hook", 10, "UDO v3: checking project health"),
    ("Stop", exp_cmd, "/bin/ai-session-export.py\" --hook", 10, ""),
    ("PreCompact", exp_cmd, "/bin/ai-session-export.py\" --hook", 15, ""),
    ("SessionEnd", exp_cmd, "/bin/ai-session-export.py\" --hook", 15, ""),
]:
    st = upsert_udo_hook(ev, cmd, sub, to, msg)
    if st != "unchanged":
        changes.append(f"{ev}({st})")

settings_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
print("  [ok] Synced ~/.claude/settings.json hooks:", ", ".join(changes) if changes else "up to date")
'@

$MergeScript | & $PyCmd - $SettingsPath $RuntimeRoot $PyCmd

# 4. Register 1-minute Windows Scheduled Task (runs hidden, zero popup window)
try {
    $TaskName = "UDO-v3-SessionSync"
    $PyW = (Get-Command "pythonw" -ErrorAction SilentlyContinue)
    $ExecBin = if ($PyW) { $PyW.Source } else { $PyCmd }
    $Action = New-ScheduledTaskAction -Execute $ExecBin -Argument "`"$ExpPy`" --sync --days 7 --quiet"
    $Trigger = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) -RepetitionInterval (New-TimeSpan -Minutes 1)
    $Settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Minutes 2)
    Register-ScheduledTask -TaskName $TaskName -Action $Action -Trigger $Trigger -Settings $Settings -Force | Out-Null
    Write-Host "  [ok] Registered 1-minute Windows Scheduled Task: $TaskName"
} catch {
    Write-Warning "Could not register Windows Scheduled Task automatically: $_"
    Write-Host "  You can still run 'udo export --sync' anytime, and Claude Code hooks work automatically."
}

Write-Host ""
Write-Host "Done! Open a new terminal and verify with:"
Write-Host "  udo version"
Write-Host "  udo check ."
Write-Host "  udo self-check"
