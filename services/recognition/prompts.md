# Prompts utilisés pour le banc d'essai

## Codex — demande de développement

> Contexte : projet cloud « cloud-attendance-system » (reconnaissance faciale pour la
> présence). Repo : https://github.com/achrafLaaguidi/cloud-attendance-system
> Lis d'abord CONTRACTS.md, README.md et prompts.md. Ne modifie rien en dehors de
> services/recognition/.
>
> Ta tâche : choisir et tester un modèle de reconnaissance faciale, CPU uniquement,
> sur une VM Azure avec peu de RAM (DevStack tourne déjà dessus).
>
> 1. Crée services/recognition/benchmark.py qui compare : InsightFace buffalo_s,
>    buffalo_l, et OpenCV YuNet + SFace.
> 2. Jeu de test dans test_set/ (références par personne + photos de groupe),
>    ignoré par git.
> 3. Pour chaque modèle et chaque det_size (320 et 640) : temps moyen par photo
>    (avec warm-up), RAM (RSS via psutil), puis correct / faux / manqué.
> 4. Calcule les similarités cosinus genuine vs impostor et propose le seuil avec
>    très peu de faux positifs.
> 5. Génère un tableau markdown (modèle, vitesse, mémoire, précision) et la
>    recommandation dans services/recognition/README.md, avec la note de licence
>    (InsightFace : usage non commercial ; SFace : Apache 2.0).
> 6. Crée recognize.py : charge le modèle une seule fois (singleton), prend une
>    image en argument, affiche les visages trouvés et le temps pris, dans un
>    format compatible avec faces.recognized de CONTRACTS.md.
> 7. requirements.txt minimal (onnxruntime CPU, opencv-python-headless).
> 8. Ajoute les prompts utilisés dans prompts.md. Commit sur une branche, ne pousse
>    pas sur master.

## ImageGen intégré — première version à deux identités inscrites

> Create a photorealistic identity reference sheet as one square image, an exactly aligned 3-column by 3-row grid of equal tiles with no margins, gaps, text or labels. Each tile shows one adult head centered within its tile, with ample space around the face. Each column contains the same distinct fictional adult in all three rows: left an adult woman with short auburn hair, center an adult man with black curly hair and a beard, right an adult woman with straight black hair and glasses. Top row frontal neutral registration portraits. Middle row different lighting, clothing and slight head turns. Bottom row different lighting and expressions, heads still centered. Keep identities consistent within each column and ensure faces never cross tile boundaries.

La planche source reste dans le dossier local ignoré `services/recognition/test_set/`. Le jeu actif se trouve dans le dossier `test_set/` à la racine.


## ImageGen intégré — jeu actif à dix identités inscrites

La planche de départ comprend seize adultes fictifs distincts, disposés dans une grille régulière de quatre lignes et quatre colonnes. Deux variantes générées à partir de cette planche conservent les visages et leur position dans la grille, avec des changements de vêtements, de fond ou d’expression. Les dix premières identités servent de références et les deux suivantes servent de visages hors galerie.

Les portraits de référence proviennent de la première planche : une vignette originale, une variante recadrée et corrigée en luminosité, puis une variante légèrement tournée. Les deux autres planches fournissent chacune deux montages annotés, respectivement pour la calibration et l’évaluation.
