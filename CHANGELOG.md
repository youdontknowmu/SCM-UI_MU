# Changelog — SCMUI-MU

Fork personnel de [SCM-UI](https://github.com/TomatoMan280/SCM-UI) (3.0.12).

## 3.0.12-mu.12
- A running upscale stays visible: any other action (adding a card, an upload, a fetch...) used to remove its progress and its
  Cancel button, as if it had been canceled, while it went on. Only one upscale runs at a time.

## 3.0.12-mu.11
- Saved Cards: sort by name, date added or DPI, both ways (the choice is remembered), and date added under each card. An
  upscale does not change that date. Cards saved before this version use the creation date of their file.
- Cards saved to the Library by another program (Conjurer FR, Explorer) show up by themselves: when SCMUI gets the focus,
  and within 5 seconds while Saved Cards is open. A card saved again shows its new picture.

## 3.0.12-mu.10
- Security: SCMUI only answers its own window. Requests from other websites are refused, the server is no longer open to
  the local network (set `SCMUI_LAN=1` to open it), and the Python check can only run a Python program.
- Updates keep everything: current project, saved projects, PDFs, offset and Python environment. The question about
  deleting data is only asked when SCMUI is really uninstalled, and No is the default. (The uninstaller of the previous
  version runs during an update, so this starts with the update after mu.10.)
- Current Project turns yellow while a sheet has free slots, on its own tab too.
- Upscale models other than Zone: AI Scale and the 4K cap are applied again. The engine ignored them when both were
  sent and always wrote the full x4 image (137 megapixels for a 1000 dpi card instead of 23), slow to save and very
  heavy. TTA cards that need more than 2 minutes are no longer interrupted.
- DPI badge on every card (project, Saved Cards, Card Fetcher): green at 1200 dpi, amber from 600, red below. It counts
  pixels, bleed taken into account; hover it for the pixel size and the original resolution of an upscaled card.
- "Upscale below 1200 dpi (n)" button on each of these tabs: upscales only the images that need it, with the model chosen
  in Upscayl AI Engine, and always brings them to 1200 dpi (AI Scale raised when it is not enough).
- MPCFill images with card proportions (1488x2079, "560 DPI"): their bleed now counts, for the badge and for the size
  of an upscale (Zone included), so that the printed card really is at 1200 dpi.
- An upscaled image keeps the crop of its original: with some sizes (1262x1714 for instance) the badge became "Unknown
  size" after an upscale, and the image was not cropped in the PDF.
- New option "Skip cards already at 1200 dpi" (off by default) for Upscale All and multiple selections.

## 3.0.12-mu.9
- Images without bleed (Scryfall, Conjurer FR, scans): the thin bleed around the card now continues the drawing in the
  direction of its lines instead of repeating the last pixel, so borderless art no longer shows streaks when the cut is slightly off. Card size, position
  and registration marks are unchanged.
- Extend corners: scans that keep a thin dark, grey or white line along their rounded corners (many Scryfall images) no
  longer get it stretched into odd coloured corners; colours are now taken just inside that line. White corners without
  transparency are handled too. Cards without such a line, white borders and MPCFill images are filled as before.

## 3.0.12-mu.8
- MPCFill search: tokens are now searched too (Rhino, Treasure…); `t:rhino` searches tokens only, like on mpcfill.com.

- Every upscale option works out of the box: the seven Upscayl models (High Fidelity, Digital Art, Remacri,
  UltraSharp, UltraMix Balanced, Standard, Lite) ship with SCMUI, not only the two of Zone upscale.
  (The original SCMUI shipped no engine: without Upscayl installed, its options only enlarged the image.)
- Settings > System > Maintenance: clean the temporary files (uploads, offset / cut check results, upscale
  leftovers, thumbnail cache; optionally the generated PDFs), and empty the Current Project and the Card Fetcher
  at once (Saved Cards are kept). Sizes shown, confirmations translated.

## 3.0.12-mu.7 — 16/12/2026

### Zone upscale, livré de série
- **Moteur Upscayl inclus** : `upscayl-bin` (Vulkan, toute carte graphique) et les modèles `ultrasharp-4x` et `ultramix-balanced-4x` sont livrés avec SCMUI (dossier `resources/upscayl`), plus besoin d'installer Upscayl. Ces deux modèles sont exactement 4x-UltraSharp et 4x-UltraMix_Balanced (poids comparés couche par couche avec les `.pth`, sortie d'`upscayl-bin` comparée à un calcul de référence : écart moyen < 1/255).
- **Nouveau choix « Zone upscale », par défaut** : reprise du script `upscale.py` (pipeline_upscale_mu) sans PyTorch, avec le preset retenu. Zones de texte détectées par OCR et agrandies avec UltraSharp ; illustration en Lanczos (formes et couleurs fidèles) plus le détail fin d'UltraMix Balanced (art-mix 0, art-detail 1) ; accentuation de la luminance 0,6 dans le texte ; sortie 1200 dpi. Les proportions de l'image sont conservées (cartes avec bleed), les coins transparents Scryfall aussi ; repart toujours de l'image originale ; réglages inscrits dans le PNG. Traitement par lot (un seul chargement de l'OCR).
- Les composants Python nécessaires (RapidOCR, OpenCV) s'installent automatiquement au premier Zone upscale (1 à 3 min, une seule fois).
- Les autres modèles de la liste restent disponibles avec une installation complète d'Upscayl ; sinon, une note l'indique sous la liste.
- Développement : `npm run fetch-upscayl` télécharge le moteur dans `./upscayl` (versions figées) ; la construction Windows le fait automatiquement.

