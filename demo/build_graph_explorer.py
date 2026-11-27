"""
Tạo giao diện tương tác HTML trực quan hoá Đồ thị Tri thức Đa phương thức (ChemMKG Explorer)
Sử dụng thư viện Vis.js offline/CDN, hỗ trợ hiển thị xem trước ảnh cho Figure & Table nodes.
"""
import json
import sys
from pathlib import Path

def generate_explorer_html(scimkg_dir: Path | None = None) -> Path:
    if scimkg_dir is None:
        project_root = Path(__file__).resolve().parent.parent
        scimkg_dir = project_root / "output" / "SGK10" / "scimkg"

    enriched_file = scimkg_dir / "enriched_mkg.json"
    if not enriched_file.is_file():
        raise FileNotFoundError(f"Không tìm thấy file {enriched_file}")

    data = json.loads(enriched_file.read_text(encoding="utf-8"))
    nodes = data.get("nodes", [])
    edges = data.get("edges", [])

    # Bảng màu chuẩn phân loại nhãn (Label)
    COLOR_MAP = {
        "Chapter": "#a855f7",           # Tím đậm
        "Lesson": "#3b82f6",            # Xanh dương
        "KnowledgePoint": "#0284c7",    # Xanh biển đậm
        "Section": "#06b6d4",           # Cyan
        "PedagogicalUnit": "#eab308",   # Vàng hổ phách
        "Concept": "#f97316",           # Cam
        "ChemicalElement": "#14b8a6",   # Xanh lục ngọc
        "ChemicalReaction": "#ef4444",  # Đỏ tươi
        "ChemicalSubstance": "#22c55e", # Xanh lá cây
        "Exercise": "#ec4899",          # Hồng cánh sen
        "Formula": "#eab308",           # Vàng
        "Figure": "#8b5cf6",            # Tím nhạt
        "Table": "#6366f1",             # Xanh chàm
        "TheoryBlock": "#64748b"        # Xám xanh
    }

    vis_nodes = []
    for n in nodes:
        lbl = n.get("label", "Unknown")
        color = COLOR_MAP.get(lbl, "#94a3b8")
        
        title_text = f"<div style='font-family:sans-serif;line-height:1.4;'><b>[{lbl}] {n.get('id')}</b>"
        if n.get("clean_equation"):
            title_text += f"<br><b>Phương trình:</b> <code style='color:#ef4444;'>{n.get('clean_equation')}</code>"
        elif n.get("latex"):
            title_text += f"<br><b>Công thức:</b> <code>{n.get('latex')[:90]}</code>"
        if n.get("title") or n.get("name"):
            title_text += f"<br><b>Tên:</b> {n.get('title') or n.get('name')}"
        if n.get("formula"):
            title_text += f"<br><b>Chất/Ký hiệu:</b> <b style='color:#22c55e;'>{n.get('formula')}</b>"
        if n.get("symbol"):
            title_text += f"<br><b>Nguyên tố:</b> {n.get('name_vi') or n.get('name')} (Z={n.get('atomic_number')}, A={n.get('mass')})"
            if n.get("electron_config"):
                title_text += f"<br><b>Cấu hình e:</b> <code style='color:#38bdf8;'>{n.get('electron_config')}</code>"
            if n.get("electronegativity"):
                title_text += f"<br><b>Độ âm điện χ:</b> {n.get('electronegativity')}"
        if n.get("exercise_title"):
            title_text += f"<br><b>Bài tập:</b> {n.get('exercise_title')}"
        if n.get("page"):
            title_text += f"<br><small style='color:#94a3b8;'>Trang SGK: {n.get('page')}</small>"
        title_text += "</div>"
            
        label_display = n.get("formula") or n.get("symbol") or n.get("title") or n.get("exercise_title") or n.get("name") or n.get("id")
        if len(str(label_display)) > 18:
            label_display = str(label_display)[:16] + ".."

        vis_nodes.append({
            "id": n.get("id"),
            "label": str(label_display),
            "title": title_text,
            "group": lbl,
            "color": color,
            "shape": "box" if lbl in ("Chapter", "Lesson", "ChemicalReaction") else "dot",
            "size": 22 if lbl in ("Chapter", "Lesson") else (14 if lbl in ("ChemicalReaction", "ChemicalSubstance", "ChemicalElement") else 8),
            "details": n
        })

    vis_edges = []
    for e in edges:
        vis_edges.append({
            "from": e.get("source"),
            "to": e.get("target"),
            "title": e.get("relation", ""),
            "arrows": "to",
            "color": {"color": "#475569", "highlight": "#38bdf8", "opacity": 0.55}
        })

    html_content = f"""<!DOCTYPE html>
<html lang="vi">
<head>
  <meta charset="UTF-8">
  <title>Bản Đồ Đồ Thị Tri Thức Đa Phương Thức - ChemMKG Explorer</title>
  <script type="text/javascript" src="https://unpkg.com/vis-network/standalone/umd/vis-network.min.js"></script>
  <style>
    body {{
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
      margin: 0;
      padding: 0;
      background: #0f172a;
      color: #e2e8f0;
      overflow: hidden;
    }}
    #header {{
      height: 64px;
      background: #1e293b;
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 0 24px;
      border-bottom: 1px solid #334155;
      box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1);
    }}
    #header h1 {{
      font-size: 19px;
      margin: 0;
      color: #38bdf8;
      display: flex;
      align-items: center;
      gap: 12px;
      font-weight: 600;
    }}
    #stats-badge {{
      font-size: 13px;
      background: #0f172a;
      padding: 4px 12px;
      border-radius: 9999px;
      color: #94a3b8;
      border: 1px solid #334155;
    }}
    #controls {{
      display: flex;
      gap: 12px;
      align-items: center;
    }}
    input, select, button {{
      background: #0f172a;
      border: 1px solid #334155;
      color: #f1f5f9;
      padding: 8px 14px;
      border-radius: 6px;
      font-size: 13px;
      outline: none;
    }}
    input:focus, select:focus {{
      border-color: #38bdf8;
    }}
    button {{
      cursor: pointer;
      background: #0284c7;
      color: white;
      border: none;
      font-weight: 500;
      transition: background 0.2s;
    }}
    button:hover {{
      background: #0369a1;
    }}
    #container {{
      display: flex;
      height: calc(100vh - 65px);
    }}
    #network {{
      flex: 1;
      height: 100%;
      background: #090d16;
    }}
    #sidebar {{
      width: 380px;
      background: #1e293b;
      border-left: 1px solid #334155;
      padding: 20px;
      box-sizing: border-box;
      overflow-y: auto;
      display: flex;
      flex-direction: column;
      gap: 16px;
    }}
    .panel-title {{
      font-size: 14px;
      font-weight: 600;
      color: #94a3b8;
      text-transform: uppercase;
      letter-spacing: 0.05em;
      margin-bottom: 8px;
    }}
    .legend-grid {{
      display: grid;
      grid-template-columns: repeat(2, 1fr);
      gap: 8px;
      font-size: 12px;
      background: #0f172a;
      padding: 12px;
      border-radius: 8px;
      border: 1px solid #334155;
    }}
    .legend-item {{
      display: flex;
      align-items: center;
      gap: 8px;
    }}
    .legend-color {{
      width: 12px;
      height: 12px;
      border-radius: 3px;
      flex-shrink: 0;
    }}
    #node-details {{
      background: #0f172a;
      padding: 16px;
      border-radius: 8px;
      border: 1px solid #334155;
      font-size: 13px;
      flex: 1;
    }}
    #node-details pre {{
      white-space: pre-wrap;
      word-break: break-all;
      background: #1e293b;
      padding: 10px;
      border-radius: 4px;
      color: #38bdf8;
      font-family: Consolas, monospace;
      font-size: 12px;
    }}
    .code-box {{
      background: #0f172a;
      padding: 8px 12px;
      border-radius: 6px;
      border: 1px solid #334155;
      font-family: monospace;
      font-size: 12px;
      color: #ef4444;
      margin-top: 6px;
    }}
    #node-details img {{
      transition: transform 0.2s;
    }}
    #node-details img:hover {{
      transform: scale(1.02);
      box-shadow: 0 4px 20px rgba(139, 92, 246, 0.4);
    }}
  </style>
</head>
<body>
  <div id="header">
    <h1>
      <span>⚛️ ChemMKG Visual Explorer</span>
      <span id="stats-badge">{len(nodes):,} Nodes &nbsp;|&nbsp; {len(edges):,} Edges</span>
    </h1>
    <div id="controls">
      <input type="text" id="search-input" placeholder="Tìm kiếm thực thể, chất, phản ứng..." onkeypress="if(event.key==='Enter') searchNodes(this.value)">
      <button onclick="searchNodes(document.getElementById('search-input').value)">Tìm kiếm</button>
      <select id="filter-group" onchange="filterByGroup(this.value)">
        <option value="ALL">-- Tất cả Nhãn ({len(nodes)}) --</option>
        {''.join([f'<option value="{k}">{k}</option>' for k in sorted(COLOR_MAP.keys())])}
      </select>
      <button onclick="network.fit({{animation: true}})">Thu phóng vừa màn hình</button>
      <button onclick="resetView()" style="background:#475569;">🔄 Hiện lại toàn bộ</button>
    </div>
  </div>

  <div id="container">
    <div id="network"></div>
    <div id="sidebar">
      <div>
        <div class="panel-title">Chú giải Thực thể (Labels)</div>
        <div class="legend-grid">
          {''.join([f'<div class="legend-item"><div class="legend-color" style="background:{c};"></div><span>{k}</span></div>' for k, c in COLOR_MAP.items()])}
        </div>
      </div>
      <div>
        <div class="panel-title">Chi tiết Node được chọn</div>
        <div id="node-details">
          <p style="color:#64748b; margin:0;">Nhấp vào một node bất kỳ trên đồ thị để xem toàn bộ thông tin chi tiết (phương trình, cấu hình electron, hình ảnh, bài học).</p>
        </div>
      </div>
    </div>
  </div>

  <script type="text/javascript">
    const allNodes = {json.dumps(vis_nodes, ensure_ascii=False)};
    const allEdges = {json.dumps(vis_edges, ensure_ascii=False)};

    const nodesDataset = new vis.DataSet(allNodes);
    const edgesDataset = new vis.DataSet(allEdges);

    const container = document.getElementById('network');
    const data = {{ nodes: nodesDataset, edges: edgesDataset }};

    const options = {{
      nodes: {{
        borderWidth: 1.5,
        borderWidthSelected: 3,
        font: {{ color: '#f8fafc', size: 11, face: 'sans-serif' }}
      }},
      edges: {{
        width: 1,
        smooth: {{ type: 'continuous' }}
      }},
      physics: {{
        stabilization: {{ iterations: 70 }},
        barnesHut: {{
          gravitationalConstant: -3500,
          centralGravity: 0.25,
          springLength: 85,
          springConstant: 0.045,
          damping: 0.12
        }}
      }},
      interaction: {{
        hover: true,
        tooltipDelay: 100,
        hideEdgesOnDrag: true
      }}
    }};

    const network = new vis.Network(container, data, options);

    network.on("click", function (params) {{
      if (params.nodes.length > 0) {{
        const nodeId = params.nodes[0];
        const nodeItem = allNodes.find(n => n.id === nodeId);
        if (nodeItem) {{
          showNodeDetails(nodeItem);
        }}
      }}
    }});

    function showNodeDetails(item) {{
      const d = item.details;
      let html = `<h3 style="margin-top:0; color:#38bdf8;">[${{item.group}}] ${{item.label}}</h3>`;
      html += `<p><b>ID:</b> <code>${{item.id}}</code></p>`;

      html += `
        <div style="display:flex; gap:8px; margin: 10px 0;">
          <button style="flex:1; padding:7px 10px; font-size:12px; background:#0284c7;" onclick="focusNeighbors('${{item.id}}')">🔍 Lọc lân cận 1-hop</button>
          <button style="flex:1; padding:7px 10px; font-size:12px; background:#475569;" onclick="resetView()">🌐 Hiện tất cả</button>
        </div>
      `;

      if (d.clean_equation) {{
        html += `<p><b>Phương trình chuẩn (RxnExBench):</b></p>`;
        html += `<div class="code-box">${{d.clean_equation}}</div>`;
      }}
      if (d.formula) {{
        html += `<p><b>Công thức hóa học:</b> <span style="color:#22c55e; font-weight:bold; font-size:15px;">${{d.formula}}</span></p>`;
      }}
      if (d.symbol) {{
        html += `<p><b>Nguyên tố:</b> ${{d.name_vi || d.name}} (Ký hiệu: <b>${{d.symbol}}</b>)</p>`;
        html += `<p><b>Số hiệu nguyên tử Z:</b> ${{d.atomic_number || d.Z}} | <b>Khối lượng:</b> ${{d.mass}}</p>`;
        html += `<p><b>Chu kỳ:</b> ${{d.period}} | <b>Nhóm:</b> ${{d.group}}</p>`;
        if (d.electron_config) {{
          html += `<p><b>Cấu hình electron:</b> <code style="color:#38bdf8; font-weight:bold; font-size:13px;">${{d.electron_config}}</code></p>`;
        }}
        if (d.electronegativity) {{
          html += `<p><b>Độ âm điện Pauling χ:</b> <span style="color:#f59e0b; font-weight:bold;">${{d.electronegativity}}</span></p>`;
        }}
      }}
      if (d.temperature || d.catalyst) {{
        html += `<p><b>Điều kiện phản ứng:</b> ${{d.temperature || ''}} ${{d.catalyst || ''}}</p>`;
      }}
      if (d.enthalpy_kJ !== undefined && d.enthalpy_kJ !== null) {{
        html += `<p><b>Nhiệt phản ứng ΔrH°:</b> ${{d.enthalpy_kJ}} kJ (${{d.heat_nature || ''}})</p>`;
      }}
      if (d.explanation) {{
        html += `<p><b>Định nghĩa khái niệm:</b> ${{d.explanation}}</p>`;
      }}
      if (d.content) {{
        html += `<p><b>Nội dung trích đoạn:</b></p><pre>${{d.content}}</pre>`;
      }}
      if (d.page) {{
        html += `<p style="color:#94a3b8;"><small>Trang SGK: ${{d.page}}</small></p>`;
      }}

      // Hiển thị ảnh cho Figure node
      if (item.group === 'Figure' && d.img_path) {{
        const filename = d.img_path.replace(/\\\\/g, '/').split('/').pop();
        const relSrc = '../images/' + filename;
        const fileSrc = 'file:///' + d.img_path.replace(/\\\\/g, '/');
        html += `
          <div style="margin-top:12px; border-top:1px solid #334155; padding-top:12px;">
            <p style="color:#8b5cf6; font-weight:bold; margin-bottom:8px;">
              🖼️ Hình ảnh SGK (Trang ${{d.page}})
            </p>
            <div style="text-align:center; background:#1e293b; border-radius:8px; padding:8px; border:1px solid #334155;">
              <img src="${{relSrc}}"
                   alt="Figure page ${{d.page}}"
                   style="max-width:100%; max-height:280px; border-radius:4px; cursor:pointer;"
                   onerror="this.src='${{fileSrc}}'; this.onerror=function(){{this.style.display='none'; document.getElementById('img-err-${{d.id||'err'}}').style.display='block';}}"
                   onclick="window.open('${{relSrc}}')"/>
              <div id="img-err-${{d.id||'err'}}" style="display:none; color:#f87171; padding:8px; font-size:12px;">
                ⚠️ Không tải được ảnh. Đường dẫn:<br/>
                <code style="font-size:11px; word-break:break-all;">${{d.img_path}}</code>
              </div>
            </div>
            <p style="font-size:11px; color:#64748b; margin-top:6px; word-break:break-all;">
              📂 <code>${{filename}}</code>
            </p>
          </div>`;
      }}

      document.getElementById('node-details').innerHTML = html;
    }}

    function searchNodes(query) {{
      if (!query || query.trim() === "") return;
      const q = query.toLowerCase().trim();
      const match = allNodes.find(n => 
        (n.label && n.label.toLowerCase().includes(q)) || 
        (n.id && n.id.toLowerCase().includes(q)) ||
        (n.details.clean_equation && n.details.clean_equation.toLowerCase().includes(q)) ||
        (n.details.formula && n.details.formula.toLowerCase().includes(q)) ||
        (n.details.name && n.details.name.toLowerCase().includes(q)) ||
        (n.details.name_vi && n.details.name_vi.toLowerCase().includes(q))
      );

      if (match) {{
        network.focus(match.id, {{
          scale: 1.4,
          animation: {{ duration: 800, easingFunction: 'easeInOutQuad' }}
        }});
        network.selectNodes([match.id]);
        showNodeDetails(match);
      }}
    }}

    function focusNeighbors(nodeId) {{
      const connectedEdges = allEdges.filter(e => e.from === nodeId || e.to === nodeId);
      const connectedNodeIds = new Set([nodeId]);
      connectedEdges.forEach(e => {{
        connectedNodeIds.add(e.from);
        connectedNodeIds.add(e.to);
      }});
      const filteredNodes = allNodes.filter(n => connectedNodeIds.has(n.id));
      
      nodesDataset.clear();
      nodesDataset.add(filteredNodes);
      edgesDataset.clear();
      edgesDataset.add(connectedEdges);
      
      network.fit({{ animation: true }});
    }}

    function resetView() {{
      const sel = document.getElementById('filter-group');
      if (sel) sel.value = 'ALL';
      nodesDataset.clear();
      nodesDataset.add(allNodes);
      edgesDataset.clear();
      edgesDataset.add(allEdges);
      network.fit({{ animation: true }});
    }}

    function filterByGroup(group) {{
      if (group === "ALL") {{
        nodesDataset.clear();
        nodesDataset.add(allNodes);
        edgesDataset.clear();
        edgesDataset.add(allEdges);
      }} else {{
        const filteredNodes = allNodes.filter(n => n.group === group);
        const filteredIds = new Set(filteredNodes.map(n => n.id));
        const filteredEdges = allEdges.filter(e => filteredIds.has(e.from) && filteredIds.has(e.to));
        
        nodesDataset.clear();
        nodesDataset.add(filteredNodes);
        edgesDataset.clear();
        edgesDataset.add(filteredEdges);
      }}
      network.fit({{ animation: true }});
    }}
  </script>
</body>
</html>
"""
    output_html = scimkg_dir / "graph_explorer.html"
    output_html.write_text(html_content, encoding="utf-8")
    print(f"✅ Đã tạo Web Explorer thành công tại: {output_html}")
    print(f"   Tổng số Nodes: {len(nodes):,}")
    print(f"   Tổng số Edges: {len(edges):,}")
    return output_html

if __name__ == "__main__":
    target_dir = Path(sys.argv[1]).resolve() if len(sys.argv) >= 2 else None
    generate_explorer_html(target_dir)
