"""Compare face pipelines in isolated CPU processes and render a Markdown report."""

import argparse
import json
import math
import os
from pathlib import Path
import platform
import statistics
import subprocess
import sys
from threading import Event, Thread
from time import perf_counter
from uuid import UUID

for variable in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ[variable] = "1"

import cv2
import onnxruntime as ort
import psutil

from recognize import HERE, WEIGHTS, cosine_scores, get_model, load_gallery, model_arguments, read_image


def overlap(box, truth):
    x, y, w, h = box
    tx, ty, tw, th = truth
    intersection = max(0, min(x + w, tx + tw) - max(x, tx)) * max(
        0, min(y + h, ty + th) - max(y, ty)
    )
    return intersection / (w * h + tw * th - intersection)


def associate(faces, annotations):
    pairs = sorted(
        ((overlap(box, item["bbox"]), i, j)
         for i, (box, _) in enumerate(faces) for j, item in enumerate(annotations)),
        reverse=True,
    )
    assigned, used = {}, set()
    for iou, i, j in pairs:
        if iou < 0.5:
            break
        if i not in assigned and j not in used:
            assigned[i] = j
            used.add(j)
    return assigned


def evaluate(rows, threshold):
    correct = false = expected = withheld = 0
    for faces, annotations in rows:
        expected += sum(item["student_id"] is not None for item in annotations)
        accepted = [(truth, best) for truth, best, score, _ in faces if score >= threshold]
        # The CLI flags all duplicate identities for human review.
        occurrences = {}
        for _, best in accepted:
            occurrences[best] = occurrences.get(best, 0) + 1
        for truth, best in accepted:
            if occurrences[best] > 1:
                withheld += 1
            elif truth == best:
                correct += 1
            else:
                false += 1
    return correct, false, expected - correct, withheld


def score_photo(model, gallery, photo, repeat, rss_sample):
    image_path, annotations = photo
    trials = []
    for _ in range(repeat):
        start = perf_counter()
        faces = model.faces(read_image(image_path))
        scores = [cosine_scores(embedding, gallery) for _, embedding in faces]
        trials.append((perf_counter() - start) * 1000)
        rss_sample()
    assigned = associate(faces, annotations)
    predictions = []
    for i, comparisons in enumerate(scores):
        truth = annotations[assigned[i]]["student_id"] if i in assigned else None
        best = max(comparisons, key=comparisons.get)
        predictions.append((truth, best, comparisons[best], comparisons))
    return (predictions, annotations), trials


def load_photos(root, gallery):
    splits, used = {"calibration": [], "evaluation": []}, set()
    image_root = (root / "groups").resolve()
    for item in json.loads((root / "annotations.json").read_text()):
        path = (image_root / item["image"]).resolve()
        if not path.is_relative_to(image_root) or path in used:
            raise ValueError(f"Chemin hors dossier groups ou image répétée : {path}")
        used.add(path)
        for face in item["faces"]:
            x, y, w, h = face["bbox"]
            if not all(math.isfinite(value) for value in (x, y, w, h)) or min(x, y) < 0 or min(w, h) <= 0:
                raise ValueError(f"Rectangle invalide : {path}")
            if face["student_id"] is not None:
                face["student_id"] = str(UUID(face["student_id"]))
                if face["student_id"] not in gallery:
                    raise ValueError(f"Identité annotée absente des références : {path}")
        splits[item["split"]].append((path, item["faces"]))
    if not all(splits.values()):
        raise ValueError("Les deux ensembles calibration et evaluation sont requis")
    return splits


def distributions(rows):
    genuine, impostor, hardest, unknown = [], [], [], []
    for faces, _ in rows:
        for truth, _, _, scores in faces:
            negatives = [score for identity, score in scores.items() if identity != truth]
            impostor.extend(negatives)
            if negatives:
                hardest.append(max(negatives))
            if truth is not None:
                genuine.append(scores[truth])
            elif negatives:
                unknown.append(max(negatives))
    return genuine, impostor, hardest, unknown


def calibrate(rows, target):
    genuine, _, hardest, _ = distributions(rows)
    if not genuine or not hardest:
        raise ValueError("Calibration impossible sans scores genuine et impostor")
    # Ties at the boundary are rejected together. Round upward for a reusable CLI value.
    negatives = sorted(hardest, reverse=True)
    allowed = math.floor(len(negatives) * target)
    boundary = negatives[allowed]
    threshold = max(0.0, (math.floor(boundary * 10_000) + 1) / 10_000)
    if threshold > 1:
        raise ValueError("Aucun seuil cosinus admissible au taux de faux positifs demandé")
    return threshold, metric(hardest, threshold)


def metric(scores, threshold):
    if not scores:
        return "—"
    return f"{sum(score >= threshold for score in scores)}/{len(scores)}"


def summary(scores):
    if not scores:
        return "—"
    return f"{len(scores)} / {min(scores):.3f} / {statistics.median(scores):.3f} / {max(scores):.3f}"


