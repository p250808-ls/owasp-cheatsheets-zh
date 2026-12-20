# 虛擬修補（Virtual Patching）Cheat Sheet

## 簡介

本 Cheat Sheet 的目標，是提出一個簡明的虛擬修補框架，供組織遵循，以最大化及時落實緩解保護措施的能力。

## 定義：虛擬修補

**一個資安政策執行層，在不更動有漏洞之程式碼的情況下，偵測並阻擋針對已知漏洞、符合條件的利用（exploitation）嘗試。**

虛擬修補只能降低執行層所檢查之流量，以及其規則所能辨識之攻擊變形的曝險。它並不會移除底層的漏洞。請測試是否有繞過的方法，並持續進行程式碼或廠商的修復；[規則比對與轉換可能漏掉攻擊](https://coreruleset.org/docs/3-about-rules/creating/#advanced-transformation-usage)。

## 為什麼不直接修正程式碼

純從技術角度來看，組織的首要補救策略，應該是在網頁應用程式的原始碼中修正已識別的漏洞。這個觀念是網頁應用程式安全專家與系統擁有者一致同意的。遺憾的是，在現實的商業情境中，經常出現更新網頁應用程式原始碼並不容易的情況，例如：

- **缺乏資源** - 開發人員已被分配到其他專案。
- **第三方軟體** - 使用者無法修改程式碼。
- **外包的應用程式開發** - 變更需要啟動新專案。

重點在於：**程式碼層級的修復與虛擬修補並非互斥**。它們是由不同團隊（OWASP 建構者／開發人員 vs. OWASP 防禦者／營運安全人員）執行的流程，可以同時進行。

## 虛擬修補的價值

虛擬修補的兩個主要目標是：

- **縮短修復時間** - 修正應用程式原始碼需要時間。虛擬修補的主要目的，是盡快為已識別的漏洞實施緩解措施。這項回應的急迫程度可能不同：例如，漏洞是透過程式碼審查或滲透測試在內部發現的，與在即時事件應變過程中發現的漏洞，急迫程度就不同。
- **縮減攻擊面** - 在準備永久修復的期間，阻擋已知的利用路徑。在宣稱已涵蓋之前，請測試其他編碼方式、受影響的端點，以及繞過執行層的路徑。通過單一酬載（payload）的測試，並不能證明已獲得完整保護；[Core Rule Set（CRS）的規則撰寫指引](https://coreruleset.org/docs/3-about-rules/creating/#advanced-transformation-usage)說明了酬載的微小變化如何能規避規則。

## 虛擬修補工具

請注意，上述定義並未列出任何特定工具，因為有許多不同的選項可用於虛擬修補工作，例如：

- 中介設備，例如 WAF 或 IPS 設備
- 網頁伺服器外掛程式，例如 ModSecurity
- 應用層過濾器，例如 ESAPI WAF

為了範例說明，我們將使用開放原始碼的 [ModSecurity WAF 工具](http://www.modsecurity.org)來展示虛擬修補的範例。

## 虛擬修補方法論

虛擬修補和大多數其他資安流程一樣，不應該隨意草率地處理。相反地，應該遵循一致、可重複的流程，才能提供最佳的成功機會。下列虛擬修補工作流程仿效業界公認的 IT 事件應變做法，由下列階段組成：

1. 準備。
2. 識別。
3. 分析。
4. 建立虛擬修補。
5. 實施／測試。
6. 復原／後續追蹤。

## 公開漏洞範例

讓我們以下列 [SQL 注入漏洞](https://packetstormsecurity.com/files/119217/WordPress-Shopping-Cart-8.1.14-Shell-Upload-SQL-Injection.html)作為本文其餘部分的範例：

```text
WordPress Shopping Cart Plugin for WordPress
/wp-content/plugins/levelfourstorefront/scripts/administration/exportsubscribers.php
reqID Parameter prone to SQL Injection.
```

**說明**：

WordPress 的 WordPress Shopping Cart Plugin 含有一個缺陷，可能讓攻擊者進行 SQL 注入攻擊。

此問題的原因是 `/wp-content/plugins/levelfourstorefront/scripts/administration/exportsubscribers.php` 指令稿未能妥善清理使用者提供給 `reqID` 參數的輸入。

這可能讓攻擊者在後端資料庫中注入或操縱 SQL 查詢，進而操縱或洩漏任意資料。

## 準備階段

就虛擬修補而言，妥善運用準備階段的重要性再怎麼強調也不為過。在實際遇到已識別的漏洞，或更糟的情況——需要因應網頁應用程式的即時入侵**之前**，你需要做許多事情來建立虛擬修補的流程與框架。重點在於，在遭受即時入侵之際，並不是提議安裝網頁應用程式防火牆與虛擬修補概念的理想時機。真正的事件發生時氣氛緊張、時間緊迫，所以要在風平浪靜時打好虛擬修補的基礎，並在事件發生時讓一切就定位、隨時可用。

以下是在準備階段應處理的幾個關鍵項目：

- **公開／廠商漏洞監控** - 確保你已訂閱所使用之商用軟體的所有廠商警示郵件清單。這能確保在廠商發布漏洞資訊與修補資料時，你會收到通知。
<!-- textlint-disable -->
- **虛擬修補預先授權** – 在事件發生之前，建立加速的審查與上線流程。請同時測試利用嘗試與合法的應用程式工作流程：即使應用程式程式碼沒有改變，[誤判（false positive）也可能阻擋有效的交易](https://coreruleset.org/docs/2-how-crs-works/2-3-false-positives-and-tuning/#poor-user-experience)。在啟用阻擋之前，先定義監控與回復（rollback）的標準。
<!-- textlint-enable -->
- **事先部署虛擬修補工具** - 事件應變期間時間緊迫，此時才去取得安裝新軟體的核准並不恰當。例如，你可以在 Apache 伺服器上以內嵌模式安裝 ModSecurity WAF，或安裝在 Apache 反向代理伺服器上。這種部署方式的優點是，你可以為非 Apache 的後端伺服器建立修復。即使你在正常情況下不使用 ModSecurity，最好也讓它「待命」，必要時即可啟用。
- **設定 HTTP 稽核記錄** – 記錄規則 ID、時間戳記、受影響的端點、執行結果，以及用於調查的關聯識別碼（correlation identifier）。避免不加區別地擷取查詢字串、標頭、Cookie，以及請求或回應本文：[WAF 警示可能暴露密碼與付款資料](https://coreruleset.org/docs/2-how-crs-works/2-3-false-positives-and-tuning/#sensitive-information-and-regulatory-compliance)。請依照 [Logging Cheat Sheet](Logging_Cheat_Sheet.md#data-to-exclude)，在記錄之前排除或遮蔽敏感欄位。

## 識別階段

當組織得知其網頁應用程式中存在漏洞時，就進入識別階段。識別漏洞的方法一般有兩種：`主動式（Proactive）`與`被動式（Reactive）`。

### 主動式識別

這發生在組織自行評估其網頁安全態勢，並執行下列工作時：

- **動態應用程式評估** - 由道德攻擊者進行滲透測試，或對運行中的網頁應用程式執行自動化網頁評估工具，以找出缺陷。
- **原始碼審查** - 道德攻擊者以手動／自動方式分析網頁應用程式的原始碼，以找出缺陷。

由於客製化開發的網頁應用程式是獨一無二的，你無法依賴第三方的漏洞通報，因此這些主動式識別工作極為重要。

### 被動式識別

識別漏洞的被動式方法主要有三種：

- **廠商聯繫（例如預先警告）** - 當廠商揭露你所使用之商用網頁應用程式軟體的漏洞時發生。例如 Microsoft 的[主動防護計畫（Active Protections Program，MAPP）](https://www.microsoft.com/en-us/msrc/mapp)
- **公開揭露** - 針對你所使用之商用／開放原始碼網頁應用程式軟體的公開漏洞揭露。由於知道該漏洞的人越多，公開揭露的威脅等級也隨之提高。
- **資安事件** – 這是最緊急的情況，因為攻擊正在進行中。在這些情況下，必須立即補救。

## 分析階段

以下是開始分析階段的建議步驟：

1. **判斷虛擬修補的適用性** - 虛擬修補最適合用於注入類型的缺陷，但對於其他攻擊類型或類別，可能無法提供足夠程度的攻擊面縮減。應對底層缺陷進行徹底分析，以判斷虛擬修補工具是否具備足夠的偵測邏輯能力。
2. **使用錯誤追蹤／工單系統** - 將漏洞資訊輸入錯誤追蹤系統，以供追蹤與度量。建議使用你已經在用的工單系統（例如 Jira），或使用 [ThreadFix](https://threadfix.it/) 等專用工具。
3. **確認漏洞名稱** - 這表示你需要有漏洞公告、漏洞掃描等所指定的正確公開漏洞識別碼（例如 CVE 名稱／編號）。如果漏洞是主動識別而非透過公開公告得知，則應為每個漏洞指派你自己的唯一識別碼。
4. **指定影響等級** - 了解網頁漏洞的嚴重程度一向很重要。資訊洩漏的處理方式可能不會和 SQL 注入問題相同。
5. **指明受影響的軟體版本** - 你需要識別所列出的軟體版本，以便判斷你所安裝的版本是否受到影響。
6. **列出觸發問題所需的設定** - 有些漏洞可能只在特定設定下才會出現。
7. **列出攻擊／測試時使用的概念驗證（PoC）利用程式碼或酬載** - 許多漏洞公告附有利用程式碼，說明如何展示該漏洞。如果有這些資料，務必下載以供分析。這在稍後開發與測試虛擬修補時會很有用。

## 建立虛擬修補階段

建立精確的虛擬修補，受兩項主要原則（tenant）約束：

1. **無誤判（false positive）** - 無論在什麼情況下，都不要阻擋合法流量。
2. **無漏判（false negative）** - 即使攻擊者刻意嘗試規避偵測，也不要漏掉攻擊。

應謹慎地盡量減少這兩種情況。或許不可能 100% 達成這兩項目標，但請記住，虛擬修補的目的是**降低風險**。業務負責人應了解，雖然你獲得了縮短修復時間指標的好處，但你可能並未對缺陷實施完整的修復。

### 手動建立虛擬修補

#### 正向安全（允許清單）虛擬修補（**建議的解決方案**）

正向安全模型（允許清單）是一種全面的安全機制，為應用程式提供一個獨立的輸入驗證外殼。該模型指定有效輸入的特徵（字元集、長度等…），並拒絕任何不符合的內容。透過為應用程式中每個頁面的每個參數定義規則，應用程式就獲得一層獨立於其程式碼之外的額外安全外殼保護。

##### 允許清單 ModSecurity 虛擬修補範例

要建立允許清單的虛擬修補，你必須能夠確認正常、預期的輸入值為何。如果你已在準備階段落實了適當的稽核記錄，就應該能夠檢閱稽核記錄，找出預期輸入類型的格式。在這個例子中，`reqID` 參數應該只包含整數字元，因此我們可以使用這個虛擬修補：

```text
##
## Verify we only receive 1 parameter called "reqID"
##
SecRule REQUEST_URI "@contains /wp-content/plugins/levelfourstorefront/scripts/administration/exportsubscribers.php" "chain,id:1,phase:2,t:none,t:Utf8toUnicode,t:urlDecodeUni,t:normalizePathWin,t:lowercase,block,msg:'Input Validation Error for \'reqID\' parameter - Duplicate Parameters Names Seen.',logdata:'%{matched_var}'"
  SecRule &ARGS:/reqID/ "!@eq 1"

##
## Verify reqID's payload only contains integers
##
SecRule REQUEST_URI "@contains /wp-content/plugins/levelfourstorefront/scripts/administration/exportsubscribers.php" "chain,id:2,phase:2,t:none,t:Utf8toUnicode,t:urlDecodeUni,t:normalizePathWin,t:lowercase,block,msg:'Input Validation Error for \'reqID\' parameter.',logdata:'%{args.reqid}'"
  SecRule ARGS:/reqID/ "!@rx ^[0-9]+$"
```

這個虛擬修補會檢查指定頁面上的 `reqID` 參數值，並防止整數以外的任何字元作為輸入。

- **注意** - 你應確保妥善指派規則 ID，並在錯誤追蹤系統中追蹤它們。
- **警告**：建立虛擬修補時有許多規避向量。關於如何應對規避方法的更完整討論，請參閱 [OWASP Best Practices: Virtual Patching 文件](https://owasp.org/www-community/Virtual_Patching_Best_Practices)。

#### 負向安全（封鎖清單）虛擬修補

負向安全模型（拒絕清單，denylist）是基於一組偵測特定已知攻擊的規則，而不是只允許有效流量。

##### 封鎖清單 ModSecurity 虛擬修補範例

以下是公開公告所提供的範例 [PoC 程式碼](https://packetstormsecurity.com/files/119217/WordPress-Shopping-Cart-8.1.14-Shell-Upload-SQL-Injection.html)：

```text
http://localhost/wordpress/wp-content/plugins/levelfourstorefront/scripts/administration/exportsubscribers.php?reqID=1' or 1='1
```

觀察這個酬載，可以看出攻擊者插入了一個單引號字元，接著在結尾加入額外的 SQL 查詢邏輯。根據這項資料，我們可以像這樣禁止單引號字元：

```text
SecRule REQUEST_URI "@contains /wp-content/plugins/levelfourstorefront/scripts/administration/exportsubscribers.php" "chain,id:1,phase:2,t:none,t:Utf8toUnicode,t:urlDecodeUni,t:normalizePathWin,t:lowercase,block,msg:'Input Validation Error for \'reqID\' parameter.',logdata:'%{args.reqid}'"
  SecRule ARGS:/reqID/ "@pm '"
```

#### 虛擬修補應採用哪種方法——正向或負向安全

虛擬修補可以採用正向或負向安全模型。要使用哪一種，取決於情境以及幾項不同的考量。例如，負向安全規則通常可以更快實作，但被規避的可能性也更高。

另一方面，正向安全規則提供更好的保護，但它通常是手動流程，因此無法擴展，對大型／動態的網站也難以維護。雖然為整個網站手動建立正向安全規則可能不可行，但當漏洞警示指出特定位置有問題時，可以選擇性地採用正向安全模型。

#### 小心針對特定利用方式的虛擬修補

你要抗拒走捷徑、快速建立**針對特定利用方式的虛擬修補（exploit-specific virtual patch）**的誘惑。

例如，如果一次經授權的滲透測試在某個頁面上識別出 XSS 漏洞，並在報告中使用了下列攻擊酬載：

```html
<script>
  alert('XSS Test')
</script>
```

僅實作一個封鎖那個確切酬載的虛擬修補並不明智。雖然它或許能提供一些立即的保護，但長期價值會大幅降低。

### 自動建立虛擬修補

隨著漏洞數量增加，手動建立修補可能變得不可行，而可能需要自動化手段。如果漏洞是以自動化工具識別，且有 XML 報告可用，就可以利用自動化流程，將這些漏洞資料自動轉換成防護系統的虛擬修補。

三個例子包括：

- **OWASP ModSecurity Core Rule Set（CRS）指令稿** - OWASP CRS 包含指令稿，可自動轉換 [ZAP 等工具的 XML 輸出成為 ModSecurity 虛擬修補]。請參考[這裡](https://www.levelblue.com/blogs/spiderlabs-blog/modsecurity-advanced-topic-of-the-week-automated-virtual-patching-using-owasp-zed-attack-proxy)。
- **ThreadFix 虛擬修補** - ThreadFix 同樣包含自動化流程，可將匯入的漏洞 XML 資料轉換為 ModSecurity 等安全工具的虛擬修補。請參考[這裡](https://github.com/denimgroup/threadfix/wiki/Waf-Types#mod_security)。
- **直接匯入 WAF 設備** - 許多商用 WAF 產品具備匯入 DAST 工具 XML 報告資料，並自動調整其防護設定檔的能力。

## 實施／測試階段

為了精確測試新建立的虛擬修補，可能需要使用網頁瀏覽器以外的應用程式。一些有用的工具包括：

- 網頁瀏覽器。
- Curl 與 Wget 等命令列網頁用戶端。
- [ZAP](https://www.zaproxy.org/) 等本機代理伺服器。
- [ModSecurity AuditViewer](https://web.archive.org/web/20181011065823/http://www.jwall.org/web/audit/viewer.jsp) – 可讓你載入 ModSecurity 稽核記錄檔、加以操作，然後將資料重新注入任何網頁伺服器。

### 測試步驟

- 先以「僅記錄（Log Only）」設定實施虛擬修補，確保不會阻擋任何正常的使用者流量（誤判）。
- 如果漏洞是由特定工具或評估團隊識別的，請要求重新測試。
- 如果重新測試因規避手法而失敗，則必須回到分析階段，找出如何更妥善地修復該問題。

## 復原／後續追蹤階段

- **更新工單系統中的資料** - 雖然你可能需要加速實施虛擬修補，但仍應在正常的修補管理流程中追蹤它們。這表示你應建立適當的變更請求工單等…，讓它們的存在與功能都有文件記錄。更新工單系統也有助於找出不同漏洞類型的「修復時間」指標。請務必妥善記錄虛擬修補的規則 ID 值。
- **定期重新評估** - 你也應該定期重新評估，以驗證在網頁應用程式程式碼已更新為真正的原始碼修復後，是否／何時可以移除先前的虛擬修補。我發現許多人選擇保留虛擬修補，因為相較於應用程式或資料庫的能力，它們有更好的識別／記錄功能。
- **執行虛擬修補警示報告** - 執行報告，以找出你的任何虛擬修補是否／何時被觸發。這能展現虛擬修補在原始碼修復時間所對應的曝險窗口方面的價值。

## 參考資料

- [OWASP Virtual Patching Best Practices](https://community.owasp.org/Virtual_Patching_Best_Practices)
- [OWASP CRS: Making Rules](https://coreruleset.org/docs/3-about-rules/creating/)
