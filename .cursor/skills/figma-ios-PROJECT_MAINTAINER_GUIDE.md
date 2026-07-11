# Figma → iOS Skill 体系维护指南

> **阅读对象**：维护/扩展这套 Skill 体系的开发者，或需要把这套 Skill 移植到新项目的团队。
>
> **⛔ 非 Agent Skill**：本文件**没有** Cursor skill frontmatter，**不要**在阶段 2 代码生成时加载。  
> Agent 只读各目录下带 `name:` frontmatter 的 `SKILL.md`，以及入口 [`figma-ios-playbook`](./figma-ios-playbook/SKILL.md)。  
> Runtime 技能目录以 playbook / workflow 为准；下文「完整列表」供维护者对照，改 skill 时请同步 playbook，避免双份漂移。
>
> **注意**：现行权威配置是 `.cursor/bindings/`（host + 三张 map，统一 **MK** 前缀）。移植时改 JSON，不要在 skill 里写死宿主类名。

---

## 一、Skill 体系全貌（共 22 个）

> 数据获取已整体迁移到独立项目 `figma-ios-preload-data/`，阶段 2 的 skill 只**消费数据包**，不再调任何 Figma API。

### 分类概览

| 分类 | SKILLs 数量 | 说明 |
|------|-----------|------|
| **总入口** | 1 个 | 工作流总入口 |
| **数据消费类** | 3 个 | 评论/图片/Variables 警告（读数据包字段） |
| **识别判断类** | 6 个 | 组件识别、向量判断、交互识别 |
| **布局生成类** | 4 个 | SnapKit、SafeArea、水平/垂直布局 |
| **组件映射类** | 3 个 | iconfont、颜色/字体 map、导航栏 |
| **代码生成类** | 1 个 | UICollectionView 生成 |
| **交互模式类** | 1 个 | RxSwift 模式 |
| **验收质量类** | 2 个 | 视觉验收、商用交付 |
| **约束规范类** | 1 个 | iOS 12 兼容性 |

**总计**: 22 个 SKILLs（与 `.cursor/skills/*/SKILL.md` 实际文件数一致）

---

### 完整 SKILL 列表

#### 🎯 总入口（1 个）
- [figma-ios-playbook](./figma-ios-playbook/SKILL.md) - 工作流总入口，链接所有 SKILLs

#### 📥 数据消费类（3 个，原"数据获取"已迁移到 figma-ios-preload-data）
- [figma-ios-comments-integration](./figma-ios-comments-integration/SKILL.md) - 应用数据包中的评论匹配结果
- [figma-ios-image-assets-download](./figma-ios-image-assets-download/SKILL.md) - 引用数据包中的 imageset
- [figma-ios-variables-detection](./figma-ios-variables-detection/SKILL.md) - 应用数据包中的多 Mode 警告

#### 🔍 识别判断类（6 个）
- [figma-ios-listview-recognition](./figma-ios-listview-recognition/SKILL.md) - 识别是否需要 UICollectionView
- [figma-ios-standard-components](./figma-ios-standard-components/SKILL.md) - 识别标准组件（Selector/Stepper/Toggle）
- [figma-ios-component-state-recognition](./figma-ios-component-state-recognition/SKILL.md) - 提取组件状态视觉特征
- [figma-ios-selection-interaction](./figma-ios-selection-interaction/SKILL.md) - 识别选择交互模式（单选/多选）
- [figma-ios-vector-vs-code](./figma-ios-vector-vs-code/SKILL.md) - 判断矢量图形是下载还是代码绘制
- [figma-ios-to-code-conventions](./figma-ios-to-code-conventions/SKILL.md) - 节点跳过规则（设计稿专用元素）

#### 📐 布局生成类（4 个）
- [figma-ios-snapkit-layout](./figma-ios-snapkit-layout/SKILL.md) - SnapKit 相对布局优先
- [figma-ios-vertical-layout-safearea](./figma-ios-vertical-layout-safearea/SKILL.md) - 垂直布局 SafeArea 处理
- [figma-ios-horizontal-layout](./figma-ios-horizontal-layout/SKILL.md) - 水平布局策略
- [figma-ios-hierarchy-preservation](./figma-ios-hierarchy-preservation/SKILL.md) - 保留层级结构（避免拍平）

#### 🎨 组件映射类（3 个）
- [figma-ios-iconfont-mapping](./figma-ios-iconfont-mapping/SKILL.md) - iconfont → bindings/iconfont_map.json
- [figma-ios-design-token-mapping](./figma-ios-design-token-mapping/SKILL.md) - 颜色/字体 → bindings color/font map
- [figma-ios-navigation](./figma-ios-navigation/SKILL.md) - 导航栏识别与生成

#### 🏗️ 代码生成类（1 个）
- [figma-ios-uicollectionview-codegen](./figma-ios-uicollectionview-codegen/SKILL.md) - UICollectionView 完整代码生成

#### 🔗 交互模式类（1 个）
- [figma-ios-rxswift-interaction-pattern](./figma-ios-rxswift-interaction-pattern/SKILL.md) - RxSwift 交互事件模式

#### ✅ 验收质量类（2 个）
- [figma-ios-screenshot-verification](./figma-ios-screenshot-verification/SKILL.md) - 截图视觉验收
- [figma-ios-commercial-delivery](./figma-ios-commercial-delivery/SKILL.md) - 商用交付清单

#### ⚙️ 约束规范类（1 个）
- [figma-ios-minimum-deployment-12](./figma-ios-minimum-deployment-12/SKILL.md) - iOS 12 兼容性约束

