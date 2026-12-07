---
status: ACTIVE_SSOT
ttl: 30d
owner: lead-dms-annotation-engineer
created: 2026-12-07
expires: 2027-01-06
---

# DMS Annotation Guideline (Unified Internal SSOT — Lab v1.1)

**Repository:** `VinUni-AI20k/K5-Track2-Day21-DMS` (commit `b5a03cf13103a3ca6f6b0ad95ea4824cacbbbe41`)  
**Official Schema Version:** `dms-lab-v1.1` (`config/taxonomy.v1.1.yaml`), `bai3-v1+lab-v1.1` (`config/skeleton50.yaml`)  
**Priority Rule:** Official repository guidelines (`STUDENT_LAB.md`, `RULES.md`, `AGENTS.md`, `config/*.yaml`) always take precedence over local extensions.

---

## 1. Core Annotation Principle: Observation-First

1. **Three-layer separation:**
   - **State:** Frame-level observable evidence (`eye_left`, `eye_right`, `eye`, `mouth`, `head`, `gaze`, `review_reason`, `can_review`).
   - **Event:** Continuous temporal interval meeting duration thresholds (`eyes_closed_event`, `yawn_event`, `phone_event`).
   - **Boundary:** Distinction between **actual boundary** (onset/offset observed) vs. **observed boundary** (truncated by clip start/end, tracked via `partial_start` / `partial_end`).
2. **No inference without visual evidence:** Never guess a certain state when occluded, blurred, glared, or out-of-frame. Use `occluded`, `unknown`, or track `outside`.
3. **Left / Right Convention (Image-Space):**
   - **ALWAYS** use **image left / image right** (*theo ảnh*), NOT the driver's anatomical left/right.
   - Applies to `eye_left` / `eye_right`, `head` (`left` / `right`), and all 7 landmark skeletons (`longmaytrai`, `longmayphai`, `mattrai`, `matphai`, `moingoai`, `moitrong`).

---

## 2. Timebase & Temporal Event Rules

- **Official CFR Timebase (`config/lab.yaml`):** `30/1` FPS (`33.333 ms/frame`), `frame_step: 1`, typical clip `16 s` = `480` frames (`0..479`).
- **Exact Rational Arithmetic (`dms_lab/timeutil.py`):** Duration is inclusive `n = end - start + 1`. Never compare thresholds using rounded floats.

| Event | CVAT Attribute | Evidence Condition | Official Threshold | Min Frames @ 30 FPS |
|---|---|---|---|---:|
| `eyes_closed` | `eyes_closed_event` | `eye == closed` continuously | `> 0.5 s` (`gt_half_s`) | **16** (15 frames = 0.500s is NOT enough) |
| `yawn` | `yawn_event` | `mouth == yawn` continuously | `>= 1.0 s` (`ge_1s`) | **30** |
| `phone` | `phone_event` | `gaze == phone` continuously | `>= 1.0 s` (`ge_1s`) | **30** |

### Event Boundary & Keyframe Placement
- Set `true` at `start` frame, and `false` at `end + 1` (if `end + 1` exists and is observable).
- **Short blinks / glances:** Keep frame state (`eye=closed`, `mouth=other_open`, `gaze=phone`), set event attribute = `false`.
- **Never bridge across `unknown`, `occluded`, or `outside`:** If evidence is interrupted, end the run; set event attribute = `unknown` on unobservable frames.
- **Clip-boundary truncation:**
  - `partial_start = (start == 0)`
  - `partial_end = (end == last_frame)`
  - If a boundary-touching run meets the duration threshold -> `true` (`status=confirmed`).
  - If a boundary-touching run is shorter than threshold -> still set `true` and add `review_reason=partial_event` (`dms_lab/events.py` classifies as `status=pending`, not counted as positive).
- Different event types may overlap; same event type must NOT overlap.

---

## 3. Frame-Level State Definitions (`face_state` track)

One rectangle track `face_state` per driver (`role=driver`, `driver_id` from `clips.csv`). Default for all selects is `unknown`.

### 3.1 Eyes (`eye_left`, `eye_right`, `eye`)
- **Eyelid coverage definition:**
  - `open`: eyelid covers `< 20%` of eye opening.
  - `half`: eyelid covers `20%` to `< 80%`.
  - `closed`: eyelid covers `>= 80%`.
  - `occluded`: covered by sunglasses, hand, hair, etc.
  - `unknown`: visible region too blurry or IR-glared to determine.
- **Official Aggregation Rule (`eye`):**
  1. Either eye `occluded` -> `occluded`
  2. Either eye `unknown` -> `unknown`
  3. Both `open` -> `open`
  4. Both `closed` -> `closed`
  5. `half` + (`open` or `half`) -> `half`
  6. `closed` + (`open` or `half`) -> `unknown` **AND** `review_reason=asymmetric`, `can_review=true`

