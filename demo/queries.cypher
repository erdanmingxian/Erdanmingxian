// ==============================================================================
// TẬP HỢP CÁC CÂU TRUY VẤN CYPHER CHUẨN TRÊN NEO4J - CHEMMKG SGK HOÁ 10
// Không cần dùng giao diện visual tự tạo, truy xuất trực tiếp trên Neo4j Browser:
// http://localhost:7474 (User: neo4j, Password: password123)
// ==============================================================================

// ------------------------------------------------------------------------------
// 1. TỔNG QUAN HỆ THỐNG VÀ THỐNG KÊ ĐỒ THỊ
// ------------------------------------------------------------------------------

// 1.1. Thống kê số lượng node theo từng loại nhãn (Label)
MATCH (n)
RETURN labels(n)[0] AS Label, count(n) AS SoLuong
ORDER BY SoLuong DESC;

// 1.2. Thống kê số lượng quan hệ theo từng loại quan hệ (Relationship Type)
MATCH ()-[r]->()
RETURN type(r) AS QuanHe, count(r) AS SoLuong
ORDER BY SoLuong DESC;

// ------------------------------------------------------------------------------
// 2. TRUY VẤN NGUYÊN TỐ HÓA HỌC & CẤU HÌNH ELECTRON (CHƯƠNG 1 & CHƯƠNG 2)
// ------------------------------------------------------------------------------

// 2.1. Liệt kê toàn bộ 46 nguyên tố cùng Cấu hình electron và Độ âm điện Pauling
MATCH (e:ChemicalElement)
RETURN e.atomic_number AS Z, e.symbol AS KíHiệu, e.name_vi AS TênNguyênTố, 
       e.electron_config AS CấuHìnhElectron, e.electronegativity AS ĐộÂmĐiện, 
       e.period AS ChuKì, e.group AS Nhóm
ORDER BY e.atomic_number ASC;

// 2.2. Tìm các nguyên tố thuộc Nhóm Halogen (Nhóm VIIA) và bài học nghiên cứu chúng
MATCH (kp:KnowledgePoint)-[:STUDIES_ELEMENT]->(e:ChemicalElement)
RETURN kp.name AS BaiHoc, e.symbol AS NguyenTo, e.name_vi AS Ten, 
       e.electron_config AS CauHinhE, e.electronegativity AS DoAmDien;

// 2.3. Xem mối quan hệ giữa Đơn chất và Nguyên tố hóa học (IS_ELEMENTAL_FORM_OF / IS_ALLOTROPE_OF)
MATCH (s:ChemicalSubstance)-[r:IS_ELEMENTAL_FORM_OF|IS_ALLOTROPE_OF]->(e:ChemicalElement)
RETURN s.formula AS DonChat, type(r) AS QuanHe, e.symbol AS NguyenTo, e.name_vi AS TenNguyenTo;

// ------------------------------------------------------------------------------
// 3. TRUY VẤN LIÊN KẾT HÓA HỌC: LIÊN KẾT ION & CỘNG HÓA TRỊ (CHƯƠNG 3)
// ------------------------------------------------------------------------------

// 3.1. Các cặp nguyên tố tạo liên kết ION (Hiệu độ âm điện Delta Chi >= 1.7 - Bài 11 SGK 10)
MATCH (e1:ChemicalElement)-[r:FORMS_IONIC_BOND_WITH]->(e2:ChemicalElement)
RETURN e1.symbol AS NguyenTo_1, e1.electronegativity AS Chi_1,
       e2.symbol AS NguyenTo_2, e2.electronegativity AS Chi_2,
       r.delta_chi AS HieuDoAmDien
ORDER BY r.delta_chi DESC;

// 3.2. Các cặp nguyên tố tạo liên kết CỘNG HÓA TRỊ (Delta Chi < 1.7 - Bài 12 SGK 10)
MATCH (e1:ChemicalElement)-[r:FORMS_COVALENT_BOND_WITH]->(e2:ChemicalElement)
RETURN e1.symbol AS NguyenTo_1, e2.symbol AS NguyenTo_2, 
       r.delta_chi AS HieuDoAmDien, r.bond_nature AS BanChatLienKet
ORDER BY r.delta_chi ASC;

