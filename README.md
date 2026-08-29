# pje-mcp — ARQUIVADO

> **Este repositório foi arquivado em 17/08/2026.**
>
> O projeto foi consolidado em `C:\Users\aguil\pje-mcp-server` (Node/Playwright), que é a implementação que funciona: baixou 4 processos completos em 06/08/2026 e tem os seletores do PJe validados contra a sessão real.
>
> Nada aqui foi apagado — o código continua disponível para consulta. Mas **não desenvolva mais neste repositório.**
>
> **O que foi para o `pje-mcp-server`:** o roadmap de 3 fases (DataJud, DJEN/Comunica, download em lote) e o alvo seguinte (eproc), agora na seção *Roadmap* do README de lá.
>
> **O que ficou obsoleto:** os seletores de `src/downloader.py` nunca foram validados — o comentário no próprio arquivo avisa isso. Eles não conhecem nenhuma das sete armadilhas que o servidor Node já resolveu (cookie `JSESSIONID`, os seis campos do número CNJ, o PDF que vai para o S3 em vez de disparar download, entre outras). Reaproveitar esse código custaria mais do que reescrever.
>
> **O que era só deste repositório:** a abordagem CDP (`connect_over_cdp` num Chrome já aberto em `--remote-debugging-port=9222`). O Node resolveu o mesmo problema com `launchPersistentContext` + cookies salvos à mão, sem exigir que o usuário suba o Chrome em modo debug.

---

*Conteúdo original abaixo.*

---

Servidor MCP para acesso ao PJe — começando pelo **TJMG**.

## Arquitetura (3 fases)

| Fase | Escopo | Status |
|------|--------|--------|
| 1 | APIs públicas: DataJud (metadados) + PJe Comunica/DJEN (intimações) | Nunca implementada |
| 2 | Integração da lógica do DJEN Monitor | Nunca iniciada |
| 3 | Playwright autenticado via CDP — download de autos em lote | `downloader.py` escrito, seletores nunca validados |

## Fase 3 — como funciona o CDP

1. Abrir Chrome com perfil dedicado em modo debug:
   ```
   chrome --remote-debugging-port=9222 --user-data-dir=./perfil-pje
   ```
2. Logar manualmente no PJe TJMG (certificado/credenciais)
3. O Playwright conecta na sessão já autenticada:
   ```python
   browser = playwright.chromium.connect_over_cdp("http://localhost:9222")
   ```
4. Downloads em lote, um processo atrás do outro

> Decisão de projeto: **nenhuma automação de login**. A autenticação é sempre manual; o robô só reaproveita a sessão. *(Esta decisão continua valendo no `pje-mcp-server`.)*

## Estrutura

```
src/
├── server.py      # servidor MCP        — NUNCA CRIADO
├── datajud.py     # Fase 1: API DataJud — NUNCA CRIADO
├── comunica.py    # Fase 1: DJEN/Comunica — NUNCA CRIADO
└── downloader.py  # Fase 3: Playwright + CDP — único arquivo existente
```

## Gestão do projeto

Issues neste repositório + Project [Automação Jurídica](https://github.com/users/aguillar2/projects) (junto com o DJEN Monitor).
