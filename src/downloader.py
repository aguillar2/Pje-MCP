"""Fase 3 — download em lote dos autos do PJe TJMG.

Reaproveita uma sessão do Chrome já autenticada manualmente, via CDP.
Nenhuma automação de login: o script só conecta no que já está logado.

Uso:
    # 1. Chrome em modo debug (perfil dedicado)
    chrome --remote-debugging-port=9222 --user-data-dir=./perfil-pje

    # 2. Logar manualmente no PJe TJMG

    # 3. Rodar
    python src/downloader.py --processos processos.txt
    python src/downloader.py 5001234-12.2024.8.13.0024
    python src/downloader.py --inspect      # mapear seletores da página atual
"""

from __future__ import annotations

import argparse
import re
import sys
import time
from pathlib import Path

from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import Page, TimeoutError as PlaywrightTimeout, sync_playwright

CDP_URL = "http://localhost:9222"
PJE_BASE = "https://pje.tjmg.jus.br/pje"
CONSULTA_URL = f"{PJE_BASE}/Processo/ConsultaProcesso/listView.seam"
DOWNLOAD_DIR = Path(__file__).resolve().parent.parent / "autos"
TIMEOUT_MS = 60_000

# Seletores específicos do PJe TJMG.
# ATENÇÃO: ainda não validados contra a sessão real — rode `--inspect` com um
# processo aberto para confirmar/corrigir antes de usar em lote.
SELECTORS = {
    "campo_numero": "input[id*='numeroProcesso'], input[name*='numeroProcesso']",
    "botao_pesquisar": "input[value='Pesquisar'], button:has-text('Pesquisar')",
    "link_processo": "a[title*='Ver detalhes'], td a[onclick*='Processo']",
    "botao_baixar_autos": (
        "a:has-text('Baixar autos'), button:has-text('Baixar autos'), "
        "a[title*='autos digitais'], a:has-text('Download')"
    ),
}

CNJ_RE = re.compile(r"^\d{7}-\d{2}\.\d{4}\.\d\.\d{2}\.\d{4}$")


def normaliza(numero: str) -> str:
    """Formata um número de processo no padrão CNJ, aceitando só dígitos."""
    numero = numero.strip()
    if CNJ_RE.match(numero):
        return numero
    digitos = re.sub(r"\D", "", numero)
    if len(digitos) != 20:
        raise ValueError(f"número de processo inválido: {numero!r}")
    return (
        f"{digitos[0:7]}-{digitos[7:9]}.{digitos[9:13]}."
        f"{digitos[13]}.{digitos[14:16]}.{digitos[16:20]}"
    )


def carrega_processos(args: argparse.Namespace) -> list[str]:
    brutos: list[str] = list(args.numeros)
    if args.processos:
        arquivo = Path(args.processos)
        if not arquivo.exists():
            sys.exit(f"arquivo não encontrado: {arquivo}")
        for linha in arquivo.read_text(encoding="utf-8").splitlines():
            linha = linha.split("#", 1)[0].strip()
            if linha:
                brutos.append(linha)

    numeros, erros = [], []
    for bruto in brutos:
        try:
            numeros.append(normaliza(bruto))
        except ValueError as e:
            erros.append(str(e))
    for erro in erros:
        print(f"  ! ignorado: {erro}")
    return numeros


def conecta(playwright):
    """Conecta na sessão existente e devolve o contexto já autenticado."""
    try:
        browser = playwright.chromium.connect_over_cdp(CDP_URL)
    except PlaywrightError as e:
        sys.exit(
            f"não consegui conectar em {CDP_URL}: {e}\n\n"
            "Abra o Chrome em modo debug antes:\n"
            "  chrome --remote-debugging-port=9222 --user-data-dir=./perfil-pje"
        )

    if not browser.contexts:
        sys.exit("Chrome conectado, mas sem nenhum contexto/aba aberta.")

    # connect_over_cdp devolve o contexto real do usuário — é ele que carrega
    # os cookies da sessão logada. Criar um contexto novo perderia o login.
    return browser, browser.contexts[0]


def autenticado(page: Page) -> bool:
    """Heurística: a tela de login do PJe some quando a sessão está válida."""
    page.goto(PJE_BASE, wait_until="domcontentloaded", timeout=TIMEOUT_MS)
    conteudo = page.content().lower()
    marcas_login = ("acesso ao sistema", "entrar com certificado", "j_username")
    return not any(marca in conteudo for marca in marcas_login)


