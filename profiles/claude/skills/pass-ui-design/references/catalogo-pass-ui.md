# PASS UI — catálogo de componentes

## Fonte

`https://ui.pass.business/` — **PASS UI — Design System**, catálogo interno de
componentes reutilizáveis da PASS.

O catálogo é a fonte canônica de componentes e variantes. O checkout local
(`C:/dev/pass/business`) é a fonte da implementação atual. Quando divergirem,
vale o código local e a divergência deve ser registrada na entrega.

## Seções

- Introduction
- Components
- Installation
- Theming
- Paleta dos modais
- Arquitetura dos globais
- CLI
- Changelog

## Componentes

| Componente | Uso |
| --- | --- |
| List | Listagem operacional com métricas em linha, contagem no topo e valor à direita. Implementado como `DataList` + `DataListRow`. |
| Table | Tabela comparável com colunas e ações. |
| Pagination | Paginação de resultados. |
| Toolbar | Filtros e ações de uma listagem. |
| Header | Cabeçalho de página e navegação superior. |
| Sidebar | Navegação lateral da aplicação. |
| Modal | Diálogo base. |
| Delete Modal | Confirmação de exclusão. |
| Hold to Confirm | Confirmação por pressão contínua. |
| Permission Modal | Solicitação/explicação de permissão. |
| Search Modal | Busca em sobreposição. |
| Sidebar Modal | Navegação lateral em sobreposição. |
| Account Modal | Contexto/conta do usuário. |
| Switcher | Troca de contexto/conta/organização. |

## Como usar

1. Abra `https://ui.pass.business/`.
2. Navegue pela sidebar de componentes ou pela busca (`⌘K` / botão Buscar).
3. Abra a página do componente e leia, nesta ordem: descrição, preview,
   `View Code`, `Usage`, `Variants` e `API Reference`.
4. A instalação por CLI está marcada **EM BREVE**. A página sugere
   `pnpm dlx shadcn@latest add <componente>`, mas o registry ainda não foi
   publicado; por enquanto, copie o código exibido e adapte.
5. Confirme o componente real em
   `C:/dev/pass/business/src/components/ui/` antes de editar. Registre o
   caminho e qualquer divergência entre catálogo e checkout.

Observação: na captura de 2026-12-11 o catálogo é uma SPA e a URL permaneceu
`https://ui.pass.business/` ao trocar de componente, sem deep link observado.
Use a navegação/busca do catálogo e não invente URLs.

## Atualidade

Inventário capturado em **2026-12-11**. Reabra o catálogo ao vivo antes de
decisões materiais; componentes, variantes e a disponibilidade do CLI podem
mudar.
