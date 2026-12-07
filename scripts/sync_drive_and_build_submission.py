# @status: ACTIVE_SSOT
# @ttl: permanent
# @owner: human
# @created: 2026-12-07
# @expires: never
"""Sync CVAT ZIP exports from a downloaded Google Drive folder and rebuild submission/."""

from __future__ import annotations

import argparse
import io
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

CLIP_RE = re.compile(r"(state|landmark)[-_]g03[-_](c[123])(-r2)?", re.IGNORECASE)


def sanitize_cvat_zip(src_zip: Path, dst_zip: Path) -> None:
    """Copy a CVAT ZIP while stripping personal owner/assignee tags from annotations.xml."""
    dst_zip.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(src_zip, "r") as zin, zipfile.ZipFile(
        dst_zip, "w", compression=zipfile.ZIP_DEFLATED
    ) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename == "annotations.xml":
                root = ET.fromstring(data)
                for parent_tag in ("owner", "assignee"):
                    for node in root.findall(f".//{parent_tag}"):
                        for child in list(node):
                            node.remove(child)
                buf = io.BytesIO()
                ET.ElementTree(root).write(buf, encoding="utf-8", xml_declaration=True)
                data = buf.getvalue()
            zout.writestr(item, data)


def classify_zip(path: Path) -> tuple[str, str] | None:
    """Return (bucket, canonical_filename) for a CVAT export ZIP, or None if unrecognized."""
    m = CLIP_RE.search(path.stem)
    if not m:
        return None
    kind = m.group(1).lower()
    clip = m.group(2).lower()
    is_r2 = bool(m.group(3))
    if is_r2:
        return ("overlap", f"day21-g03-{kind}-g03-{clip}-r2.zip")
    return ("after", f"day21-g03-{kind}-g03-{clip}.zip")


def run_dms(args: list[str], cwd: Path, allow_exit_2: bool = False) -> int:
    """Run python -m dms_lab with given args."""
    proc = subprocess.run([sys.executable, "-m", "dms_lab", *args], cwd=str(cwd))
    if proc.returncode == 0 or (allow_exit_2 and proc.returncode == 2):
        return proc.returncode
    raise RuntimeError(f"dms_lab {' '.join(args)} failed with exit code {proc.returncode}")


def ensure_docs(submission_dir: Path) -> None:
    """Create starter submission/README.md and submission/report.md if missing."""
    readme = submission_dir / "README.md"
    if not readme.exists():
        readme.write_text(
            "# Day 21 · DMS · Nhóm 03 (g03)\n\n"
            "Phiên bản: `CVAT 2.75.0, dms_lab 1.1.0, guideline dms-lab-v1.1`\n\n"
            "## Lệnh chạy lại\n\n"
            "```bash\n"
            "python -m dms_lab normalize --input submission/exports/after --out submission/normalized --manifest submission/manifest\n"
            "python -m dms_lab check --input submission/normalized --out submission/qc/after\n"
            "python -m dms_lab compare --ref submission/normalized --pred /tmp/norm_overlap --out submission/qc/agreement.json --intersect\n"
            "```\n\n"
            "## Đóng góp thành viên\n\n"
            "| Thành viên | Vai trò | Đóng góp |\n"
            "|---|---|---|\n"
            "| A (Thịnh) | Role A | Gán và rà soát clip `g03-c1`. |\n"
            "| B (Hưng) | Role B | Gán clip `g03-c2`, gom ZIP, thiết lập pipeline & QC. |\n"
            "| C (Việt) | Role C | Gán và rà soát clip `g03-c3`. |\n"
            "| D (Long) | Role D | Gán độc lập (`-r2`) clip `g03-c1` và đối chiếu đồng thuận. |\n",
            encoding="utf-8",
        )
    report = submission_dir / "report.md"
    if not report.exists():
        report.write_text(
            "# Báo cáo Day 21 · DMS · Nhóm 03 (g03)\n\n"
            "*(Tự động khởi tạo bởi pipeline đồng bộ Google Drive — cập nhật nhận xét ca khó và phân xử nếu cần.)*\n",
            encoding="utf-8",
        )


def sync_and_build(drive_dir: Path, repo_root: Path) -> None:
    sub_dir = repo_root / "submission"
    manifest_dir = sub_dir / "manifest"
    exp_before = sub_dir / "exports" / "before"
    exp_after = sub_dir / "exports" / "after"
    exp_overlap = sub_dir / "exports" / "overlap"
    norm_dir = sub_dir / "normalized"
    qc_dir = sub_dir / "qc"
    qc_before = qc_dir / "before"
    qc_after = qc_dir / "after"

    for d in (manifest_dir, exp_before, exp_after, exp_overlap, norm_dir, qc_before, qc_after):
        d.mkdir(parents=True, exist_ok=True)

    # Sync ZIPs from Drive download directory
    for zip_path in sorted(drive_dir.rglob("*.zip")):
        classified = classify_zip(zip_path)
        if not classified:
            continue
        bucket, canonical = classified
        if bucket == "overlap":
            sanitize_cvat_zip(zip_path, exp_overlap / canonical)
        else:
            sanitize_cvat_zip(zip_path, exp_after / canonical)
            if not (exp_before / canonical).exists():
                shutil.copy2(exp_after / canonical, exp_before / canonical)

    if not (manifest_dir / "clips.csv").exists():
        raise FileNotFoundError(f"Missing manifest files in {manifest_dir}")

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        if any(exp_after.glob("*.zip")):
            run_dms(
                ["normalize", "--input", str(exp_after), "--out", str(norm_dir), "--manifest", str(manifest_dir)],
                cwd=repo_root,
            )
            run_dms(["check", "--input", str(norm_dir), "--out", str(qc_after)], cwd=repo_root, allow_exit_2=True)

        if any(exp_before.glob("*.zip")):
            norm_b = tmp_path / "norm_before"
            run_dms(
                ["normalize", "--input", str(exp_before), "--out", str(norm_b), "--manifest", str(manifest_dir)],
                cwd=repo_root,
            )
            run_dms(["check", "--input", str(norm_b), "--out", str(qc_before)], cwd=repo_root, allow_exit_2=True)

        if any(exp_overlap.glob("*.zip")) and any(norm_dir.glob("*.csv")):
            norm_o = tmp_path / "norm_overlap"
            run_dms(
                ["normalize", "--input", str(exp_overlap), "--out", str(norm_o), "--manifest", str(manifest_dir)],
                cwd=repo_root,
            )
            run_dms(
                [
                    "compare",
                    "--ref",
                    str(norm_dir),
                    "--pred",
                    str(norm_o),
                    "--out",
                    str(qc_dir / "agreement.json"),
                    "--intersect",
                ],
                cwd=repo_root,
            )

    qc_form = qc_dir / "qc_form.csv"
    if not qc_form.exists():
        run_dms(
            ["qc", "--form-template", str(qc_form), "--manifest", str(manifest_dir)],
            cwd=repo_root,
        )

    ensure_docs(sub_dir)


def main() -> None:
    parser = argparse.ArgumentParser(description="Sync Drive CVAT ZIPs and rebuild submission/")
    parser.add_argument("--drive-dir", type=Path, required=True, help="Folder downloaded from Google Drive")
    parser.add_argument("--repo-root", type=Path, default=Path("."), help="Repository root directory")
    args = parser.parse_args()
    sync_and_build(args.drive_dir.resolve(), args.repo_root.resolve())


if __name__ == "__main__":
    main()
