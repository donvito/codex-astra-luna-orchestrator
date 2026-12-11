# Design: Claude Orchestrator + PASS UI Skills

- Data: 2026-12-11
- Status: desenho aprovado pelo usuário; aguardando revisão do spec escrito
- Repo: `C:\dev\personal\codex-orchestrator`
- Não commitado (regra do usuário: sem commit/push sem pedido explícito)

## 1. Contexto

O `codex-orchestrator` hoje instala apenas o perfil Codex (agentes TOML +
`sol-orchestrator` em `~/.agents/skills`). As skills `pass-ui-design` e
`pass-ui-review` vivem só em `~/.codex/skills` e apontam para o checkout
`C:/dev/pass/business` e para referências externas. O catálogo interno
`https://ui.pass.business/` (PASS UI — Design System) expõe componentes reais
(List/DataList, Table, Pagination, Toolbar, Header, Sidebar, Modal e variantes,
Switcher) com código, variantes e API. O usuário quer:

1. Uma versão Claude Code do `sol-orchestrator`.
2. `pass-ui-design` e `pass-ui-review` reescritas com `ui.pass.business` como
   padrão de componentes, referências externas de front e composição com
   `frontend-design` + `21st` + `impeccable` + protótipo Claude (Artifact).
3. Tudo versionado no repo e sincronizado com Claude e Codex.

## 2. Decisões aprovadas

| Decisão | Escolha |
| --- | --- |
| Camada estética | `frontend-design` + `21st` + `impeccable` + protótipo Artifact |
| Local | Repo como fonte; instala em `~/.claude`; atualiza `pass-ui-*` em `~/.codex/skills` |
| Modelos | Matriz completa: Opus nos papéis críticos; Sonnet nos operacionais; Haiku no utilitário |
| Rigor PASS | Por camadas: app/operacional obrigatório; landing/apresentação com base PASS + externos |
| Estrutura | Três skills com papéis claros + prova visual |

## 3. Objetivos

- Instalar, a partir do repo, 12 agentes Claude + 3 skills.
- Fazer o `frontend-designer` orquestrar `pass-ui-design` como pipeline
  obrigatório em trabalho PASS.
- Fazer `pass-ui-review` validar render real, conformidade PASS e paridade com
  o protótipo aprovado.
- Manter o perfil Codex existente funcionando; `pass-ui-*` melhoradas também
  valem para Codex (mesmo `SKILL.md`).
- Instalador idempotente, com backup e modo de teste em diretório temporário.

## 4. Não-objetivos

- Não alterar comportamento de `setup.ps1`/`setup.sh` do Codex.
- Não publicar registry nem CLI do PASS UI.
- Não editar o checkout `C:/dev/pass/business`.
- Não commitar, dar push ou abrir PR.
- Não prometer limite de concorrência ou effort por spawn no Claude Code.

## 5. Estrutura no repo

```text
profiles/claude/
  agents/
    explorer.md
    researcher.md
    implementer.md
    worker.md
    tester.md
    debugger.md
    reviewer.md
    architect.md
    frontend-designer.md
    visual-qa.md
    security-reviewer.md
    utility-worker.md
  skills/
    sol-orchestrator/
      SKILL.md
    pass-ui-design/
      SKILL.md
      references/
        business.md
        catalogo.md
        catalogo-pass-ui.md
        prototype.md
    pass-ui-review/
      SKILL.md
      references/
        verification.md
        pass-conformance.md
setup-claude.ps1
```

O `setup-claude.ps1` copia:

- `profiles/claude/agents/*.md` → `$HOME/.claude/agents/`
- `profiles/claude/skills/*` → `$HOME/.claude/skills/`
- `prototype-pass-ui`? Não: as references viajam junto com a skill.
- `pass-ui-design` e `pass-ui-review` → também `$HOME/.codex/skills/`

Regras do instalador:

- `-TargetRoot <dir>` opcional para teste isolado.
- Backup `<arquivo>.bak-<timestamp>` antes de sobrescrever.
- Não apaga agentes/skills fora do escopo.
- Relatório final com arquivos copiados e backups.
- Falha com mensagem clara se o perfil não existir.

## 6. Matriz de papéis (Claude)

| Agente | Modelo | Ferramentas | Papel |
| --- | --- | --- | --- |
| explorer | sonnet | Read, Grep, Glob, Bash | Evidência read-only, sem edição |
| researcher | sonnet | Read, Grep, Glob, Bash, WebFetch, WebSearch | Docs/versões/APIs |
| implementer | opus | Read, Write, Edit, Bash, Grep, Glob | Implementação limitada |
| worker | opus | idem implementer | Alias de compatibilidade |
| tester | sonnet | Read, Write, Edit, Bash, Grep, Glob | Testes e reprodução |
| debugger | opus | Read, Write, Edit, Bash, Grep, Glob | Causa raiz e correção limitada |
| reviewer | opus | Read, Grep, Glob, Bash | Review read-only do diff |
| architect | opus | Read, Grep, Glob, Bash | Decisão estrutural read-only |
| frontend-designer | opus | Read, Write, Edit, Bash, Grep, Glob, Skill, Playwright | Design/implementação de UI + pass-ui-design |
| visual-qa | sonnet | Read, Grep, Glob, Bash, Skill, Playwright | QA visual em render real + pass-ui-review |
| security-reviewer | opus | Read, Grep, Glob, Bash | Trust boundaries read-only |
| utility-worker | haiku | Read, Write, Edit, Bash | Edições mecânicas |

