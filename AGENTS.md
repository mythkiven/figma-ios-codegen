# Project Agent Rules

> 本文件是**跨客户端**的 Agent 入口（Cursor / Claude Code / Codex / 其他读 `AGENTS.md` 的工具）。  
> Cursor 另有 alwaysApply 规则：`.cursor/rules/figma-ios-codegen-workflow.mdc`（细节以 mdc 为准；本文与之对齐）。  
> 新增 / 删除 / 重命名 `.cursor/rules/*.mdc` 时，必须同步更新本文件。

## 必读规则文件

| 文件 | 适用场景 |
|------|----------|
| `.cursor/rules/figma-ios-codegen-workflow.mdc` | 用户给出 Figma 链接并要求转/生成 iOS 代码时：**强制**按该 workflow 执行 |

详细 skill 目录：`.cursor/skills/`（按 mdc §2.2 依赖顺序按需加载）。  
宿主定制：`.cursor/bindings/`（权威说明见 [`bindings/README.md`](.cursor/bindings/README.md)）。  
当前示例前缀 **MK**（`MKUIStyle` / `MKIconFont` / `MKBase*`）；换宿主只改 JSON，不改 skill。

---

## 何时启用本流程

**同时**满足才启用：

1. 提到 `figma` 或给出 `figma.com/...` 链接  
2. 表达「转/生成代码」意图（如 figma → iOS / 根据设计稿生成 Swift）

不触发：只问 Figma 用法、或「写个登录页」但未提 Figma。

当前只支持 **iOS Swift（UIKit）**。

---

## 铁律（最高优先级）

1. **先数据包，后写码**  
   - 没有成功的 `{data_dir}/manifest.json` → **禁止**进入阶段 2 写 Swift。  
   - 用户若已提供现成 `data_dir`，可跳过重新拉取，但仍须校验 `manifest.json` 存在且 `schema_version` 匹配。

2. **阶段 2 唯一数据源**  
   - 只读数据包内文件（见下表）。  
   - **禁止**再调 Figma REST / 任意 Figma MCP 拉节点。

3. **全量还原**  
   - `design.json` 中应实现的节点必须全部生成（跳过规则见 `figma-ios-to-code-conventions`）。  
   - 禁止「先主体后细节」式渐进交付；未完成须按 mdc「未完成处置模板」开头声明并列出缺失节点 ID。

4. **TODO 格式**（仅允许）  
   - `// TODO(阶段3): ...` — 业务 / 接口 / 真实数据  
   - `// TODO(阶段2): ...` — 本轮未决（如 map 未命中）  
   - 禁止裸 `// TODO:` / `FIXME`

5. **不要改预解析器源码「自愈」**  
   - CLI 报错先：`cd .cursor/figma-ios-preload-data && python3 -m src.cli --self-check-only`  
   - 禁止用 LLM 重写 `.cursor/figma-ios-preload-data/src/**`

---

## 三阶段分工

| 阶段 | 做什么 | 谁做 |
|------|--------|------|
| **1** | Figma URL → 规范化数据包（零 LLM） | 本地 CLI（或可选 MCP） |
| **2** | 数据包 → **基础 UI** Swift（mock + TODO） | Agent + `.cursor/skills` |
| **3** | PRD + 接口 → 商用业务代码 | **不在本仓库流程内** |
| **4** | 节点覆盖率对账 + 截图视觉验收 | Agent（阶段 2 之后强制） |

一句话：阶段 1 出事实；阶段 2 出能跑的 UI；阶段 3 换数据层。

---

## 阶段 1：生成数据包（强制第一步）

### 1. 路径探测

```bash
WORKSPACE_ROOT="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"

if [ -n "$FIGMA_DATA_MCP_DIR" ] && [ -f "$FIGMA_DATA_MCP_DIR/src/cli.py" ]; then
    DATA_MCP_DIR="$FIGMA_DATA_MCP_DIR"
elif [ -f "$WORKSPACE_ROOT/.cursor/figma-ios-preload-data/src/cli.py" ]; then
    DATA_MCP_DIR="$WORKSPACE_ROOT/.cursor/figma-ios-preload-data"
elif [ -f "$WORKSPACE_ROOT/figma-ios-preload-data/src/cli.py" ]; then
    DATA_MCP_DIR="$WORKSPACE_ROOT/figma-ios-preload-data"
fi

# 有 DATA_MCP_DIR → MODE=local；否则 MODE=mcp（需已配置 fetch_figma_design）
```