## 3.0.12-mu.6 — 16/12/2026

### Interface : le workflow à l'écran
- **Plus de barre latérale ni de Dashboard.** Une seule fenêtre, avec en haut le workflow en entonnoir : les deux sources, **Saved Cards** (ex-Library) et **Card Fetcher**, empilées à gauche, convergent vers **Current Project**, qui mène à **PDF Builder**. L'étape en cours est en couleur et les lignes s'allument jusqu'au projet. Current Project affiche le nombre de cartes, le nombre de feuilles et les places libres sur la dernière (« 2 sheets · 7 slots left », ou « full sheets »), Saved Cards son nombre de cartes. L'application s'ouvre sur Card Fetcher.
- Les trois boutons Card Fetcher / Library / Project en haut des pages de cartes sont supprimés (remplacés par la barre de workflow). Titres : Card Fetcher, Saved Cards, Current Project.
- **Debug console** : bouton en bas de PDF Builder (point rouge s'il y a des erreurs dans le journal), retour à PDF Builder depuis la console. Ctrl+` bascule entre la console et PDF Builder ; Alt+1 ouvre PDF Builder (l'ancien Dashboard).
- Statut Python et version (avec le point de mise à jour) dans l'en-tête, à côté du logo ; un clic ouvre Settings → System. Liens de dons pour Alan Cha et Cecil Carnes déplacés dans Settings → System.
- L'alerte « Local Scripts Missing » (réparation des scripts) s'affiche désormais sur toutes les pages.
- Mobile : la barre du bas reprend les 4 étapes (Fetcher, Saved, Project, PDF Builder).

## 3.0.12-mu.5 — 16/12/2026

### Nouveautés
- **Compteur de feuilles** dans l'onglet Project : nombre de cartes (dont doubles faces), nombre de feuilles pour le format choisi et places libres sur la dernière feuille (« full sheets » quand tout est plein). Une carte double face compte pour une place. Cartes par feuille lues dans les gabarits SCM (A4 / Letter standard_mtg : 9 en borderless, 8 sinon) ; tient compte de `--skip` ; masqué pour les mises en page spéciales.

- **Vérificateur de traits de coupe** (PDF Builder → Calibration, sous « Check a PDF's offset ») : importer un PDF fait avec SCM (par un ami, par exemple) affiche chaque page avec les traits de coupe de SCM en magenta (1 px, juste à l'extérieur de la coupe), comme « Show cut outlines », placés grâce aux repères d'enregistrement (versos décalés compris), et le numéro de chaque carte. Indique le format détecté (papier, borderless ou non, nombre de repères, cartes par feuille) et le signale s'il diffère de vos réglages, l'offset appliqué aux versos (le vôtre / aucun / autre) et les places vides. Signale le papier blanc à l'intérieur du trait (en rouge sur l'image, carte encadrée en orange) seulement s'il couvre au moins la moitié d'un côté, à 0,15 mm ou plus de profondeur (fin liseré jusqu'à 0,2 mm) : un vrai défaut de préparation (bleed manquant, image trop petite ou décalée) suit un côté droit, alors qu'un blanc partiel est l'illustration elle-même. Le papier est le blanc pur relié à la feuille, pas les zones claires de l'image. Script `check_cut.py` : SCM dessine lui-même une page de référence aux mêmes réglages, recalée sur chaque page par les repères.

