import os
import re
from collections import defaultdict, Counter

print("🎮 ИСПРАВЛЕННЫЙ граф с панелью модулей...")

# 1. Собираем ВСЕ уникальные связи
py_files = {}
modules_by_dir = defaultdict(list)
imports_graph = defaultdict(set)  # ← SET для уникальных связей

AI_DIRS = {"ai", "ai_player", "ai_plays", "ai"}
GAME_DIRS = {"game", "arkanoid", "game_core", "game"}

for root, dirs, files in os.walk(".."):
    if any(skip in root for skip in ["tests", "utils", ".docs", "__pycache__", ".git"]):
        continue

    dir_name = os.path.basename(root)
    for f in files:
        if f.endswith(".py") and not f.startswith("_"):
            mod_name = f[:-3]
            modules_by_dir[dir_name].append(mod_name)

            path = os.path.join(root, f)
            try:
                with open(path, "r", encoding="utf-8-sig") as file:
                    content = file.read()

                    patterns = [
                        r"from\s+([\w\.]+)\s+import",
                        r"import\s+([\w\.]+?)(?:,|$)",
                    ]
                    for pattern in patterns:
                        for match in re.finditer(pattern, content, re.IGNORECASE):
                            imp = match.group(1).split(".")[0]
                            if imp in modules_by_dir and imp not in [
                                "pip",
                                "os",
                                "sys",
                                "time",
                            ]:
                                imports_graph[mod_name].add(imp)  # ← UNIQUE

            except:
                continue

# 2. Считаем степени + строим ребра
node_degrees = Counter()
all_nodes = set()
edges = set()  # ← SET для уникальности

for mod, imps in imports_graph.items():
    all_nodes.add(mod)
    node_degrees[mod] += len(imps)

    for imp in imps:
        if imp in modules_by_dir:
            edges.add((mod, imp))  # ← УНИКАЛЬНОЕ ребро
            all_nodes.add(imp)
            node_degrees[imp] += 1

edges_list = list(edges)  # преобразуем обратно в список
print(f"📊 Узлов: {len(all_nodes)}, УНИКАЛЬНЫХ ребер: {len(edges_list)}")

# Нормализация размеров
max_degree = max(node_degrees.values() or [1])
min_size, max_size = 10, 28
nodes_json = []
for node in all_nodes:
    degree = node_degrees[node]
    size = min_size + (max_size - min_size) * (degree / max_degree)
    group = "ai" if any(x in node.lower() for x in ["ai", "player"]) else "game"
    nodes_json.append(
        {"id": node, "group": group, "size": round(size, 1), "degree": degree}
    )

edges_json = [{"source": e[0], "target": e[1], "value": 1} for e in edges_list]

