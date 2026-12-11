# Matriz de verificação da Business

Use as linhas que a mudança afeta. Numa revisão rápida, faça primeiro a jornada
principal e a falha de maior consequência.

| Fluxo | Como verificar |
| --- | --- |
| Busca, tabela e filtros | Aplique e remova um filtro. Confira se contagem, ordenação e resultados acompanham a seleção. Abra o detalhe, feche com Escape quando for sobreposição e confirme retorno do foco, filtros, posição da lista e item correto. Use dados longos e o maior volume representativo disponível. |
| Busca incremental | Simule retorno inicial e parcial, conclusão, vazio com filtros, falha parcial ou interrupção conforme o contrato. Observe se o layout fica estável, a seleção é preservada por identidade e a mensagem reflete o progresso confirmado. Confira o caminho de nova tentativa quando existir. |
| Checkout, cotação e aprovação | Exercite a transição feliz e uma falha de alto impacto em ambiente de teste. Confira valores e moeda com o dado de origem, indisponibilidade e totais ainda pendentes. Valide o resumo com a seleção efetiva, o bloqueio de envio duplicado e a autoridade da confirmação. |
| Formulários | Submeta dados inválidos e confirme que valores válidos persistem, os erros orientam a correção e um usuário de teclado encontra o campo. Confira labels, mensagens, foco e salvamento persistido quando fizer parte do pedido. |
| Camadas e controles | Navegue por Tab e Shift+Tab. Em menus, comboboxes e diálogos, confira teclas aplicáveis, foco inicial, Escape e retorno ao gatilho. Teste toque e cheque oclusão por cabeçalhos ou rodapés fixos. [WAI-ARIA APG](https://www.w3.org/WAI/ARIA/apg/patterns/) |
| Tema, tamanho e idioma | Veja desktop e largura estreita conforme os breakpoints da tela. Revise claro, escuro e uma paleta alternativa quando a mudança afetar cores. Verifique contraste, zoom ou texto longo, moeda, datas, plural e nomes acessíveis. Confira as chaves carregadas no runtime e reporte publicação dos catálogos Pass Editor como verificação própria. |
| Movimento e espera | Compare uma resposta imediata com uma lenta ou interrompida. Confira estabilidade geométrica, possibilidade de acionar o próximo passo, redução de movimento e feedback de erro ou conclusão. Confirme estado sem depender só de cor ou animação. [Web Interface Guidelines](https://vercel.com/design/guidelines) |
| Conformidade PASS | Confirme o componente do catálogo, a variante e os tokens no código; compare com a página do `ui.pass.business` e com a rota análoga. Registre divergências entre catálogo e checkout. Use [pass-conformance.md](pass-conformance.md) para a lista completa. |