Notas:

- Sem `escalation`/Astra: caso excepcional vai para `architect` (Opus) ou
  decisão do usuário.
- Read-only é por conjunto de ferramentas + instrução. `Bash` é permitido
  apenas para comandos de leitura (`git diff`, `rg`, `cat`), nunca escrita.
- `Skill` permite ao designer carregar `pass-ui-design` e ao QA carregar
  `pass-ui-review`.
- Playwright via MCP (`mcp__playwright__*`) nos papéis que precisam de browser.
- Modelo fixo no frontmatter; sem override por spawn e sem effort configurável.

## 7. sol-orchestrator (edição Claude)

Mantém o espírito do original:

- Root decide, decompõe, integra e verifica; delega trabalho limitado.
- Gate de delegação: trivial fica no root; delega quando exploração,
  implementação ou verificação independente agrega.
- Contrato de delegação: objetivo, escopo, contexto mínimo, restrições,
  entregável e critérios de aceite; escritores recebem arquivos exatos.
- Concorrência: 1–3 filhos, só para frentes independentes; nunca dois
  escritores nos mesmos arquivos.
- Gate de frontend: `frontend-designer` (Opus) obrigatório em UI material;
  `frontend-designer` invoca `pass-ui-design`; `visual-qa` valida render real
  em desktop/tablet/mobile; `pass-ui-review` fecha a conformidade; review
  técnico separado no diff estável.
- Retry: uma correção com evidência concreta; depois `debugger` ou `architect`.
- Bloqueios operacionais (auth, permissão, modelo indisponível) não viram
  escalada de modelo.
- Gate de conclusão: diff final, testes/checks, evidência visual, riscos.
- Sem commit/push sem autorização.

Diferenças explícitas em relação ao Codex:

- Não há `sandbox_mode`, `max_concurrent_threads_per_session`, `effort` nem
  Astra; essas seções são substituídas por instruções e pela matriz acima.
- O root não escolhe o próprio modelo; a skill não promete isso.
- A skill não simula delegação: exige spawn real e IDs/resultados reais.

## 8. pass-ui-design (reescrita)

Frontmatter (pt-BR) com gatilhos para: telas novas/redesign/componentes/
microinterações da PassConnect Business, uso do catálogo PASS e composição
com referências externas + protótipo.

Pipeline:

1. **Tarefa e evidência**
   - Quem usa, decisão, dado que prova, ação principal.
   - Ler `AGENTS.md`, `DESIGN.md`, `PRODUCT.md`, `globals.css`,
     `src/components/ui/`, rota análoga em `C:/dev/pass/business`.
2. **Catálogo primeiro**
   - Abrir `ui.pass.business`; mapear cada necessidade para componente real
     (List/DataList, Table, Pagination, Toolbar, Header, Sidebar, Modal e
     variantes, Switcher). Registrar componente, variante e props.
   - Lacuna vira decisão documentada: primitiva PASS mais próxima ou
     justificativa para exceção.
3. **Direção e referências**
   - Carregar `frontend-design` para direção estética.
   - Pesquisar por problema no `catalogo.md` (links externos).
   - Usar `21st` para busca de componentes/inspiração quando útil.
   - Código externo só entra após checar fonte, licença, dependências e
     arquivos que o registry alteraria; adaptar a tokens/PASS.
4. **Protótipo Claude**
   - Em mudança material/nova, gerar Artifact interativo com `artifact-design`
     usando a linguagem PASS + referências escolhidas.
   - Apresentar rota/tela, estados, interação e o que veio de onde.
   - Aprovação antes de implementar. Fallback: protótipo HTML local + screenshot.
5. **Implementar**
   - Componentes PASS primeiro; primitivas e tokens existentes.
   - Estados: loading, vazio, erro recuperável, pendência, confirmação.
   - Responsivo (largura estreita), teclado, foco, redução de movimento,
     claro/escuro/paleta alternativa, i18n via Pass Editor.
6. **Handoff**
   - Encaminhar para `pass-ui-review` com a lista de decisões e evidências.

Regra de camadas:

- App/operacional (`business`): componente PASS obrigatório; exceção só com
  justificativa e lacuna registrada.
- Landing/apresentação: base visual PASS; externos e 21st permitidos em hero,
  destaque e movimento.

Contrato de saída:

```text
Tarefa → decisão → dado → ação
Componente PASS (variante/props) por área da tela
Referências usadas (link → padrão → onde entra)
Lacunas e exceções justificadas
Estados cobertos
Protótipo (link/arquivo) e aprovação
```