# 3. HTML с панелью управления модулями
html = r"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>AI_plays_Arkanoid - Граф зависимостей</title>
    <script src="https://d3js.org/d3.v7.min.js"></script>
    <style>
        body { margin: 0; font-family: 'Segoe UI', Arial; background: #0a0a0a; color: white; overflow: hidden; }
        #graph { width: 100vw; height: 100vh; }
        .tooltip {
            position: fixed; background: rgba(0,0,0,0.95); color: white;
            padding: 12px 16px; border-radius: 8px; font-size: 13px;
            pointer-events: none; backdrop-filter: blur(15px);
            border: 1px solid rgba(255,255,255,0.1);
            box-shadow: 0 4px 20px rgba(0,0,0,0.5);
            max-width: 220px; z-index: 1000;
        }
        .controls-panel {
            position: fixed; top: 20px; left: 20px; 
            background: rgba(0,0,0,0.95); padding: 20px; 
            border-radius: 12px; backdrop-filter: blur(10px);
            font-size: 14px; z-index: 1000; width: 280px;
            max-height: 80vh;
            overflow-y: auto;
            border: 1px solid rgba(255,255,255,0.15);
            box-shadow: 0 4px 20px rgba(0,0,0,0.5);
        }
        .controls-panel::-webkit-scrollbar {
            width: 6px;
        }
        .controls-panel::-webkit-scrollbar-track {
            background: rgba(255,255,255,0.05);
        }
        .controls-panel::-webkit-scrollbar-thumb {
            background: rgba(255,255,255,0.2);
            border-radius: 3px;
        }
        .legend {
            position: fixed; top: 20px; right: 20px;
            background: rgba(0,0,0,0.95); padding: 15px 20px;
            border-radius: 12px; backdrop-filter: blur(10px); font-size: 13px;
            border: 1px solid rgba(255,255,255,0.15);
            min-width: 160px;
            box-shadow: 0 4px 20px rgba(0,0,0,0.5);
        }
        .slider { 
            width: 100%; 
            margin: 8px 0; 
            -webkit-appearance: none;
            background: transparent;
        }
        .slider::-webkit-slider-runnable-track {
            width: 100%;
            height: 4px;
            background: rgba(255,255,255,0.1);
            border-radius: 2px;
        }
        .slider::-webkit-slider-thumb {
            -webkit-appearance: none;
            width: 16px;
            height: 16px;
            border-radius: 50%;
            background: #4facfe;
            margin-top: -6px;
            cursor: pointer;
        }
        .btn {
            background: #4facfe; color: white; border: none;
            padding: 8px 12px; border-radius: 6px; cursor: pointer;
            margin: 4px 2px; font-size: 12px; font-weight: bold;
            transition: all 0.2s;
        }
        .btn:hover { background: #00d4ff; transform: translateY(-1px); }
        .btn:active { transform: translateY(0); }
        .btn:disabled { background: #444; cursor: not-allowed; }
        .btn.small { padding: 4px 8px; font-size: 11px; background: #2a2a2a; }
        .btn.small:hover { background: #3a3a3a; }
        .force-off .btn[data-force="link"] { background: #666; }

        /* Стили для списка модулей */
        .modules-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 15px;
            padding-bottom: 10px;
            border-bottom: 1px solid rgba(255,255,255,0.15);
        }
        .modules-header h3 {
            margin: 0;
            font-size: 16px;
            color: #4facfe;
        }
        .modules-list {
            max-height: 300px;
            overflow-y: auto;
            margin-bottom: 15px;
            border: 1px solid rgba(255,255,255,0.1);
            border-radius: 6px;
            background: rgba(0,0,0,0.3);
        }
        .module-item {
            display: flex;
            align-items: center;
            padding: 6px 10px;
            border-bottom: 1px solid rgba(255,255,255,0.05);
            font-size: 12px;
        }
        .module-item:last-child {
            border-bottom: none;
        }
        .module-item:hover {
            background: rgba(255,255,255,0.05);
        }
        .module-item input[type="checkbox"] {
            margin-right: 10px;
            cursor: pointer;
            accent-color: #4facfe;
        }
        .module-name {
            flex: 1;
            cursor: pointer;
        }
        .module-badge {
            font-size: 10px;
            padding: 2px 6px;
            border-radius: 4px;
            background: rgba(255,255,255,0.1);
        }
        .module-badge.ai { background: rgba(0,212,255,0.2); color: #00d4ff; }
        .module-badge.game { background: rgba(255,107,157,0.2); color: #ff6b9d; }
        .stats {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 10px;
            margin-bottom: 15px;
            padding: 10px;
            background: rgba(255,255,255,0.05);
            border-radius: 8px;
        }
        .stat-item {
            text-align: center;
        }
        .stat-value {
            font-size: 20px;
            font-weight: bold;
            color: #4facfe;
        }
        .stat-label {
            font-size: 11px;
            opacity: 0.7;
        }
        .action-buttons {
            display: flex;
            gap: 5px;
            margin-top: 10px;
        }
    </style>
</head>
<body>
    <div class="controls-panel">
        <div class="modules-header">
            <h3>📦 Модули проекта</h3>
            <div>
                <button class="btn small" onclick="selectAllModules()">Все</button>
                <button class="btn small" onclick="deselectAllModules()">Нет</button>
            </div>
        </div>

        <div class="stats">
            <div class="stat-item">
                <div class="stat-value" id="node-count">0</div>
                <div class="stat-label">модулей</div>
            </div>
            <div class="stat-item">
                <div class="stat-value" id="edge-count">0</div>
                <div class="stat-label">связей</div>
            </div>
            <div class="stat-item">
                <div class="stat-value" id="visible-count">0</div>
                <div class="stat-label">видимых</div>
            </div>
            <div class="stat-item">
                <div class="stat-value" id="max-degree">0</div>
                <div class="stat-label">макс. связей</div>
            </div>
        </div>

        <div class="modules-list" id="modules-list">
            <!-- Список модулей будет заполнен динамически -->
        </div>

        <div style="margin-top: 15px;">
            <div><strong>⚡ Сила связей:</strong></div>
            <input type="range" class="slider" id="link-strength" min="0" max="2" step="0.1" value="1.0">
            <div style="display: flex; justify-content: space-between;">
                <span>0</span>
                <span id="link-value">1.0</span>
                <span>2</span>
            </div>
        </div>

        <div class="action-buttons">
            <button class="btn" onclick="toggleLinkForce()">🧵 Вкл/Выкл связи</button>
            <button class="btn" onclick="resetGraph()">🔄 Центрировать</button>
        </div>
    </div>

    <div class="legend">
        <div style="margin-bottom: 8px;"><strong>🎯 Группы</strong></div>
        <div style="margin-bottom: 5px;">🔵 AI <span style="color:#00d4ff">●</span> <span style="color:#00d4ff" id="ai-count">0</span></div>
        <div style="margin-bottom: 5px;">🟣 Game <span style="color:#ff6b9d">●</span> <span style="color:#ff6b9d" id="game-count">0</span></div>
        <div style="margin-top: 10px; font-size: 11px; opacity: 0.7;">📏 Размер = кол-во связей</div>
    </div>

    <div id="graph"></div>

    <script>
        const nodesData = NODES_JSON;
        const linksData = LINKS_JSON;

        // Состояние видимости модулей
        let visibleModules = new Set(nodesData.map(d => d.id));

        const width = window.innerWidth;
        const height = window.innerHeight;
        const margin = 60;

        // Обновление статистики
        function updateStats() {
            const visibleNodes = nodesData.filter(d => visibleModules.has(d.id));
            const visibleLinks = linksData.filter(l => 
                visibleModules.has(l.source.id || l.source) && 
                visibleModules.has(l.target.id || l.target)
            );

            document.getElementById('node-count').textContent = nodesData.length;
            document.getElementById('edge-count').textContent = linksData.length;
            document.getElementById('visible-count').textContent = visibleNodes.length;
            document.getElementById('max-degree').textContent = Math.max(...nodesData.map(d => d.degree));

            // Счетчики по группам
            const aiCount = nodesData.filter(d => d.group === 'ai').length;
            const gameCount = nodesData.filter(d => d.group === 'game').length;
            document.getElementById('ai-count').textContent = aiCount;
            document.getElementById('game-count').textContent = gameCount;
        }

        // Создание списка модулей
        function createModulesList() {
            const listContainer = document.getElementById('modules-list');
            listContainer.innerHTML = '';

            // Сортируем модули по имени
            const sortedNodes = [...nodesData].sort((a, b) => a.id.localeCompare(b.id));

            sortedNodes.forEach(node => {
                const item = document.createElement('div');
                item.className = 'module-item';

                const checkbox = document.createElement('input');
                checkbox.type = 'checkbox';
                checkbox.checked = visibleModules.has(node.id);
                checkbox.addEventListener('change', (e) => {
                    if (e.target.checked) {
                        visibleModules.add(node.id);
                    } else {
                        visibleModules.delete(node.id);
                    }
                    updateGraphVisibility();
                });

                const nameSpan = document.createElement('span');
                nameSpan.className = 'module-name';
                nameSpan.textContent = node.id;
                nameSpan.addEventListener('click', () => {
                    checkbox.checked = !checkbox.checked;
                    if (checkbox.checked) {
                        visibleModules.add(node.id);
                    } else {
                        visibleModules.delete(node.id);
                    }
                    updateGraphVisibility();
                });

                const badge = document.createElement('span');
                badge.className = `module-badge ${node.group}`;
                badge.textContent = node.degree;

                item.appendChild(checkbox);
                item.appendChild(nameSpan);
                item.appendChild(badge);
                listContainer.appendChild(item);
            });
        }

        // Функции для выбора/снятия всех модулей
        function selectAllModules() {
            nodesData.forEach(node => visibleModules.add(node.id));
            updateCheckboxes();
            updateGraphVisibility();
        }

        function deselectAllModules() {
            visibleModules.clear();
            updateCheckboxes();
            updateGraphVisibility();
        }

        function updateCheckboxes() {
            const checkboxes = document.querySelectorAll('.module-item input[type="checkbox"]');
            checkboxes.forEach(cb => {
                const moduleName = cb.parentElement.querySelector('.module-name').textContent;
                cb.checked = visibleModules.has(moduleName);
            });
        }

        // Обновление видимости графа
        function updateGraphVisibility() {
            // Обновляем видимость узлов
            node.attr('display', d => visibleModules.has(d.id) ? 'block' : 'none');

            // Обновляем видимость связей
            link.attr('display', d => {
                const sourceId = typeof d.source === 'object' ? d.source.id : d.source;
                const targetId = typeof d.target === 'object' ? d.target.id : d.target;
                return (visibleModules.has(sourceId) && visibleModules.has(targetId)) ? 'block' : 'none';
            });

            // Обновляем видимость подписей
            label.attr('display', d => visibleModules.has(d.id) ? 'block' : 'none');

            // Перезапускаем симуляцию только с видимыми узлами
            const visibleNodes = nodesData.filter(d => visibleModules.has(d.id));
            simulation.nodes(visibleNodes);
            simulation.alpha(0.3).restart();

            // Обновляем статистику
            updateStats();
        }

        let linkForceActive = true;
        let currentLinkStrength = 1.0;

        const simulation = d3.forceSimulation(nodesData)
            .force("link", d3.forceLink(linksData).id(d => d.id).distance(140).strength(1.0))
            .force("charge", d3.forceManyBody().strength(-200))
            .force("center", d3.forceCenter(width / 2, height / 2).strength(0.08))
            .force("collision", d3.forceCollide().radius(function(d) { return d.size + 8; }))
            .force("x", d3.forceX(width / 2).strength(0.02))
            .force("y", d3.forceY(height / 2).strength(0.02));

        const svg = d3.select("#graph")
            .append("svg")
            .attr("width", width)
            .attr("height", height)
            .attr("viewBox", `0 0 ${width} ${height}`);

        const link = svg.append("g")
            .selectAll("line")
            .data(linksData)
            .join("line")
            .attr("stroke", "#4facfe")
            .attr("stroke-opacity", 0.7)
            .attr("stroke-width", 1.8)
            .attr("stroke-linecap", "round");

        const node = svg.append("g")
            .selectAll("circle")
            .data(nodesData)
            .join("circle")
            .attr("r", function(d) { return d.size; })
            .attr("stroke", "#ffffff")
            .attr("stroke-width", 1.5)
            .attr("stroke-opacity", 0.9)
            .attr("fill", function(d) { return d.group === "ai" ? "#00d4ff" : "#ff6b9d"; })
            .call(d3.drag()
                .on("start", dragstarted)
                .on("drag", dragged)
                .on("end", dragended));

        const label = svg.append("g")
            .attr("font-family", "Segoe UI, monospace")
            .attr("font-size", 11)
            .attr("fill", "#ffffff")
            .attr("pointer-events", "none")
            .selectAll("text")
            .data(nodesData)
            .join("text")
            .text(function(d) { return d.id; })
            .attr("text-anchor", "middle")
            .attr("dominant-baseline", "middle");

        const tooltip = d3.select("body").append("div")
            .attr("class", "tooltip")
            .style("opacity", 0);

        // Слайдер силы связей
        const linkSlider = document.getElementById('link-strength');
        const linkValue = document.getElementById('link-value');
        linkSlider.oninput = function() {
            currentLinkStrength = parseFloat(this.value);
            linkValue.textContent = currentLinkStrength.toFixed(1);
            updateLinkForce();
        };

        function updateLinkForce() {
            const linkForce = d3.forceLink(linksData).id(d => d.id).distance(140).strength(linkForceActive ? currentLinkStrength : 0);
            simulation.force("link", linkForce);
            simulation.alpha(0.1).restart();
        }

        function toggleLinkForce() {
            linkForceActive = !linkForceActive;
            document.querySelector('.controls-panel').classList.toggle('force-off');
            updateLinkForce();
        }

        node.on("mouseover", function(event, d) {
            if (!visibleModules.has(d.id)) return;

            tooltip.transition().duration(200).style("opacity", 0.95);
            tooltip.html("<strong>" + d.id + "</strong><br>Группа: " + d.group.toUpperCase() + 
                        "<br><strong>Связи: " + d.degree + "</strong><br>Размер: " + d.size + "px")
                .style("left", (event.pageX + 15) + "px")
                .style("top", (event.pageY - 40) + "px");
            d3.select(this).transition().duration(200)
                .attr("r", d.size * 1.4)
                .attr("stroke-width", 3)
                .attr("stroke", "#ffffff");
        }).on("mouseout", function(event, d) {
            tooltip.transition().duration(300).style("opacity", 0);
            d3.select(this).transition().duration(200)
                .attr("r", d.size)
                .attr("stroke-width", 1.5);
        });

        simulation.on("tick", function() {
            link
                .attr("x1", function(d) { return d.source.x; })
                .attr("y1", function(d) { return d.source.y; })
                .attr("x2", function(d) { return d.target.x; })
                .attr("y2", function(d) { return d.target.y; });

            node
                .attr("cx", function(d) { return Math.max(margin, Math.min(width - margin, d.x)); })
                .attr("cy", function(d) { return Math.max(margin, Math.min(height - margin, d.y)); });

            label
                .attr("x", function(d) { return Math.max(margin, Math.min(width - margin, d.x)); })
                .attr("y", function(d) { return Math.max(margin, Math.min(height - margin, d.y)); });
        });

        function dragstarted(event, d) {
            if (!event.active) simulation.alphaTarget(0.3).restart();
            d.fx = d.x;
            d.fy = d.y;
        }
        function dragged(event, d) {
            d.fx = event.x;
            d.fy = event.y;
        }
        function dragended(event, d) {
            if (!event.active) simulation.alphaTarget(0);
            d.fx = null;
            d.fy = null;
        }

        function resetGraph() {
            simulation.alpha(1).restart();
        }

        window.addEventListener('resize', function() {
            const newWidth = window.innerWidth;
            const newHeight = window.innerHeight;
            svg.attr("width", newWidth).attr("height", newHeight)
               .attr("viewBox", `0 0 ${newWidth} ${newHeight}`);
            simulation.force("center", d3.forceCenter(newWidth / 2, newHeight / 2));
            simulation.alpha(0.5).restart();
        });

        // Инициализация
        createModulesList();
        updateStats();
        updateGraphVisibility();
    </script>
</body>
</html>"""

# Подставляем данные
html = html.replace("NUM_NODES", str(len(all_nodes)))
html = html.replace("NUM_EDGES", str(len(edges_list)))
html = html.replace("MAX_DEGREE", str(max_degree))
html = html.replace("NODES_JSON", str(nodes_json).replace("'", '"'))
html = html.replace("LINKS_JSON", str(edges_json).replace("'", '"'))

with open("dependency_graph.html", "w", encoding="utf-8") as f:
    f.write(html)

print("✅ dependency_graph.html С ПАНЕЛЬЮ МОДУЛЕЙ!")
print("🎮 НОВЫЕ ВОЗМОЖНОСТИ:")
print("- 📋 Панель со списком всех модулей")
print("- ✅ Чекбоксы для каждого модуля")
print("- 🔘 Кнопки 'Все' и 'Нет' для быстрого выбора")
print("- 📊 Статистика по видимым модулям")
print("- 🎯 Счетчики по группам AI и Game")
print("- 👆 Клик на названии модуля = чекбокс")