---

## 二、快速问题排查（遇到问题先看这里）

### 生成代码时遇到问题 → 找对应 Skill

| 问题 | 找哪个 Skill |
|------|------------|
| 颜色/字体写错，未按 bindings map | [figma-ios-design-token-mapping](./figma-ios-design-token-mapping/SKILL.md) |
| iconfont 图标名/尺寸/颜色不对 | [figma-ios-iconfont-mapping](./figma-ios-iconfont-mapping/SKILL.md) |
| 设计师评论里改了颜色/iconfont | [figma-ios-comments-integration](./figma-ios-comments-integration/SKILL.md) |
| 层级被"拍平"，少了容器视图 | [figma-ios-hierarchy-preservation](./figma-ios-hierarchy-preservation/SKILL.md) |
| 布局用了绝对坐标/frame 不适配 | [figma-ios-snapkit-layout](./figma-ios-snapkit-layout/SKILL.md) |
| 底部按钮被 Home Indicator 遮挡 | [figma-ios-vertical-layout-safearea](./figma-ios-vertical-layout-safearea/SKILL.md) |
| 水平布局元素重叠/间距不对 | [figma-ios-horizontal-layout](./figma-ios-horizontal-layout/SKILL.md) |
| VECTOR 节点不确定是代码绘制还是下载图片 | [figma-ios-vector-vs-code](./figma-ios-vector-vs-code/SKILL.md)（数据包字段已含判断所需信息）|
| 图片下载后是空白 / 路径不对 | [figma-ios-image-assets-download](./figma-ios-image-assets-download/SKILL.md) |
| 导航栏高度/背景/按钮不对 / VC 继承基类错误 | [figma-ios-navigation](./figma-ios-navigation/SKILL.md) |
| 列表/集合用了 UITableView | [figma-ios-listview-recognition](./figma-ios-listview-recognition/SKILL.md) |
| UICollectionView 代码不完整/Cell 没有状态切换 | [figma-ios-uicollectionview-codegen](./figma-ios-uicollectionview-codegen/SKILL.md) |
| Selector/Stepper/Toggle 识别错误 | [figma-ios-standard-components](./figma-ios-standard-components/SKILL.md) |
| 组件选中态/禁用态没有生成 | [figma-ios-component-state-recognition](./figma-ios-component-state-recognition/SKILL.md) |
| 单选/多选交互逻辑不对 | [figma-ios-selection-interaction](./figma-ios-selection-interaction/SKILL.md) |
| 按钮点击事件不是 RxSwift 写法 | [figma-ios-rxswift-interaction-pattern](./figma-ios-rxswift-interaction-pattern/SKILL.md) |
| 代码用了 iOS 13+ API 崩溃 | [figma-ios-minimum-deployment-12](./figma-ios-minimum-deployment-12/SKILL.md) |
| 视觉还原度不达标 | [figma-ios-screenshot-verification](./figma-ios-screenshot-verification/SKILL.md) |
| 不知道商用代码要达到什么标准 | [figma-ios-commercial-delivery](./figma-ios-commercial-delivery/SKILL.md) |
| 生成代码不知道从哪里开始 | [figma-ios-playbook](./figma-ios-playbook/SKILL.md)（总入口）|

### 阶段 1 数据包获取（双路径自动选择）

阶段 1 由 `figma-ios-preload-data/` 这个独立项目接管，**支持两种调用方式**，agent 在执行前会自动探测仓库根（`.cursor/` 同级）有没有 `figma-ios-preload-data/` 文件夹：

| 模式 | 触发条件 | 调用方式 |
|---|---|---|
| **MODE=local** | 工作区有 `.cursor/figma-ios-preload-data/` | shell：`cd .cursor/figma-ios-preload-data && python3 -m src.cli "<url>" --platforms ios` |
| **MODE=mcp** | 工作区根没有 `figma-ios-preload-data/` | MCP 工具：`fetch_figma_design({url, platforms, ...})` |

两种模式输出的数据包结构、schema_version 完全一致，阶段 2 的 skill 不感知差异。判定逻辑写在 [figma-ios-codegen-workflow.mdc](../rules/figma-ios-codegen-workflow.mdc) §1.1。

**推荐选型**：

