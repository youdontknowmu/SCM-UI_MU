// Minimal UI translation (SCM-UI_MU). Only alerts and warning messages are translated for now;
// technical SCM terms (crop, bleed, Extend corners, Show cut outlines...) stay in English so they
// match the online docs. Missing keys fall back to English.

export type UiLang = 'en' | 'fr';

type Dict = Record<string, string>;

const en: Dict = {
  'common.cancel': 'Cancel',
  'common.continue': 'Continue',
  'common.confirm': 'Confirm',

  'upscale.noZone': 'The Zone upscale engine was not found (upscayl-bin and its two models ship with SCMUI).\n\nReinstall SCMUI to restore it. In development, run "npm run fetch-upscayl" first.',
  'maint.confirmTemp': 'Delete the temporary files?\n\nUploads in progress, offset and cut check results, upscale leftovers and the thumbnail cache (rebuilt when needed). Your cards and PDFs are not touched.',
  'maint.confirmTempPdf': 'Delete the temporary files AND the generated PDFs (game/output)?\n\nYour cards are not touched, but the PDFs will have to be generated again.',
  'maint.confirmWorkspace': 'Empty the Current Project and the Card Fetcher?\n\nAll their cards are deleted (fronts, backs, double-sided, upscale originals). Saved Cards are kept.\n\nThis cannot be undone.',
  'upscale.running': 'An upscale is already running. Wait for it to finish, or cancel it, before starting another one.',
  'upscale.confirmLow': 'Upscale the {n} image(s) below 1200 dpi in {view}?\n\nModel: {model}. They come out at 1200 dpi or more; images already at 1200 dpi are left alone. The originals are kept.\n\nYou can cancel while it runs.',
  'upscale.noUpscayl': 'Upscayl was not found on this computer.\n\nWithout it, "upscale" only enlarges the image (plain resize, no AI): the file gets bigger but the card looks the same, and the before/after slider shows no difference.\n\nInstall Upscayl (upscayl.org, default install folder) and restart SCMUI for a real AI upscale.\n\nEnlarge anyway without AI?',

  'warn.title': 'Some images may not suit these settings',
  'warn.flagged': '{n} image(s) flagged',
  'warn.dominant': ' · most of the batch wants: {d}',
  'warn.help': 'Crop and extend corners apply to the whole batch. Remove the flagged images (and print them in a separate PDF with their own settings), or generate anyway.',
  'warn.select': 'Select flagged cards',
  'warn.selectTitle': 'Select the flagged cards in the Project tab so you can move or remove them',
  'warn.generateAnyway': 'Generate anyway',
  'warn.unreadable': 'Unreadable image size',
  'warn.unknownPerImage': 'unusual size {w}x{h}: will not be cropped, check it',
  'warn.unknown': 'unusual size {w}x{h}, check it',
  'warn.bleedNoCrop': 'has bleed but no crop is set',
  'warn.cropCutsCard': 'no bleed: the crop will cut into the card',
  'warn.cornersOff': 'rounded corners but Extend corners is off',
  'warn.differs': 'differs from the rest of the batch ({d})',
  'warn.suggested': 'suggested',
  'warn.soft': 'For these cards, the default 2.8mm crop is applied without having been measured. Please check your PDF after generating it, or generate it again with <b>Show cut outlines</b> to make sure it matches the expected result.',

  'dfc.title': 'Make Double-Sided Card',
  'dfc.subtitle': 'The back image will be saved as the reverse face of the front.',
  'dfc.front': 'Front (recto)',
  'dfc.back': 'Back (verso)',
  'dfc.swap': 'Swap front and back',
  'dfc.swapDisabled': 'Only a card from the Fronts section can be the front',
  'dfc.help': 'The back is moved to the double-sided folder and renamed after the front. The front file keeps its name. If this front already had a reverse face, the old one is moved to the trash.',
  'dfc.failed': 'Double-sided pairing failed: {e}',

  'offset.marksNotFound': 'Registration marks not found (front {f}, back {b})',
  'offset.singlePage': 'Single-page PDF: no back page to check.',
  'offset.mine': 'This PDF already has your offset (±1 px, ±0.05°): print it as is.',
  'offset.none': 'No offset applied: apply yours before printing recto/verso.',
  'cut.noMarks': 'Registration marks not found on this page: cut lines cannot be placed.',
  'cut.whiteIn': 'Card {n}: white paper inside the cut line, {side} side (on the image), on {pct}% of the side, {depth} mm deep (red on the image). It will show on the cut card.',
  'cut.whiteInThin': 'Card {n}: thin white line inside the cut line, {side} side (on the image), on {pct}% of the side, {depth} mm deep (red on the image). Within the cutter tolerance: probably invisible, at worst a hairline.',
  'cut.side.top': 'top', 'cut.side.bottom': 'bottom', 'cut.side.left': 'left', 'cut.side.right': 'right',
  'cut.whiteOut': 'Card {n}: no image just outside the cut line ({pct}% of the edge): a slightly offset cut will show white.',
  'cut.noIssue': 'No white paper along the cut lines, no missing marks.',
  'cut.lookAt': 'Also check by eye: the card border should be the same width on all sides inside the magenta line (too wide = bleed not cropped, cut into the frame = cropped too much), and the corners should match the card border (black corners on a white or coloured border = Extend corners was off).',
  'cut.settingsDiffer': 'This PDF was made for {paper} {bl}, your settings are {epaper} {ebl}. The cut lines shown match the PDF; cut it with the matching template.',
  'cut.offsetMine': 'Back pages: your offset is applied.',
  'cut.offsetNone': 'Back pages: no offset applied. Use "Check a PDF\'s offset" above to add yours.',
  'cut.offsetOther': 'Back pages: another offset is applied (x {x}, y {y}, {a}°). Use "Check a PDF\'s offset" above to correct it.',
  'offset.other': 'A different offset was applied (x {x}, y {y}, {a}°). Applying the correction x {cx}, y {cy}, {ca}° brings it to yours.',
  'offset.note': "Front pages are kept exactly as they are. Back pages are shifted and rotated with SCM's own method, at their original resolution (one JPEG re-encode at quality 100). Check the result again before printing: it should then read as your offset.",

  'settings.language': 'Language',
};