def baixar(page: Page, numero: str, destino: Path) -> Path:
    """Pesquisa um processo e baixa os autos. Devolve o caminho do arquivo."""
    page.goto(CONSULTA_URL, wait_until="domcontentloaded", timeout=TIMEOUT_MS)

    page.locator(SELECTORS["campo_numero"]).first.fill(numero)
    page.locator(SELECTORS["botao_pesquisar"]).first.click()
    page.wait_for_load_state("networkidle", timeout=TIMEOUT_MS)

    page.locator(SELECTORS["link_processo"]).first.click()
    page.wait_for_load_state("networkidle", timeout=TIMEOUT_MS)

    with page.expect_download(timeout=TIMEOUT_MS * 3) as info:
        page.locator(SELECTORS["botao_baixar_autos"]).first.click()
    download = info.value

    arquivo = destino / f"{numero.replace('.', '_').replace('-', '_')}.pdf"
    download.save_as(arquivo)
    return arquivo


def inspecionar(page: Page) -> None:
    """Dump dos controles da página atual, para descobrir os seletores certos."""
    print(f"\nURL atual: {page.url}")
    print(f"Título:    {page.title()}\n")
    for rotulo, seletor in (
        ("INPUTS", "input"),
        ("BOTÕES", "button, input[type=submit], input[type=button]"),
        ("LINKS", "a"),
    ):
        elementos = page.locator(seletor)
        total = elementos.count()
        print(f"--- {rotulo} ({total}) ---")
        for i in range(min(total, 40)):
            el = elementos.nth(i)
            try:
                attrs = {
                    k: el.get_attribute(k)
                    for k in ("id", "name", "value", "title", "href")
                }
                texto = (el.inner_text() or "").strip().replace("\n", " ")[:60]
            except PlaywrightError:
                continue
            attrs = {k: v for k, v in attrs.items() if v}
            if texto or attrs:
                print(f"  [{i:>3}] {texto!r} {attrs}")
        print()


def main() -> None:
    parser = argparse.ArgumentParser(description="Download em lote dos autos do PJe TJMG")
    parser.add_argument("numeros", nargs="*", help="números de processo (padrão CNJ)")
    parser.add_argument("--processos", help="arquivo com um número por linha")
    parser.add_argument("--inspect", action="store_true", help="mapear seletores da aba atual")
    parser.add_argument("--saida", default=str(DOWNLOAD_DIR), help="pasta de destino")
    parser.add_argument("--intervalo", type=float, default=2.0, help="pausa entre processos (s)")
    args = parser.parse_args()

    with sync_playwright() as playwright:
        browser, contexto = conecta(playwright)
        page = contexto.pages[0] if contexto.pages else contexto.new_page()

        if args.inspect:
            inspecionar(page)
            return

        numeros = carrega_processos(args)
        if not numeros:
            sys.exit("nenhum processo informado (use argumentos ou --processos arquivo.txt)")

        if not autenticado(page):
            sys.exit(
                "a sessão não parece autenticada — logue manualmente no PJe "
                "nessa janela do Chrome e rode de novo."
            )

        destino = Path(args.saida)
        destino.mkdir(parents=True, exist_ok=True)
        print(f"{len(numeros)} processo(s) | destino: {destino}\n")

        ok, falhas = 0, []
        for i, numero in enumerate(numeros, 1):
            print(f"[{i}/{len(numeros)}] {numero} ... ", end="", flush=True)
            try:
                arquivo = baixar(page, numero, destino)
            except (PlaywrightTimeout, PlaywrightError, OSError) as e:
                # um processo com problema não derruba o lote inteiro
                print(f"FALHOU ({type(e).__name__}: {str(e).splitlines()[0][:80]})")
                falhas.append(numero)
            else:
                print(f"ok -> {arquivo.name}")
                ok += 1
            if i < len(numeros):
                time.sleep(args.intervalo)

        print(f"\nconcluído: {ok} ok, {len(falhas)} falha(s)")
        if falhas:
            print("falhas: " + ", ".join(falhas))

        browser.close()  # só desconecta do CDP; não fecha o Chrome do usuário


if __name__ == "__main__":
    main()
