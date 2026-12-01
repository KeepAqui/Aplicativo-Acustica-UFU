# Commit e push automatico apos edicoes feitas pelo Claude Code.
$ErrorActionPreference = 'Stop'
try {
    $root = $env:CLAUDE_PROJECT_DIR
    if (-not $root) { $root = (Get-Location).Path }
    Set-Location -LiteralPath $root

    git add -A | Out-Null
    git diff --cached --quiet
    if ($LASTEXITCODE -eq 0) { exit 0 }   # nada para commitar

    $stamp = Get-Date -Format 'yyyy-MM-dd HH:mm:ss'
    $msg = "Atualizacao automatica $stamp`n`nCo-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>"
    git commit -q -m $msg | Out-Null
    git push -q origin main 2>&1 | Out-Null
} catch {
    [Console]::Error.WriteLine("auto-commit falhou: $_")
}
exit 0