const fr: Dict = {
  'common.cancel': 'Annuler',
  'common.continue': 'Continuer',
  'common.confirm': 'Confirmer',

  'upscale.noZone': "Le moteur de Zone upscale est introuvable (upscayl-bin et ses deux modèles sont livrés avec SCMUI).\n\nRéinstallez SCMUI pour le rétablir. En développement, lancez d'abord « npm run fetch-upscayl ».",
  'maint.confirmTemp': "Supprimer les fichiers temporaires ?\n\nEnvois en cours, résultats des vérifications d'offset et de découpe, restes d'upscale et cache des miniatures (recréé au besoin). Vos cartes et vos PDF ne sont pas touchés.",
  'maint.confirmTempPdf': "Supprimer les fichiers temporaires ET les PDF générés (game/output) ?\n\nVos cartes ne sont pas touchées, mais il faudra regénérer les PDF.",
  'maint.confirmWorkspace': "Vider le projet en cours et le Card Fetcher ?\n\nToutes leurs cartes sont supprimées (recto, verso, double face, originaux d'upscale). Les cartes sauvegardées (Saved Cards) sont conservées.\n\nAction définitive.",
  'upscale.running': "Un upscale est déjà en cours. Attendez la fin, ou annulez-le, avant d'en lancer un autre.",
  'upscale.confirmLow': "Upscaler les {n} image(s) sous 1200 DPI dans {view} ?\n\nModèle : {model}. Elles sortiront à 1200 DPI ou plus ; celles déjà à 1200 DPI ne sont pas touchées. Les originaux sont conservés.\n\nVous pouvez annuler pendant le traitement.",
  'upscale.noUpscayl': "Upscayl est introuvable sur cet ordinateur.\n\nSans lui, l'« upscale » ne fait qu'agrandir l'image (simple redimensionnement, sans IA) : le fichier grossit mais la carte reste identique, et le curseur avant/après ne montre aucune différence.\n\nInstallez Upscayl (upscayl.org, dossier d'installation par défaut) puis relancez SCMUI pour un vrai upscale IA.\n\nAgrandir quand même sans IA ?",

  'warn.title': 'Certaines images ne conviennent peut-être pas à ces réglages',
  'warn.flagged': '{n} image(s) signalée(s)',
  'warn.dominant': ' · la majorité du lot demande : {d}',
  'warn.help': "Le crop et l'Extend corners s'appliquent à tout le lot. Retirez les images signalées (et imprimez-les dans un PDF à part avec leurs propres réglages), ou générez quand même.",
  'warn.select': 'Sélectionner ces cartes',
  'warn.selectTitle': "Sélectionne les cartes signalées dans l'onglet Project pour les déplacer ou les retirer",
  'warn.generateAnyway': 'Générer quand même',
  'warn.unreadable': "Taille d'image illisible",
  'warn.unknownPerImage': 'taille inhabituelle {w}x{h} : ne sera pas recadrée, à vérifier',
  'warn.unknown': 'taille inhabituelle {w}x{h}, à vérifier',
  'warn.bleedNoCrop': "contient du bleed mais aucun crop n'est réglé",
  'warn.cropCutsCard': 'pas de bleed : le crop va rogner la carte',
  'warn.cornersOff': "coins arrondis mais l'Extend corners est désactivé",
  'warn.differs': 'différente du reste du lot ({d})',
  'warn.suggested': 'suggéré',
  'warn.soft': "Pour ces cartes, le crop par défaut de 2.8mm est appliqué sans avoir pu être mesuré. Vérifiez votre PDF après la génération, quitte à le générer à nouveau avec <b>Show cut outlines</b> pour vous assurer qu'il correspond au résultat attendu.",

  'dfc.title': 'Créer une carte double face',
  'dfc.subtitle': "L'image du verso sera enregistrée comme face arrière du recto.",
  'dfc.front': 'Recto (front)',
  'dfc.back': 'Verso (back)',
  'dfc.swap': 'Inverser recto et verso',
  'dfc.swapDisabled': 'Seule une carte de la section Fronts peut être le recto',
  'dfc.help': "Le verso est déplacé dans le dossier double-sided et renommé d'après le recto. Le fichier du recto garde son nom. Si ce recto avait déjà un verso, l'ancien est mis à la corbeille.",
  'dfc.failed': "L'association double face a échoué : {e}",

  'offset.marksNotFound': "Repères d'enregistrement introuvables (recto {f}, verso {b})",
  'offset.singlePage': "PDF d'une seule page : pas de verso à vérifier.",
  'offset.mine': 'Ce PDF a déjà votre offset (±1 px, ±0,05°) : imprimez-le tel quel.',
  'offset.none': 'Aucun offset appliqué : appliquez le vôtre avant une impression recto/verso.',
  'cut.noMarks': "Repères d'enregistrement introuvables sur cette page : impossible de placer les traits de coupe.",
  'cut.whiteIn': "Carte {n} : papier blanc à l'intérieur du trait de coupe, côté {side} (sur l'image), sur {pct} % du côté, {depth} mm de profondeur (en rouge sur l'image). Il sera visible sur la carte découpée.",
  'cut.whiteInThin': "Carte {n} : fin liseré blanc à l'intérieur du trait de coupe, côté {side} (sur l'image), sur {pct} % du côté, {depth} mm de profondeur (en rouge sur l'image). Dans la tolérance de la machine : probablement invisible, au pire un trait très fin.",
  'cut.side.top': 'haut', 'cut.side.bottom': 'bas', 'cut.side.left': 'gauche', 'cut.side.right': 'droit',
  'cut.whiteOut': "Carte {n} : pas d'image juste à l'extérieur du trait de coupe ({pct} % du bord) : une coupe légèrement décalée laissera du blanc.",
  'cut.noIssue': "Pas de papier blanc le long des traits de coupe, aucun repère manquant.",
  'cut.lookAt': "Vérifiez aussi à l'œil : la bordure de la carte doit avoir la même largeur tout autour à l'intérieur du trait magenta (trop large = bleed non recadré, cadre entamé = recadré trop fort), et les coins doivent avoir la couleur de la bordure (coins noirs sur une bordure blanche ou colorée = Extend corners désactivé).",
  'cut.settingsDiffer': "Ce PDF a été fait pour {paper} {bl}, vos réglages sont {epaper} {ebl}. Les traits affichés correspondent au PDF ; découpez-le avec le gabarit correspondant.",
  'cut.offsetMine': "Versos : votre offset est appliqué.",
  'cut.offsetNone': "Versos : aucun offset appliqué. Utilisez « Check a PDF's offset » ci-dessus pour ajouter le vôtre.",
  'cut.offsetOther': "Versos : un autre offset est appliqué (x {x}, y {y}, {a}°). Utilisez « Check a PDF's offset » ci-dessus pour le corriger.",
  'offset.other': "Un autre offset a été appliqué (x {x}, y {y}, {a}°). La correction x {cx}, y {cy}, {ca}° le ramène au vôtre.",
  'offset.note': "Les rectos sont conservés tels quels. Les versos sont décalés et tournés avec la méthode de SCM, à leur résolution d'origine (un seul réenregistrement JPEG en qualité 100). Revérifiez le résultat avant d'imprimer : il doit alors afficher votre offset.",

  'settings.language': 'Langue',
};

const dicts: Record<UiLang, Dict> = { en, fr };

export const detectUiLang = (): UiLang => {
  try {
    const saved = localStorage.getItem('scm_ui_lang');
    if (saved === 'en' || saved === 'fr') return saved;
  } catch { /* storage unavailable */ }
  const nav = (typeof navigator !== 'undefined' && (navigator.languages?.[0] || navigator.language)) || 'en';
  return nav.toLowerCase().startsWith('fr') ? 'fr' : 'en';
};

export const translate = (lang: UiLang, key: string, vars?: Record<string, string | number>): string => {
  let s = dicts[lang]?.[key] ?? en[key] ?? key;
  if (vars) for (const [k, v] of Object.entries(vars)) s = s.split(`{${k}}`).join(String(v));
  return s;
};
