"""Photo quality gate - a HYPOTHESIS, not a verdict.

The maker photographs the new piece beside the approved reference piece in ONE
photo (reference on the LEFT), on a plain background. Because both pieces share
the same light, camera and white balance, comparing them within one image is far
more robust than comparing against a stored studio photo.

We measure: CIEDE2000 between the two pieces' mean colours (Lab, D65), and the
size ratio of their silhouettes (the reference is the scale). Gross mismatches
raise FLAGS. Nothing here rejects a lot or reduces pay: the coordinator decides.

What it cannot do (docs/LIMITS.md): prove handmade origin, catch fine defects,
cope with cluttered backgrounds or very similar foreground/background colours.
Thresholds below are ASSUMED and must be calibrated on pilot photos.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import cv2
import numpy as np

from quality.ciede2000 import delta_e_2000

DELTA_E_FLAG = 10.0          # ASSUMED: "clearly different colour" in CIEDE2000 units
SIZE_RATIO_BAND = (0.85, 1.15)  # ASSUMED: silhouette height/area ratio vs the reference
MIN_AREA_FRAC = 0.01         # pieces must each cover >=1% of the frame


@dataclass
class GateResult:
    ok_to_review: bool
    flags: list[str] = field(default_factory=list)
    metrics: dict = field(default_factory=dict)
    note: str = ("hypothesis only: flags gross colour/size mismatch; does not prove handmade origin; "
                 "the coordinator decides")


def _segment(bgr: np.ndarray) -> np.ndarray:
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    gray = cv2.GaussianBlur(gray, (5, 5), 0)
    _, mask = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    h, w = mask.shape
    border = np.concatenate([mask[0, :], mask[-1, :], mask[:, 0], mask[:, -1]])
    if border.mean() > 127:  # background came out white: objects are dark, invert
        mask = cv2.bitwise_not(mask)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, k, iterations=2)
    return cv2.morphologyEx(mask, cv2.MORPH_OPEN, k, iterations=1)


def analyse_image(data: bytes) -> GateResult:
    arr = np.frombuffer(data, dtype=np.uint8)
    bgr = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if bgr is None:
        return GateResult(False, ["could not read the photo"])
    h, w = bgr.shape[:2]
    if max(h, w) > 2000:  # bound work on large uploads
        scale = 2000 / max(h, w)
        bgr = cv2.resize(bgr, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)
        h, w = bgr.shape[:2]
    mask = _segment(bgr)
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    big = [c for c in contours if cv2.contourArea(c) >= MIN_AREA_FRAC * h * w]
    if len(big) < 2:
        return GateResult(False, ["could not find two pieces; retake on a plain background, reference on the left"],
                          {"objects_found": len(big)})
    big = sorted(sorted(big, key=cv2.contourArea, reverse=True)[:2], key=lambda c: cv2.boundingRect(c)[0])
    lab = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB).astype(float)
    stats = []
    for c in big:
        m = np.zeros((h, w), np.uint8)
        cv2.drawContours(m, [c], -1, 255, thickness=-1)
        m = cv2.erode(m, np.ones((5, 5), np.uint8))  # avoid edge pixels mixing with background
        px = lab[m > 0]
        mean = px.mean(axis=0)
        # OpenCV 8-bit Lab: L*255/100, a+128, b+128 -> CIE Lab
        cie = np.array([mean[0] * 100 / 255, mean[1] - 128, mean[2] - 128])
        x, y, bw, bh = cv2.boundingRect(c)
        stats.append({"lab": cie.round(2).tolist(), "area": float(cv2.contourArea(c)), "height": bh, "width": bw})
    ref, new = stats
    de = float(delta_e_2000(ref["lab"], new["lab"]))
    area_ratio = new["area"] / ref["area"]
    height_ratio = new["height"] / ref["height"]
    flags = []
    if de > DELTA_E_FLAG:
        flags.append(f"colour differs from reference (CIEDE2000 {de:.1f} > {DELTA_E_FLAG})")
    lo, hi = SIZE_RATIO_BAND
    if not (lo <= height_ratio <= hi) or not (lo**2 <= area_ratio <= hi**2):
        flags.append(f"size differs from reference (height x{height_ratio:.2f}, area x{area_ratio:.2f})")
    return GateResult(True, flags, {"delta_e_2000": round(de, 2), "height_ratio": round(height_ratio, 3),
                                    "area_ratio": round(area_ratio, 3), "reference": ref, "new": new,
                                    "thresholds": {"delta_e": DELTA_E_FLAG, "size_band": SIZE_RATIO_BAND,
                                                   "basis": "ASSUMED, uncalibrated"}})


def analyse_media(svc, storage, check_id: str) -> dict:
    """Worker task: run the gate on a stored photo and record flags for coordinator review."""
    from db.models import MediaRecord, QualityCheckRecord

    with svc.tx() as s:
        qc = s.get(QualityCheckRecord, check_id)
        media = s.get(MediaRecord, qc.media_id)
        if media.deleted_at is not None:
            qc.status, qc.flags = "MEDIA_DELETED", ["photo deleted after consent withdrawal"]
            return {"check_id": check_id, "status": qc.status}
        r = analyse_image(storage.get(media.storage_key))
        qc.metrics, qc.flags = r.metrics, r.flags if r.ok_to_review else r.flags
        qc.status = "PENDING_REVIEW"
        return {"check_id": check_id, "flags": qc.flags, "status": qc.status}
