# 第三方 JavaScript 管理 Cheat Sheet

## 簡介

標籤（tag），又稱行銷標籤、分析標籤等，是網頁上的小段 JavaScript。在 JavaScript 被停用時，它們也可以是 HTML 圖片元素。它們存在的原因，是蒐集網路使用者的行為與瀏覽情境資料，供網頁擁有者用於行銷。

第三方供應商的 JavaScript 標籤（以下稱**標籤**）可分為兩種類型：

- 使用者介面標籤。
- 分析標籤。

使用者介面標籤必須在用戶端執行，因為它們會改變 DOM；例如顯示對話框或圖片、變更文字等。

分析標籤會把資訊送回行銷資訊資料庫；這些資訊包括使用者剛剛執行了什麼動作、瀏覽器中繼資料、位置資訊、頁面中繼資料等。分析標籤的理由，是把來自使用者瀏覽器 DOM 的資料提供給供應商，以進行某種形式的行銷分析。這些資料可以是 DOM 中任何可取得的內容。這些資料用於使用者導覽與點擊流（clickstream）分析、識別使用者以決定要進一步顯示的內容等，以及各種行銷分析功能。

**主站（host）** 一詞指的是使用者前往的原始網站，例如購物或新聞網站，該網站包含或擷取並執行第三方 JavaScript 標籤，以對使用者行為進行行銷分析。

## 主要風險