### 2. 执行

**MODE=local（本仓默认）：**

```bash
# 首次：cp config.example.json → config.json，填入 figma_tokens
cd "$DATA_MCP_DIR"
python3 -m src.cli "<figma_url>" --platforms ios
```

**MODE=mcp：** 仅当已自建并注册 `fetch_figma_design` 时使用（本仓**不附带** MCP server；契约见 `.cursor/figma-ios-preload-data/docs/MCP_INTERFACE.md`）。  
未安装预解析器且无 MCP 时：**停止并提示用户安装本仓 preload**，禁止降级为手写调 Figma API。

### 3. 成功判据

- 输出中有 `data_dir`  
- `{data_dir}/manifest.json` 存在  
- 失败 → **禁止**进入阶段 2（错误处置见 mdc §1.4）

---

## 阶段 2：读包生成基础 UI

### 数据包文件（唯一来源）

| 信息 | 路径 |
|------|------|
| 高风险清单（**必读**） | `{data_dir}/audit.json` |
| 节点 | `{data_dir}/design.json` |
| 索引 / 树 | `{data_dir}/index.json` |
| 评论 | `{data_dir}/comments.json` |
| 切图 | `{data_dir}/assets/ios/manifest.json` |
| 警告 / 摘要 | `{data_dir}/manifest.json` |
| 截图 | `{data_dir}/screenshot.png` |

`schema_version` 须为 `1.0.0`；不一致则**停止**，不要静默适配。

### 推荐顺序

1. `manifest.json`（版本 + warnings）  
2. `audit.json`（逐条按 `must_use` / `must_apply` 落地）  
3. `index.json` → 按需 `design.json` / `comments.json`  
4. 读 `.cursor/bindings/host.json` + `*_map.json`  
5. 按 skill 依赖生成 Swift（见 mdc §2.2 / playbook）  
6. 对照 `audit.json` 对账  
7. 进入阶段 4

### 宿主与前缀

- VC 基类：`host.bases.view_controller`（生成前探测 `open` / `public` / internal）  
- 类前缀 `<P>`：用户声明 → driver → `host.class_prefix` → `class_prefix_fallback`  
- 颜色 / 字体 / iconfont：查 bindings map（示例如 `MKUIStyle.mk_*` / `MKIconFont.shared().mk_*`）；未命中用 fallback（UIKit）  
- **不要**强制 `import` 宿主 SDK；`@objcMembers` 仅当 `host.base_is_objc` 或用户要求

### Skill 入口（按需）

- 总览：`.cursor/skills/figma-ios-playbook/SKILL.md`  
- 交付底线：`.cursor/skills/figma-ios-commercial-delivery/SKILL.md`  
- 颜色字体：`.cursor/skills/figma-ios-design-token-mapping/SKILL.md`  
- 其余见 mdc §2.2 树状列表

---

## 阶段 4：验收（强制）

1. **节点覆盖率**先于视觉比对；< 100% 且无豁免 → 回阶段 2 补齐  
2. 用 `{data_dir}/screenshot.png` 做视觉比对（`figma-ios-screenshot-verification`）  
3. 输出覆盖率报告 + 视觉还原报告  

用户写「无需比对」只豁免视觉，**不豁免**覆盖率对账。

---

## 验收清单（摘要）

- [ ] 阶段 1：`data_dir` + `manifest.json` 就绪  
- [ ] 阶段 2：继承 host 基类；色/字/icon 走 bindings；相对布局；节点可追溯 `// Figma node: ...`  
- [ ] `audit.json` 条目已对账  
- [ ] 阶段 4：覆盖率 100%（或合法豁免）+ 视觉报告  
- [ ] 无裸 `TODO:`；业务缺口均为 `TODO(阶段3)`

---

## 与 Cursor mdc 的关系

| 客户端 | 如何加载本流程 |
|--------|----------------|
| **Cursor** | alwaysApply：`.cursor/rules/figma-ios-codegen-workflow.mdc`；建议同时遵守本 `AGENTS.md` |
| **Claude Code** | 读根目录 `CLAUDE.md`（`@AGENTS.md`） |
| **Codex / 其他** | 读根目录 `AGENTS.md` |

冲突时：以 **全量还原 / 先数据包后写码 / 唯一数据源** 三条铁律为准；细则以 mdc 正文为准。
