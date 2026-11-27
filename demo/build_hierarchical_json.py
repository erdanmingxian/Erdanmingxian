# Copyright (c) Opendatalab. All rights reserved.
"""Chuyển đổi structured_content.json và PDF gốc sang JSON phân cấp Chương -> Bài -> Mục -> Khối."""

from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path
from typing import Any, Literal

import numpy as np
import pypdfium2 as pdfium
from PIL import Image

BgKind = Literal["WHITE", "CREAM", "BLUE_SUMMARY", "PINK_APPLY", "CYAN_EXTEND"]
IconKind = Literal["MO_DAU", "HOAT_DONG", "CAU_HOI_BAI_TAP", "EM_CO_BIET"]

_WATERMARK_SUBSTRINGS = (
    "VOI CUOC SONG",
    "KET NOI TRI THUC",
    "OI TRI THUC",
)

_EXTRACTION_TIER_MAP: dict[str, str] = {
    "LY_THUYET": "TIER_1_CORE",
    "EM_DA_HOC": "TIER_1_CORE",
    "EM_CO_BIET": "TIER_1_CORE",
    "HOAT_DONG": "TIER_2_EMPIRICAL",
    "MO_DAU": "TIER_2_EMPIRICAL",
    "CAU_HOI_BAI_TAP": "TIER_3_ASSESSMENT",
    "MUC_TIEU": "METADATA_ONLY",
    "EM_CO_THE": "METADATA_ONLY",
    "GIOI_THIEU": "METADATA_ONLY",
}

# Danh mục Mục lục chuẩn hoá cho sách SGK Hoá học 10 (Bộ Kết nối tri thức với cuộc sống)
SGK10_CATALOG = [
    {"num": 1, "page": 14, "title": "Thành phần của nguyên tử", "chapter": "Chương 1. Cấu tạo nguyên tử"},
    {"num": 2, "page": 18, "title": "Nguyên tố hoá học", "chapter": "Chương 1. Cấu tạo nguyên tử"},
    {"num": 3, "page": 22, "title": "Cấu trúc lớp vỏ electron nguyên tử", "chapter": "Chương 1. Cấu tạo nguyên tử"},
    {"num": 4, "page": 27, "title": "Ôn tập chương 1", "chapter": "Chương 1. Cấu tạo nguyên tử"},
    {"num": 5, "page": 31, "title": "Cấu tạo của bảng tuần hoàn các nguyên tố hoá học", "chapter": "Chương 2. Bảng tuần hoàn các nguyên tố hoá học và định luật tuần hoàn"},
    {"num": 6, "page": 35, "title": "Xu hướng biến đổi một số tính chất của nguyên tử các nguyên tố trong một chu kì và trong một nhóm", "chapter": "Chương 2. Bảng tuần hoàn các nguyên tố hoá học và định luật tuần hoàn"},
    {"num": 7, "page": 41, "title": "Xu hướng biến đổi thành phần và một số tính chất của hợp chất trong một chu kì", "chapter": "Chương 2. Bảng tuần hoàn các nguyên tố hoá học và định luật tuần hoàn"},
    {"num": 8, "page": 44, "title": "Định luật tuần hoàn. Ý nghĩa của bảng tuần hoàn các nguyên tố hoá học", "chapter": "Chương 2. Bảng tuần hoàn các nguyên tố hoá học và định luật tuần hoàn"},
    {"num": 9, "page": 46, "title": "Ôn tập chương 2", "chapter": "Chương 2. Bảng tuần hoàn các nguyên tố hoá học và định luật tuần hoàn"},
    {"num": 10, "page": 50, "title": "Quy tắc octet", "chapter": "Chương 3. Liên kết hoá học"},
    {"num": 11, "page": 52, "title": "Liên kết ion", "chapter": "Chương 3. Liên kết hoá học"},
    {"num": 12, "page": 56, "title": "Liên kết cộng hoá trị", "chapter": "Chương 3. Liên kết hoá học"},
    {"num": 13, "page": 65, "title": "Liên kết hydrogen và tương tác van der Waals", "chapter": "Chương 3. Liên kết hoá học"},
    {"num": 14, "page": 69, "title": "Ôn tập chương 3", "chapter": "Chương 3. Liên kết hoá học"},
    {"num": 15, "page": 72, "title": "Phản ứng oxi hoá - khử", "chapter": "Chương 4. Phản ứng oxi hoá - khử"},
    {"num": 16, "page": 79, "title": "Ôn tập chương 4", "chapter": "Chương 4. Phản ứng oxi hoá - khử"},
    {"num": 17, "page": 82, "title": "Biến thiên enthalpy trong các phản ứng hoá học", "chapter": "Chương 5. Năng lượng hoá học"},
    {"num": 18, "page": 90, "title": "Ôn tập chương 5", "chapter": "Chương 5. Năng lượng hoá học"},
    {"num": 19, "page": 93, "title": "Tốc độ phản ứng", "chapter": "Chương 6. Tốc độ phản ứng"},
    {"num": 20, "page": 102, "title": "Ôn tập chương 6", "chapter": "Chương 6. Tốc độ phản ứng"},
    {"num": 21, "page": 105, "title": "Nhóm halogen", "chapter": "Chương 7. Nguyên tố nhóm halogen"},
    {"num": 22, "page": 113, "title": "Hydrogen halide - Muối halide", "chapter": "Chương 7. Nguyên tố nhóm halogen"},
    {"num": 23, "page": 118, "title": "Ôn tập chương 7", "chapter": "Chương 7. Nguyên tố nhóm halogen"},
]


