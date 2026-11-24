# Pré-enregistrement v7 : effectif d'un métier seul (23 novembre 2026)

## Question
Combien de personnes exercent un métier précis du ROME 4.0 (ex. « Data engineer ») en France ?
Aucune source publique ne compte les métiers un par un.

## Méthode, par ordre de préférence
1. **Registre officiel** (ordres, DREES…) : chiffre du registre, déjà en place (v6).
2. **Groupe officiel le plus fin** : recensement 2022 (311 professions PCS 2020, Insee),
   réparti entre les 341 familles fines de la Dares avec les probabilités de la table de passage
   PCS 2020 → FAP 2021. Chaque fiche est rattachée au groupe le plus fréquent parmi ses intitulés.
3. **Métier seul (estimation)** : effectif du groupe × part du métier dans les offres d'emploi
   actives France Travail du même groupe (API Offres d'emploi v2, comptage par code ROME).
   Marge annoncée : ÷ 2 à × 2, bornée par l'effectif du groupe. Pas d'estimation si le groupe a
   moins de 30 offres ou si le métier n'en a aucune.

## Test fixé avant de voir les offres
Sur les professions à registre qui partagent un groupe fin avec d'autres métiers, on compare
l'estimation (3) au chiffre du registre.
- Réussite : au moins 70 % des registres tombent dans la fourchette ÷ 2 à × 2.
- Sinon : la marge est élargie au plus petit facteur qui atteint 70 %, et ce facteur est affiché.
- Si moins de 5 professions sont testables, la marge reste « non vérifiée » sur le site.

## Limites connues
- Les offres surreprésentent les métiers qui recrutent ou qui tournent beaucoup.
- LinkedIn : pas de données ouvertes, collecte automatique interdite. Non utilisé.
- Pas de courbe pour le métier seul : seuls les groupes ont une série annuelle (Dares).

## Addendum avant calcul (23 novembre 2026, soir)
- Source des offres trouvée : extraits de l'API « Marché du travail » de France Travail déposés sur
  Zenodo (DOI 10.5281/zenodo.24139436, Licence Ouverte 2.0), France entière, codes ROME 4.0,
  période 2026T1. Indicateur retenu : **toutes offres, cumul 12 mois** (TOFF-CUMUL12MOIS).
- Variante notée à part, sans choix a posteriori : part dans les **demandeurs d'emploi**
  (catégories ABC). Elle ne sera affichée que si elle passe le même test et que les offres échouent.
- Professions testables : registre qui correspond à **une seule** fiche ROME (on exclut médecins,
  infirmiers et psychologues, éclatés sur plusieurs fiches). Comparaison au chiffre du registre de
  l'année la plus proche de 2022 (année du recensement).

## Addendum 2 (avant le nouveau calcul)
- L'API donne tout l'historique trimestriel par code ROME 4.0 (2021T1 → 2026T2). Le chiffre
  « métier seul » passe au dernier trimestre disponible (2026T2), même indicateur, même règle de
  test, même marge. Le résultat 2026T1 reste noté dans les résultats pour comparaison.
- Nouveau bloc descriptif « marché du travail du métier » : offres sur 12 mois, demandeurs
  d'emploi ABC et part des offres du groupe, en fin d'année et au dernier trimestre. Aucune
  projection n'en est tirée : la série est courte (5 ans) et traverse le passage au ROME 4.0.
