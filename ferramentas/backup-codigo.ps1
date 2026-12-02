<#
  Backup do código: um git bundle de cada repositório (todos os ramos e tags), conferido, o trabalho não
  commitado das worktrees como patch, e o que não está no git (sem segredo). Nunca copia pastas de segredo,
  .env nem certificados.

  O que copiar vem da seção "backup" de ..\local\maquina.json (fora do git):
    { "backup": { "nome_da_pasta": "Backup do codigo", "log": "<pasta>\\backup-codigo.log", "manter": 14,
                  "repos": { "<nome>": "<pasta do repositório>" },
                  "sem_git": { "<nome>": ["<pasta>", ["itens"] ou null para a pasta inteira] },
                  "fora_dir": ["bin", "obj", "node_modules"], "fora_arq": [".env", ".env.*", "*.pfx"] } }

  Uso:
    powershell -ExecutionPolicy Bypass -File backup-codigo.ps1              # grava na Área de Trabalho (e no OneDrive)
    powershell -ExecutionPolicy Bypass -File backup-codigo.ps1 -Destino "D:\backup-codigo"
    powershell -ExecutionPolicy Bypass -File backup-codigo.ps1 -Simular     # só lista o que copiaria

  Restaurar um repositório:  git clone <nome>.bundle <nome>
#>
param(
  [string]$Destino = "",
  [int]$Manter = 0,
  [string]$Config = (Join-Path $PSScriptRoot '..\local\maquina.json'),
  [switch]$Simular
)

if (-not (Test-Path -LiteralPath $Config)) { Write-Output "PAREI: falta a configuração $Config (seção backup)."; exit 3 }
$cfg = (Get-Content -LiteralPath $Config -Raw -Encoding UTF8 | ConvertFrom-Json).backup
if (-not $cfg) { Write-Output "PAREI: $Config não tem a seção backup."; exit 3 }
if (-not $Manter) { $Manter = if ($cfg.manter) { [int]$cfg.manter } else { 14 } }
$nomeDaPasta = if ($cfg.nome_da_pasta) { $cfg.nome_da_pasta } else { 'Backup do codigo' }
$arquivoDeLog = if ($cfg.log) { $cfg.log } else { Join-Path $env:USERPROFILE 'backup-codigo.log' }
$repos = [ordered]@{}; foreach ($p in $cfg.repos.PSObject.Properties) { $repos[$p.Name] = $p.Value }
$semGit = [ordered]@{}; foreach ($p in $cfg.sem_git.PSObject.Properties) { $semGit[$p.Name] = @($p.Value[0], $p.Value[1]) }
$foraDir = @($cfg.fora_dir); $foraArq = @($cfg.fora_arq)
if ($Simular) {
  Write-Output 'SIMULAÇÃO: nada é gravado.'
  foreach ($n in $repos.Keys) { Write-Output ('  repositório {0,-22} {1}  {2}' -f $n, $repos[$n], $(if (Test-Path "$($repos[$n])\.git") { 'ok' } else { 'NÃO ACHEI' })) }
  foreach ($n in $semGit.Keys) { Write-Output ('  sem git     {0,-22} {1}  {2}  {3}' -f $n, $semGit[$n][0], $(if ($semGit[$n][1]) { $semGit[$n][1] -join ', ' } else { '(a pasta inteira)' }), $(if (Test-Path $semGit[$n][0]) { 'ok' } else { 'NÃO ACHEI' })) }
  Write-Output "  fica de fora: pastas $($foraDir -join ', '); arquivos $($foraArq -join ', ')"
  Write-Output "  pasta: $(Join-Path ([Environment]::GetFolderPath('Desktop')) $nomeDaPasta); log: $arquivoDeLog; guarda os últimos $Manter"
  exit 0
}