### 3.2 Mouth (`mouth`)
- `closed`, `talk`, `yawn`, `other_open`, `occluded`, `unknown`.
- `yawn` requires inspecting surrounding frames (slow wide opening + sustained peak + closing), not any single open-mouth frame.
- Full face mask covering mouth -> `occluded` (`review_reason=occlusion`).

### 3.3 Head (`head`) & Gaze (`gaze`)
- `head`: `front`, `left`, `right`, `down`, `up`, `unknown` (`left`/`right` in image space).
- `gaze`: `road`, `mirror`, `cluster`, `side`, `phone`, `other`, `unknown`.
  - `phone`: ONLY when clearly looking at a visible phone.
  - Head down looking at lap without visible phone -> `gaze=other` (or `unknown` if target ambiguous).

### 3.4 Review Metadata
- `review_reason`: `none`, `occlusion`, `blur`, `asymmetric`, `ambiguous_target`, `ambiguous_action`, `partial_event`, `missing_frame`, `other`.
- `can_review`: `true` whenever `review_reason != none` or any field is `unknown`/`occluded`.
- When driver's face leaves frame -> toggle CVAT `outside` (do not drag previous state across).

---

## 4. 50-Point Facial Landmark Schema (`bai3-v1+lab-v1.1`)

One `face` box (`role=driver`, `face_uid=<clip_id>-drv`) + 7 skeletons in **the same CVAT group**.

| Skeleton | Point IDs | Order / Placement (Image Left/Right) | Min Visible |
|---|---|---|---:|
| `longmaytrai` | `0–4` | Image-left eyebrow, outer -> inner (`0, 1/4, 1/2, 3/4, 1`) | 3 |
| `longmayphai` | `5–9` | Image-right eyebrow, inner -> outer (`0, 1/4, 1/2, 3/4, 1`) | 3 |
| `songmui` | `10–13` | Nose bridge, top -> tip | 2 |
| `mattrai` | `14–21` | `14` outer corner, `15–17` upper lid (`1/4, 1/2, 3/4`), `18` inner corner, `19–21` lower lid (`3/4, 1/2, 1/4`) | 4 |
| `matphai` | `22–29` | `22` inner corner, `23–25` upper lid (`1/4, 1/2, 3/4`), `26` outer corner, `27–29` lower lid (`3/4, 1/2, 1/4`) | 4 |
| `moingoai` | `30–41` | `30` left corner, `31–35` upper outer lip (`1/6..5/6`), `36` right corner, `37–41` lower outer lip (right -> left) | 6 |
| `moitrong` | `42–49` | `42` left inner corner, `43–45` upper inner lip (`1/4, 1/2, 3/4`), `46` right inner corner, `47–49` lower inner lip (right -> left) | 4 |

### Landmark Visibility & Tolerance
- `visible`: clearly observable (`+-5 px` per axis).
- `occluded`: covered, but anatomical position can still be reasonably estimated (`+-20 px` per axis).
- `outside`: out of image or no geometric basis (e.g., behind opaque mask/sunglasses). Keep point in skeleton, mark `outside`, NEVER delete or place at `(0,0)`.
- `visibility_reason`: `none`, `mask`, `glasses`, `sunglasses`, `hand`, `hair`, `out_of_image`, `blur`, `pose`, `other`.
- Overlapping upper/lower lid points (closed eyes) or lip points (closed mouth) are valid.

---

## 5. Official vs. Extended Conventions (Conflict Log)

1. **EAR Point Mapping:**
   - **Official (`config/skeleton50.yaml`):** 6-point EAR using 2 vertical pairs per eye: left corners `[14, 18]`, pairs `[[15, 21], [17, 19]]`; right corners `[22, 26]`, pairs `[[23, 29], [25, 27]]`.
   - **Proposed Extension:** 3-pair extended EAR (`[15-21, 16-20, 17-19]` and `[23-29, 24-28, 25-27]`). Valid only as a local QC/bonus signal; never overrides visual labels.
2. **Sidecar Temporal Metadata:**
   - Official CVAT/submission exports use `events.csv` (`clip_id, driver_id, event, start, end, ...`).
   - Extended fields (`event_id`, `start_boundary_known`, `end_boundary_known`, `evidence_ref`, `review_reason`) must live in sidecar `workspace/event_boundaries.csv` only.
3. **EAR / PERCLOS Usage:**
   - EAR thresholds (`>=0.25` open, `0.15–0.25` half, `<0.15` closed) are heuristic QC prompts only—must be calibrated per driver/modality and never auto-overwrite labels.
   - Short-window (16 s) PERCLOS must always report `observation_coverage` and must NOT be used alone to conclude driver fatigue.