- **当前主仓库** / **想 debug 数据包代码** → 保留 `figma-ios-preload-data/` 在仓库根，自动走 local
- **跨项目复用** / **不想拷贝 figma-ios-preload-data/** → 删掉 `figma-ios-preload-data/`，在 `.cursor/mcp.json` 注册 `fetch_figma_design` MCP server，自动走 mcp（MCP 工具实现见 `figma-ios-preload-data/docs/MCP_INTERFACE.md`，待实现）

**MODE=local 用法**：

```bash
# 配置 token（首次）：编辑 figma-ios-preload-data/config.json，填入 figma_tokens 数组
# 然后让 agent 自动跑（或手动）：
cd .cursor/figma-ios-preload-data
python3 -m src.cli "<figma_url>" --platforms ios

# 输出目录：.cursor/figma-ios-preload-data/cache/<fileKey>/<safe_node_id>/<version_hash>/
#   ├── design.json
#   ├── index.json
#   ├── comments.json
#   ├── manifest.json
#   ├── variables.json
#   ├── screenshot.png
#   └── assets/ios/*.imageset/
```

阶段 2 各 skill 只读上述数据包，不再调任何 Figma API。

#### 数据包新增字段（v1.1，2026-04-20）

| 字段 | 位置 | 用途 | 影响的 skill |
|---|---|---|---|
| `_layout_hint.horizontal_pattern` | `design.json[node]` | 横向布局模式（symmetric/near_full_width/free） | figma-ios-horizontal-layout |
| `_layout_hint.list` | `design.json[node]` | 列表方向 + cell 模板节点 | figma-ios-listview-recognition / figma-ios-uicollectionview-codegen |
| `_layout_hint.screen_kind` | 根节点 | 设计稿机型（iphone_x/iphone_8） | figma-ios-vertical-layout-safearea |
| `_role.is_list_container` | `design.json[node]._role` | 同构子容器标记 | figma-ios-listview-recognition |
| `_role.is_sticky_top/bottom` | `design.json[node]._role` | 吸顶/吸底节点 | figma-ios-vertical-layout-safearea |
| `iconfont.rotation` | `design.json[node].iconfont` | iconfont 旋转角度（度） | figma-ios-iconfont-mapping |
| `iconfont.original_symbol` / `correction_comment_id` | 同上 | 评论修正前的旧 symbol（仅 `source=comment`） | figma-ios-iconfont-mapping / figma-ios-comments-integration |
| `summary.screen_size` | `manifest.json` | 屏幕尺寸 | figma-ios-vertical-layout-safearea |
| `index.json.by_role.list_container/sticky_top/sticky_bottom` | `index.json` | 反向索引 | 同上 |

字段全部为**新增**，不修改任何已有字段；旧 skill 不更新也不会报错，只是失去捷径。

---

## 二、Skill 架构原则

### 核心原则

**1. 单一事实来源**：同一规则只在一个 Skill 中完整定义，其他 Skill 一句话 + 链接指过去。

**2. 职责明确分离**：每个 Skill 只负责一件事，frontmatter `description` 里写清"负责什么/不负责什么"。

**3. 下游优先**：规则冲突时，更具体的 Skill（下游）优先于通用 Skill（上游）。评论优先级最高。

```
优先级: 评论 > 下游 Skill > 上游 Skill > 推断/默认值
```

### 新增 Skill 标准流程

**Step 1**：搜索确认无重复
```bash
grep -r "你的关键词" .cursor/skills/*/SKILL.md
```

**Step 2**：选择正确分类

| 分类 | 适用 |
|------|------|
| 数据消费类 | 读取数据包字段（评论/图片清单/Variables 警告等） |
| 规则转换类 | Figma 节点 → 代码逻辑判断 |
| 代码生成类 | 生成具体 Swift 代码 |
| 验收类 | 视觉比对、商用交付检查 |
| 约束规范类 | 版本限制、质量标准 |

> 数据获取类（MCP / REST / 脚本）**禁止**新增到 `.cursor/skills/`，应直接在 `figma-ios-preload-data/` 项目内扩展。

**Step 3**：创建 Skill 文件（模板）

```markdown
---
name: your-skill-name
description: >-
  简短描述（2-3 行），写清负责什么、不负责什么。
  Use when ...（英文触发场景）
---

# 标题

## 职责边界
- **负责**：XXX
- **不负责**：XXX（见 `<another-skill-name>/SKILL.md`，写成相对链接前请确认目标存在）

## ⚡ QUICK_REF（超过 200 行时必加）
...核心规则速查表...

## 规则内容
...
```

**Step 4**：更新 `figma-ios-playbook/SKILL.md`
- 在「Skill 索引」表加一行
- 如有新流程步骤，更新「推荐流程」
- 如有依赖关系，更新「依赖关系矩阵」

**Step 5**：自检清单
- [ ] 已搜索确认无重复 Skill
- [ ] frontmatter description 写清楚了（含触发场景）
- [ ] 有职责边界（负责/不负责）
- [ ] 超过 200 行的已加 QUICK_REF
- [ ] 已更新 playbook 索引表和依赖矩阵

### 弃用 Skill

如果功能被新 skill 完全取代，**直接删除目录**；如果还想留作历史参考，则在 frontmatter 首行加：
```yaml
description: >-
  DEPRECATED: 已合并至 <new-skill>。请使用 <new-skill>/SKILL.md。
```
并在正文顶部加跳转说明。

---

## 三、移植到新项目（10 分钟配置）

### 哪些 Skill 是通用的，哪些需要改

| 分组 | Skill | 需要改什么 |
|------|-------|----------|
| ✅ 不用改 | figma-ios-playbook、figma-ios-comments-integration、figma-ios-vector-vs-code、figma-ios-image-assets-download、figma-ios-hierarchy-preservation、figma-ios-snapkit-layout、figma-ios-minimum-deployment-12 | — |
| 🔧 改 bindings | figma-ios-design-token-mapping | 改 `color_map.json` / `font_map.json` |
| 🔧 改 bindings | figma-ios-iconfont-mapping | 改 `iconfont_map.json` |
| 🔧 改 bindings | figma-ios-navigation | 改 `host.json` 的 bases / navigation |

> 🆕 **集中改宿主**：企业差异已抽到 [`.cursor/bindings/`](../bindings/README.md)（及说明 [`PROJECT_BINDING`](./figma-ios-PROJECT_BINDING.md)）。**跨项目复用时优先改 bindings JSON**，skill 正文保持不动。

### 步骤

# 1. 复制 .cursor 到新项目（含 bindings + figma-ios-preload-data）
cp -r /path/to/this-repo/.cursor /path/to/new-project/.cursor

# 2. 配置 Figma Token
cp .cursor/figma-ios-preload-data/config.example.json \
   .cursor/figma-ios-preload-data/config.json
# 编辑 figma_tokens

# 3. 自检
cd .cursor/figma-ios-preload-data && python3 -m src.cli --self-check-only

# 4. 按宿主改 bindings（不要改 skill 正文）
#    见 [.cursor/bindings/README.md](../bindings/README.md)
#    或：cp .cursor/bindings/examples/mk/*.json .cursor/bindings/
```

