---
status: ACTIVE_SSOT
ttl: 30d
owner: lead-dms-annotation-engineer
created: 2026-12-07
expires: 2027-01-06
---

# Pretrained Model Mapping & Local QC Feasibility (Phase 5)

> **Policy (`AGENTS.md` §2 & `STUDENT_LAB.md` §4.4):** All pretrained models run **100% locally** as QC / proposal assistants ONLY. Never send frames/landmarks to external services. Never use model outputs as ground truth. Never use public LaPa ground-truth labels to cheat on real images.

## 1. Candidate Local Models Comparison

| Aspect | MediaPipe Face Landmarker (Tasks Vision) | LaPa-106 Landmark Detectors (e.g., InsightFace 2D106 / PFLD-106) | Local DMS State / Gaze Models (e.g., 6DRepNet / L2CS-Net / MobileNetV3-Eye) |
|---|---|---|---|
| **Output Schema** | 478 3D normalized landmarks `(x, y, z)` + 52 ARKit blendshapes + facial transformation matrix | 106 2D `(x, y)` facial landmarks | Head pose (yaw, pitch, roll), gaze vector, or binary eye/mouth state logits |
| **Landmark Topology** | Dense mesh (`468` face + `10` iris); eyelids/lips form dense contours | 106-point WFLW/LaPa topology (eyebrows, nose, eyes, outer/inner lips, jawline) | N/A (classification / regression) |
| **Left/Right Convention** | Image-space left/right (`leftEye` in ARKit blendshapes is subject's left -> **MIRRORED** relative to image-left!) | Typically image-space `(x, y)`; must verify per checkpoint whether semantic names are subject-side or image-side | Pose/gaze conventions vary (camera-frame vs subject-frame); requires sign calibration |
| **RGB / IR Compatibility** | Trained on RGB; degrades on monochrome/IR glare and heavy occlusion | Trained on RGB (LaPa/WFLW); degrades on IR cabin footage | Depends on training domain (RGB vs NIR); domain gap on synthetic cartoon drivers |
| **Mapping to Day 21 50-Point Schema** | **Partial / Topological:** Can map eye corners, eyelids, brows, nose bridge, outer/inner lips via verified anatomical index table (NOT sequential IDs). No native `occluded`/`outside` flag. | **High:** LaPa 106-pt shares exact structural groups (brows, nose bridge, 8-pt eyes, 12-pt outer lip, 8-pt inner lip) after dropping jawline (`0–32`) and verifying point order. | **N/A** (no 50-pt landmarks) |
| **Mapping to State Attributes** | Blendshapes (`eyeBlinkLeft/Right`, `jawOpen`, `mouthClose`) give noisy QC hints for `eye`, `mouth`; head matrix gives `head` hint; iris gives rough `gaze` hint. | Can compute EAR / MAR geometrically from mapped points for QC flags only. | Head pose -> `head` hint; gaze vector -> rough `gaze` hint (cannot distinguish `phone` vs `lap` without object context). |
| **Unmappable Elements** | `occluded` vs `outside`, `visibility_reason`, `yawn` vs `talk` temporal distinction, `gaze=phone` vs `other`, `review_reason`. | `occluded` vs `outside`, `visibility_reason`, all temporal events. | `review_reason`, `partial_event`, asymmetric eye rules, `unknown` vs `occluded`. |
| **Failure Cases** | Steep profile (`>60 deg`), sunglasses, face mask, motion blur, synthetic/cartoon faces, IR glare. | Heavy occlusion, sunglasses, low-light cabin IR, cartoon domain gap. | Synthetic drivers, glasses glare, occluded eyes/mouth, ambiguous lap-vs-phone gaze. |
| **License** | Apache-2.0 | Varies by repo (InsightFace: MIT code, non-commercial weights; PFLD: MIT/academic) | Varies (MIT / Apache-2.0 / GPL — check per repo before use) |
| **Local Runtime & VRAM** | CPU / GPU via `mediapipe` (`~50–150 MB` RAM, `< 1 GB` VRAM or CPU-only `~15–30 ms/frame`) | ONNXRuntime CPU/GPU (`~20–100 MB` model, `< 0.5 GB` VRAM) | PyTorch / ONNXRuntime (`< 1 GB` VRAM) |

---

## 2. Topological Mapping Rules (Mandatory Before Any QC Use)

1. **Never map by raw point index:** Always plot mapped points over 3–5 annotated frames and visually verify anatomical correspondence (`14` = image-left outer eye corner, `18` = image-left inner eye corner, `30` = image-left mouth corner, `36` = image-right mouth corner).
2. **Respect image-space left/right:**
   - MediaPipe ARKit blendshape `eyeBlinkLeft` corresponds to the **subject's anatomical left eye** (which is **image-right / `eye_right`** on a front-facing camera!). Never invert `eye_left` and `eye_right`.
3. **Single Shared Worker:** If running local inference for Bonus E or QC, use one shared worker process and cache outputs to disk; never spawn 10 concurrent model instances across 10 subagents.
4. **EAR QC Formula (`config/skeleton50.yaml`):**
   - Official 2-pair EAR:
     - Left (`mattrai`): `(|p15 - p21| + |p17 - p19|) / (2 * |p14 - p18|)`
     - Right (`matphai`): `(|p23 - p29| + |p25 - p27|) / (2 * |p22 - p26|)`
   - Extended 3-pair EAR (optional QC): average of `|15-21|, |16-20|, |17-19|` normalized by `|14-18|` (and `|23-29|, |24-28|, |25-27|` by `|22-26|`).
   - Only compute when all 6 (or 8) points of that eye are `visible` and `|corner_outer - corner_inner| > 0`.