$ErrorActionPreference = 'Continue'
$aviso = $null
$copias = @()
if (-not $Destino) {
  $Destino = Join-Path ([Environment]::GetFolderPath('Desktop')) $nomeDaPasta
  $nuvem = Get-ChildItem 'HKCU:\Software\Microsoft\OneDrive\Accounts' -ErrorAction SilentlyContinue |
    ForEach-Object { (Get-ItemProperty $_.PSPath -ErrorAction SilentlyContinue).UserFolder } |
    Where-Object { $_ -and (Test-Path $_) } | Select-Object -First 1
  # Area de Trabalho ja sincronizada pelo OneDrive: a propria pasta ja sai da maquina.
  if ($nuvem -and -not $Destino.StartsWith($nuvem, [StringComparison]::OrdinalIgnoreCase)) { $copias += Join-Path $nuvem 'backup-codigo' }
  elseif (-not $nuvem) { $aviso = 'ATENCAO: OneDrive sem conta conectada. Este backup ficou SO NESTA MAQUINA (Area de Trabalho).' }
}
$carimbo = Get-Date -Format 'yyyy-MM-dd_HHmm'
$pasta = Join-Path $Destino $carimbo
New-Item -ItemType Directory -Force -Path $pasta | Out-Null
$falhas = @()
$linhas = @("Backup de $carimbo", "")

# 1. Um bundle por repositorio
foreach ($nome in $repos.Keys) {
  $repo = $repos[$nome]
  if (-not (Test-Path "$repo\.git")) { $falhas += "${nome}: nao achei o repositorio"; continue }
  $arq = Join-Path $pasta "$nome.bundle"
  & git -C $repo bundle create $arq --all 2>$null
  if ($LASTEXITCODE -ne 0) { $falhas += "${nome}: bundle falhou"; continue }
  & git -C $repo bundle verify $arq 2>$null | Out-Null
  if ($LASTEXITCODE -ne 0) { $falhas += "${nome}: bundle nao passou na conferencia"; continue }
  $refs = (& git bundle list-heads $arq | Measure-Object).Count
  $mb = [math]::Round((Get-Item $arq).Length / 1MB, 1)
  $topo = & git -C $repo log -1 --format='%h %ad' --date=short
  $linhas += ('{0,-16} {1,6} MB  {2,3} refs  main/master em {3}' -f $nome, $mb, $refs, $topo)
}

# 2. Trabalho nao commitado nas worktrees: patch + arquivos novos
$extras = Join-Path $pasta '_extras'
foreach ($nome in $repos.Keys) {
  $repo = $repos[$nome]
  if (-not (Test-Path "$repo\.git")) { continue }
  $wts = & git -C $repo worktree list --porcelain | Where-Object { $_ -like 'worktree *' } | ForEach-Object { $_.Substring(9) }
  foreach ($wt in $wts) {
    $status = & git -C $wt status --porcelain 2>$null
    if (-not $status) { continue }
    $rotulo = Split-Path $wt -Leaf
    $dst = Join-Path $extras "nao-commitado\$rotulo"
    New-Item -ItemType Directory -Force -Path $dst | Out-Null
    & git -C $wt diff HEAD --binary 2>$null | Out-File -Encoding utf8 (Join-Path $dst 'alteracoes.patch')
    $status | Out-File -Encoding utf8 (Join-Path $dst 'status.txt')
    & git -C $wt log -1 --format='%H %s' | Out-File -Encoding utf8 (Join-Path $dst 'base.txt')
    $novos = & git -C $wt ls-files --others --exclude-standard
    foreach ($n in $novos) {
      $alvo = Join-Path $dst "novos\$n"
      New-Item -ItemType Directory -Force -Path (Split-Path $alvo) | Out-Null
      Copy-Item (Join-Path $wt $n) $alvo
    }
    $linhas += "nao commitado: $rotulo ($(@($status).Count) arquivos) -> _extras\nao-commitado\$rotulo"
  }
}

