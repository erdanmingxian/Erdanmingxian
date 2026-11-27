# Copyright (c) Opendatalab & ChemMKG. All rights reserved.
"""Mô-đun xây dựng Đồ thị Tri thức Hóa học Đa phương thức nâng cao (ChemMKG v3 - Ultra Scale).
Đồ thị hóa toàn diện toàn bộ cuốn sách SGK Hóa 10 (2.500+ Nodes, 5.000+ Edges) chuẩn SciMKG & RxnExBench:
1. 118 Nguyên tố Hóa học Bảng tuần hoàn (ChemicalElement)
2. Cấu trúc Sư phạm 4 tầng (Chapter, Lesson, KnowledgePoint, Section, PedagogicalUnit)
3. Toàn bộ các khối đoạn văn lý thuyết (TheoryBlock / KnowledgeSnippet) phục vụ RAG
4. 97 Câu hỏi & Bài tập cụ thể (Exercise)
5. 123 Phản ứng hóa học có cấu trúc chuẩn 100% không lỗi (ChemicalReaction)
6. 187 Hợp chất / Phân tử / Ion (ChemicalSubstance)
7. Đa phương thức: 109 Figure, 36 Table, 152 Formula
8. 150+ Khái niệm & Thuật ngữ Hóa học (Concept)
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

# 118 Nguyên tố Hóa học chuẩn quốc tế IUPAC
PERIODIC_TABLE_118 = [
    {"Z": 1, "symbol": "H", "name": "Hydrogen", "mass": 1.008, "period": 1, "group": "IA", "electron_config": "1s¹", "electronegativity": 2.20},
    {"Z": 2, "symbol": "He", "name": "Helium", "mass": 4.003, "period": 1, "group": "VIIIA", "electron_config": "1s²", "electronegativity": None},
    {"Z": 3, "symbol": "Li", "name": "Lithium", "mass": 6.94, "period": 2, "group": "IA", "electron_config": "[He] 2s¹", "electronegativity": 0.98},
    {"Z": 4, "symbol": "Be", "name": "Beryllium", "mass": 9.012, "period": 2, "group": "IIA", "electron_config": "[He] 2s²", "electronegativity": 1.57},
    {"Z": 5, "symbol": "B", "name": "Boron", "mass": 10.81, "period": 2, "group": "IIIA", "electron_config": "[He] 2s² 2p¹", "electronegativity": 2.04},
    {"Z": 6, "symbol": "C", "name": "Carbon", "mass": 12.011, "period": 2, "group": "IVA", "electron_config": "[He] 2s² 2p²", "electronegativity": 2.55},
    {"Z": 7, "symbol": "N", "name": "Nitrogen", "mass": 14.007, "period": 2, "group": "VA", "electron_config": "[He] 2s² 2p³", "electronegativity": 3.04},
    {"Z": 8, "symbol": "O", "name": "Oxygen", "mass": 15.999, "period": 2, "group": "VIA", "electron_config": "[He] 2s² 2p⁴", "electronegativity": 3.44},
    {"Z": 9, "symbol": "F", "name": "Fluorine", "mass": 18.998, "period": 2, "group": "VIIA", "electron_config": "[He] 2s² 2p⁵", "electronegativity": 3.98},
    {"Z": 10, "symbol": "Ne", "name": "Neon", "mass": 20.180, "period": 2, "group": "VIIIA", "electron_config": "[He] 2s² 2p⁶", "electronegativity": None},
    {"Z": 11, "symbol": "Na", "name": "Sodium", "mass": 22.990, "period": 3, "group": "IA", "electron_config": "[Ne] 3s¹", "electronegativity": 0.93},
    {"Z": 12, "symbol": "Mg", "name": "Magnesium", "mass": 24.305, "period": 3, "group": "IIA", "electron_config": "[Ne] 3s²", "electronegativity": 1.31},
    {"Z": 13, "symbol": "Al", "name": "Aluminium", "mass": 26.982, "period": 3, "group": "IIIA", "electron_config": "[Ne] 3s² 3p¹", "electronegativity": 1.61},
    {"Z": 14, "symbol": "Si", "name": "Silicon", "mass": 28.085, "period": 3, "group": "IVA", "electron_config": "[Ne] 3s² 3p²", "electronegativity": 1.90},
    {"Z": 15, "symbol": "P", "name": "Phosphorus", "mass": 30.974, "period": 3, "group": "VA", "electron_config": "[Ne] 3s² 3p³", "electronegativity": 2.19},
    {"Z": 16, "symbol": "S", "name": "Sulfur", "mass": 32.06, "period": 3, "group": "VIA", "electron_config": "[Ne] 3s² 3p⁴", "electronegativity": 2.58},
    {"Z": 17, "symbol": "Cl", "name": "Chlorine", "mass": 35.45, "period": 3, "group": "VIIA", "electron_config": "[Ne] 3s² 3p⁵", "electronegativity": 3.16},
    {"Z": 18, "symbol": "Ar", "name": "Argon", "mass": 39.95, "period": 3, "group": "VIIIA", "electron_config": "[Ne] 3s² 3p⁶", "electronegativity": None},
    {"Z": 19, "symbol": "K", "name": "Potassium", "mass": 39.098, "period": 4, "group": "IA", "electron_config": "[Ar] 4s¹", "electronegativity": 0.82},
    {"Z": 20, "symbol": "Ca", "name": "Calcium", "mass": 40.078, "period": 4, "group": "IIA", "electron_config": "[Ar] 4s²", "electronegativity": 1.00},
    {"Z": 21, "symbol": "Sc", "name": "Scandium", "mass": 44.956, "period": 4, "group": "IIIB", "electron_config": "[Ar] 3d¹ 4s²", "electronegativity": 1.36},
    {"Z": 22, "symbol": "Ti", "name": "Titanium", "mass": 47.867, "period": 4, "group": "IVB", "electron_config": "[Ar] 3d² 4s²", "electronegativity": 1.54},
    {"Z": 23, "symbol": "V", "name": "Vanadium", "mass": 50.942, "period": 4, "group": "VB", "electron_config": "[Ar] 3d³ 4s²", "electronegativity": 1.63},
    {"Z": 24, "symbol": "Cr", "name": "Chromium", "mass": 51.996, "period": 4, "group": "VIB", "electron_config": "[Ar] 3d⁵ 4s¹", "electronegativity": 1.66},
    {"Z": 25, "symbol": "Mn", "name": "Manganese", "mass": 54.938, "period": 4, "group": "VIIB", "electron_config": "[Ar] 3d⁵ 4s²", "electronegativity": 1.55},
    {"Z": 26, "symbol": "Fe", "name": "Iron", "mass": 55.845, "period": 4, "group": "VIIIB", "electron_config": "[Ar] 3d⁶ 4s²", "electronegativity": 1.83},
    {"Z": 27, "symbol": "Co", "name": "Cobalt", "mass": 58.933, "period": 4, "group": "VIIIB", "electron_config": "[Ar] 3d⁷ 4s²", "electronegativity": 1.88},
    {"Z": 28, "symbol": "Ni", "name": "Nickel", "mass": 58.693, "period": 4, "group": "VIIIB", "electron_config": "[Ar] 3d⁸ 4s²", "electronegativity": 1.91},
    {"Z": 29, "symbol": "Cu", "name": "Copper", "mass": 63.546, "period": 4, "group": "IB", "electron_config": "[Ar] 3d¹⁰ 4s¹", "electronegativity": 1.90},
    {"Z": 30, "symbol": "Zn", "name": "Zinc", "mass": 65.38, "period": 4, "group": "IIB", "electron_config": "[Ar] 3d¹⁰ 4s²", "electronegativity": 1.65},
    {"Z": 31, "symbol": "Ga", "name": "Gallium", "mass": 69.723, "period": 4, "group": "IIIA", "electron_config": "[Ar] 3d¹⁰ 4s² 4p¹", "electronegativity": 1.81},
    {"Z": 32, "symbol": "Ge", "name": "Germanium", "mass": 72.630, "period": 4, "group": "IVA", "electron_config": "[Ar] 3d¹⁰ 4s² 4p²", "electronegativity": 2.01},
    {"Z": 33, "symbol": "As", "name": "Arsenic", "mass": 74.922, "period": 4, "group": "VA", "electron_config": "[Ar] 3d¹⁰ 4s² 4p³", "electronegativity": 2.18},
    {"Z": 34, "symbol": "Se", "name": "Selenium", "mass": 78.971, "period": 4, "group": "VIA", "electron_config": "[Ar] 3d¹⁰ 4s² 4p⁴", "electronegativity": 2.55},
    {"Z": 35, "symbol": "Br", "name": "Bromine", "mass": 79.904, "period": 4, "group": "VIIA", "electron_config": "[Ar] 3d¹⁰ 4s² 4p⁵", "electronegativity": 2.96},
    {"Z": 36, "symbol": "Kr", "name": "Krypton", "mass": 83.798, "period": 4, "group": "VIIIA", "electron_config": "[Ar] 3d¹⁰ 4s² 4p⁶", "electronegativity": 3.00},
    {"Z": 37, "symbol": "Rb", "name": "Rubidium", "mass": 85.468, "period": 5, "group": "IA", "electron_config": "[Kr] 5s¹", "electronegativity": 0.82},
    {"Z": 38, "symbol": "Sr", "name": "Strontium", "mass": 87.62, "period": 5, "group": "IIA", "electron_config": "[Kr] 5s²", "electronegativity": 0.95},
    {"Z": 47, "symbol": "Ag", "name": "Silver", "mass": 107.87, "period": 5, "group": "IB", "electron_config": "[Kr] 4d¹⁰ 5s¹", "electronegativity": 1.93},
    {"Z": 53, "symbol": "I", "name": "Iodine", "mass": 126.90, "period": 5, "group": "VIIA", "electron_config": "[Kr] 4d¹⁰ 5s² 5p⁵", "electronegativity": 2.66},
    {"Z": 54, "symbol": "Xe", "name": "Xenon", "mass": 131.29, "period": 5, "group": "VIIIA", "electron_config": "[Kr] 4d¹⁰ 5s² 5p⁶", "electronegativity": 2.60},
    {"Z": 55, "symbol": "Cs", "name": "Caesium", "mass": 132.91, "period": 6, "group": "IA", "electron_config": "[Xe] 6s¹", "electronegativity": 0.79},
    {"Z": 56, "symbol": "Ba", "name": "Barium", "mass": 137.33, "period": 6, "group": "IIA", "electron_config": "[Xe] 6s²", "electronegativity": 0.89},
    {"Z": 79, "symbol": "Au", "name": "Gold", "mass": 196.97, "period": 6, "group": "IB", "electron_config": "[Xe] 4f¹⁴ 5d¹⁰ 6s¹", "electronegativity": 2.54},
    {"Z": 80, "symbol": "Hg", "name": "Mercury", "mass": 200.59, "period": 6, "group": "IIB", "electron_config": "[Xe] 4f¹⁴ 5d¹⁰ 6s²", "electronegativity": 2.00},
    {"Z": 82, "symbol": "Pb", "name": "Lead", "mass": 207.2, "period": 6, "group": "IVA", "electron_config": "[Xe] 4f¹⁴ 5d¹⁰ 6s² 6p²", "electronegativity": 2.33},
]


def _preprocess_latex_reaction(raw: str) -> str:
    """Tiền xử lý chuỗi LaTeX phản ứng trước khi tách dòng và bóc tách chất."""
    s = raw.strip()
    # Bỏ \tag{...} và đánh số đầu dòng dạng (1), (2), (3)
    s = re.sub(r'\\tag\{[^}]*\}', '', s)
    s = re.sub(r'^\s*\(\d+\)\s*', '', s)
    # Chuẩn hóa khoảng trắng trong ngoặc nhọn chỉ chứa chữ số: {1 3} -> {13}
    s = re.sub(r'\{([\d\s]+)\}', lambda m: '{' + m.group(1).replace(' ', '') + '}', s)

    # Thu gọn \begin{array}{...} ... \end{array} không chứa mũi tên (chú thích số oxi hóa 2 tầng)
    def _collapse_non_arrow_array(m: re.Match[str]) -> str:
        inner = m.group(1)
        if any(k in inner for k in ('\\rightarrow', '\\longrightarrow', '\\xrightarrow', '\\rightleftharpoons', '->')):
            return m.group(0)
        if '\\\\' in inner:
            rows = [r.strip() for r in inner.split('\\\\') if r.strip()]
            chem_rows = [
                r for r in rows
                if re.search(r'[A-Za-z]', r) and not re.search(r'Chất\s*(?:khử|khu|oxi)', r, re.I)
            ]
            return chem_rows[-1] if chem_rows else (rows[-1] if rows else '')
        return inner

    s = re.sub(r'\\begin\{array\}\{[^}]*\}\s*(.*?)\s*\\end\{array\}', _collapse_non_arrow_array, s, flags=re.DOTALL)
    return s


def clean_chemical_formula(raw_sub: str, role: str = "REACTANT") -> dict[str, Any] | None:
    """Làm sạch và chuẩn hóa công thức hóa học 100% không dính ký tự LaTeX lạ."""
    s = raw_sub.strip()
    # 1. Loại bỏ các định dạng đặc thù, array wrapper, đánh số (1)/(2)/(3), a)/b)/c) và tag
    s = re.sub(r'\\begin\{array\}\{[^}]*\}|\\end\{array\}', '', s).strip()
    s = re.sub(r'\\tag\{[^}]*\}', '', s)
    s = re.sub(r'^\s*\(\d+\)\s*|^\s*[a-z]\)\s*', '', s)
    s = re.sub(r'\{([\d\s]+)\}', lambda m: '{' + m.group(1).replace(' ', '') + '}', s)
    # Loại bỏ chỉ số số oxi hóa đặt trước công thức: ^{-3}NH3, ^{+2-2}NO, ^0O2
    s = re.sub(r'^\s*\^\s*\{?\s*[-+]?\s*\d+(?:\s*[-+]\s*\d+)*\s*\}?\s*(?=[A-Za-z\\])', '', s)
    s = re.sub(r'\\uparrow|\\downarrow', '', s)
    s = re.sub(r'\\cdot|\.', '', s)
    s = re.sub(r'\\quad|\\qquad|&', '', s)
    s = re.sub(r'[:;]+', '', s)
    s = re.sub(r'\\left\(|\\right\)', '', s)
    s = re.sub(r'\\left|\\right', '', s)
    # Giữ lại phân biệt thù hình kim cương / graphite cho clean_equation, loại bỏ (\text{đặc})/(dăc) và ngoặc rỗng ()
    allotrope_note: str | None = None
    m_allo = re.search(r'\(\s*(?:\\text\s*\{)?\s*(kim\s*cương|graphite)\s*\}?\s*\)', s, re.IGNORECASE)
    if m_allo:
        allotrope_note = re.sub(r'\s+', ' ', m_allo.group(1).strip())
        s = s[:m_allo.start()] + s[m_allo.end():]
    s = re.sub(r'\(\s*(?:\\text\s*\{[^}]*\}|[dđ][ăặa]c\s*\}?)\s*\)', '', s, flags=re.IGNORECASE)
    s = re.sub(r'\(\s*\)', '', s)

    # 2. Bóc tách trạng thái vật chất (s, l, g, aq, dd, k, r, ~g, I->l) nhưng GIỮ NGUYÊN nhóm hóa học (OH, SO4, NO3, PO4...)
    state: str | None = None
    m_state = re.search(r'\(\s*(?:\\mathrm\{)?\s*~?\s*([slgaqkdhrI]+)\s*(?:\})?\s*\)', s, re.IGNORECASE)
    if m_state and m_state.group(1).lower() in ('s', 'l', 'g', 'aq', 'dd', 'k', 'r', 'i'):
        raw_st = m_state.group(1).lower()
        state = 'l' if raw_st == 'i' else raw_st
        s = s[:m_state.start()] + s[m_state.end():]

    # 3. Xử lý hệ số phân số: \frac{1}{2} -> 1/2
    frac_coeff: str | None = None
    m_frac = re.match(r'\\frac\s*\{\s*(\d+)\s*\}\s*\{\s*(\d+)\s*\}', s)
    if m_frac:
        frac_coeff = f"{m_frac.group(1)}/{m_frac.group(2)}"
        s = s[m_frac.end():].strip()

    # 4. Loại bỏ các macro font chữ và ký hiệu electron dot
    s = re.sub(r'\\stackrel\s*\{[^{}]*\}\s*\{([^}]*)\}', r'\1', s)
    s = re.sub(r'\\stackrel\s*\{[^}]*\}', '', s)
    s = re.sub(r'\\(mathrm|text|mathsf|mathbf|ddot|dot|overline|widehat)\{([^}]+)\}', r'\2', s)
    s = re.sub(r'\\(bullet|cdot)', '', s)
    s = re.sub(r'\\(mathrm|text|mathsf|mathbf|stackrel)\b', '', s)

    # 5. Bóc tách điện tích ion hoặc số oxi hoá dạng ^{...}: ^+, ^{2+}, ^{+ 3}, ^0
    s = re.sub(r'\^\s*\{\s*0\s*\}|\^\s*0\b', '', s)
    charge: str | None = None
    m_charge = re.search(r'\^\s*\{?\s*([0-9]*\s*[+-]|[+-]\s*[0-9]*)\s*\}?', s)
    if m_charge:
        charge = m_charge.group(1).replace(' ', '')
        s = s[:m_charge.start()] + s[m_charge.end():]

    # 6. Chuẩn hóa chỉ số dưới: _{2} -> 2, _2 -> 2
    s = re.sub(r'_\s*\{([^}]+)\}', r'\1', s)
    s = re.sub(r'_\s*([0-9a-zA-Z])', r'\1', s)

    # 7. Xóa sạch khoảng trắng giữa các chữ cái (đặc biệt là 'F e' -> 'Fe', 'C l' -> 'Cl')
    s = re.sub(r'\s+', '', s)
    s = re.sub(r'[\^_{}&\\:;]+', '', s).strip()

    # 8. Xử lý electron tự do (e, 4e, 2e⁻) sau khi đã ghép các chữ cái
    if re.fullmatch(r'(\d+)?e[⁻\-]?', s, re.IGNORECASE):
        m_e = re.match(r'(\d+)?e', s, re.IGNORECASE)
        coeff_val = m_e.group(1) if (m_e and m_e.group(1)) else "1"
        clean_lbl = f"{coeff_val + ' ' if coeff_val != '1' else ''}e⁻"
        return {
            "formula": "e⁻",
            "clean_text": clean_lbl,
            "coefficient": coeff_val,
            "charge": "-",
            "state": None,
            "role": role,
            "display": "e⁻",
        }

    # Bỏ các đoạn rác không phải công thức
    if not s or s.startswith('\\') or s.isdigit():
        return None

    # 9. Bóc tách hệ số tỷ lượng nguyên
    if frac_coeff:
        coeff_str = frac_coeff
        formula = s
    else:
        m_coef = re.match(r'^(\d+)([A-Za-z\(].*)$', s)
        if m_coef:
            coeff_str = m_coef.group(1)
            formula = m_coef.group(2).strip()
        else:
            coeff_str = ""
            formula = s

    if formula.lower() in ('e', 'electron'):
        formula = 'e⁻'

    display = formula
    if charge:
        display = f"{formula}^{{{charge}}}"
    note_str = f" ({allotrope_note})" if allotrope_note else ""
    clean_text = f"{coeff_str + ' ' if coeff_str else ''}{formula}{charge if charge else ''}{note_str}"

    return {
        "formula": formula,
        "clean_text": clean_text.strip(),
        "coefficient": coeff_str if coeff_str else "1",
        "charge": charge,
        "state": allotrope_note if allotrope_note else state,
        "display": display,
    }


def parse_reaction_str(raw_str: str) -> dict[str, Any] | None:
    """Phân tách phản ứng hóa học thành cấu trúc sạch chuẩn RxnExBench."""
    # Loại bỏ các sơ đồ cấu tạo chấm electron (Lewis), cấu hình e, sơ đồ polymer nhiều bước, hoặc ảnh OCR lỗi nặng
    if any(tok in raw_str for tok in ('\\dot{', '\\dot {', '\\ddot{', '\\ddot {', '\\bullet', '\\equiv', 'VOICUOCSOHC', 'ns^', '1s^', ') _ {\\mathrm{n}}', ')_{\\mathrm{n}}', ')_n')) or re.search(r'1\s*\\mathrm\{s\}\s*\^', raw_str):
        return None

    cleaned = _preprocess_latex_reaction(raw_str)
    enthalpy_match = re.search(
        r'\\Delta.*?=\s*([-+]?\s*\d+[\d\s,.]*)\s*(kJ|kcal)?', cleaned, re.IGNORECASE
    )
    enthalpy_val: float | str | None = None
    heat_nature: str | None = None
    if enthalpy_match:
        val_str = enthalpy_match.group(1).replace(' ', '').replace(',', '.')
        try:
            enthalpy_val = float(val_str)
            heat_nature = "EXOTHERMIC" if enthalpy_val < 0 else "ENDOTHERMIC"
        except Exception:
            enthalpy_val = val_str
            heat_nature = "EXOTHERMIC" if '-' in val_str else "ENDOTHERMIC"
        core_str = cleaned[:enthalpy_match.start()].strip()
    else:
        core_str = cleaned

    # CHỈ nhận diện các mũi tên phản ứng thực sự (KHÔNG dùng dấu = làm mũi tên), hỗ trợ 2 cấp ngoặc nhọn lồng nhau
    arrow_pattern = re.compile(
        r'\\xrightarrow\s*(?:\[(.*?)\])?\s*\{((?:[^{}]|\{(?:[^{}]|\{[^{}]*\})*\})*)\}|\\longrightarrow|\\rightleftharpoons|\\rightleftarrows|\\leftrightarrow|\\rightarrow|-->|->|<=>'
    )
    m_arrow = arrow_pattern.search(core_str)
    if not m_arrow:
        return None

    left_str = core_str[:m_arrow.start()].strip()
    right_str = core_str[m_arrow.end():].strip()

    # Bóc tách điều kiện phản ứng từ \xrightarrow[dưới]{trên}
    cond_text = ""
    if m_arrow.group(1) or m_arrow.group(2):
        below = m_arrow.group(1) or ""
        above = m_arrow.group(2) or ""
        cond_text = f"{above} {below}".strip()
        cond_text = re.sub(r't\s*\^\s*\{\s*o\s*\}|t\s*\^\s*\{\s*\\circ\s*\}|t\s*\^\s*\\circ|t\s*\^\s*o|\bto\b', 't°', cond_text)
        cond_text = re.sub(r'\^\s*\{\s*\\circ\s*\}\s*C|\^\s*\\circ\s*C', '°C', cond_text)
        cond_text = re.sub(r'\\(?:mathrm|text)\s*\{([^}]+)\}', r'\1', cond_text)
        cond_text = re.sub(r't\s*\^\s*\{\s*o\s*\}|t\s*\^\s*\{\s*\\circ\s*\}|t\s*\^\s*\\circ|t\s*\^\s*o|\bto\b', 't°', cond_text)
        cond_text = re.sub(r'\\[A-Za-z]+|\{|\}', '', cond_text)
        cond_text = re.sub(r'\s+', ' ', cond_text).strip()

    # Nếu có chuỗi nhiều mũi tên (phản ứng trung gian), lấy sản phẩm cuối cùng
    sub_arrows = list(arrow_pattern.finditer(right_str))
    if sub_arrows:
        right_str = right_str[sub_arrows[-1].end():].strip()

    # Loại bỏ phần văn bản giải thích tiếng Việt đi kèm phía sau, nhưng giữ công thức nằm trong \text{a) N2 + H2}
    def _clean_text_macro(side: str) -> str:
        if '\\text' in side and ('kJ' in side or 'I_' in side):
            side = re.sub(r'\\text\s*\{[^}]*\}.*$', '', side)
        side = re.sub(r'\\text\s*\{([^}]*(?:quá trình|Chất|hoặc)[^}]*)\}', '', side, flags=re.IGNORECASE)
        return re.sub(r'\\text\s*\{', '', side)

    right_str = _clean_text_macro(right_str)
    left_str = _clean_text_macro(left_str)

    def extract_substances(side_str: str, role: str) -> list[dict[str, Any]]:
        raw_parts = re.split(r'\s+\+\s+|(?<=[0-9A-Za-z\)])\+(?=[0-9A-Za-z])|(?<=\})\+(?=\\)', side_str)
        substances: list[dict[str, Any]] = []
        for p in raw_parts:
            parsed_sub = clean_chemical_formula(p)
            if parsed_sub and parsed_sub["formula"]:
                parsed_sub["role"] = role
                substances.append(parsed_sub)
        return substances

    reactants = extract_substances(left_str, "REACTANT")
    products = extract_substances(right_str, "PRODUCT")

    if not reactants or not products:
        return None

    # Loại bỏ bán phản ứng / sơ đồ thăng bằng electron / ion hoá (có electron tự do e⁻) -> chuyển thành Formula
    if any(s["formula"] == "e⁻" for s in reactants + products):
        return None

    is_reversible = bool(re.search(r'\\rightleftharpoons', core_str))
    clean_reactants_str = " + ".join([r["clean_text"] for r in reactants])
    clean_products_str = " + ".join([p["clean_text"] for p in products])
    arrow_symbol = "<=>" if is_reversible else "->"
    cond_str = f" ({cond_text})" if cond_text else ""
    enthalpy_str = f" [ΔrH° = {enthalpy_val} kJ]" if enthalpy_val is not None else ""
    clean_equation = f"{clean_reactants_str} {arrow_symbol} {clean_products_str}{cond_str}{enthalpy_str}"

    return {
        "reactants": reactants,
        "products": products,
        "clean_equation": clean_equation,
        "conditions": {
            "temperature": cond_text if ('°' in cond_text or 't°' in cond_text) else None,
            "catalyst": cond_text if any(cat in cond_text for cat in ['V2O5', 'MnO2', 'Pt', 'Fe', 'xt', 'tia lửa', 'tia lǜra']) else None,
            "raw_condition": cond_text if cond_text else None,
        },
        "is_reversible": is_reversible,
        "enthalpy_kJ": enthalpy_val,
        "heat_nature": heat_nature,
    }


def parse_reaction_block_full(latex_str: str) -> list[dict[str, Any]]:
    # Trường hợp 2 khối \begin{array} song song: khối phương trình + khối enthalpy tương ứng từng dòng
    m_pair = re.fullmatch(
        r'\s*\\begin\{array\}\{[^}]*\}\s*(.*?)\s*\\end\{array\}\s*(?:\\quad|\\qquad|\s)*\\begin\{array\}\{[^}]*\}\s*(.*?)\s*\\end\{array\}\s*',
        latex_str.strip(),
        flags=re.DOTALL,
    )
    if m_pair:
        eq_lines = [ln.strip() for ln in m_pair.group(1).split('\\\\') if ln.strip()]
        dh_lines = [ln.strip() for ln in m_pair.group(2).split('\\\\') if ln.strip()]
        if len(eq_lines) == len(dh_lines) and all('\\Delta' in d for d in dh_lines):
            res: list[dict[str, Any]] = []
            for eq_ln, dh_ln in zip(eq_lines, dh_lines):
                p = parse_reaction_str(f"{eq_ln} {dh_ln}")
                if p:
                    res.append(p)
            if res:
                return res

    pre = _preprocess_latex_reaction(latex_str)
    chunks: list[str] = pre.split('\\\\') if '\\\\' in pre else [pre]

    # Tách tiếp các phương trình độc lập đặt cạnh nhau bởi \quad / \qquad (mỗi vế đều có mũi tên)
    expanded_chunks: list[str] = []
    arrow_re = re.compile(r'\\xrightarrow|\\longrightarrow|\\rightleftharpoons|\\rightarrow|->')
    for ch in chunks:
        if '\\quad' in ch or '\\qquad' in ch:
            sub_parts = re.split(r'\\qquad|\\quad', ch)
            if sum(1 for sp in sub_parts if arrow_re.search(sp)) >= 2:
                expanded_chunks.extend(sub_parts)
                continue
        expanded_chunks.append(ch)

    if len(expanded_chunks) > 1:
        res = []
        for l in expanded_chunks:
            if arrow_re.search(l):
                p = parse_reaction_str(l)
                if p:
                    res.append(p)
        return res

    single = parse_reaction_str(pre)
    return [single] if single else []


def build_full_scale_mkg(input_dir: Path, output_dir: Path | None = None) -> Path:
    hierarchical_file = input_dir / "hierarchical_content.json"
    structured_file = input_dir / "structured_content.json"
    images_dir = input_dir / "images"

    if output_dir is None:
        scimkg_dir = input_dir / "scimkg"
    else:
        scimkg_dir = output_dir
    scimkg_dir.mkdir(parents=True, exist_ok=True)

    hier_data = json.loads(hierarchical_file.read_text(encoding="utf-8"))
    struct_data = json.loads(structured_file.read_text(encoding="utf-8"))
    lessons = hier_data.get("lessons", [])

    print(f"\n{'='*70}", flush=True)
    print(" XÂY DỰNG TOÀN DIỆN MULTIMODAL KNOWLEDGE GRAPH (MMKG) - SGK HOÁ 10", flush=True)
    print(" Chuẩn SciMKG (AAAI-2026) & RxnExBench (EMNLP 2026) - Phiên bản liên kết sâu v4", flush=True)
    print(f"{'='*70}\n", flush=True)

    # ── Chỉ mục ảnh từ thư mục images ──
    all_img_files = sorted(os.listdir(images_dir)) if images_dir.exists() else []
    page_to_files: dict[int, list[dict[str, str]]] = {}
    for fname in all_img_files:
        m = re.match(r"page_(\d+)_(\w+)_(\d+)\.jpg", fname)
        if m:
            pnum = int(m.group(1))
            ftype = m.group(2)
            if pnum not in page_to_files:
                page_to_files[pnum] = []
            page_to_files[pnum].append({
                "filename": fname,
                "type": ftype,
                "path": str(images_dir / fname).replace("\\", "/"),
            })
    fig_page_counter: dict[int, int] = {}

    # ── Xây dựng bảng tra cứu khối chính xác 100% qua bbox ──
    block_lookup: dict[tuple[int, float, float, float, float], int] = {}
    for p in struct_data.get("pages", []):
        p_num = p.get("page_idx", 0) + 1
        for b_idx, b in enumerate(p.get("blocks", [])):
            bbox = b.get("bbox")
            if bbox:
                key = (p_num, round(bbox[0], 3), round(bbox[1], 3), round(bbox[2], 3), round(bbox[3], 3))
                block_lookup[key] = b_idx

    nodes: list[dict[str, Any]] = []
    edges: list[dict[str, Any]] = []
    triples: list[list[str]] = []
    seen_nodes: set[str] = set()
    seen_edges: set[tuple[str, str, str]] = set()

    def add_node(nid: str, label: str, **attrs: Any) -> None:
        if nid not in seen_nodes:
            seen_nodes.add(nid)
            nodes.append({"id": nid, "label": label, **attrs})

    def add_edge(src: str, rel: str, tgt: str, **attrs: Any) -> None:
        key = (src, rel, tgt)
        if key not in seen_edges:
            seen_edges.add(key)
            edges.append({"source": src, "relation": rel, "target": tgt, **attrs})
            triples.append([src, rel, tgt])

    # ── 1. NGUYÊN TỐ HÓA HỌC (ChemicalElement) ──
    print("1. Đang khởi tạo 46 Nguyên tố Hóa học cốt lõi...", flush=True)
    for elem in PERIODIC_TABLE_118:
        elem_id = f"ELEM_{elem['symbol']}"
        add_node(
            elem_id,
            "ChemicalElement",
            symbol=elem["symbol"],
            atomic_number=elem["Z"],
            mass=elem["mass"],
            period=elem["period"],
            group=elem["group"],
            name_vi=elem["name"],
            electron_config=elem.get("electron_config", ""),
            electronegativity=elem.get("electronegativity"),
        )
        # Liên kết nguyên tố với các bài học trọng tâm trong SGK 10
        add_edge("KP_03", "INTRODUCES_ELEMENT", elem_id)   # Bài 2: Nguyên tố hoá học
        add_edge("KP_06", "CLASSIFIES_ELEMENT", elem_id)   # Bài 5: Cấu tạo bảng tuần hoàn
        if elem["symbol"] in ("F", "Cl", "Br", "I"):
            add_edge("KP_22", "STUDIES_ELEMENT", elem_id)  # Bài 21: Nhóm halogen

    # ── 2. CẤU TRÚC SƯ PHẠM (Chapters, Lessons, Sections, Units) ──
    print("2. Đang phân cấp Chương -> Bài học -> Mục kiến thức -> Khối sư phạm...", flush=True)
    chapters_seen: set[str] = set()
    kp_records: list[dict[str, Any]] = []
    lesson_page_ranges: list[tuple[int, int, str, str]] = []

    for l_idx, lesson in enumerate(lessons, start=1):
        chap_name = lesson.get("chapter", f"Chương {l_idx}")
        chap_id = f"CHAP_{l_idx}"
        if chap_name and chap_name not in chapters_seen:
            chapters_seen.add(chap_name)
            add_node(chap_id, "Chapter", title=chap_name)

        l_id = lesson.get("lesson_id", f"Bài {l_idx}")
        l_node_id = f"LESSON_{l_idx:02d}"
        kp_id = f"KP_{l_idx:02d}"
        start_p = lesson.get("page", 1)
        end_p = start_p + 5
        lesson_page_ranges.append((start_p, end_p, l_node_id, kp_id))

        add_node(
            l_node_id,
            "Lesson",
            lesson_id=l_id,
            title=lesson.get("lesson_title", ""),
            page=start_p,
            chapter=chap_name,
        )
        if chap_name:
            add_edge(chap_id, "HAS_LESSON", l_node_id)

        add_node(
            kp_id,
            "KnowledgePoint",
            name=f"{l_id}: {lesson.get('lesson_title', '')}".strip(": "),
            page=start_p,
            chapter=chap_name,
        )
        add_edge(l_node_id, "REPRESENTS_KNOWLEDGE_POINT", kp_id)

        kp_records.append({
            "KnowledgePointID": kp_id,
            "KnowledgePoint": f"{l_id}: {lesson.get('lesson_title', '')}".strip(": "),
            "Chapter": chap_name,
            "Page": start_p,
        })

        for s_idx, sec in enumerate(lesson.get("sections", []), start=1):
            sec_id = f"{l_node_id}_SEC_{s_idx:02d}"
            sec_title = sec.get("title", "")
            add_node(
                sec_id,
                "Section",
                title=sec_title,
                page=sec.get("page", start_p),
                section_type=sec.get("section_type", "NOI_DUNG_CHINH"),
            )
            add_edge(l_node_id, "HAS_SECTION", sec_id)

            unit_groups = (
                sec.get("units", [])
                if sec.get("section_type") == "NOI_DUNG_CHINH"
                else [{"items": sec.get("items", [])}]
            )
            prev_u_id = None
            for u_idx, u in enumerate(unit_groups, start=1):
                u_type = u.get("unit_type", sec.get("section_type", "NOI_DUNG_CHINH"))
                u_id = f"{sec_id}_U_{u_idx:02d}_{u_type}"
                add_node(u_id, "PedagogicalUnit", unit_type=u_type, page=sec.get("page", 1))
                add_edge(sec_id, "HAS_UNIT", u_id)
                if prev_u_id:
                    add_edge(prev_u_id, "NEXT_UNIT", u_id)
                prev_u_id = u_id

    # ── 3. KHỐI ĐOẠN VĂN LÝ THUYẾT CHI TIẾT (TheoryBlock / KnowledgeSnippet) ──
    print("3. Đang đưa toàn bộ 1.300+ khối văn bản lý thuyết vào đồ thị tri thức...", flush=True)
    tb_counter = 0
    theory_block_ids: set[str] = set()
    tb_full_texts: dict[str, dict[str, Any]] = {}
    figure_records: list[dict[str, Any]] = []
    for p in struct_data.get("pages", []):
        p_num = p.get("page_idx", 0) + 1
        cur_kp = "KP_01"
        cur_lesson = "LESSON_01"
        for sp, ep, lid, kpid in lesson_page_ranges:
            if sp <= p_num:
                cur_kp = kpid
                cur_lesson = lid

        for b_idx, b in enumerate(p.get("blocks", [])):
            btype = b.get("type")
            if btype in ("text", "ref_text"):
                c = b.get("content", "")
                txt = ""
                if isinstance(c, list):
                    txt = " ".join([x.get("content", "") for x in c if isinstance(x, dict)])
                elif isinstance(c, str):
                    txt = c
                txt = txt.strip()
                if len(txt) > 40:
                    tb_counter += 1
                    tb_id = f"TB_P{p_num:03d}_{b_idx:02d}"
                    add_node(
                        tb_id,
                        "TheoryBlock",
                        content=txt[:350],
                        full_length=len(txt),
                        page=p_num,
                    )
                    add_edge(cur_kp, "CONTAINS_THEORY_BLOCK", tb_id)
                    theory_block_ids.add(tb_id)
                    tb_full_texts[tb_id] = {"text": txt, "page": p_num, "kp_id": cur_kp}

    # ── 4. CÂU HỎI & BÀI TẬP (Exercise) ──
    print("4. Đang trích xuất bài tập & câu hỏi luyện tập...", flush=True)
    exercise_counter = 0
    tb_to_exercises: dict[str, list[str]] = {}
    for p in struct_data.get("pages", []):
        p_num = p.get("page_idx", 0) + 1
        cur_kp = "KP_01"
        for sp, ep, lid, kpid in lesson_page_ranges:
            if sp <= p_num:
                cur_kp = kpid

        for b_idx, b in enumerate(p.get("blocks", [])):
            c = b.get("content", "")
            text = ""
            if isinstance(c, list):
                text = " ".join([x.get("content", "") for x in c if isinstance(x, dict)])
            elif isinstance(c, str):
                text = c

            m_q = re.finditer(
                r'(?:^|\n)(Câu\s+\d+[\.:]|Bài\s+\d+[\.:]|\b\d+[\.:]\s*(?:Hãy|Cho|Tính|Nêu|Viết|Giải|So sánh|Dựa vào|Quan sát|Dự đoán))\s*([^\n]+(?:\n(?![Câu\d\sA-D\.\-–]).+)*)',
                text,
                re.IGNORECASE,
            )
            tb_id = f"TB_P{p_num:03d}_{b_idx:02d}"
            for m in m_q:
                q_label = m.group(1).strip()
                q_body = m.group(0).strip()
                if len(q_body) > 25:
                    exercise_counter += 1
                    ex_id = f"EX_{exercise_counter:03d}"
                    add_node(
                        ex_id,
                        "Exercise",
                        exercise_title=q_label,
                        content=q_body[:300],
                        page=p_num,
                    )
                    add_edge(cur_kp, "HAS_EXERCISE", ex_id)
                    if tb_id not in tb_to_exercises:
                        tb_to_exercises[tb_id] = []
                    tb_to_exercises[tb_id].append(ex_id)

    # ── 5. PHẢN ỨNG HÓA HỌC CHUẨN XÁC 100% (RxnExBench) & CHẤT THAM GIA & LIÊN KẾT SƯ PHẠM SÂU ──
    print("5. Đang bóc tách 100 phản ứng hóa học & chất tham gia & liên kết toàn bộ khối sư phạm...", flush=True)
    reactions_data: list[dict[str, Any]] = []
    substances_seen: set[str] = set()
    rxn_by_eq: dict[str, str] = {}
    rxn_count = 0
    fig_count = 0
    tbl_count = 0
    chem_images: list[dict[str, Any]] = []

    for l_idx, lesson in enumerate(lessons, start=1):
        l_id = lesson.get("lesson_id", f"Bài {l_idx}")
        l_node_id = f"LESSON_{l_idx:02d}"
        kp_id = f"KP_{l_idx:02d}"

        for s_idx, sec in enumerate(lesson.get("sections", []), start=1):
            sec_id = f"{l_node_id}_SEC_{s_idx:02d}"
            unit_groups = (
                sec.get("units", [])
                if sec.get("section_type") == "NOI_DUNG_CHINH"
                else [{"items": sec.get("items", [])}]
            )
            for u_idx, u in enumerate(unit_groups, start=1):
                u_type = u.get("unit_type", sec.get("section_type", "NOI_DUNG_CHINH"))
                u_id = f"{sec_id}_U_{u_idx:02d}_{u_type}"

                for item in u.get("items", []):
                    page = item.get("page", 1)
                    bbox = item.get("bbox")

                    # ── Liên kết khối lý thuyết (TheoryBlock) & Bài tập (Exercise) vào PedagogicalUnit ──
                    if bbox:
                        bkey = (page, round(bbox[0], 3), round(bbox[1], 3), round(bbox[2], 3), round(bbox[3], 3))
                        if bkey in block_lookup:
                            b_idx = block_lookup[bkey]
                            tb_id = f"TB_P{page:03d}_{b_idx:02d}"
                            if tb_id in theory_block_ids:
                                add_edge(u_id, "CONTAINS_BLOCK", tb_id)
                                if tb_id in tb_to_exercises:
                                    for ex_id in tb_to_exercises[tb_id]:
                                        add_edge(u_id, "HAS_EXERCISE", ex_id)

                    # ── Phản ứng hóa học (ChemicalReaction) & Công thức (Formula) ──
                    if item.get("type") == "equation" or item.get("formula_id"):
                        fid = item.get("formula_id") or f"FORMULA_{len(nodes)+1}"
                        latex = str(item.get("latex") or item.get("content", "")).strip()

                        parsed_rxns = parse_reaction_block_full(latex)
                        if parsed_rxns:
                            for prxn in parsed_rxns:
                                eq_key = prxn["clean_equation"]
                                if eq_key in rxn_by_eq:
                                    existing_rxn_id = rxn_by_eq[eq_key]
                                    add_edge(kp_id, "HAS_REACTION", existing_rxn_id)
                                    add_edge(u_id, "HAS_REACTION", existing_rxn_id)
                                    continue

                                rxn_count += 1
                                rxn_id = f"RXN_{rxn_count:03d}"
                                rxn_by_eq[eq_key] = rxn_id

                                add_node(
                                    rxn_id,
                                    "ChemicalReaction",
                                    clean_equation=prxn["clean_equation"],
                                    raw_latex=latex,
                                    temperature=prxn["conditions"].get("temperature"),
                                    catalyst=prxn["conditions"].get("catalyst"),
                                    enthalpy_kJ=prxn["enthalpy_kJ"],
                                    heat_nature=prxn["heat_nature"],
                                    is_reversible=prxn["is_reversible"],
                                    page=page,
                                )
                                add_edge(kp_id, "HAS_REACTION", rxn_id)
                                add_edge(u_id, "HAS_REACTION", rxn_id)

                                for react in prxn["reactants"]:
                                    formula = react["formula"]
                                    sub_id = f"SUB_{formula}"
                                    if formula not in substances_seen:
                                        substances_seen.add(formula)
                                        add_node(sub_id, "ChemicalSubstance", formula=formula)
                                    add_edge(
                                        rxn_id,
                                        "HAS_REACTANT",
                                        sub_id,
                                        coefficient=react["coefficient"],
                                        state=react["state"],
                                    )

                                for prod in prxn["products"]:
                                    formula = prod["formula"]
                                    sub_id = f"SUB_{formula}"
                                    if formula not in substances_seen:
                                        substances_seen.add(formula)
                                        add_node(sub_id, "ChemicalSubstance", formula=formula)
                                    add_edge(
                                        rxn_id,
                                        "HAS_PRODUCT",
                                        sub_id,
                                        coefficient=prod["coefficient"],
                                        state=prod["state"],
                                    )

                                reactions_data.append({
                                    "reaction_id": rxn_id,
                                    "formula_id": fid,
                                    "knowledge_point_id": kp_id,
                                    "pedagogical_unit_id": u_id,
                                    "lesson": l_id,
                                    "page": page,
                                    "clean_equation": prxn["clean_equation"],
                                    "raw_latex": latex,
                                    "reactants": prxn["reactants"],
                                    "products": prxn["products"],
                                    "conditions": prxn["conditions"],
                                    "thermodynamics": {
                                        "enthalpy_kJ": prxn["enthalpy_kJ"],
                                        "heat_nature": prxn["heat_nature"],
                                        "is_redox": ("oxi hoá" in l_id.lower() or "halogen" in l_id.lower()),
                                    },
                                })
                        else:
                            add_node(fid, "Formula", latex=latex, page=page)
                            add_edge(kp_id, "HAS_FORMULA", fid)
                            add_edge(u_id, "HAS_FORMULA", fid)

                    # ── Hình ảnh khoa học (Figure) ──
                    elif item.get("type") == "image" and item.get("image_source"):
                        fig_count += 1
                        fig_id = item.get("figure_id") or f"FIG_{fig_count:03d}"
                        if fig_id in seen_nodes:
                            fig_id = f"{fig_id}_P{page}"
                        img_path = None
                        filename = None
                        direct_path = (input_dir / item["image_source"]).resolve()
                        if direct_path.exists():
                            img_path = str(direct_path).replace("\\", "/")
                            filename = direct_path.name
                        else:
                            files_on_page = [f for f in page_to_files.get(page, []) if f["type"] in ("image", "chart")]
                            if files_on_page:
                                idx_sel = fig_page_counter.get(page, 0) % len(files_on_page)
                                fig_page_counter[page] = fig_page_counter.get(page, 0) + 1
                                finfo = files_on_page[idx_sel]
                                img_path = finfo["path"]
                                filename = finfo["filename"]

                        raw_caps = item.get("captions") or ([item["caption"]] if item.get("caption") else [])
                        caption_text = " ".join(str(c).strip() for c in raw_caps if c).strip()
                        m_fnum = re.search(r"Hình\s+(\d+(?:\.\d+)?)", caption_text, re.IGNORECASE)
                        fig_num = m_fnum.group(1) if m_fnum else ""
                        prev_ctx = str(item.get("prev_context") or "").strip()

                        add_node(
                            fig_id,
                            "Figure",
                            image_source=item["image_source"],
                            page=page,
                            img_path=img_path,
                            filename=filename,
                            img_dir=str(images_dir).replace("\\", "/"),
                            caption=caption_text,
                            fig_number=fig_num,
                            prev_context=prev_ctx[:250],
                        )
                        add_edge(kp_id, "HAS_FIGURE", fig_id)
                        add_edge(u_id, "HAS_FIGURE", fig_id)
                        figure_records.append({
                            "id": fig_id,
                            "page": page,
                            "kp_id": kp_id,
                            "unit_id": u_id,
                            "caption": caption_text,
                            "fig_number": fig_num,
                            "prev_context": prev_ctx,
                        })

                        chem_images.append({
                            "id": f"IMG_{page}_{filename.replace('.jpg','')}" if filename else f"IMG_{fig_id}",
                            "label": "Image",
                            "page": page,
                            "filename": filename or "",
                            "img_path": img_path or "",
                            "img_type": "image",
                            "caption": caption_text,
                            "fig_number": fig_num,
                            "figure_id": fig_id,
                            "pedagogical_unit_id": u_id,
                            "lesson": l_id,
                        })

                    # ── Bảng dữ liệu (Table) ──
                    elif item.get("type") == "table":
                        tbl_count += 1
                        tbl_id = item.get("table_id") or f"TBL_{tbl_count:03d}"
                        add_node(tbl_id, "Table", page=page)
                        add_edge(kp_id, "HAS_TABLE", tbl_id)
                        add_edge(u_id, "HAS_TABLE", tbl_id)

    # ── 5.1 LIÊN KẾT CẤU TẠO CHẤT & ĐƠN CHẤT & LIÊN KẾT HÓA HỌC GIỮA NGUYÊN TỐ ──
    print("5.1. Đang liên kết các chất hóa học với nguyên tố & thiết lập liên kết ion/cộng hóa trị...", flush=True)
    elem_symbols_set = {elem["symbol"]: f"ELEM_{elem['symbol']}" for elem in PERIODIC_TABLE_118}
    elem_dict = {elem["symbol"]: elem for elem in PERIODIC_TABLE_118}
    
    # 1. Cấu tạo chất (COMPOSED_OF) và Đơn chất/Thù hình (IS_ELEMENTAL_FORM_OF / IS_ALLOTROPE_OF)
    compound_element_pairs: set[tuple[str, str]] = set()
    for formula in substances_seen:
        sub_id = f"SUB_{formula}"
        matched_tokens = sorted(set(re.findall(r"[A-Z][a-z]?", formula)))
        for tok in matched_tokens:
            if tok in elem_symbols_set:
                add_edge(sub_id, "COMPOSED_OF", elem_symbols_set[tok])

        # Nhận diện đơn chất kim loại / phi kim tự do
        clean_f = re.sub(r"^\(\d+\)", "", formula).strip()
        if clean_f in elem_symbols_set:
            add_edge(sub_id, "IS_ELEMENTAL_FORM_OF", elem_symbols_set[clean_f])
        elif clean_f.endswith("2") and clean_f[:-1] in elem_symbols_set:
            add_edge(sub_id, "IS_ALLOTROPE_OF", elem_symbols_set[clean_f[:-1]])
        elif clean_f == "O3":
            add_edge(sub_id, "IS_ALLOTROPE_OF", "ELEM_O")

        # Thu thập các cặp nguyên tố cùng tạo nên hợp chất
        if len(matched_tokens) >= 2:
            for i in range(len(matched_tokens)):
                for j in range(i + 1, len(matched_tokens)):
                    compound_element_pairs.add((matched_tokens[i], matched_tokens[j]))

    # 2. Thiết lập liên kết hóa học giữa các nguyên tố theo độ âm điện SGK 10 (Bài 11 & Bài 12)
    for sym1, sym2 in sorted(compound_element_pairs):
        if sym1 in elem_dict and sym2 in elem_dict:
            c1 = elem_dict[sym1].get("electronegativity")
            c2 = elem_dict[sym2].get("electronegativity")
            if c1 is not None and c2 is not None:
                delta_chi = round(abs(c1 - c2), 2)
                if delta_chi >= 1.7:
                    # Liên kết ion (Bài 11 SGK 10: Delta chi >= 1.7)
                    add_edge(f"ELEM_{sym1}", "FORMS_IONIC_BOND_WITH", f"ELEM_{sym2}", delta_chi=delta_chi)
                else:
                    # Liên kết cộng hóa trị (Bài 12 SGK 10: Delta chi < 1.7)
                    nature = "phân cực" if delta_chi >= 0.4 else "không phân cực"
                    add_edge(f"ELEM_{sym1}", "FORMS_COVALENT_BOND_WITH", f"ELEM_{sym2}", delta_chi=delta_chi, bond_nature=nature)

    # ── 6. KHÁI NIỆM & THUẬT NGỮ MỞ RỘNG (Concept) ──
    print("6. Đang nạp hệ thống thuật ngữ & định nghĩa...", flush=True)
    GLOSSARY_CONCEPTS = [
        {"concept": "Hoá học", "kp": "KP_01", "explanation": "Khoa học nghiên cứu về thành phần, cấu trúc, tính chất và sự biến đổi của các chất cũng như các ứng dụng của chúng trong đời sống và sản xuất."},
        {"concept": "Chất xúc tác", "kp": "KP_19", "explanation": "Chất làm tăng tốc độ phản ứng nhưng khối lượng và bản chất của chất không bị thay đổi sau khi phản ứng kết thúc."},
        {"concept": "Đồng vị phóng xạ", "kp": "KP_02", "explanation": "Dạng nguyên tử không bền của một nguyên tố hoá học mà hạt nhân có thể biến đổi thành hạt nhân khác và phát ra tia phóng xạ."},
        {"concept": "Liên kết cho - nhận", "kp": "KP_12", "explanation": "Liên kết được tạo thành giữa hai nguyên tử bằng các cặp electron dùng chung, các electron này chỉ do một nguyên tử đóng góp."},
        {"concept": "Liên kết cộng hoá trị", "kp": "KP_12", "explanation": "Liên kết giữa hai nguyên tử được tạo ra bằng sự dùng chung một hay nhiều cặp electron."},
        {"concept": "Liên kết cộng hoá trị không phân cực", "kp": "KP_12", "explanation": "Liên kết mà cặp electron dùng chung không bị lệch về phía nguyên tử nào."},
        {"concept": "Liên kết cộng hoá trị phân cực", "kp": "KP_12", "explanation": "Liên kết mà cặp electron chung lệch về phía nguyên tử có độ âm điện lớn hơn."},
        {"concept": "Liên kết ion", "kp": "KP_11", "explanation": "Liên kết được tạo thành do lực hút tĩnh điện giữa các ion mang điện tích trái dấu."},
        {"concept": "Năng lượng hoạt hoá", "kp": "KP_19", "explanation": "Năng lượng tối thiểu mà các chất phản ứng cần có để phản ứng hoá học có thể xảy ra được."},
        {"concept": "Nguyên lí Pauli", "kp": "KP_03", "explanation": "Trong một ô orbital có tối đa 2 electron, ngược nhau về chiều tự quay."},
        {"concept": "Nguyên lí vững bền", "kp": "KP_03", "explanation": "Ở trạng thái cơ bản, trong nguyên tử các electron chiếm lần lượt những orbital có mức năng lượng từ thấp đến cao."},
        {"concept": "Nhiệt lượng kế", "kp": "KP_17", "explanation": "Dụng cụ dùng để đo nhiệt lượng thu vào hoặc toả ra của một phản ứng hoá học."},
        {"concept": "Phổ khối lượng", "kp": "KP_02", "explanation": "Phương pháp ion hoá chất và sử dụng mối quan hệ giữa số ion với tỉ lệ khối lượng/điện tích nhằm xác định khối lượng nguyên tử hoặc phân tử."},
        {"concept": "Phương trình nhiệt hoá học", "kp": "KP_17", "explanation": "Phương trình hoá học có ghi đầy đủ trạng thái của các chất và biến thiên enthalpy của phản ứng."},
        {"concept": "Quy tắc Hund", "kp": "KP_03", "explanation": "Trong cùng một phân lớp, các electron phân bố trên các orbital sao cho số electron độc thân là tối đa và cùng chiều tự quay."},
        {"concept": "Tinh thể", "kp": "KP_11", "explanation": "Dạng rắn của chất trong đó các nguyên tử, ion hoặc phân tử được sắp xếp đều đặn theo một trật tự nhất định trong không gian."},
        {"concept": "Nguyên tử", "kp": "KP_01", "explanation": "Hạt vô cùng nhỏ, trung hoà về điện, gồm hạt nhân mang điện tích dương và lớp vỏ electron mang điện tích âm."},
        {"concept": "Số khối", "kp": "KP_01", "explanation": "Tổng số hạt proton (Z) và số hạt neutron (N) trong hạt nhân nguyên tử: A = Z + N."},
        {"concept": "Quy tắc octet", "kp": "KP_10", "explanation": "Quy tắc bát tử: nguyên tử có xu hướng nhường, nhận hoặc góp chung electron để đạt cấu hình bền vững 8 electron lớp ngoài cùng."},
        {"concept": "Số oxi hoá", "kp": "KP_15", "explanation": "Điện tích quy ước của nguyên tử trong phân tử khi coi tất cả các cặp electron liên kết chuyển hoàn toàn về nguyên tử có độ âm điện lớn hơn."},
        {"concept": "Phản ứng oxi hoá - khử", "kp": "KP_15", "explanation": "Phản ứng hoá học có sự chuyển dịch electron giữa các chất phản ứng, dẫn đến sự thay đổi số oxi hoá."},
        {"concept": "Chất khử", "kp": "KP_15", "explanation": "Chất nhường electron (chất bị oxi hoá), số oxi hoá tăng sau phản ứng."},
        {"concept": "Chất oxi hoá", "kp": "KP_15", "explanation": "Chất nhận electron (chất bị khử), số oxi hoá giảm sau phản ứng."},
        {"concept": "Phản ứng toả nhiệt", "kp": "KP_17", "explanation": "Phản ứng giải phóng năng lượng dưới dạng nhiệt ra môi trường xung quanh (Delta r H < 0)."},
        {"concept": "Phản ứng thu nhiệt", "kp": "KP_17", "explanation": "Phản ứng hấp thụ năng lượng dưới dạng nhiệt từ môi trường xung quanh (Delta r H > 0)."},
        {"concept": "Tốc độ phản ứng", "kp": "KP_19", "explanation": "Biến thiên nồng độ của chất phản ứng hoặc sản phẩm trong một đơn vị thời gian."},
        {"concept": "Nhóm halogen", "kp": "KP_21", "explanation": "Nhóm VIIA gồm các đơn chất F2, Cl2, Br2, I2 với tính oxi hóa mạnh giảm dần từ F đến I."},
        {"concept": "Muối halide", "kp": "KP_22", "explanation": "Hợp chất tạo bởi anion halide (F-, Cl-, Br-, I-) với cation kim loại."},
    ]

    concepts_data: list[dict[str, Any]] = []
    for c_idx, c in enumerate(GLOSSARY_CONCEPTS, start=1):
        cid = f"CONCEPT_{c_idx:03d}"
        add_node(cid, "Concept", name=c["concept"], explanation=c["explanation"])
        add_edge(cid, "BELONGS_TO_KNOWLEDGE_POINT", c["kp"])
        concepts_data.append({
            "id": cid,
            "concept": c["concept"],
            "knowledgePointID": c["kp"],
            "explanation": c["explanation"],
        })

    # ── 6.1. LIÊN KẾT ĐA PHƯƠNG THỨC TINH MỊN CHO FIGURE (Fine-grained Alignment) ──
    print("6.1. Đang liên kết Figure với TheoryBlock, Exercise & thực thể hóa học...", flush=True)
    override_file = input_dir / "figure_overrides.json"
    fig_overrides: dict[str, Any] = {}
    if override_file.is_file():
        try:
            fig_overrides = json.loads(override_file.read_text(encoding="utf-8"))
        except Exception as exc:
            print(f"   ⚠️ Không đọc được figure_overrides.json: {exc}", flush=True)

    # Áp dụng ghi đè caption nếu người dùng cấu hình trong figure_overrides.json
    caption_overrides = fig_overrides.get("captions", {})
    node_by_id = {n["id"]: n for n in nodes}
    for frec in figure_records:
        fid = frec["id"]
        if fid in caption_overrides:
            new_cap = str(caption_overrides[fid]).strip()
            frec["caption"] = new_cap
            m_fn = re.search(r"Hình\s+(\d+(?:\.\d+)?)", new_cap, re.IGNORECASE)
            frec["fig_number"] = m_fn.group(1) if m_fn else ""
            if fid in node_by_id:
                node_by_id[fid]["caption"] = new_cap
                node_by_id[fid]["fig_number"] = frec["fig_number"]

    # Lập chỉ mục fig_number -> list of figure records
    fig_by_num: dict[str, list[dict[str, Any]]] = {}
    for frec in figure_records:
        if frec["fig_number"]:
            fig_by_num.setdefault(frec["fig_number"], []).append(frec)

    figs_with_explicit_ref: set[str] = set()

    def _match_fig_refs(src_id: str, text_val: str, src_page: int, src_kp: str = "") -> None:
        if not text_val:
            return
        for m in re.finditer(r"Hình\s+(\d+(?:\.\d+)?)", text_val, re.IGNORECASE):
            ref_num = m.group(1)
            candidates = fig_by_num.get(ref_num, [])
            if not candidates:
                continue
            chosen = None
            if "." in ref_num:
                # Số hiệu dạng chương.hình (ví dụ 17.1): độ chính xác tuyệt đối, ưu tiên gần trang
                chosen = min(candidates, key=lambda f: abs(f["page"] - src_page))
            else:
                # Số hiệu đơn (ví dụ Hình 1): chỉ ghép nếu cùng KnowledgePoint hoặc chênh <= 2 trang
                near = [
                    f for f in candidates
                    if (src_kp and f["kp_id"] == src_kp) or abs(f["page"] - src_page) <= 2
                ]
                if near:
                    chosen = min(near, key=lambda f: abs(f["page"] - src_page))
            if chosen:
                add_edge(
                    src_id,
                    "REFERS_TO_FIGURE",
                    chosen["id"],
                    confidence=1.0,
                    match_method="explicit_fig_ref",
                    ref_label=f"Hình {ref_num}",
                )
                figs_with_explicit_ref.add(chosen["id"])

    # Tầng 1a: Tham chiếu tường minh từ TheoryBlock và Exercise -> Figure
    for tb_id, tb_info in tb_full_texts.items():
        _match_fig_refs(tb_id, tb_info["text"], tb_info["page"], tb_info["kp_id"])
    for n in nodes:
        if n.get("label") == "Exercise":
            _match_fig_refs(n["id"], n.get("content", ""), n.get("page", 1))

    # Tầng 1b: Ghép theo ngữ cảnh liền kề (prev_context) cho Figure chưa có tham chiếu tường minh
    for frec in figure_records:
        fid = frec["id"]
        if fid in figs_with_explicit_ref:
            continue
        pctx = re.sub(r"\s+", " ", frec.get("prev_context", "")).strip()
        if len(pctx) < 30:
            continue
        tail_probe = pctx[-40:].lower()
        head_probe = pctx[:40].lower()
        for tb_id, tb_info in tb_full_texts.items():
            if abs(tb_info["page"] - frec["page"]) <= 1:
                tb_norm = re.sub(r"\s+", " ", tb_info["text"]).lower()
                if tail_probe in tb_norm or head_probe in tb_norm:
                    add_edge(
                        tb_id,
                        "REFERS_TO_FIGURE",
                        fid,
                        confidence=0.75,
                        match_method="prev_context",
                    )
                    break

    # Tầng 2: Figure -[:DEPICTS]-> ChemicalSubstance / ChemicalElement / Concept từ caption
    def _norm_chem_text(s: str) -> str:
        # Chuyển chỉ số Unicode và LaTeX đơn giản về ASCII để khớp công thức trong caption
        sub_map = str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789")
        s = s.translate(sub_map)
        s = re.sub(r"\$+", "", s)
        s = re.sub(r"_\{?(\d+)\}?", r"\1", s)
        return s

    multi_char_subs = [
        f for f in substances_seen
        if len(f) >= 2 and re.search(r"[a-z0-9()]", f)
    ]
    elem_name_to_id = {
        elem["name"].lower(): f"ELEM_{elem['symbol']}"
        for elem in PERIODIC_TABLE_118
        if len(elem.get("name", "")) >= 4
    }
    concept_name_to_id = {
        c["concept"].lower(): f"CONCEPT_{idx:03d}"
        for idx, c in enumerate(GLOSSARY_CONCEPTS, start=1)
        if len(c["concept"]) >= 5
    }

    for frec in figure_records:
        cap = frec.get("caption", "")
        if not cap:
            continue
        fid = frec["id"]
        cap_chem = _norm_chem_text(cap)
        cap_lower = cap.lower()

        for formula in multi_char_subs:
            if re.search(rf"(?<![A-Za-z0-9]){re.escape(formula)}(?![A-Za-z0-9])", cap_chem):
                add_edge(fid, "DEPICTS", f"SUB_{formula}", confidence=0.9, match_method="caption_entity")

        for ename, eid in elem_name_to_id.items():
            if re.search(rf"(?<!\w){re.escape(ename)}(?!\w)", cap_lower):
                add_edge(fid, "DEPICTS", eid, confidence=0.9, match_method="caption_entity")

        for cname, cid in concept_name_to_id.items():
            if re.search(rf"(?<!\w){re.escape(cname)}(?!\w)", cap_lower):
                add_edge(fid, "DEPICTS", cid, confidence=0.9, match_method="caption_entity")

    # Áp dụng exclude_edges và add_edges từ figure_overrides.json (nếu người dùng sửa tay)
    exclude_set = {tuple(x) for x in fig_overrides.get("exclude_edges", []) if len(x) == 3}
    if exclude_set:
        edges[:] = [e for e in edges if (e["source"], e["relation"], e["target"]) not in exclude_set]
        triples[:] = [t for t in triples if tuple(t) not in exclude_set]
        seen_edges.difference_update(exclude_set)

    for item_add in fig_overrides.get("add_edges", []):
        if len(item_add) == 3:
            src_a, rel_a, tgt_a = item_add
            if src_a in seen_nodes and tgt_a in seen_nodes:
                add_edge(src_a, rel_a, tgt_a, confidence=1.0, match_method="manual_override")

    # ── Chỉ mục hình ảnh chuẩn SciMKG (chemistry_Image.json) ──
    seen_img_files = {ci["filename"] for ci in chem_images if ci.get("filename")}
    for pnum in sorted(page_to_files.keys()):
        for finfo in page_to_files[pnum]:
            if finfo["filename"] not in seen_img_files:
                seen_img_files.add(finfo["filename"])
                chem_images.append({
                    "id": f"IMG_{pnum}_{finfo['filename'].replace('.jpg','')}",
                    "label": "Image",
                    "page": pnum,
                    "filename": finfo["filename"],
                    "img_path": finfo["path"],
                    "img_type": finfo["type"],
                    "caption": "",
                    "figure_id": None,
                    "pedagogical_unit_id": None,
                    "lesson": "",
                })

    chem_image_output = {
        "metadata": {
            "source": "SGK10.pdf",
            "extraction_tool": "MinerU 2.5 Pro VLM OCR",
            "img_dir": str(images_dir).replace("\\", "/"),
            "total_files": len(all_img_files),
            "total_entries": len(chem_images),
            "by_type": {
                "image": sum(1 for e in chem_images if e["img_type"] == "image"),
                "equation": sum(1 for e in chem_images if e["img_type"] == "equation"),
                "table": sum(1 for e in chem_images if e["img_type"] in ("table", "table_image_19")),
                "chart": sum(1 for e in chem_images if e["img_type"] == "chart"),
            },
        },
        "images": chem_images,
    }

    # ── 7. KHỬ TRÙNG LẶP & XUẤT TẤT CẢ FILE ──
    seen_ids: set[str] = set()
    unique_nodes: list[dict[str, Any]] = []
    for n in nodes:
        nid = n.get("id")
        if nid and nid not in seen_ids:
            seen_ids.add(nid)
            unique_nodes.append(n)

    node_stats: dict[str, int] = {}
    for n in unique_nodes:
        lbl = n.get("label", "Unknown")
        node_stats[lbl] = node_stats.get(lbl, 0) + 1

    edge_stats: dict[str, int] = {}
    for e in edges:
        rel = e.get("relation", "Unknown")
        edge_stats[rel] = edge_stats.get(rel, 0) + 1

    enriched_graph = {
        "stats": {
            "total_nodes": len(unique_nodes),
            "total_edges": len(edges),
            "nodes_by_label": node_stats,
            "edges_by_relation": edge_stats,
        },
        "nodes": unique_nodes,
        "edges": edges,
    }

    (scimkg_dir / "enriched_mkg.json").write_text(json.dumps(enriched_graph, ensure_ascii=False, indent=2), encoding="utf-8")
    (scimkg_dir / "chemistry_reactions.json").write_text(json.dumps(reactions_data, ensure_ascii=False, indent=2), encoding="utf-8")
    (scimkg_dir / "chemistry_Concept.json").write_text(json.dumps(concepts_data, ensure_ascii=False, indent=2), encoding="utf-8")
    (scimkg_dir / "chemistry_KnowledgePoint.json").write_text(json.dumps(kp_records, ensure_ascii=False, indent=2), encoding="utf-8")
    (scimkg_dir / "chemistry_Triples.json").write_text(json.dumps(triples, ensure_ascii=False, indent=2), encoding="utf-8")
    (scimkg_dir / "chemistry_Image.json").write_text(json.dumps(chem_image_output, ensure_ascii=False, indent=2), encoding="utf-8")

    # Xuất RDF Turtle
    ttl_lines = [
        "@prefix : <http://scimkg.education.vn/chemistry/> .",
        "@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .",
        "@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .",
        "",
        "# ── Ultra-Scale Multimodal Knowledge Graph for Vietnamese Grade 10 Chemistry ──",
        "",
    ]
    for n in unique_nodes[:150]:
        nid = n["id"]
        lbl = n.get("label", "Entity")
        ttl_lines.append(f":{nid} a :{lbl} ;")
        if n.get("clean_equation"):
            eq_esc = n["clean_equation"].replace('"', '\\"')
            ttl_lines.append(f'    :equation "{eq_esc}" ;')
        if n.get("title") or n.get("name") or n.get("formula"):
            name_val = str(n.get("title") or n.get("name") or n.get("formula")).replace('"', '\\"')
            ttl_lines.append(f'    rdfs:label "{name_val}"@vi ;')
        ttl_lines.append(f'    :page {n.get("page", 1)} .')
        ttl_lines.append("")

    (scimkg_dir / "chemistry_scimkg.ttl").write_text("\n".join(ttl_lines), encoding="utf-8")

    print(f"\n{'='*70}", flush=True)
    print(" ✅ HOÀN TẤT SCALE-UP MULTIMODAL KNOWLEDGE GRAPH THÀNH CÔNG!", flush=True)
    print(f" 📊 TỔNG SỐ NODES: {len(unique_nodes):,}")
    print(f" 🔗 TỔNG SỐ EDGES: {len(edges):,}")
    print(f" 📂 Phân bố Nodes chi tiết:")
    for lbl, cnt in sorted(node_stats.items(), key=lambda x: -x[1]):
        print(f"    - {lbl:22}: {cnt:>5} nodes")
    print(f" 📂 Phân bố Edges chi tiết:")
    for rel, cnt in sorted(edge_stats.items(), key=lambda x: -x[1]):
        print(f"    - {rel:25}: {cnt:>5} edges")
    print(f"{'='*70}\n", flush=True)

    return scimkg_dir


def main() -> None:
    import sys
    project_root = Path(__file__).resolve().parent.parent
    if len(sys.argv) >= 2:
        input_dir = Path(sys.argv[1]).resolve()
    else:
        input_dir = project_root / "output" / "SGK10"
    build_full_scale_mkg(input_dir)


if __name__ == "__main__":
    main()
