# 流水线步骤

> 阶段 1 数据包生成的完整流水线。所有步骤**纯脚本，无大模型**。

## 顶层入口

```python
from src.pipeline import build_data_package

result = build_data_package(
    url="https://www.figma.com/design/V6D6Uaw6H7zVNxTRcc1As9/...?node-id=1-280",
    platforms=["ios", "android"],     # 选要切图的端
    cache_dir="./cache",
    force_refresh=False,
    with_screenshot=True
)
# result["data_dir"] = "./cache/V6D6Uaw6H7zVNxTRcc1As9/1-280/a3f2b1c4/"
# result["manifest"] = {...}          # manifest.json 内容
```

## Step 1：URL 解析

**输入**：Figma URL  
**输出**：`{file_key, node_id, file_name?}`

```python
# src/fetch/url_parser.py
def parse_url(url: str) -> dict:
    """
    支持的格式：
    - https://www.figma.com/design/{fileKey}/{name}?node-id={nodeId}
    - https://www.figma.com/file/{fileKey}/{name}?node-id={nodeId}
    - https://www.figma.com/design/{fileKey}/branch/{branchKey}/...
    
    nodeId 中的 '-' 转换为 ':'（1-280 → 1:280）
    """
    ...
```

## Step 2：缓存命中检查

**输入**：`file_key`, `node_id`  
**输出**：`(hit: bool, data_dir: str, current_version: str)`

```python
# src/cache/store.py
def check_cache(file_key, node_id) -> CacheCheckResult:
    """
    1. 调用 GET /v1/files/{file_key}?depth=1 获取 lastModified
    2. 计算 version_hash = sha1(lastModified + node_id)[:8]
    3. 检查 cache/{file_key}/{node_id}/{version_hash}/manifest.json 是否存在
    4. 命中：直接返回路径
    5. 未命中：进入 step 3
    """
    ...
```

**优势**：Figma 文件没改 → 整个流水线跳过，毫秒级返回。

## Step 3：数据采集（并行 REST API 调用）

```python
# src/fetch/__init__.py
async def fetch_all(file_key, node_id, with_screenshot=True):
    return await asyncio.gather(
        fetch_node_tree(file_key, node_id),       # /v1/files/{key}/nodes?ids={id}&geometry=paths
        fetch_comments(file_key),                  # /v1/files/{key}/comments
        fetch_variables(file_key),                 # /v1/files/{key}/variables/local
        fetch_screenshot(file_key, node_id) if with_screenshot else None,
        # 切图 URL 在 step 5 才知道，这里不拉
    )
```

**输出**：原始 REST API 响应，写入 `cache/.../raw/`

## Step 4：数据清洗（normalize）

### 4.1 节点扁平化

```python
# src/normalize/flattener.py
def flatten_tree(rest_api_root) -> dict[str, dict]:
    """
    REST API 是嵌套树 → 扁平化为 {node_id: node_data}
    保留 children 字段（仅 ID 列表）
    保留 parent_id
    """
    ...
```

### 4.2 字段白名单 + 默认值剔除

```python
# src/normalize/field_filter.py
COMMON_FIELDS = {'id', 'name', 'type', 'absoluteBoundingBox'}
STYLE_FIELDS = {'fills', 'strokes', 'strokeWeight', 'cornerRadius', 'rectangleCornerRadii',
                'opacity', 'effects', 'visible', 'rotation'}
TEXT_FIELDS = {'characters', 'style'}
LAYOUT_FIELDS = {'layoutMode', 'primaryAxisAlignItems', 'counterAxisAlignItems',
                 'itemSpacing', 'paddingLeft', 'paddingRight', 'paddingTop', 'paddingBottom',
                 'layoutSizingHorizontal', 'layoutSizingVertical', 'layoutWrap'}
INSTANCE_FIELDS = {'componentId', 'overrides'}
EXPORT_FIELDS = {'exportSettings'}

DROP_FIELDS = {
    'absoluteRenderBounds', 'background', 'backgroundColor',
    'complexStrokeProperties', 'blendMode', 'scrollBehavior',
    'interactions', 'strokeAlign', 'strokeJoin', 'cornerSmoothing',
    'layoutVersion', 'boundVariables', 'characterStyleOverrides',
    'styleOverrideTable', 'lineTypes', 'lineIndentations',
    'layoutAlign', 'layoutGrow', 'constraints', 'clipsContent',
}
```

