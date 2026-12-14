# RUNBOOK réels quotidiens (reconstruit le 12/12/2026 après la perte de l'environnement)

Sauvegarde : tout ce dossier (sauf models/ et out/) est copié dans le dépôt silvamathieupro-sudo/tvb-social sous tools/reels/.
Si /home/claude/reels disparaît : `git clone` du dépôt, `cp -r tools/reels /home/claude/reels`, puis étape 1.

Règles permanentes : français avec Mathieu, direct, sans flatterie, aucun tiret quadratin ni tiret moyen, jamais « ce n'est pas X, c'est Y ».
Ne jamais taper de mot de passe ni de code. Jetons jamais dans le dépôt ni le chat. Ne pas modifier les profils Instagram,
les chaînes YouTube, les apps Meta ni les utilisateurs système ; aucune démarche auprès de Meta pour @clearedpaws.
Shorts du 06/12 : ne pas publier sauf demande de Mathieu.

## Étape 0 : passage de demain
send_later à 04:30 Europe/Paris le lendemain, nom « Réels du AAAA-MM-JJ », initiation human_schedule,
message = daily/message_template.txt avec {DATE} remplacé. Vérifier d'abord avec list_triggers qu'il n'existe pas.

## Étape 1 : outils (si absents)
- `pip install kokoro-onnx soundfile --break-system-packages`
- models/ : kokoro-v1.0.onnx et voices-v1.0.bin depuis github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/
- fonts/ : PlusJakartaSans.ttf et Sora.ttf depuis raw.githubusercontent.com/google/fonts/main/ofl/... (Inter et Poppins sont dans le système)
- assets/ : visa-logo-t.png (logo du site détouré), paws-logo.png et scholar-logo.png (rsvg-convert -h 400 des SVG des sites)

