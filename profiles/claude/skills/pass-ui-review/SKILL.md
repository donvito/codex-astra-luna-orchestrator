---
name: pass-ui-review
description: Revisa e verifica telas, interações e diffs de frontend da PassConnect Business. Use para auditoria visual, QA de UI, avaliação de screenshots ou validação em navegador. Exige evidência renderizada, conformidade com ui.pass.business, acessibilidade e paridade com o protótipo aprovado.
---

# Revisar a interface da Business

Comece pela ação que o agente precisa concluir e pela área que mudou. Nomeie a
vertical e a entidade conforme a evidência disponível. Em buscas de vertical
desconhecida, confira a correspondência entre o resultado selecionado e o
detalhe aberto. Leia o `AGENTS.md` do checkout, `DESIGN.md`, `PRODUCT.md` e a
tela análoga. Consulte `.21st/design.json` quando houver uma decisão relevante
para esse fluxo. Use o componente e o runtime atuais para confirmar o que a
documentação descreve.

## Evidência no nível certo

1. **Screenshot** mostra composição, concentração de informação, contraste
   aparente, cortes e o estado capturado. Se o print foi apenas mencionado,
   trate a descrição como o único material disponível.
2. **Código** permite verificar contratos, componentes, tokens, chaves, ordem
   semântica e condições de estado. Comportamento que depende do navegador fica
   pendente até ser exercitado.
3. **Navegador** permite provar que a ação funciona na rota real. Use o
   navegador integrado e, se precisar iniciar o app, o terminal integrado da
   conversa. Registre rota, viewport, tema, locale e estado quando forem
   relevantes. Use dados locais ou sintéticos se o teste envolver reserva,
   aprovação ou cobrança.

## Conformidade PASS

Leia [pass-conformance.md](references/pass-conformance.md). Verifique:

- o componente correto do catálogo `ui.pass.business` e a variante/props
- os tokens e o tema do checkout
- densidade, hierarquia e alinhamento com a Mesa de reservas
- contagem, filtros, ordenação, seleção e posição
- loading, vazio, erro recuperável, pendência e confirmação
- i18n e chaves do Pass Editor
- acessibilidade e teclado

## Revisão prática

- Comece pela ação principal, suas consequências e os riscos de exibir preço,
  disponibilidade, política, aprovação ou confirmação incorretos. Em seguida
  revise hierarquia, alinhamento, densidade, cortes e consistência com a Mesa
  de reservas.
- Verifique uma jornada real antes de concluir. Compare a mesma rota, dados,
  tema, locale e largura ao avaliar antes e depois. Poste evidência visual
  quando ela ajudar a julgar a mudança.
- Use a [matriz de verificação](references/verification.md). Priorize uma
  janela estreita, teclado e o estado assíncrono de maior risco quando o tempo
  for curto.
- Se o ambiente estiver indisponível, complete o que a evidência permite e
  descreva o passo bloqueado e o critério esperado. Quando houver apenas um
  print, entregue observações visuais e uma lista enxuta de checagens
  pendentes.
- Use a skill `impeccable` como lente de polimento e auditoria visual. Achados
  estéticos são sugestões, não bloqueios.

## Paridade com o protótipo

Se houve protótipo aprovado, compare a implementação com ele. Liste o que foi
preservado, o que regrediu, desvios aprovados e estados ausentes. O protótipo
prova a direção; o navegador prova o comportamento.

## Saída

Reporte achados verificáveis por impacto, com rota ou arquivo, condição para
observar o problema e correção esperada. Identifique escolhas estéticas como
sugestões. Informe os testes executados e o que falta verificar. Use
"validado" apenas para a ação, estado e configuração efetivamente vistos.
