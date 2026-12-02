<#
Prova do worktree-nova: powershell -ExecutionPolicy Bypass -File teste.ps1
Monta um front e um back de brinquedo numa pasta temporária. Não toca em nenhum projeto.
#>
$ErrorActionPreference = 'Continue'
$script = Join-Path $PSScriptRoot 'worktree-nova.ps1'
$T = Join-Path ([System.IO.Path]::GetTempPath()) ("wt-teste-" + [guid]::NewGuid().ToString('N').Substring(0, 8))
New-Item -ItemType Directory -Path $T | Out-Null
$script:falhas = 0
function Confere($nome, $cond) { if ($cond) { "PASSOU $nome" } else { "FALHOU $nome"; $script:falhas++ } }
function Invoke-GitQuieto { & git.exe @args 2>&1 | Out-Null }

# o front: package.json no git, node_modules fora
$front = Join-Path $T 'app-frontend'
New-Item -ItemType Directory -Path $front | Out-Null
Invoke-GitQuieto -C $front init -q -b main; Invoke-GitQuieto -C $front config user.email t@l; Invoke-GitQuieto -C $front config user.name t
Set-Content -LiteralPath (Join-Path $front 'package.json') -Value '{}'
Set-Content -LiteralPath (Join-Path $front '.gitignore') -Value 'node_modules/'
1..3 | ForEach-Object { New-Item -ItemType Directory -Path (Join-Path $front "node_modules\pacote$_") | Out-Null }
Invoke-GitQuieto -C $front add .; Invoke-GitQuieto -C $front commit -q -m base

# o back: x.csproj no git, appsettings.json fora (conteúdo de mentira)
$back = Join-Path $T 'app-backend'
New-Item -ItemType Directory -Path $back | Out-Null
Invoke-GitQuieto -C $back init -q -b main; Invoke-GitQuieto -C $back config user.email t@l; Invoke-GitQuieto -C $back config user.name t
Set-Content -LiteralPath (Join-Path $back 'x.csproj') -Value '<Project />'
Set-Content -LiteralPath (Join-Path $back '.gitignore') -Value "appsettings.json`n.env.local"
Set-Content -LiteralPath (Join-Path $back 'appsettings.json') -Value '{"de":"mentira"}'
Invoke-GitQuieto -C $back add .; Invoke-GitQuieto -C $back commit -q -m base

# 1. simular não cria nada
$s = & powershell -NoProfile -ExecutionPolicy Bypass -File $script -Repo $front -Assunto carteira -Simular
Confere 'simular diz o que faria' ($s -match 'wt-carteira-front' -and $s -match 'SIMULAÇÃO')
Confere 'simular não cria a pasta' (-not (Test-Path (Join-Path $T 'wt-carteira-front')))

# 2. front de verdade: junction conferida, real intacto
$s = & powershell -NoProfile -ExecutionPolicy Bypass -File $script -Repo $front -Assunto carteira
$wtf = Join-Path $T 'wt-carteira-front'
Confere 'front: worktree criada' (Test-Path (Join-Path $wtf 'package.json'))
Confere 'front: node_modules é junction' ((Get-Item -LiteralPath (Join-Path $wtf 'node_modules') -Force).LinkType -eq 'Junction')
Confere 'front: o pacote aparece pela junction' (Test-Path (Join-Path $wtf 'node_modules\pacote2'))
Confere 'front: ramo feature/carteira' ((& git -C $wtf branch --show-current) -eq 'feature/carteira')

# 3. back: appsettings copiado e fora do git
$s = & powershell -NoProfile -ExecutionPolicy Bypass -File $script -Repo $back -Assunto carteira
$wtb = Join-Path $T 'wt-carteira-back'
Confere 'back: appsettings copiado' (Test-Path (Join-Path $wtb 'appsettings.json'))
& git -C $wtb check-ignore -q appsettings.json; Confere 'back: appsettings segue fora do git' ($LASTEXITCODE -eq 0)
Confere 'back: avisa que copiou sem abrir' ($s -match 'copiado sem abrir: appsettings.json')

# 4. recusa repetir o mesmo assunto
$s = & powershell -NoProfile -ExecutionPolicy Bypass -File $script -Repo $back -Assunto carteira
Confere 'recusa pasta que já existe' ($LASTEXITCODE -eq 1 -and $s -match 'já existe')

# 5. a limpeza do jeito seguro: tira só o link, confere o real, depois remove
cmd /c rmdir "$wtf\node_modules" | Out-Null
Confere 'tirar o link não apaga o real' (@(Get-ChildItem -LiteralPath (Join-Path $front 'node_modules')).Count -eq 3)
Invoke-GitQuieto -C $front worktree remove $wtf; Invoke-GitQuieto -C $back worktree remove $wtb
Confere 'real intacto depois de remover a worktree' (@(Get-ChildItem -LiteralPath (Join-Path $front 'node_modules')).Count -eq 3)

Remove-Item -LiteralPath $T -Recurse -Force
if ($script:falhas -eq 0) { ''; 'worktree-nova: tudo passou'; exit 0 } else { ''; "$($script:falhas) falha(s)"; exit 1 }
