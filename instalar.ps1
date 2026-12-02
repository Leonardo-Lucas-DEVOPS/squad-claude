<#
instalar.ps1: põe o squad-claude em uso nesta máquina.

POR PADRÃO SÓ SIMULA: mostra o que mudaria em ~\.claude e em cada projeto, e não grava nada (nem o backup).
Só grava com -Confirmar, e antes faz o backup de tudo o que vai mudar em ~\.claude\backups\squad-claude-<data-hora>\.
Rode com -Confirmar só com o ok do dono, numa hora sem build pesado rodando.

  powershell -ExecutionPolicy Bypass -File instalar.ps1              # simula
  powershell -ExecutionPolicy Bypass -File instalar.ps1 -Confirmar   # aplica

O que é desta máquina vem de local\maquina.json (fora do git), seção "instalar":
  { "instalar": {
      "projetos": [ { "nome": "x", "pasta": "C:\\...", "settings": "C:\\...\\.claude\\settings.json",
                      "gancho_antigo": "C:/.../protecao.js" } ],
      "tarefa_backup": "nome da tarefa agendada que roda o backup",
      "nao_mexe": [ "o que fica para depois, uma linha cada" ] } }

O que ele faz:
  1. ~\.claude\CLAUDE.md passa a ser a cópia de jeito\base.md (com <squad-claude> trocado pelo caminho daqui).
  2. Cada comando de comandos\ vira uma skill: ~\.claude\skills\<nome> é uma junction para a pasta dele.
  3. Em cada projeto: confere o contexto privado (.claude\contexto) e troca o gancho antigo pelo daqui, só se o
     contexto tiver o config.json (sem ele, o gancho daqui não saberia o que proteger).
  4. A tarefa agendada do backup passa a rodar ferramentas\backup-codigo.ps1.
#>
param([switch]$Confirmar)
$ErrorActionPreference = 'Stop'
$Squad = $PSScriptRoot
$Claude = Join-Path $env:USERPROFILE '.claude'
$Carimbo = Get-Date -Format 'yyyyMMdd-HHmmss'
$Backup = Join-Path $Claude "backups\squad-claude-$Carimbo"
$script:mudancas = 0
$script:aguardar = @()
$utf8 = New-Object System.Text.UTF8Encoding($false)

function Titulo($t) { ''; "== $t" }
function Linha($estado, $t) { '  {0,-12} {1}' -f $estado, $t; if ($estado -eq 'MUDARIA' -or $estado -eq 'MUDOU') { $script:mudancas++ } }
function Estado { if ($Confirmar) { 'MUDOU' } else { 'MUDARIA' } }
function LerTexto($p) { if ($p -and (Test-Path -LiteralPath $p)) { [System.IO.File]::ReadAllText($p, [System.Text.Encoding]::UTF8) } else { $null } }
function Contar($texto) { if ($null -eq $texto) { 0 } else { ($texto -split "`n").Count } }
function Guardar($arquivo) {
  if (-not $Confirmar -or -not (Test-Path -LiteralPath $arquivo)) { return }
  $rel = $arquivo -replace '^[A-Za-z]:\\', '' -replace '[\\:]', '_'
  New-Item -ItemType Directory -Force -Path $Backup | Out-Null
  Copy-Item -LiteralPath $arquivo -Destination (Join-Path $Backup $rel)
}

$cfgArq = Join-Path $Squad 'local\maquina.json'
$cfg = if (Test-Path -LiteralPath $cfgArq) { (LerTexto $cfgArq | ConvertFrom-Json).instalar } else { $null }

"squad-claude: $(if ($Confirmar) { 'APLICANDO' } else { 'SIMULAÇÃO (nada é gravado; para aplicar, -Confirmar)' })"
if (-not $cfg) { "  aviso: sem $cfgArq (seção instalar): só os passos 1 e 2." }
if ($Confirmar) { "  backup em: $Backup" } else { "  o backup iria para: $Backup" }

# 1. O CLAUDE.md global
Titulo '1. ~\.claude\CLAUDE.md (vale em toda sessão, em todo projeto)'
$destino = Join-Path $Claude 'CLAUDE.md'
$base = (LerTexto (Join-Path $Squad 'jeito\base.md')).Replace('<squad-claude>', $Squad)
$novo = "<!-- Cópia de $Squad\jeito\base.md. Mude lá e rode o instalar.ps1. -->`n" + $base
$atual = LerTexto $destino
if ($atual -eq $novo) { Linha 'IGUAL' $destino }
else {
  Linha (Estado) "$destino : $(Contar $atual) linhas hoje -> $(Contar $novo) linhas"
  if ($atual) {
    $sai = @(Compare-Object ($atual -split "`r?`n") ($novo -split "`r?`n") | Where-Object SideIndicator -eq '<=' | ForEach-Object InputObject | Where-Object { $_.Trim() })
    foreach ($l in $sai) { "               sai: $($l.Substring(0, [Math]::Min(110, $l.Length)))" }
  }
  if ($Confirmar) { Guardar $destino; [System.IO.File]::WriteAllText($destino, $novo, $utf8) }
}

