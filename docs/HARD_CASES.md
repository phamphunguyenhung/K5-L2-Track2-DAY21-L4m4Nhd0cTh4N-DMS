---
status: ACTIVE_SSOT
ttl: 30d
owner: lead-dms-annotation-engineer
created: 2026-12-07
expires: 2027-01-06
---

# DMS Hard Cases Reference (14 Canonical Scenarios)

All decisions below strictly follow **Observation-First Annotation** (`docs/DMS_ANNOTATION_GUIDELINE.md`) and `config/taxonomy.v1.1.yaml`.

| # | Hard Case | Frame State (`face_state`) | Event Handling | Landmark Visibility | `review_reason` & `can_review` |
|---|---|---|---|---|---|
| 1 | **Clear glasses** (eyelids visible) | Label `eye_left`/`eye_right` normally (`open`/`half`/`closed`). | Normal event rules. | `visible` (unless rim blocks specific point -> `occluded`, `glasses`). | `none`, `false` (unless glare). |
| 2 | **Sunglasses** (opaque) | `eye_left=occluded`, `eye_right=occluded`, `eye=occluded`. | `eyes_closed_event=unknown` (never infer closed). | Eye/brow points behind lenses -> `outside` (no basis) or `occluded` if frame contour gives clear basis; `visibility_reason=sunglasses`. | `occlusion`, `true`. |
| 3 | **Face mask** | `mouth=occluded`. | `yawn_event=unknown`. | `moingoai`, `moitrong` (and lower `songmui` if covered) -> `outside` (opaque mask), `visibility_reason=mask`. | `occlusion`, `true`. |
| 4 | **Hand covering face** | Covered region -> `occluded`; visible region labeled normally. | Event for covered region -> `unknown`; do not bridge across gap. | `occluded` if contour/symmetry allows estimation, else `outside`; `visibility_reason=hand`. | `occlusion`, `true`. |
| 5 | **IR glare / lens reflection** | If eyelid border cannot be read -> `unknown` (do NOT guess `closed` or `open`). | `eyes_closed_event=unknown`. | `occluded` or `outside` depending on local visibility; `visibility_reason=glasses` or `other`. | `occlusion` or `blur`, `true`. |
| 6 | **Motion blur** | If state cannot be reliably determined -> `unknown`. | Break/unknown on unreadable frames. | Unreliable points -> `occluded`/`outside`, `visibility_reason=blur`. | `blur`, `true`. |
| 7 | **Low light / underexposure** | Label only features with clear contrast; otherwise `unknown`. | `unknown` where unobservable. | `outside` or `occluded` if contours remain estimable; `visibility_reason=other`. | `blur` or `other`, `true`. |
| 8 | **Profile / steep head turn** | `head=left` or `right` (image space). Far-side eye may be `occluded` if hidden behind nose bridge. | If far eye is `occluded`, `eye=occluded` -> `eyes_closed_event=unknown`. | Far-side points: `occluded` if estimable from anatomy, else `outside`; `visibility_reason=pose`. | `occlusion`, `true` (if far eye occluded). |
| 9 | **One eye closed, one open/half** | Label `eye_left`, `eye_right` individually; `eye=unknown` per official rule. | `eyes_closed_event=unknown` (not `eye=closed`). | Label both eyes accurately (`visible`). | `asymmetric`, `true`. |
| 10 | **Face out of frame** | Toggle CVAT track **`outside`** (`dms_lab` normalizes to `unknown`/None). | Never bridge events across `outside`. | Points outside image -> `outside`, `visibility_reason=out_of_image`. | `missing_frame` / `other` on adjacent boundary if needed. |
| 11 | **Talking vs. Yawning** | Inspect temporal sequence (`+-15..30` frames). Rapid syllable articulation -> `talk`; slow wide jaw drop + sustained peak -> `yawn`. | `yawn_event=true` only if `mouth=yawn` continuously `>= 30` frames (`>= 1.0 s`). | `visible` (`moingoai`, `moitrong` follow actual lip contours). | `ambiguous_action`, `true` if borderline. |
| 12 | **Brief glance at phone (< 1 s)** | `gaze=phone` during glance frames. | `phone_event=false` (does not meet `>= 30` frames @ 30 FPS). | Normal landmark rules. | `none`, `false`. |
| 13 | **Head down, phone not visible** | `head=down`, `gaze=other` (or `unknown` if target completely ambiguous). **NEVER** label `gaze=phone`. | `phone_event=false` (or `unknown` if `gaze=unknown`). | Normal landmark rules. | `ambiguous_target`, `true` if unclear. |
| 14 | **Action truncated at clip start/end** | Label observed frames normally. | Set `true` on observed frames. If `< min_frames`, add `review_reason=partial_event` (`status=pending`). Record `partial_start`/`partial_end` in sidecar. | Normal landmark rules. | `partial_event`, `true` (when `< min_frames`). |
