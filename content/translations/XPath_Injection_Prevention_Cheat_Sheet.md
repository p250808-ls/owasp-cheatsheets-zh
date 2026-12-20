# XPath Injection Prevention Cheat Sheet

## 簡介

XPath 用來從 XML 文件中選取資料。當外部輸入成為運算式語法的一部分、進而改變查詢的意義時，就會發生 [XPath 注入](https://cwe.mitre.org/data/definitions/643.html)。預防方式是讓運算式由應用程式掌控，並透過變數繫結（variable binding）傳入外部的值。

## 將值繫結到固定的運算式

使用支援變數的 XPath API。在應用程式碼中撰寫運算式，並另外提供外部的值。不要把輸入串接或內插到運算式中，即使之後才編譯也一樣：[單靠編譯並不能把資料與查詢語法分開](https://cwe.mitre.org/data/definitions/643.html)。

例如，Python 的 [lxml `xpath()` 方法可將變數以關鍵字引數傳入](https://lxml.de/xpathxslt.html#the-xpath-method)。以下示意性的查詢假設 `xml_document` 是已解析完成的 lxml 文件，而 `requested_id` 是外部傳入的字串：

```python
books = xml_document.xpath(
    "/catalog/book[@id=$book_id]",
    book_id=requested_id,
)
```

運算式保持固定；`requested_id` 只提供 `$book_id` 的值。應用程式仍須另外對所選取的書籍進行存取授權。

對於 Java，請使用下方 [Java 範例](#java)所示的 resolver 模式。請查閱你所用 API 的文件：接受 XPath 字串或編譯運算式，並不代表該 API 提供變數繫結。

如果 API 無法繫結值，請優先改用可以的 API。在可行的情況下，使用固定運算式取得已授權的記錄集合，再在應用程式碼中比對值。不要用臨時拼湊的引號取代來替代變數繫結。

## 讓查詢結構由應用程式掌控

[XPath 變數代表的是值](https://www.w3.org/TR/xpath-31/#id-variables)；它們不能用來替換運算式片段。當使用者選擇查詢模式時，應將該選擇對應到由應用程式定義的完整固定運算式。拒絕未知的選擇，並另外繫結任何外部資料值。

例如，目錄應用程式可以把選項 `books` 與 `magazines` 對應到固定路徑 `/catalog/book` 與 `/catalog/magazine`。不要把所選的選項直接插入路徑，也不要接受使用者提供的謂詞（predicate）、運算子或函式呼叫。

請依照 [Input Validation Cheat Sheet](Input_Validation_Cheat_Sheet.md)，依應用程式預期的型別、長度與業務規則驗證值。驗證是繫結的補充；它本身並不能讓動態組成的 XPath 變得安全。

## 限制暴露範圍並檢視使用情形

這些控制措施要與繫結機制分開考慮：

- **授權：** 檢查呼叫者是否有權存取每一個被請求的資源。固定的查詢、狹窄的路徑或已繫結的識別碼，並不代表具備權限。請遵循 [Authorization Cheat Sheet](Authorization_Cheat_Sheet.md#validate-the-permissions-on-every-request) 與[最小權限原則](https://owasp.org/www-community/Access_Control#principle-of-least-privilege)，限制一項操作能存取與回傳的資料。
- **錯誤處理：** 不要讓 XPath 運算式、XML 內容與堆疊追蹤（stack trace）出現在面向用戶端的錯誤訊息中。請遵循 [Error Handling Cheat Sheet](Error_Handling_Cheat_Sheet.md)。通用的錯誤訊息可減少資訊洩漏，但無法防止注入。
- **XML 解析：** 依照 [XML External Entity Prevention Cheat Sheet](XML_External_Entity_Prevention_Cheat_Sheet.md) 設定解析器。強化解析器處理的是 XML 解析器的風險，而非不安全的 XPath 組成方式；繫結值也不會強化解析器。

在程式碼審查時，找出所有評估或編譯 XPath 的呼叫。將每個運算式追溯到由應用程式控制的文字，並確認外部的值只會透過變數繫結進入運算式。對於固定查詢對應，確認未知的選擇會被拒絕。應包含針對一般有效值、不存在的記錄，以及存取超出呼叫者權限之資源的正確性檢查。

關於安全評估的指引，請參閱 [Web Security Testing Guide 的 XPath 注入章節](https://wstg.owasp.org/latest/11-Injection/04-XPath_Injection/)。

## 其他範例

### Java

使用 [`XPathVariableResolver`](https://docs.oracle.com/en/java/javase/21/docs/api/java.xml/javax/xml/xpath/XPathVariableResolver.html) 繫結不受信任的值（OK）：

```java
XPath xpath = XPathFactory.newInstance().newXPath();
xpath.setXPathVariableResolver(name -> name.equals(new QName("bookId")) ? bookId : null);
XPathExpression xPathExpression = xpath.compile("//book[@id=$bookId]");
```

以下是使用動態輸入組成 XPath 查詢的有漏洞程式碼範例：

```java
// BAD
XPathExpression xPathExpression = xpath.compile("//book[@id=" + bookId + "]");
```

## 參考資料

- [CWE-643: XPath Injection](https://cwe.mitre.org/data/definitions/643.html)
- [lxml: XPath Variables](https://lxml.de/xpathxslt.html#the-xpath-method)
- [W3C XPath 3.1: Variable References](https://www.w3.org/TR/xpath-31/#id-variables)
