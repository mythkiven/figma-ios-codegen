"""高风险字段审计：扫描数据包，列出所有"LLM 容易漏读"的节点字段。

输出 audit.json，作为阶段 2 LLM 生成代码前的"必读清单"。
设计目标：把"漏字段"问题机器化，避免靠 LLM 自觉。

输出结构（每条都带 must_apply / forbidden 提示，让 LLM 没有歧义）：
{
  "schema_version": "1.0.0",
  "non_default_opacity": [...],     # 节点级 opacity != 1.0
  "non_solid_fills": [...],         # GRADIENT / IMAGE 填充
  "non_solid_strokes": [...],       # GRADIENT 边框
  "with_effects": [...],            # 阴影/模糊
  "non_standard_fonts": [...],      # 非系统常见字体族（如 HYYaKuHei）；生成时查 font_map
  "letter_spacing": [...],          # 非 0 字距
  "non_normal_blend_modes": [...],  # 非 PASS_THROUGH/NORMAL 混合模式
  "list_containers": [...],         # _role.is_list_container=true 节点（必须 UICollectionView）
  "list_keyword_hits": [...],       # 名字含"可滚动/列表/标签组/集合/水平滚动/垂直滚动"等的容器
  "sticky_keyword_hits": [...],     # 名字含"吸顶/吸底/sticky_top/sticky_bottom"的节点（详见 figma-ios-vertical-layout-safearea）
  "chip_group_hits": [...],         # 父异构但子段连续 ≥4 同构 INSTANCE/COMPONENT/FRAME（覆盖 listview 红线 2）
  "export_asset_with_semantic_children": [...],  # 切图节点但子树有语义子节点（必须拆解，禁切整图）
  "placeholder_rectangles": [...],  # D9D9D9 占位 RECTANGLE（必跳过，详见 figma-ios-to-code-conventions §6）
  "summary": {...}
}
"""

from __future__ import annotations

from typing import Any

# 系统常见字体族：不进 non_standard_fonts。其余自定义字体需查 font_map / UIFont(name:)。
SYSTEM_FONT_FAMILIES = {
    "PingFang SC",
    "PingFangSC",
    "PingFang TC",
    "SF Pro Text",
    "SF Pro Display",
    "Helvetica Neue",
    "DIN Alternate",
    "DINAlternate",
    "DIN-Regular",  # 与 DIN Alternate 同族
    "DIN",          # Figma 有时只填 "DIN"
}

NORMAL_BLEND_MODES = {None, "", "NORMAL", "PASS_THROUGH"}

# 列表/集合相关关键词（命中即提示"此节点有滚动/列表语义"，详见 figma-ios-listview-recognition skill）
#
# 关键字分两类：
#   a) 滚动类（scroll_intent=True）：命中后若子节点异构，也必须至少退化到 UIScrollView，不允许 UIView
#   b) 集合类（scroll_intent=False）：命中后若子节点异构，可当普通容器（标签组/集合本身不一定滚动）
#
# 匹配方式：子串匹配 `kw.lower() in name.lower()`，所以：
#   - "滚动" 能同时命中 "滚动"/"垂直滚动"/"水平滚动"/"可滚动"
#   - 为避免重复命中，break at first match；关键字顺序从"强"到"弱"
LIST_KEYWORDS_SCROLL = (
    # 强滚动语义：命中即代表"这块要能滚"
    "可滚动",
    "垂直滚动",
    "水平滚动",
    "垂直列表",
    "水平列表",
    "列表",
    "滚动",            # 兜底（"滚动条"/"滚动区域" 等自由命名）
    "scroll",
    "list",
)
LIST_KEYWORDS_COLLECTION = (
    # 集合语义：通常不滚，多行自适应；但子节点同构时仍走 UICollectionView(LeftAlignedFlow)
    # 注意："标签组"/"集合"故意**只放在这里**：它们是集合语义，不是滚动语义。
    # 历史上曾同时出现在 SCROLL 里，造成"标签组"被误判为 scroll_intent=True，
    # 下游把 chip 群拿 UIScrollView 承载（而非 UICollectionView(LeftAlignedFlow)）。
    "标签组",
    "标签区",
    "集合",
    "tag集合",
    "collection",
)
LIST_KEYWORDS = LIST_KEYWORDS_SCROLL + LIST_KEYWORDS_COLLECTION