def _normalize_ascii(text: str) -> str:
    """Chuẩn hóa chuỗi tiếng Việt về chữ in hoa không dấu để đối chiếu tiêu đề bền vững."""
    text = text.replace("Đ", "D").replace("đ", "d")
    decomposed = unicodedata.normalize("NFD", text)
    stripped = "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")
    return re.sub(r"\s+", " ", stripped).strip().upper()


def _is_left_icon_candidate(block: dict[str, Any]) -> bool:
    """Kiểm tra block image có phải là icon chỉ dẫn nằm ở lề trái hay không."""
    if block.get("type") != "image":
        return False
    bbox = block.get("bbox")
    if not bbox or len(bbox) != 4:
        return False
    x0, y0, x1, y1 = bbox
    return x0 < 0.22 and (x1 - x0) < 0.10 and (y1 - y0) < 0.06


def _classify_icon_image(img_path: Path) -> IconKind | None:
    """Phân loại 4 icon chỉ dẫn của bộ sách Kết nối tri thức bằng tỷ lệ màu."""
    if not img_path.is_file():
        return None
    with Image.open(img_path) as pil_im:
        im = np.array(pil_im.convert("RGB"))
    h, w, _ = im.shape
    r, g, b = im[:, :, 0].astype(float), im[:, :, 1].astype(float), im[:, :, 2].astype(float)

    orange = float(np.mean((r > 200) & (g > 100) & (g < 210) & (b < 100)))
    center = im[int(h * 0.25) : int(h * 0.75), int(w * 0.25) : int(w * 0.75)]
    white_center = float(np.mean((center > 235).all(axis=-1))) if center.size > 0 else 0.0
    blue_cyan = float(np.mean((b > r + 25) & (g > r + 10)))
    dark_blue = float(np.mean((b > 110) & (r < 90)))

    if orange > 0.08:
        return "HOAT_DONG" if white_center >= 0.18 else "MO_DAU"
    if blue_cyan > 0.20:
        return "EM_CO_BIET" if dark_blue >= 0.10 else "CAU_HOI_BAI_TAP"
    return None


def _classify_block_bg(page_arr: np.ndarray, bbox: list[float]) -> BgKind:
    """Đo màu nền chủ đạo (phân vị 85) của một block trên ảnh trang PDF."""
    h, w, _ = page_arr.shape
    x0 = max(0, int(bbox[0] * w))
    y0 = max(0, int(bbox[1] * h))
    x1 = min(w, int(bbox[2] * w))
    y1 = min(h, int(bbox[3] * h))
    if x1 <= x0 or y1 <= y0:
        return "WHITE"

    crop = page_arr[y0:y1, x0:x1]
    r, g, b = np.percentile(crop.reshape(-1, 3), 85, axis=0)

    if 238 <= r <= 252 and 230 <= g <= 246 and 218 <= b <= 236 and (r - b) >= 10:
        return "CREAM"
    if b > r + 12 and 185 <= r <= 215 and 220 <= b <= 245:
        return "BLUE_SUMMARY"
    if r > g + 15 and 225 <= r <= 248 and g <= 222:
        return "PINK_APPLY"
    if b > r + 10 and g > r + 10 and 210 <= r <= 232:
        return "CYAN_EXTEND"
    return "WHITE"


def _probe_pdf_corner_icon(page_arr: np.ndarray, y0_norm: float) -> Literal["HOAT_DONG", "CAU_HOI_BAI_TAP"]:
    """Quét góc trên-trái của hộp màu kem trên ảnh PDF khi MinerU không cắt riêng block icon."""
    h, w, _ = page_arr.shape
    py0 = max(0, int((y0_norm - 0.045) * h))
    py1 = min(h, int((y0_norm + 0.015) * h))
    px0 = max(0, int(0.11 * w))
    px1 = min(w, int(0.18 * w))
    if py1 <= py0 or px1 <= px0:
        return "HOAT_DONG"

    patch = page_arr[py0:py1, px0:px1]
    r, g, b = patch[:, :, 0].astype(float), patch[:, :, 1].astype(float), patch[:, :, 2].astype(float)
    orange = float(np.mean((r > 200) & (g > 100) & (g < 210) & (b < 100)))
    blue_cyan = float(np.mean((b > r + 25) & (g > r + 10)))

    if blue_cyan > orange and blue_cyan > 0.02:
        return "CAU_HOI_BAI_TAP"
    return "HOAT_DONG"


def _is_lesson_header_block(block: dict[str, Any]) -> bool:
    """Kiểm tra block có phải là tiêu đề 'Bài X' (hoặc 'Bài' khi OCR sót số) ở đầu trang không."""
    btype = str(block.get("type", ""))
    if btype not in ("paragraph_title", "doc_title", "header", "text"):
        return False
    bbox = block.get("bbox") or []
    if len(bbox) != 4 or bbox[1] >= 0.25:
        return False
    norm = _normalize_ascii(str(block.get("content", "")))
    return bool(re.match(r"^BAI(?:\s+\d+)?$", norm)) or bool(re.search(r"\bBAI\s+\d+\b", norm))


