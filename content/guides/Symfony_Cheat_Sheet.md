---
title_zh: Symfony 框架安全
category: frameworks
level: 中級
summary: 用 PHP 的 Symfony 框架開發時，常見漏洞（XSS、CSRF、SQL 注入等）的防護與設定重點。
---

## 一句話重點

Symfony 內建不少防護，但用錯寫法或關掉預設就會失效。

## 白話解釋

Symfony 是 PHP 世界常用的網站框架。可以把它想成一間裝潢好的房子：門鎖（Twig 自動跳脫、表單 CSRF 權杖、Doctrine 參數綁定）都幫你裝好了，但住戶如果把門鎖拆掉（例如用 `|raw` 輸出未信任內容、自己拼 SQL 字串、用 `exec()` 拼指令），一樣會被闖入。

這份文件逐項說明常見弱點在 Symfony 裡該怎麼防：跨站腳本（XSS）、跨站請求偽造（CSRF）、SQL 注入、指令注入、開放重新導向、檔案上傳、目錄穿越、相依套件漏洞、CORS、安全標頭、工作階段與 Cookie、驗證與存取控制、錯誤資訊洩漏，以及機密管理。

## 核心觀念

- **XSS**：Twig 的 `{{ }}` 預設做輸出跳脫；只有確定可信的 HTML 才用 `|raw` 關閉。
- **CSRF**：Symfony 表單元件預設自動加入並驗證 `_token`；不用表單時，要啟用 `csrf_protection`，用 `csrf_token()` 產生權杖，並在動作開頭用 `isCsrfTokenValid()` 驗證。CSRF 驗證不等於授權，仍要另外檢查權限。
- **SQL 注入**：Doctrine 預設用預備陳述式，但把變數拼進 DQL 仍會出事；要用 repository 內建方法、帶參數的 DQL（`setParameter`）或查詢建構器。
- **指令注入**：避免用 `exec()` 拼使用者輸入；改用 PHP 原生函式（如 `unlink()`）或 Symfony Filesystem 元件。
- **開放重新導向**：不要直接 `redirect($url)` 使用者提供的網址，要先驗證。
- **檔案上傳**：伺服器端驗證類型與大小（`File` 限制式）、檔名不可重複、存放在公開目錄之外。
- **目錄穿越**：用 `realpath()` 解析並確認結果仍在基底目錄內（比對時包含目錄分隔字元），或用 `basename()` 去掉目錄資訊。
- **相依套件**：保持更新，用 `symfony check:security` 檢查 `composer.lock` 的已知漏洞。
- **安全標頭與 Session**：加上 HSTS、CSP 等標頭；Session Cookie 設 `cookie_secure: true`、`cookie_httponly: true`、`cookie_samesite: lax`（或可行時 `strict`）；`cookie_lifetime` 單位是秒，且 Cookie 到期不等於伺服器端逾時。
- **驗證與存取控制**：用 providers、firewalls、`access_control` 設定。
- **機密與環境**：用環境變數或 Symfony secrets 系統（私鑰不入版控；同名的環境變數會覆蓋 secret）；正式環境設 `APP_ENV=prod` 關閉除錯模式，使用者只會看到通用錯誤頁。

## 實際例子

情境：用 DQL 依 id 查文章。

```php
// ❌ 不安全：把輸入拼進查詢字串
$dql = "SELECT p FROM App\Entity\Post p WHERE p.id = " . $id;
// ✅ 安全：使用參數
$query = $em->createQuery("SELECT p FROM App\Entity\Post p WHERE p.id = :id");
$query->setParameter('id', $id);
```

另一個情境：刪檔功能若寫成 `exec(sprintf('rm %s', $filename))`，使用者送 `test.txt && rm -rf .` 就會刪光目錄；改用 `unlink()` 並先驗證路徑即可避免。

## 自我檢查清單

- [ ] 專案中搜尋過 Twig 的 `|raw`，確認每處內容都可信
- [ ] 所有改變狀態的表單或動作都有 CSRF 驗證，並另外做權限檢查
- [ ] 沒有把變數直接拼進 DQL 或 SQL
- [ ] 沒有用 `exec()` 等函式拼接使用者輸入
- [ ] 轉址目標與下載檔名都有驗證（`realpath` 或 `basename`）
- [ ] 上傳檔案有限制類型與大小，且存放在公開目錄之外
- [ ] Session Cookie 設有 secure、httponly、samesite，並另有伺服器端逾時
- [ ] 正式環境 `APP_ENV=prod`，機密不在版控中
- [ ] 定期執行 `symfony check:security` 並更新套件

## 常見誤解

- **誤解**：用了 Doctrine 就不可能有 SQL 注入。
  **事實**：原文指出把輸入拼進 DQL 仍然會有漏洞，必須使用參數。
- **誤解**：Cookie 設了過期時間，閒置就會自動登出。
  **事實**：Cookie 過期不等於伺服器端 Session 逾時，需要另外實作。
- **誤解**：CSRF 權杖驗證通過就可以直接執行刪除。
  **事實**：權杖只代表請求來自你的表單，仍要檢查呼叫者是否有權刪除該資料。

## 延伸閱讀

- [跨站腳本攻擊防禦](Cross_Site_Scripting_Prevention_Cheat_Sheet.md)
- [跨站請求偽造（CSRF）防禦](Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.md)
- [SQL 注入防禦](SQL_Injection_Prevention_Cheat_Sheet.md)
- [作業系統指令注入防禦](OS_Command_Injection_Defense_Cheat_Sheet.md)
- [檔案上傳](File_Upload_Cheat_Sheet.md)
- [PHP 設定](PHP_Configuration_Cheat_Sheet.md)
- [錯誤處理](Error_Handling_Cheat_Sheet.md)