**复用率**：
- 同项目新设计稿：100%，无需改配置
- 新项目（同技术栈 UIKit+Swift）：改 `bindings/*.json` 即可（约 10 分钟）
- 新项目（不同布局库/iconfont）：改 bindings + 可选调 `host.layout_engine` / `interaction`（约 20 分钟）

---

## 四、当前 Skill 体系快照

> 更新时间：2026-04-09

**技术栈限定**：Swift + UIKit（禁 SwiftUI，OC 不推荐）

**有效 Skill 总数**：21 个（数据获取已迁移到 figma-ios-preload-data/）

| 分类 | Skill |
|------|-------|
| 数据消费 | figma-ios-comments-integration、figma-ios-image-assets-download、figma-ios-variables-detection |
| 规则转换 | figma-ios-to-code-conventions、figma-ios-hierarchy-preservation、figma-ios-listview-recognition、figma-ios-component-state-recognition、figma-ios-standard-components、figma-ios-selection-interaction、figma-ios-vector-vs-code、figma-ios-iconfont-mapping、figma-ios-vertical-layout-safearea |
| 代码生成 | figma-ios-navigation、figma-ios-snapkit-layout、figma-ios-horizontal-layout、figma-ios-design-token-mapping、figma-ios-rxswift-interaction-pattern、figma-ios-uicollectionview-codegen |
| 验收 | figma-ios-screenshot-verification、figma-ios-commercial-delivery |
| 约束规范 | figma-ios-minimum-deployment-12 |
| 总入口 | figma-ios-playbook |

---

## 四 · 半、Phase 1 单测规范（figma-ios-preload-data）

> 为什么写在这里：Phase 1 是数据合约的源头，任何字段变更都会同时影响所有 Phase 2 skill。
> 单测是**唯一**能在不跑真实 Figma 链接的前提下保住合约的手段。

### 1. 单测分层

| 层级 | 目录 | 用途 | 网络依赖 |
|------|------|------|---------|
| **单元测试** | `figma-ios-preload-data/tests/test_<module>.py` | 保护单个模块行为不退化 | ❌ 无 |
| **冒烟/契约测试** | `figma-ios-preload-data/tests/test_data_package_smoke.py` | 用真实缓存数据包验证整体合约 | ❌ 无（用本地缓存） |
| **集成测试** | 暂未引入 | 真实 token + 真实 URL → 完整 pipeline | ✅ 有（手工触发） |

### 2. 当前覆盖状况（2026-04-20）

✅ 已覆盖：
- `fetch/url_parser.py` → `tests/test_url_parser.py`
- `match/comment_parser.py` → `tests/test_comment_parser.py`
- `match/comment_matcher.py` → `tests/test_comment_matcher.py`
- `normalize/hint_tagger.py` → `tests/test_hint_tagger.py`
- `normalize/iconfont_detector.py` → `tests/test_iconfont_detector.py`
- 端到端契约 → `tests/test_data_package_smoke.py`

🟡 待补（迭代时按需）：
- `normalize/flattener.py`：节点扁平化、`is_export_asset`、`iconfont.rotation` 解析
- `normalize/index_builder.py`：`by_role` / `by_type` / `tree` 索引完备性（**无** `by_name_pattern`）
- `assets/downloader.py`：manifest 产出格式（关键：`items` key 必须是 `node_id`）
- `cache/store.py`：LRU 淘汰策略

### 3. 写新单测的强制规则

任何**新增/修改 Phase 1 的算法逻辑**必须：

1. **零网络依赖**：用 mock 节点字典即可，不要联 Figma API；端到端测试用本地缓存。
2. **正反两边都覆盖**：
   - 正向：典型输入 → 期望输出
   - 反向：边界（空、单候选、超大）+ 易误识别（如 3 个不同 component 的导航栏 ≠ 列表）
3. **standalone runnable**：每个测试文件末尾加 `_run_all()` + `if __name__ == "__main__":`，不依赖 pytest 也能跑。
4. **数据合约字段**：任何向 `design.json`/`manifest.json` 加字段的改动，必须同步到 `test_data_package_smoke.py`。

### 4. 跑测试

```bash
cd .cursor/figma-ios-preload-data

# 单文件
python tests/test_url_parser.py
python tests/test_comment_parser.py
python tests/test_comment_matcher.py
python tests/test_hint_tagger.py
python tests/test_iconfont_detector.py
python tests/test_data_package_smoke.py

# 全部（需要 pytest，可选）
pytest tests/ -v
```

### 5. 何时必须加测试 vs 可以跳过

| 改动类型 | 是否必须加测试 |
|---------|--------------|
| `src/match/`、`src/normalize/` 算法改动 | ✅ 必须 |
| 数据包字段 schema 变更（`design.json` / `manifest.json` / `index.json`） | ✅ 必须更新 smoke 测 |
| `src/cache/` 淘汰/命中策略 | ✅ 必须 |
| `src/fetch/` URL 解析、token 池调度 | ✅ 必须 |
| `src/assets/` 下载与打包 | ✅ 必须验证 manifest 字段 |
| 仅文档更新、注释、配置默认值 | ❌ 可跳过 |
| 仅日志输出/格式调整 | ❌ 可跳过 |

