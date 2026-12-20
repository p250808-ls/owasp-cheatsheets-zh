---
title_zh: PHP 安全設定
category: frameworks
level: 入門
summary: 透過 php.ini 的錯誤、檔案、危險函式與 Session 設定，讓 PHP 伺服器更安全。
---

## 一句話重點

正式環境關閉錯誤顯示、停用用不到的危險功能、鎖緊 Session 設定。

## 白話解釋

PHP 剛安裝好的預設設定偏向「方便開發」，就像新房子預設把所有窗戶都開著通風。到了正式環境，就需要把不必要的窗戶關起來：不讓錯誤訊息洩漏伺服器路徑與程式細節、不讓程式能隨意連到遠端檔案、不讓攻擊者呼叫執行系統指令的函式。

這份文件主要是列出 `php.ini` 的建議值。攻擊者常利用本機檔案包含（LFI）漏洞，如果伺服器又允許載入遠端網址，LFI 就會被升級成遠端檔案包含（RFI），可直接執行攻擊者放在別處的程式。又如 Session 設定不當，Cookie 可能被腳本讀取或透過不安全連線傳送，造成帳號被劫持。

原文還提醒：要使用 PHP 官方「支援版本」頁面列出、仍有安全更新的版本，並在安全支援到期前規劃升級。發行版廠商的延長支援不代表上游版本仍受支援。

## 核心觀念

- **錯誤處理**：`expose_php = Off`、`display_errors = Off`、`display_startup_errors = Off`、`log_errors = On`，並把錯誤寫入日誌檔，且要定期查看。
- **禁止遠端載入**：`allow_url_fopen = Off`、`allow_url_include = Off`，避免 LFI 輕易升級成 RFI。
- **限制檔案存取範圍**：設定 `open_basedir` 與 `doc_root`，限制 PHP 能存取的目錄。
- **檔案上傳**：若網站不需要上傳就設 `file_uploads = Off`；需要時限制 `upload_max_filesize` 與 `max_file_uploads`，並指定專用的 `upload_tmp_dir`。
- **停用危險功能**：`enable_dl = Off`，並用 `disable_functions` 停用用不到的函式，如 `system`、`exec`、`shell_exec`、`passthru`、`popen`、`proc_open` 等。
- **Session 設定是重點**：`session.use_strict_mode = 1`、`session.use_only_cookies = 1`、`session.cookie_secure = 1`、`session.cookie_httponly = 1`、`session.cookie_samesite = Strict`，並更改 `session.name`，設定較短的 `session.gc_maxlifetime`。
- **保持預設的 Session ID 長度**：`session.sid_length` 與 `session.sid_bits_per_character` 不要改，PHP 8.4 已棄用修改。
- **資源限制**：如 `memory_limit`、`post_max_size`、`max_execution_time`，並設 `zend.exception_ignore_args = On`。
- **進階工具**：Snuffleupagus 是 Suhosin 在 PHP 7 之後的精神繼承者，可用於正式環境。

## 實際例子

情境：網站因為程式錯誤，在頁面上直接顯示完整錯誤訊息。

```text
❌ 不安全（正式環境）
display_errors = On
→ 使用者看到檔案路徑、SQL 語句、堆疊追蹤，攻擊者因此更了解系統

✅ 安全
display_errors = Off
log_errors     = On
error_log      = /valid_path/PHP-logs/php_error.log
→ 錯誤只寫入伺服器日誌，管理員定期查看
```

另一個例子：Session 設定 `session.cookie_httponly = 1` 與 `session.cookie_secure = 1`，即使網站有 XSS，腳本也讀不到 Session Cookie，且 Cookie 只會透過 HTTPS 傳送。

## 自我檢查清單

- [ ] 使用的 PHP 版本是否仍在官方支援期內？
- [ ] 正式環境是否 `display_errors = Off` 且 `expose_php = Off`？
- [ ] 錯誤日誌是否有設定路徑，並有人定期查看？
- [ ] 是否設定 `allow_url_fopen = Off` 與 `allow_url_include = Off`？
- [ ] 是否設定 `open_basedir` 限制可存取目錄？
- [ ] 沒有用到的危險函式是否已加入 `disable_functions`？
- [ ] Session 的 `cookie_secure`、`cookie_httponly`、`cookie_samesite`、`use_strict_mode` 是否都已開啟？
- [ ] 若不需要上傳檔案，`file_uploads` 是否已關閉？

## 常見誤解

- **誤解**：關閉 `display_errors` 之後就不用看錯誤了。
  **事實**：原文建議錯誤改寫入日誌，並頻繁查看日誌。
- **誤解**：Linux 發行版還提供舊版 PHP 的更新，所以舊版仍算受支援。
  **事實**：發行版的延長支援不代表上游 PHP 版本仍受支援，應規劃升級。
- **誤解**：只要設定 `php.ini` 就足夠安全。
  **事實**：`php.ini` 只是設定層面，程式碼本身的安全仍須另外檢視。

## 延伸閱讀

- [Session 管理](Session_Management_Cheat_Sheet.md)
- [檔案上傳](File_Upload_Cheat_Sheet.md)
- [錯誤處理](Error_Handling_Cheat_Sheet.md)
- [日誌記錄](Logging_Cheat_Sheet.md)