def worker(args, name, size):
    process = psutil.Process()
    rss = []
    stop = Event()

    def sample():
        rss.append(process.memory_info().rss)

    def monitor():
        while not stop.wait(0.01):
            sample()

    sample()
    monitor_thread = Thread(target=monitor, daemon=True)
    monitor_thread.start()
    try:
        model = get_model(name, size, args.models_dir, args.threads)
        sample()
        gallery = load_gallery(model, args.test_set / "references")
        photos = load_photos(args.test_set, gallery)
        warm_images = [read_image(path) for path, _ in photos["calibration"][:args.warmup]]
        for i in range(args.warmup):
            image = warm_images[i % len(warm_images)]
            for _, embedding in model.faces(image):
                cosine_scores(embedding, gallery)
        del warm_images
        calibration = [score_photo(model, gallery, photo, 1, sample)[0]
                       for photo in photos["calibration"]]
        threshold, calibration_fp = calibrate(calibration, args.target_fpr)
        evaluation, trials = zip(*(score_photo(model, gallery, photo, args.repeat, sample)
                                   for photo in photos["evaluation"]))
        correct, false, missed, withheld = evaluate(evaluation, threshold)
        genuine, impostor, hardest, unknown = distributions(evaluation)
        sample()
    finally:
        stop.set()
        monitor_thread.join()
    return {
        "model": name, "size": size, "ms": statistics.mean(ms for photo in trials for ms in photo),
        "rss": max(rss) / 1024 ** 2, "correct": correct, "false": false, "missed": missed,
        "withheld": withheld, "threshold": threshold, "calibration_fp": calibration_fp,
        "evaluation_fp": metric(hardest, threshold), "unknown_fp": metric(unknown, threshold),
        "genuine": summary(genuine), "impostor": summary(impostor),
        "precision": f"{correct / (correct + false):.1%}" if correct + false else "—",
        "recall": f"{correct / (correct + missed):.1%}" if correct + missed else "—",
        "photos": len(evaluation),
    }


def report(results, args):
    lines = [
        f"CPU {platform.machine()} · Python {platform.python_version()} · OpenCV {cv2.__version__} "
        f"· ONNX Runtime {ort.__version__} · {args.threads} thread(s) · "
        f"{args.warmup} warm-up · {args.repeat} répétitions/photo.",
        "",
        "| Modèle | det_size | ms/photo | RSS max (Mio) | Correct | Faux | Manqué | Précision | Rappel | Doublons en revue |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in results:
        lines.append("| {model} | {size} | {ms:.1f} | {rss:.1f} | {correct} | {false} | {missed} | "
                     "{precision} | {recall} | {withheld} |".format(**row))
    lines.extend([
        "",
        f"Cible de faux positifs en calibration = {args.target_fpr:.2%}. "
        f"Évaluation sur {results[0]['photos']} photo(s).",
        "",
        "| Modèle | det_size | Seuil | Faux scores calibration | Faux scores évaluation | Faux scores inconnus | Genuine (n / min / médiane / max) | Impostor (n / min / médiane / max) |",
        "|---|---:|---:|---:|---:|---:|---|---|",
    ])
    for row in results:
        lines.append("| {model} | {size} | {threshold:.4f} | {calibration_fp} | {evaluation_fp} | "
                     "{unknown_fp} | {genuine} | {impostor} |".format(**row))
    best = min(results, key=lambda row: (row["false"], row["missed"], row["rss"], row["ms"]))
    lines.extend(["", f"**Choix sur ce jeu** — {best['model']} à {best['size']}, "
                  f"seuil expérimental {best['threshold']:.4f}. "
                  "Classement par erreurs d'identité, manqués, mémoire puis latence."])
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    model_arguments(parser)
    parser.add_argument("--test-set", type=Path, default=HERE.parents[1] / "test_set")
    parser.add_argument("--warmup", type=int, default=3)
    parser.add_argument("--repeat", type=int, default=5)
    parser.add_argument("--target-fpr", type=float, default=0.0)
    parser.add_argument("--update-readme", action="store_true")
    parser.add_argument("--worker", nargs=2, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if min(args.warmup, args.repeat) < 1 or not 0 <= args.target_fpr < 1:
        parser.error("Warm-up et répétitions positifs, taux cible dans [0, 1[")
    if args.worker:
        name, size = args.worker
        print(json.dumps(worker(args, name, int(size))))
        return

    command = [sys.executable, str(Path(__file__).resolve()), *sys.argv[1:]]
    results = []
    for name in WEIGHTS:
        for size in (320, 640):
            print(f"Mesure {name} à {size}…", file=sys.stderr)
            output = subprocess.check_output([*command, "--worker", name, str(size)], text=True)
            results.append(json.loads(output))
    markdown = report(results, args)
    print(markdown)
    if args.update_readme:
        path = HERE / "README.md"
        start, end = "<!-- benchmark:start -->", "<!-- benchmark:end -->"
        before, remainder = path.read_text().split(start, 1)
        _, after = remainder.split(end, 1)
        path.write_text(f"{before}{start}\n\n{markdown}\n\n{end}{after}")


if __name__ == "__main__":
    main()
