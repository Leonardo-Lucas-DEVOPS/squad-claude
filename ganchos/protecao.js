// Gancho de proteção (PreToolUse do Claude Code). Barra, antes de a ferramenta rodar e sem gastar token:
//   1. ambientes que não se tocam: chamada de rede para os domínios proibidos do projeto, psql/pg_dump fora do
//      Postgres local, e dotnet run / ef database sem ASPNETCORE_ENVIRONMENT=Development no mesmo comando;
//   2. segredos: as pastas e arquivos de segredo do projeto e da máquina, e ler os arquivos de configuração
//      secretos (copiar e sed -i no lugar podem; cat, grep, Get-Content não);
//   3. push direto na main/master, push forçado e apagar ramo remoto;
//   4. worktree com junction de node_modules: `git worktree remove --force`, remover worktree que ainda tem
//      node_modules, e apagar recursivamente wt-* ou node_modules (a junction leva o node_modules real junto).
// Saída 2 com a mensagem no stderr = a ferramenta não roda e o agente lê o porquê.
//
// O QUE é proibido não mora aqui: vem do contexto privado do projeto, `<projeto>\.claude\contexto\config.json`
// (achado subindo a partir da pasta da sessão), e da máquina, `..\local\maquina.json`. Sem configuração, valem
// só as regras 3 e 4. Formato (todas as chaves são opcionais; as listas da máquina e do projeto se somam):
//   { "protecao": { "segredos": ["regex de caminho"], "arquivos_de_config_secretos": ["regex"],
//       "dominios_proibidos": ["regex"], "postgres_so_local": true, "exigir_development": true,
//       "bloquear_push_main": true, "remover_worktree": "o comando certo para remover worktree" } }
// Para liberar um caso de verdade, só o dono, mexendo na configuração.

const { execFileSync } = require('child_process');
const fs = require('fs');
const path = require('path');

function bloquear(motivo) {
  process.stderr.write(`BLOQUEADO pelo gancho de proteção: ${motivo}\n`);
  process.exit(2);
}

function lerJson(p) {
  try { return JSON.parse(fs.readFileSync(p, 'utf8').replace(/^\uFEFF/, '')).protecao || {}; } catch { return null; }
}

function acharContexto(inicio) {
  let p = path.resolve(inicio || process.cwd());
  for (;;) {
    const c = path.join(p, '.claude', 'contexto', 'config.json');
    if (fs.existsSync(c)) return c;
    const pai = path.dirname(p);
    if (pai === p) return null;
    p = pai;
  }
}

function configuracao(cwd) {
  const maquina = process.env.PROTECAO_MAQUINA || path.join(__dirname, '..', 'local', 'maquina.json');
  const partes = [lerJson(maquina), lerJson(acharContexto(cwd))].filter(Boolean);
  const lista = k => partes.flatMap(p => p[k] || []);
  const valor = (k, padrao) => partes.reduce((v, p) => (p[k] === undefined ? v : p[k]), padrao);
  const regex = l => (l.length ? new RegExp(l.map(x => `(?:${x})`).join('|'), 'i') : null);
  return {
    segredos: regex(lista('segredos')),
    configSecreta: regex(lista('arquivos_de_config_secretos')),
    dominios: regex(lista('dominios_proibidos')),
    postgresSoLocal: valor('postgres_so_local', false),
    exigirDevelopment: valor('exigir_development', false),
    bloquearPushMain: valor('bloquear_push_main', true),
    removerWorktree: valor('remover_worktree', 'o script de remover worktree do projeto (veja o contexto dele)'),
  };
}

let CFG = configuracao();

function conferirCaminho(caminho) {
  if (!caminho) return;
  if (CFG.segredos && CFG.segredos.test(caminho)) bloquear('esta pasta ou arquivo tem segredo (lista no contexto do projeto e da máquina); não se abre.');
  if (CFG.configSecreta && CFG.configSecreta.test(caminho)) bloquear('este arquivo de configuração tem segredo; não se lê nem se edita (o de exemplo pode).');
}