### 4.3 字段重命名（统一 snake_case + schema）

```python
# src/normalize/field_filter.py
RENAME_MAP = {
    'characters': 'text',
    'cornerRadius': 'corner_radius',
    'rectangleCornerRadii': 'corner_radii',
    'strokeWeight': 'stroke_weight',
    'componentId': 'component_id',
    'exportSettings': 'export.settings',          # 嵌套
    'layoutMode': 'auto_layout.mode',
    'paddingLeft': 'auto_layout.padding.left',
    # ...
}
```

### 4.4 双坐标计算

```python
# src/normalize/coordinate.py
def compute_coordinates(nodes: dict, root_id: str) -> dict:
    """
    输入：扁平节点字典（带 absoluteBoundingBox）
    输出：每个节点添加 frame.absolute 和 frame.relative
    
    relative = absolute - parent.absolute
    """
    ...
```

### 4.5 颜色规范化

```python
# src/normalize/field_filter.py
def normalize_color(figma_color: dict) -> str:
    """
    Figma: {"r": 0.5, "g": 1.0, "b": 1.0, "a": 0.8}
    输出:  "rgba(128,255,255,0.8)"
    """
    r = round(figma_color['r'] * 255)
    g = round(figma_color['g'] * 255)
    b = round(figma_color['b'] * 255)
    a = figma_color.get('a', 1.0)
    return f"rgba({r},{g},{b},{a})"
```

### 4.6 角色标注（_role）

```python
# src/normalize/role_tagger.py
def tag_role(node: dict, children: list) -> dict:
    """详见 ARCHITECTURE.md 4.3"""
    role = {}
    
    # is_transparent_wrapper: 无任何视觉特征
    has_visual = any([
        node.get('fills'), node.get('strokes'), node.get('effects'),
        node.get('corner_radius'), node.get('opacity', 1.0) < 1.0,
    ])
    if not has_visual:
        role['is_transparent_wrapper'] = True
    
    # is_single_child_wrapper: 仅 1 子节点 + 尺寸贴合
    if len(children) == 1 and not has_visual:
        c = children[0]
        if abs(node['frame']['absolute']['w'] - c['frame']['absolute']['w']) < 1 and \
           abs(node['frame']['absolute']['h'] - c['frame']['absolute']['h']) < 1:
            role['is_single_child_wrapper'] = True
    
    # is_layout_container: 有 Auto Layout
    if node.get('auto_layout', {}).get('mode', 'NONE') != 'NONE':
        role['is_layout_container'] = True
    
    # is_export_asset: exportSettings 非空
    if node.get('export', {}).get('settings'):
        role['is_export_asset'] = True
    
    # is_iconfont: 命名匹配
    if is_iconfont_name(node.get('name', '')):
        role['is_iconfont'] = True
    
    return role
```

### 4.7 iconfont 识别

```python
# src/normalize/iconfont_detector.py
ICONFONT_PATTERNS = [
    re.compile(r'^iconfont[/_](.+)$'),                   # iconfont/icon_back_24
    re.compile(r'^(\d+)/iconfont[/_](.+)$'),             # 24/iconfont_back
]

def detect_iconfont(node) -> dict | None:
    name = node.get('name', '')
    for pattern in ICONFONT_PATTERNS:
        m = pattern.match(name)
        if m:
            symbol = m.group(m.lastindex)
            return {
                'symbol': symbol,
                'size_hint': extract_size_from_name(name),
                'color': extract_first_solid_color(node.get('fills', [])),
            }
    return None
```

### 4.8 切图标记

```python
# src/normalize/asset_marker.py
def mark_export_assets(nodes) -> list[str]:
    """返回所有 is_export_asset = true 的节点 ID 列表"""
    return [nid for nid, n in nodes.items() if n.get('_role', {}).get('is_export_asset')]
```

