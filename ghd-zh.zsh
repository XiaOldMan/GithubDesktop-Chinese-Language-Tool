#!/bin/zsh
# ghd-zh: GitHub Desktop 一键汉化工具
# 用法:
#   ./ghd-zh.zsh            自动汉化本地 GitHub Desktop (优先作者成品包, 否则本地映射表直译)
#   ./ghd-zh.zsh --restore  还原英文原版
#   ./ghd-zh.zsh --status   查看当前状态
#   ./ghd-zh.zsh --update-dict  下载作者最新汉化包+官方包, 自动diff扩充映射表
set -euo pipefail

APP="/Volumes/XYH/Applications/GitHub Desktop.app"
RES="$APP/Contents/Resources/app"
HOME_DIR="$HOME/.ghd-zh"
DICT="$HOME_DIR/dict.json"
BACKUP="$HOME_DIR/backup"
TOOL_DIR="/Volumes/XYH/.openclaw/workspace/tools/ghd-zh"
ZH_REPO="robotze/GithubDesktopZhTool"

say() { printf '\033[36m[ghd-zh]\033[0m %s\n' "$1"; }
die() { printf '\033[31m[ghd-zh 错误]\033[0m %s\n' "$1" >&2; exit 1; }

get_version() { defaults read "$APP/Contents/Info.plist" CFBundleShortVersionString; }

zh_status() {
  local v; v=$(get_version)
  say "本地 GitHub Desktop 版本: $v"
  if ls "$BACKUP/$v" >/dev/null 2>&1; then
    say "备份: $BACKUP/$v (存在)"
  else
    say "备份: 无 (未汉化或无备份)"
  fi
  if [[ -f "$DICT" ]]; then
    /usr/bin/python3 -c "import json;d=json.load(open('$DICT'));print('映射表:', sum(len(x) for x in d.values()), '条 (main', len(d['main.js']), '/ renderer', len(d['renderer.js']), ')')"
  fi
}

# --- 核心汉化函数: 映射表应用到本地文件 ---
apply_dict() {
  /usr/bin/python3 "$TOOL_DIR/apply.py" "$RES/main.js" "$RES/renderer.js" "$DICT" "$TOOL_DIR"
}

# --- 主流程 ---
main() {
  [[ -d "$RES" ]] || die "未找到 GitHub Desktop: $APP"
  local v; v=$(get_version)
  say "检测到版本 $v"

  # 1. 备份原版 (若本版本未备份过)
  if [[ ! -d "$BACKUP/$v" ]]; then
    mkdir -p "$BACKUP/$v"
    cp "$RES/main.js" "$RES/renderer.js" "$BACKUP/$v/"
    say "已备份原版 → $BACKUP/$v"
  fi

  # 2. 查作者成品包
  local asset_url
  asset_url=$(curl -s "https://api.github.com/repos/$ZH_REPO/releases/tags/$v" | /usr/bin/python3 -c "
import json,sys
try:
    d=json.load(sys.stdin)
    for a in d.get('assets',[]):
        if a['name'].endswith('.7z'): print(a['browser_download_url']); break
except Exception: pass")
  if [[ -n "$asset_url" ]]; then
    say "作者已发布 $v 成品汉化包, 下载使用…"
    local tmp7z="$HOME_DIR/author-$v.7z"
    curl -sL -o "$tmp7z" "$asset_url"
    if 7z x -y -o"$HOME_DIR/author-$v" "$tmp7z" >/dev/null 2>&1; then
      local src="$HOME_DIR/author-$v/Mac"
      [[ -d "$src" ]] || src=$(find "$HOME_DIR/author-$v" -name main.js -exec dirname {} \; | head -1)
      cp "$src/main.js" "$src/renderer.js" "$RES/"
      say "✅ 已应用作者成品汉化 ($v)"
      say "重启 GitHub Desktop 生效"
      return 0
    fi
    say "7z 解压失败(缺 7zip?), 回退映射表模式"
  else
    say "作者未发布 $v 汉化包, 使用本地映射表自动汉化…"
  fi

  # 3. 映射表直译
  [[ -f "$DICT" ]] || cp "$TOOL_DIR/dict.json" "$DICT"
  apply_dict || die "汉化失败, 已保留原文件"
  say "✅ 映射表汉化完成"
  say "重启 GitHub Desktop 生效"
}

restore() {
  local v; v=$(get_version)
  [[ -d "$BACKUP/$v" ]] || die "无 $v 备份, 无法还原"
  cp "$BACKUP/$v/main.js" "$BACKUP/$v/renderer.js" "$RES/"
  say "✅ 已还原英文原版 $v"
}

case "${1:-}" in
  --restore) restore ;;
  --status) zh_status ;;
  "") main ;;
  *) die "未知参数 $1 (支持: --restore / --status)" ;;
esac
