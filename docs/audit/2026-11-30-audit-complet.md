# Audit complet du site (30 novembre 2026)

Vérifications faites par scripts sur les données publiées (1 923 fiches, 86 familles, 287 groupes
fins), relecture des textes et du code. Tests : 242 Python, 93 site.

## 1. Ce qui tient
| Contrôle | Résultat |
|---|---|
| Emboîtement métier ≤ groupe ≤ famille | 0 incohérence sur 1 923 fiches ; aucune fiche orpheline |
| Ordres de grandeur (repères connus) | plausibles : aides-soignants 489 k, infirmiers en soins généraux 495 k, coiffeurs 116 k, développeurs 158 k, poids lourds 275 k, caissiers 163 k |
| Estimation « métier seul » sur les registres | 16/18 dans la fourchette ÷2 à ×2 (5/7 sur les cas qui partagent leur groupe) |
| Tableau de bord, robustesse | aucune famille ne porte le signal : en retirer une change la pente de 0,7 point au plus (−7,6 %) |
| Requêtes vers des tiers | aucune (polices hébergées, pas de traceur) |

## 2. Corrigé pendant l'audit
- **Textes périmés** depuis le passage à 4 scénarios : « deux fois plus vite », « rupture »
  (ancienne version), « récession comme en 1993 », « IA comme les vagues passées », « budgets » à
  l'accueil, et « les scénarios gardent l'emploi total » (faux depuis Rupture IA).
- **Groupes qui recrutent hors offres d'emploi** (concours, réseau) : 20 groupes, environ
  2,1 millions d'emplois (professeurs des écoles 0,7 offre pour 100 emplois, sécurité publique,
  magistrats, impôts, secrétaires, éleveurs…). L'estimation y est marquée « peu fiable »
  (seuil : moins de 2 offres par an pour 100 emplois ; médiane 23,6).
- **Pages Google des métiers à registre** : elles montraient l'estimation, pas le chiffre officiel.
- **« Trouver ma voie »** : les ex-aequo allaient à des métiers rarissimes (vulcanologue,
  glaciologue…). Départage par nombre de postes et au plus deux métiers par groupe.

## 3. Trous dans la raquette (par ordre d'importance)
1. **La fiche métier ne montre plus l'IA ni les scénarios.** Exposition à l'IA, les 4 scénarios,
   les départs à la retraite et la projection officielle « Métiers 2030 » ne sont que sur la page
   famille. C'est le cœur du site.
2. **Les projections ignorent le ralentissement de 2025-2026.** Elles s'arrêtent aux effectifs
   Dares 2024 ; les offres ont baissé d'un quart depuis fin 2022 et le PIB recule. La tendance
   affichée (ex. +13 % d'ici 2030 pour l'informatique) est probablement optimiste à court terme.
3. **Métiers publics et à concours** : estimation désormais signalée, mais pas remplacée. Il
   faudrait des « registres » officiels de plus (enseignants : DEPP ; police, armées, fonction
   publique : DGAFP).
4. **Orientation** : pas encore de formations pour y arriver (Onisep), salaire du groupe et non du
   métier, pas de repère « débutant ».
5. **Scénarios absents** : guerre, crise géopolitique, ressources, climat et transition
   écologique (déclarés non modélisables pour les trois premiers ; la transition écologique, elle,
   a des projections publiques).
6. **Tableau de bord** : marge du hasard probablement trop étroite (moitiés tirées au hasard) ; un
   seul pays, séries depuis 2021.
7. **Mise en ligne** : dépôt privé (pas de GitHub Pages), secrets France Travail à poser, étiquettes
   git de pré-enregistrement non poussées (refusées par l'environnement), accessibilité non auditée.
