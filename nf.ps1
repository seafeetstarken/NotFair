# nf.ps1 - Fast alias wrapper for the NotFair Orchestrator CLI
$scriptPath = Split-Path -Parent $MyInvocation.MyCommand.Definition
$cliPath = Join-Path $scriptPath "bin\nf.py"
python $cliPath $args
