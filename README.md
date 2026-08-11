# pje-mcp

Servidor MCP para acesso ao PJe — começando pelo **TJMG**.

## Arquitetura (3 fases)

| Fase | Escopo | Status |
|------|--------|--------|
| 1 | APIs públicas: DataJud (metadados) + PJe Comunica/DJEN (intimações) | Em desenvolvimento |
| 2 | Integração da lógica do DJEN Monitor | Aguardando fase 1 |
| 3 | Playwright autenticado via CDP — download de autos em lote | Em desenvolvimento |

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

> Decisão de projeto: **nenhuma automação de login**. A autenticação é sempre manual; o robô só reaproveita a sessão.

## Estrutura

```
src/
├── server.py      # servidor MCP
├── datajud.py     # Fase 1: API DataJud
├── comunica.py    # Fase 1: DJEN/Comunica
└── downloader.py  # Fase 3: Playwright + CDP
```

## Gestão do projeto

Issues neste repositório + Project [Automação Jurídica](https://github.com/users/aguillar2/projects) (junto com o DJEN Monitor).
