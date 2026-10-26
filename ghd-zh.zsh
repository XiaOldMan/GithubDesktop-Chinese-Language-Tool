#!/bin/zsh
# ghd-zh: GitHub Desktop 一键汉化(全自主词典版)
# 用法: ./ghd-zh.zsh 汉化 | --restore 还原 | --status 状态
set -euo pipefail

APP="/Volumes/XYH/Applications/GitHub Desktop.app"
RES="$APP/Contents/Resources/app"
HOME_DIR="$HOME/.ghd-zh"
DICT="$HOME_DIR/dict.json"
BACKUP="$HOME_DIR/backup"
TOOL_DIR="/Volumes/XYH/.openclaw/workspace/tools/ghd-zh"

say() { printf '\033[36m[ghd-zh]\033[0m %s\n' "$1"; }
die() { printf '\033[31m[ghd-zh 错误]\033[0m %s\n' "$1" >&2; exit 1; }

get_version() { defaults read "$APP/Contents/Info.plist" CFBundleShortVersionString; }

main() {
  [[ -d "$RES" ]] || die "未找到 GitHub Desktop: $APP"
  local v; v=$(get_version)
  say "检测到版本 $v"
  if [[ ! -d "$BACKUP/$v" ]]; then
    mkdir -p "$BACKUP/$v"
    cp "$RES/main.js" "$RES/renderer.js" "$BACKUP/$v/"
    say "已备份原版 → $BACKUP/$v"
  fi
  [[ -f "$DICT" ]] || cp "$TOOL_DIR/dict.json" "$DICT"
  /usr/bin/python3 "$TOOL_DIR/apply.py" "$RES/main.js" "$RES/renderer.js" "$DICT" || die "汉化失败(原文件未动)"
  say "✅ 汉化完成, 重启 GitHub Desktop 生效"
}

restore() {
  local v; v=$(get_version)
  [[ -d "$BACKUP/$v" ]] || die "无 $v 备份"
  cp "$BACKUP/$v/main.js" "$BACKUP/$v/renderer.js" "$RES/"
  say "✅ 已还原英文原版 $v"
}

case "${1:-}" in
  --restore) restore ;;
  --status)
    say "版本: $(get_version)"
    ls "$BACKUP" 2>/dev/null && say "(以上为已有备份)"
    [[ -f "$DICT" ]] && /usr/bin/python3 -c "import json;d=json.load(open('$DICT'));print('词典:', sum(len(x) for x in d.values()), '条')" || say "词典: 未安装"
    ;;
  "") main ;;
  *) die "参数: --restore / --status" ;;
esac
