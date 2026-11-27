# Copyright (c) Opendatalab. All rights reserved.
"""Script demo pipeline MinerU cho đồ án SGK Việt Nam:
1. Bóc tách PDF -> Markdown + MiddleJson + StructuredContent (MinerU)
2. Phân tích sư phạm CV & Chuyển đổi sang JSON phân cấp + Đồ thị Tri thức Đa phương thức (MKG)
3. Sinh giao diện tương tác HTML trực quan hóa kép (Dual-Pane Crop Preview)
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path


def run_pipeline(pdf_path: Path, output_root: Path, skip_parse_if_exists: bool = True) -> Path:
    """Chạy toàn bộ pipeline chuẩn hoá đồ án cho 1 file PDF."""
    if not pdf_path.is_file():
        raise FileNotFoundError(f"Không tìm thấy file PDF: {pdf_path}")

    output_dir = output_root / pdf_path.stem
    output_dir.mkdir(parents=True, exist_ok=True)

    structured_path = output_dir / "structured_content.json"
    demo_dir = Path(__file__).resolve().parent
    build_script = demo_dir / "build_hierarchical_json.py"
    preview_script = demo_dir / "generate_crop_preview.py"

    print(f"\n{'='*70}", flush=True)
    print(f"PIPELINE ĐỒ ÁN MINERU: {pdf_path.name}", flush=True)
    print(f"{'='*70}\n", flush=True)

    # ── Bước 1: Parse PDF bằng MinerU (nếu chưa có kết quả) ──
    if skip_parse_if_exists and structured_path.is_file():
        print(f"=== [1/3] Đã có structured_content.json tại: {output_dir} (bỏ qua bóc tách lại) ===", flush=True)
    else:
        print(f"=== [1/3] Bóc tách PDF bằng MinerU VLM OCR: {pdf_path.name} ===", flush=True)
        cmd = [
            "mineru-kit", "parse",
            str(pdf_path),
            "-o", str(output_root),
            "-f", "zip",
            "--ocr-mode", "ocr",
            "-v",
        ]
        subprocess.run(cmd, check=True)

        # Tự động giải nén file zip kết quả vào output_dir
        zip_path = output_root / f"{pdf_path.stem}.zip"
        if zip_path.is_file():
            print(f"-> Đang giải nén {zip_path.name} vào {output_dir}...", flush=True)
            import zipfile
            with zipfile.ZipFile(zip_path, "r") as zf:
                zf.extractall(output_dir)

    # ── Bước 2: Chuyển đổi sang JSON phân cấp và Khung xương MKG ──
    print("\n=== [2/3] Chuyển đổi cấu trúc phân cấp & Đồ thị Tri thức (MKG) ===", flush=True)
    subprocess.run(
        [sys.executable, str(build_script), str(pdf_path), str(output_dir)],
        check=True,
    )

    # ── Bước 3: Sinh Visual Dual-Pane HTML Preview ──
    print("\n=== [3/4] Sinh giao diện tương tác trực quan hóa (Crop Preview) ===", flush=True)
    subprocess.run(
        [sys.executable, str(preview_script), str(pdf_path), str(output_dir)],
        check=True,
    )

    # ── Bước 4: Xây dựng Đồ thị Tri thức Hóa học Đa phương thức (SciMKG + RxnExBench) ──
    print("\n=== [4/4] Xây dựng Dataset Hóa học chuẩn SciMKG (AAAI-2026) & RxnExBench (EMNLP 2026) ===", flush=True)
    chem_script = demo_dir / "build_chemistry_mkg.py"
    subprocess.run(
        [sys.executable, str(chem_script), str(output_dir)],
        check=True,
    )

    index_html = output_dir / "crop_preview" / "index.html"
    scimkg_dir = output_dir / "scimkg"
    print(f"\n{'='*70}", flush=True)
    print(f" HOÀN TẤT TOÀN BỘ PIPELINE ĐỒ ÁN!", flush=True)
    print(f" 📂 Thư mục kết quả bóc tách: {output_dir}", flush=True)
    print(f" 🌐 File giao diện xem trước: {index_html}", flush=True)
    print(f" 🧪 Bộ dữ liệu SciMKG & RxnExBench: {scimkg_dir}", flush=True)
    print(f"{'='*70}\n", flush=True)
    return output_dir


def main() -> None:
    parser = argparse.ArgumentParser(description="Chạy pipeline đồ án MinerU cho SGK")
    parser.add_argument("--pdf", type=str, default="", help="Đường dẫn file PDF cần xử lý")
    parser.add_argument("--output", type=str, default="", help="Thư mục xuất kết quả")
    parser.add_argument("--reparse", action="store_true", help="Bắt buộc chạy lại MinerU parser")
    args = parser.parse_args()

    project_root = Path(__file__).resolve().parent.parent

    # Tìm file PDF mục tiêu
    pdf_path: Path | None = None
    if args.pdf:
        pdf_path = Path(args.pdf).resolve()
    else:
        data_dir = project_root / "data"
        candidates: list[Path] = [project_root / "SGK10.pdf"]
        if data_dir.is_dir():
            candidates.extend(data_dir.glob("*.pdf"))
        candidates.extend(project_root.glob("*.pdf"))

        for c in candidates:
            if c.is_file():
                pdf_path = c
                break

    if not pdf_path or not pdf_path.is_file():
        print(f"Không tìm thấy file PDF nào để xử lý trong: {project_root}", flush=True)
        return

    output_root = Path(args.output).resolve() if args.output else project_root / "output"
    run_pipeline(pdf_path, output_root, skip_parse_if_exists=not args.reparse)


if __name__ == "__main__":
    main()
