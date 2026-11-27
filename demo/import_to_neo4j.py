# Copyright (c) Opendatalab & ChemMKG. All rights reserved.
"""Script nạp toàn bộ Đồ thị Tri thức Đa phương thức (ChemMKG) lên cơ sở dữ liệu Neo4j.
Kết hợp cấu trúc phân cấp SciMKG (AAAI-2026) và thực thể phản ứng có cấu trúc RxnExBench (EMNLP 2026).

Sử dụng:
    python demo/import_to_neo4j.py --uri neo4j://localhost:7687 --user neo4j --password password123
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any

try:
    from neo4j import GraphDatabase
except ImportError:
    print("Chưa cài đặt thư viện neo4j. Vui lòng cài: pip install neo4j", file=sys.stderr)
    sys.exit(1)


def import_chemmkg_to_neo4j(
    uri: str = "neo4j://localhost:7687",
    user: str = "neo4j",
    password: str = "password123",
    scimkg_dir: Path | None = None,
) -> None:
    if scimkg_dir is None:
        scimkg_dir = Path(__file__).resolve().parent.parent / "output" / "SGK10" / "scimkg"

    if not scimkg_dir.is_dir():
        raise FileNotFoundError(f"Không tìm thấy thư mục scimkg tại: {scimkg_dir}")

    enriched_file = scimkg_dir / "enriched_mkg.json"
    if not enriched_file.is_file():
        raise FileNotFoundError(f"Không tìm thấy file {enriched_file}. Vui lòng chạy build_chemistry_mkg.py trước.")

    graph_data = json.loads(enriched_file.read_text(encoding="utf-8"))
    nodes = graph_data.get("nodes", [])
    edges = graph_data.get("edges", [])

    print(f"\n{'='*70}", flush=True)
    print(" BẮT ĐẦU NẠP MULTIMODAL KNOWLEDGE GRAPH LÊN NEO4J (SciMKG + RxnExBench)", flush=True)
    print(f" 🌐 URI: {uri}", flush=True)
    print(f" 📂 Thư mục: {scimkg_dir}", flush=True)
    print(f" 📊 Dữ liệu: {len(nodes):,} Nodes | {len(edges):,} Edges", flush=True)
    print(f"{'='*70}\n", flush=True)

    # 1. Kết nối Neo4j
    driver = GraphDatabase.driver(uri, auth=(user, password))
    try:
        driver.verify_connectivity()
        print("✅ Kết nối thành công tới Neo4j Graph Database!", flush=True)
    except Exception as e:
        print(f"❌ Không thể kết nối tới Neo4j tại {uri}: {e}", file=sys.stderr)
        print("Vui lòng đảm bảo Docker Desktop đang chạy và container Neo4j đã được khởi động (docker compose up -d)", file=sys.stderr)
        sys.exit(1)

    with driver.session() as session:
        # Xóa dữ liệu cũ
        print("1. Đang dọn dẹp đồ thị cũ...", flush=True)
        session.run("MATCH (n) DETACH DELETE n")

        # Tạo Constraints trên id
        print("2. Đang tạo các ràng buộc duy nhất (Constraints)...", flush=True)
        labels = sorted(list(set(n.get("label", "Node") for n in nodes)))
        for lbl in labels:
            try:
                session.run(f"CREATE CONSTRAINT IF NOT EXISTS FOR (n:{lbl}) REQUIRE n.id IS UNIQUE")
            except Exception as e:
                pass

        # 3. Nạp Nodes theo nhóm Label (Batch UNWIND)
        print(f"3. Đang nạp {len(nodes):,} Nodes...", flush=True)
        nodes_by_label: dict[str, list[dict[str, Any]]] = {}
        for n in nodes:
            lbl = n.get("label", "Node")
            nodes_by_label.setdefault(lbl, []).append(n)

        for lbl, label_nodes in nodes_by_label.items():
            print(f"   -> Đang nạp {len(label_nodes):4d} nodes nhãn [:{lbl}]...", flush=True)
            batch_size = 500
            for i in range(0, len(label_nodes), batch_size):
                batch = label_nodes[i : i + batch_size]
                # Chuẩn hóa thuộc tính cho Cypher
                clean_batch = []
                for b in batch:
                    item_props = {k: v for k, v in b.items() if k not in ("id", "label") and v is not None}
                    clean_batch.append({"id": b["id"], "props": item_props})
                
                query = f"""
                UNWIND $batch AS item
                MERGE (n:{lbl} {{id: item.id}})
                SET n += item.props
                """
                session.run(query, batch=clean_batch)

        # 4. Nạp Edges theo nhóm Quan hệ (Batch UNWIND)
        print(f"\n4. Đang nạp {len(edges):,} Quan hệ (Edges)...", flush=True)
        edges_by_rel: dict[str, list[dict[str, Any]]] = {}
        for e in edges:
            rel = e.get("relation", "RELATED_TO")
            edges_by_rel.setdefault(rel, []).append(e)

        for rel, rel_edges in edges_by_rel.items():
            print(f"   -> Đang nạp {len(rel_edges):4d} quan hệ [:{rel}]...", flush=True)
            batch_size = 500
            for i in range(0, len(rel_edges), batch_size):
                batch = rel_edges[i : i + batch_size]
                clean_batch = []
                for b in batch:
                    props = {k: v for k, v in b.items() if k not in ("source", "target", "relation") and v is not None}
                    clean_batch.append({"src": b["source"], "tgt": b["target"], "props": props})

                query = f"""
                UNWIND $batch AS item
                MATCH (a {{id: item.src}})
                MATCH (b {{id: item.tgt}})
                MERGE (a)-[r:{rel}]->(b)
                SET r += item.props
                """
                session.run(query, batch=clean_batch)

        # Thống kê kết quả
        total_db_nodes = session.run("MATCH (n) RETURN count(n) AS c").single()["c"]
        total_db_edges = session.run("MATCH ()-[r]->() RETURN count(r) AS c").single()["c"]

    driver.close()

    print(f"\n{'='*70}", flush=True)
    print(" 🎉 NẠP THÀNH CÔNG TOÀN BỘ MULTIMODAL KNOWLEDGE GRAPH VÀO NEO4J!", flush=True)
    print(f" 📊 Tổng Nodes trên Neo4j : {total_db_nodes:,}")
    print(f" 🔗 Tổng Edges trên Neo4j : {total_db_edges:,}")
    print(" 🌐 Mở giao diện trực quan Neo4j Browser tại: http://localhost:7474", flush=True)
    print("    - Connect URL: neo4j://localhost:7687", flush=True)
    print(f"    - Authentication: {user} / {password}", flush=True)
    print(" 🔍 Các câu truy vấn mẫu (Cypher queries):", flush=True)
    print("    1. Xem sơ đồ phản ứng & chất tham gia:")
    print("       MATCH (r:ChemicalReaction)-[rel]->(s:ChemicalSubstance) RETURN r, rel, s LIMIT 40")
    print("    2. Xem bài tập gắn với bài học:")
    print("       MATCH (l:Lesson)-[*1..2]->(ex:Exercise) RETURN l, ex LIMIT 30")
    print("    3. Xem các nguyên tố hóa học & cấu hình:")
    print("       MATCH (e:ChemicalElement) RETURN e LIMIT 46")
    print(f"{'='*70}\n", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Nạp dữ liệu ChemMKG lên Neo4j")
    parser.add_argument("--uri", type=str, default="neo4j://localhost:7687", help="Neo4j Bolt URI")
    parser.add_argument("--user", type=str, default="neo4j", help="Tên người dùng Neo4j")
    parser.add_argument("--password", type=str, default="password123", help="Mật khẩu Neo4j")
    parser.add_argument("--path", type=str, default="", help="Thư mục scimkg")
    args = parser.parse_args()

    scimkg_path = Path(args.path).resolve() if args.path else None
    import_chemmkg_to_neo4j(args.uri, args.user, args.password, scimkg_path)


if __name__ == "__main__":
    main()
