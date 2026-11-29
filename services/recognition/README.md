# Reconnaissance faciale sur CPU

Banc d'essai autonome pour comparer le détecteur et l'encodeur des packs InsightFace buffalo_s et buffalo_l à OpenCV YuNet + SFace. Le prototype produit le JSON de `faces.recognized` v1.0 décrit dans [le contrat](../../docs/CONTRACTS.md). Les décisions sont provisoires et le modèle et le seuil restent soumis à l'approbation de l'équipe.

## Installation

Depuis `services/recognition/`, avec Python 3.12 et une installation CPU propre.

```sh
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
mkdir -p models/buffalo_s models/buffalo_l
curl -fL https://github.com/deepinsight/insightface/releases/download/v0.7/buffalo_s.zip -o models/buffalo_s.zip
curl -fL https://github.com/deepinsight/insightface/releases/download/v0.7/buffalo_l.zip -o models/buffalo_l.zip
unzip -j models/buffalo_s.zip det_500m.onnx w600k_mbf.onnx -d models/buffalo_s
unzip -j models/buffalo_l.zip det_10g.onnx w600k_r50.onnx -d models/buffalo_l
curl -fL https://media.githubusercontent.com/media/opencv/opencv_zoo/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx -o models/face_detection_yunet_2023mar.onnx
curl -fL https://media.githubusercontent.com/media/opencv/opencv_zoo/main/models/face_recognition_sface/face_recognition_sface_2021dec.onnx -o models/face_recognition_sface_2021dec.onnx
```

