---
title_zh: JAAS（Java 驗證與授權服務）
category: frameworks
level: 中級
summary: 說明 Java 內建的登入框架 JAAS 的運作流程，以及 LoginModule 各階段該做什麼。
---

## 一句話重點

JAAS 把「登入驗證」拆成可抽換的模組與固定流程，各階段要乾淨處理憑證。

## 白話解釋

驗證（Authentication）就是確認「你是誰」。Java 提供的 JAAS（Java Authentication and Authorization Service）是一套登入框架，從使用者登入到登出，都由它管理身分與憑證。你可以把它想成公司門禁系統：櫃台（LoginContext）負責接待，背後有一或多位驗證人員（LoginModule）依設定檔輪流檢查你的身分，最後把你的識別證（Subject）發給你。

好處是驗證邏輯與應用程式分離：要改成用 LDAP 或別的資料來源驗證，不需要動主程式，只要換設定與模組。但每個階段都有該小心的地方，例如登入失敗時要把暫存的帳號密碼清乾淨，否則可能殘留敏感資料。

原文以 Java 範例逐一說明設定檔、主程式、LoginModule 與 CallbackHandler 的寫法。

## 核心觀念

- **生命週期**：建立 LoginContext、讀設定、初始化模組、呼叫 login()；整體成功就執行 commit()，失敗就執行 abort()。
- **設定檔的 stanza**：每個登入模組一段設定；「required」代表該模組必須成功。注意分號要正確結尾。
- **LoginModule 的五個方法**：initialize、login、commit、abort、logout。
- **login() 收集並驗證**：透過 CallbackHandler 取得帳號與密碼，拿去跟資料來源（如 LDAP）比對；密碼用 char 陣列處理。
- **commit() 才附加身分**：只在本模組驗證成功時，才把身分（Principal）與憑證放進共用的 Subject；否則清除自己的暫存狀態。
- **憑證分公開與私有**：公開憑證（如公鑰憑證）可分享；密碼、私鑰屬私有，需特別保護。
- **abort() 要重設狀態**：包含使用者名稱與密碼欄位。
- **logout() 要移除身分與憑證**：Subject 若為唯讀則無法移除。
- **CallbackHandler 獨立成檔**：同一個處理器可以服務多個不同的登入模組。

## 實際例子

設定檔範例：宣告一個名為 Branches 的登入設定，使用 required 的模組。

```text
Branches
{
    USNavy.AppLoginModule required
    debug=true
    succeeded=true;
}
```

情境：登入失敗時，若 abort() 沒有清掉記在模組內的密碼，下一次呼叫或除錯傾印時就可能看到殘留的密碼；正確做法是在 abort() 結束前重設這些欄位。

## 自我檢查清單

- [ ] 設定檔中每個模組的控制旗標（如 required）是否符合預期的驗證邏輯？
- [ ] login() 取得的密碼是否用 char 陣列並盡快清除？
- [ ] commit() 是否只在驗證成功時才把身分加到 Subject？
- [ ] abort() 是否重設使用者名稱、密碼等暫存狀態？
- [ ] logout() 是否移除所有 Principal 與憑證？
- [ ] 上線版本是否關閉不必要的 debug 選項？
- [ ] 登入失敗時是否拋出 LoginException，而非默默繼續？

## 常見誤解

- **誤解**：login() 成功就代表身分已經確立。
  **事實**：還要等所有模組依旗標整體成功後的 commit() 才把身分附加到 Subject。
- **誤解**：設定檔裡的選項（如 debug）由框架統一管理。
  **事實**：這些選項由各 LoginModule 自行定義，也由該模組自行處理。

## 延伸閱讀

- [Java 安全](Java_Security_Cheat_Sheet.md)
- [身分驗證](Authentication_Cheat_Sheet.md)
- [Bean Validation](Bean_Validation_Cheat_Sheet.md)