# 2. Os comandos como skills
Titulo '2. ~\.claude\skills\ (os comandos; só a descrição carrega sozinha)'
$skills = Join-Path $Claude 'skills'
foreach ($pasta in Get-ChildItem -LiteralPath (Join-Path $Squad 'comandos') -Directory) {
  if (-not (Test-Path -LiteralPath (Join-Path $pasta.FullName 'SKILL.md'))) { continue }
  $alvo = Join-Path $skills $pasta.Name
  if (Test-Path -LiteralPath $alvo) {
    $item = Get-Item -LiteralPath $alvo -Force
    $aponta = if ($item.LinkType) { [string]($item.Target | Select-Object -First 1) } else { '' }
    if ($item.LinkType -eq 'Junction' -and $aponta.TrimEnd('\') -eq $pasta.FullName.TrimEnd('\')) { Linha 'IGUAL' $alvo }
    else { Linha 'CONFLITO' "$alvo já existe e não é o daqui: não mexo"; $script:aguardar += "skill $($pasta.Name) já existe" }
  } else {
    Linha (Estado) "$alvo -> junction para $($pasta.FullName)"
    if ($Confirmar) { New-Item -ItemType Directory -Force -Path $skills | Out-Null; New-Item -ItemType Junction -Path $alvo -Target $pasta.FullName | Out-Null }
  }
}

# 3. Os projetos: o contexto privado e o gancho
Titulo '3. Os projetos (o contexto privado e o gancho de proteção)'
$ganchoNovo = (Join-Path $Squad 'ganchos\protecao.js').Replace('\', '/')
foreach ($p in @($cfg.projetos)) {
  if (-not $p) { continue }
  $ctx = Join-Path $p.pasta '.claude\contexto'
  $temConfig = Test-Path -LiteralPath (Join-Path $ctx 'config.json')
  if (Test-Path -LiteralPath $ctx) { Linha 'IGUAL' "$($p.nome): o contexto existe ($ctx)$(if (-not $temConfig) { ', sem config.json' })" }
  else { Linha 'FALTA' "$($p.nome): sem contexto. Rode comandos\contexto-projeto\contexto.py iniciar $($p.pasta)"; $script:aguardar += "contexto de $($p.nome)" }
  if (-not $p.settings) { Linha 'NÃO MEXE' "$($p.nome): sem gancho configurado"; continue }
  $txt = LerTexto $p.settings
  if ($null -eq $txt) { Linha 'FALTA' "$($p.settings) não existe" }
  elseif ($txt.Contains($ganchoNovo)) { Linha 'IGUAL' "$($p.nome): o gancho já é o daqui" }
  elseif (-not $temConfig) { Linha 'CONFLITO' "$($p.nome): não troco o gancho sem o config.json do contexto"; $script:aguardar += "config.json de $($p.nome)" }
  elseif ($p.gancho_antigo -and $txt.Contains($p.gancho_antigo)) {
    Linha (Estado) "$($p.settings) : o gancho passa de $($p.gancho_antigo) para $ganchoNovo"
    if ($Confirmar) { Guardar $p.settings; [System.IO.File]::WriteAllText($p.settings, $txt.Replace($p.gancho_antigo, $ganchoNovo), $utf8) }
  } else { Linha 'CONFERIR' "$($p.settings) não tem o caminho do gancho antigo: não mexo" }
}

# 4. A tarefa do backup
if ($cfg.tarefa_backup) {
  Titulo "4. A tarefa agendada `"$($cfg.tarefa_backup)`""
  $t = Get-ScheduledTask -TaskName $cfg.tarefa_backup -ErrorAction SilentlyContinue
  $scriptNovo = Join-Path $Squad 'ferramentas\backup-codigo.ps1'
  if (-not $t) { Linha 'FALTA' 'a tarefa não existe nesta máquina' }
  else {
    $acao = $t.Actions | Select-Object -First 1
    if ($acao.Arguments -like "*$scriptNovo*") { Linha 'IGUAL' "já roda $scriptNovo" }
    else {
      Linha (Estado) "hoje roda: $($acao.Arguments)"
      "               passaria a rodar: -File `"$scriptNovo`" (o mesmo horário, os mesmos argumentos)"
      if ($Confirmar) {
        New-Item -ItemType Directory -Force -Path $Backup | Out-Null
        Export-ScheduledTask -TaskName $cfg.tarefa_backup | Out-File -Encoding unicode (Join-Path $Backup 'tarefa-backup.xml')
        $nova = New-ScheduledTaskAction -Execute $acao.Execute -Argument ($acao.Arguments -replace '-File\s+"[^"]+"', "-File `"$scriptNovo`"")
        Set-ScheduledTask -TaskName $cfg.tarefa_backup -Action $nova | Out-Null
      }
    }
  }
}

# 5. O que fica para depois
if ($cfg.nao_mexe) {
  Titulo '5. Não mexe agora (cada um com o ok do dono, numa sessão própria)'
  foreach ($n in @($cfg.nao_mexe)) { Linha 'NÃO MEXE' $n }
}

# Quanto carrega sozinho
Titulo 'Quanto carrega sozinho em toda sessão, depois deste passo'
$descr = 0
foreach ($s in Get-ChildItem -LiteralPath (Join-Path $Squad 'comandos') -Directory) {
  $f = Join-Path $s.FullName 'SKILL.md'
  if (Test-Path $f) { $m = [regex]::Match((LerTexto $f), '(?m)^description:\s*(.+)$'); $descr += [System.Text.Encoding]::UTF8.GetByteCount($m.Groups[1].Value) }
}
"  a base: $(Contar $novo) linhas ($([Math]::Round([System.Text.Encoding]::UTF8.GetByteCount($novo) / 1KB, 1)) KB), em todo projeto"
"  as descrições dos comandos: $([Math]::Round($descr / 1KB, 1)) KB"
''
if ($script:aguardar) { "Precisa olhar: $($script:aguardar -join '; ')" }
if ($Confirmar) { "Feito: $($script:mudancas) mudança(s). Backup em $Backup." }
else { "Simulação: $($script:mudancas) mudança(s) seriam feitas. Nada foi gravado." }
