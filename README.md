# ChemMKG: Multimodal Knowledge Graph for Vietnamese High School Chemistry

Dự án nghiên cứu xây dựng đồ thị tri thức đa phương thức (Multimodal Knowledge Graph - MMKG) từ tài liệu giáo khoa Hóa học lớp 10 (Bộ sách Kết nối tri thức với cuộc sống), tuân thủ định dạng biểu diễn tri thức khoa học theo các khung kiến trúc SciMKG và RxnExBench.

---

## 1. Tổng quan nghiên cứu

Sách giáo khoa là nguồn học liệu có cấu trúc sư phạm chặt chẽ, tích hợp nhiều phương thức biểu đạt bao gồm văn bản lý thuyết, công thức hóa học, phương trình phản ứng, bảng số liệu và hình ảnh thí nghiệm. Tuy nhiên, việc khai thác tự động nguồn tri thức này gặp nhiều thách thức do tính chất phi cấu trúc của tệp PDF, các lỗi nhận dạng ký tự quang học (OCR) đối với tiếng Việt và công thức hóa học, cũng như sự thiếu hụt liên kết ngữ nghĩa giữa các thực thể.

Dự án ChemMKG giải quyết các vấn đề trên thông qua:
- Trích xuất đa phương thức có hỗ trợ nhận diện vùng thị giác (bounding box) cho văn bản, bảng biểu và hình ảnh.
- Mô hình hóa cấu trúc phân cấp sư phạm bốn tầng (Chương -> Bài học -> Mục kiến thức -> Khối sư phạm).
- Chuẩn hóa thực thể hóa học theo chuẩn quốc tế: tách bạch phản ứng hóa học (`ChemicalReaction`), đơn chất/hợp chất (`ChemicalSubstance`), và nguyên tố hóa học (`ChemicalElement`).
- Chuẩn hóa điều kiện phản ứng, nhiệt tạo thành và biến thiên enthalpy chuẩn ($\Delta_r H_{298}^\circ$).
- Nạp và quản trị trên cơ sở dữ liệu đồ thị Neo4j, phục vụ các bài toán truy vấn ngữ nghĩa, hệ thống hỏi đáp (QA) và tăng cường sinh văn bản (RAG).

---

## 2. Thống kê quy mô đồ thị tri thức

Phiên bản hoàn chỉnh của đồ thị đạt tỷ lệ liên thông 100% (không tồn tại nút cô lập). Các chỉ số định lượng bao gồm:

- Tổng số nút (Nodes): 2.211
- Tổng số cạnh quan hệ (Edges): 4.346
- Số lượng nút cô lập: 0

### Phân bố thực thể theo nhãn

| Nhãn thực thể (Label) | Số lượng | Diễn giải chức năng |
|---|---|---|
| `TheoryBlock` | 1.134 | Đoạn văn bản lý thuyết nền tảng (đã khử toàn bộ lỗi chính tả và OCR) |
| `PedagogicalUnit` | 254 | Đơn vị bài giảng sư phạm (mở đầu, khám phá, hoạt động, vận dụng) |
| `Section` | 209 | Mục kiến thức phân cấp trong từng bài học |
| `Figure` | 109 | Thực thể hình ảnh khoa học (100% có tệp ảnh và chỉ mục tương ứng) |
| `Exercise` | 98 | Câu hỏi thảo luận, bài tập tự luận và trắc nghiệm |
| `ChemicalSubstance` | 91 | Đơn chất và hợp chất hóa học chuẩn hóa |
| `ChemicalReaction` | 85 | Phản ứng hóa học hoàn chỉnh kèm hệ số tỷ lượng và enthalpy |
| `Formula` | 66 | Biểu thức toán - lý - hóa và bán phản ứng độc lập |
| `ChemicalElement` | 46 | Nguyên tố hóa học với số hiệu nguyên tử, nguyên tử khối, độ âm điện và cấu hình electron |
| `Table` | 36 | Bảng số liệu khoa học |
| `Concept` | 28 | Khái niệm hóa học cốt lõi và các quy tắc cấu hình electron |
| `Lesson` | 24 | Bài học theo khung chương trình giáo dục phổ thông 2018 |
| `KnowledgePoint` | 24 | Điểm kiến thức trung tâm tương ứng với từng bài học |
| `Chapter` | 7 | Chương chuyên đề nội dung |

---

## 3. Cấu trúc thư mục

