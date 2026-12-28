# Configura tarefa agendada no Windows para rodar o curador de ofertas diariamente as 08:30
$ErrorActionPreference = "Stop"

$TaskName = "PortalBeneficiosBR-CuradorOfertas"
$RepoDir = "C:\portal-beneficios-br"
$PythonExe = Join-Path $RepoDir "venv\Scripts\python.exe"
$ScriptPath = Join-Path $RepoDir "scripts\curador_ofertas.py"

if (-not (Test-Path $PythonExe)) {
    throw "Python da venv não encontrado em $PythonExe. Crie a venv antes de agendar."
}

$Action = New-ScheduledTaskAction `
    -Execute $PythonExe `
    -Argument "`"$ScriptPath`"" `
    -WorkingDirectory $RepoDir

$Trigger = New-ScheduledTaskTrigger -Daily -At "08:30"

$Settings = New-ScheduledTaskSettingsSet `
    -StartWhenAvailable `
    -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries `
    -ExecutionTimeLimit (New-TimeSpan -Minutes 30) `
    -MultipleInstances IgnoreNew

$Principal = New-ScheduledTaskPrincipal `
    -UserId $env:USERNAME `
    -LogonType Interactive `
    -RunLevel Limited

Register-ScheduledTask `
    -TaskName $TaskName `
    -Action $Action `
    -Trigger $Trigger `
    -Settings $Settings `
    -Principal $Principal `
    -Description "Audita, rotaciona e publica ofertas afiliadas (ML, Shopee e TikTok Shop) para o Portal Beneficios BR diariamente as 08:30." `
    -Force | Out-Null

Write-Host "[OK] Tarefa '$TaskName' agendada com sucesso para rodar todo dia as 08:30!" -ForegroundColor Green
Get-ScheduledTask -TaskName $TaskName | Select-Object TaskName, State
