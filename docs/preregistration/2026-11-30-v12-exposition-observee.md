# Pré-enregistrement v12 : le tableau de bord avec l'exposition observée (30 novembre 2026)

Écrit et poussé avant tout calcul. L'ordre des commits fait foi.

## Question
Le verdict du tableau de bord (v8 à v10) dépend-il de la façon de mesurer l'exposition à l'IA ?
Jusqu'ici, « exposés » vient de l'indice de l'OIT (ce que l'IA *pourrait* faire). La v12 refait
les mêmes calculs avec l'**exposition observée** d'Anthropic (Massenkoff et McCrory, mars 2026 :
ce que Claude fait *réellement* au travail), déjà convertie dans les 86 familles (champ
`measures.usage`, rang centile).

## Méthode (rien d'autre ne change)
- **Partage** : « exposés » = familles au-dessus de la médiane d'exposition observée, pondérée par
  l'emploi (même règle `exposed_split`).
- **Signaux** : S1 (offres) et S2 (demandeurs), mêmes séries, même départ 2022T4, même pente.
- **Bruit** : même placebo (1 000 partages aléatoires, graine 0) ; il ne dépend pas de la mesure.
- **Trajectoires attendues** : recalculées avec le nouveau partage (même `scenario_gap`).
- **Verdict par signal** : même règle (`verdict`).
- S3, S4 et le PIB ne dépendent pas de la mesure : inchangés.

## Règle de lecture (affichée telle quelle)
Pour S1 et S2, on compare le verdict OIT et le verdict « observée » :
- même verdict sur les deux signaux → **« Les deux mesures d'exposition concordent »** ;
- sinon → **« Les mesures divergent »**, en affichant les deux verdicts.

Le verdict principal du site reste celui de l'OIT (règle v10). La v12 est une **vérification de
robustesse**, pas un remplacement : on ne change pas de mesure après avoir vu le résultat.

## Limites déclarées
- L'exposition observée vient d'usages américains de Claude, un seul outil d'IA.
- Elle est convertie des métiers américains (SOC) aux familles françaises via ISCO et PCS :
  chaque passage ajoute du flou.
- Les deux mesures sont très corrélées (Spearman 0,85 entre familles) : la concordance est
  attendue, une divergence serait donc un signal à regarder.
