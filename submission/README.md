# Day 21 · DMS · Nhóm 03 (g03)

Phiên bản: `CVAT 2.75.0, dms_lab 1.1.0, guideline dms-lab-v1.1`

## Lệnh chạy lại

```bash
python -m dms_lab normalize --input submission/exports/before --out work/before --manifest submission/manifest
python -m dms_lab check --input work/before --out submission/qc/before

python -m dms_lab normalize --input submission/exports/after --out submission/normalized --manifest submission/manifest
python -m dms_lab check --input submission/normalized --out submission/qc/after

python -m dms_lab normalize --input submission/exports/overlap --out work/overlap --manifest submission/manifest
python -m dms_lab compare --ref submission/normalized --pred work/overlap --intersect --out submission/qc/agreement.json

python -m dms_lab qc --input qc/qc_input_after.yaml --before qc/qc_input_before.yaml --out submission/qc/qc_summary.json
```

## Đóng góp thành viên

| Thành viên | Vai trò | Đóng góp |
|---|---|---|
| A (Thịnh) | Role A | Gán nhãn state & landmark clip `g03-c1`, sửa `REVIEW_FLAG` (3 đoạn occlusion) và bổ sung event `eyes_closed` 18..33 ở bản after. |
| B (Hưng) | Role B | Gán nhãn state & landmark clip `g03-c2`, gom ZIP sạch, lập pipeline chuẩn hóa/đồng bộ và hoàn thiện phiếu QC (`qc_form.csv`, `review_log.csv`, `qc_summary.json`). |
| C (Việt) | Role C | Gán nhãn state & landmark clip `g03-c3`, sửa `BAD_GROUP` (3 ảnh), `UNKNOWN_NO_REASON` (27 frames) và `EVENT_STATE_CONFLICT` (8 frames) giữa bản before và after. |
| D (Long) | Role D | Gán độc lập (`-r2`) clip `g03-c1` (state & landmark) để đo đồng thuận và phân xử bất đồng biên sự kiện / nhãn `mouth`. |