Les poids préentraînés InsightFace sont réservés à la recherche non commerciale. SFace (2021dec) est sous Apache 2.0 et YuNet (2023mar) sous MIT. [InsightFace Model Zoo](https://github.com/deepinsight/insightface/blob/master/model_zoo/README.md) · [Licence SFace](https://github.com/opencv/opencv_zoo/blob/main/models/face_recognition_sface/LICENSE) · [Licence YuNet](https://github.com/opencv/opencv_zoo/blob/main/models/face_detection_yunet/LICENSE)

## Jeu d'essai

Le dossier `test_set/` se trouve à la racine du dépôt. Il contient 10 personnes fictives, 3 portraits JPEG par personne et 4 montages de groupe annotés. Chaque montage présente cinq personnes inscrites et une personne hors galerie. Les deux groupes de calibration couvrent les 10 identités inscrites, tout comme les deux groupes d’évaluation.

```text
test_set/
  references/<UUID de l'étudiant>/portrait-{1,2,3}.jpg
  groups/calibration-{1,2}.jpg
  groups/evaluation-{1,2}.jpg
  annotations.json
```

Chaque portrait de référence JPEG ou PNG doit contenir exactement un visage. Plusieurs portraits par personne sont possibles. Leurs embeddings unitaires sont moyennés puis renormalisés. Annotez tous les visages des photos de groupe avec `[x, y, largeur, hauteur]` en pixels dans l'image originale. Utilisez un UUID inscrit ou `null` pour une personne hors galerie. Gardez les prises de vue des références, de la calibration et de l'évaluation distinctes. Utilisez des photos autorisées et incluez des inconnus dans les deux ensembles.

```json
[
  {
    "image": "calibration.jpg",
    "split": "calibration",
    "faces": [
      {"bbox": [20, 30, 80, 90], "student_id": "00000000-0000-0000-0000-000000000001"},
      {"bbox": [150, 40, 75, 85], "student_id": null}
    ]
  },
  {
    "image": "evaluation.jpg",
    "split": "evaluation",
    "faces": [
      {"bbox": [90, 50, 80, 90], "student_id": "00000000-0000-0000-0000-000000000001"}
    ]
  }
]
```

Les trois portraits de chaque identité sont des variantes d’une même vignette ImageGen. Les montages de calibration et d’évaluation proviennent de deux éditions distinctes de la planche de départ. Les résultats servent à vérifier le pipeline avec des images synthétiques corrélées.

## Mesure

```sh
python benchmark.py --threads 1 --warmup 3 --repeat 5 --target-fpr 0 --update-readme
```

Chaque configuration tourne dans son propre processus, en série. La taille indique le côté du canevas carré du détecteur. Le rapport hauteur-largeur de l'image est préservé. La latence inclut le décodage JPEG/PNG, la détection, l'alignement, l'embedding et les comparaisons avec la galerie. Le chargement des poids, la construction de la galerie et le warm-up sont hors chronomètre. Le RSS est le maximum échantillonné toutes les 10 ms via psutil, en incluant le chargement et la galerie.

Le seuil est le plus petit pas de 0,0001 qui respecte la cible empirique en calibration pour le meilleur score de mauvaise identité de chaque détection. Le même seuil est appliqué aux images d'évaluation. Les distributions résument les scores cosinus contre la bonne identité (*genuine*) et contre les autres identités (*impostor*). Les scores d'inconnus incluent les détections sans annotation associée.

Une détection est associée au plus à une annotation via un recouvrement IoU d'au moins 0,50. « Correct » compte les identités acceptées exactes, « Faux » les identités acceptées erronées et « Manqué » les personnes inscrites sans identification correcte. Une acceptation erronée peut donc aussi donner lieu à un manqué. Les doublons d'identité sont mis en revue comme dans le CLI. La précision est correct/(correct + faux), le rappel est correct/(correct + manqué).

## Résultats locaux du 29 novembre 2026

Mesures sur le poste de développement Linux équipé d’un Intel Core i5-1245U.

<!-- benchmark:start -->

CPU x86_64 · Python 3.12.3 · OpenCV 5.1.0 · ONNX Runtime 1.32.0 · 1 thread(s) · 3 warm-up · 5 répétitions/photo.

| Modèle | det_size | ms/photo | RSS max (Mio) | Correct | Faux | Manqué | Précision | Rappel | Doublons en revue |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| buffalo_s | 320 | 221.0 | 121.7 | 9 | 0 | 1 | 100.0% | 90.0% | 2 |
| buffalo_s | 640 | 277.5 | 153.1 | 9 | 0 | 1 | 100.0% | 90.0% | 2 |
| buffalo_l | 320 | 3273.7 | 450.5 | 9 | 0 | 1 | 100.0% | 90.0% | 2 |
| buffalo_l | 640 | 3283.1 | 438.0 | 9 | 0 | 1 | 100.0% | 90.0% | 2 |
| yunet_sface | 320 | 181.6 | 189.4 | 10 | 0 | 0 | 100.0% | 100.0% | 0 |
| yunet_sface | 640 | 208.1 | 193.3 | 9 | 0 | 1 | 100.0% | 90.0% | 2 |

Cible de faux positifs en calibration = 0.00%. Évaluation sur 2 photo(s).

| Modèle | det_size | Seuil | Faux scores calibration | Faux scores évaluation | Faux scores inconnus | Genuine (n / min / médiane / max) | Impostor (n / min / médiane / max) |
|---|---:|---:|---:|---:|---:|---|---|
| buffalo_s | 320 | 0.3664 | 0/12 | 1/12 | 1/2 | 10 / 0.806 / 0.870 / 0.903 | 110 / 0.001 / 0.126 / 0.397 |
| buffalo_s | 640 | 0.3568 | 0/12 | 1/12 | 1/2 | 10 / 0.806 / 0.865 / 0.916 | 110 / -0.007 / 0.126 / 0.397 |
| buffalo_l | 320 | 0.3826 | 0/12 | 2/12 | 1/2 | 10 / 0.769 / 0.875 / 0.903 | 110 / 0.002 / 0.152 / 0.439 |
| buffalo_l | 640 | 0.4049 | 0/12 | 1/12 | 1/2 | 10 / 0.823 / 0.873 / 0.900 | 110 / 0.012 / 0.149 / 0.441 |
| yunet_sface | 320 | 0.4913 | 0/12 | 0/12 | 0/2 | 10 / 0.793 / 0.850 / 0.898 | 110 / 0.050 / 0.242 / 0.481 |
| yunet_sface | 640 | 0.4836 | 0/12 | 2/12 | 1/2 | 10 / 0.755 / 0.859 / 0.906 | 110 / 0.070 / 0.234 / 0.510 |

**Choix sur ce jeu** — yunet_sface à 320, seuil expérimental 0.4913. Classement par erreurs d'identité, manqués, mémoire puis latence.

<!-- benchmark:end -->

## Mesures sur la VM Azure (DevStack, 1 thread, 3 warm-up, 5 répétitions)

| Modèle | det_size | ms/photo | RSS max (Mio) | Correct | Faux | Manqué |
|---|---:|---:|---:|---:|---:|---:|
| buffalo_s | 320 | 61.5 | 127.5 | 9 | 0 | 1 |
| buffalo_s | 640 | 68.8 | 156.4 | 9 | 0 | 1 |
| buffalo_l | 320 | 369.2 | 457.2 | 9 | 0 | 1 |
| buffalo_l | 640 | 466.7 | 467.2 | 9 | 0 | 1 |
| yunet_sface | 320 | 73.2 | 193.4 | 10 | 0 | 0 |
| yunet_sface | 640 | 83.4 | 197.9 | 9 | 0 | 1 |

Pour `yunet_sface` à 320 px, le seuil calibré avec une cible de 0 % de faux positifs est de **0.4913**. Les scores cosinus des paires de même identité (*genuine*) vont de 0.793 à 0.898. Le maximum des paires d’identités différentes (*impostor*) est de 0.481.

## Choix du modèle

Le modèle retenu est **`yunet_sface` à 320 px**. C’est la seule configuration qui a reconnu les 10 visages attendus sans faux ni manqué. Elle traite une photo en environ 73 ms et atteint 193 Mio de RSS sur la VM. Les poids SFace sont sous Apache 2.0 et ceux de YuNet sous MIT. L’usage des poids préentraînés InsightFace est limité à la recherche non commerciale.

`buffalo_l` est écarté. À 320 px, il est environ cinq fois plus lent et manque une des dix identités attendues. `buffalo_s` reste le plan B.

## Limites

Le jeu fourni est synthétique et a été validé par le professeur. L’évaluation couvre deux montages, avec dix visages inscrits au total et deux visages hors galerie. Le seuil de calibration (0.4913) est proche du score imposteur maximal (0.481).

Pour la production, prendre **environ 0.6** comme point de départ et recalibrer ce seuil sur de vraies photos de classe utilisées avec autorisation. Prévoir **environ 200 Mio de RAM par instance** du service, d’après le RSS mesuré sur la VM.

## Reconnaître une image

```sh
python recognize.py ../../test_set/groups/evaluation-1.jpg
```

Sans galerie, chaque visage détecté apparaît dans `matches` avec `student_id: null` et `decision: needs_review`. La confiance d'une comparaison est son score cosinus borné à [0, 1]. Le JSON est écrit sur stdout, le nombre de visages et le temps écoulé sur stderr. Fournissez `--session-id`, `--correlation-id`, `--photo-id` et `--recognition-job-id` pour reprendre les UUID du flux. Sans ces arguments, des UUID de démonstration sont générés. La révision du modèle est calculée sur les deux fichiers de poids. Dans un processus Python persistant, `get_model` réutilise une instance pour la configuration choisie.

### Exemples avec galerie

```sh
python recognize.py ../../test_set/groups/evaluation-1.jpg --model yunet_sface --det-size 320 \
  --references ../../test_set/references --threshold 0.4913
python recognize.py ../../test_set/groups/evaluation-2.jpg --model yunet_sface --det-size 320 \
  --references ../../test_set/references --threshold 0.4913
```

Résumé des deux sorties JSON (`matches`) :

| Image | `candidate` | Confiance des candidats | `needs_review` | Confiance du visage à vérifier |
|---|---:|---:|---:|---:|
| `evaluation-1.jpg` | 5 | 0.79 à 0.90 | 1 | 0.457 |
| `evaluation-2.jpg` | 5 | 0.80 à 0.87 | 1 | 0.362 |
