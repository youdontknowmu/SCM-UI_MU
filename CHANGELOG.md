# Changelog — SCMUI-MU

Fork personnel de [SCM-UI](https://github.com/TomatoMan280/SCM-UI) (3.0.12).

## 3.0.12-mu.1 — 09/12/2026

### Corrections
- **Layout `standard_mtg` / `standard_sorcery`** : le `layouts_extra.json` de scm-extras est fourni avec l'application et recopié à chaque démarrage (plus d'erreur « JSON manquant » à la génération).
- **Unités de l'offset** : X et Y sont des pixels à 300 ppi (1 = 0,085 mm), plus des « mm » ; infobulle sur le sens des axes, pas de 1 pour X/Y et de 0,01 pour l'angle.
- **Mode développement** (`npm run dev`) : la génération ne recharge plus la page.
- **Saisie des dimensions** : la virgule décimale est acceptée (`2,8mm` → `2.8mm`).

### Nouveautés
- **Cartes double face** : sélectionner 2 cartes (Ctrl+clic) → clic droit → « Make Double-Sided Card… », choix du recto et du verso ; le verso est rangé dans `double_sided` sous le nom du recto (ancien verso éventuel mis à la corbeille).
- **Badge de réglage suggéré** sur chaque miniature : « Crop 2.8mm » (rendus MPCFill 1200 dpi), « MPC · Crop 3mm » (gabarit MakePlayingCards 822×1122), « Extend corners » (Scryfall), « No crop » (images déjà découpées), « Unknown size ».
- **Alerte avant génération** : liste des images qui ne correspondent pas aux réglages de crop / extend corners ou au reste du lot, avec « Select flagged cards », « Generate anyway » ou « Cancel ».
- **Préréglages « Image source »** dans le PDF Builder : MPCFill (crop 2.8mm), Scryfall (extend corners 3.5mm), Already cut (rien).

### Interface
- Menu de gauche : Dashboard → **Card Fetcher** (ex-Asset Library, ouvre la recherche de cartes) → PDF Builder → System Console.
- Onglets de la page cartes : **Card Fetcher** (ex-Plugins) → Library → **Project** (ex-Workspace, renommé partout).

### Mises à jour et publication
- Les vérifications de mise à jour et la politique de version à distance (mises à jour forcées, désactivation de plugins) pointent vers ce dépôt et non plus vers le dépôt d'origine : une version amont ne peut pas remplacer celle-ci.
- Construction de l'installeur Windows par GitHub Actions (tag `v*` → Release avec le `.exe`, ou lancement manuel).
