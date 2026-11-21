# Pré-enregistrement — v4 : ce que la vague informatique a fait aux métiers en France

Rédigé le 2026-11-21, avant tout calcul. Tag : `prereg-2026-11-21-v4`.

## Mesure de l'exposition à la vague passée
- Indice de tâches routinières (RTI) de Mihaylov et Tijdens (2019), 427 professions ISCO-08
  à 4 chiffres (`data/mappings/rti_isco08_mihaylov_tijdens_2019.csv`, extrait du tableau B1).
  Plus il est haut, plus le métier est fait de tâches répétitives, celles que l'informatique et
  les robots ont le plus remplacées (Autor, Levy et Murnane 2003).
- Passage aux familles : ISCO-08 → PCS 2020 (matrice Insee, métiers notés à 50 % au moins) →
  FAP 86 (Dares, pondéré par le recensement 2022) → FAP 2009 (bascule, sous-familles à parts
  égales ; T2Z = moyenne de T2A et T2B). Limite connue : la composition des métiers de 2022
  sert à décrire ceux des années 1980.
- z = RTI centré-réduit sur les familles (moyenne simple, écart-type simple).

## Q1 — description (non décisionnelle)
Séries FAP 2009, 1983–2013 : pente b de la croissance annuelle du log de la part de chaque
famille (entre les deux années extrêmes) sur z, par moindres carrés ordinaires non pondérés.
Aussi sur 1983–1998 et 1998–2013. Rapportée avec son intervalle à 95 %.

## Q2 — test (décisionnel)
Candidat « combinaison + canal » : projection v3 × exp(γ · z · h), où γ est la pente des
erreurs passées de la v3 (log réel − log projeté, divisé par l'horizon) sur z, estimée
uniquement sur les fenêtres de 6 ans antérieures à la date connue. Zone : celle de la v3.
Comparé à la v3, séries FAP 2009 et FAP 2021, horizons 5, 10, 15 ans, origines communes.
**Adopté seulement si** : erreur strictement plus petite, score d'intervalle pas plus grand,
couverture entre 70 et 90 %.

## Q3 — scénario IA « comme les vagues passées » (recalé quoi qu'il arrive)
Effet annuel sur la part d'une famille = b × z_IA, où z_IA est l'exposition OIT centrée-réduite
sur les 86 familles et b la pente de Q1 sur 1983–2013. « Deux fois plus vite » = 2 × cet effet.
« Rupture » garde sa définition actuelle (référence OCDE × 4). Si b est positif, le scénario
montrera que les métiers exposés ont progressé : il sera affiché tel quel.
