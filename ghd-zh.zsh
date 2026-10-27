#!/bin/zsh
# ghd-zh: GitHub Desktop 一键汉化(全自主词典)
# 用法:
#   ./ghd-zh.zsh                                  自动探测安装路径并汉化
#   ./ghd-zh.zsh --app "/路径/GitHub Desktop.app"  指定安装路径
#   ./ghd-zh.zsh --restore                        还原英文原版
#   ./ghd-zh.zsh --status                         查看状态
set -euo pipefail

HOME_DIR="$HOME/.ghd-zh"
DICT="$HOME_DIR/dict.json"
BACKUP="$HOME_DIR/backup"
TOOL_DIR="/Volumes/XYH/GitHub/GithubDesktop-Chinese-Language-Tool"
APP=""

say() { printf '\033[36m[ghd-zh]\033[0m %s\n' "$1"; }
die() { printf '\033[31m[ghd-zh 错误]\033[0m %s\n' "$1" >&2; exit 1; }

# ---------- 路径探测 ----------
find_app() {
  local candidates=(
    "/Applications/GitHub Desktop.app"
    "$HOME/Applications/GitHub Desktop.app"
    "/Volumes/XYH/Applications/GitHub Desktop.app"
    "$HOME/Downloads/GitHub Desktop.app"
    "/Volumes/XYH/下载/GitHub Desktop.app"
  )
  local spot
  spot=$(mdfind 'kMDItemCFBundleIdentifier == "com.github.GitHubClient"' 2>/dev/null | head -3)
  local c
  for c in "${candidates[@]}" ${(f)spot}; do
    if [[ -d "$c/Contents/Resources/app" ]]; then
      APP="$c"; return 0
    fi
  done
  return 1
}

# ---------- 参数解析 ----------
ACTION=""
CUSTOM_APP=""
prev=""
for arg in "$@"; do
  case "$arg" in
    --restore) ACTION="restore" ;;
    --status) ACTION="status" ;;
    --rebase) ACTION="rebase" ;;
    --app) ACTION="waitapp" ;;
    *) [[ "$ACTION" == "waitapp" ]] && { CUSTOM_APP="$arg"; ACTION="setapp"; } ;;
  esac
done
ACTION="${ACTION:-run}"

# ---------- 主逻辑 ----------
RES=""
setup_app() {
  if [[ -n "$CUSTOM_APP" ]]; then
    [[ -d "$CUSTOM_APP/Contents/Resources/app" ]] || die "路径无效: $CUSTOM_APP"
    APP="$CUSTOM_APP"
  else
    find_app || die "未找到 GitHub Desktop, 用 --app \"/路径/GitHub Desktop.app\" 指定"
  fi
  RES="$APP/Contents/Resources/app"
  say "GitHub Desktop: $APP"
}

case "$ACTION" in
  run)
    setup_app
    v=$(defaults read "$APP/Contents/Info.plist" CFBundleShortVersionString)
    say "版本: $v"
    if [[ ! -d "$BACKUP/$v" ]]; then
      mkdir -p "$BACKUP/$v"
      cp "$RES/main.js" "$RES/renderer.js" "$BACKUP/$v/"
      say "已备份原版 → $BACKUP/$v"
    else
      cp "$BACKUP/$v/main.js" "$BACKUP/$v/renderer.js" "$RES/"
      say "从备份原版重新汉化(幂等)"
    fi
    [[ -f "$DICT" ]] || cp "$TOOL_DIR/dict.json" "$DICT"
    /usr/bin/python3 "$TOOL_DIR/apply.py" "$RES/main.js" "$RES/renderer.js" "$DICT" || {
      say "汉化失败, 还原备份保底"
      cp "$BACKUP/$v/main.js" "$BACKUP/$v/renderer.js" "$RES/" 2>/dev/null || true
      die "已中止, app 保持英文原版"
    }
    say "✅ 汉化完成! 完全退出 GitHub Desktop (Cmd+Q) 后重开生效"
    ;;
  restore)
    setup_app
    v=$(defaults read "$APP/Contents/Info.plist" CFBundleShortVersionString)
    [[ -d "$BACKUP/$v" ]] || die "无 $v 备份, 无法还原"
    cp "$BACKUP/$v/main.js" "$BACKUP/$v/renderer.js" "$RES/"
    say "✅ 已还原英文原版 $v"
    ;;
  rebase)
    setup_app
    v=$(defaults read "$APP/Contents/Info.plist" CFBundleShortVersionString)
    [[ -f "$DICT" ]] || cp "$TOOL_DIR/dict.json" "$DICT"
    if [[ ! -d "$BACKUP/$v" ]]; then
      mkdir -p "$BACKUP/$v"
      cp "$RES/main.js" "$RES/renderer.js" "$BACKUP/$v/"
      say "已备份原版 → $BACKUP/$v"
    fi
    say "以 $v 原版为基线重整词典…"
    /usr/bin/python3 "$TOOL_DIR/rebase.py" "$BACKUP/$v" "$DICT" "$v" || die "rebase 失败"
    cp "$DICT" "$TOOL_DIR/dict.json"
    say "词典已同步到工具目录(git 可提交版本化)"
    say "待翻清单在 ~/.ghd-zh/pending-$v.txt, 翻译入库后再跑一次汉化"
    ;;
  status)
    setup_app
    v=$(defaults read "$APP/Contents/Info.plist" CFBundleShortVersionString)
    say "版本: $v"
    [[ -d "$BACKUP/$v" ]] && say "备份: 有 ($BACKUP/$v)" || say "备份: 无"
    if [[ -f "$DICT" ]]; then
      /usr/bin/python3 -c "import json;d=json.load(open('$DICT'));m=d.get('_meta',{});print('词典:', sum(len(v) for k,v in d.items() if k!='_meta'), '条 | 基线版本:', m.get('baseline','?'))"
    else
      say "词典: 未安装"
    fi
    ;;
  setapp) setup_app ;;
  waitapp) die "--app 需要跟路径参数" ;;
esac