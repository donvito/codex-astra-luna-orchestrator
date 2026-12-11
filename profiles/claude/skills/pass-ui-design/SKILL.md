---
name: pass-ui-design
description: Pesquisa referências e desenha ou implementa interfaces da PassConnect Business. Use para telas novas, redesign, composição, componentes ou microinterações. Exige o catálogo ui.pass.business como fonte de componentes, referências externas para composição/movimento, frontend-design para direção, 21st para busca, impeccable para polimento e protótipo Artifact antes de mudanças materiais.
---

# Desenhar interfaces para a Business

Use referências externas para tomar decisões de design que ajudem o agente de
viagem a entender a tela, comparar opções e agir. Mantenha a identidade da
**Mesa de reservas** e componha com os elementos que a Business já oferece.

O `ui.pass.business` é a fonte canônica de componentes. O checkout local
`C:/dev/pass/business` é a fonte da implementação atual. Quando os dois
divergirem, trate o código local como vigente e registre a divergência.

## Pipeline

1. **Defina a tarefa e a evidência.** Identifique quem usa a tela, a decisão
   que precisa tomar, o dado que prova essa decisão e a ação principal. Leia
   `AGENTS.md`, `DESIGN.md`, `PRODUCT.md`, `globals.css`,
   `src/components/ui/` e a rota análoga em `C:/dev/pass/business`. Leia
   [business.md](references/business.md) para localizar os padrões reais.

2. **Catálogo primeiro.** Abra `https://ui.pass.business/` e mapeie cada
   necessidade para um componente real: List/DataList, Table, Pagination,
   Toolbar, Header, Sidebar, Modal e variantes, Switcher. Registre componente,
   variante, props e o arquivo local que o implementa. Leia
   [catalogo-pass-ui.md](references/catalogo-pass-ui.md).
   Se o componente não existir, documente a lacuna e escolha a primitiva PASS
   mais próxima; nunca invente uma API nem copie às cegas um componente
   externo.

3. **Direção e referências.** Invoque a skill `frontend-design` para a direção
   estética e para evitar layout genérico. Pesquise pelo problema em
   [catalogo.md](references/catalogo.md). Use a skill `21st` para buscar
   componentes, seções e inspiração quando isso acelerar a decisão. Código
   externo só entra depois de checar fonte, licença, dependências e os
   arquivos que o registry alteraria; adapte comportamento e aparência aos
   tokens e contratos da Business.

4. **Protótipo.** Em tela nova, redesign ou mudança material de interação,
   construa um Artifact interativo com a skill `artifact-design`, usando a
   linguagem PASS e as referências escolhidas. Leia
   [prototype.md](references/prototype.md). Apresente rota/tela, ação
   principal, estados, interação e a procedência de cada padrão. Não
   implemente antes da aprovação explícita do usuário. Se o Artifact não
   estiver disponível, use um protótipo HTML local e uma captura de tela,
   declarando a limitação.

5. **Implemente.** Use primeiro os componentes e variantes do catálogo, depois
   as primitivas e tokens existentes. Cubra loading, vazio, erro recuperável,
   pendência e confirmação. Verifique largura estreita, teclado, foco,
   contraste, redução de movimento, tema claro/escuro/paleta alternativa e
   i18n via Pass Editor. Em tarefas repetidas, prefira transições discretas e
   interrompíveis; use movimento para indicar origem, destino ou mudança de
   estado.

6. **Entregue para revisão.** Chame `pass-ui-review` com a lista de decisões,
   componentes usados, referências, lacunas e evidências.

## Regra de camadas

- **App/operacional (Business):** componente PASS é obrigatório. Exceção só
  com justificativa registrada e lacuna documentada.
- **Landing/apresentação:** a base visual PASS continua valendo; referências
  externas e 21st são permitidos em hero, destaque e movimento, desde que
  tokens, tipografia e identidade não virem colagem.

## Contrato de saída

```text
Tarefa → decisão → dado → ação principal
Componente PASS (variante/props) por área da tela
Referências usadas (link → padrão observado → onde entra)
Lacunas e exceções justificadas
Estados cobertos
Protótipo (link/arquivo) e status de aprovação
```

## Quando não implementar

Se o pedido for de ideias, entregue uma direção concreta com a estrutura da
tela, a interação principal, os estados relevantes e as referências aplicadas.
Para alterações pontuais já definidas, siga o padrão local da tela e faça a
pesquisa proporcional ao que ainda precisa ser decidido.