def _reorder_page_blocks(blocks: list[dict[str, Any]], output_dir: Path) -> list[dict[str, Any]]:
    """Sửa thứ tự đọc: đưa block bị đảo trước tiêu đề Bài mới về đúng vị trí và đặt dòng ■ trước icon Mở đầu."""
    reordered = list(blocks)

    lesson_idx = next((idx for idx, blk in enumerate(reordered) if _is_lesson_header_block(blk)), None)
    if lesson_idx is not None and lesson_idx > 0:
        lesson_y1 = float(reordered[lesson_idx]["bbox"][3])
        kept_prefix: list[dict[str, Any]] = []
        misplaced: list[dict[str, Any]] = []
        for blk in reordered[:lesson_idx]:
            bbox = blk.get("bbox") or []
            if len(bbox) == 4 and float(bbox[1]) > lesson_y1 + 0.02:
                misplaced.append(blk)
            else:
                kept_prefix.append(blk)
        if misplaced:
            reordered = kept_prefix + reordered[lesson_idx:]
            for blk in misplaced:
                by0 = float(blk["bbox"][1])
                insert_pos = len(reordered)
                for idx in range(len(reordered)):
                    cand_bbox = reordered[idx].get("bbox") or []
                    if len(cand_bbox) == 4 and float(cand_bbox[1]) > by0 + 0.02:
                        insert_pos = idx
                        break
                reordered.insert(insert_pos, blk)

    i = 0
    while i < len(reordered) - 1:
        curr = reordered[i]
        nxt = reordered[i + 1]
        if _is_left_icon_candidate(curr) and nxt.get("type") == "text":
            icon_kind = _classify_icon_image(output_dir / curr["image_source"])
            nxt_text = str(nxt.get("content", "")).strip()
            if icon_kind == "MO_DAU" and nxt_text.startswith("■") and nxt["bbox"][1] < curr["bbox"][3]:
                reordered[i], reordered[i + 1] = nxt, curr
                i += 2
                continue
        i += 1
    return reordered


def _extract_block_content(block: dict[str, Any]) -> str:
    """Trích xuất chuỗi nội dung văn bản hoặc LaTeX sạch từ block bất kể schema cũ hay mới."""
    c = block.get("content")
    if isinstance(c, list):
        parts = []
        for item in c:
            if isinstance(item, dict):
                parts.append(str(item.get("content", "")))
            elif isinstance(item, str):
                parts.append(item)
        return " ".join([p.strip() for p in parts if p.strip()])
    elif isinstance(c, str):
        return c.strip()
    return ""


def _simplify_item(block: dict[str, Any], page_num: int) -> dict[str, Any]:
    """Đóng gói block thành item chuẩn giữ lại page, bbox và nội dung/ảnh."""
    item: dict[str, Any] = {
        "type": block.get("type", "text"),
        "page": page_num,
        "bbox": block.get("bbox", []),
    }
    txt = _extract_block_content(block)
    if txt:
        item["content"] = txt
    if block.get("image_source"):
        item["image_source"] = block["image_source"]
    if block.get("captions"):
        item["captions"] = [
            c.get("content", "") if isinstance(c, dict) else str(c) for c in block["captions"] if c
        ]
    if block.get("footnotes"):
        item["footnotes"] = [
            f.get("content", "") if isinstance(f, dict) else str(f) for f in block["footnotes"] if f
        ]
    return item


def _lesson_code_prefix(lesson_id_str: str, fallback_idx: int) -> str:
    m = re.search(r"\d+", lesson_id_str)
    return f"BAI_{m.group(0)}" if m else f"BAI_{fallback_idx}"


def _clean_latex_math(text: str) -> str:
    cleaned = re.sub(r"\\\[(.*?)\\\]", r"$\1$", text, flags=re.DOTALL)
    cleaned = re.sub(r"\\\((.*?)\\\)", r"$\1$", cleaned, flags=re.DOTALL)
    cleaned = re.sub(r"\\begin\{equation\*?\}(.*?)\\end\{equation\*?\}", r"$\1$", cleaned, flags=re.DOTALL)
    cleaned = re.sub(r"\\begin\{align\*?\}(.*?)\\end\{align\*?\}", r"$\1$", cleaned, flags=re.DOTALL)
    return cleaned


def _normalize_latex_expr(expr: str) -> str:
    e = expr.strip()
    e = re.sub(r"^\$+|\$+$", "", e).strip()
    e = re.sub(r"\s+", "", e)
    e = re.sub(r"\\text\{([^}]+)\}", r"\1", e)
    e = re.sub(r"\\mathrm\{([^}]+)\}", r"\1", e)
    return e


