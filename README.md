# GithubDesktop-Chinese-Language-Tool — GitHub Desktop 一键汉化

**不用等汉化包更新，不依赖任何第三方汉化项目。** 官方 GitHub Desktop 任何版本发布当天即可汉化：脚本自动探测安装路径，用自主维护的翻译词典对新版 bundle 做指纹精准替换。

## 一键命令

```bash
./ghd-zh.zsh            # 在仓库目录内
# 或任意位置用绝对路径调用
```

自动完成：探测安装路径 → 读版本 → 备份原版 → 词典应用 → 语法校验（失败自动还原保底）→ 完成后 Cmd+Q 重开 GitHub Desktop 生效。

## 全部命令

| 命令 | 作用 |
|---|---|
| `ghd-zh.zsh` | 一键汉化（自动探测路径） |
| `ghd-zh.zsh --app "/路径/GitHub Desktop.app"` | 指定自定义安装路径 |
| `ghd-zh.zsh --restore` | 还原英文原版 |
| `ghd-zh.zsh --status` | 查看版本/备份/词典状态 |
| `ghd-zh.zsh --rebase` | 官方升级后增量登记新版指纹（多版本并存+归档死条目+出待翻清单） |

## 路径探测（定稿两项，无兜底）

1. `~/Applications/GitHub Desktop.app`（默认）
2. `/Volumes/XYH/Applications/GitHub Desktop.app`（自定义）

两处都找不到直接退出，其他安装位置用 `--app` 显式指定。

## 原理

GitHub Desktop 的 UI 文案全部内联在编译产物 `Contents/Resources/app/main.js`（主进程/菜单）与 `renderer.js`（渲染进程 React UI）中。

- **apply.py** — 应用器：把词典应用到任意版本的 main.js/renderer.js。每条翻译带「上下文指纹」（出现位置 ±56 字节），指纹优先匹配，短词必须指纹命中（防止误伤 keytar 等库代码），长句唯一出现兜底；替换后 `node --check` 语法校验，失败自动中止不落盘
- **extract_ui.py / extract_dict.py** — 提取器：扫描官方 bundle 提取 UI 文案候选（上下文标记 + 自然语言识别），人工甄别翻译后入词典；也可 diff 任意两份产物自动扩充
- **ghd-zh.zsh** — 主入口（见上）

## 为什么跨版本安全

- bundle 每版重排，直接替换旧版汉化包会结构错配（可能打不开）
- 本工具按**字面量+上下文指纹**定位，版本重排不影响；实测 3.6.6 提取的映射在 3.6.9 上 98% 命中
- 幂等设计：每次从备份的原版重新汉化，重复执行结果一致

## 官方更新后的流程（多版本指纹增量登记）

```
GitHub Desktop 升级到新版本
→ ghd-zh.zsh --rebase     # 以新版原版为基线增量重整词典:
                          #   新版指纹带版本标记追加, 旧版指纹原样保留 /
                          #   失踪条目标记 stale(occ 保留不清) /
                          #   连续2版未命中自动归档 dict-archive.json /
                          #   输出待翻清单 ~/.ghd-zh/pending-<版本>.txt
→ 翻译待翻清单入词典      # 清单是候选(含库断言噪声), 人工/AI 甄别后入 dict.json
→ ghd-zh.zsh              # 一键汉化
```

**多版本并存**：词典 occ 指纹数组按版本追加（单词条上限 16 条，超限丢最旧防膨胀），`_meta.versions` 记录支持版本列表；装 3.6.9 汉化 3.6.9，装 3.6.10 汉化 3.6.10，版本动态识别动态汉化。同版本重复 rebase 需 `--force`（幂等保护）。

新版本未翻译的文案显示英文（指纹不命中安全跳过），不影响使用。

## 支持版本

| 版本 | 状态 |
|---|---|
| **3.6.9** | ✅ 全量支持（794 条指纹并存保留；dry-run 实测 main.js 126/126、renderer.js 666/668 命中） |
| **3.6.10** | ✅ 全量支持（794 条全存活：783 精确 + 11 宽松；实测无新增 UI 文案） |
| 3.6.6 ~ 3.6.8 | ✅ 向下兼容（实证：3.6.6 映射在 3.6.9 命中 98%） |
| 3.7.0+（未来） | ⚡ 升级后跑 `--rebase` 增量登记新版指纹即支持；新增文案安全跳过显示英文，待翻清单翻译入库后完全覆盖 |

**没有版本硬编码**：版本号动态读取 Info.plist，备份按版本分目录，词典按字面量+指纹容差匹配（±24 字节上下文），跨版本自动适配。

## 词典

`dict.json` 为全自主翻译词典（794 条，2026-10-26 起）：
- 初始 546 条从官方 3.6.9 bundle 提取候选、逐条人工甄别翻译
- 审查补翻 248 条，并修正参考样本中的错译（Fetch≠同步、fork≠分支、switch≠交换、stash=贮藏 等）
- Git 术语对齐 GitHub 官方中文文档口径
- 持续演进：新版本新文案随时增量入库

## 数据目录

- `~/.ghd-zh/dict.json` — 词典（工作副本）
- `~/.ghd-zh/backup/<版本>/` — 各版本英文原版备份（还原用）

## 依赖

macOS + zsh、python3、node（语法校验）。

首次对 app 目录写入时 macOS 会弹「App 管理」权限，允许即可。

## 致谢

- [desktop/desktop](https://github.com/desktop/desktop) — GitHub Desktop
- 项目初期的对照样本来自社区汉化成品（仅本地用于算法验证与遗漏对照，译文未采用）

## License

MIT（脚本与词典）