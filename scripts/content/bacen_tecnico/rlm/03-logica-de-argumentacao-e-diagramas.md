# 03. Lógica de argumentação e diagramas
@ RLM 3. Lógica de argumentação: premissas, conclusões, validade de argumentos e diagramas lógicos.

## Argumento válido
Argumento é um conjunto de premissas seguido de uma conclusão. É válido quando a conclusão é obrigatória se as premissas forem verdadeiras. A validade olha a forma, e não se as frases são verdadeiras na vida real.

## Formas que valem e formas que enganam
Valem:
• se p, então q; p; logo q;
• se p, então q; não q; logo não p;
• p ou q; não p; logo q;
• se p, então q; se q, então r; logo se p, então r.

Não valem:
• se p, então q; q; logo p;
• se p, então q; não p; logo não q.

## Diagramas lógicos
• Todo A é B: o círculo A fica dentro do B.
• Nenhum A é B: círculos separados.
• Algum A é B: círculos com parte comum.

Desenhe as premissas de todas as maneiras possíveis. Se em algum desenho a conclusão falha, o argumento não é válido. Exemplo: de “todo técnico é servidor” e “algum servidor é fiscal” não se conclui que algum técnico é fiscal.

## Roteiro
1. Procure a premissa simples (um fato).
2. Leve esse fato às condicionais, na ida (p dá q) ou na volta (não q dá não p).
3. Marque o que ficou sem informação. A FGV põe entre as opções uma conclusão que parece boa, mas não é obrigatória.

## Questões
Q: Considere as premissas: “Se o lacre está rompido, então o malote é devolvido” e “O malote não foi devolvido”. A conclusão que torna o argumento válido é
- Se o malote é devolvido, o lacre está rompido. :: É a recíproca, que não decorre da premissa.
+ O lacre não está rompido. :: Não ocorreu a consequência, logo não ocorreu a condição.
- Nada se pode concluir sobre o lacre. :: A volta pela contrapositiva define o lacre.
- O lacre está rompido. :: Se estivesse, o malote teria sido devolvido.
- O malote chegou no prazo. :: As premissas nada dizem sobre prazo.
E: Se p, então q. Não q. Logo, não p.

Q: Todo analista do setor fala inglês. Alguns que falam inglês no setor falam francês. É correto concluir que
- algum analista fala francês. :: Os que falam francês podem não ser analistas.
- nenhum analista fala francês. :: Também não é obrigatório: pode haver algum.
+ quem não fala inglês no setor não é analista. :: É a contrapositiva de “todo analista fala inglês”.
- todos que falam francês são analistas. :: Nenhuma premissa sustenta isso.
- quem fala inglês no setor é analista. :: Inverte o “todo”.
E: “Todo A é B” garante que quem não é B também não é A, sem inverter.

Q: Sabe-se que: se Caio está de férias, Dora assina o ponto; se Dora assina o ponto, Elias não fecha a sala; Elias fechou a sala. Logo,
- Caio não está de férias e Dora assinou o ponto. :: Se Dora tivesse assinado, Elias não fecharia.
+ Caio não está de férias e Dora não assinou o ponto. :: Elias fechou, então Dora não assinou. Sem isso, Caio não está de férias.
- Caio está de férias e Dora assinou o ponto. :: Nesse caso, Elias não teria fechado a sala.
- Caio está de férias e Dora não assinou o ponto. :: As férias de Caio obrigariam Dora a assinar.
- Dora não assinou o ponto, e nada se sabe de Caio. :: A primeira condicional, na volta, define Caio.
E: Comece pelo fato e volte pela cadeia.

Q: Avalie os argumentos.\nI. Se chove, o trânsito para. Choveu. Logo, o trânsito parou.\nII. Se chove, o trânsito para. O trânsito parou. Logo, choveu.\nIII. Chove ou faz sol. Não choveu. Logo, fez sol.\nSão válidos os argumentos
- I, apenas. :: O III também é válido.
- I e II, apenas. :: No II, o trânsito pode ter parado por outro motivo.
+ I e III, apenas. :: I segue a condicional na ida, e III elimina uma parte do “ou”.
- I, II e III. :: O II é a falácia de afirmar o consequente.
- II e III, apenas. :: O II conclui a causa a partir da consequência, o que não vale.
E: Confirmar a consequência não prova a condição.

Q: “Nenhum estagiário tem acesso ao cofre. Alguns moradores do prédio têm acesso ao cofre.” Dessas premissas, conclui-se que
- alguns estagiários moram no prédio. :: É possível, mas não obrigatório.
- todos os que têm acesso moram no prédio. :: “Alguns moradores têm acesso” não limita os demais.
- alguns estagiários não moram no prédio. :: As premissas não dizem onde moram os estagiários.
+ alguns moradores do prédio não são estagiários. :: Quem tem acesso não é estagiário, e há moradores com acesso.
- nenhum morador do prédio é estagiário. :: Pode haver moradores sem acesso que são estagiários.
E: O elemento comum entre “algum” e “nenhum” gera uma conclusão com “algum não”.

Q: Um argumento tem as premissas “Todo peixe voa” e “A sardinha é um peixe” e a conclusão “A sardinha voa”. Sobre ele, é correto afirmar que
- é válido, pois a conclusão é verdadeira. :: A sardinha não voa. O argumento vale pela forma.
- só seria válido com três premissas. :: Não há número mínimo de três premissas.
- é inválido, porque uma premissa é falsa. :: Premissa falsa não torna a forma inválida.
+ é válido, embora uma premissa seja falsa. :: A conclusão é obrigatória se as premissas forem aceitas.
- é inválido, porque a conclusão é falsa. :: A validade depende da forma, e não do fato real.
E: Validade é da forma. Verdade é do conteúdo.

## Flashcards
F: Quando um argumento é válido?
V: Quando a conclusão é obrigatória se todas as premissas forem verdadeiras.
F: Se p, então q; q. Pode concluir p?
V: Não. A consequência pode ter outra causa.
F: Se p, então q; não q. O que se conclui?
V: Não p.
F: Todo A é B. Quem não é B…
V: Não é A.
F: Premissa falsa torna o argumento inválido?
V: Não. A validade depende da forma.
