---
title_zh: 日誌詞彙表
category: ops
level: 中級
summary: 用統一的事件命名與 JSON 格式記錄安全事件，讓監控與告警能跨系統一致運作。
---

## 一句話重點

用一套固定的事件名稱記錄安全事件，監控才能跨系統一次抓到。

## 白話解釋

假設每間分店的店員對「有人亂闖倉庫」各有各的寫法：有人寫「異常」，有人寫「可疑」，有人寫「有人亂來」。總公司想統計就很頭痛。日誌詞彙表就是替安全事件訂一套「共通用語」，例如登入成功一律寫成 authn_login_success，授權失敗一律寫成 authz_fail。只要所有應用程式都用這些詞，監控團隊就能針對這些關鍵字設定告警。

原文提到，IBM 與 Ponemon 研究所的資料外洩成本報告顯示，辨識出一次入侵的平均時間約為 200 天。因此需要更好的監控與告警能力，縮短發現時間。

前提是開發者要先攔截到錯誤、先有事件才有東西可記。原文建議用簡單的威脅建模思考：可能出什麼錯？後果是什麼？誰可能這樣做（駭客、好奇的員工、寫錯的 API）？

## 核心觀念

- **目標是可以針對事件告警**：事件名稱統一，才方便全公司一起監控與回應。
- **日期用 ISO 8601 並含 UTC 時差**：確保最大可攜性。
- **標準格式（JSON）**：包含 datetime、appid、event、level、description、useragent、source_ip、host_ip、hostname、protocol、port、request_uri、request_method、region、geo 等欄位。
- **事件分類與前綴**：驗證（authn）、授權（authz）、加解密（crypt）、過度使用（excess）、檔案上傳（upload）、輸入驗證（input）、惡意行為（malicious）、MCP 伺服器（mcp）、權限變更（privilege）、敏感資料變更（sensitive）、順序錯誤（sequence）、Session（session）、系統事件（sys）、使用者管理（user）。
- **各事件都有建議的嚴重度**：例如成功登入為 INFO、登入失敗為 WARN、密碼變更失敗為 CRITICAL、Session 過期後仍被使用為 CRITICAL、SQL 注入偵測為 CRITICAL。
- **值得特別關注的事件**：不可能的旅行（短時間出現在相距甚遠的地點，可能是帳號遭接管）、權杖重複使用、短時間大量 404、使用攻擊工具、CSP 違規、監控被停用。
- **MCP 相關事件**：偵測到提示注入、資源耗盡、工具投毒時，要阻擋或限制並記錄；記錄時避免寫入完整的提示或工具輸入輸出，改記規則編號、目標工具與請求識別碼。
- **欄位多為選填，要考量隱私**：例如 IP 與其他資料結合可能成為個資，需衡量價值與資料保管責任。
- **不該記的仍不能記**：密碼、金鑰、原始碼、憑證等。

## 實際例子

情境：使用者 joebob1 登入成功，應用程式依詞彙表寫出一筆 JSON：

```json
{
  "datetime": "2021-01-01T01:01:01-0700",
  "appid": "foobar.netportal_auth",
  "event": "authn_login_success:joebob1",
  "level": "INFO",
  "description": "User joebob1 login successfully",
  "source_ip": "165.225.50.94",
  "request_uri": "/api/v2/auth/",
  "request_method": "POST"
}
```

監控團隊只要針對 `authn_login_fail_max`（登入失敗達上限）或 `authn_impossible_travel`（不可能的旅行）設告警，就能在所有採用此詞彙的系統中同時生效。

## 自我檢查清單

- [ ] 團隊是否採用一致的事件名稱與前綴，而非各自命名？
- [ ] 日誌時間是否為 ISO 8601 並含 UTC 時差？
- [ ] 是否已針對登入失敗、授權失敗、Session 異常使用等事件設定告警？
- [ ] 日誌欄位是否評估過隱私與法規風險（例如 IP 位址）？
- [ ] 事件記錄中是否沒有密碼、金鑰、原始碼等敏感內容？
- [ ] 是否有對應的錯誤處理，確保事件真的被攔截並記錄？
- [ ] 營運、事件應變與架構團隊是否都同意使用此標準？

## 常見誤解

- **誤解**：只要採用這份詞彙表，就代表日誌做好了。
  **事實**：它只是統一事件名稱；錯誤要先被攔截，並搭配日誌備忘單的收集、保護與排除規則。
- **誤解**：所有欄位都必須記錄。
  **事實**：事件類型之後的欄位都是選填，要權衡價值與資料保管責任。
- **誤解**：MCP 事件要記錄完整提示內容才好調查。
  **事實**：原文建議避免記錄完整的提示或工具輸入輸出，以免造成新的敏感資料與日誌注入風險。

## 延伸閱讀

- [日誌記錄](Logging_Cheat_Sheet.md)
- [威脅建模](Threat_Modeling_Cheat_Sheet.md)
- [MCP 安全](MCP_Security_Cheat_Sheet.md)
- [錯誤處理](Error_Handling_Cheat_Sheet.md)