## 9. pass-ui-review (reescrita)

- Evidência no nível certo: screenshot, código, navegador; registrar rota,
  viewport, tema, locale e estado.
- Conformidade PASS (`pass-conformance.md`): componente do catálogo correto,
  variante/props, tokens, densidade, contagem/estados, i18n.
- Matriz de verificação existente (`verification.md`) para busca/filtros,
  incremental, checkout/aprovação, formulários, camadas, tema/idioma,
  movimento/espera.
- Acessibilidade (WAI-ARIA APG), teclado, contraste, foco, toque.
- Paridade com o protótipo aprovado: o que mudou, o que regrediu.
- `impeccable` como lente de polimento/auditoria; achados estéticos como
  sugestão, não bloqueio.
- Saída por severidade: rota/arquivo, condição de reprodução, impacto,
  correção esperada. "Validado" só para o que foi efetivamente visto.

## 10. References

- `pass-ui-design/references/catalogo-pass-ui.md`
  - Inventário do catálogo em 2026-12-11 (seções, componentes, docs).
  - Navegação é SPA sem deep link observado; usar busca ⌘K/nav; copiar código
    em View Code/Usage; CLI marcado "em breve".
  - Instrução para reconferir o catálogo ao vivo antes de decisões.
- `pass-ui-design/references/prototype.md`
  - Quando prototipar, como usar `artifact-design`, o que mostrar, gate de
    aprovação, fallback local e checklist de paridade para o review.
- `pass-ui-design/references/business.md`
  - Atualizado: catálogo como fonte canônica; mapa componente→catálogo; paths
    locais; tokens; decisões.
- `pass-ui-design/references/catalogo.md`
  - Links externos completos (Dribbble, React Bits, Eldora, ReUI, Cult UI,
    Morphicons, Libraries.dev, Fluid Functionalism, crd-ui, Interior, Beautiful
    UI, Shoogle/Evil Charts) + fontes complementares já existentes.
- `pass-ui-review/references/pass-conformance.md`
  - Checklist objetivo de uso do catálogo/tokens/estados.
- `pass-ui-review/references/verification.md`
  - Matriz existente + linhas de conformidade PASS e paridade de protótipo.

## 11. Fluxo de trabalho

```text
Root (Claude Code)
  ├─ explorer / researcher        (evidência)
  ├─ architect                    (decisão estrutural, se preciso)
  ├─ implementer                  (código limitado)
  ├─ frontend-designer ──► pass-ui-design
  │      ├─ frontend-design       (direção)
  │      ├─ ui.pass.business      (componentes)
  │      ├─ 21st                  (inspiração/componentes)
  │      ├─ Artifact protótipo     (aprovação)
  │      └─ implementação
  ├─ visual-qa ──► pass-ui-review  (render real)
  ├─ reviewer / security-reviewer (diff estável)
  └─ root: verificação final
```

## 12. Tratamento de erro e gates

- Spawn falhou: declarar fallback root-only; nunca fingir delegação.
- Browser indisponível: gate visual bloqueado; não fabricar evidência.
- Protótipo não aprovado: não implementar; ajustar ou pedir decisão.
- Componente PASS ausente: documentar lacuna + decisão; não inventar API.
- Modelo indisponível: reportar erro real; não substituir silenciosamente.
- Review aponta defeito material: uma correção com evidência; depois debugger.

## 13. Verificação

1. Frontmatter dos 12 agentes e das 3 skills parseia; nomes únicos.
2. `setup-claude.ps1 -TargetRoot <temp>` copia tudo sem tocar no HOME real;
   segunda execução é idempotente.
3. Nenhuma referência interna quebrada (links para `references/*.md`).
4. Nenhum conflito com agentes existentes além dos backups.
5. Smoke manual: root spawna `explorer` e `reviewer`; UI mostra os modelos
   Opus/Sonnet; `pass-ui-design` carrega no `frontend-designer`.
6. `pass-ui-review` encontra os arquivos de referência e a matriz.

## 14. Riscos e pontos abertos

- O ambiente atual roda um provider customizado (`deepseek-v4-flash[1m]`);
  aliases `opus`/`sonnet`/`haiku` podem não resolver. Verificar no smoke e
  reportar; se não resolver, usar IDs completos suportados pelo provider.
- Subagentes podem não herdar o contexto de skills do root; por isso o
  `frontend-designer` tem a ferramenta `Skill` e a instrução explícita.
- O catálogo PASS é SPA sem deep links; a skill depende de navegação ao vivo
  e do código local.
- Artifact exige acesso a artifacts; fallback HTML local previsto.
- Sem cap de concorrência real: a regra de 1–3 filhos é instrução.

## 15. Rollout

1. Escrever o spec (este arquivo) e revisar.
2. Plano de implementação.
3. Implementar `profiles/claude`, instalador e references.
4. Instalar e rodar verificação.
5. Usuário valida em uma tarefa PASS real.
6. Opcional: atualizar `README.md`/`AGENTS.md` do repo com a edição Claude.
