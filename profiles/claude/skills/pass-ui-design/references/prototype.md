# Protótipo e prova visual

## Quando prototipar

- tela nova
- redesign
- mudança material de interação ou de identidade visual
- fluxo com estados assíncronos de alto risco (preço, disponibilidade,
  aprovação, cobrança)

Não prototipe alterações pontuais já definidas; nelas, siga o padrão local e
faça a pesquisa proporcional.

## Como

1. Invoque a skill `artifact-design`.
2. Construa um Artifact autocontido e interativo, com a linguagem visual PASS e
   as referências escolhidas.
3. Use conteúdo real ou representativo — não lorem ipsum. Inclua a densidade
   real da tela.
4. Represente desktop e largura estreita na mesma entrega ou em variantes
   separadas.
5. Inclua os estados que mudam a decisão: loading, vazio, erro recuperável,
   pendência e confirmação.
6. Se o Artifact não estiver disponível, construa um protótipo HTML local e
   capture uma screenshot; declare a limitação.

## O que apresentar

```text
Rota/tela e usuário
Ação principal e decisão que ela suporta
Estrutura e hierarquia
Componente PASS por área (variante/props)
Referências usadas (link → padrão → onde entra)
Estados cobertos
Decisões abertas
```

## Gate de aprovação

O root apresenta o protótipo e espera aprovação explícita do usuário antes de
implementar. Registre a data da aprovação e as mudanças pedidas. Sem
aprovação, não implemente.

## Paridade

`pass-ui-review` compara a tela implementada com o protótipo aprovado e lista:

- o que foi preservado
- o que regrediu
- desvios aprovados
- estados ausentes na implementação

O protótipo não substitui a verificação no navegador: ele prova a direção, não
o comportamento real.