最大的單一風險，是第三方 JavaScript 伺服器遭到入侵，並且在原本的標籤 JavaScript 中被注入惡意 JavaScript。請參閱 [RiskIQ 對 2018 年 Ticketmaster 事件的報告](https://www.globenewswire.com/fr/news-release/2018/07/10/1535094/0/en/RiskIQ-Finds-Ticketmaster-Breach-Part-of-Massive-Credit-Card-Skimming-Campaign-Affecting-over-800-e-Commerce-Sites.html)。

在網頁應用程式中呼叫第三方 JS 程式碼，需要特別考量 3 項風險：

1. 失去對用戶端應用程式變更的控制，
2. 在用戶端系統上執行任意程式碼，
3. 敏感資訊洩漏或外洩給第三方。

### 風險 1：失去對用戶端應用程式變更的控制

這項風險的產生，是因為通常無法保證託管在第三方的程式碼，在開發人員與測試人員看來會維持不變：第三方程式碼隨時可能推出新功能，因此可能破壞介面或資料流，並使你的應用程式對其使用者／客戶的可用性暴露於風險之中。

典型的防禦包括但不限於：自行鏡像指令碼（以防止第三方進行更動）、子資源完整性（sub-resource integrity，以啟用瀏覽器層級的攔截），以及第三方程式碼的安全傳輸（以防止傳輸中遭到修改）。詳細內容見下文。

### 風險 2：在用戶端系統上執行任意程式碼

關於易受攻擊之第三方整合的原始研究，請參閱 [Randy Westergren 對廣告網路的發現](https://randywestergren.com/widespread-xss-vulnerabilities-ad-network-code-affecting-top-tier-publishers-retailers/)。

這項風險的產生，是因為第三方 JavaScript 程式碼在整合進網站／應用程式之前，很少由呼叫方審查。當用戶端到達託管網站／應用程式時，這些第三方程式碼就會被執行，因此授予了第三方與使用者完全相同的權限（類似 [XSS 攻擊](https://owasp.org/www-community/attacks/xss/)）。

在進入正式環境之前所進行的任何測試，其有效性都會有所降低，包括應用程式安全測試（Application Security Testing，AST），例如[靜態應用程式安全測試（SAST）](https://owasp.org/www-community/Source_Code_Analysis_Tools)、[動態應用程式安全測試（DAST）](https://owasp.org/www-community/Vulnerability_Scanning_Tools)，以及[互動式應用程式安全測試（IAST）](https://owasp.org/www-project-devsecops-guideline/latest/02c-Interactive-Application-Security-Testing)。

雖然普遍認為第三方蓄意注入惡意程式碼的機率很低，但仍有在組織的伺服器遭到入侵之後，第三方程式碼被惡意注入的案例（例如：Yahoo，2014 年 1 月）。

因此仍應評估這項風險，特別是當第三方沒有提供任何文件，證明它實施的安全措施優於、或至少等同於呼叫它的組織本身時。另一個例子是，託管第三方 JavaScript 程式碼的網域因為維護它的公司破產或開發者放棄專案而過期。惡意行為者便可以重新註冊該網域並發布惡意程式碼。

典型的防禦包括但不限於：

- 自行鏡像指令碼（以防止第三方進行更動），
- [子資源完整性](https://developer.mozilla.org/en-US/docs/Web/Security/Subresource_Integrity)（以啟用瀏覽器層級的攔截），
- 第三方程式碼的安全傳輸（以防止傳輸中遭到修改），以及各種類型的沙箱（sandboxing）。詳細內容見下文。
- ...

### 風險 3：敏感資訊洩漏給第三方

[ClearSky 對 Magecart 的原始調查](https://www.clearskysec.com/magecart/)記錄了透過注入的 JavaScript 竊取付款資料的情況。

當網站／應用程式呼叫第三方指令碼時，瀏覽器會直接聯繫第三方伺服器。預設情況下，請求會包含所有一般的 HTTP 標頭。除了瀏覽器的來源 IP 位址之外，第三方還會取得其他資料，例如參照來源（referrer，在非 https 請求中）以及第三方先前設定的任何 cookie，例如在造訪另一個同樣呼叫該第三方指令碼的組織網站時所設定的。

在許多情況下，這讓第三方得以直接取得關於該組織的使用者／客戶／用戶端的資訊。此外，如果第三方與其他實體共用該指令碼，它也會從所有其他實體蒐集次級資料，因此不僅知道該組織的訪客是誰，還知道他們與哪些其他組織有互動。

一個典型的例子，是目前主要新聞／媒體網站呼叫第三方程式碼（通常用於廣告引擎、統計與 JavaScript API）的情況：任何造訪這些網站的使用者，也同時把這次造訪告知了第三方。在許多情況下，第三方還會得知每位使用者具體點擊了哪些新聞文章（洩漏是透過 HTTP 的 referrer 欄位發生），進而可以建立更深入的個人檔案。

典型的防禦包括但不限於：自行鏡像指令碼（以防止 HTTP 請求洩漏給第三方）。使用者可以透過隨機點擊洩漏資訊的網站／應用程式（例如媒體／新聞網站）上的連結，來降低被建立個人檔案的程度。詳細內容見下文。

## 第三方 JavaScript 部署架構

**標籤**有三種基本的部署機制。這些機制可以彼此結合。

### 頁面上的供應商 JavaScript

這是由供應商把 JavaScript 提供給主站，主站再把它放在主站頁面上的做法。為了安全，主站公司必須審查程式碼是否有任何弱點，例如 [XSS 攻擊](https://owasp.org/www-community/attacks/xss/)，或惡意行為，例如把敏感資料從 DOM 傳送到惡意網站。這通常很困難，因為 JavaScript 通常經過混淆（obfuscated）。

```html
<!-- Some host, e.g. foobar.com, HTML code here -->
<html>
<head></head>
    <body>
        ...
        <script type="text/javascript">/* 3rd party vendor javascript here */</script>
    </body>
</html>
```

### 向供應商請求 JavaScript

這是由主站頁面上的一行或幾行程式碼，各自直接向供應商網站請求一個 JavaScript 檔案或 URL。在建立主站頁面時，開發人員會加入供應商提供的程式碼，由它們去請求供應商的 JavaScript。每次存取該頁面時，都會向供應商網站請求該 JavaScript，然後在使用者的瀏覽器中執行。

```html
<!-- Some host, e.g. foobar.com, HTML code here -->
<html>
    <head></head>
    <body>
        ...
        <!-- 3rd party vendor javascript -->
        <script src="https://analytics.vendor.com/v1.1/script.js"></script>
        <!-- /3rd party vendor javascript -->
    </body>
</html>
```

### 透過標籤管理員間接向供應商請求

這是由主站頁面上的一行或幾行程式碼，各自向標籤聚合器或**標籤管理員（tag manager）**網站請求一個 JavaScript 檔案或 URL；而不是向 JavaScript 供應商的網站。標籤聚合器或標籤管理員網站會回傳主站公司設定要回傳的任何第三方 JavaScript 檔案。對標籤管理員網站的每個檔案或 URL 請求，都可能回傳來自多個供應商的大量其他 JavaScript 檔案。

聚合器或管理員所回傳的實際內容（也就是特定的 JavaScript 檔案以及它們具體做了什麼），可以由主站員工透過託管在標籤管理員網站上的圖形化開發介面動態變更，非技術人員（例如公司的行銷部門）也能使用這個介面。

變更可以是：

1. 針對同一個請求，從第三方供應商取得不同的 JavaScript 檔案。
2. 變更要讀取哪些 DOM 物件資料，以及何時讀取，以便傳送給供應商。

標籤管理員的開發介面會產生程式碼，來完成行銷功能所需的事項，基本上就是決定從瀏覽器 DOM 取得什麼資料，以及何時取得。標籤管理員總是會向瀏覽器回傳一個**容器（container）** JavaScript 檔案，它基本上是一組 JavaScript 函式，供由介面所產生的程式碼用來實作所需的功能。

類似於為開發者提供函式與全域資料的 java 框架，容器 JavaScript 在瀏覽器上執行，讓業務使用者可以使用標籤管理員的開發介面來指定高層次的功能，而不必懂 JavaScript。

```html
<!-- Some host, e.g. foobar.com, HTML code here -->
 <html>
   <head></head>
     <body>
       ...
       <!-- Tag Manager -->
       <script>(function(w, d, s, l, i){
         w[l] = w[l] || [];
         w[l].push({'tm.start':new Date().getTime(), event:'tm.js'});
         var f = d.getElementsByTagName(s)[0],
         j = d.createElement(s),
         dl = l != 'dataLayer' ? '&l=' + l : '';
         j.async=true;
         j.src='https://tagmanager.com/tm.js?id=' + i + dl;
         f.parentNode.insertBefore(j, f);
       })(window, document, 'script', 'dataLayer', 'TM-FOOBARID');</script>
       <!-- /Tag Manager -->
   </body>
</html>
```

#### 請求標籤的安全問題

前述的機制很難做到安全，因為只有在代理（proxy）請求，或取得 GUI 的存取權並查看其設定時，才看得到程式碼。JavaScript 通常經過混淆，所以即使看到了通常也沒有用。它也是即時部署的，因為瀏覽器每次新的頁面請求，都會向聚合器執行請求，而聚合器再從第三方供應商取得 JavaScript。所以只要供應商上的任何 JavaScript 檔案被更改，或在聚合器上被修改，之後任何瀏覽器的下一次呼叫都會取得變更後的 JavaScript。管理這項風險的方法之一，是使用下文所述的*子資源完整性（Subresource Integrity）*標準。

### 伺服器直接資料層

標籤管理員的開發介面可用來建立 JavaScript，從瀏覽器 DOM 的任何位置取得資料，並把它儲存在頁面上的任何位置。這可能造成弱點，因為該介面可用來產生程式碼，從 DOM 取得未經驗證的資料（例如 URL 參數），並把它儲存在某個會執行 JavaScript 的頁面位置。

請使用由主站定義的資料層（data layer），來限制預定蒐集的資料。這項約定並不會限制在頁面中執行的 JavaScript 的權限。

資料層是下列其中之一：

1. 一個 DIV 物件，其屬性值包含第三方想要的行銷或使用者行為資料
2. 一組帶有相同資料的 JSON 物件。每個變數或屬性包含某個 DOM 元素的值，或某個使用者動作的描述。資料層是該頁面所有供應商所需的值的完整集合。資料層由主站開發人員建立。

當發生業務所定義的特定事件時，該事件的 JavaScript 處理函式會把資料層中的值直接送到標籤管理員伺服器。標籤管理員伺服器再把資料送到應該接收的任何一個或多個第三方。事件處理函式的程式碼由主站開發人員使用標籤管理員的開發介面建立。事件處理函式的程式碼在每次頁面載入時，都從標籤管理員伺服器載入。

資料層不是沙箱。[網頁標籤管理員容器可以在瀏覽器中執行自訂的 JavaScript 與 HTML 標籤](https://developers.google.com/tag-platform/learn/sst-fundamentals/2-what-is-sst)，因此遠端管理的事件處理函式，仍然屬於頁面程式碼信任邊界的一部分。請限制標籤管理員的發布存取權，並把變更當作應用程式程式碼來審查。

這需要主站、聚合器或標籤管理員，以及供應商三方的合作。

主站開發人員必須與供應商合作，才能知道供應商需要什麼類型的資料來進行分析。然後，主站程式設計師再決定由哪個 DOM 元素擁有該資料。

主站開發人員必須與標籤管理員或聚合器合作，就傳送資料給聚合器的協定達成共識：URL、參數、格式等等。

標籤管理員或聚合器必須與供應商合作，就傳送資料給供應商的協定達成共識：URL、參數、格式等等。供應商有 API 嗎？

## 安全防禦考量

### 伺服器直接資料層

伺服器端的收集器（collector）可以過濾傳給供應商的資料，並把符合條件的標籤移出瀏覽器。它並不會隔離仍然在頁面中執行的任何指令碼。

資料層可以對這些值執行任何驗證，特別是當行銷分析需要來自使用者可見的 DOM 物件（例如 URL 參數與輸入欄位）的值時。

企業標準文件中的一個範例陳述是：「標籤 JavaScript 只能存取主站資料層中的值。標籤 JavaScript 絕不能存取 URL 參數。」

你這個主站頁面的開發人員，必須與第三方供應商或標籤管理員約定資料層中哪個屬性會有什麼值，他們才能建立 JavaScript 去讀取該值。

使用者介面標籤無法透過資料層架構做到安全，因為它們的功能（或功能之一）是變更用戶端的使用者介面，而不是傳送關於使用者動作的資料。

對於不需要在瀏覽器中執行的分析，請透過你控制的收集器送出固定的事件結構描述，並在伺服器端執行供應商整合。[伺服器端標記是對用戶端蒐集的補充，而不是取代](https://developers.google.com/tag-platform/learn/sst-fundamentals/2-what-is-sst)。在宣稱只有第一方程式碼在執行之前，請先稽核實際載入的指令碼。

這也是非常具擴充性的解決方案。大型電子商務網站很容易有數十萬種 URL 與參數的組合，不同的 URL 與參數集合會被納入不同的行銷分析活動中。行銷邏輯可能在單一頁面上有 30 或 40 個不同的供應商標籤。

例如，在特定日期、來自特定位置、關於特定城市的頁面中的使用者動作，應該送出資料層元素 1、2 和 3。關於其他城市的頁面中的使用者動作，只應送出資料層元素 2 和 3。由於在每個頁面上傳送資料層資料的事件處理函式程式碼，是由主站開發人員或行銷技術人員使用標籤管理員開發介面所控制，因此關於何時以及送出哪些資料層元素到標籤管理員伺服器的業務邏輯，可以在幾分鐘內變更並部署。不需要與第三方互動；他們仍然取得他們預期的資料，只是現在這些資料來自主站行銷技術人員所選擇的不同情境。

更換第三方供應商，只意味著變更標籤管理員伺服器上的資料散布規則，不需要變更主站的程式碼。資料也只直接送到標籤管理員，所以執行速度很快。事件處理函式的 JavaScript 不需要連線到多個第三方網站。

### 間接請求

對於提供 GUI 來設定 JavaScript 的標籤管理員／聚合器網站所發出的間接請求，它們也可能實作：

- 技術控制，例如只允許 JavaScript 存取資料層的值，而不能存取其他 DOM 元素
- 限制部署在主站上的標籤類型，例如停用自訂 HTML 標籤與 JavaScript 程式碼

主站公司也應該驗證標籤管理員網站的安全實務，例如主站公司對標籤設定的存取控制。也可以是雙因素驗證。

讓行銷人員自己決定從哪裡取得他們想要的資料，可能導致 XSS，因為他們可能從 URL 參數取得資料，並把它放進頁面上可被指令碼執行的位置的變數中。

### 內容沙箱

網站可以使用這兩個工具，對 DOM 資料進行沙箱處理／清理。

- [DOMPurify](https://github.com/cure53/DOMPurify) 是一個快速、寬容的 HTML、MathML 與 SVG 的 XSS 清理器（sanitizer）。DOMPurify 使用安全的預設值運作，但提供大量的可設定性與掛鉤（hook）。
- [MentalJS](https://github.com/hackvertor/MentalJS) 是一個 JavaScript 剖析器與沙箱。它透過在變數與存取子後面加上 "$" 後綴，對 JavaScript 程式碼採用允許清單。

### 子資源完整性

[子資源完整性（Subresource Integrity）](https://www.w3.org/TR/SRI/)可確保只有經過審查的程式碼會被執行。開發人員為供應商的 JavaScript 產生完整性中繼資料，並像這樣把它加到 script 元素中：

```javascript
<script src="https://analytics.vendor.com/v1.1/script.js"
   integrity="sha384-MBO5IDfYaE6c6Aao94oZrIOiC7CGiSNE64QUbHNPhzk8Xhm0djE6QqTpL0HzTUxk"
   crossorigin="anonymous">
</script>
```

重要的是要知道，SRI 要能運作，供應商主機需要啟用 [CORS](https://www.w3.org/TR/cors/)。此外，定期監控供應商 JavaScript 的變更也是好主意。因為有時，當供應商決定更新時，你可能會得到**安全**但**無法運作**的第三方程式碼。

#### 核准頻繁更新的供應商指令碼之變更

供應商的更新可能使既有的完整性雜湊失效。請遵循受控的更新流程，而不是移除[子資源完整性（Subresource Integrity，SRI）](https://www.w3.org/TR/sri/)保護：

- 在授權允許的情況下，自行託管指令碼、審查供應商的更新，並且只為已核准的版本產生新的完整性雜湊。
- 在支援的瀏覽器中，搭配已設定的回報端點，使用 [Integrity-Policy-Report-Only](https://www.w3.org/TR/sri/#integrity-policy-section)，在啟用強制執行之前先找出違反政策的情況。
- **實驗性：** [基於簽章的 SRI（Signature-based SRI）](https://wicg.github.io/signature-based-sri/)使用受信任的公開金鑰來驗證資源來源，而不是固定特定的內容雜湊。請保護對應的私密金鑰，並維持獨立的核准流程。單憑簽章並不能證明被簽署的內容是安全的。部署前請驗證瀏覽器相容性。
- 以較短的簽章有效期間來緩解[回滾攻擊（rollback attack）](https://wicg.github.io/signature-based-sri/#security-rollback)。到期可以限制重放的時間窗口，但無法消除回滾風險。

### 保持 JavaScript 函式庫為最新

[OWASP Top 10:2025 A03 軟體供應鏈失效（Software Supply Chain Failures）](https://owasp.org/Top10/2025/A03_2025-Software_Supply_Chain_Failures/)描述了使用含有已知弱點的元件所造成的問題。這包括 JavaScript 函式庫。JavaScript 函式庫必須保持最新，因為舊版本可能有已知的弱點，導致網站通常容易遭受[跨站指令碼攻擊](https://owasp.org/www-community/attacks/xss/)。有幾個工具可以協助找出這類函式庫。其中一個是免費的開源工具 [RetireJS](https://retirejs.github.io)。

### 使用 iframe 進行沙箱

你也可以把供應商的 JavaScript 放進來自不同網域（例如靜態資料主機）的 iframe。它會像「監牢」一樣運作，供應商的 JavaScript 將無法直接存取主站頁面的 DOM 與 cookie。

主站主頁面與沙箱 iframe 可以透過 [postMessage 機制](https://developer.mozilla.org/en-US/docs/Web/API/Window/postMessage)彼此通訊。

此外，iframe 也可以用 iframe 的 [sandbox 屬性](https://web.dev/articles/sandboxed-iframes)來加強安全。

對於高風險的應用程式，除了 iframe 沙箱之外，也可考慮使用[內容安全政策（Content Security Policy，CSP）](https://www.w3.org/TR/CSP2/)。CSP 使針對 XSS 的強化更加堅固。

```html
<!-- Some host, e.g. somehost.com, HTML code here -->
 <html>
   <head></head>
     <body>
       ...
       <!-- Include iframe with 3rd party vendor javascript -->
       <iframe
       src="https://somehost-static.net/analytics.html"
       sandbox="allow-same-origin allow-scripts">
       </iframe>
   </body>
 </html>

<!-- somehost-static.net/analytics.html -->
 <html>
   <head></head>
     <body>
       ...
       <script>
       window.addEventListener("message", receiveMessage, false);
       function receiveMessage(event) {
         if (event.origin !== "https://somehost.com") {
           return;
         } else {
         // Make some DOM here and initialize other
        //data required for 3rd party code
         }
       }
       </script>
       <!-- 3rd party vendor javascript -->
       <script src="https://analytics.vendor.com/v1.1/script.js"></script>
       <!-- /3rd party vendor javascript -->
   </body>
 </html>
```

### 虛擬 iframe 隔離

這項技術建立與主頁面非同步執行的 iFrame。它也提供自己的隔離 JavaScript，根據行銷標籤的需求，自動動態實作受保護的 iFrame。

### 供應商合約

你可以在與第三方的合約或需求建議書（RFP）中，要求他們提出證據，證明已實作安全的程式撰寫與一般的企業伺服器存取安全。但特別要確認的是他們對原始碼的監控與控制，以預防並偵測對該 JavaScript 的惡意變更。

## MarTechSec

行銷技術安全（Marketing Technology Security）

這指的是降低行銷 JavaScript 所帶來風險的所有面向。控制措施包括

1. 降低風險的合約控制；與任何 MarTech 公司的合約都應包含要求提出程式碼安全與程式碼完整性監控的證據。
2. 轉移風險的合約控制：與任何 MarTech 公司的合約都可以包含提供惡意 JavaScript 時的罰則
3. 防止惡意 JavaScript 執行的技術控制；虛擬 Iframe，
4. 識別惡意 JavaScript 的技術控制；[子資源完整性](https://developer.mozilla.org/en-US/docs/Web/Security/Subresource_Integrity)。
5. 在滲透測試要求中納入用戶端 JavaScript 惡意行為的技術控制。

## MarSecOps

行銷安全營運（Marketing Security Operations）

這指的是維持部分技術控制所需的營運要求。這涉及行銷團隊、MarTech 供應商與維運或營運團隊之間可能的合作與資訊交換，以更新頁面控制中的資訊（SRI 雜湊變更、含有 SRI 之頁面的變更）、虛擬 iFrame 中的政策、標籤管理員設定、資料層變更等。

對於任何包含非瑣碎行銷標籤的網站，最完整且具預防性的控制措施是 -

1. 受控的收集器與伺服器端供應商整合，以減少第三方的瀏覽器程式碼；單靠資料層並不能強制達成程式碼隔離。

2. [子資源完整性](https://developer.mozilla.org/en-US/docs/Web/Security/Subresource_Integrity)。

3. 虛擬 iframe 隔離。

在要求以行銷所希望的變動速度，或在沒有大量專屬資源的情況下實作技術控制，MarSecOps 的要求可能使資料層與子資源完整性控制變得不切實際。

## 參考資料

- [W3C: Subresource Integrity](https://www.w3.org/TR/sri/)
- [W3C: Content Security Policy Level 3](https://www.w3.org/TR/CSP3/)
- [MDN: Window.postMessage()](https://developer.mozilla.org/en-US/docs/Web/API/Window/postMessage)
