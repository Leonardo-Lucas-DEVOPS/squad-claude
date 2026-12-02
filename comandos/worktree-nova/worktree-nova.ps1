<#
worktree-nova: cria a worktree de um assunto com o que o git não leva.

- Front (tem package.json e node_modules): a junction do node_modules apontando para o real, criada aqui no
  PowerShell com o caminho inteiro (18/11/2026: um laço do Git Bash criou uma pasta de nome "<projeto>$1"), e conferida.
- Back (tem appsettings.json fora do git): a cópia do appsettings, sem abrir o arquivo (02/12/2026:
  sem ele, toda rota com login dá 401). Também copia o .env.local, se houver e se estiver fora do git.

Uso (PowerShell):
  powershell -ExecutionPolicy Bypass -File worktree-nova.ps1 -Repo <pasta do repositório> -Assunto carteira
  ... -Ramo fix/carteira -Base main -Destino <outra pasta> -Simular
Padrões: ramo feature/<assunto>; base main; destino <pasta do repo>\..\wt-<assunto>-front|back.
Para REMOVER worktree de front, nunca use git worktree remove direto: use o script de remover do projeto
  (o contexto dele diz qual), que desfaz a junction e confere o real antes.
#>
param(
  [Parameter(Mandatory = $true)][string]$Repo,
  [Parameter(Mandatory = $true)][string]$Assunto,
  [string]$Ramo,
  [string]$Base = 'main',
  [string]$Destino,
  [string[]]$Copiar = @('appsettings.json', 'appsettings.Development.json', '.env.local'),
  [string[]]$NodeModules = @('node_modules'),
  [switch]$RamoExiste,
  [switch]$Simular
)
$ErrorActionPreference = 'Stop'
function Diga($t) { Write-Output "[worktree-nova] $t" }
function Pare($t) { Write-Output "[worktree-nova] PAREI: $t"; exit 1 }

$Repo = (Resolve-Path -LiteralPath $Repo).Path
if (-not (Test-Path -LiteralPath (Join-Path $Repo '.git'))) { Pare "$Repo não é a raiz de um repositório git." }
if ($Assunto -notmatch '^[a-z0-9][a-z0-9.-]*$') { Pare "o assunto vira nome de pasta: só letras minúsculas, números, ponto e hífen ($Assunto)." }

$temFront = (Test-Path -LiteralPath (Join-Path $Repo 'package.json'))
$temBack = @(Get-ChildItem -LiteralPath $Repo -Filter *.csproj -File -ErrorAction SilentlyContinue).Count -gt 0 -or
           @(Get-ChildItem -LiteralPath $Repo -Filter *.sln -File -ErrorAction SilentlyContinue).Count -gt 0
$tipo = if ($temFront -and -not $temBack) { 'front' } elseif ($temBack -and -not $temFront) { 'back' } else { 'x' }
if (-not $Ramo) { $Ramo = "feature/$Assunto" }
if (-not $Destino) { $Destino = Join-Path (Split-Path $Repo -Parent) "wt-$Assunto-$tipo" }
$Destino = [System.IO.Path]::GetFullPath($Destino)

if (Test-Path -LiteralPath $Destino) { Pare "a pasta $Destino já existe." }
& git -C $Repo rev-parse --verify -q "refs/heads/$Ramo" *> $null
$ramoJaExiste = ($LASTEXITCODE -eq 0)
if ($ramoJaExiste -and -not $RamoExiste) { Pare "o ramo $Ramo já existe. Use -RamoExiste para abrir a worktree nele." }
& git -C $Repo rev-parse --verify -q "$Base^{commit}" *> $null
if ($LASTEXITCODE -ne 0) { Pare "a base $Base não existe." }

# o que copiar: só o que existe no repo e está fora do git (nunca abre o arquivo)
$copias = @()
foreach ($c in $Copiar) {
  $origem = Join-Path $Repo $c
  if (Test-Path -LiteralPath $origem -PathType Leaf) {
    & git -C $Repo check-ignore -q -- $c
    if ($LASTEXITCODE -eq 0) { $copias += $c } else { Diga "não copio ${c}: ele está no git (a worktree já o traz)." }
  }
}
$links = @()
foreach ($n in $NodeModules) { if (Test-Path -LiteralPath (Join-Path $Repo $n) -PathType Container) { $links += $n } }

Diga "repo:    $Repo ($tipo)"
Diga "destino: $Destino"
Diga "ramo:    $Ramo $(if ($ramoJaExiste) { '(já existe)' } else { "(novo, a partir de $Base)" })"
Diga "junction: $(if ($links) { $links -join ', ' } else { 'nenhuma' })"
Diga "copia:   $(if ($copias) { $copias -join ', ' } else { 'nada' })"
if ($Simular) { Diga 'SIMULAÇÃO: nada foi criado.'; exit 0 }

if ($ramoJaExiste) { & git -C $Repo worktree add $Destino $Ramo } else { & git -C $Repo worktree add -b $Ramo $Destino $Base }
if ($LASTEXITCODE -ne 0) { Pare 'o git worktree add falhou (veja acima).' }

foreach ($n in $links) {
  $real = Join-Path $Repo $n
  $link = Join-Path $Destino $n
  $antes = @(Get-ChildItem -LiteralPath $real -Force).Count
  if (Test-Path -LiteralPath $link) { Pare "$link já existe na worktree (está no git?). Não criei a junction." }
  New-Item -ItemType Junction -Path $link -Target $real | Out-Null
  $item = Get-Item -LiteralPath $link -Force
  if ($item.LinkType -ne 'Junction') { Pare "$link não ficou como junction (LinkType=$($item.LinkType))." }
  $depois = @(Get-ChildItem -LiteralPath $real -Force).Count
  if ($antes -ne $depois) { Pare "o $n real mudou de $antes para $depois itens. Confira já." }
  Diga "junction ok: $link -> $real ($depois itens no real)"
}
# nenhuma pasta de nome estranho ao lado (o caso <projeto>$1)
$estranhas = @(Get-ChildItem -LiteralPath (Split-Path $Destino -Parent) -Directory | Where-Object { $_.Name -match '\$' })
if ($estranhas) { Diga "ATENÇÃO: pasta de nome estranho ao lado: $($estranhas.Name -join ', '). Não apague com rm -rf: pode ter junction dentro." }

foreach ($c in $copias) {
  $alvo = Join-Path $Destino $c
  New-Item -ItemType Directory -Force -Path (Split-Path $alvo -Parent) | Out-Null
  Copy-Item -LiteralPath (Join-Path $Repo $c) -Destination $alvo
  & git -C $Destino check-ignore -q -- $c
  if ($LASTEXITCODE -ne 0) { Pare "$c foi copiado mas o git da worktree o vê. Apague a cópia antes de commitar." }
  Diga "copiado sem abrir: $c (segue fora do git)"
}
Diga "pronta: $Destino"
exit 0