# 3. O que nao esta no git (sem segredo)
foreach ($nome in $semGit.Keys) {
  $origem = $semGit[$nome][0]; $itens = $semGit[$nome][1]
  if (-not (Test-Path $origem)) { continue }
  $dst = Join-Path $extras "sem-git\$nome"
  if ($itens) {
    foreach ($i in $itens) {
      $p = Join-Path $origem $i
      if (Test-Path $p -PathType Container) {
        robocopy $p (Join-Path $dst $i) /E /XD $foraDir /XF $foraArq /NFL /NDL /NJH /NJS /NP | Out-Null
      } elseif (Test-Path $p) {
        New-Item -ItemType Directory -Force -Path $dst | Out-Null
        Copy-Item $p $dst
      }
    }
  } else {
    robocopy $origem $dst /E /XD $foraDir /XF $foraArq /NFL /NDL /NJH /NJS /NP | Out-Null
  }
}
if (Test-Path $extras) {
  Compress-Archive -Path "$extras\*" -DestinationPath (Join-Path $pasta 'extras.zip') -Force
  Remove-Item $extras -Recurse -Force
  $linhas += ('extras.zip       {0,6} MB  (nao commitado + o que nao esta no git)' -f [math]::Round((Get-Item (Join-Path $pasta 'extras.zip')).Length / 1MB, 1))
}

# 4. Como restaurar
@"
COMO RESTAURAR
  Repositorio:   git clone <nome>.bundle <nome>
                 (traz os ramos e tags; depois, git remote set-url origin <remoto novo>)
                 Para trazer TUDO (inclusive ramos remotos antigos do GitHub):
                 git fetch ..\<nome>.bundle "refs/*:refs/do-bundle/*"
  Nao commitado: dentro de extras.zip, nao-commitado\<worktree>\
                 git checkout <commit de base.txt>; git apply alteracoes.patch; copie a pasta novos\
  Sem git:       extras.zip, sem-git\

FICOU DE FORA DE PROPOSITO
  As pastas e arquivos de segredo (fora_dir e fora_arq da configuracao): ficam so nesta maquina e no cofre.
"@ | Out-File -Encoding utf8 (Join-Path $pasta 'LEIA.txt')
if ($aviso) { $linhas = @($aviso, '') + $linhas }
$linhas | Out-File -Encoding utf8 -Append (Join-Path $pasta 'LEIA.txt')

# 5. A mesma pasta nas outras copias (o OneDrive, quando conectado)
foreach ($c in $copias) {
  robocopy $pasta (Join-Path $c $carimbo) /E /NFL /NDL /NJH /NJS /NP | Out-Null
  if ($LASTEXITCODE -ge 8) { $falhas += "copia para ${c}: falhou" }
}

# 6. Guardar so os ultimos $Manter backups feitos por este script, em cada lugar
foreach ($d in @($Destino) + $copias) {
  if (-not (Test-Path $d)) { continue }
  Get-ChildItem $d -Directory | Where-Object { $_.Name -match '^\d{4}-\d{2}-\d{2}_\d{4}$' } |
    Sort-Object Name -Descending | Select-Object -Skip $Manter | Remove-Item -Recurse -Force
}

# 7. Uma linha por execucao no log, para saber se o agendamento rodou
$ondeMais = if ($copias) { " (e em " + ($copias -join ', ') + ")" } else { "" }
$resumo = if ($falhas) { "FALHOU: " + ($falhas -join '; ') } elseif ($aviso) { "OK, MAS SO LOCAL (OneDrive sem conta): $pasta" } else { "OK: $pasta$ondeMais" }
New-Item -ItemType Directory -Force -Path (Split-Path $arquivoDeLog -Parent) | Out-Null
"$(Get-Date -Format 'yyyy-MM-dd HH:mm')  $resumo" | Out-File -Encoding utf8 -Append $arquivoDeLog

$linhas
if ($falhas) { ''; 'FALHAS:'; $falhas; exit 1 }
$resumo