## Étape 2 : plan du jour
Feuille https://claude.ai/artifact/X2kYkbQ6KHMdNJPJgqqhbD (lecture seule) via Claude_Docs read :
ref node e623646a-6a4d, container project X2kYkbQ6KHMdNJPJgqqhbD, engine workbook,
payload readCells sheet « Plan 30 jours » A1:L91 et « Séries et carrousels » A1:I75.
Plan 18/12/2026-16/01/2027 dans plan/plan_30j.json et plan/extra_30j.json (créé le 14/12, rotation des kits, angle choisi le jour même). Prochain renouvellement le 13/01/2027 : écrire plan/plan_30j.json et plan/extra_30j.json pour le 17/01 au 15/02,
même structure (3 comptes par jour ; formats en rotation : classement, chiffre-choc, liste, quiz, erreur-vs-bon, mythe, compte-à-rebours ;
Visa of the Day #31 et suivants ; carrousels The checklist chaque jour ; Scholarship radar lundi et jeudi), kits pris dans les sitemaps
(getvisablueprint.com/sitemap.xml, clearedpaws.com/sitemap.xml, scholardossier.com/sitemap.xml). Ne pas écrire dans la feuille.
Le kit du plan doit exister dans le sitemap ; sinon prendre le kit le plus proche et le signaler.

2 bis : NEWS. Recherche d'un changement officiel de règle, seuil, frais ou date annoncé en moins de 48 h ; si oui, il remplace le réel B.
2 ter : chaque lundi, abonnés de @getvisablueprint (insta_scraper profile). Historique : 5 le 07/12. À 200 : variante A2.

## Étape 3 : faits
Chaque fait vérifié le jour même sur une source officielle (WebSearch puis WebFetch des URL des résultats ; un WebFetch sur une URL
non issue d'une recherche demande une autorisation : quand Mathieu dort, passer par une recherche). Sujet invérifiable : autre sujet du même site, le signaler.

## Étape 4 : specs et rendu
Specs JSON dans daily/AAAA-MM-JJ/ (voir daily/2026-12-12/ pour des exemples). `python3 make_reel.py spec.json` (Kokoro af_heart, vitesse 1.05).
Scènes : hook {eyebrow, text, emph, style:"bold"}, stat {eyebrow, value, label}, myth {myth, fact, reveal}, quiz {question, options, answer, reveal},
point {n?, title, rows [[label,text]], reveal[]}, compare {title, vs?, bad [label,text], good [label,text], reveal},
timeline {title, items [[label,text]], reveal[]}, cta {kit, rows?, button?}. Chaque scène a « say » (sous-titres) et « tts » optionnel
(prononciation : montants en toutes lettres, sigles épelés). Le domaine du site est lu automatiquement.
Longueurs : 35 à 50 mots, 13 à 19 s ; réel B et NEWS 30 à 45 mots. Le script affiche secondes et mots : ajuster si hors bornes.
QA : `python3 qa.py out/.../x.mp4 /tmp/qa.png` (images à 1,9 s, 30, 50, 70, 97 %) puis regarder la planche.
Sorties : out/AAAA-MM-JJ/reel-A.mp4, reel-B.mp4, paws-reel.mp4, scholar-reel.mp4.

## Étape 5 : carrousels
`python3 make_carousel.py spec.json` : slides cover {eyebrow,title,emph,sub}, list {title,rows}, item {n,title,fact,body}, cta {kit,price,rows,line}.
TVB : prefix carousel (6 à 8 slides). 5 bis Scholar lundi/jeudi : prefix scholar-carousel. JPEG qualité 90, 1080x1350.
Ne pas inventer le contenu des kits dans les slides CTA.

## Étape 6 : légendes
captions.json : accroche dans les 125 premiers caractères, 3 à 5 hashtags, « Save this » ou « Send this to… » + « Link in bio »,
jamais « Comment KIT », sources nommées dans le texte quand un chiffre est cité, aucun tiret quadratin ni moyen.

## Étape 7 : épingle vidéo Pinterest (11:30 Paris, pas le dimanche)
Réel = (jour de l'année mod 3) : 0 visa réel A, 1 paws, 2 scholar. Copie dans pinterest/.
Procédure Brave : fr.pinterest.com/abroadready/_created/ (scroll) pour vérifier l'absence d'épingle vidéo du jour ; pin-creation-tool,
attendre 16 s, find file input, file_upload (origin https://fr.pinterest.com), attendre 20 s ; titre #storyboard-selector-title et lien #WebsiteField
avec le setter natif ; clic vers (1116,340) puis taper la description ; tableau : clic (1116,577), champ de recherche (1116,226), taper, clic
sur le résultat vers (1033,292) (le tableau par défaut peut être celui de la veille) ; attendre 30 s, recharger, rouvrir le brouillon (200,280)
jusqu'à `document.querySelector('video').readyState==4` ; cases à cocher toutes false ; Publier (1466,120) ; fermer la promo par son X (984,50),
ne jamais cliquer le toast « Afficher » (ouvre le Chrome Web Store). Relever l'ID de l'épingle sur _created et vérifier titre, lien + UTM, tableau.
Échec Brave : un nouvel essai à 12:30, puis signaler. (Brave injoignable à 11:30 et 12:30 les 10 et 11/12 ; proposition de passer à 10:00 sans réponse.)

## Étape 8 : Shorts YouTube (09:45 Paris)
out/AAAA-MM-JJ/shorts.json + copies visa-A.mp4, visa-B.mp4, paws.mp4, scholar.mp4. Viewport 702 de haut.
youtube.com/channel_switcher?next=%2Fupload puis clic sur la chaîne : TVB (1096,214), Paws (784,214) (parfois à refaire), Scholar (492,282), Mathieu Silva (784,154).
Paws et Scholar arrivent sur « Petit problème » : aller sur studio.youtube.com/channel/<ID>/videos/upload?d=ud.
find « hidden file input in upload dialog », file_upload (origin https://studio.youtube.com).
Titre : JS focus `#textbox[0]` (querySelectorAll('#textbox')[0].focus()), ctrl+a, taper. Description : focus `#textbox[1]`, taper, Entrée Entrée, hashtags.
Clic (380,218), vérifier les deux champs en JS, puis :
```
const w=ms=>new Promise(s=>setTimeout(s,ms));const c=n=>{const e=document.querySelector(`[name="${n}"]`);if(e){e.click();return n+' ok'}return n+' missing'};const r=[c('VIDEO_MADE_FOR_KIDS_NOT_MFK')];document.querySelector('#toggle-button').click();await w(1500);r.push(c('VIDEO_PAID_PRODUCT_PLACEMENT_NO'),c('VIDEO_HAS_ALTERED_CONTENT_NO'));for(let i=0;i<3;i++){document.querySelector('#next-button').click();await w(1500)}r.push(c('PUBLIC'));await w(1000);r.push([...document.querySelectorAll('a')].map(a=>a.href).find(h=>h.includes('youtube.com/shorts/')));document.querySelector('#done-button').click();await w(8000);r.push(document.body.innerText.includes('Vidéo mise en ligne')?'published':'check');r.join(' | ')
```
Fermer la confirmation (962,620) ou la fenêtre de traitement (960,480). Si « check » : attendre la fin de « Importation 94% » avant de quitter.
Un navigate qui change de site se fait seul, jamais dans un browser_batch. Vérifier chaque Short (document.title), remettre Mathieu Silva
comme chaîne active, fermer l'onglet. Échec Brave : un essai à 11:50, puis donner titres et descriptions à Mathieu.

## Étape 9 : publication automatique (dépôt tvb-social)
Pull : `git fetch -q --depth=5 origin main && git reset -q --hard origin/main`. Push : `git -c push.negotiate=true push -q origin HEAD:main`.
Commit terminé par les lignes Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com> et Claude-Session (URL de la session).
Médias dans queue/AAAA-MM-JJ/ (reel-A.mp4, reel-B.mp4, scholar-reel.mp4, paws-reel.mp4, carousel-0N.jpg, scholar-carousel-0N.jpg).
Élément : id AAAA-MM-JJ-reel-A / -scholar-reel / -carousel / -scholar-carousel / -paws-reel / -reel-B, account tvb|scholar|paws, type reel|carousel,
media (liste), publish_at ISO Z, instagram, story, facebook true, status pending, note, caption, fb_caption, alt_text (liste par slide pour les carrousels).
Horaires UTC : reel A 13:00 (IG + story + FB), Scholar reel 15:00 (IG + story + FB), carrousel TVB 17:00 (IG + FB), carrousel Scholar 19:00 (IG + FB, lundi/jeudi),
Paws 21:00 (FB seulement, fb_caption avec l'URL de la page du kit + UTM), reel B 23:00 (FB seulement).
fb_caption : « Link in bio » remplacé par https://<site>/?utm_source=facebook&utm_medium=social&utm_campaign=page_post.
Contrôles : pas d'id en double, médias pending présents. Après le push : queue.json sans "error", `gh run list -w "Publish to Instagram"`,
permalinks de la veille dans le compte rendu. Blocage « API access blocked » ou action bloquée : éléments en "hold" et alerte en tête.

## Étape 10 : livraison
SendUserFile des MP4 et des slides, compte rendu en français avec sources, puis send_later Shorts (09:45) et Pinterest (11:30) après list_triggers.
Mettre à jour log.json (une entrée par jour : sujets, sources, échanges de sujet, IDs Shorts, épingle, permalinks).
Copier les outils modifiés dans tvb-social/tools/reels/ et pousser.
