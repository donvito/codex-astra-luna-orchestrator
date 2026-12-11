# Checklist de conformidade PASS

Use as linhas afetadas pela mudança. Para cada linha, registre a evidência
(arquivo/rota/screenshot) e o veredito: OK, divergente ou não verificado.

| Área | O que verificar |
| --- | --- |
| Componente do catálogo | O componente existe em `https://ui.pass.business/` e em `C:/dev/pass/business/src/components/ui/`? A variante e as props correspondem ao uso documentado? Divergências entre catálogo e checkout estão registradas? |
| List / DataList | Contagem no topo, métricas em linha, `getItemKey`, `trailing` e estados de loading/vazio/erro. A linha usa `DataListRow` quando o padrão é lista? |
| Table | Colunas comparáveis, densidade, ordenação, seleção, ações e estados vazios. |
| Pagination | Página atual, total, limites e comportamento com filtros aplicados. |
| Toolbar | Filtros aplicados visíveis, contagem sincronizada, ordenação e limpeza de filtros. |
| Header / Sidebar | Navegação, estado ativo, colapso, foco e consistência com o shell. |
| Modal e variantes | Foco inicial, Escape, retorno ao gatilho, sobreposição, confirmação e bloqueio de envio duplicado. |
| Switcher | Contexto atual visível, troca de conta/organização e preservação de estado. |
| Tokens e tema | Cores, tipografia, espaçamento e raios vêm de `globals.css`/providers. Claro, escuro e paleta alternativa verificados. |
| Densidade e hierarquia | Alinhamento com a Mesa de reservas; sem superfície ou espaçamento inventado. |
| Estados | Loading, vazio, erro recuperável, pendência e confirmação cobertos e distinguíveis sem depender só de cor. |
| i18n | Chaves do Pass Editor, locale ativo, moeda, data, número, plural e nomes acessíveis. |
| Acessibilidade | Foco visível, ordem de tabulação, nome acessível, contraste, toque e redução de movimento. |
| Paridade | Implementação comparada ao protótipo aprovado; regressões e desvios listados. |