> ⚠️ 添加新字段时：单测里要明确声明这是新合约，并同步在 `figma-ios-codegen-workflow.mdc` 的 schema_version 检查里 bump 版本。

---

## 五、后续优化方向（待评估）

> 以下内容基于业界 Figma→iOS 最佳实践调研（2026-04），记录当前体系的缺口和潜在改进方向。
> **不是当前任务**，供下次迭代参考。

### 🔴 P0：影响最大，完全缺失

#### 1. Figma Variables → 语义色 / Dark Mode（新增 Skill）

**背景**：Figma Variables（2023 发布）支持多 Mode（Light/Dark/Brand），每个变量有语义名称（`bg-primary`、`text-secondary`），通过 `get_variable_defs` 可以拿到所有模式下的解析值。

**当前缺口**：`figma-ios-design-token-mapping` 只做 RGB → bindings 静态 map，没有处理 Figma Variables 多 Mode 差异的流程。如果设计师用了 Variables 做暗色模式，Agent 会生成错误的单色代码。

**建议**：新增 `figma-variables-tokens` Skill，专门处理：
- `get_variable_defs` 返回的 mode 数据结构解析
- Light/Dark 两套值 → `UIColor(dynamicProvider:)` 生成逻辑
- 语义色 token 名称（`bg-primary`）→ map value 或 `UIColor` 的映射优先级

**参考工具**：ExFig（CLI，导出 Color Sets + light/dark variant）、SwiftTokenGen（Figma Variables → Swift 类型安全颜色代码）

---

#### 2. Figma Code Connect — 已有组件复用检测（新增 Skill 或 Playbook 流程步骤）

**背景**：Figma MCP 支持 `get_code_connect_*` 工具，可以查询某个 Figma 组件是否已经映射到代码里的具体类/函数。

**当前缺口**：没有任何流程要求 Agent 在生成代码前先查询 Code Connect，导致已实现的组件被重复编写。

**建议**：在 Playbook 阶段 3 代码生成前增加"查询 Code Connect"步骤：
```
get_code_connect(fileKey, nodeId) 
→ 有映射 → 直接使用已有组件类
→ 无映射 → 按正常流程生成
```

**前提**：需要设计师或开发在 Figma 里注册 Code Connect 映射（`@FigmaComponent`、`@FigmaEnum` 等装饰器）。如果项目没有注册，此步骤直接跳过。

---

### 🟠 P1：有价值，完全缺失

#### 3. 无障碍属性自动生成（新增 Skill）⚠️

**背景**：Apple HIG 要求应用支持 VoiceOver，`UIAccessibility` 属性应从 Figma 层信息自动推断而非人工补充。

**当前缺口**：生成的代码没有任何 `accessibilityLabel`、`accessibilityTraits`、`accessibilityIdentifier` 输出。

**⚠️ 重要**：`figma-ios-commercial-delivery` 的第 8 条已修正，明确说明"当前未实现，需人工补充"。如项目有严格的无障碍要求，此功能缺失会导致交付物不满足商用标准。

**建议规则**（可新增 `figma-accessibility` Skill）：

| Figma 节点 | 推断规则 | 生成代码 |
|-----------|---------|---------|
| 含文字的按钮 | 取文字内容 | `button.accessibilityLabel = "提交"` |
| 纯图片/iconfont | 取父节点语义名 | `imageView.accessibilityLabel = "返回"` |
| 装饰性背景图 | 无语义 | `imageView.isAccessibilityElement = false` |
| 自定义控件 | 按类型推断 traits | `.accessibilityTraits = [.button]` |
| 输入框 | 取 placeholder | `.accessibilityHint = "请输入手机号"` |

---

#### 4. 动画 / 过渡效果识别（新增 Skill）

**背景**：设计师在 Figma 里可以标注 Smart Animate、Dissolve、Slide 等过渡，携带 timing、easing、duration 信息。

**当前缺口**：Skill 体系完全忽略动画信息，遇到有过渡设计的稿子只生成静态代码。

**建议**：即使不做完整实现，也应识别并在代码中留 TODO（归类为阶段 2，因为动画是视觉层的事，不需要接口文档）：
```swift
// TODO(阶段2): Figma Smart Animate - duration: 0.3s, easing: ease-out
// 建议使用 UIViewPropertyAnimator(duration: 0.3, curve: .easeOut)
```

**参考工具**：MotionExport（Figma 插件，支持导出 UIKit 动画代码，支持 spring physics）

---

#### 5. 页面级状态识别（空/错误/加载）（补充到现有 Skill）

**背景**：设计师通常会在 Figma 里设计多个 Frame 变体：正常态、空状态（`empty state`）、错误态（`error state`）、加载态（`loading/skeleton`）。

**当前缺口**：`figma-ios-component-state-recognition` 只处理了组件级的选中/未选中状态，没有识别页面级状态变体。

**建议**：可在 `figma-ios-listview-recognition` 或新建 `figma-page-state-recognition` Skill 里增加识别逻辑：
```
节点名含 empty/空状态/error/错误/加载/skeleton
→ 生成 enum PageState { case loading, empty, error, content }
→ 生成对应的 showState(_ state: PageState) 方法
```

---

### 🟡 P2：有价值，可视情况补充

#### 6. Dynamic Type 支持

Apple 要求：所有 `UILabel`、`UITextField`、`UITextView` 都应设置 `adjustsFontForContentSizeCategory = true`，字体用 `UIFont.preferredFont(forTextStyle:)` 而非固定 `mk_f*`。

