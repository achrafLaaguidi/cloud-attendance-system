"""CPU face detection, embedding and local faces.recognized event output."""

import argparse
from collections import Counter
from datetime import datetime, timezone
from functools import cached_property
from hashlib import sha256
import json
from pathlib import Path
import sys
from threading import Lock
from time import perf_counter
from uuid import UUID, uuid4

import cv2
import numpy as np
import onnxruntime as ort

HERE = Path(__file__).resolve().parent
WEIGHTS = {
    "buffalo_s": ("buffalo_s/det_500m.onnx", "buffalo_s/w600k_mbf.onnx"),
    "buffalo_l": ("buffalo_l/det_10g.onnx", "buffalo_l/w600k_r50.onnx"),
    "yunet_sface": ("face_detection_yunet_2023mar.onnx", "face_recognition_sface_2021dec.onnx"),
}
IMAGE_SUFFIXES = {".jpeg", ".jpg", ".png"}
ARCFACE_POINTS = np.array(
    [[38.2946, 51.6963], [73.5318, 51.5014], [56.0252, 71.7366],
     [41.5493, 92.3655], [70.7299, 92.2041]], dtype=np.float32
)


def read_image(path):
    image = cv2.imread(str(path))
    if image is None:
        raise ValueError(f"Image illisible : {path}")
    return image


def unit(vector):
    norm = np.linalg.norm(vector)
    if not np.isfinite(norm) or norm == 0:
        raise ValueError("Vecteur facial invalide")
    return vector / norm


