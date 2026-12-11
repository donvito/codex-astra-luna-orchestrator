# Adaptar à Business

## Onde conferir

Os caminhos são relativos ao checkout da Business. O checkout principal costuma
estar em `C:/dev/pass/business`. Se a tarefa indicar outro checkout ou worktree,
leia aquela versão.

| Decisão | Fonte local |
| --- | --- |
| Usuário, jornada e tom | `PRODUCT.md` |
| Hierarquia, densidade, superfícies, navegação e identidade visual | `DESIGN.md` |
| Escolhas aprovadas para fluxo específico | `.21st/design.json`, seção `decisions`. Confirme no fluxo atual. |
| Tokens, tema claro e escuro, paleta de conteúdo e shell | `src/app/[locale]/globals.css`, `src/providers/ColorThemeProvider.tsx` e `src/providers/color-theme/` |
| Primitivas, composição e contratos | `src/components/ui/`, `src/components/data-table/` e rota análoga em `src/app/[locale]/(dashboard)/` |
| Tradução e publicação | `AGENTS.md`, seção de i18n, e `src/i18n/request.ts` |

## Catálogo canônico

`https://ui.pass.business/` é o catálogo interno de componentes reutilizáveis
(PASS UI — Design System). Ele é a fonte canônica de componentes e variantes.
O checkout local é a fonte da implementação atual. Quando os dois divergirem,
trate o código local como vigente e registre a divergência na entrega.

## Mapa componente → catálogo

| Necessidade | Componente PASS |
| --- | --- |
| Listagem operacional com métricas e valor à direita | List / DataList / DataListRow |
| Tabela comparável com colunas e ações | Table |
| Paginação de resultados | Pagination |
| Filtros e ações de uma listagem | Toolbar |
| Cabeçalho de página e navegação superior | Header |
| Navegação lateral da aplicação | Sidebar |
| Diálogo base e variações | Modal, Delete Modal, Hold to Confirm, Permission Modal, Search Modal, Sidebar Modal, Account Modal |
| Troca de contexto/conta | Switcher |

Antes de usar, confirme o componente em
`C:/dev/pass/business/src/components/ui/` e registre o caminho real.

## Decisões que fazem diferença

- **Hierarquia.** Abra a tela com o contexto que o agente precisa para decidir.
  Em listas, agrupe dados relacionados e deixe as colunas comparáveis.
  Espaçamento, tipografia e divisórias finas dão hierarquia a conteúdo que
  compartilha a mesma superfície. Use a cor semântica onde houver ação, seleção
  ou estado. Respeite a paleta de conteúdo e o shell descritos no design.
- **Fluxo.** Em busca e comparação, conserve a seleção por identidade ao
  receber novos resultados. Em uma lista operacional, mantenha filtros,
  ordenação e posição ao abrir e fechar detalhes. Use uma ação com nome
  acessível para abrir detalhes quando o item também tem checkboxes ou ações
  próprias. Em checkout e aprovação, mantenha a associação entre condições,
  preço, moeda, seleção e ação. Use status suportados pelo contrato e deixe
  claro quando falta dado ou confirmação.
- **Movimento.** A interação deve dar feedback imediato e preservar geometria e
  foco quando o conteúdo muda. Movimento curto pode mostrar origem, destino ou
  mudança de estado. Em tarefas repetidas, prefira transições discretas e
  interrompíveis. A operação precisa continuar compreensível com teclado,
  toque e redução de movimento.
- **Idioma.** Trate rótulos, tooltips, nomes acessíveis, progresso, validação e
  erros como conteúdo do Pass Editor desde o desenho. Consulte o catálogo
  publicado, reutilize chaves e siga o fluxo de entrega do repositório para
  chaves novas. Preserve fatos e termos do fornecedor. Formate datas, moeda,
  números e plurais no locale ativo. Valide catálogo publicado e renderização
  separadamente.
- **Exemplo de adaptação.** Para aproximar os filtros da busca de reservas,
  estude a toolbar do
  [Carbon](https://www.carbondesignsystem.com/building-blocks/core/components/data-table/guidelines)
  e a indicação de filtros ativos do
  [ReUI](https://reui.io/docs/components/base/filters). Confira
  `TravelsToolbar`, `SalesTable`, `SalesListCard` e `ReservasListContext` na
  rota de viagens. O card já usa `BookingDetailsSheet`. Comece pelo fluxo
  existente e decida onde mostrar filtro aplicado, preço e ação de detalhe com
  dados e estados reais.