**当前缺口**：`figma-ios-design-token-mapping` 只做静态字号映射，没有 Dynamic Type 策略。

**建议**：在 `figma-ios-design-token-mapping` 中补充"何时用 Dynamic Type vs 何时用固定字号"的判断规则（例如正文 label 应适配，图标/数字类 label 可固定）。

---

#### 7. 设计增量更新策略（设计改版 Diff）

**现状**：设计稿更新时，只能完整重新生成代码，无法 merge 回已有代码。这是所有 Figma→Code 工具的通病。

**建议方向**：为已生成的代码添加 Figma 节点 ID 注释（`// Figma: 1:280`），后续可用 ID 追踪哪些节点发生了变化，实现局部更新。当前 `figma-ios-commercial-delivery` 已要求加节点注释，可基于此扩展 diff 流程。

---

#### 8. 视觉回归自动化测试

**现状**：Phase 4 视觉验收是 AI 主观比对，无量化指标。

**建议**：引入 `iOSSnapshotTestCase` 自动截图 + pixel-level diff，作为 CI 门禁与 Figma 设计稿截图做对比，结果可量化。

---

## 六、本轮已完成（2026-04-22）

把 LLM 本来做不稳的「机械活」下沉到脚本层，LLM 只剩「生成代码 + 带 `// Figma node:` 注释」的语义活。

### ✅ iconfont host binding 预计算（历史；阶段 1 已不再写入）

阶段 1 **不再**往 `design.json` 写 `lib_hint` / `objc_property` / `font_call`。阶段 2 只查 `.cursor/bindings/iconfont_map.json`（当前示例为 `MKIconFont`）。

维护 map 时可用 `iconfont_detector.iconfont_host_binding` 生成草稿字段：

| 字段 | 含义 | 示例 |
|---|---|---|
| `lib_hint` | 目标字体库 | `"MK"` |
| `objc_property` | 属性名 | `"mk_icon_arrow_right_16"` |
| `font_call` | Swift 字号调用 | `"MKIconFont.iconFont(withSize: 24)"` |

- 规则源点：`figma-ios-preload-data/src/normalize/iconfont_detector.py::iconfont_host_binding`
- 单测：`tests/test_iconfont_detector.py::test_host_binding`
- LLM 侧：`figma-ios-iconfont-mapping/SKILL.md` — 查 `iconfont_map.json`，禁止臆造属性名

### ✅ 两套对账工具 CLI 化

从 `.mdc` 里的 heredoc 脚本 → 独立 CLI（曾用于内部 driver；**本开源包不附带**）：

- audit 对账 — 高风险字段（opacity / gradient / list_container / letter_spacing / effects / export_asset_with_semantic_children）
- coverage 对账 — `design.json` 应实现节点 vs 代码 `// Figma node:` 注释覆盖率

阶段 2 结束后请人工或自备脚本对照 `audit.json` / 节点注释做对账。

### ✅ 切图与鉴权提示（内部 driver 能力，本包不附带）

- Phase 2 前可将 `data_dir/assets/ios/*.imageset` 拷到 `output_dir/Assets.xcassets/`
- 无 Figma / Cursor 鉴权源时应显著提示，避免静默卡住

### ✅ 文档同步

- `figma-ios-preload-data/docs/DATA_PACKAGE_SCHEMA.md`：`iconfont.*` 新字段说明
- `.cursor/rules/figma-ios-codegen-workflow.mdc` §2.0：对账流程
- `.cursor/skills/figma-ios-commercial-delivery/SKILL.md`：0.1/0.2 节对账要求

### ✅ 类名前缀（class_prefix）

新增业务类命名规则，避免各次产物风格漂移，跨项目可 1 行切换：

- **默认前缀**：读 `host.json` 的 `class_prefix` / `class_prefix_fallback`（vanilla 默认 `App`）
- **应用范围**：所有新建顶层 `class` / `struct` / `enum` / `protocol` / `actor`
- **豁免**：`extension` / 引用 `host.bases` 或 map value 中已有类型 / `private`、`fileprivate` 文件内辅助类型
- **消费优先级（4 级）**：
  1. **用户消息显式声明**（如「前缀 App」/「prefix: Foo」），由 agent 在读 workflow 时抓取
  2. CLI `--class-prefix Xyz`（若使用外部 driver）
  3. `host.json` 的 `class_prefix`（非空）
  4. `host.json` 的 `class_prefix_fallback`
- **落地点**：
  - 声明源：`bindings/host.json` + `figma-ios-PROJECT_BINDING.md §0`
  - skill 同步：`figma-ios-playbook` / `figma-ios-commercial-delivery` / `figma-ios-uicollectionview-codegen` / `figma-ios-codegen-workflow.mdc` 的 `XxxVC` 占位均改为 `<P>XxxVC`
  - 交付前自查命名前缀

---

## 七、后续待优化（本轮识别但暂未实施）

> 以下是做本轮高收益项时旁落的次要改进点，单独做 ROI 不够高，但累积起来值得统一整理。

### A. 预算字段再扩一批（延续 iconfont host binding 思路）

现阶段 LLM 仍在做几类"规则明确但易错"的字符串拼接，都可以搬到 Phase 1 预算：

