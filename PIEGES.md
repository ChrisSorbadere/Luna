# PIEGES — Luna

## À retenir
(10 lignes max, les plus importantes en haut)
- [2026-12-22] Pas de nouvel APK sans accord de Chris : `apk.yml` se lance dès qu'on touche `package.json`, `package-lock.json`, `capacitor.config.json` ou `android/` — Faire plutôt : pour une version web, changer seulement `APP_VERSION` (index.html), `version.json` et `CACHE_NAME` (sw.js) ; « natif » reste à 3.
- [2026-12-22] Rien d'extérieur ne doit bloquer le démarrage (les polices Google faisaient revenir l'APK à la 9.3 sur réseau lent) — Faire plutôt : tout embarquer, `fetchT()` avec délai pour chaque service, `LiveUpdate.ready()` en toute fin de script.
- [2026-12-22] Heures : tout s'affiche à l'heure du LIEU — Faire plutôt : `mk()`, `gY/gM/gD/gH()`, `fr()`, `fmtTime()` ; jamais `getHours()` ni `new Date(a, m, j)` directement, sauf les heures calmes des alertes (heure du téléphone).
- [2026-12-22] Toutes les applis de Chris partagent la même adresse web — Faire plutôt : dans `sw.js`, ne toucher qu'aux caches `luna-…`.
- [2026-12-22] Chris aime une carte dégagée et peu de messages ; boutons Zodiaque et Constellations toujours séparés — Faire plutôt : aucun message de confirmation après un appui, noms de constellations seulement par ces boutons ou en zoomant.
- [2026-12-22] Identifiants d'événements : date universelle (`uk()`), jamais la date locale, sinon double alerte en voyage.
- [2026-12-22] Mode rouge = filtre qui ne garde que le canal rouge : un vert ou un bleu y devient sombre — Faire plutôt : dans `html.red` et `drawSkyNow` (`rouge`), n'utiliser que du blanc, du gris clair et du noir ; un bouton allumé est clair, un éteint est sombre.
- [2026-12-22] Avant toute publication : `python3 tests/astronomie.py` et `python3 tests/robustesse.py` doivent finir par « TOUT EST BON » ; partie Android : pousser une branche `essai/…`, lire la branche `essai-captures`, puis supprimer les deux.

## Pièges rencontrés
- [2026-12-22] Accueil : le titre LUNA passait à la ligne (« LUN / A ») en texte agrandi après l'ajout de l'œil ; `fitLogo()` l'ajuste — toute nouvelle icône dans cet en-tête doit passer l'essai « titre sur une ligne ».
- [2026-12-22] Lune de la nuit : prendre `moonNight(base)`, pas `moonDay()` du jour ou du lendemain (heures fausses d'environ 1 h).
- [2026-12-22] Une orbite ISS de plus de 7 jours donne des heures fausses : ne rien afficher plutôt que d'afficher faux.
- [2026-12-22] Launch Library : `net` est toujours une heure précise, même quand la date est inconnue ; lire `net_precision` et le statut (`launchPrec()`).
- [2026-12-22] LiveUpdate : après un échec de démarrage, retour à la version embarquée dans l'APK ; la version refusée est notée (`luna_majRefusee`) pour ne pas être reproposée en boucle.
- [2026-12-22] La boussole Android donne le nord magnétique : 15° d'écart aux Antilles, corrigé par `declinaison()` (modèle WMM 2025, à remplacer en 2030).
- [2026-12-22] Fiches des missions (`MISSIONS`) écrites à la main : les revérifier à chaque grosse mise à jour, avec `MISSIONS_DATE`.
- [2026-12-20] Position : essais successifs réseau, GPS, puis position récente ; le message d'erreur dit la vraie cause.
