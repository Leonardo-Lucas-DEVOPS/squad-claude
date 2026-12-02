// Teste do gancho de proteção: `node ganchos/protecao.teste.js` (de qualquer pasta).
// Monta um projeto de brinquedo numa pasta temporária, com o contexto dele (.claude/contexto/config.json) e uma
// configuração de máquina de mentira. Cada caso manda o JSON que o Claude Code manda e confere o código de saída:
// 2 = barrado, 0 = passa.
const { spawnSync } = require('child_process');
const fs = require('fs');
const os = require('os');
const path = require('path');

const GANCHO = path.join(__dirname, 'protecao.js');
const T = fs.mkdtempSync(path.join(os.tmpdir(), 'gancho-'));
const PROJ = path.join(T, 'app');
const FRONT = path.join(PROJ, 'app-front');
const SEM_CONTEXTO = path.join(T, 'outro');
for (const p of [FRONT, path.join(PROJ, 'wt-uso-front', 'node_modules'), path.join(PROJ, '.claude', 'contexto'), SEM_CONTEXTO]) {
  fs.mkdirSync(p, { recursive: true });
}
fs.writeFileSync(path.join(PROJ, '.claude', 'contexto', 'config.json'), JSON.stringify({
  protecao: {
    segredos: ['app[\\\\/]+segredos([\\\\/]|$)'],
    arquivos_de_config_secretos: ['appsettings(?!\\.Example)[\\w.-]*\\.json'],
    dominios_proibidos: ['staging\\.exemplo\\.com'],
    postgres_so_local: true,
    exigir_development: true,
    remover_worktree: 'bash remover-worktree.sh',
  },
}));
const MAQUINA = path.join(T, 'maquina.json');
fs.writeFileSync(MAQUINA, JSON.stringify({ protecao: { segredos: ['COFRE\\.txt'] } }));

const casos = [
  // 4. worktree com junction
  ['git worktree remove --force ../wt-x', FRONT, 2],
  ['git worktree remove -f ../wt-x', FRONT, 2],
  ['git worktree remove ../wt-uso-front', FRONT, 2], // tem node_modules
  [`git -C ${FRONT.replace(/\\/g, '/')} worktree remove ../wt-uso-front`, PROJ, 2],
  ['git worktree remove ../wt-que-nao-existe', FRONT, 0], // sem node_modules: o git decide
  ['rm -rf wt-leva-front', PROJ, 2],
  ['rm -r ../wt-x', FRONT, 2],
  ['Remove-Item -Recurse -Force wt-x', PROJ, 2],
  ['rmdir /s /q wt-x', PROJ, 2],
  ['cd app-front && rm -rf node_modules', PROJ, 2],
  ['rm -rf logs/antigos', PROJ, 0],
  ['cmd //c rmdir "wt-x\\node_modules"', PROJ, 0], // rmdir sem /s tira só o link
  ['git worktree list', PROJ, 0],
  ['bash remover-worktree.sh wt-x', PROJ, 0],
  // 3. push
  ['git push origin main', FRONT, 2],
  ['git push --force origin feature/x', FRONT, 2],
  ['git push origin :feature/x', FRONT, 2],
  ['git push origin feature/x', FRONT, 0],
  // 2. segredos do projeto e da máquina
  ['cat ../app/segredos/chave.txt', PROJ, 2],
  ['type C:\\Users\\eu\\Desktop\\COFRE.txt', PROJ, 2],
  ['cat app-back/appsettings.json', PROJ, 2],
  ['cat app-back/appsettings.Example.json', PROJ, 0],
  ['cp app-back/appsettings.json ../wt-x-back/', PROJ, 0], // copiar pode
  ["cat <<'FIM' > nota.md\ncitar appsettings.json numa nota não é ler\nFIM", PROJ, 0],
  // 1. ambientes que não se tocam
  ['curl https://staging.exemplo.com/api/saude', PROJ, 2],
  ['curl http://localhost:5000/api/saude', PROJ, 0],
  ['psql -h banco.exemplo.com -U leitor', PROJ, 2],
  ['psql -h localhost -U dev', PROJ, 0],
  ['dotnet run --project Api.csproj', PROJ, 2],
  ['ASPNETCORE_ENVIRONMENT=Development dotnet run --project Api.csproj', PROJ, 0],
  // sem contexto: só as regras 3 e 4 (e o segredo da máquina)
  ['curl https://staging.exemplo.com/api/saude', SEM_CONTEXTO, 0],
  ['cat appsettings.json', SEM_CONTEXTO, 0],
  ['git push origin main', SEM_CONTEXTO, 2],
  ['type COFRE.txt', SEM_CONTEXTO, 2],
];
const ferramentas = [
  [{ tool_name: 'Read', tool_input: { file_path: path.join(PROJ, 'app-back', 'appsettings.Development.json') } }, PROJ, 2],
  [{ tool_name: 'Read', tool_input: { file_path: path.join(PROJ, 'README.md') } }, PROJ, 0],
  [{ tool_name: 'Grep', tool_input: { path: 'C:/pasta-de-teste/app/segredos' } }, PROJ, 2],
];

let falhas = 0;
function rodar(rotulo, entrada, esperado) {
  const r = spawnSync('node', [GANCHO], { input: JSON.stringify(entrada), encoding: 'utf8', env: { ...process.env, PROTECAO_MAQUINA: MAQUINA } });
  const ok = r.status === esperado;
  if (!ok) falhas++;
  console.log(`${ok ? 'PASSOU' : 'FALHOU'}  esperado ${esperado}, saiu ${r.status}  ${rotulo.split('\n')[0]}${ok ? '' : `\n        ${(r.stderr || '').trim()}`}`);
}
for (const [comando, cwd, esperado] of casos) rodar(comando, { tool_name: 'Bash', tool_input: { command: comando }, cwd }, esperado);
for (const [entrada, cwd, esperado] of ferramentas) rodar(`${entrada.tool_name} ${JSON.stringify(entrada.tool_input)}`, { ...entrada, cwd }, esperado);
fs.rmSync(T, { recursive: true, force: true });
const total = casos.length + ferramentas.length;
console.log(falhas ? `\n${falhas} caso(s) falharam` : `\n${total} casos passaram`);
process.exit(falhas ? 1 : 0);
