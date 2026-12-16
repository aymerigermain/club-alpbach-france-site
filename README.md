# Site du Club Alpbach France

Copie statique du site Webflow (clubalpbachfrance.webflow.io), hébergée sur GitHub Pages
après la fin de l'abonnement Webflow (décembre 2026).

- `site/` : le site publié (pages en `.html`, images et styles sous `site/assets/`)
- `tools/mirror.py` : recopie le site depuis Webflow (`python3 -I tools/mirror.py site [pages orphelines…]`)
- `tools/postprocess.py` : retire le badge Webflow, remplace le formulaire newsletter, ajoute `CNAME`
- `tools/serve.py` : aperçu local (`python3 -I tools/serve.py site 8123`)

Le formulaire de la lettre d'information ouvre un mail vers secretariat@clubalpbachfrance.fr.
