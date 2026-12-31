#!/data/data/com.termux/files/usr/bin/bash
# git_common.sh — git 憑證傳遞唯一來源（v24）
# 病根（12-29 手機實測驗屍）：
#   R1 inline helper 的 $ 被斷字 → 讀不到檔 → could not read Username
#   R2 credential store --file：Termux git 對 github_pat_（底線）token 解析 store 行失敗 → 128
#   R3 URL 內嵌憑證實測會通，但 token 入 URL／排程日誌，違反契約
# → 改 http.extraHeader Basic：token 唯讀 ~/.phone591/git_token(600)，
#   不入 URL、不入 .git/config、不落任何第二檔。
# 用法：source 本檔後用 GGIT 取代 git。
G_TOKEN="$HOME/.phone591/git_token"

GGIT() {
  local hdr=""
  if [ -f "$G_TOKEN" ]; then
    hdr="Authorization: Basic $(printf 'oauth2:%s' "$(tr -d '\n' < "$G_TOKEN")" | base64 | tr -d '\n')"
  fi
  if [ -n "$hdr" ]; then
    GIT_TERMINAL_PROMPT=0 git -c credential.helper= \
      -c "http.https://github.com/.extraHeader=$hdr" "$@"
  else
    GIT_TERMINAL_PROMPT=0 git -c credential.helper= "$@"
  fi
}