```text
Erdanmingxian/
├── .gitignore                      # Cấu hình loại trừ tệp nhị phân, cache và PDF nguồn
├── LICENSE                         # Giấy phép kép: MIT cho mã nguồn, CC BY-NC-SA 4.0 cho dữ liệu
├── README.md                       # Tài liệu tổng quan dự án
├── BAO_CAO_DU_LIEU.md              # Báo cáo kỹ thuật chi tiết về phương pháp và dữ liệu
├── requirements.txt                # Danh mục thư viện phụ thuộc Python
├── docker-compose.yml              # Cấu hình dịch vụ Neo4j container
│
├── demo/                           # Mã nguồn xây dựng và vận hành đồ thị
│   ├── build_chemistry_mkg.py      # Quy trình hợp nhất dữ liệu và sinh đồ thị đa phương thức
│   ├── build_hierarchical_json.py  # Chuẩn hóa phân cấp sư phạm từ dữ liệu bóc tách
│   ├── build_graph_explorer.py     # Sinh giao diện web tương tác tĩnh (Vis.js)
│   ├── import_to_neo4j.py          # Nạp dữ liệu đồ thị vào cơ sở dữ liệu Neo4j
│   ├── queries.cypher              # Bộ mẫu truy vấn Cypher phân tích dữ liệu
│   ├── generate_crop_preview.py    # Tiện ích đối chiếu vùng cắt trên PDF gốc
│   └── demo.py                     # Script thực thi toàn bộ pipeline
│
└── output/SGK10/                   # Dữ liệu kết quả xử lý
    ├── hierarchical_content.json   # Cấu trúc cây bài học và phân cấp sư phạm
    ├── structured_content.json     # Dữ liệu nội dung chi tiết kèm tọa độ không gian
    ├── middle_json.json            # Dữ liệu trung gian từ công đoạn OCR
    ├── markdown.md                 # Nội dung toàn văn định dạng Markdown
    ├── images/                     # 407 tệp ảnh minh họa được trích xuất
    └── scimkg/                     # Các tệp xuất chuẩn đồ thị tri thức
        ├── enriched_mkg.json       # Toàn bộ cấu trúc đồ thị (dùng nạp Neo4j)
        ├── chemistry_reactions.json# Cơ sở dữ liệu phản ứng hóa học chi tiết
        ├── chemistry_scimkg.ttl    # Ontology chuẩn W3C RDF Turtle
        ├── chemistry_Triples.json  # Tập bộ ba tri thức (Triples)
        ├── chemistry_Concept.json  # Tập khái niệm hóa học
        ├── chemistry_Image.json    # Chỉ mục ảnh đa phương thức
        └── graph_explorer.html     # Giao diện trực quan hóa độc lập
```

---

## 4. Hướng dẫn cài đặt và sử dụng

### 4.1. Cài đặt môi trường

Yêu cầu môi trường Python phiên bản 3.10 trở lên:

```bash
python -m venv .venv
source .venv/bin/activate  # Trên Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 4.2. Khởi chạy cơ sở dữ liệu Neo4j

Khởi động container Neo4j:

```bash
docker compose up -d
```

Các cổng kết nối mặc định:
- Neo4j Browser: `http://localhost:7474`
- Cổng giao thức Bolt: `bolt://localhost:7687`
- Tài khoản quản trị mặc định: `neo4j` / `password123`

### 4.3. Nạp dữ liệu vào cơ sở dữ liệu

Thực hiện nạp toàn bộ thực thể và quan hệ thông qua giao thức Bolt:

```bash
python demo/import_to_neo4j.py --uri neo4j://localhost:7687 --user neo4j --password password123
```

### 4.4. Tái tạo đồ thị tri thức từ nguồn

Khi có sự điều chỉnh trong các tệp nội dung phân cấp:

```bash
python demo/build_chemistry_mkg.py output/SGK10
python demo/build_graph_explorer.py
```

### 4.5. Khảo sát trực quan độc lập

Giao diện HTML tự chứa tại `output/SGK10/scimkg/graph_explorer.html` cho phép tương tác với toàn bộ mạng lưới tri thức mà không cần cài đặt thêm dịch vụ cơ sở dữ liệu. Giao diện hỗ trợ lọc lân cận một bậc (1-hop neighborhood), tìm kiếm thực thể và xem ảnh minh họa SGK liên kết tương ứng.

---

## 5. Ví dụ truy vấn Cypher

### Tra cứu cấu hình electron và độ âm điện của nguyên tố

```cypher
MATCH (e:ChemicalElement)
RETURN e.atomic_number AS atomic_number, 
       e.symbol AS symbol, 
       e.name_vi AS name, 
       e.electron_config AS electron_config, 
       e.electronegativity AS electronegativity
ORDER BY atomic_number ASC;
```

### Phân tích phản ứng hóa học kèm nhiệt động học và chất tham gia

```cypher
MATCH (r:ChemicalReaction)-[rel:HAS_REACTANT|HAS_PRODUCT]->(sub:ChemicalSubstance)
RETURN r.id AS reaction_id, 
       r.clean_equation AS equation, 
       r.enthalpy_kJ AS enthalpy, 
       type(rel) AS role, 
       sub.formula AS substance
ORDER BY reaction_id ASC
LIMIT 20;
```

---

## 6. Bản quyền và tuyên bố sử dụng

- **Mã nguồn**: Phát hành theo điều khoản của Giấy phép mã nguồn mở MIT (xem tệp `LICENSE`).
- **Dữ liệu tri thức**: Phát hành theo điều khoản Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International (CC BY-NC-SA 4.0).
- **Tuyên bố trách nhiệm**: Toàn bộ dữ liệu được trích xuất từ sách giáo khoa thuộc chương trình giáo dục phổ thông Việt Nam, chỉ sử dụng cho mục đích nghiên cứu học thuật, giáo dục phi thương mại. Bản quyền ngữ liệu gốc thuộc về nhà xuất bản tương ứng.
