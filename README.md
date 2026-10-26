# ghd-zh — GitHub Desktop 一键自动汉化

**不用等汉化包更新。** 官方 GitHub Desktop 任何新版本发布当天即可汉化：脚本检测本地版本，基于译文映射表直接对新版 bundle 做指纹精准替换。

## 原理

GitHub Desktop 的 UI 文案全部内联在编译产物 \`Contents/Resources/app/main.js\`（主进程/菜单）与 \`renderer.js\`（渲染进程）中。本工具：

1. **extract_dict.py** — 逆向提取器：diff 官方安装包与社区汉化包（robotze/GithubDesktopZhTool），用双指针同步点算法提取「英文字面量 → 中文字面量」映射，每条带上下文指纹（出现位置 ±56 字节）
2. **apply.py** — 应用器：把映射表应用到本地任意版本的 main.js/renderer.js。指纹优先匹配，短词必须指纹命中（防止误伤 keytar 等库代码），长句唯一出现兜底；替换后 node --check 语法校验，失败自动中止不落盘
3. **ghd-zh.zsh** — 主入口：备份原版 → 汉化 → 支持一键还原

## 为什么跨版本安全

- bundle 每版重排，直接替换旧版汉化包会结构错配（原项目 README 也警告「版本不对应可能打不开」）
- 本工具按**字面量+上下文指纹**定位，版本重排不影响；实测 3.6.6 提取的映射在 3.6.9 上 98% 命中，语法校验通过
- 3.6.6 复刻度回验：main.js 100%、renderer.js 91% 与社区汉化成品一致

## 使用

\`\`\`zsh
# 一键汉化(自动备份, 优先官方汉化包, 无则映射表直译)
./ghd-zh.zsh

# 还原英文原版
./ghd-zh.zsh --restore

# 查看状态
./ghd-zh.zsh --status
\`\`\`

首次运行会引导生成映射表（见下）。

## 映射表生成（版权设计）

仓库**不分发译文数据**（社区汉化译文版权归原项目）。首次使用时脚本自动完成：

1. 从 desktop/desktop GitHub Releases 下载与你本地版本最接近的官方包
2. 下载 robotze/GithubDesktopZhTool 对应版本汉化包
3. 本地运行 extract_dict.py 生成 ~/.ghd-zh/dict.json（553+ 条映射）

译文仅在本地生成，仓库本身只含原创脚本。

## 依赖

- macOS + zsh、python3、node（语法校验）、可选 7zip（用作者成品包时）

## 致谢

- [robotze/GithubDesktopZhTool](https://github.com/robotze/GithubDesktopZhTool) — 社区汉化成果
- [desktop/desktop](https://github.com/desktop/desktop) — GitHub Desktop

## License

MIT（脚本部分）