def _extract_tail_sentences(items: list[dict[str, Any]], max_chars: int = 280) -> str:
    full_text = ""
    for it in items:
        if it.get("type") in ("text", "paragraph_title", "doc_title") and it.get("content"):
            full_text += (" " if full_text else "") + str(it["content"]).strip()
    if not full_text:
        return ""
    full_text = re.sub(r"\s+", " ", full_text).strip()
    sentences = re.split(r"(?<=[.!?])\s+", full_text)
    tail = ""
    for s in reversed(sentences):
        cand = (s + " " + tail).strip() if tail else s
        if len(cand) > max_chars and tail:
            break
        tail = cand
        if len(tail) >= max_chars // 2:
            break
    return tail


def build_hierarchical_content(structured_data: dict[str, Any], pdf_path: Path, output_dir: Path) -> dict[str, Any]:
    """Chuyển đổi dữ liệu theo trang sang cây phân cấp Chương -> Bài -> Mục -> Khối chức năng."""
    pdf_doc = pdfium.PdfDocument(str(pdf_path))
    chapter_name = ""
    chapter_info: dict[str, Any] | None = None
    chapters_info: list[dict[str, Any]] = []
    current_chapter = ""
    last_lesson_num: int | None = None
    lessons: list[dict[str, Any]] = []

    current_lesson: dict[str, Any] | None = None
    current_section: dict[str, Any] | None = None
    current_unit: dict[str, Any] | None = None

    # Khởi tạo bản đồ mục lục nếu là sách chuẩn SGK10
    is_sgk10 = "SGK10" in pdf_path.stem.upper() or len(structured_data.get("pages", [])) == 122
    catalog_by_page = {entry["page"]: entry for entry in SGK10_CATALOG} if is_sgk10 else {}

    def _ensure_lesson(fallback_id: str = "Bài học") -> dict[str, Any]:
        nonlocal current_lesson
        if current_lesson is None:
            current_lesson = {
                "chapter": current_chapter,
                "lesson_id": fallback_id,
                "lesson_title": "",
                "pages": [],
                "sections": [],
            }
            lessons.append(current_lesson)
        return current_lesson

    def _open_section(
        section_type: str,
        title: str,
        *,
        page_num: int | None = None,
        bbox: list[float] | None = None,
        section_id: str | None = None,
        marker_icon: str | None = None,
        marker_bbox: list[float] | None = None,
    ) -> dict[str, Any]:
        nonlocal current_section, current_unit
        lesson = _ensure_lesson()
        sec: dict[str, Any] = {
            "section_type": section_type,
            "title": title,
        }
        if section_id:
            sec["section_id"] = section_id
        if page_num is not None:
            sec["page"] = page_num
        if bbox:
            sec["bbox"] = bbox
        if marker_icon:
            sec["marker_icon"] = marker_icon
        if marker_bbox:
            sec["marker_bbox"] = marker_bbox
        if section_type == "NOI_DUNG_CHINH":
            sec["units"] = []
        else:
            sec["items"] = []
        lesson["sections"].append(sec)
        current_section = sec
        current_unit = None
        return sec

    def _open_unit(
        unit_type: str,
        *,
        page_num: int | None = None,
        marker_icon: str | None = None,
        marker_text: str | None = None,
        marker_bbox: list[float] | None = None,
    ) -> dict[str, Any]:
        nonlocal current_unit
        if current_section is None or current_section.get("section_type") != "NOI_DUNG_CHINH":
            _open_section("NOI_DUNG_CHINH", "Nội dung chính")
        assert current_section is not None
        unit: dict[str, Any] = {"unit_type": unit_type}
        if page_num is not None:
            unit["page"] = page_num
        if marker_icon:
            unit["marker_icon"] = marker_icon
        if marker_text:
            unit["marker_text"] = marker_text
        if marker_bbox:
            unit["marker_bbox"] = marker_bbox
        unit["items"] = []
        current_section["units"].append(unit)
        current_unit = unit
        return unit

    def _append_item(block: dict[str, Any], page_num: int) -> None:
        item = _simplify_item(block, page_num)
        if current_section is None:
            _open_section("GIOI_THIEU", "Giới thiệu")
        assert current_section is not None
        if current_section.get("section_type") == "NOI_DUNG_CHINH":
            if current_unit is None:
                _open_unit("LY_THUYET")
            assert current_unit is not None
            current_unit["items"].append(item)
        else:
            current_section["items"].append(item)

    try:
        for page in structured_data.get("pages", []):
            page_idx = int(page["page_idx"])
            page_num = page_idx + 1

            # Khởi tạo bài học mới trực tiếp nếu trang này là trang mở đầu bài trong catalog
            if page_num in catalog_by_page:
                entry = catalog_by_page[page_num]
                current_chapter = entry["chapter"]
                last_lesson_num = entry["num"]
                current_lesson = {
                    "chapter": current_chapter,
                    "lesson_id": f"Bài {entry['num']}",
                    "lesson_title": entry["title"],
                    "page": page_num,
                    "id_bbox": [],
                    "pages": [page_num],
                    "sections": [],
                }
                lessons.append(current_lesson)
                current_section = None
                current_unit = None
                if not chapter_name:
                    chapter_name = current_chapter

            pil_page = pdf_doc[page_idx].render(scale=2.0).to_pil().convert("RGB")
            page_arr = np.array(pil_page)

            blocks = _reorder_page_blocks(page.get("blocks", []), output_dir)
            prev_bg_on_page: BgKind | None = None
            prev_cream_y1: float | None = None
            expect_lesson_title = False
            just_had_icon_on_page = False

            for block in blocks:
                btype = str(block.get("type", "text"))
                if btype == "page_number":
                    continue

                content = _extract_block_content(block)
                norm = _normalize_ascii(content)

                # Lọc chữ chìm Watermark và ký tự rác
                if btype in ("paragraph_title", "header", "doc_title"):
                    if content in ("#", "-") or any(w in norm for w in _WATERMARK_SUBSTRINGS):
                        continue

                # Nhận diện Chương
                if btype in ("header", "paragraph_title", "doc_title") and (
                    norm.startswith("CHUONG ") or norm.startswith("CHUONG\n") or re.match(r"^CHUONG\s+\d+", norm)
                ):
                    chap_title = content.replace("\n", ": ")
                    current_chapter = chap_title
                    info_entry = {
                        "title": chap_title,
                        "page": page_num,
                        "bbox": block.get("bbox", []),
                    }
                    chapters_info.append(info_entry)
                    if not chapter_name:
                        chapter_name = chap_title
                        chapter_info = info_entry
                    continue

                # Nhận diện tiêu đề Bài mới (khi không dùng catalog hoặc sách khác)
                if page_num not in catalog_by_page and _is_lesson_header_block(block):
                    m_bai = re.search(r"BAI\s+(\d+)", norm)
                    if m_bai:
                        last_lesson_num = int(m_bai.group(1))
                        lesson_id = f"Bài {last_lesson_num}"
                    elif last_lesson_num is not None:
                        last_lesson_num += 1
                        lesson_id = f"Bài {last_lesson_num}"
                    else:
                        lesson_id = content

                    current_lesson = {
                        "chapter": current_chapter,
                        "lesson_id": lesson_id,
                        "lesson_title": "",
                        "page": page_num,
                        "id_bbox": block.get("bbox", []),
                        "pages": [page_num],
                        "sections": [],
                    }
                    lessons.append(current_lesson)
                    current_section = None
                    current_unit = None
                    expect_lesson_title = True
                    continue

                if expect_lesson_title and btype in ("doc_title", "header", "paragraph_title") and block["bbox"][1] < 0.25:
                    assert current_lesson is not None
                    current_lesson["lesson_title"] = content
                    current_lesson["title_bbox"] = block.get("bbox", [])
                    expect_lesson_title = False
                    continue
                expect_lesson_title = False

                if current_lesson is not None and page_num not in current_lesson["pages"]:
                    current_lesson["pages"].append(page_num)

                # Xử lý các tiêu đề Mục bằng chữ
                if btype in ("paragraph_title", "doc_title", "header"):
                    if norm.startswith("MUC TIEU"):
                        _open_section("MUC_TIEU", "MỤC TIÊU", page_num=page_num, bbox=block.get("bbox", []))
                        just_had_icon_on_page = False
                        continue
                    if norm.startswith("EM DA HOC"):
                        _open_section("EM_DA_HOC", "EM ĐÃ HỌC", page_num=page_num, bbox=block.get("bbox", []))
                        just_had_icon_on_page = False
                        continue
                    if norm.startswith("EM CO THE"):
                        _open_section("EM_CO_THE", "EM CÓ THỂ", page_num=page_num, bbox=block.get("bbox", []))
                        just_had_icon_on_page = False
                        continue
                    if norm.startswith("EM CO BIET"):
                        if current_section and current_section.get("section_type") == "NOI_DUNG_CHINH":
                            _open_unit("EM_CO_BIET", page_num=page_num, marker_bbox=block.get("bbox", []))
                        else:
                            _open_section("EM_CO_BIET", "EM CÓ BIẾT", page_num=page_num, bbox=block.get("bbox", []))
                        just_had_icon_on_page = False
                        continue

                    # Nhận diện mục La Mã (I., II., III., I -, I...)
                    roman_match = re.match(r"^([IVX]+)[\s.\-–—]+(.+)$", content)
                    if roman_match:
                        _open_section(
                            "NOI_DUNG_CHINH",
                            content,
                            page_num=page_num,
                            bbox=block.get("bbox", []),
                            section_id=roman_match.group(1),
                        )
                        prev_bg_on_page = None
                        prev_cream_y1 = None
                        just_had_icon_on_page = False
                        continue

                # Xử lý Icon chỉ dẫn được MinerU cắt thành block image nhỏ ở lề trái
                if _is_left_icon_candidate(block):
                    icon_src = str(block.get("image_source", ""))
                    icon_kind = _classify_icon_image(output_dir / icon_src)
                    icon_bbox = block.get("bbox", [])
                    if icon_kind == "MO_DAU":
                        _open_section(
                            "MO_DAU",
                            "MỞ ĐẦU",
                            page_num=page_num,
                            marker_icon=icon_src,
                            marker_bbox=icon_bbox,
                        )
                        just_had_icon_on_page = True
                        continue
                    if icon_kind == "HOAT_DONG":
                        _open_unit("HOAT_DONG", page_num=page_num, marker_icon=icon_src, marker_bbox=icon_bbox)
                        just_had_icon_on_page = True
                        continue
                    if icon_kind == "CAU_HOI_BAI_TAP":
                        _open_unit("CAU_HOI_BAI_TAP", page_num=page_num, marker_icon=icon_src, marker_bbox=icon_bbox)
                        just_had_icon_on_page = True
                        continue
                    if icon_kind == "EM_CO_BIET":
                        if current_section and current_section.get("section_type") == "NOI_DUNG_CHINH":
                            _open_unit("EM_CO_BIET", page_num=page_num, marker_icon=icon_src, marker_bbox=icon_bbox)
                        else:
                            _open_section("EM_CO_BIET", "EM CÓ BIẾT", page_num=page_num, marker_icon=icon_src, marker_bbox=icon_bbox)
                        just_had_icon_on_page = True
                        continue

                # Xử lý màu nền hộp (CV fallback)
                bbox = block.get("bbox") or []
                if len(bbox) == 4 and btype in ("text", "paragraph_title", "table"):
                    bg = _classify_block_bg(page_arr, bbox)
                    if bg != prev_bg_on_page:
                        if bg == "BLUE_SUMMARY":
                            _open_section("EM_DA_HOC", "EM ĐÃ HỌC", page_num=page_num, bbox=bbox)
                        elif bg == "PINK_APPLY":
                            _open_section("EM_CO_THE", "EM CÓ THỂ", page_num=page_num, bbox=bbox)
                        elif bg == "CYAN_EXTEND":
                            if current_section and current_section.get("section_type") == "NOI_DUNG_CHINH":
                                _open_unit("EM_CO_BIET", page_num=page_num, marker_bbox=bbox)
                            else:
                                _open_section("EM_CO_BIET", "EM CÓ BIẾT", page_num=page_num, bbox=bbox)
                        elif bg == "CREAM":
                            is_new_cream_box = (
                                prev_cream_y1 is None
                                or (float(bbox[1]) - prev_cream_y1) > 0.05
                                or just_had_icon_on_page
                            )
                            if is_new_cream_box and not just_had_icon_on_page:
                                probe = _probe_pdf_corner_icon(page_arr, float(bbox[1]))
                                _open_unit(probe, page_num=page_num, marker_bbox=bbox)
                            prev_cream_y1 = float(bbox[3])
                        elif bg == "WHITE" and prev_bg_on_page in ("CREAM", "CYAN_EXTEND"):
                            if current_section and current_section.get("section_type") == "NOI_DUNG_CHINH":
                                _open_unit("LY_THUYET", page_num=page_num)
                        prev_bg_on_page = bg
                        just_had_icon_on_page = False
                    elif bg == "CREAM":
                        prev_cream_y1 = max(prev_cream_y1 or float(bbox[3]), float(bbox[3]))

                _append_item(block, page_num)
    finally:
        pdf_doc.close()

    hierarchical: dict[str, Any] = {
        "document": pdf_path.stem,
        "chapter": chapter_name,
        "chapters": chapters_info,
        "lessons": lessons,
    }

    # Đánh số ID cho các đối tượng đa phương tiện và đơn vị sư phạm
    global_formula_seq = 0
    global_fig_seq = 0
    global_tbl_seq = 0
    formula_norm_to_id: dict[str, str] = {}
    lesson_fig_map: dict[str, list[str]] = {}
    lesson_tbl_map: dict[str, list[str]] = {}
    global_fig_map: dict[str, list[str]] = {}
    global_tbl_map: dict[str, list[str]] = {}

    for l_idx, lesson in enumerate(hierarchical.get("lessons", []), start=1):
        l_code = _lesson_code_prefix(str(lesson.get("lesson_id", "")), l_idx)
        lesson_formula_seq = 0
        lesson_fig_seq = 0
        lesson_tbl_seq = 0

        for s_idx, sec in enumerate(lesson.get("sections", []), start=1):
            sec_type = str(sec.get("section_type", ""))
            sec["section_uid"] = f"{l_code}_SEC{s_idx}"

            if sec_type == "NOI_DUNG_CHINH":
                unit_groups = sec.get("units", [])
            else:
                unit_groups = [{"unit_type": sec_type, "items": sec.get("items", [])}]

            for u_idx, u in enumerate(unit_groups, start=1):
                u_type = str(u.get("unit_type", sec_type))
                u["unit_uid"] = f"{sec['section_uid']}_U{u_idx}_{u_type}"
                u["extraction_tier"] = _EXTRACTION_TIER_MAP.get(u_type, "TIER_1_CORE")

                u_items = u.get("items", [])
                for it_idx, item in enumerate(u_items):
                    itype = str(item.get("type", ""))

                    if itype in ("equation", "text"):
                        txt = str(item.get("content", ""))
                        m_eq = re.search(r"\$([^$]+?=[^$]+?)\$", txt)
                        if m_eq or itype == "equation":
                            global_formula_seq += 1
                            lesson_formula_seq += 1
                            item["formula_id"] = f"{l_code}_EQ{lesson_formula_seq}"
                            item["global_formula_id"] = f"FORMULA_{global_formula_seq}"
                            item["prev_context"] = _extract_tail_sentences(u_items[:it_idx])
                            raw_expr = m_eq.group(1) if m_eq else txt
                            clean_expr = _clean_latex_math(raw_expr)
                            item["latex"] = clean_expr
                            norm_expr = _normalize_latex_expr(clean_expr)
                            formula_norm_to_id[norm_expr] = item["formula_id"]

                    if itype == "image":
                        global_fig_seq += 1
                        lesson_fig_seq += 1
                        item["figure_id"] = f"{l_code}_FIG{lesson_fig_seq}"
                        item["global_figure_id"] = f"FIG_{global_fig_seq}"
                        item["prev_context"] = _extract_tail_sentences(u_items[:it_idx])
                        for cap in item.get("captions", []):
                            m = re.search(r"H[iì]nh\s+(\d+(?:\.\d+)?)", cap, flags=re.IGNORECASE)
                            if m:
                                num = m.group(1)
                                lesson_fig_map.setdefault(num, []).append(item["figure_id"])
                                global_fig_map.setdefault(num, []).append(item["figure_id"])

                    if itype == "table":
                        global_tbl_seq += 1
                        lesson_tbl_seq += 1
                        item["table_id"] = f"{l_code}_TBL{lesson_tbl_seq}"
                        item["global_table_id"] = f"TBL_{global_tbl_seq}"
                        item["prev_context"] = _extract_tail_sentences(u_items[:it_idx])
                        for cap in item.get("captions", []):
                            m = re.search(r"B[aả]ng\s+(\d+(?:\.\d+)?)", cap, flags=re.IGNORECASE)
                            if m:
                                num = m.group(1)
                                lesson_tbl_map.setdefault(num, []).append(item["table_id"])
                                global_tbl_map.setdefault(num, []).append(item["table_id"])

        # Phát hiện liên kết tham chiếu chéo (refers_to)
        for sec in lesson.get("sections", []):
            sec_type = str(sec.get("section_type", ""))
            unit_groups = sec.get("units", []) if sec_type == "NOI_DUNG_CHINH" else [{"items": sec.get("items", [])}]
            for u in unit_groups:
                for item in u.get("items", []):
                    txt = str(item.get("content", ""))
                    fig_refs: list[str] = []
                    for fnum in re.findall(r"H[iì]nh\s+(\d+(?:\.\d+)?)", txt, flags=re.IGNORECASE):
                        for fid in lesson_fig_map.get(fnum) or global_fig_map.get(fnum, []):
                            if fid not in fig_refs:
                                fig_refs.append(fid)
                    if fig_refs:
                        item["refers_to_figures"] = fig_refs

                    tbl_refs: list[str] = []
                    for tnum in re.findall(r"B[aả]ng\s+(\d+(?:\.\d+)?)", txt, flags=re.IGNORECASE):
                        for tid in lesson_tbl_map.get(tnum) or global_tbl_map.get(tnum, []):
                            if tid not in tbl_refs:
                                tbl_refs.append(tid)
                    if tbl_refs:
                        item["refers_to_tables"] = tbl_refs

                    eq_refs: list[str] = []
                    for inline_eq in re.findall(r"\$([^$]+?=[^$]+?)\$", txt):
                        norm_in = _normalize_latex_expr(inline_eq)
                        if norm_in in formula_norm_to_id:
                            eq_id = formula_norm_to_id[norm_in]
                            if eq_id not in eq_refs:
                                eq_refs.append(eq_id)
                    if eq_refs:
                        item["refers_to_formulas"] = eq_refs

    return hierarchical