# 吸顶/吸底关键字（命中即代表设计师显式标注了 sticky 语义；
# 几何判定在 hint_tagger 里做，这里只负责在 audit 里提示 LLM 生成代码时的配套规则）
STICKY_TOP_KEYWORDS = ("吸顶", "sticky_top", "sticky top", "stickytop")
STICKY_BOTTOM_KEYWORDS = ("吸底", "sticky_bottom", "sticky bottom", "stickybottom")

# chip 群最小长度（父异构但子段连续 ≥N 同构才算 chip 群）
# 对齐 figma-ios-listview-recognition SKILL 红线 2 的 "≥4" 阈值；不要轻易调低，
# 否则会把"3 个并排按钮"这种非列表语义也误判成 UICollectionView。
CHIP_GROUP_MIN_RUN = 4

# INSTANCE / COMPONENT 家族（skill 红线 2 原文：连续 ≥4 个 INSTANCE/COMPONENT 即 chip 群）
_CHIP_INSTANCE_FAMILY: frozenset[str] = frozenset({"INSTANCE", "COMPONENT"})


def build_audit(nodes: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """扫描所有节点，输出高风险字段清单。

    Args:
        nodes: design.json 的 nodes 字典（node_id -> node_dict）

    Returns:
        audit 数据包（含 schema_version 由调用方补）
    """
    non_default_opacity: list[dict[str, Any]] = []
    non_solid_fills: list[dict[str, Any]] = []
    non_solid_strokes: list[dict[str, Any]] = []
    with_effects: list[dict[str, Any]] = []
    non_standard_fonts: list[dict[str, Any]] = []
    letter_spacing_list: list[dict[str, Any]] = []
    non_normal_blend_modes: list[dict[str, Any]] = []
    list_containers: list[dict[str, Any]] = []
    list_keyword_hits: list[dict[str, Any]] = []
    sticky_keyword_hits: list[dict[str, Any]] = []
    chip_group_hits: list[dict[str, Any]] = _scan_chip_groups(nodes)
    export_asset_with_semantic_children: list[dict[str, Any]] = []
    placeholder_rectangles: list[dict[str, Any]] = []  # D9D9D9 占位 Rect（必跳过）

    for nid, n in nodes.items():
        name = n.get("name", "")
        ntype = n.get("type", "")

        # 1. opacity != 1.0
        op = n.get("opacity")
        if op is not None and abs(op - 1.0) > 1e-6:
            non_default_opacity.append({
                "node_id": nid,
                "name": name,
                "type": ntype,
                "opacity": round(op, 4),
                "must_apply": f"view.alpha = {round(op, 4)}",
                "forbidden": "禁止用 UIColor(..., alpha:) 替代节点级 opacity",
            })

        # 2. fills 类型不是 SOLID
        fills = n.get("fills") or []
        for idx, f in enumerate(fills):
            ftype = f.get("type") or "SOLID"
            if ftype != "SOLID":
                entry: dict[str, Any] = {
                    "node_id": nid,
                    "name": name,
                    "type": ntype,
                    "fill_index": idx,
                    "fill_type": ftype,
                }
                if ftype.startswith("GRADIENT_"):
                    entry["stops"] = f.get("stops")
                    entry["direction"] = f.get("direction")
                    entry["must_use"] = "CAGradientLayer（颜色 + 位置 + 方向 from→to）"
                    entry["forbidden"] = "禁止退化成 SOLID 单色"
                elif ftype == "IMAGE":
                    entry["must_use"] = "UIImageView，并查 assets/<platform>/manifest.json 拿切图路径"
                non_solid_fills.append(entry)

        # 3. strokes 类型不是 SOLID
        strokes = n.get("strokes") or []
        for idx, s in enumerate(strokes):
            stype = s.get("type") or "SOLID"
            if stype != "SOLID":
                entry = {
                    "node_id": nid,
                    "name": name,
                    "type": ntype,
                    "stroke_index": idx,
                    "stroke_type": stype,
                    "stroke_weight": n.get("stroke_weight"),
                }
                if stype.startswith("GRADIENT_"):
                    entry["stops"] = s.get("stops")
                    entry["direction"] = s.get("direction")
                    entry["must_use"] = "CAShapeLayer mask + CAGradientLayer 实现渐变边框"
                    entry["forbidden"] = "禁止退化成 SOLID 边框"
                non_solid_strokes.append(entry)

        # 4. effects（阴影/模糊）
        effects = n.get("effects") or []
        if effects:
            with_effects.append({
                "node_id": nid,
                "name": name,
                "type": ntype,
                "effects": effects,
                "must_use": "对应的 layer.shadow* 或 UIVisualEffectView",
            })

        # 5. 非系统常见字体（自定义字体）
        font = n.get("font") or {}
        family = font.get("family")
        if family and family not in SYSTEM_FONT_FAMILIES:
            size = font.get("size")
            non_standard_fonts.append({
                "node_id": nid,
                "name": name,
                "type": ntype,
                "font_family": family,
                "font_size": size,
                "font_weight": font.get("weight"),
                "must_use": (
                    f'查 `.cursor/bindings/font_map.json`；未命中则 '
                    f'UIFont(name: "{family}-XX", size: {size}) ?? .systemFont(ofSize: {size})'
                ),
                "forbidden": "禁止丢弃 family 名、不查 font_map 就直接用系统默认字体",
            })

        # 6. letter_spacing 非 0
        ls = font.get("letter_spacing")
        if ls is not None and abs(ls) > 1e-6:
            letter_spacing_list.append({
                "node_id": nid,
                "name": name,
                "type": ntype,
                "letter_spacing": round(ls, 3),
                "must_use": f"NSAttributedString .kern = {round(ls, 3)}",
                "forbidden": "禁止漏掉字距（视觉上字会更宽/更窄）",
            })

        # 7. blend_mode 非 NORMAL
        bm = n.get("blend_mode")
        if bm not in NORMAL_BLEND_MODES:
            non_normal_blend_modes.append({
                "node_id": nid,
                "name": name,
                "type": ntype,
                "blend_mode": bm,
                "must_use": "对应的 CALayer.compositingFilter 或自绘",
                "forbidden": "无法忽略（视觉差异明显）",
            })

        # 8. _role.is_list_container（脚本已判定的列表容器，必须 UICollectionView）
        role = n.get("_role") or {}
        if role.get("is_list_container"):
            hint = ((n.get("_layout_hint") or {}).get("list") or {})
            list_containers.append({
                "node_id": nid,
                "name": name,
                "type": ntype,
                "scroll_axis": hint.get("scroll_axis"),
                "cell_template_node_id": hint.get("cell_template_node_id"),
                "cell_count": hint.get("cell_count"),
                "must_use": "UICollectionView（按 scroll_axis 选 horizontal/vertical FlowLayout）",
                "forbidden": (
                    "禁止用 UIScrollView + 手摆 UIView 偷懒；"
                    "禁止把整组父节点切图（即便父节点 export.is_export_asset=true 也禁止——会吃掉列表）"
                ),
            })

        # 9. 列表/集合关键词命中（即便脚本没标 list_container 也要提醒）
        #
        # 分档判定（三档降级，详见 figma-ios-listview-recognition SKILL 红线 3）：
        #   A. 子节点同构（且父节点已被 _role.is_list_container 覆盖）
        #      → 走上面 list_containers 分支，本分支不会重复
        #   B. 子节点异构 + 关键字属于"滚动语义"（可滚动/垂直滚动/水平列表/滚动/scroll/list/...）
        #      → must_use = UIScrollView + contentView，禁止降级到 UIView
        #   C. 子节点异构 + 关键字属于"集合语义"（标签组/标签区/集合/collection）
        #      → 允许当普通容器（UIView）；仅当同时满足"连续 ≥4 个 INSTANCE/COMPONENT 同构子集"
        #         才需要用 UICollectionView(LeftAlignedFlow)
        name_lower = name.lower()
        _matched_kw: str | None = None
        _matched_intent: str | None = None  # "scroll" | "collection"
        for kw in LIST_KEYWORDS_SCROLL:
            if kw.lower() in name_lower:
                _matched_kw, _matched_intent = kw, "scroll"
                break
        if _matched_kw is None:
            for kw in LIST_KEYWORDS_COLLECTION:
                if kw.lower() in name_lower:
                    _matched_kw, _matched_intent = kw, "collection"
                    break
        if _matched_kw is not None:
            if _matched_intent == "scroll":
                must_check = (
                    "三档降级（不允许直接跳到 UIView）：\n"
                    " A. 子节点同构 → UICollectionView\n"
                    " B. 子节点异构（如 4 个不同表单分区）→ UIScrollView + contentView（不允许 UIView）\n"
                    " C. 只有在节点名无滚动语义 + 内容总高 ≤ 可用区域时，才允许退化为 UIView"
                )
            else:  # collection
                must_check = (
                    "集合语义（多行自适应，本身不一定滚）：\n"
                    " A. 子节点同构 → UICollectionView（LeftAlignedFlow）\n"
                    " B. 子节点异构 → 允许当普通容器（UIView）；但若存在连续 ≥4 个同构 INSTANCE/COMPONENT，\n"
                    "    仍必须把那段抽成 UICollectionView"
                )
            list_keyword_hits.append({
                "node_id": nid,
                "name": name,
                "type": ntype,
                "matched_keyword": _matched_kw,
                "scroll_intent": _matched_intent == "scroll",
                "child_count": len(n.get("children") or []),
                "must_check": must_check,
            })

        # 9.b 吸顶/吸底关键词命中（设计师显式标了 sticky 语义）
        #   几何判定已在 hint_tagger._sticky_hint 里做，这里只做关键字 fallback 提示，
        #   并提醒 LLM：sticky 节点的**同父兄弟**通常是 scroll 承载区，应相对本节点锚定。
        _sticky_kw: str | None = None
        _sticky_side: str | None = None  # "top" | "bottom"
        for kw in STICKY_TOP_KEYWORDS:
            if kw.lower() in name_lower:
                _sticky_kw, _sticky_side = kw, "top"
                break
        if _sticky_kw is None:
            for kw in STICKY_BOTTOM_KEYWORDS:
                if kw.lower() in name_lower:
                    _sticky_kw, _sticky_side = kw, "bottom"
                    break
        if _sticky_kw is not None:
            if _sticky_side == "top":
                must_apply = (
                    "view.snp.top.equalTo(safeAreaLayoutGuide.snp.top) "
                    "（或 host.utils.status_bar_nav_height 下沿，见 bindings/host.json），"
                    "height 取 Figma 实测值"
                )
                sibling_rule = (
                    "同父兄弟节点中位于本节点之下的「主内容区/列表」，"
                    "其 top 必须 equalTo(此节点.snp.bottom).offset(figma_gap)，禁止用绝对 y 坐标"
                )
            else:
                must_apply = (
                    "view.snp.bottom.equalTo(safeAreaLayoutGuide.snp.bottom) "
                    "（Figma 含 Home Indicator 占位时不要再叠加 +34）"
                )
                sibling_rule = (
                    "同父兄弟节点中位于本节点之上的「主内容区/列表」，"
                    "其 bottom 必须 equalTo(此节点.snp.top).offset(-figma_gap)，禁止用绝对 height"
                )
            sticky_keyword_hits.append({
                "node_id": nid,
                "name": name,
                "type": ntype,
                "matched_keyword": _sticky_kw,
                "side": _sticky_side,  # "top" | "bottom"
                "must_apply": must_apply,
                "sibling_rule": sibling_rule,
                "hint": (
                    "设计师用'吸顶/吸底'命名强烈暗示：页面存在一个可滚动的主内容区，"
                    "通过本 sticky 节点与其他内容形成上下固定布局。"
                    "生成代码时，scroll 容器的顶/底必须相对本节点锚定，不允许硬编码 y/height。"
                ),
            })

        # 11. 占位 RECTANGLE 多维识别（详见 figma-ios-to-code-conventions §6）
        if ntype == "RECTANGLE":
            placeholder_info = _classify_placeholder_rectangle(nid, n, nodes)
            if placeholder_info:
                placeholder_rectangles.append(placeholder_info)

        # 10. export_asset 但子树含语义子节点（与 figma-ios-vector-vs-code 红线对照）
        export = n.get("export") or {}
        if export.get("is_export_asset"):
            semantic = _find_semantic_descendants(nid, nodes)
            if semantic:
                export_asset_with_semantic_children.append({
                    "node_id": nid,
                    "name": name,
                    "type": ntype,
                    "semantic_descendants": semantic[:10],  # 最多列 10 个
                    "semantic_total": len(semantic),
                    "must_use": "拆解为子节点逐一生成代码（不要整组切图）",
                    "forbidden": (
                        "禁止把本节点用 UIImageView(image: UIImage(named:)) 代替——"
                        "会吃掉子树里的 TEXT/INSTANCE/list_container/iconfont"
                    ),
                })

    summary = {
        "non_default_opacity_count": len(non_default_opacity),
        "non_solid_fills_count": len(non_solid_fills),
        "non_solid_strokes_count": len(non_solid_strokes),
        "with_effects_count": len(with_effects),
        "non_standard_fonts_count": len(non_standard_fonts),
        "letter_spacing_count": len(letter_spacing_list),
        "non_normal_blend_modes_count": len(non_normal_blend_modes),
        "list_containers_count": len(list_containers),
        "list_keyword_hits_count": len(list_keyword_hits),
        "sticky_keyword_hits_count": len(sticky_keyword_hits),
        "chip_group_hits_count": len(chip_group_hits),
        "export_asset_with_semantic_children_count": len(export_asset_with_semantic_children),
        "placeholder_rectangles_count": len(placeholder_rectangles),
        "high_risk_total": (
            len(non_default_opacity)
            + len(non_solid_fills)
            + len(non_solid_strokes)
            + len(with_effects)
            + len(non_standard_fonts)
            + len(letter_spacing_list)
            + len(non_normal_blend_modes)
            + len(list_containers)
            + len(list_keyword_hits)
            + len(sticky_keyword_hits)
            + len(chip_group_hits)
            + len(export_asset_with_semantic_children)
            + len(placeholder_rectangles)
        ),
    }

    return {
        "non_default_opacity": non_default_opacity,
        "non_solid_fills": non_solid_fills,
        "non_solid_strokes": non_solid_strokes,
        "with_effects": with_effects,
        "non_standard_fonts": non_standard_fonts,
        "letter_spacing": letter_spacing_list,
        "non_normal_blend_modes": non_normal_blend_modes,
        "list_containers": list_containers,
        "chip_group_hits": chip_group_hits,
        "placeholder_rectangles": placeholder_rectangles,
        "list_keyword_hits": list_keyword_hits,
        "sticky_keyword_hits": sticky_keyword_hits,
        "export_asset_with_semantic_children": export_asset_with_semantic_children,
        "summary": summary,
    }


def _find_semantic_descendants(
    root_id: str,
    nodes: dict[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    """递归查找子树中的语义子节点（TEXT / INSTANCE / iconfont / list_container）。

    与 figma-ios-vector-vs-code 红线规则对照：含这些子节点的容器禁止整组切图。
    """
    found: list[dict[str, Any]] = []

    def walk(nid: str, depth: int = 0) -> None:
        if depth > 0:  # 跳过 root 自身（root 是 export_asset 容器）
            n = nodes.get(nid) or {}
            ntype = n.get("type") or ""
            role = n.get("_role") or {}
            reason = None
            if ntype == "TEXT":
                reason = "TEXT"
            elif ntype == "INSTANCE":
                reason = "INSTANCE"
            elif role.get("is_iconfont"):
                reason = "iconfont"
            elif role.get("is_iconfont_library"):
                reason = "iconfont_library"
            elif role.get("is_list_container"):
                reason = "list_container"
            if reason:
                found.append({
                    "node_id": nid,
                    "name": n.get("name", ""),
                    "type": ntype,
                    "reason": reason,
                })
        n = nodes.get(nid) or {}
        for cid in n.get("children") or []:
            walk(cid, depth + 1)

    walk(root_id, 0)
    return found


# ---------- 占位 RECTANGLE 多维识别 ----------

import re as _re

# 通用命名（设计师拖工具栏默认产生 / 标记 mask 的常见名）
_GENERIC_NAME_RE = _re.compile(
    r"^(rectangle|frame|group|矩形|蒙版|占位|mask|placeholder|bg|background|fill)\s*\d*\s*$",
    _re.IGNORECASE,
)


def _parse_rgba_alpha(color: str) -> float | None:
    """从 'rgba(r,g,b,a)' 字符串里抽 alpha；解析失败返 None。"""
    if not color:
        return None
    m = _re.match(r"rgba\([\d.]+,[\d.]+,[\d.]+,([\d.]+)\)", color)
    if not m:
        return None
    try:
        return float(m.group(1))
    except (TypeError, ValueError):
        return None


def _box_covers(outer: dict[str, float], inner: dict[str, float]) -> bool:
    """outer 的 abs box 是否完全覆盖 inner 的 abs box（容差 0.5pt）。"""
    if not outer or not inner:
        return False
    ox, oy = outer.get("x", 0), outer.get("y", 0)
    ow, oh = outer.get("w", 0), outer.get("h", 0)
    ix, iy = inner.get("x", 0), inner.get("y", 0)
    iw, ih = inner.get("w", 0), inner.get("h", 0)
    return (
        ox <= ix + 0.5
        and oy <= iy + 0.5
        and ox + ow + 0.5 >= ix + iw
        and oy + oh + 0.5 >= iy + ih
    )


def _classify_placeholder_rectangle(
    nid: str,
    n: dict[str, Any],
    nodes: dict[str, dict[str, Any]],
) -> dict[str, Any] | None:
    """识别"占位 RECTANGLE"——多信号置信度判定。

    判定规则（满足任一即 must_skip）：
      - 强信号 D：被同父切图（is_export_asset）sibling 完全覆盖
      - 强信号 E：节点级 opacity ≤ 0.05（设计师明示透明）
      - 强信号 B2：fills 唯一 SOLID 且 alpha ≤ 0.05（蒙版式占位）
      - 弱信号组合 (A + B1 + C)：通用命名 + D9D9D9 默认色 + 无样式

    返回 placeholder dict（含 reasons）或 None（不是占位）。
    """
    fills = n.get("fills") or []
    if len(fills) != 1:
        return None
    f0 = fills[0]
    if f0.get("type") != "SOLID":
        return None

    color = f0.get("color") or ""
    name = n.get("name") or ""
    fr = (n.get("frame") or {}).get("absolute") or {}
    if not fr:
        return None

    reasons: list[str] = []
    confidence = "low"

    # --- 强信号 ---

    # E: 节点级 opacity ≤ 0.05
    op = n.get("opacity")
    if op is not None and op <= 0.05:
        reasons.append(f"node.opacity={op} 接近全透明")
        confidence = "high"

    # B2: fills 唯一 SOLID alpha ≤ 0.05
    fill_alpha = _parse_rgba_alpha(color)
    if fill_alpha is not None and fill_alpha <= 0.05:
        reasons.append(f"fill alpha={fill_alpha} 接近全透明（设计师标记蒙版的常见做法）")
        confidence = "high"

    # D: 被同父 export_asset sibling 完全覆盖
    pid = n.get("parent_id")
    parent = nodes.get(pid) if pid else None
    covering_sibling = None
    if parent:
        for sid in parent.get("children") or []:
            if sid == nid:
                continue
            s = nodes.get(sid) or {}
            if not (s.get("export") or {}).get("is_export_asset"):
                continue
            sf = (s.get("frame") or {}).get("absolute") or {}
            if _box_covers(sf, fr):
                covering_sibling = (sid, s.get("name", ""))
                break
    if covering_sibling:
        reasons.append(
            f"被同父切图 sibling {covering_sibling[0]!r}('{covering_sibling[1]}') 完全覆盖 → 视觉不可见"
        )
        confidence = "high"

    # --- 弱信号组合 (A + B1 + C) ---

    has_generic_name = bool(_GENERIC_NAME_RE.match(name))
    is_default_d9 = color == "rgba(217,217,217,1.0)"
    no_style = not (
        n.get("strokes")
        or n.get("effects")
        or n.get("corner_radius")
        or n.get("corner_radii")
    )
    if confidence != "high" and has_generic_name and is_default_d9 and no_style:
        reasons.append("通用命名 + D9D9D9 默认色 + 无圆角/边框/阴影")
        confidence = "medium"

    if not reasons:
        return None

    return {
        "node_id": nid,
        "name": name,
        "type": n.get("type"),
        "abs": {"x": fr.get("x"), "y": fr.get("y"), "w": fr.get("w"), "h": fr.get("h")},
        "color": color,
        "confidence": confidence,
        "reasons": reasons,
        "must_skip": confidence == "high",
        "should_skip": True,  # medium 以上都建议跳过
        "forbidden": (
            "禁止把本节点渲染为实色背景 —— 这是设计师占位，不是真实视觉。"
            "若被切图覆盖，最终视觉应由切图提供；若 alpha≈0，说明设计师明示透明。"
        ),
    }


# ---------- chip 群扫描（红线 2：父异构 + 子段同构 ≥4） ----------


def _scan_chip_groups(nodes: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    """扫描 "父容器里连续 ≥N 个同构 INSTANCE/COMPONENT/FRAME" 的子段。

    覆盖 figma-ios-listview-recognition 红线 2：
      audit.list_containers 只覆盖"父节点所有子节点都同构"的容器；
      "父节点异构但局部存在同构 chip 群"（最常见：表单卡下面的段位/标签区）
      这类场景 list_containers 扫不到，历史上由 LLM 自己从 skill 文本里"推"出来，
      全局扫描任务对 LLM 不可靠，必须在这里把结果预先挖出来，
      作为阶段 2 LLM 生成代码前的"必读清单"之一。

    识别规则：
      1. 按 children 顺序扫，找最长连续 run。
      2. 同构判据（任一成立）：
         a) run 内所有节点 type ∈ {INSTANCE, COMPONENT}（skill 红线 2 原文）
         b) run 内所有节点 type=FRAME、frame 尺寸误差 ≤2pt、规范化名字模板一致
      3. run 长度 ≥ CHIP_GROUP_MIN_RUN（=4）。
      4. 跳过父本身就是 _role.is_list_container=True 的节点（避免与 list_containers 重复）。

    输出每条 entry：
      parent_id / parent_name / parent_type
      run_node_ids / run_length / run_types
      cell_size: 若尺寸一致返回 [w, h]；否则返回 [[w_min, w_max], [h_min, h_max]]
      scroll_axis: "horizontal" | "vertical"（按 x/y 跨度判定）
      wrap: bool（x、y 方向同时有跨度 >1pt 即视为多行 chip）
      layout_hint: "LeftAlignedFlow" | "FlowLayout"
      must_use / forbidden: 给 LLM 的硬性指令
    """
    hits: list[dict[str, Any]] = []

    # 稳定顺序：按 node_id 遍历，便于测试断言
    for nid in sorted(nodes.keys()):
        parent = nodes[nid]
        role = parent.get("_role") or {}
        if role.get("is_list_container"):
            continue  # 已在 list_containers 覆盖，避免重复提示

        children_ids = parent.get("children") or []
        if len(children_ids) < CHIP_GROUP_MIN_RUN:
            continue

        children_nodes = [nodes.get(cid) or {} for cid in children_ids]

        # 按顺序滑窗找最大连续同构 run
        i = 0
        while i < len(children_nodes):
            run_start = children_nodes[i]
            run = [run_start]
            j = i + 1
            while j < len(children_nodes):
                if _chip_compatible(run_start, children_nodes[j]):
                    run.append(children_nodes[j])
                    j += 1
                else:
                    break
            if len(run) >= CHIP_GROUP_MIN_RUN:
                hits.append(_build_chip_group_entry(parent, run))
                i = j  # 跳过整个 run，避免重复命中
            else:
                i += 1  # 单步前进，继续找下一个起点

    return hits


def _chip_compatible(first: dict[str, Any], cand: dict[str, Any]) -> bool:
    """判定 cand 能否加入以 first 为起点的同构 run。"""
    ft = first.get("type")
    ct = cand.get("type")

    # 规则 a：INSTANCE/COMPONENT 家族（skill 红线 2 原文，不限尺寸）
    if ft in _CHIP_INSTANCE_FAMILY and ct in _CHIP_INSTANCE_FAMILY:
        return True

    # 规则 b：同尺寸 FRAME + 规范化命名一致
    if ft == "FRAME" and ct == "FRAME":
        fw, fh = _chip_wh(first)
        cw, ch = _chip_wh(cand)
        if abs(fw - cw) > 2 or abs(fh - ch) > 2:
            return False
        return _chip_name_template(first.get("name", "")) == _chip_name_template(
            cand.get("name", ""),
        )

    return False


def _chip_wh(n: dict[str, Any]) -> tuple[float, float]:
    abs_ = (n.get("frame") or {}).get("absolute") or {}
    return float(abs_.get("w", 0) or 0), float(abs_.get("h", 0) or 0)


def _chip_name_template(name: str) -> str:
    """去掉末尾的数字 / '备份 N' / 'copy N' / 空白，返回名字模板前缀。

    例：
      "品类 1"       -> "品类"
      "品类备份 2"   -> "品类"
      "Component 5" -> "Component"
      "卡片"         -> "卡片"
    """
    import re

    s = (name or "").strip()
    # 去掉末尾的 "备份 N" / "copy N" / "- N" / "_N" / 纯数字后缀
    s = re.sub(
        r"\s*(?:备份|copy|副本)?\s*[-_]?\s*\d+\s*$",
        "",
        s,
        flags=re.IGNORECASE,
    ).strip()
    return s


def _build_chip_group_entry(
    parent: dict[str, Any],
    run: list[dict[str, Any]],
) -> dict[str, Any]:
    """把一段同构 run 打包成 audit entry。"""
    xs: list[float] = []
    ys: list[float] = []
    sizes: list[tuple[float, float]] = []
    for c in run:
        abs_ = (c.get("frame") or {}).get("absolute") or {}
        xs.append(float(abs_.get("x", 0) or 0))
        ys.append(float(abs_.get("y", 0) or 0))
        sizes.append((float(abs_.get("w", 0) or 0), float(abs_.get("h", 0) or 0)))

    uniform = len(set(sizes)) == 1
    if uniform:
        cell_size: Any = [sizes[0][0], sizes[0][1]]
    else:
        ws = [s[0] for s in sizes]
        hs = [s[1] for s in sizes]
        cell_size = [[min(ws), max(ws)], [min(hs), max(hs)]]

    x_spread = (max(xs) - min(xs)) if xs else 0.0
    y_spread = (max(ys) - min(ys)) if ys else 0.0
    scroll_axis = "horizontal" if x_spread >= y_spread else "vertical"
    wrap = x_spread > 1.0 and y_spread > 1.0  # x、y 方向都有跨度 → 多行/折行

    types = sorted({c.get("type") or "" for c in run if c.get("type")})
    layout_hint = "LeftAlignedFlow" if wrap else "FlowLayout"

    size_desc = (
        f"尺寸一致 {int(sizes[0][0])}x{int(sizes[0][1])}"
        if uniform
        else f"尺寸不一 w∈[{int(min(s[0] for s in sizes))},{int(max(s[0] for s in sizes))}]"
        f" h∈[{int(min(s[1] for s in sizes))},{int(max(s[1] for s in sizes))}]"
    )
    reason = (
        f"父 {parent.get('type')} '{parent.get('name')}' 里连续 {len(run)} 个 "
        f"{'/'.join(types) or '?'}，{size_desc}"
        + ("，多行折行排布" if wrap else "")
    )

    return {
        "parent_id": parent.get("id"),
        "parent_name": parent.get("name", ""),
        "parent_type": parent.get("type", ""),
        "run_node_ids": [c.get("id") for c in run],
        "run_length": len(run),
        "run_types": types,
        "cell_size": cell_size,
        "scroll_axis": scroll_axis,
        "wrap": wrap,
        "layout_hint": layout_hint,
        "homogeneous_reason": reason,
        "must_use": (
            f"UICollectionView + {layout_hint}"
            + ("（高度自适应内容 + scrollEnabled=false，随外层 UIScrollView 滚动）" if wrap
               else "（方向 " + scroll_axis + "）")
        ),
        "forbidden": (
            "禁止为此段每个 chip 单写一个 lazy var + 硬坐标（典型反模式："
            "`rankChipViews` 那种逐个 addSubview + offset）。"
            "父容器 children 整体异构不会被 audit.list_containers 捕获，"
            "但此连续同构子段满足 figma-ios-listview-recognition 红线 2，必须用 "
            "UICollectionView 承载，由 dataSource 驱动、cell 复用。"
        ),
    }
