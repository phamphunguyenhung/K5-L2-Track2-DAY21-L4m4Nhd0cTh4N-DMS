# Day 21 · DMS · Nhóm 03 (g03)

Phiên bản: `CVAT 2.75.0, dms_lab 1.1.0, guideline dms-lab-v1.1`

## Lệnh chạy lại

```bash
python -m dms_lab normalize --input submission/exports/after --out submission/normalized --manifest submission/manifest
python -m dms_lab check --input submission/normalized --out submission/qc/after
python -m dms_lab compare --ref submission/normalized --pred /tmp/norm_overlap --out submission/qc/agreement.json --intersect
```

## Đóng góp thành viên

| Thành viên | Vai trò | Đóng góp |
|---|---|---|
| A (Thịnh) | Role A | Gán và rà soát clip `g03-c1`. |
| B (Hưng) | Role B | Gán clip `g03-c2`, gom ZIP, thiết lập pipeline & QC. |
| C (Việt) | Role C | Gán và rà soát clip `g03-c3`. |
| D (Long) | Role D | Gán độc lập (`-r2`) clip `g03-c1` và đối chiếu đồng thuận. |
