import { Locator, Page } from '@playwright/test';

/** Tira a captura; troque pela do seu roteiro, se ele já tiver uma. */
async function capturar(page: Page, nome: string): Promise<void> {
  await page.waitForTimeout(400); // deixa animação e aviso assentarem
  await page.screenshot({ path: `prints/${nome}.jpg`, type: 'jpeg', quality: 80, fullPage: false });
}

/**
 * O círculo vermelho das fotos do dono (02/12/2026). Receita para os roteiros de Playwright do projeto.
 * Antes de medir, espera a tela assentar: as animações que terminam e o alvo parado e dentro da tela. Em 01/12, sem isso,
 * uma foto saiu com o quadro ainda deslizando e o círculo fora do lugar.
 */

type Caixa = { x: number; y: number; width: number; height: number };

const uniao = (a: Caixa, b: Caixa): Caixa => {
  const x = Math.min(a.x, b.x), y = Math.min(a.y, b.y);
  return { x, y, width: Math.max(a.x + a.width, b.x + b.width) - x, height: Math.max(a.y + a.height, b.y + b.height) - y };
};

/** Espera as animações que terminam; as que giram sem fim (o círculo de espera) ficam de fora. */
export async function assentar(page: Page): Promise<void> {
  await page.evaluate(async () => {
    const finitas = document.getAnimations().filter((a) => {
      const fim = a.effect?.getComputedTiming().endTime;
      return typeof fim === 'number' && Number.isFinite(fim);
    });
    await Promise.all(finitas.map((a) => a.finished.catch(() => undefined)));
  });
  await page.waitForTimeout(300);
}

/** Espera o alvo ficar parado (três medidas iguais seguidas, quase 1 s) e caber na largura da tela. */
export async function esperarParar(page: Page, alvo: Locator): Promise<void> {
  const largura = page.viewportSize()?.width ?? 1366;
  const igual = (a: Caixa | null, b: Caixa | null) =>
    !!a && !!b && [a.x - b.x, a.y - b.y, a.width - b.width, a.height - b.height].every((d) => Math.abs(d) < 1);
  let antes = await alvo.boundingBox();
  let parado = 0;
  for (let i = 0; i < 50; i++) {
    await page.waitForTimeout(300);
    const agora = await alvo.boundingBox();
    parado = igual(antes, agora) && agora && agora.x >= 0 && agora.x + agora.width <= largura ? parado + 1 : 0;
    if (parado >= 3) return;
    antes = agora;
  }
}

/**
 * Põe um círculo vermelho em volta de cada alvo (uma lista de alvos vira um círculo só em volta de todos), tira a
 * captura `prints/<nome>.jpg` e tira o círculo. Dois círculos só quando a foto compara duas coisas.
 */
export async function circular(page: Page, alvos: Array<Locator | Locator[]>, nome: string): Promise<void> {
  await assentar(page);
  const grupos = alvos.map((a) => ([] as Locator[]).concat(a).map((l) => l.first()));
  for (const g of grupos) for (const l of g) await l.scrollIntoViewIfNeeded({ timeout: 8000 }).catch(() => undefined);
  for (const g of grupos) for (const l of g) await esperarParar(page, l);
  const caixas: Caixa[] = [];
  for (const g of grupos) {
    let u: Caixa | null = null;
    for (const l of g) {
      const b = await l.boundingBox();
      if (!b) throw new Error(`Sem caixa para circular (${nome}).`);
      u = u ? uniao(u, b) : b;
    }
    caixas.push(u as Caixa);
  }
  await page.evaluate((cs) => {
    for (const c of cs) {
      const rx = c.width / Math.SQRT2 + 12, ry = c.height / Math.SQRT2 + 12;
      const d = document.createElement('div');
      d.setAttribute('data-circulo-qa', '');
      Object.assign(d.style, {
        position: 'fixed', left: `${c.x + c.width / 2 - rx}px`, top: `${c.y + c.height / 2 - ry}px`,
        width: `${2 * rx}px`, height: `${2 * ry}px`, border: '4px solid red', borderRadius: '50%',
        pointerEvents: 'none', zIndex: '2147483647', boxSizing: 'border-box',
      });
      document.body.appendChild(d);
    }
  }, caixas);
  try {
    await capturar(page, nome);
  } finally {
    await page.evaluate(() => document.querySelectorAll('[data-circulo-qa]').forEach((e) => e.remove()));
  }
}

/**
 * Mostra aberta, só para a foto, a lista de um `<select>` nativo (a lista que o navegador abre não sai na captura):
 * o select vira uma caixa com todas as opções à vista, por cima do que estiver embaixo, e volta ao normal depois.
 * As opções são as de verdade; o LEIA da pasta diz que, na tela, o seletor fica fechado e abre ao clicar.
 */
export async function comListaAberta(page: Page, select: Locator, fazer: () => Promise<void>): Promise<void> {
  await select.evaluate((el) => {
    const s = el as HTMLSelectElement;
    const guardar = (e: HTMLElement) => e.setAttribute('data-qa-estilo', e.getAttribute('style') ?? '');
    guardar(s);
    s.setAttribute('data-qa-size', String(s.size));
    s.size = Math.max(2, s.options.length);
    Object.assign(s.style, {
      height: 'auto', maxHeight: 'none', overflow: 'visible', position: 'relative', zIndex: '1000',
      background: 'var(--cc-surface, #fff)', boxShadow: '0 8px 24px rgba(0,0,0,.18)', paddingRight: '12px',
    });
    let pai = s.parentElement;
    for (let i = 0; pai && i < 3; i++, pai = pai.parentElement) {
      guardar(pai);
      Object.assign(pai.style, { overflow: 'visible', height: 'auto', maxHeight: 'none', zIndex: '1000', position: pai.style.position || 'relative' });
    }
  });
  try {
    await fazer();
  } finally {
    await select.evaluate((el) => {
      const s = el as HTMLSelectElement;
      s.size = Number(s.getAttribute('data-qa-size') ?? '0');
      s.removeAttribute('data-qa-size');
      let e: HTMLElement | null = s;
      for (let i = 0; e && i < 4; i++, e = e.parentElement) {
        if (!e.hasAttribute('data-qa-estilo')) continue;
        const antes = e.getAttribute('data-qa-estilo') ?? '';
        if (antes) e.setAttribute('style', antes); else e.removeAttribute('style');
        e.removeAttribute('data-qa-estilo');
      }
    });
  }
}
