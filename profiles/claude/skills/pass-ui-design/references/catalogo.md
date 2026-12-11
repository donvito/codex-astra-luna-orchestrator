# Referências de UI e interação

Para cada ideia levada à proposta, anote **padrão observado → decisão na
Business → componente ou rota local**. Abra a página específica do padrão
quando ela existir. Este índice aponta onde começar a procurar.

## Onde procurar pelo problema

| Problema | Primeiros lugares | Termos de busca |
| --- | --- | --- |
| Direção PASS e componentes internos | [PASS UI](https://ui.pass.business/) | Catálogo interno: List/DataList, Table, Pagination, Toolbar, Header, Sidebar, Modal e variantes, Switcher. Fonte obrigatória de componentes. |
| Encontrar uma reserva e abrir detalhes | SaaSFrame ou Mobbin para a tela, Carbon ou ReUI para tabela e filtros, Interior para transições | `booking list filter toolbar`, `master detail drawer preserve scroll` |
| Comparar hotel, voo ou tarifa durante uma busca | Dribbble ou Mobbin para composição, Fluid Functionalism e Interior para foco e estado | `hotel results compare rates`, `flight fare comparison responsive`, `progressive results selection` |
| Formulário, aprovação ou checkout | Mobbin ou SaaSFrame para jornada, GOV.UK para revisão e recuperação de erros, crd-ui para prévia do cartão | `approval review decision summary`, `checkout review change passenger`, `recover from validation errors` |
| Dashboard financeiro ou operacional | SaaSFrame para composição, Shoogle para descobrir componentes, shadcn Charts e Evil Charts para exemplos, Datawrapper para legibilidade | `travel spend breakdown chart`, `currency tooltip empty chart`, `dashboard compact data table` |
| Salvar, copiar, carregar, abrir ou fechar | Interior, Fluid Functionalism, Morphicons e Emil Kowalski | `loading button stable width`, `copy success feedback`, `interruptible dialog transition` |
| Onboarding, apresentação ou destaque | React Bits, Eldora UI, Cult UI, Libraries.dev e 21st.dev | `feature demo animated bento`, `headline reveal reduced motion` |
| Assistente, recomendação ou progresso de IA | Beautiful UI, Cult UI e Interior | `tool activity`, `approval card`, `streaming text`, `partial results` |

## Links do parceiro

Para direção autoral, compare uma linguagem visual com uma interação ao vivo.
Use [ASCII Magic Community](https://www.ascii-magic.com/community) para
repertório de textura e retrato, [Pixel Heading do Cult
UI](https://www.cult-ui.com/docs/components/pixel-heading-word) para
transformações tipográficas pontuais e [Circular Carousel do React
Bits](https://reactbits.dev/components/circular-carousel) para seleção visível
e continuidade de mídia. Nos detalhes do shell, compare [Scrollbars do Fluid
Functionalism](https://www.fluidfunctionalism.com/docs/scrollbars), [Dropdown
Menu do ReUI](https://reui.io/components/dropdown-menu) e o [playground do
Morphicons](https://www.morphicons.com/). Use o
[Shoogle](https://shoogle.dev/) para procurar equivalentes quando um exemplo
estiver indisponível ou exigir um pacote desproporcional.

| Fonte | O que observar |
| --- | --- |
| [PASS UI](https://ui.pass.business/) | Catálogo interno de componentes. Fonte canônica de List/DataList, Table, Pagination, Toolbar, Header, Sidebar, Modal e variantes, Switcher. |
| [Dribbble](https://dribbble.com/) | Hierarquia visual, densidade, espaço e composição. Trate os shots como recortes visuais. |
| [React Bits](https://reactbits.dev/get-started/index) | Animação de texto, cards interativos e fundos para momentos de destaque. |
| [Eldora UI](https://www.eldoraui.site/) | Componentes, blocos animados e composição de seções de produto. |
| [ReUI](https://reui.io/) | Demos de tabelas, filtros, formulários, calendários, dashboards, estados vazios e blocos de reservas. Parte do catálogo é premium. |
| [Cult UI](https://www.cult-ui.com/docs) · [Text Animate](https://www.cult-ui.com/docs/components/text-animate) | Animações de entrada para títulos, controles experimentais e interfaces de IA. |
| [Morphicons](https://www.morphicons.com/) | Transição de SVG entre estados, acompanhada de texto, semântica ou nome acessível. |
| [Libraries.dev](https://libraries.dev/) | Efeitos expressivos, como bordas animadas, reações à voz e transições orgânicas. |
| [Fluid Functionalism](https://www.fluidfunctionalism.com/docs) | Movimento que comunica relação, destino, hover, seleção e reversão. |
| [crd-ui](https://crd-ui.juanda.co/) · [Repositório oficial](https://github.com/JuandaGarcia/crd-ui) | Visualização de cartão em formulário ou painel, bandeiras, máscara e mudança de face. |
| [Interior](https://www.interior.dev/) | Microinterações em exemplos de React, como botão assíncrono sem salto de largura, tooltip e controle segmentado. |
| [Beautiful UI](https://www.beautifului.dev/) | Progresso, respostas em streaming, comparações, aprovações e tarefas para UX de IA. |
| [Shoogle](https://shoogle.dev/) · [Busca por chart enviada](https://shoogle.dev/search?q=chart&tab=search&preview=https%3A%2F%2Fevilcharts.com%2Fdocs%2Fbar-chart%2Fblocks) · [Evil Charts](https://evilcharts.com/docs/recharts/bar-chart/blocks) | Shoogle busca em vários registries. Evil Charts oferece os exemplos de barras apontados pelo preview. |

## Complementos pesquisados

| Fonte | O que acrescenta |
| --- | --- |
| [Mobbin](https://mobbin.com/) | Exemplos de interfaces web e mobile para observar telas e sequências em produtos existentes. |
| [SaaSFrame](https://www.saasframe.io/topic/product) | Referências de telas e padrões de SaaS para listas, dashboards, configurações e onboarding. |
| [Carbon Design System](https://www.carbondesignsystem.com/building-blocks/core/components/data-table/guidelines) | Orientações sobre densidade, busca, filtros, seleção, expansão, ordenação e ações em lote em tabelas. |
| [GOV.UK Design System](https://design-system.service.gov.uk/patterns/check-answers/) · [Recuperação de erros](https://design-system.service.gov.uk/patterns/validation/) | Composição de resumos antes de enviar, edição contextual e erros que preservam dados do formulário. |
| [21st.dev](https://21st.dev/) | Busca ampla de componentes, templates e ícones. Use o item individual para conferir como funciona e o que exige. |
| [shadcn Charts](https://ui.shadcn.com/charts/area) · [Datawrapper](https://www.datawrapper.de/blog/category/datavis-dos-and-donts) | Implementações de gráficos e critérios de leitura, rotulagem e apresentação de dados. |
| [Emil Kowalski](https://emilkowal.ski/ui/great-animations) | Demos e princípios de movimento intencional, rápido, interrompível e acessível. |
