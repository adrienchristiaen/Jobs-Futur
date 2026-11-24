# Fichiers à télécharger à la main (une fois par an)

Presque tout se met à jour seul chaque lundi. Un seul producteur ferme son site aux robots :
la **Dares** (section 1). La **DREES** est récupérée automatiquement ; la section 2 ne sert que
si son téléchargement échoue plusieurs semaines de suite (message « DREES : … non téléchargé »
dans l'onglet Actions). Sans nouveaux fichiers, le site continue de tourner avec les derniers
déposés : rien ne casse, les chiffres vieillissent, c'est tout.

Les noms de fichiers peuvent changer (années, « _1 », préfixe) : le code reconnaît chaque
fichier par son nom de base et prend toujours le plus récent. Pas besoin de renommer.

---

## 1. Dares : qualité de l'emploi et effectifs par métier

**Quand :** une fois par an, en général au printemps (nouvelle période, par ex. 2024-2026).

**Où :** https://dares.travail-emploi.gouv.fr/donnees/portraits-statistiques-des-metiers
→ en bas de page, rubrique **« Télécharger toutes les données en opendata »**.

**Quels fichiers (5) :**

| Fichier sur le site de la Dares | Sert à |
|---|---|
| Dynamique de l'emploi - effectifs de 2004 à 20XX | courbe du groupe de métiers |
| Qualité de l'emploi - souhait de changement d'emploi | « ne veulent pas changer d'emploi » |
| Qualité de l'emploi - évolution de la structure par statut et type de contrat | CDI, CDD ou intérim |
| Qualité de l'emploi - horaires de travail atypiques | travail le samedi |
| Qualité de l'emploi - salaire mensuel net médian | salaire |

**Comment les déposer (depuis le navigateur, rien à installer) :**
1. Sur GitHub, ouvrir le dossier `data/manuel/dares/` du dépôt.
2. **Add file → Upload files**, glisser les 5 fichiers, **Commit changes**.
3. Supprimer les anciennes versions du dossier (facultatif : la plus récente est prise).

Le robot recalcule le site au passage suivant (ou tout de suite : onglet **Actions** →
« Mise à jour des données » → **Run workflow**).

---

## 2. DREES : registres des professions de santé (secours seulement)

**Normalement automatique :** chaque lundi, le robot cherche sur data.gouv la dernière version
de chaque fichier ci-dessous et met à jour `data/professions/registre.json`.

**Quand le faire à la main :** seulement si l'onglet Actions affiche « DREES : … non
téléchargé » plusieurs semaines de suite.

**Où :** https://data.drees.solidarites-sante.gouv.fr/explore/dataset/la-demographie-des-professionnels-de-sante-depuis-2012/information/
→ onglet **« Pièces jointes »** (ou « Export »).

**Quels fichiers (un ou deux par profession) :**

| Profession | Fichier(s) |
|---|---|
| Masseurs-kinésithérapeutes | Kinésithérapeutes RPPS 2017-20XX, Kinésithérapeutes ADELI 2012-2016 |
| Orthophonistes | Orthophonistes ADELI 2012-2024, Orthophonistes RPPS 2025-20XX |
| Ergothérapeutes | Ergothérapeutes ADELI 2012-2024, Ergothérapeutes RPPS 2025-20XX |
| Diététiciens | Diététiciens ADELI 2012-2024 |
| Orthoptistes | Orthoptistes ADELI 2012-2024 |
| Manipulateurs radio | Manipulateurs ERM ADELI 2012-2024, Manipulateurs ERM RPPS 2025-20XX |
| Opticiens-lunetiers | Opticiens-lunetiers ADELI 2012-2024, Opticiens-lunetiers RPPS 2025-20XX |
| Audioprothésistes | Audioprothésistes ADELI 2012-2024, Audioprothésistes RPPS 2025-20XX |
| Chirurgiens-dentistes | Chirurgiens-dentistes RPPS 2012-20XX |
| Médecins | Médecins RPPS 2012-20XX |
| Pharmaciens | Pharmaciens RPPS 2012-20XX |
| Sages-femmes | Sages-femmes RPPS 2012-20XX |
| Psychologues | Psychologues ADELI 2012-2024 |
| Pédicures-podologues | Pédicures-podologues RPPS 2018-20XX, Pédicures-podologues ADELI 2012-2017 |

**Comment les intégrer :** ces fichiers sont trop gros pour GitHub (celui des médecins
dépasse 70 Mo). On n'en garde que les totaux nationaux, avec une seule commande :

```bash
# depuis le dossier du dépôt, fichiers DREES dans ~/Téléchargements/drees
pip install -e ".[dev]"            # la première fois seulement
python -m futurmetiers.cli update-registry --dir ~/Téléchargements/drees
git add data/professions/registre.json
git commit -m "Registres DREES 20XX"
git push
```

La commande ne touche qu'à `data/professions/registre.json` (quelques Ko) et affiche la liste
des professions mises à jour. Les autres registres (avocats, notaires, architectes,
vétérinaires, infirmiers, aides-soignants) sont dans le même fichier et se corrigent à la main
s'il le faut.

---

## Ce qui est automatique (pour mémoire)

| Source | Comment |
|---|---|
| DREES, registres des professions de santé | catalogue data.gouv, chaque lundi |
| Dares, séries par famille de métiers | catalogue data.gouv, chaque lundi |
| Insee, recensements par profession | catalogue Insee, chaque nouvelle édition |
| France Travail, offres et demandeurs d'emploi par métier | API, si secrets `FT_CLIENT_ID` / `FT_CLIENT_SECRET` |
| France Travail, fiches métiers ROME | data.gouv, chaque lundi |
