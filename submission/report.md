# Báo cáo Day 21 · DMS · Nhóm 03 (g03)

## 1. Tổng quan dữ liệu và quy trình

Nhóm 03 (`g03`) thực hiện gán nhãn và kiểm tra chất lượng theo chuẩn `dms-lab-v1.1` trên 3 clip video (16 giây, 30 fps, 480 frames/clip = **1.440 state frames**) và 12 ảnh landmark (**600 điểm mốc**, gồm 9 ảnh tổng hợp từ 3 clip và 3 ảnh thật LaPa: `g03-c1r`, `g03-c2r`, `g03-c3r`). Toàn bộ 14 file ZIP (`6 before`, `6 after`, `2 overlap -r2`) đều là bản annotations-only đã loại bỏ thông tin cá nhân trong `<owner>`/`<assignee>` trước khi chuẩn hóa.

## 2. Số liệu kiểm tra trước và sau khi sửa (Before vs After)

| Chỉ số / Tầng kiểm tra | Before (`exports/before`) | After (`exports/after`) | Thay đổi |
|---|---:|---:|---|
| Tổng flag `dms_lab check` | **15** (0 blocker, 8 error, 7 review) | **8** (0 blocker, 4 error, 4 review) | Giảm 7 flag (-46,7%) |
| `A_state_frames` (n = 1.440) | 75 lỗi xác nhận (**5,21%**) | 5 lỗi xác nhận (**0,35%**) | Giảm 70 frame lỗi (`UNKNOWN_NO_REASON`, `REVIEW_FLAG`, `EVENT_STATE_CONFLICT`) |
| `A_landmark_points` (n = 600) | 350 điểm ảnh hưởng (**58,33%**) | 200 điểm ảnh hưởng (**33,33%**) | `g03-c3` đã sửa 3 ảnh `BAD_GROUP`; `g03-c2` còn 4 ảnh chưa gộp `group_id` |
| `B_events` | 1/2 lỗi xác nhận (**50,0%**, 1 critical) | 0/4 lỗi xác nhận (**0,0%**, 0 critical) | Đã sửa xung đột `eyes_closed_event` ở `g03-c3` (472..479) |
| Quyết định QC (`qc_summary.json`) | **Hold** | **Rework (batch)** | Đã xử lý critical nhưng tầng `A_landmark_points` > 10% do `BAD_GROUP` ở `g03-c2` |

## 3. Phân tích ca khó, flag và cách phân xử

1. **Che khuất vùng mắt/đầu (`UNKNOWN_NO_REASON` & `REVIEW_FLAG`):**
   - Ở `g03-c3` (frames 228..254), bản before đặt `head=unknown` nhưng `review_reason=none`. Đã xác minh trên video là che khuất tạm thời, cập nhật `review_reason=occlusion` và gán nhãn `head` hợp lệ ở bản after.
   - Ở `g03-c1` (frames 18..32, 71..85, 237..241), bản before đặt `review_reason=occlusion` nhưng quên bật `can_review=true`; đã sửa toàn bộ ở bản after. Riêng `g03-c2` (frames 352..356) vẫn còn 1 flag `REVIEW_FLAG` được ghi nhận `confirmed` trong `qc/review_log.csv`.
2. **Thiếu cụm mắt trái do quay nghiêng (`VISIBILITY_MIN`):**
   - Tại `g03-c3_f00178.png`, cụm `mattrai` có 0 điểm `visible` (< ngưỡng 4). Sau khi đối chiếu trực quan, khuôn mặt quay nghiêng làm mắt trái bị che khuất hoàn toàn bởi sống mũi; chấp nhận `false_positive` (nhãn `occluded`/`outside` có lý do hợp lệ).
3. **Sự kiện cắt biên cuối clip (`EVENT_DURATION` & `EVENT_STATE_CONFLICT`):**
   - `g03-c1` (frames 466..479, 14 frames) và `g03-c3` (frames 472..479, 8 frames) đều là `eyes_closed` bị cắt bởi biên cuối clip (`partial_end=1`), ngắn hơn ngưỡng `>= 16 frames`. Ở bản before, `g03-c3` quên bật `eyes_closed_event=true` gây `EVENT_STATE_CONFLICT`; đã sửa ở bản after để xuất đúng trạng thái `pending` theo guideline.
4. **Lỗi nhóm skeleton (`BAD_GROUP`):**
   - Bản before có 7 ảnh thiếu `group_id` chung giữa face box và 7 skeleton (`g03-c3`: 3 ảnh, `g03-c2`: 4 ảnh). Thành viên C đã sửa triệt để 3 ảnh của `g03-c3` ở bản after, tuy nhiên 4 ảnh của `g03-c2` (`f00120`, `f00216`, `f00261`, `g03-c2r`) vẫn còn `group_id=0` trong bản export cuối. Theo đúng quy tắc QC (>10% ở tầng `A_landmark_points`), hệ thống ra quyết định **Rework (batch)** cho lô landmark `g03-c2`.

## 4. Đối chiếu đồng thuận độc lập (`g03-c1` vs `g03-c1-r2`)

Kết quả chạy `dms_lab compare --intersect` (`qc/agreement.json`) giữa bản chính (`Role A`) và bản gán độc lập (`Role D`):
- **State frames (480 frames):** Tỉ lệ đồng thuận toàn frame đạt **97,5%** (`frames_any_error = 12`, `frame_error_rate = 0,025`). Các trường `eye_left`, `eye_right`, `eye`, `head`, `gaze`, `yawn_event`, `phone_event` đạt **100%** (Cohen's kappa = 1,0). Bất đồng duy nhất nằm ở 6 frame `mouth` (`other_open` vs `talk`, kappa = 0,941) và 6 frame `eyes_closed_event` (`false` vs `unknown`, kappa = 0,903) tại vùng chuyển tiếp.
- **Events:** Sự kiện `eyes_closed` (frames 18..33) khớp hoàn toàn (**TP=1, FP=0, FN=0, F1=1,0, tIoU=1,0**, `start_err=0, end_err=0`). Sự kiện cắt biên cuối clip được loại khỏi tập đánh giá tự động (`ref_pending=1, pred_pending=1`).
- **Landmarks (150 điểm trên 3 ảnh tổng hợp):** Không có điểm thiếu hay sai trạng thái visibility (`visible->visible: 150/150`), **147/150 điểm** nằm trong ngưỡng dung sai 5 px (`point_error_rate = 2,0%`), **NME = 0,00543** (chỉ 3 điểm lệch nhẹ trên mỗi ảnh `28`, `81`, `191`).

## 5. Hạn chế và hướng khắc phục

- **Hạn chế:** Phần landmark `g03-c2` còn lỗi thao tác gom `group_id` trên CVAT dù tọa độ điểm đã gán đầy đủ; 1 đoạn `REVIEW_FLAG` 5 frame ở `g03-c2` chưa bật `can_review=true`. Ngoài ra, tập gán độc lập `-r2` chỉ phủ 3 ảnh tổng hợp của `g03-c1` (chưa bao gồm ảnh thật LaPa).
- **Khắc phục:** Cần sửa lại thao tác gom nhóm (`Ctrl+G`) cho 4 ảnh `g03-c2` và bật `can_review=true` cho đoạn 352..356 trên CVAT để đưa tỉ lệ lỗi mọi tầng về `<= 5%` và đạt trạng thái **Release**.
