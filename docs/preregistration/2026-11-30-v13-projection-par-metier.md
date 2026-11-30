# Pré-enregistrement v13 : une courbe et des projections pour chaque métier (30 novembre 2026)

Écrit et poussé avant tout calcul. L'ordre des commits fait foi.

## 1. Projection d'un métier
Point de départ : l'estimation actuelle du métier (`estimate.mid`, dernier trimestre France
Travail, année `a0`). Pour chaque scénario affiché `s` de sa famille `F` :

    métier_s(a) = estimate.mid × F_s(a) / F_s(a0) × exp(b × D(a − a0))

- `F_s(a) / F_s(a0)` : le métier suit sa famille dans le scénario, à partir d'aujourd'hui.
- `b` : dynamique propre du métier = pente annuelle de log(métier / famille) sur les années
  où les deux existent (série `history` du métier, au plus les 4 dernières années).
  Bornée à ±0,25 par an.
- `D(h) = φ (1 − φ^h) / (1 − φ)`, avec **φ = 0,8** : la dynamique propre s'amortit
  (effet total plafonné à 4 ans de pente).
- Projection jusqu'en 2035. Fourchette affichée : celle de l'estimation actuelle (÷2, ×2)
  n'est pas propagée ; la courbe porte la mention « ordre de grandeur ».

## 2. Test sur le passé (décide si `b` est gardé)
Données : Dares « Dynamique de l'emploi » 2004-2024, groupes fins (5 caractères) dans leur
famille (3 caractères), mêmes fichiers que le site.

Pour chaque groupe et chaque année de départ `t` de 2007 à 2019, horizon 5 ans, avec la
**vraie** évolution de la famille (on teste seulement la part du groupe) :
- **M0 (suit sa famille)** : part(t) × famille(t+5) ;
- **M1 (dynamique amortie)** : M0 × exp(b × D(5)), `b` = pente de log(part) sur t−3…t,
  bornée à ±0,25, φ = 0,8.

Erreur = |log(prévu / observé)|. Groupes de moins de 5 000 personnes exclus (bruit d'enquête).

**Règle** : M1 est gardé si son erreur médiane est **plus faible** que celle de M0 sur
l'ensemble des cas. Sinon, le site affiche M0 (`b = 0`) et le dit.

## 3. Courbe affichée par métier
- Passé : effectif estimé du métier chaque année disponible ; offres d'emploi et demandeurs du
  métier **trimestre par trimestre** jusqu'au dernier trimestre publié par France Travail.
- Futur : les 4 scénarios, en pointillés, de `a0` à 2035.
- Mise à jour : à chaque nouveau trimestre publié, le robot recalcule `estimate`, `b` et les
  courbes. Rien n'est figé à la main.

## 4. Limites déclarées
- Le test porte sur des groupes de métiers, pas sur les métiers seuls : la part d'un métier dans
  les offres de son groupe (France Travail, depuis 2021) n'a pas d'historique assez long pour
  être testée.
- Les offres ne sont pas l'emploi : un métier qui recrute beaucoup n'est pas forcément un métier
  qui grossit autant.
- Les projections des scénarios restent celles de la famille (tendance testée, scénarios IA et
  crise hypothétiques).
