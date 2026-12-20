# HTTP 請求走私防範 Cheat Sheet

## 簡介

多數應用程式前方至少有一個前端元件，例如 CDN、負載平衡器、反向代理或網頁應用程式防火牆（WAF），它們透過共用且重複使用的連線，將請求轉送到後端伺服器。在本文中，前端與後端指的是請求路徑上的這些伺服器，也就是 [RFC 9110](https://www.rfc-editor.org/rfc/rfc9110.html#section-3.7) 所稱的出站（outbound）與入站（inbound）端，而不是瀏覽器程式碼與伺服器程式碼。雙方必須對每個請求在哪裡結束達成一致。當雙方看法不同時，攻擊者可以送出一個請求，前端視為單一請求，後端卻視為兩個請求。多出來的部分會被接在該連線上之後的任何內容前面，而那可能是另一位使用者的請求（[RFC 9112: Request Smuggling](https://www.rfc-editor.org/rfc/rfc9112.html#section-11.2)、[CWE-444](https://cwe.mitre.org/data/definitions/444.html)）。

視應用程式而定，這可能讓攻擊者繞過僅由前端實施的存取控制、擷取其他使用者的請求，以及汙染快取（[PortSwigger: Exploiting HTTP request smuggling](https://portswigger.net/web-security/request-smuggling/exploiting#using-http-request-smuggling-to-bypass-front-end-security-controls)）。根本原因在於各元件解析訊息分界（framing）的方式，因此下列防禦的重點是消除歧義，而不是過濾酬載（payload）。

## 失去同步（Desync）如何發生

以下是各元件可能出現分歧的常見方式，並非完整清單。更廣泛地說，任何兩個元件在解讀請求上的差異，都可能導致請求走私。寬鬆的解析會造成這些差異。

- **Content-Length 與 Transfer-Encoding 不一致。** HTTP/1.1 請求本文是由 `Content-Length` 或 `Transfer-Encoding: chunked` 來界定。如果請求同時帶有兩者，或帶有一個某元件接受而另一元件忽略的 `Transfer-Encoding` 值，雙方可能選用不同的長度（[RFC 9112: Message Body Length](https://www.rfc-editor.org/rfc/rfc9112.html#section-6.3)）。[PortSwigger](https://portswigger.net/web-security/request-smuggling#how-to-perform-an-http-request-smuggling-attack) 依雙方各自採用哪個標頭，將這些情況稱為 CL.TE 與 TE.CL；當雙方都支援 `Transfer-Encoding`，但其中一方可被誘導忽略其經過混淆的版本時，稱為 TE.TE。
- **HTTP/2 被降級為 HTTP/1.1。** HTTP/2 的訊框（frame）自帶長度，但前端若為了後端而將請求改寫成 HTTP/1.1，可能會把 `content-length` 或 `transfer-encoding` 標頭，或內含 CR 或 LF 的標頭值一併傳遞下去，進而決定後端的分界方式（[PortSwigger: HTTP/2 desync attacks](https://portswigger.net/research/http2)）。
- **伺服器忽略了它未預期的本文。** 如果後端不讀取通常沒有本文的端點（例如靜態檔案或重新導向）之請求本文，未讀取的位元組會被當成下一個請求。其中某些情況可以從受害者的瀏覽器觸發，進而汙染瀏覽器自己與該網站之間的連線（[PortSwigger: Browser-powered desync attacks](https://portswigger.net/research/browser-powered-desync-attacks)）。
- **換行符號的解析方式不同。** 一個元件可能接受單獨的 LF 作為一行的結尾，另一個元件卻允許它出現在標頭值中，因此兩者看到的標頭不同，而隱藏在其中一方的 `Content-Length` 可能在另一方界定本文（[Zeyu: HTTP Request Smuggling in the Multiverse of Parsing Flaws](https://infosec.zeyu2001.com/2022/http-request-smuggling-in-the-multiverse-of-parsing-flaws)）。

## 防範

這些控制措施大多位於代理伺服器、負載平衡器或 HTTP 伺服器中，而非應用程式程式碼。管理員選擇並設定這些元件，使其嚴格解析，而這些元件的開發者則負責實作分界規則。應用程式開發人員主要需要確保伺服器讀取每個請求本文、發生錯誤時關閉連線，並在應用程式本身實施授權。

### 端到端使用 HTTP/2

只要前端與後端都支援，就在兩者之間以及面向用戶端的連線都使用 HTTP/2，並關閉降級為 HTTP/1.1 的功能。HTTP/2 使用訊框而非 `Content-Length` 或 `Transfer-Encoding` 來界定請求（[PortSwigger: How to prevent HTTP request smuggling](https://portswigger.net/web-security/request-smuggling#how-to-prevent-http-request-smuggling-vulnerabilities)）。仍應依下文所述驗證任何 `content-length` 值，並在任何剩餘的 HTTP/1.1 跳點（hop）上套用 HTTP/1.1 的分界規則。

### 拒絕含糊不清的 HTTP/1.1 分界

在每個元件中套用 [RFC 9112](https://www.rfc-editor.org/rfc/rfc9112.html#section-6.1) 的分界規則，並且在規範允許選擇時，優先採用嚴格的選項：

- 拒絕同時帶有 `Content-Length` 與 `Transfer-Encoding` 的請求。如果元件選擇處理它，則必須只使用 `Transfer-Encoding`；轉送該請求的中介者必須先移除收到的 `Content-Length` 欄位，並在轉送前處理 `Transfer-Encoding`。無論哪種做法，回應後都要關閉連線。
- 當存在 `Transfer-Encoding` 且 `chunked` 不是最後一個編碼時，回應 `400 (Bad Request)` 並關閉連線（[RFC 9112 section 6.3](https://www.rfc-editor.org/rfc/rfc9112.html#section-6.3)）。
- 將無效的 `Content-Length`（包括多個不同的值）視為無法復原的錯誤。
- 對於標頭欄位名稱與冒號之間有空白（例如 `Transfer-Encoding : chunked`）、使用過時的換行摺疊（obsolete line folding），或在請求行或標頭中出現單獨的 CR 或單獨的 LF 的請求，回應 `400 (Bad Request)` 並關閉連線。無法辨識這類經過混淆的 `Transfer-Encoding` 標頭的元件，根本看不到它，這就是 `TE.TE` 能繞過上述規則的原因（[RFC 9112 section 5.1](https://www.rfc-editor.org/rfc/rfc9112.html#section-5.1)、[section 5.2](https://www.rfc-editor.org/rfc/rfc9112.html#section-5.2)、[section 2.2](https://www.rfc-editor.org/rfc/rfc9112.html#section-2.2)）。

讓前端正規化或拒絕含糊不清的請求，並讓後端拒絕任何仍然含糊的請求並關閉連線（[PortSwigger](https://portswigger.net/web-security/request-smuggling#how-to-prevent-http-request-smuggling-vulnerabilities)）。

### 驗證被降級的請求

如果必須將 HTTP/2 轉換為 HTTP/1.1，請在轉送前將結果當作 HTTP/1.1 請求進行驗證（[RFC 9113: Field Validity](https://www.rfc-editor.org/rfc/rfc9113.html#section-8.2.1)）：

- 如果標頭值包含 CR、LF 或 NUL，或以空白開頭或結尾，或標頭名稱包含冒號（偽標頭開頭的那個冒號除外）、大寫字元，或 0x00-0x20 或 0x7F-0xFF 範圍內的任何字元（涵蓋空白、控制字元與非 ASCII 位元組），則將該 HTTP/2 請求視為格式錯誤。
- 如果 HTTP/2 請求包含 `transfer-encoding` 或其他連線專屬（connection-specific）標頭，則視為格式錯誤，但唯一值為 `trailers` 的 `TE` 標頭欄位除外（[RFC 9113: Connection-Specific Header Fields](https://www.rfc-editor.org/rfc/rfc9113.html#section-8.2.2)）。
- 如果 `content-length` 與 DATA 訊框的長度不符，則視為格式錯誤（[RFC 9113: Malformed Messages](https://www.rfc-editor.org/rfc/rfc9113.html#section-8.1.1)）。

### 防禦性地處理連線

- 依每個請求宣告的長度讀取或丟棄其本文，即使端點會忽略本文也一樣。絕不要假設請求沒有本文（[PortSwigger](https://portswigger.net/web-security/request-smuggling#how-to-prevent-http-request-smuggling-vulnerabilities)）。
- 在發生分界錯誤，或處理請求時發生伺服器層級的例外後，應關閉連線而不是重複使用。
- 停用後端連線的重複使用可以限制部分攻擊，但無法阻止請求穿隧（request tunneling），而且會損害效能，因此可能不值得，也不應單獨依賴。
- 讓代理伺服器、負載平衡器與伺服器保持更新，並查閱各產品自身的文件，了解它如何處理含糊不清的請求，以及哪些設定能使其嚴格。

## 這些控制措施未涵蓋的範圍

- 請求走私會繞過僅由前端實施的控制，因為被走私的請求根本不會經過它們。[RFC 9112 Section 11.2](https://www.rfc-editor.org/rfc/rfc9112.html#section-11.2) 描述了這類針對訊息分界的攻擊。除了代理伺服器或 WAF 之外，也要在應用程式中實施授權。
- 失去同步可能讓共用快取被另一位使用者的回應汙染。關於快取金鑰與應快取的內容，請參閱 [Web Cache Security Cheat Sheet](Web_Cache_Security_Cheat_Sheet.md)。
- 透過應用程式寫入回應之值中的 CR 與 LF 進行的標頭注入，是相關但獨立的問題。

## 測試

請透過與正式環境相同的 CDN、負載平衡器與代理伺服器鏈進行測試，因為此漏洞出在這些元件之間的分歧。[PortSwigger](https://portswigger.net/web-security/request-smuggling/finding#finding-http-request-smuggling-vulnerabilities-using-timing-techniques) 描述了以時間差為基礎的探測方式。某些探測可能干擾有漏洞系統上其他使用者的請求，因此應盡可能在非正式環境中測試。

## 參考資料

- [RFC 9112: HTTP/1.1, Section 6.3 Message Body Length](https://www.rfc-editor.org/rfc/rfc9112.html#section-6.3)
- [RFC 9113: HTTP/2, Section 8.2 HTTP Fields](https://www.rfc-editor.org/rfc/rfc9113.html#section-8.2)
- [CWE-444: Inconsistent Interpretation of HTTP Requests](https://cwe.mitre.org/data/definitions/444.html)