def build_skeleton_mkg(hierarchical: dict[str, Any]) -> dict[str, Any]:
    """Xuất đồ thị khung xương Tầng 1 & Tầng 2 (Nodes + Edges) từ hierarchical_content đã làm giàu."""
    nodes: list[dict[str, Any]] = []
    edges: list[dict[str, Any]] = []
    seen_node_ids: set[str] = set()
    seen_edges: set[tuple[str, str, str]] = set()

    def _add_node(node_id: str, label: str, **props: Any) -> None:
        if node_id in seen_node_ids:
            return
        seen_node_ids.add(node_id)
        node = {"id": node_id, "label": label}
        for k, v in props.items():
            if v is not None and v != "":
                node[k] = v
        nodes.append(node)

    def _add_edge(source: str, relation: str, target: str) -> None:
        key = (source, relation, target)
        if key in seen_edges:
            return
        seen_edges.add(key)
        edges.append({"source": source, "relation": relation, "target": target})

    chapter_id_map: dict[str, str] = {}
    chap_counter = 0

    for l_idx, lesson in enumerate(hierarchical.get("lessons", []), start=1):
        l_code = _lesson_code_prefix(str(lesson.get("lesson_id", "")), l_idx)
        chap_title = str(lesson.get("chapter") or hierarchical.get("chapter") or "Chương").strip()
        if chap_title not in chapter_id_map:
            chap_counter += 1
            chap_id = f"CHAPTER_{chap_counter}"
            chapter_id_map[chap_title] = chap_id
            _add_node(chap_id, "Chapter", title=chap_title)
        chap_id = chapter_id_map[chap_title]

        lesson_node_id = l_code
        _add_node(
            lesson_node_id,
            "Lesson",
            lesson_id=lesson.get("lesson_id", ""),
            title=lesson.get("lesson_title", ""),
            pages=lesson.get("pages", []),
        )
        _add_edge(chap_id, "HAS_LESSON", lesson_node_id)

        prev_unit_node_id: str | None = None
        for sec in lesson.get("sections", []):
            sec_uid = str(sec.get("section_uid", f"{l_code}_SEC"))
            sec_type = str(sec.get("section_type", ""))
            _add_node(sec_uid, "Section", section_type=sec_type, title=sec.get("title", ""))
            _add_edge(lesson_node_id, "HAS_SECTION", sec_uid)

            unit_groups = sec.get("units", []) if sec_type == "NOI_DUNG_CHINH" else [sec]
            for u in unit_groups:
                u_uid = str(u.get("unit_uid", f"{sec_uid}_U"))
                u_type = str(u.get("unit_type", sec_type))
                tier = str(u.get("extraction_tier", _EXTRACTION_TIER_MAP.get(u_type, "TIER_1_CORE")))
                _add_node(u_uid, "PedagogicalUnit", unit_type=u_type, extraction_tier=tier, page=u.get("page"))
                _add_edge(sec_uid, "HAS_UNIT", u_uid)

                if prev_unit_node_id is not None:
                    _add_edge(prev_unit_node_id, "NEXT_UNIT", u_uid)
                prev_unit_node_id = u_uid

                for it in u.get("items", []):
                    itype = str(it.get("type", ""))
                    if it.get("formula_id"):
                        fid = str(it["formula_id"])
                        _add_node(fid, "Formula", latex=it.get("latex", ""), page=it.get("page"), prev_context=it.get("prev_context", ""))
                        _add_edge(u_uid, "HAS_FORMULA", fid)

                    if it.get("figure_id"):
                        fgid = str(it["figure_id"])
                        caps = " | ".join(it.get("captions", []))
                        _add_node(fgid, "Figure", image_source=it.get("image_source", ""), caption=caps, page=it.get("page"), prev_context=it.get("prev_context", ""))
                        _add_edge(u_uid, "HAS_FIGURE", fgid)

                    if it.get("table_id"):
                        tbid = str(it["table_id"])
                        caps = " | ".join(it.get("captions", []))
                        _add_node(tbid, "Table", caption=caps, page=it.get("page"), prev_context=it.get("prev_context", ""))
                        _add_edge(u_uid, "HAS_TABLE", tbid)

                    for rfig in it.get("refers_to_figures", []):
                        _add_edge(u_uid, "REFERS_TO_FIGURE", str(rfig))
                    for rtbl in it.get("refers_to_tables", []):
                        _add_edge(u_uid, "REFERS_TO_TABLE", str(rtbl))
                    for req in it.get("refers_to_formulas", []):
                        _add_edge(u_uid, "REFERS_TO_FORMULA", str(req))

    label_counts: dict[str, int] = {}
    for n in nodes:
        lbl = n.get("label", "Unknown")
        label_counts[lbl] = label_counts.get(lbl, 0) + 1

    rel_counts: dict[str, int] = {}
    for e in edges:
        rel = e.get("relation", "Unknown")
        rel_counts[rel] = rel_counts.get(rel, 0) + 1

    return {
        "stats": {
            "total_nodes": len(nodes),
            "total_edges": len(edges),
            "nodes_by_label": label_counts,
            "edges_by_relation": rel_counts,
        },
        "nodes": nodes,
        "edges": edges,
    }