const SED_NO_LUGAR = /\bsed\s+(-[a-zA-Z]*i\b|--in-place)/i;
const REDE = /\b(curl|wget|Invoke-WebRequest|Invoke-RestMethod|iwr|irm|httpie|Start-Process)\b|\bfetch\(/i;
const HOST_LOCAL = /^(localhost|127\.0\.0\.1|::1|\[::1\])$/i;
const EM_DEVELOPMENT = /(ASPNETCORE_ENVIRONMENT|DOTNET_ENVIRONMENT)\s*=\s*['"]?Development|--environment\s+Development/i;

function hostsDoPostgres(cmd) {
  const hosts = [];
  for (const m of cmd.matchAll(/(?:^|\s)(?:-h|--host)(?:\s+|=)['"]?([^\s'"]+)/g)) hosts.push(m[1]);
  for (const m of cmd.matchAll(/\bhost\s*=\s*['"]?([^\s;'"]+)/gi)) hosts.push(m[1]);
  for (const m of cmd.matchAll(/postgres(?:ql)?:\/\/[^@\s]*@([^:/\s'"]+)/gi)) hosts.push(m[1]);
  return hosts;
}

function ramoAtual(cwd) {
  try {
    return execFileSync('git', ['-C', cwd || '.', 'branch', '--show-current'], { encoding: 'utf8', timeout: 4000 }).trim();
  } catch {
    return '';
  }
}

function conferirPush(trecho, cwd) {
  const tokens = trecho.trim().split(/\s+/).map(t => t.replace(/^['"]|['"]$/g, ''));
  const i = tokens.findIndex(t => t === 'push');
  if (i < 0) return;
  const args = tokens.slice(i + 1);
  if (args.some(a => /^(-f|--force|--force-with-lease(=.*)?|--mirror|--delete|-d)$/.test(a))) {
    bloquear('push forçado, espelhado ou que apaga ramo remoto não passa.');
  }
  if (!CFG.bloquearPushMain) return;
  const posicionais = args.filter(a => !a.startsWith('-'));
  const refspecs = posicionais.slice(1); // o primeiro é o remote
  if (refspecs.length === 0) {
    const ramo = ramoAtual(cwd);
    if (/^(main|master)$/.test(ramo)) bloquear(`git push sem refspec, com a ${ramo} em uso: empurraria a ${ramo}.`);
    return;
  }
  for (const r of refspecs) {
    if (r.startsWith('+')) bloquear('refspec com "+" é push forçado.');
    if (r.startsWith(':')) bloquear('refspec que começa com ":" apaga o ramo remoto.');
    const destino = (r.includes(':') ? r.split(':').pop() : r).replace(/^refs\/heads\//, '');
    if (/^(main|master)$/.test(destino)) bloquear('push direto na main/master não passa: quem envia é o dono, depois do ok dele.');
    if (destino === 'HEAD' && /^(main|master)$/.test(ramoAtual(cwd))) bloquear('push de HEAD com a main em uso.');
  }
}

const APAGA_RECURSIVO = /^(?:rm\s+(?:-[a-zA-Z]*[rR][a-zA-Z]*\b|--recursive)|rmdir\s+\/[sS]\b|rd\s+\/[sS]\b|(?:Remove-Item|ri|rm|del|erase)\b[^\n]*-Recurse)/i;
const ALVO_PROTEGIDO = /node_modules|(?:^|[\s"'\\/])wt-[\w.-]+/i;

function conferirWorktree(t, cwd) {
  if (/^git\b[^\n]*\bworktree\s+remove\b/i.test(t)) {
    const tokens = t.trim().split(/\s+/).map(x => x.replace(/^['"]|['"]$/g, ''));
    if (tokens.some(x => /^(-f|--force)$/.test(x))) {
      bloquear(`git worktree remove --force segue a junction e apaga o node_modules real. Use ${CFG.removerWorktree}.`);
    }
    let base = cwd || '.';
    const iC = tokens.indexOf('-C');
    if (iC >= 0 && tokens[iC + 1]) base = path.resolve(base, tokens[iC + 1]);
    const alvos = tokens.slice(tokens.indexOf('remove') + 1).filter(x => !x.startsWith('-'));
    for (const a of alvos) {
      if (fs.existsSync(path.join(path.resolve(base, a), 'node_modules'))) {
        bloquear(`${a} ainda tem node_modules (link ou pasta). Use ${CFG.removerWorktree}, que desfaz o link e confere o real antes de remover.`);
      }
    }
  }
  if (APAGA_RECURSIVO.test(t) && ALVO_PROTEGIDO.test(t)) {
    bloquear(`apagar wt-* ou node_modules recursivamente segue a junction e apaga o node_modules real. Worktree sai por ${CFG.removerWorktree}.`);
  }
}

// O corpo de heredoc (bash) e de here-string (PowerShell) é texto, não comando: uma nota que cita
// "dotnet run" ou um arquivo de configuração não pode ser barrada por isso.
function semTextoLivre(cmd) {
  return cmd
    .replace(/<<-?\s*(['"]?)(\w+)\1[^\n]*\n[\s\S]*?\n\s*\2\s*(?=\n|$)/g, '<<texto')
    .replace(/@'[\s\S]*?'@|@"[\s\S]*?"@/g, '@texto@');
}

// Trechos em posição de comando: o começo de cada pedaço separado por ; && || | ( ) ou quebra de linha,
// sem as atribuições de variável da frente (VAR=x cmd).
function cortarForaDasAspas(cmd) {
  const partes = [];
  let atual = '';
  let aspa = null;
  for (let i = 0; i < cmd.length; i++) {
    const c = cmd[i];
    if (aspa) {
      atual += c;
      if (c === aspa) aspa = null;
      continue;
    }
    if (c === '"' || c === "'") {
      aspa = c;
      atual += c;
      continue;
    }
    if (c === ';' || c === '\n' || c === '|' || c === '(' || c === ')' || (c === '&' && cmd[i + 1] === '&')) {
      partes.push(atual);
      atual = '';
      if (c === '&') i++;
      continue;
    }
    atual += c;
  }
  partes.push(atual);
  return partes;
}

function trechos(cmd) {
  return cortarForaDasAspas(cmd)
    .map(t => t.trim().replace(/^&\s*/, '').replace(/^(\$env:)?\w+=("[^"]*"|'[^']*'|\S*)\s+/i, '').replace(/^(\w+=("[^"]*"|'[^']*'|\S*)\s+)+/, ''))
    .filter(Boolean);
}

// O executável pode vir com caminho, e entre aspas quando o caminho tem espaço ("C:\Program Files\...").
const EXECUTAVEL = '(?:"[^"]*[\\\\/]|\'[^\']*[\\\\/]|"|\'|[^\\s"\']*[\\\\/])?';
const COMECA_LEITOR = new RegExp(`^${EXECUTAVEL}(cat|type|Get-Content|gc|head|tail|less|more|grep|rg|findstr|Select-String|sls|jq|awk|strings|od|xxd|Format-Hex|python|py|node)(\\.exe)?["']?(\\s|$)`, 'i');
const COMECA_SED = new RegExp(`^${EXECUTAVEL}sed(\\.exe)?["']?\\s`, 'i');
const COMECA_PG = new RegExp(`^${EXECUTAVEL}(psql|pg_dump|pg_dumpall|pg_restore)(\\.exe)?["']?(\\s|$)`, 'i');
const COMECA_DOTNET = new RegExp(`^${EXECUTAVEL}dotnet(\\.exe)?["']?\\s+(run|watch|ef\\s+database)\\b`, 'i');
const URL = /https?:\/\/[^\s'"]+/gi;

function conferirComando(cmdBruto, cwd) {
  const cmd = semTextoLivre(cmdBruto);
  if (CFG.segredos && CFG.segredos.test(cmd)) bloquear('pasta ou arquivo de segredo (lista no contexto do projeto e da máquina); não se abre nem se cita em comando.');
  for (const t of trechos(cmd)) {
    if (CFG.configSecreta && CFG.configSecreta.test(t) && (COMECA_LEITOR.test(t) || (COMECA_SED.test(t) && !SED_NO_LUGAR.test(t)))) {
      bloquear('ler o arquivo de configuração secreto mostra segredo (copiar e sed -i no lugar podem; cat, grep, Get-Content, ConvertFrom-Json não).');
    }
    if (CFG.dominios && REDE.test(t) && (t.match(URL) || []).some(u => CFG.dominios.test(u))) {
      bloquear('ambiente intocável: nada de chamada pela linha de comando para os domínios proibidos do projeto.');
    }
    if (CFG.postgresSoLocal && COMECA_PG.test(t)) {
      const fora = hostsDoPostgres(t).filter(h => !HOST_LOCAL.test(h));
      if (fora.length) bloquear(`psql/pg_dump só no Postgres local; host recusado: ${fora.join(', ')}.`);
    }
    if (CFG.exigirDevelopment && COMECA_DOTNET.test(t) && !EM_DEVELOPMENT.test(cmd)) {
      bloquear('dotnet run/watch/ef database sem ASPNETCORE_ENVIRONMENT=Development no mesmo comando cai na configuração de produção.');
    }
    if (/^git\b[^\n]*\bpush\b/.test(t)) conferirPush(t, cwd);
    conferirWorktree(t, cwd);
  }
}

let entrada = '';
process.stdin.on('data', c => (entrada += c));
process.stdin.on('end', () => {
  let dados;
  try {
    dados = JSON.parse(entrada);
  } catch {
    process.exit(0);
  }
  CFG = configuracao(dados.cwd);
  const nome = dados.tool_name || '';
  const t = dados.tool_input || {};
  if (nome === 'Bash' || nome === 'PowerShell') conferirComando(String(t.command || ''), dados.cwd);
  else {
    conferirCaminho(t.file_path);
    conferirCaminho(t.notebook_path);
    conferirCaminho(t.path);
    conferirCaminho(t.glob);
    conferirCaminho(t.pattern && nome === 'Glob' ? t.pattern : '');
  }
  process.exit(0);
});
