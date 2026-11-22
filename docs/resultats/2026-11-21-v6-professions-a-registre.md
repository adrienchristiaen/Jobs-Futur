# Résultats — v6 : professions à registre officiel (état au 2026-11-21)

Protocole : `docs/preregistration/2026-11-21-v6-professions-a-registre.md` (tag `prereg-2026-11-21-v6`).

Professions incluses : avocats (ministère de la Justice, 2000–2024).
Essais possibles : 3 (5 ans), sous le minimum fixé (5) → candidat B « part dans la
sous-famille » par défaut, comme prévu. À titre d'information seulement : sur ces 3 essais,
l'erreur de A (tendance propre) était plus petite (0,0034 contre 0,0063 point), couverture
100 % pour les deux. Ce n'est pas une décision.

Le test est recalculé à chaque construction du site ; il sera relancé avec les professions de
santé (DREES) dès que leurs fichiers seront disponibles.

## Mise à jour 2026-11-22 : infirmiers et aides-soignants (DREES Méthodes n° 15)
Séries 2013–2021 (annuelles, BTS + SNDS) : trop courtes pour un essai (le modèle demande
10 ans d'historique). Le test est désormais fait profession par profession (chacune sur ses
années communes avec la Dares) puis les essais sont regroupés : toujours 3 essais (avocats),
B par défaut. Affichage pour B : avenir de la sous-famille × poids de la profession à la
dernière année commune, zone de la sous-famille (la zone de A n'existe pas pour ces séries
courtes). Projection officielle infirmières : DREES ER n° 1319 (déc. 2024).

## Mise à jour 2026-11-22 (bis) : fichiers DREES par profession
Ajout de kinés (RPPS 2017–2026), orthophonistes, ergothérapeutes, diététiciens, orthoptistes,
manipulateurs radio, opticiens, audioprothésistes (ADELI 2012–2024, actifs de moins de 62 ans),
chirurgiens-dentistes (RPPS 2012–2026) ; infirmiers prolongés à 2023 (BTS + SNDS).
Quand le répertoire change (ADELI → RPPS en 2025), le second comptage est affiché à part,
jamais raccordé : son champ diffère (en exercice, tous âges).
Dentistes : le RPPS dépasse le compte Dares de la sous-famille V2X91 → écartés du test,
affichés sans projection (règle pré-enregistrée).
Essais : toujours 3 (avocats seuls ont assez d'historique) → B par défaut.
Ajout le 2026-11-22 : pharmaciens, sages-femmes (RPPS 2012–2026), psychologues (ADELI 2012–2024), pédicures-podologues (RPPS 2018–2026, ADELI à part). Toujours 3 essais. Médecins (RPPS 2012–2026) ajoutés le même jour : les 17 professions de santé prévues sont là.

## Mise à jour 2026-11-22 (ter) : professions hors santé
Ajout : architectes (CNOA, Archigraphie 2024, 2000–2023, série complète), notaires et huissiers
(ministère de la Justice, séries à trous), vétérinaires (atlas de l'Ordre, série à trous).
Les séries à trous ne sont ni testées ni projetées (affichées avec la raison).
Experts-comptables non ajoutés : pas de série officielle annuelle trouvée (seulement deux
chiffres sur un site privé sans source précise).

**Premier verdict effectif (6 essais : avocats 3, architectes 3, horizon 5 ans)** :
| Candidat | Erreur | Couverture | Score |
|---|---|---|---|
| B part dans la sous-famille | 0,0077 | 100 % | 0,264 |
| A tendance propre | **0,0031** | 100 % | 0,264 |
A est plus juste mais sa couverture (100 %) sort de 70–90 % → **B reste** (règle figée).
Avec 6 essais, la couverture ne peut valoir que 0, 17, 33, 50, 67, 83 ou 100 % : la règle
reste appliquée telle quelle. Piste pour une v7 pré-enregistrée : centre de A, zone réduite.
