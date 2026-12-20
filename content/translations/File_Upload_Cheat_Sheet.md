# File Upload Cheat Sheet

## 簡介

檔案上傳已成為任何應用程式中越來越重要的一環，使用者可以上傳自己的照片、履歷，或展示所參與專案的影片。應用程式應該能夠抵擋偽造與惡意的檔案，以保護應用程式與使用者的安全。

簡而言之，要達成安全的檔案上傳實作，應遵循以下原則：

- **列出允許的副檔名。只允許業務功能所需、且安全的副檔名**
    - **確保在驗證副檔名之前，已先套用[輸入驗證](Input_Validation_Cheat_Sheet.md#file-upload-validation)。**
- **驗證檔案類型，不要信任 [Content-Type 標頭](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Content-Type)，因為它可以被偽造**
- **將檔名改為由應用程式產生的名稱**
- **設定檔名長度上限。可能的話，限制允許的字元**
- **設定檔案大小上限**
- **只允許已授權的使用者上傳檔案**
- **將檔案存放在另一台伺服器上。若無法做到，則存放在網站根目錄（webroot）之外**
    - **若檔案需公開存取，請使用在應用程式內對應到檔名的處理常式（someid -> file.ext）**
- **若有可用的防毒軟體或沙箱，請將檔案送入檢查，以驗證其不含惡意資料**
- **若為適用的類型（PDF、DOCX 等），請將檔案經過 CDR（Content Disarm & Reconstruct，內容解除武裝與重建）處理**
- **確保所使用的任何函式庫都已安全設定並保持更新**
- **保護檔案上傳免受 [CSRF](Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.md) 攻擊**

## 檔案上傳威脅

為了評估並確切知道該實作哪些控制措施，了解你所面對的威脅對於保護你的資產至關重要。以下各節希望能呈現檔案上傳功能所伴隨的風險。

### 惡意檔案

攻擊者出於惡意目的傳送檔案，例如：

1. 利用檔案解析器或處理模組中的漏洞（_例如_ [ImageTrick Exploit](https://imagetragick.com/)、[XXE](https://owasp.org/www-community/vulnerabilities/XML_External_Entity_%28XXE%29_Processing)）
2. 利用檔案進行網路釣魚（_例如_ 求職表單）
3. 傳送 ZIP 炸彈、XML 炸彈（又稱為 billion laughs 攻擊），或單純傳送巨大的檔案，以填滿伺服器儲存空間，妨礙並損害伺服器的可用性
4. 覆寫系統上既有的檔案
5. 用戶端的主動內容（XSS、CSRF 等），若檔案可被公開取得，可能危害其他使用者。

### 公開檔案取得

如果上傳的檔案可被公開取得，還需要處理額外的威脅：

1. 公開洩漏其他檔案
2. 以請求大量檔案的方式發動 DoS 攻擊。請求很小，但回應卻大得多
3. 可能被視為非法、冒犯或危險的檔案內容（_例如_ 個人資料、受著作權保護的資料等），這會讓你成為這類惡意檔案的託管者。

## 檔案上傳防護

驗證使用者內容並沒有萬靈丹。實作縱深防禦的做法，是讓上傳流程更困難、並更貼合服務需求與要求的關鍵。同時實作多種技術是關鍵且建議的做法，因為沒有任何單一技術足以保護服務。

### 副檔名驗證

請確保驗證是在檔名解碼之後進行，並設置適當的過濾器，以避免某些已知的繞過手法，例如：

- 雙重副檔名，_例如_ `.jpg.php`，這很容易繞過正規表示式 `\.jpg`
- 空位元組（null byte），_例如_ `.php%00.jpg`，其中 `.jpg` 被截斷，`.php` 成為新的副檔名
- 大小寫操弄，_例如_ `.pHp`、`.phP`，以繞過區分大小寫的封鎖清單過濾器
- 視設定而定，可能對應到相同伺服器端直譯器的替代副檔名，_例如_ PHP 的 `.phtml`、`.php5`、`.pht`，或 Java/.NET 的 `.jsp`/`.jspx`、`.asp`/`.aspx`（[PortSwigger](https://portswigger.net/web-security/file-upload)）
- Windows NTFS 替代資料流（Alternate Data Streams），_例如_ `shell.asp:.jpg` 或 `shell.php::$DATA`，其中冒號被解讀為資料流分隔符號，實際在磁碟上建立的檔案採用冒號之前的副檔名 - 請拒絕任何含有冒號（`:`）的檔名（[OWASP - Unrestricted File Upload](https://owasp.org/www-community/vulnerabilities/Unrestricted_File_Upload)）
- 未經適當測試與充分審查的通用不良正規表示式。除非你對此主題有足夠的知識，否則不要自行打造邏輯。

請參考 [Input Validation CS](Input_Validation_Cheat_Sheet.md)，以正確解析與處理副檔名。

#### 列出允許的副檔名

確保只使用_對業務關鍵_的副檔名，不允許任何_非必要_的副檔名類型。例如，若系統需要：

- 圖片上傳，允許一種經同意、符合業務需求的類型；
- 履歷上傳，允許 `docx` 與 `pdf` 副檔名。

根據應用程式的需求，確保使用**危害最小**且**風險最低**的檔案類型。

#### 封鎖副檔名

找出可能有害的檔案類型，並封鎖你認為對服務有害的副檔名。

請注意，單獨封鎖特定副檔名是一種薄弱的保護方式。[Unrestricted File Upload 漏洞](https://owasp.org/www-community/vulnerabilities/Unrestricted_File_Upload)一文描述了攻擊者可能如何嘗試
繞過這類檢查。

### Content-Type 驗證

_上傳檔案的 Content-Type 是由使用者提供的，因此不可信任，因為它很容易被偽造。雖然不應依賴它來確保安全，但它可以作為快速檢查，防止使用者不小心上傳類型錯誤的檔案。_

除了定義上傳檔案的副檔名之外，也可以檢查其 MIME 類型，以快速防護簡單的檔案上傳攻擊。

最好採用允許清單的做法；否則也可以採用拒絕清單的做法。

### 檔案簽章驗證

搭配 [Content-Type 驗證](#content-type-validation)，可以檢查檔案的簽章，並對照預期應收到的檔案進行驗證。

> 不應單獨使用此方式，因為繞過它相當常見且容易。

### 檔名安全

檔名可能以多種方式危害系統，不論是使用不可接受的字元，或使用特殊與受限的檔名。對於 Windows，請參考以下 [MSDN 指南](https://docs.microsoft.com/en-us/windows/win32/fileio/naming-a-file?redirectedfrom=MSDN#naming-conventions)。若要更廣泛地了解不同檔案系統及其處理檔案的方式，請參考 [Wikipedia 的 Filename 頁面](https://en.wikipedia.org/wiki/Filename)。

為了避免上述威脅，建立一個**隨機字串**作為檔名（例如產生 UUID/GUID）是不可或缺的。如果業務需求要求保留檔名，則應針對用戶端（_例如_ 導致 XSS 與 CSRF 攻擊的主動內容）與後端（_例如_ 覆寫或建立特殊檔案）的攻擊向量進行適當的輸入驗證。應根據儲存檔案的系統考量檔名長度限制，因為每個系統都有各自的檔名長度限制。如果需要使用者的檔名，請考慮實作以下措施：

- 實作最大長度
- 將字元限制在特定的允許子集，例如英數字元、連字號、空格與句點
    - 考慮告知使用者什麼是可接受的檔名。
    - 限制開頭的句點（隱藏檔）與連續的句點（目錄遍歷）。字元規則本身無法防止目錄遍歷，因此還要依照 [Path Traversal Prevention Cheat Sheet](Path_Traversal_Prevention_Cheat_Sheet.md) 的說明檢查最終路徑。
    - 限制使用開頭的連字號或空格，讓使用 shell 腳本處理檔案時更安全。
    - 如果無法做到，則將可能危害儲存與使用這些檔案的框架與系統的危險字元列入封鎖清單。

在 Windows/NTFS 上，視檔案系統設定而定，長檔名可能有 [8.3 短檔名別名](https://learn.microsoft.com/en-us/windows/win32/fileio/naming-a-file#short-vs-long-names)。不要假設別名一定存在，或具有特定的拼法。如果覆寫或衝突檢查只驗證使用者提供的長檔名，那麼能夠預測既有敏感檔案短別名的攻擊者，就可能直接引用它來覆寫該檔案，繞過精確檔名或副檔名檢查。如上所建議在伺服器端產生儲存的檔名，可以消除這項風險，因為攻擊者不再能控制所針對的檔案。停用[短檔名建立](https://learn.microsoft.com/en-us/windows-server/administration/windows-commands/fsutil-behavior#parameters)可以防止新增別名；但不會移除既有的別名。在依賴此設定之前，請另外評估既有的短檔名：Microsoft 記載了[移除與相容性檢查](https://learn.microsoft.com/en-us/windows-server/administration/windows-commands/fsutil-8dot3name)，包括移除前的備份預防措施。

### 檔案內容驗證

如[公開檔案取得](#public-file-retrieval)一節所述，檔案內容可能包含惡意、不當或非法的資料。

根據預期的類型，可以套用特定的檔案內容驗證：

- 對於**圖片**，請解碼並重新編碼為允許的圖片格式，並明確[移除不必要的中繼資料](https://imagemagick.org/command-line-options/#strip)。重寫並不保證能移除所有惡意內容，而且圖片處理器本身就在處理不受信任的輸入。請使用最新的函式庫，並搭配[受限的格式、資源限制與沙箱](https://imagemagick.org/security-policy/#other)。[Server-Side Document and Media Rendering Cheat Sheet](Server_Side_Document_and_Media_Rendering_Cheat_Sheet.md) 涵蓋了強化 ImageMagick 與其他轉換器的方法。
- 對於 **Microsoft 文件**，使用 [Apache POI](https://poi.apache.org/) 有助於驗證上傳的文件。
- 對於 **PDF 檔案**，副檔名與簽章檢查無法偵測主動內容：該格式允許 JavaScript 動作、啟動動作（launch action）與嵌入檔案（[ISO 32000-1，第 7.11.4 與 12.6.4 節](https://opensource.adobe.com/dc-acrobat-sdk-docs/pdfstandards/PDF32000_2008.pdf)）。在其他使用者能開啟檔案之前，請以 CDR 移除這些內容。
- 不建議使用 **ZIP 檔案**，因為它們可以包含各種類型的檔案，而且與之相關的攻擊向量眾多。

檔案上傳服務應允許使用者檢舉非法內容，也應允許著作權擁有者檢舉濫用。

如果資源充足，應在公開檔案之前，於沙箱環境中進行人工檔案審查。

在審查中加入一些自動化可能有所幫助，但這是一個嚴苛的過程，使用前應充分研究。有些服務（_例如_ Virus Total）提供 API，可針對已知的惡意檔案雜湊值掃描檔案。有些框架可以檢查並驗證原始內容類型，並對照預先定義的檔案類型進行驗證，例如 [ASP.NET Drawing Library](https://docs.microsoft.com/en-us/dotnet/api/system.drawing.imaging.imageformat)。請留意公開服務所造成的資料外洩威脅與資訊蒐集。

### 檔案儲存位置

儲存檔案的位置必須依據安全與業務需求來選擇。以下各點依安全優先順序排列，且是包含式的：

1. 將檔案存放在**不同的主機**上，使服務使用者的應用程式，與處理檔案上傳及儲存的主機之間達成完全的職責分離。
2. 將檔案存放在**網站根目錄之外**，且僅允許管理存取。
3. 將檔案存放在**網站根目錄之內**，並且只設定寫入權限。
   - 如果需要讀取存取，則必須設定適當的控制措施（_例如_ 內部 IP、已授權的使用者等）

以經過研究的方式將檔案儲存在資料庫中，是另一項技術。這有時用於自動備份流程、對抗非檔案系統的攻擊，以及權限問題。作為代價，這會（在某些情況下）帶來效能問題、資料庫及其備份的儲存考量，並且開啟了 SQLi 攻擊的大門。只有在團隊中有資料庫管理員（DBA），且這個流程被證明比儲存在檔案系統更好時，才建議這麼做。

請注意，攻擊者可能嘗試將網頁伺服器設定檔（_例如_ `.htaccess`、`web.config`）上傳到上傳目錄。如果網頁伺服器允許以目錄為單位的設定覆寫，這類檔案就可能被用來改變該目錄處理檔案類型的方式，例如把原本無害的副檔名對應為由伺服器執行。作為第二層防禦，除了如上建議將檔案存放在網站根目錄之外，也請在網頁伺服器層級停用上傳目錄的目錄級設定覆寫（_例如_ Apache `AllowOverride None`、鎖定 IIS 的處理常式對應）。

> 有些檔案在上傳之後會被以電子郵件寄出或處理，而不會儲存在伺服器上。在對它們執行任何動作之前，務必先執行本文所討論的安全措施。

### 使用者權限

在存取任何檔案上傳服務之前，應針對上傳檔案的使用者在兩個層級進行適當的驗證：

- 驗證（Authentication）層級
    - 使用者應為已註冊的使用者，或可識別的使用者，以便對其上傳能力設定限制
- 授權（Authorization）層級
    - 使用者應具備存取或修改檔案的適當權限

### 檔案系統權限

> 依最小權限原則設定檔案權限。

檔案應以下列方式儲存，以確保：

- 只有允許的系統使用者能夠讀取檔案
- 只為檔案設定必要的模式
    - 如果需要執行，則作為安全最佳實務，執行之前必須先掃描檔案，以確保沒有巨集或隱藏的腳本。

### 上傳與下載限制

應用程式應為上傳服務設定適當的大小限制，以保護檔案儲存容量。如果系統將要解壓縮或處理檔案，則應在完成解壓縮之後，再考量檔案大小限制，並使用安全的方法計算 zip 檔案的大小。關於這點，請參閱如何[安全地從 ZipInputStream 解壓縮檔案](https://wiki.sei.cmu.edu/confluence/display/java/IDS04-J.+Safely+extract+files+from+ZipInputStream)，ZipInputStream 是 Java 處理 ZIP 檔案的輸入串流。

如果有提供下載服務，應用程式也應為其設定適當的請求限制，以保護伺服器免受 DoS 攻擊。

## Java 程式碼片段

由 Dominique 撰寫、針對特定文件類型的 Java [Document Upload Protection](https://github.com/righettod/document-upload-protection) 儲存庫。

## 參考資料

- [Microsoft: Upload Files in ASP.NET Core](https://learn.microsoft.com/en-us/aspnet/core/mvc/models/file-uploads?view=aspnetcore-6.0)
- [CWE-434: Unrestricted Upload of File with Dangerous Type](https://cwe.mitre.org/data/definitions/434.html)
