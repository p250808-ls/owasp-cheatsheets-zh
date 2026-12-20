# LDAP 注入防範 Cheat Sheet

## 簡介

輕量型目錄存取協定（Lightweight Directory Access Protocol，LDAP）讓應用程式能遠端對目錄執行搜尋、修改紀錄等操作。LDAP 注入源自輸入的清理與驗證不足，使惡意使用者得以透過目錄服務取得受限制的資訊。關於 LDAP 的一般資訊，請參閱[輕量型目錄存取協定（LDAP）](https://www.redhat.com/en/topics/security/what-is-ldap-authentication)。

LDAP 注入是一種攻擊手法，用來利用那些依使用者輸入組建 LDAP 敘述的應用程式。當應用程式未能妥善清理使用者輸入時，攻擊者可透過與 [SQL Injection](https://owasp.org/www-community/attacks/SQL_Injection) 類似的手法修改 LDAP 敘述。

LDAP 注入攻擊可能導致未經授權的查詢被授予權限，以及 LDAP 樹內的內容遭到修改。關於 LDAP 注入攻擊的更多資訊，請參閱 [LDAP injection](https://owasp.org/www-community/attacks/LDAP_Injection)。

本 Cheat Sheet 著重於提供清楚、簡單、可執行的指引，以預防應用程式中的 LDAP 注入缺陷。[LDAP injection](https://owasp.org/www-community/attacks/LDAP_Injection) 攻擊之所以常見，有兩個因素：

1. 缺乏較安全的參數化 LDAP 查詢介面
2. LDAP 被廣泛用於系統的使用者驗證。

主要防禦：

- 使用正確的 LDAP 編碼函式跳脫所有變數
- 使用會自動跳脫的框架。

額外防禦：

- 最小權限
- 允許清單（Allow-List）輸入驗證

## 主要防禦

### 防禦選項 1：使用正確的 LDAP 編碼函式跳脫所有變數

LDAP 辨別名稱（distinguished name）與 LDAP 搜尋篩選器需要不同的跳脫規則，分別由 [RFC 4514](https://datatracker.ietf.org/doc/html/rfc4514) 與 [RFC 4515](https://datatracker.ietf.org/doc/html/rfc4515) 定義。避免自行撰寫跳脫程式碼，請針對正確的情境使用函式庫提供的編碼器。

#### 辨別名稱（Distinguished Name）跳脫

LDAP 儲存名稱的主要方式是以 DN（辨別名稱）為基礎。你可以把它想成一種唯一識別碼，有時用來存取資源，例如使用者名稱。

DN 可能長得像這樣

`cn=Richard Feynman, ou=Physics Department, dc=Caltech, dc=edu`

或

`uid=inewton, ou=Mathematics Department, dc=Cambridge, dc=com`

可以使用允許清單將輸入限制在一份有效字元清單內。必須從允許清單中排除的字元與字元序列，包括 Java Naming and Directory Interface（JNDI）的中介字元與 LDAP 特殊字元，列於以下清單。

[完整清單](https://ldapwiki.com/wiki/Wiki.jsp?page=DN%20Escape%20Values)如下：`\ # + < > , ; " =` 以及開頭或結尾的空格。

辨別名稱中允許出現、且不需要跳脫的部分「特殊」字元包括：

```text
* ( ) . & - _ [ ] ` ~ | @ $ % ^ ? : { } ! '
```

#### 搜尋篩選器跳脫

每個 DN 恰好指向一個項目（entry），可以把它想成關聯式資料庫（RDBMS）中的一列。每個項目會有一個或多個屬性，類似 RDBMS 的欄位。如果你想在 LDAP 中搜尋具有特定屬性的使用者，可以使用搜尋篩選器。

在搜尋篩選器中，你可以使用標準布林邏輯，取得符合任意條件的使用者清單。搜尋篩選器以波蘭表示法（Polish notation，又稱前綴表示法）撰寫。

範例：

```text
(&(ou=Physics)(|
(manager=cn=Freeman Dyson,ou=Physics,dc=Caltech,dc=edu)
(manager=cn=Albert Einstein,ou=Physics,dc=Princeton,dc=edu)
))
```

在應用程式程式碼中組建 LDAP 查詢時，你必須（MUST）跳脫任何加入 LDAP 查詢的不受信任資料。LDAP 跳脫有兩種形式：LDAP 搜尋編碼，以及 LDAP DN（辨別名稱）編碼。正確的跳脫方式取決於你是在清理搜尋篩選器的輸入，還是把 DN 當作類似使用者名稱的憑證來存取某項資源。

搜尋篩選器中允許出現、且必須跳脫的部分「特殊」字元包括：

```text
* ( ) \ NUL
```

關於搜尋篩選器跳脫的更多資訊，請參閱 [RFC4515](https://datatracker.ietf.org/doc/html/rfc4515#section-3)。

#### 安全的 Java 跳脫範例

以下範例以允許清單驗證 `userSN`。在 Java 預設的[預先定義字元類別](https://docs.oracle.com/javase/8/docs/api/java/util/regex/Pattern.html#predef)下，它接受 ASCII 字母、數字、底線與空白字元（包括 tab 與換行）；`*` 也允許空字串。這個示意性的規則並不是針對人名的通用驗證政策。請選擇符合應用程式需求的允許清單，並對該受限集合之外的值套用適當的 LDAP 跳脫。

```java
// String userSN = "Sherlock Holmes"; // Valid
// ... beginning of LDAPInjection.searchRecord()...
sc.setSearchScope(SearchControls.SUBTREE_SCOPE);
String base = "dc=example,dc=com";

if (!userSN.matches("[\\w\\s]*")) {
 throw new IllegalArgumentException("Invalid input");
}

String filter = "(sn = " + userSN + ")";
// ... remainder of LDAPInjection.searchRecord()... 
```

當資料庫欄位必須包含特殊字元時，關鍵在於確保真實資料以經過清理的形式儲存在資料庫中，並且在進行驗證或比對之前，先對任何使用者輸入進行正規化。在缺乏完整的正規化與以允許清單為基礎的例行程序時，不建議使用在 JNDI 與 LDAP 中具有特殊意義的字元。特殊字元必須先轉換為經過清理的安全值，才能加入用來驗證輸入的允許清單表達式。同樣地，使用者輸入的正規化應在驗證步驟之前進行（來源：[Prevent LDAP injection](https://wiki.sei.cmu.edu/confluence/spaces/flyingpdf/pdfpageexport.action?pageId=88487534)）。

[OWASP ESAPI `Encoder` API](https://javadoc.io/static/org.owasp.esapi/esapi/2.7.0.0/org/owasp/esapi/Encoder.html) 提供 `encodeForLDAP(String)` 用於搜尋篩選器的值，以及 `encodeForDN(String)` 用於辨別名稱的值。請依該值將被使用的 LDAP 情境選擇對應的方法。

#### 不安全與安全的 Java LDAP 查詢組建方式

❌ **不安全的範例（易受 LDAP 注入攻擊）**

```java
// User input directly concatenated into the filter
String filter = "(&(uid=" + userInput + ")(objectClass=person))";
NamingEnumeration<SearchResult> results =
    ctx.search("ou=users,dc=example,dc=com", filter, controls);


✅ Secure Example (using parameterized filter)

// User input safely passed as a parameter
String filter = "(&(uid={0})(objectClass=person))";
NamingEnumeration<SearchResult> results =
    ctx.search("ou=users,dc=example,dc=com", filter, new Object[]{ userInput }, controls);
```

#### 安全的 C Sharp .NET TBA 範例

[.NET AntiXSS](https://blogs.msdn.microsoft.com/securitytools/2010/09/30/antixss-4-0-released/)（現在的 Encoder 類別）具有 LDAP 編碼函式，包括 `Encoder.LdapFilterEncode(string)`、`Encoder.LdapDistinguishedNameEncode(string)` 與 `Encoder.LdapDistinguishedNameEncode(string, bool, bool)`。

`Encoder.LdapFilterEncode` 依據 [RFC4515](https://datatracker.ietf.org/doc/html/rfc4515) 對輸入編碼，不安全的值會被轉換為 `\XX`，其中 `XX` 是該不安全字元的表示值。

辨別名稱的屬性值請使用 `Encoder.LdapDistinguishedNameEncode`。在 [DN 字串跳脫](https://datatracker.ietf.org/doc/html/rfc4514#section-2.4)中，`\XX` 以兩位十六進位數字表示一個被跳脫的位元組；部分特殊字元則可改為在前面加上反斜線。開頭的空格或 `#` 以及結尾的空格都必須跳脫。開頭的 `#` 後面接十六進位數字對，代表以基本編碼規則（Basic Encoding Rules，BER）編碼的整個屬性值，而不是個別字元的跳脫。

另外也提供 `LdapDistinguishedNameEncode(string, bool, bool)`，讓你可以關閉開頭或結尾字元的跳脫規則，例如當你要把跳脫後的辨別名稱片段串接到完整辨別名稱的中間時。

### 防禦選項 2：使用能自動防範 LDAP 注入的框架

#### 安全的 .NET 範例

我們建議在 DotNet 中使用 [LINQ to LDAP](https://www.nuget.org/packages/LinqToLdap/)（適用於 .NET Framework 4.5 或更低版本，[直到它被更新為止](https://github.com/madhatter22/LinqToLdap/issues/31)）。它在組建 LDAP 查詢時提供自動的 LDAP 編碼。
請參閱專案儲存庫中的 [Readme 檔案](https://github.com/madhatter22/LinqToLdap/blob/master/README.md)。

## 額外防禦

除了採用兩種主要防禦之一外，我們還建議採用以下所有額外防禦，以提供縱深防禦（defense in depth）。這些額外防禦是：

- **最小權限**
- **允許清單輸入驗證**

### 最小權限

為了將 LDAP 注入攻擊成功時可能造成的損害降到最低，你應該盡量減少指派給環境中 LDAP 繫結帳號的權限。

### 啟用繫結驗證

經過驗證的 LDAP 繫結（bind）會建立一個[已驗證的授權狀態](https://datatracker.ietf.org/doc/html/rfc4513#section-5.1.3)；它並不能防止使用者輸入改變應用程式所組建的搜尋篩選器。即使應用程式是以有效憑證進行繫結，仍應持續套用[主要的注入防禦](#primary-defenses)，包括[搜尋篩選器跳脫](https://datatracker.ietf.org/doc/html/rfc4515#section-3)。

使用名稱／密碼驗證時，繫結之前應拒絕空密碼。名稱不為空但密碼為空的情況，可能執行[未驗證繫結](https://datatracker.ietf.org/doc/html/rfc4513#section-5.1.2)，建立的是匿名授權；在這種情況下即使結果成功，也不能證明使用者的身分。請要求對受保護的目錄資料進行已驗證的存取，並使用最小權限的繫結帳號。

### 允許清單輸入驗證

輸入驗證可用來在輸入傳入 LDAP 查詢之前，偵測未經授權的輸入。更多資訊請參閱 [Input Validation Cheat Sheet](Input_Validation_Cheat_Sheet.md)。

## 如何測試此問題

### 程式碼審查期間

確認每一個送進 LDAP 查詢的不受信任輸入都已[正確跳脫](LDAP_Injection_Prevention_Cheat_Sheet.md#defense-option-1-escape-all-variables-using-the-right-ldap-encoding-function)。

### 自動化攻擊

OWASP [ZAP](https://www.zaproxy.org/) 等工具具有可偵測 LDAP 注入的模組。

## 參考資料

- [RFC 4515: LDAP String Representation of Search Filters](https://datatracker.ietf.org/doc/html/rfc4515)
- [RFC 4514: LDAP String Representation of Distinguished Names](https://datatracker.ietf.org/doc/html/rfc4514)