class FaceModel:
    def __init__(self, name, size, root, threads):
        self.name = name
        self.size = size
        self.paths = [root / path for path in WEIGHTS[name]]
        for path in self.paths:
            if not path.is_file():
                raise FileNotFoundError(path)
        cv2.setNumThreads(threads)
        cv2.ocl.setUseOpenCL(False)
        detector, recognizer = map(str, self.paths)
        self.lock = Lock()
        if name == "yunet_sface":
            self.detector = cv2.FaceDetectorYN.create(detector, "", (size, size), 0.5)
            self.recognizer = cv2.FaceRecognizerSF.create(recognizer, "")
        else:
            options = ort.SessionOptions()
            # The SCRFD output metadata describes 640 px even on a dynamic 320 px run.
            options.log_severity_level = 3
            options.intra_op_num_threads = threads
            options.inter_op_num_threads = 1
            self.detector, self.recognizer = [
                ort.InferenceSession(path, options, providers=["CPUExecutionProvider"])
                for path in (detector, recognizer)
            ]
            self.centers = {}
            for stride in (8, 16, 32):
                grid = np.indices((size // stride, size // stride))[::-1]
                centers = grid.reshape(2, -1).T * stride
                self.centers[stride] = np.repeat(centers, 2, axis=0)

    @cached_property
    def version(self):
        digest = sha256()
        for path in self.paths:
            with path.open("rb") as stream:
                for block in iter(lambda: stream.read(1024 * 1024), b""):
                    digest.update(block)
        return "sha256:" + digest.hexdigest()

    @staticmethod
    def infer(session, image, mean, scale):
        blob = cv2.dnn.blobFromImage(image, scale, mean=(mean,) * 3, swapRB=True)
        return session.run(None, {session.get_inputs()[0].name: blob})

    def scrfd(self, canvas):
        # The two pinned SCRFD graphs expose score, box and landmark heads by stride.
        outputs = self.infer(self.detector, canvas, 127.5, 1 / 128)
        boxes, landmarks, scores = [], [], []
        for level, (stride, centers) in enumerate(self.centers.items()):
            confidence = outputs[level].reshape(-1)
            keep = confidence >= 0.5
            if not keep.any():
                continue
            center = centers[keep]
            offsets = outputs[level + 3].reshape(-1, 4)[keep] * stride
            xy = center - offsets[:, :2]
            wh = center + offsets[:, 2:] - xy
            boxes.extend(np.column_stack((xy, wh)).tolist())
            points = outputs[level + 6].reshape(-1, 5, 2)[keep] * stride
            landmarks.extend(points + center[:, None, :])
            scores.extend(confidence[keep].tolist())
        selected = cv2.dnn.NMSBoxes(boxes, scores, 0.49, 0.4)
        return [(boxes[i], landmarks[i]) for i in np.asarray(selected, dtype=int).flat]

    def faces(self, image):
        height, width = image.shape[:2]
        scale = self.size / max(height, width)
        new_w, new_h = max(1, round(width * scale)), max(1, round(height * scale))
        canvas = np.zeros((self.size, self.size, 3), dtype=np.uint8)
        canvas[:new_h, :new_w] = cv2.resize(image, (new_w, new_h))
        ratio = np.array([width / new_w, height / new_h], dtype=np.float32)
        results = []
        with self.lock:
            if self.name == "yunet_sface":
                _, rows = self.detector.detect(canvas)
                for row in (() if rows is None else rows):
                    original = row.copy()
                    original[:14] *= np.tile(ratio, 7)
                    aligned = self.recognizer.alignCrop(image, original)
                    embedding = self.recognizer.feature(aligned).reshape(-1)
                    results.append((original[:4], unit(embedding)))
            else:
                for box, points in self.scrfd(canvas):
                    matrix, _ = cv2.estimateAffinePartial2D(
                        (points * ratio).astype(np.float32), ARCFACE_POINTS, method=cv2.LMEDS
                    )
                    if matrix is None:
                        continue
                    aligned = cv2.warpAffine(image, matrix, (112, 112))
                    embedding = self.infer(self.recognizer, aligned, 127.5, 1 / 127.5)[0]
                    results.append((np.asarray(box) * np.tile(ratio, 2), unit(embedding.reshape(-1))))
        return sorted(results, key=lambda face: tuple(face[0][:2]))


_model = None
_model_lock = Lock()


def get_model(name, size, root, threads):
    """Return the process singleton for the selected configuration."""
    global _model
    config = (name, size, root.resolve(), threads)
    with _model_lock:
        if _model is None:
            _model = (config, FaceModel(*config))
        if _model[0] != config:
            raise ValueError("Une autre configuration de reconnaissance est déjà chargée")
        return _model[1]


def load_gallery(model, references):
    gallery = {}
    for person in sorted(references.iterdir()):
        if not person.is_dir():
            continue
        student_id = str(UUID(person.name))
        embeddings = []
        for path in sorted(person.iterdir()):
            if path.suffix.lower() not in IMAGE_SUFFIXES:
                continue
            faces = model.faces(read_image(path))
            if len(faces) != 1:
                raise ValueError(f"Une référence doit contenir exactement un visage : {path}")
            embeddings.append(faces[0][1])
        if not embeddings or student_id in gallery:
            raise ValueError(f"Dossier de références vide ou UUID en double : {person}")
        gallery[student_id] = unit(np.mean(embeddings, axis=0))
    if not gallery:
        raise ValueError("Galerie vide")
    return gallery


def cosine_scores(embedding, gallery):
    return {key: float(np.clip(embedding @ reference, -1, 1)) for key, reference in gallery.items()}


def recognize_faces(model, image, gallery, threshold):
    matches = []
    for index, (_, embedding) in enumerate(model.faces(image)):
        scores = cosine_scores(embedding, gallery)
        student_id = max(scores, key=scores.get) if scores else None
        score = scores.get(student_id, 0.0)
        candidate = student_id is not None and score >= threshold
        matches.append({
            "face_index": index, "student_id": student_id if candidate else None,
            "confidence": max(0.0, score), "decision": "candidate" if candidate else "needs_review",
        })
    counts = Counter(match["student_id"] for match in matches)
    for match in matches:
        if counts[match["student_id"]] > 1:
            match["decision"] = "needs_review"
    return matches


def model_arguments(parser):
    parser.add_argument("--models-dir", type=Path, default=HERE / "models")
    parser.add_argument("--threads", type=int, choices=range(1, 9), default=1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    model_arguments(parser)
    parser.add_argument("image", type=Path)
    parser.add_argument("--model", choices=WEIGHTS, default="yunet_sface")
    parser.add_argument("--det-size", type=int, choices=(320, 640), default=320)
    parser.add_argument("--references", type=Path)
    parser.add_argument("--threshold", type=float)
    for name in ("session-id", "correlation-id", "photo-id", "recognition-job-id"):
        parser.add_argument(f"--{name}", type=UUID)
    args = parser.parse_args()
    ids = (args.session_id, args.correlation_id, args.photo_id, args.recognition_job_id)
    if any(ids) and not all(ids):
        parser.error("Fournir les quatre UUID ou aucun pour un essai local")
    if args.references and args.threshold is None:
        parser.error("--threshold est requis avec --references")
    if args.threshold is not None and not 0 <= args.threshold <= 1:
        parser.error("--threshold doit être compris entre 0 et 1")
    session_id, correlation_id, photo_id, job_id = (str(value or uuid4()) for value in ids)
    model = get_model(args.model, args.det_size, args.models_dir, args.threads)
    gallery = load_gallery(model, args.references) if args.references else {}
    started = perf_counter()
    try:
        matches = recognize_faces(model, read_image(args.image), gallery, args.threshold)
        status, error_code = "completed", None
    except (ValueError, cv2.error, ort.capi.onnxruntime_pybind11_state.Fail):
        matches, status, error_code = [], "failed", "IMAGE_PROCESSING_FAILED"
    elapsed_ms = (perf_counter() - started) * 1000
    print(json.dumps({
        "event_id": str(uuid4()), "event_type": "faces.recognized", "schema_version": "1.0",
        "occurred_at": datetime.now(timezone.utc).isoformat(), "session_id": session_id,
        "correlation_id": correlation_id,
        "payload": {
            "photo_id": photo_id, "recognition_job_id": job_id, "status": status,
            "model_id": model.name, "model_version": model.version, "matches": matches,
            "unmatched_face_count": sum(match["student_id"] is None for match in matches),
            "error_code": error_code,
        },
    }, allow_nan=False))
    print(f"{len(matches)} visage(s), {elapsed_ms:.1f} ms", file=sys.stderr)
    return int(status == "failed")


if __name__ == "__main__":
    sys.exit(main())