1. **颜色 → token 预查表（可选）**：`design.json[node].fills` 多一层 `token_hint`（来自 color_map 命中 key），由 Phase 1 或预处理器执行一次，避免 LLM 每次对表
2. **字体 → token 预查表（可选）**：同上，`text.font` 多一层 `token_hint`
3. **切图节点 → Swift asset ref 字符串（未实现）**：设想在 `export.is_export_asset=true` 节点加 `asset_ref: "UIImage(named: \"…\")"`。**当前未写入数据包**；阶段 2 仍查 `assets/ios/manifest.json` 的 `asset_name`。
4. **Navigation / TabBar 命中结果**：`figma-ios-navigation` 的识别规则落成 `_role.is_navigation_bar` / `is_tab_bar` + 推荐继承链

每加一个都要配套：`normalize/*` 新函数 + 单测 + smoke 测断言 + 相关 SKILL 更新"直接读字段，别再算"。

### B. 对账工具继续扩（延续 audit_check / coverage_check 思路）

`tools/` 目录再加几个脚本，driver 都自动跑：

1. **`assets_check.py`** — 校验 `UIImage(named:)` 引用的 asset 都在 `Assets.xcassets/` 实际存在；反向校验 imageset 都被引用（无用切图警告）
2. **`iconfont_check.py`** — 校验代码里 `MKIconFont.shared().mk_*`（或 map value）都能在 `iconfont_map.json` / 数据包 `symbol` 对上；反之 audit 里所有 iconfont 节点都有对应调用
3. **`token_check.py`** — 校验没有裸 `UIColor(red:...)` / `UIFont(name:)`（除非注释里明确写了豁免理由；应走 color/font_map）
4. **`lint_check.py`** — 跑 `swiftformat --lint` / `swiftlint`（如宿主装了），把 style 违反项也列入 `_lint_report.md`

每个脚本都走"Markdown 报告 + 退出码 0/1/2"的统一 shape，方便后续接 MCP server / CI。

### C. Phase 2 prompt 瘦身

现在 prompt 已经暗示了"切图已拷、iconfont 已预算、对账脚本会跑"，但 `.cursor/skills/` 里仍有很多段是给"LLM 自己做对账"准备的教材。可以：

1. 检视所有 `SKILL.md`，把「自检脚本」段全部替换为指向 `tools/*.py` 的一行引用
2. `figma-ios-commercial-delivery` §0.1 / §0.2 的长流程可以瘦成 1 段："相信 driver 的 `_audit_report.md` / `_coverage_report.md`，红线项必修"
3. 评估 token 节省效果（目标：单次 Phase 2 prompt 再砍 15-20%）

### D. driver 体验

1. **缓存命中提示**：现在 Phase 1 命中缓存时只打了 `from_cache: true`，但 LLM 生成的 Swift 代码是否也该缓存？可以按 `(data_dir, model, prompt_hash)` 做一层磁盘缓存，跨次重跑直接返回同一份产物
2. **增量模式**：设计稿改了几个节点 → 只重新生成这几个对应的 view，而非整屏重写。需要配合 `coverage_check.py` 的节点级对账做反向索引
3. **多平台**：当前只支持 iOS，如加 Android / HarmonyOS，driver 需要 `--platforms` 参数传给 Phase 1，Phase 2 按平台挑 `.cursor/skills/<platform>-*` 子集加载

### E. class_prefix 从 Pod 上下文自动推断（方案 B）

当前 `class_prefix` 走方案 A：显式 CLI 参数 / `host.json` / `class_prefix_fallback`（默认 `App`）。

下一步可以加"方案 B · 基于 `--output-dir` / Pod 环境自动推断"：

1. driver 识别 `--output-dir` 路径里的模块目录特征（如 `.../FooKit/...` → 提 `Foo`）
2. 识别宿主工程根的 Podspec / 模块名推断
3. 识别 `--output-dir` 同级已存在的 Swift 文件里出现频率最高的类前缀

三者合并优先级低于 `--class-prefix` 和 `host.json`，只在两者都缺时兜底覆盖 `class_prefix_fallback`。

**前置条件**：先在多个真实模块上跑几次，收集命名样本确认规则可靠，再加这层自动推断。**不要**在样本不足时提前实现——误判比默认 `App` 更糟。

---

### F. 数据包 schema 演进纪律

每次给 `design.json` / `manifest.json` 加字段时都走一遍：

1. `normalize/*` 或 `pipeline.py` 写入
2. `tests/test_data_package_smoke.py` 加断言
3. `docs/DATA_PACKAGE_SCHEMA.md` 更新
4. 相关 `.cursor/skills/*/SKILL.md` 更新「直接读字段」的指令
5. **必要时 bump `schema_version`**（workflow §2.2 有强校验，bump 时必须同步改 `SUPPORTED_SCHEMA_VERSION`）

本轮给 iconfont 加 3 个字段是向后兼容的增量，没 bump schema_version；但如果以后改 `fills` / `font` 的结构形状，必须 bump 并清老缓存（`cache/<file_key>/...` 需全清）。

---










---
# 未来规划，暂时不实现

#### 1. 数据格式标准化（借鉴去哪儿网 D2C）

**现状**：`node_data_complete.json` 中颜色、字体、透明度等字段格式冗长，包含 `data_source` 嵌套结构，影响文件大小和 AI 理解效率。

**问题示例**：
```json
"text_color": {
  "value": "rgba(215,215,215,1.0)",
  "data_source": "rest_api"
}
```

**优化目标**（参考去哪儿网 D2C 方案）：
1. **颜色格式标准化**：`rgba(215,215,215,1.0)` → `#D7D7D7`（完全不透明时转为十六进制）
2. **字体格式标准化**：`HYYaKuHei:85J` → `{family: "HYYaKuHei", weight: "Bold"}`（解析 Figma 字重后缀）
3. **透明度扁平化**：`{"value": 0.2, "data_source": "..."}` → `0.2`
4. **data_source 集中管理**：从各字段中提取，统一存放到节点的 `_data_sources` 字典