### Corrections
- **Upscale sans Upscayl** : si Upscayl n'est pas installé (ou pas dans son dossier par défaut), l'upscale n'était qu'un simple agrandissement sans IA, alors que le journal annonçait « Upscayl AI ». D'où un curseur avant/après sans différence. Désormais : demande de confirmation avant de lancer (alerte EN/FR), journal qui indique le moteur réellement utilisé (IA / sans IA / échecs) et badge « Upscayl found / not found » dans la section Upscayl AI Engine.
- Upscayl : recherche aussi dans `%LOCALAPPDATA%\Programs\Upscayl` et dans le dossier indiqué par la variable d'environnement `UPSCAYL_RESOURCES`.

## 3.0.12-mu.4 — 15/12/2026

(voir 3.0.12-mu.3 pour le détail du recadrage par image)

### Changements
- **Réglages par défaut du cercle** (nouvelle installation, ou bouton « Reset to defaults » à côté des préréglages) : standard_mtg, A4, borderless, 4 repères, offset enregistré appliqué, crop « Auto (per image) », Extend corners 3mm ; offset 0 / 6 / 0,31 ; planche de calibration A4.
- Préréglage « MPCFill (per image) » renommé **« Auto (per image) »** et réglé avec Extend corners 3mm (sans effet sur les images avec bleed, remplit les coins Scryfall / Card Conjurer).
- Préréglage Scryfall : Extend corners **3mm** au lieu de 3.5mm (coins Scryfall mesurés à 2,71 mm sur 16 images ; moitié moins de retouche à la pointe des coins).

## 3.0.12-mu.3 — 15/12/2026

### Nouveautés
- **Recadrage par image** : préréglage « MPCFill (per image) » (champ Crop Fronts « Per image (badges) »). Chaque image reçoit le recadrage affiché sur son badge : rendus MPCFill 2.8 mm (proportions 0,7351) ou 2.9 mm (0,7326), images MPCFill aux proportions d'une carte 2.8 mm par sécurité (badge « Crop 2.8mm ? » ; simple message avant génération invitant à vérifier le PDF, avec « Continue » / « Cancel »), Scryfall / Card Conjurer / scans / images déjà découpées aucun ; format inconnu non recadré et signalé. Plus besoin de séparer les lots.
- Valeurs mesurées sur planches réelles (bordure noire entre le trait de coupe et le cadre) : rendus à cadre moderne recadrés à 2.8 mm = 2,46-2,62 mm de bordure, comme les vraies cartes Scryfall (2,45-2,71 mm) ; les rendus 0,7326 se comportent comme les autres à 0,1 mm près (2,85 / 2,95 mesurés → 2.9).
- SCM patché : option `--crop_map fichier.json` ({nom d'image: [crop_x, crop_y]} en mm, même sens que `--crop`), synchronisée vers les installations existantes.
- **« Add all to Project (N) »** dans Card Fetcher : copie d'un coup toutes les images téléchargées (rectos, versos double face, dos) vers le Project.

- **Alertes en français** : langue détectée depuis le système (français si le système est en français, anglais sinon), modifiable dans Settings → Language. Seuls les alertes et messages d'avertissement sont traduits (avant génération, carte double face, vérification d'offset) ; les termes SCM (crop, bleed, Extend corners, Show cut outlines…) restent en anglais, comme dans la documentation.

### Corrections
- Sélecteur de cartes : Échap ferme l'aperçu en grand de l'image au lieu de fermer tout le sélecteur (et les flèches / chiffres n'agissent plus sur la liste derrière l'aperçu).

### Changements
- Ancien préréglage renommé « MPCFill 2.8mm ».

## 3.0.12-mu.2 — 09/12/2026

### Nouveautés
- **Auteurs favoris MPCFill** : étoile devant le nom de l'auteur sur chaque résultat du sélecteur ; case « Show favorites first » à côté de « Sort By » : les images des auteurs favoris passent en tête, chaque groupe gardant le tri choisi (favoris mémorisés par le navigateur).
- **Vérification de l'offset d'un PDF** (panneau d'offset, « Check a PDF's offset ») : importe un PDF recto/verso SCM avec repères, mesure l'offset déjà appliqué aux versos (précision ±0,2 px, ±0,003°), le compare à l'offset enregistré et propose « Apply my offset » ou « Correct to my offset ». Les rectos sont recopiés à l'identique ; les versos sont traités avec la fonction de SCM, à leur résolution d'origine (une réécriture JPEG qualité 100).

### Corrections
- Touches 1-9 / Entrée du sélecteur d'images : elles suivent l'ordre affiché (tri DPI Scryfall, favoris).
- Lancement depuis les sources : Python est de nouveau trouvé hors de l'environnement de SCM.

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
