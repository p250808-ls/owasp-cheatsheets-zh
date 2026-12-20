# 伺服器端文件與媒體轉譯 Cheat Sheet

## 簡介

許多應用程式會在伺服器端把受使用者影響的內容轉換成另一種格式：把 HTML 發票轉成 PDF、把上傳檔轉成縮圖、把影片轉成預覽、把辦公文件轉成 PDF。負責這些工作的引擎，例如 wkhtmltopdf、headless Chromium、WeasyPrint、ImageMagick、Ghostscript、librsvg、FFmpeg 與 LibreOffice，都是複雜格式的完整直譯器。它們大多能擷取 URL、讀取本機檔案，或把輸入交給其他程式處理，並且擁有伺服器的網路存取與檔案權限。許多引擎預設相當寬鬆：例如 ImageMagick 就是[刻意預設開放](https://imagemagick.org/security-policy/)，並預期由你自行加以限制。

同樣的少數幾項控制措施可以防範上述所有引擎，所以請從這些措施著手，並把引擎設定視為第二層防護。至於如何接受並儲存這些檔案，請參閱[檔案上傳 Cheat Sheet](File_Upload_Cheat_Sheet.md)。關於一般的伺服器端請求偽造（Server-Side Request Forgery，SSRF），請參閱[伺服器端請求偽造防範 Cheat Sheet](Server_Side_Request_Forgery_Prevention_Cheat_Sheet.md)。

## 威脅

- **對內部服務與雲端中繼資料（metadata）的 SSRF。** `<iframe>`、`<img>`、CSS `url()` 或播放清單項目會讓引擎請求內部位址，而回應最終會出現在輸出內容中。[CVE-2022-35583](https://nvd.nist.gov/vuln/detail/CVE-2022-35583) 就是 wkhtmltopdf 透過注入的 `<iframe>` 造成的 SSRF。
- **讀取本機檔案。** `file:` URL、SVG 的 `xi:include` 與 [XML 實體](XML_External_Entity_Prevention_Cheat_Sheet.md)可以把伺服器上的檔案拉進輸出內容，例如 librsvg 的 [CVE-2023-38633](https://nvd.nist.gov/vuln/detail/CVE-2023-38633)。
- **程式碼執行。** 有些引擎會把輸入傳給其他程式或直譯器。ImageTragick（[CVE-2016-3714](https://nvd.nist.gov/vuln/detail/CVE-2016-3714)）透過特製圖片執行 shell 指令，而 Ghostscript 的 PostScript 沙箱也曾多次被繞過，例如 [CVE-2023-36664](https://nvd.nist.gov/vuln/detail/CVE-2023-36664)。
- **資源耗盡。** 很小的輸入就可能宣告巨大的尺寸、很深的巢狀結構或很長的媒體，使工作程序一直忙碌或耗盡記憶體。請參閱[阻斷服務 Cheat Sheet](Denial_of_Service_Cheat_Sheet.md)。

## 適用於所有轉譯器的控制措施

引擎設定可以縮小攻擊面，但上述多個 CVE 都繞過了內建的限制。請把安全邊界設在程序（process）外圍：

- **不連網，或由網路層強制執行允許清單。** 預設拒絕對外流量，只允許文件真正需要的來源，例如你自己的資產主機。同時封鎖 IPv4 與 IPv6 的私有、迴路（loopback）與連結本機（link-local）位址，包括 `169.254.0.0/16`、`::1`、`fc00::/7` 與 `fe80::/10`。請用防火牆、網路政策或出口代理（egress proxy）來強制執行，而不是在應用程式中檢查 URL，因為[DNS 重新綁定（DNS rebinding）](Server_Side_Request_Forgery_Prevention_Cheat_Sheet.md#domain-name)可以繞過後者，原因是引擎會再次解析該名稱。在 AWS 上，另外要求使用[執行個體中繼資料服務第 2 版（IMDSv2）](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/configuring-IMDS-existing-instances.html)。
- **封鎖 `file:` 與其他協定。** 設定引擎拒絕 `file:` 以及文件所需以外的任何協定，且不要從本機路徑開啟不受信任的文件。
- **每次轉換都使用用完即丟的沙箱。** 每個工作都在全新的容器或工作程序中，以非 root 使用者執行，檔案系統除了暫存目錄外皆為唯讀，且沒有任何憑證或機密。完成後銷毀它，讓一個工作看不到另一個工作的輸入或輸出。
- **逾時與資源限制。** 設定實際經過時間（wall-clock）的逾時，以及 CPU、記憶體、程序數量與輸出大小的限制，達到任何限制時就終止整個程序樹。只限制輸入大小是不夠的，因為即使是很小的文件，也可能要[非常久才能轉譯完成](https://doc.courtbouillon.org/weasyprint/stable/first_steps.html#security)。
- **在套用範本前先跳脫使用者資料。** 當應用程式以使用者資料組出 HTML 時，注入的標記正是大多數 HTML 轉 PDF 的 SSRF 的起點。請依照[跨站腳本防範 Cheat Sheet](Cross_Site_Scripting_Prevention_Cheat_Sheet.md)所述跳脫輸出。如果應用程式必須接受使用者的 HTML，在這裡僅用 XSS 清理器（sanitizer）並不夠，因為清理器會保留 `<img>`、`<iframe>` 與 CSS `url()`，而這正是 [CVE-2022-35583](https://nvd.nist.gov/vuln/detail/CVE-2022-35583) 所利用的，所以上述的網路與協定控制措施仍然適用。
- **只接受你需要的格式**，並告訴引擎預期的格式，而不是讓它從內容偵測格式。這類攻擊很多都依賴檔案被解析成與應用程式檢查時不同的格式。
- **保持引擎為最新版本，並替換無人維護的引擎。** 它們的修補大多正是針對這類輸入。

## 各引擎注意事項

### wkhtmltopdf

該[儲存庫](https://github.com/wkhtmltopdf/wkhtmltopdf)已封存，其引擎以 QtWebKit 為基礎，而 QtWebKit 多年前就已停止更新。[專案狀態頁面](https://wkhtmltopdf.org/status.html)說明不要將它用於不受信任的 HTML，所以請規劃改用有人維護的引擎。它沒有關閉網路功能的開關，因此要依賴網路隔離。本機檔案存取僅從 [0.12.6](https://github.com/wkhtmltopdf/wkhtmltopdf/releases/tag/0.12.6) 起才預設封鎖，所以不論哪個版本都要傳入 `--disable-local-file-access`，在不需要腳本時也要傳入 `--disable-javascript`（[用法](https://wkhtmltopdf.org/usage/wkhtmltopdf.txt)）。

### Headless Chromium（Puppeteer、Playwright）

文件不需要 JavaScript 時就將它關閉，並使用[請求攔截（request interception）](https://pptr.dev/guides/network-interception)，或搭配 `serviceWorkers: 'block'` 使用 Playwright 的 [`browserContext.route()`](https://playwright.dev/docs/network)（`page.route()` 會漏掉來自 service worker 的請求以及彈出視窗的第一個請求），以允許已知的來源並拒絕 `file:`，作為第二層防護。保持 Chromium 沙箱開啟：處理不受信任的輸入時不要以 `--no-sandbox` 啟動（[Puppeteer 疑難排解](https://pptr.dev/troubleshooting)），並將 Playwright 的 [`chromiumSandbox`](https://playwright.dev/docs/api/class-browsertype#browser-type-launch-option-chromium-sandbox) 設為 `true`，因為它預設是關閉的。每次轉換都使用新的瀏覽器情境（browser context）。

### WeasyPrint

它不執行 JavaScript，但預設會擷取文件中的每一個 URL，包含 `file:`（[存取本機檔案](https://doc.courtbouillon.org/weasyprint/stable/first_steps.html#access-to-local-files)）。請傳入自訂的 [URL fetcher](https://doc.courtbouillon.org/weasyprint/stable/first_steps.html#url-fetchers)，只允許預期的來源並拒絕其餘的，作為網路隔離之外的第二層防護。

### ImageMagick

預設政策允許所有的編碼器（coder）與委派程式（delegate）。請使用嚴格的[安全政策](https://imagemagick.org/security-policy/)，從隨附的 `websafe` 或 `secure` 政策開始，只允許你接受的格式、停用委派程式與間接讀取，並設定資源限制。明確指定預期的格式，例如 `png:input`。

### Ghostscript

它會直譯 PostScript（一種完整的程式語言），而且常被 ImageMagick 間接呼叫。絕對不要傳入 `-dNOSAFER`，但也不要把 [`-dSAFER`](https://ghostscript.readthedocs.io/en/latest/Use.html#use-safer) 當作安全邊界，除非必要，否則不要接受來自不受信任使用者的 PostScript 或 EPS。ImageMagick 也會把 PDF、PS 與 EPS 檔交給 Ghostscript，所以 PDF 縮圖同樣會執行它。不需要時，請在 ImageMagick 政策中停用這些編碼器。

### librsvg

它只會從基底檔案所在目錄或其下層載入[被參照的檔案](https://gnome.pages.gitlab.gnome.org/librsvg/Rsvg-2.0/class.Handle.html#security-and-locations-of-referenced-files)，而且在沒有基底 URL 的情況下從記憶體載入時，除了 `data:` 之外一律拒絕，這是處理不受信任 SVG 最安全的模式。請使用最新的 librsvg 發行版本，以取得 CVE-2023-38633 的修補。

### FFmpeg

它會從內容偵測格式，所以名為 `video.mp4` 的上傳檔可能其實是會讀取本機檔案或內部 URL 的播放清單或 concat 腳本。請用 `-f` 強制指定解多工器（demuxer），並以 [`format_whitelist`](https://ffmpeg.org/ffmpeg-formats.html#Format-Options) 與 [`protocol_whitelist`](https://ffmpeg.org/ffmpeg-protocols.html#Protocol-Options) 限制輸入，因為預設會允許所有協定。

### LibreOffice

文件可以連結到外部資料與 URL，例如 [CVE-2024-12426](https://nvd.nist.gov/vuln/detail/CVE-2024-12426)，所以請在沒有對外網路的情況下執行 headless 轉換。被連結的本機檔案仍可能被拉進輸出內容，因此不要在沙箱中放任何敏感資料。每次轉換都用 [`-env:UserInstallation`](https://help.libreoffice.org/latest/en-US/text/shared/guide/start_parameters.html) 使用全新的使用者設定檔，並追蹤[安全公告](https://www.libreoffice.org/security/)。

## 參考資料

- [ImageMagick Security Policy](https://imagemagick.org/security-policy/)
- [FFmpeg Protocols Documentation](https://ffmpeg.org/ffmpeg-protocols.html)
- [WeasyPrint documentation: Security](https://doc.courtbouillon.org/weasyprint/stable/first_steps.html#security)