// 3.3. Xem cấu tạo chất: Một hợp chất gồm những nguyên tố nào cấu thành
MATCH (sub:ChemicalSubstance)-[:COMPOSED_OF]->(e:ChemicalElement)
WHERE sub.formula IN ['Fe2O3', 'H2SO4', 'KClO3', 'NaOH', 'Al2O3']
RETURN sub.formula AS HopChat, collect(e.symbol) AS CacNguyenToCauThanh;

// ------------------------------------------------------------------------------
// 4. TRUY VẤN CẤU TRÚC SƯ PHẠM: HỘP "EM CÓ BIẾT", "MỞ ĐẦU", "EM ĐÃ HỌC"
// ------------------------------------------------------------------------------

// 4.1. Lấy toàn bộ nội dung trong mục "EM CÓ BIẾT" của Bài 1 (LESSON_01)
MATCH (l:Lesson {id: "LESSON_01"})-[:HAS_SECTION]->(s:Section {section_type: "EM_CO_BIET"})
MATCH (s)-[:HAS_UNIT]->(u:PedagogicalUnit)-[:CONTAINS_BLOCK]->(tb:TheoryBlock)
RETURN s.title AS Muc, s.page AS Trang, tb.id AS MaDoanVan, tb.content AS NoiDung;

// 4.2. Tìm tất cả các mục "EM CÓ THỂ" và "EM ĐÃ HỌC" trong toàn bộ sách để ôn tập
MATCH (l:Lesson)-[:HAS_SECTION]->(s:Section)
WHERE s.section_type IN ['EM_DA_HOC', 'EM_CO_THE']
MATCH (s)-[:HAS_UNIT]->(u:PedagogicalUnit)-[:CONTAINS_BLOCK]->(tb:TheoryBlock)
RETURN l.title AS BaiHoc, s.section_type AS LoaiMuc, tb.content AS NoiDung
LIMIT 20;

// ------------------------------------------------------------------------------
// 5. TRUY VẤN PHẢN ỨNG HÓA HỌC & NHIỆT HÓA HỌC (RxnExBench - CHƯƠNG 4 & 5)
// ------------------------------------------------------------------------------

// 5.1. Xem các phản ứng toả nhiệt và thu nhiệt kèm biến thiên Enthalpy (Delta r H)
MATCH (r:ChemicalReaction)
WHERE r.enthalpy_kJ IS NOT NULL
RETURN r.clean_equation AS PhuongTrinh, r.enthalpy_kJ AS Enthalpy_kJ, 
       r.heat_nature AS TinhChatNhiet, r.page AS TrangSGK
ORDER BY r.enthalpy_kJ ASC;

// 5.2. Xem phản ứng kèm chất tham gia (Reactant) và sản phẩm (Product) có hệ số
MATCH (r:ChemicalReaction)-[rel:HAS_REACTANT|HAS_PRODUCT]->(sub:ChemicalSubstance)
RETURN r.clean_equation AS PhuongTrinh, type(rel) AS VaiTro, 
       rel.coefficient AS HeSo, sub.formula AS Chat
LIMIT 30;

// ------------------------------------------------------------------------------
// 6. TRUY VẤN ĐA PHƯƠNG THỨC: HÌNH ẢNH & BẢNG SỐ LIỆU
// ------------------------------------------------------------------------------

// 6.1. Tìm đường dẫn file ảnh minh họa cho các bài học
MATCH (l:Lesson)-[*1..3]->(fig:Figure)
WHERE fig.img_path IS NOT NULL
RETURN l.title AS BaiHoc, fig.id AS MaHinh, fig.page AS Trang, fig.img_path AS DuongDanFile
LIMIT 15;

// 6.2. Tìm bảng khối lượng, điện tích hạt cấu tạo nguyên tử (Bảng 1.1)
MATCH (l:Lesson {id: "LESSON_02"})-[*1..3]->(tbl:Table)
RETURN l.title AS BaiHoc, tbl.id AS MaBang, tbl.page AS Trang;

// ------------------------------------------------------------------------------
// 7. TRUY VẤN BÀI TẬP VÀ CÂU HỎI LUYỆN TẬP
// ------------------------------------------------------------------------------

// 7.1. Tìm các bài tập câu hỏi luyện tập theo bài học
MATCH (l:Lesson)-[*1..3]->(ex:Exercise)
RETURN l.title AS BaiHoc, ex.id AS MaBaiTap, ex.exercise_title AS TieuDe, ex.content AS NoiDung
LIMIT 20;