## Step 5：评论匹配

```python
# src/match/__init__.py
def match_comments(comments: list, nodes: dict) -> dict:
    """
    三层降级匹配，详见 ARCHITECTURE.md 4.4
    
    Layer 1: bbox_matcher.find_candidates(comment, nodes)
             → 节点越小、越接近评论坐标的得分越高
    
    Layer 2: keyword_booster.boost(comment, candidates)
             → "iconfont" 关键词 → iconfont 节点 +10x
             → "颜色"/"#xxx" → 有 fills 的节点 +5x
             → "旋转" → rotation != 0 的节点 +5x
    
    Layer 3: nearest_fallback.find(comment, nodes, radius=20)
             → bbox 全 miss 时找最近的语义节点
    
    输出每条评论：
    - best_node_id: top1
    - candidates: top3 + 评分 + 原因
    - confidence: high (top1 > top2 * 2) / medium / low / unmatched
    """
    ...

# src/match/parsed_extractor.py（轻量规则解析评论文本）
def parse_comment_text(message: str) -> dict:
    """详见 DATA_PACKAGE_SCHEMA.md 附录 B"""
    tags = []
    if 'iconfont' in message.lower(): tags.append('iconfont')
    if any(k in message for k in ['修改为', '修正为', '这个是']): tags.append('icon_correction')
    if re.search(r'#[0-9a-fA-F]{6}', message): tags.append('color')
    if any(k in message for k in ['不旋转', '不应该旋转']): tags.append('rotation')
    # ...
    
    parsed = {'tags': tags}
    if 'iconfont' in tags:
        m = re.search(r'icon_[a-z0-9_]+', message)
        if m: parsed['iconfont_name'] = m.group()
    if 'color' in tags:
        m = re.search(r'#[0-9a-fA-F]{6,8}', message)
        if m: parsed['color'] = m.group()
    
    return parsed
```

## Step 6：资源下载

### 6.1 切图（按端）

```python
# src/assets/downloader.py
def download_assets(file_key, asset_node_ids, platforms, output_dir):
    """
    1. 调用 /v1/images/{key}?ids=id1,id2&format=png&scale=4
       → 拿通用 4x PNG（最大尺寸）
    
    2. 各端按规则缩放：
       - iOS: 4x → @2x (缩 50%) + @3x (缩 75%)
       - Android: 4x → mdpi/hdpi/xhdpi/xxhdpi/xxxhdpi
       - HarmonyOS: 4x → sdpi/mdpi/lgpi
       - Kuikly: 4x → webp (转格式)
    
    3. 生成各端 manifest.json
    """
    ...
```

### 6.2 截图

```python
# src/fetch/screenshot_fetcher.py
def fetch_screenshot(file_key, node_id, output_path):
    """
    /v1/images/{key}?ids={node_id}&format=png&scale=2
    → screenshot.png
    """
    ...
```

## Step 7：写入缓存目录

```python
# src/pipeline.py
def write_data_package(data_dir, design, index, comments, variables, manifest):
    """按 schema 写出所有文件"""
    write_json(data_dir / 'design.json', design)
    write_json(data_dir / 'index.json', index)
    write_json(data_dir / 'comments.json', comments)
    write_json(data_dir / 'variables.json', variables)
    write_json(data_dir / 'manifest.json', manifest)  # 最后写，确保完整性
```

**关键**：`manifest.json` **最后写**——它的存在 = 数据包就绪。中途失败时 manifest 不存在，缓存检查会重新生成。

## 错误处理

| 场景 | 行为 |
|---|---|
| FIGMA_TOKEN 未设置 | 立即报错，不进入流水线 |
| 网络失败 | 重试 3 次（指数退避） |
| 节点 ID 不存在 | 报错并清空当前 cache 目录 |
| 部分切图下载失败 | 写 `manifest.warnings`，继续生成数据包 |
| schema 校验失败 | 报错，保留 raw 数据供调试 |