def save_hierarchical_json(output_dir: Path, pdf_path: Path) -> Path:
    """Đọc structured_content.json trong output_dir, lưu hierarchical_content.json và skeleton_mkg.json."""
    structured_path = output_dir / "structured_content.json"
    structured_data = json.loads(structured_path.read_text(encoding="utf-8"))
    hierarchical = build_hierarchical_content(structured_data, pdf_path, output_dir)
    out_path = output_dir / "hierarchical_content.json"
    out_path.write_text(json.dumps(hierarchical, ensure_ascii=False, indent=2), encoding="utf-8")

    skeleton = build_skeleton_mkg(hierarchical)
    skeleton_path = output_dir / "skeleton_mkg.json"
    skeleton_path.write_text(json.dumps(skeleton, ensure_ascii=False, indent=2), encoding="utf-8")
    return out_path


def main() -> None:
    """Chạy chuyển đổi trực tiếp cho output/<tên> mà không cần chạy lại MinerU."""
    import sys

    project_root = Path(__file__).resolve().parent.parent
    if len(sys.argv) >= 3:
        pdf_path = Path(sys.argv[1]).resolve()
        output_dir = Path(sys.argv[2]).resolve()
    elif len(sys.argv) == 2:
        pdf_path = Path(sys.argv[1]).resolve()
        output_dir = project_root / "output" / pdf_path.stem
    else:
        pdf_path = project_root / "data" / "KHTN_9_Chuong2,3.pdf"
        output_dir = project_root / "output" / "KHTN_9_Chuong2,3"
    out_path = save_hierarchical_json(output_dir, pdf_path)
    print(f"Đã tạo JSON phân cấp và khung xương MKG thành công tại: {out_path}", flush=True)


if __name__ == "__main__":
    main()
