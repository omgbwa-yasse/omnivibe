# Add-on Lecteur intégré (`viewer`)

Une fois l'add-on installé depuis le marketplace, cliquer sur un fichier ouvre une fenêtre de lecture plein écran au lieu de le télécharger :
- **PDF** : avec le lecteur du navigateur (pages, zoom, recherche, miniatures) ;
- **images** (JPG, PNG, WebP, GIF, BMP) : zoom à la molette ou aux boutons, déplacement à la souris, rotation ;
- **vidéos et sons** (MP4, WebM, Ogg, MP3, WAV, M4A) ;
- **texte et CSV**.

Les flèches ← → passent aux autres fichiers de la même page. Échap ferme la fenêtre. Les boutons Télécharger et Plein écran restent disponibles.

## Fonctionnement
- Le noyau du frontend (`components/file-viewer.tsx`) intercepte les clics sur les liens de fichier : un lien `download`, un lien `data-viewer`, ou un relais de fichier comme `/files/…` ou `…/file?…`. Il n'agit que si l'add-on est installé pour l'entité.
- Le fichier est lu par le **même relais** que le téléchargement : mêmes droits, même journal, et le jeton d'API ne quitte jamais le serveur. Le contenu est affiché depuis la mémoire du navigateur, sans adresse durable.
- Les formats qui peuvent contenir du code (SVG, HTML, XML…), les formats inconnus et les fichiers de plus de 200 Mo sont téléchargés normalement.
- Ctrl+clic, ou un lien marqué `data-no-viewer`, garde le téléchargement direct. Les exports (CSV, Excel, sauvegardes) ne sont jamais interceptés.

Désinstaller l'add-on rend aux liens leur comportement habituel.
