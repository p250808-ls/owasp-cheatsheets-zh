---
title_zh: XML 外部實體（XXE）防禦
category: injection
level: 中級
summary: 教你設定各語言的 XML 解析器，避免被利用讀取本機檔案或發起內網請求。
---

## 一句話重點

處理不可信的 XML 時，直接停用 DTD；不行就關掉外部實體並限制展開。

## 白話解釋

XML 檔案可以在開頭宣告一個「實體」，意思是「文件中出現 `&xxe;` 就請幫我換成某個東西」。更危險的是「外部實體」：這個東西可以是伺服器上的檔案（如 `file:///etc/passwd`）或內網的網址。如果伺服器上的解析器老老實實照做，攻擊者只要上傳一份惡意 XML，就能讓伺服器把機密檔案內容放進回應裡，或替他去打內部網路（SSRF），甚至耗盡資源。這就是 XML 外部實體（XXE）注入。

這份文件的重點是「各語言各解析器怎麼設定才安全」。因為不同函式庫的預設值和設定方式差很多，有的預設安全，有的預設危險，要逐一確認。對於不寫程式的讀者，記住一條原則就好：不可信的 XML 不要讓解析器處理 DTD 與外部資源。

原文也提醒：防 XXE 不等於防住所有 XML 阻斷服務攻擊，實體展開（如十億笑聲）要另外處理，可參考 XML 安全。

## 核心觀念

- **能不用 DTD 就停用**：盡量禁用文件型別定義（DTD），遇到 DOCTYPE 宣告就拒絕；若一定要用，才關閉外部實體與外部 DTD 載入，並限制實體展開。
- **XInclude 預設保持關閉**：它可以不靠 DTD 載入外部資源；結構描述驗證與樣式表處理也要限制外部存取。
- **設定失敗就停止**：若某項安全設定不被支援，要視為設定錯誤，不要用只加固一半的解析器處理不可信 XML。
- **Java 要逐 API 設定**：DOM／SAX 建議直接拒絕 DOCTYPE；StAX 要同時停用 DTD 與外部實體；XSLT 與 Schema 驗證要在編譯前限制外部存取；XPath 要對已加固的解析結果求值；JAXB 要傳入加固的 StAX 讀取器。
- **傳串流，不要傳不可信的檔名或網址**：外部實體控制不限制直接傳給解析 API 的初始資源。
- **包裝型函式庫要注意**：dom4j、JDOM、Commons Digester 等可能替換解析器的解析規則，要確認並提供加固的解析器。
- **不要對不可信資料用 `XMLDecoder`**：擋住外部實體也無法消除它的反序列化風險。
- **.NET**：多數新版本預設安全，但舊版本（4.5.2 之前）的 `XmlDocument`、`XmlTextReader` 預設不安全；ASP.NET 還要把 `httpRuntime` 的 `targetFramework` 設為 4.5.2 以上。
- **其他語言**：PHP 依 libxml 版本，不要啟用 `LIBXML_NOENT` 等選項；Python 對不可信 XML 使用 defusedxml，並保持 Expat 更新；C/C++ 的 libxml2 不要設 `XML_PARSE_NOENT`、`XML_PARSE_DTDLOAD`。

## 實際例子

攻擊者上傳下面這份 XML 到會解析 XML 的上傳功能：

```xml
<!DOCTYPE contact [
  <!ENTITY xxe SYSTEM "file:///etc/passwd">
]>
<contact>&xxe;</contact>
```

如果解析器沒有加固，伺服器會把 `/etc/passwd` 的內容塞進 `<contact>`，攻擊者就在回應或錯誤訊息中看到內容。

```java
// ❌ 不安全：使用預設設定
DocumentBuilderFactory dbf = DocumentBuilderFactory.newDefaultInstance();
Document doc = dbf.newDocumentBuilder().parse(untrustedStream);

// ✅ 安全：拒絕 DOCTYPE，並啟用安全處理
DocumentBuilderFactory dbf = DocumentBuilderFactory.newDefaultInstance();
dbf.setFeature("http://apache.org/xml/features/disallow-doctype-decl", true);
dbf.setFeature(XMLConstants.FEATURE_SECURE_PROCESSING, true);
```

## 自我檢查清單

- [ ] 專案中所有處理 XML 的地方都已盤點，包括 XSLT、Schema 驗證與 XPath。
- [ ] 不可信的 XML 一律停用 DTD，或至少停用外部實體與外部 DTD。
- [ ] XInclude 沒有被啟用。
- [ ] 設定遇到不支援的安全選項時，會中止處理而不是繼續。
- [ ] Java 專案中的 DOM、SAX、StAX、Transformer、Schema 都有對應加固。
- [ ] .NET 專案確認框架版本（4.5.2 以上），ASP.NET 已設定 `httpRuntime`。
- [ ] Python 專案對不可信 XML 使用 defusedxml，並確認部署環境的 Expat 版本。
- [ ] 已用靜態分析（如 Semgrep 規則）檢查是否漏掉未加固的解析器。

## 常見誤解

- **誤解**：只要升級到新版本函式庫，XXE 就一定消失。
  **事實**：預設值依函式庫與版本而異，也可能因為你自己設定了不安全的解析器而重新變得危險。
- **誤解**：擋住外部實體，XML 就安全了。
  **事實**：內部實體展開（十億笑聲）不需要外部資源就能耗盡記憶體與 CPU，需要另外限制。
- **誤解**：驗證過 XML 結構就不用擔心 XXE。
  **事實**：結構驗證本身也可能載入外部資源，解析器與驗證器都要加固。

## 延伸閱讀

- [XML 安全](XML_Security_Cheat_Sheet.md)
- [XPath 注入防禦](XPath_Injection_Prevention_Cheat_Sheet.md)
- [反序列化](Deserialization_Cheat_Sheet.md)
- [伺服器端請求偽造（SSRF）防禦](Server_Side_Request_Forgery_Prevention_Cheat_Sheet.md)