**预期收益**：
- 文件大小减少 ~20%
- AI 更易理解（统一格式）
- 保留可追溯性（data_source 集中管理，不丢失）

**实施步骤**：
1. 在 `merge_figma_data.py` 之后增加 `optimize_node_format.py` 脚本
2. 生成 `node_data_optimized.json`（供 AI 代码生成使用）
3. 保留 `node_data_complete.json`（作为原始数据备份）

**注意事项**：
- ⚠️ **不删除任何字段**（如 `export_settings`、`rotation`、`relative_to_parent` 等都有实际用途）
- ⚠️ **不新增嵌套结构**（保持数据扁平）
- ✅ 只做格式转换，不改变数据语义

---

#### 2. 代码组件化拆分（借鉴去哪儿网 D2C）

**现状**：AI 生成的代码通常是单个大 `ViewController`（200+ 行），所有 UI 和逻辑混在一起，难以维护和复用。

**问题示例**：
```swift
class AppFillOrderRequirementViewController: UIViewController {
    // 100+ 个 UI 属性混在一起
    let backgroundView = UIView()
    let titleLabel = UILabel()
    let subtitleLabel = UILabel()
    let tableView = UITableView()
    // ... 还有 50+ 个 view
    
    override func viewDidLoad() {
        // 300+ 行的初始化代码
    }
}
```

**优化目标**（参考去哪儿网"按功能边界拆分"方案）：
1. **按功能边界拆分独立组件**：
   - 导航栏 → `NavigationView`
   - 表单区域 → `FormView`
   - 列表区域 → `ListView`（或 `UICollectionView`）
   - 底部按钮 → `BottomActionView`

2. **数据与 UI 解耦**：
   - 创建独立的 `ViewModel`
   - UI 组件只负责显示，不包含业务逻辑
   - 示例：`RequirementListView` + `RequirementViewModel`

3. **组件命名规范**：
   - `<功能>View` (如 `OrderHeaderView`)
   - `<功能>Cell` (如 `RequirementCell`)

**优化后示例**：
```swift
// ViewController 变简洁
class AppFillOrderRequirementViewController: UIViewController {
    let headerView = OrderHeaderView()        // 独立组件（可复用）
    let requirementListView = RequirementListView()  // 独立组件（可复用）
    let bottomActionView = BottomActionView() // 独立组件（可复用）
    
    override func viewDidLoad() {
        super.viewDidLoad()
        setupViews()  // 只负责组装
        setupBindings()  // 只负责事件绑定
    }
}

// 独立组件（可在其他页面复用）
class OrderHeaderView: UIView {
    let titleLabel = UILabel()
    let statusLabel = UILabel()
    
    func configure(with model: OrderHeaderModel) {
        titleLabel.text = model.title
        statusLabel.text = model.status
    }
}
```

**预期收益**：
- ✅ 组件可复用（其他页面也能用 `OrderHeaderView`）
- ✅ 代码可维护性大幅提升（200 行 ViewController → 50 行 ViewController + 多个 30 行组件）
- ✅ 符合 iOS 最佳实践（单一职责原则）

**实施步骤**：
1. 在 `figma-ios-codegen-workflow.mdc` 或 `.cursor/templates/ios_uikit_codegen.xml` 中添加组件化拆分指令
2. AI 识别可复用的模块（如导航栏、列表项、底部按钮等）
3. 自动拆分为独立的 `UIView` 子类，并生成对应的 `Model`

**拆分触发条件**：
- ViewController 代码超过 200 行
- 页面包含明显的功能模块（如 Header + List + Footer）
- 存在可复用的 UI 组件（如多个页面都有相似的导航栏）

**Prompt 模板示例**：
```xml
<component_splitting_rules>
当生成的 ViewController 超过 200 行时，必须拆分为独立组件：

1. 识别功能边界：
   - 顶部区域（导航栏、标题）→ HeaderView
   - 中间内容区域 → ContentView / ListView
   - 底部操作区域 → BottomActionView

2. 组件命名规范：
   - <页面名><功能>View (如 OrderHeaderView)
   - <页面名><功能>Cell (如 OrderRequirementCell)

3. 数据与 UI 解耦：
   - 每个组件有对应的 Model (如 OrderHeaderModel)
   - 组件通过 configure(with:) 方法接收数据

示例输出结构：
- FillOrderRequirementViewController.swift (50 行，只负责组装)
- OrderHeaderView.swift (30 行，可复用的头部组件)
- RequirementListView.swift (40 行，可复用的列表组件)
- BottomActionView.swift (30 行，可复用的底部按钮)
- OrderHeaderModel.swift (10 行，数据模型)
</component_splitting_rules>
```

**参考思路**：
- 去哪儿网 D2C 架构："按功能边界拆分 + 数据与 UI 解耦"

---









----- 用户主动添加的，不可以删除，一些关键的点
- 1、如果编组多层嵌套，那么相对位置关系计算是不是正确
- 2、如果是弹窗，弹窗底部的图片，是演示用的，不会参与代码生成，弹窗本身也需要用户主动添加到指定的类中
- 3、未来需要支持： label 的最大字数，可以通过评论来识别。或者label的文案写明了最多几个字。
- 4、动态图，如果编组名是动图，或动态图，则需要使用动图组件，否则默认是静态图。
- 5、跑马灯标准组件的支持
- 6、老的skill冲突删除
-----