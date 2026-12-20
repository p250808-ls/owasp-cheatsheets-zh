# 基於 C 的工具鏈強化 Cheat Sheet

## 簡介

基於 C 的工具鏈強化（C-Based Toolchain Hardening），探討的是專案設定，能協助您在多種開發環境中使用 C、C++ 與 Objective C 語言時，交付可靠且安全的程式碼。本文將檢視適用於 C、C++ 與 Objective C 語言的 Microsoft 與 GCC 工具鏈。它會引導您完成建立具有更穩固防禦姿態、並與現有平台安全機制有更高整合度之可執行檔所應採取的步驟。有效地設定工具鏈，也意味著您的專案在開發期間將享有多項好處，包括更強的警告與靜態分析，以及可自我除錯的程式碼。

強化工具鏈時，有四個領域需要檢視：設定（configuration）、前置處理器（preprocessor）、編譯器（compiler）與連結器（linker）。在建立專案時，幾乎所有領域都被忽略或疏忽。這種疏忽似乎相當普遍，適用於幾乎所有專案，包括自動設定的專案、以 makefile 為基礎、以 Eclipse 為基礎、以 Visual Studio 為基礎，以及以 Xcode 為基礎的專案。在設定與建置時就處理這些缺口很重要，因為在某些平台上，[事後要在已散布的可執行檔上加入強化](https://sourceware.org/ml/binutils/2012-03/msg00309.html)是困難甚至不可能的。

這是一篇指示性的文章，不會爭論語意，也不會臆測行為。有些資訊，例如 C/C++ 委員會對 [`program diagnostics`、`NDEBUG`、`assert` 與 `abort()`](https://groups.google.com/a/isocpp.org/forum/?fromgroups=#!topic/std-discussion/ak8e1mzBhGs) 的動機與淵源，似乎像魔戒中的傳說一樣已經佚失。因此，本文會規定語意（例如「debug」與「release」建置設定的理念）、指定行為（例如 assert 在「debug」與「release」建置設定中應該做什麼），並提出一個立場。如果您覺得這種姿態太過激進，可以依自己的喜好適度放寬。

安全的工具鏈不是萬靈丹。它是工程流程整體策略中的一環，用以協助確保成功。它將補足現有的流程，例如靜態分析、動態分析、安全程式開發、負面測試套件等。Valgrind 與 Helgrind 這類工具仍然是必要的，而專案仍然需要穩健的設計與架構。

## 智慧箴言

程式碼**必須**正確。它**應該**安全。它**可以**有效率。

[Dr. Jon Bentley](https://en.wikipedia.org/wiki/Jon_Bentley)：_「如果不需要正確，我可以讓它想多快就多快」_。

[Dr. Gary McGraw](https://en.wikipedia.org/wiki/Gary_McGraw)：_「你不可僅依賴安全功能與函式來建構安全的軟體，因為安全是整個系統的湧現（emergent）特性，因此取決於是否正確地建構並整合所有部分」_。

## 設定

設定是讓您的專案邁向成功的第一個機會。您不只需要設定專案以達成可靠性與安全目標，還必須正確設定所整合的函式庫。您通常有三種選擇。第一，如果在 Linux 或 Unix 上，可以使用自動設定工具。第二，可以手寫 makefile。這在 Linux、macOS 與 Unix 上佔多數，但也適用於 Windows。最後，您可以使用整合式開發環境，也就是 IDE。

### 建置設定

在這個階段，您應該專注於設定兩種建置：Debug 與 Release。Debug 用於開發，並包含完整的檢測（instrumentation）。Release 則為正式環境而設定。兩者之間的差異通常在於_最佳化等級_與_除錯等級_。第三種建置設定是 Test，它通常是 Release 的一種特殊情況。

對於 debug 與 release 建置，設定通常截然相反。Debug 設定沒有最佳化，並有完整的除錯資訊，而 Release 建置則有最佳化，以及最少到中等的除錯資訊。此外，debug 程式碼有完整的斷言（assertion）與額外的函式庫整合，例如 mudflap 與 `dmalloc` 等 malloc 防護。

Test 設定通常是一種把所有東西公開以供測試、並建置測試框架（test harness）的 Release 設定。例如，所有公開的成員函式（C++ 類別）與所有介面（函式庫或共用物件）都應開放供測試。許多物件導向的純粹主義者反對測試私有介面，但這與物件導向無關。這（_q.v._）是關於建構可靠且安全的軟體。

[GCC 4.8](https://gcc.gnu.org/gcc-4.8/changes.html) 引入了 `-Og` 最佳化。請注意，它只是一種最佳化，仍然需要透過 `-g` 設定慣常的除錯等級。

#### Debug 建置

Debug 建置是開發者在審查問題時花最多時間的地方，所以這個建置應集中力量與工具，或成為「力量倍增器」。雖然許多人沒有意識到，但 debug 程式碼比 release 程式碼更有價值，因為它有額外的檢測加以裝飾。debug 檢測會讓程式變得幾乎「可自我除錯」，並協助您抓到錯誤的參數、失敗的 API 呼叫與記憶體問題等錯誤。

可自我除錯的程式碼能減少您在疑難排解與除錯時所花的時間。減少在除錯器下的時間，意味著您有更多時間進行開發與處理功能需求。如果簽入（check in）的程式碼沒有 debug 檢測，就應該加上檢測來修正，或予以拒絕。

對 GCC 而言，最佳化與除錯符號是透過兩個開關控制的：`-O` 與 `-g`。對於最基本的除錯工作階段，您應該將以下內容作為 `CFLAGS` 與 `CXXFLAGS` 的一部分：

```text
-O0 -g3 -ggdb
```

`-O0` 關閉最佳化，而 `-g3` 確保有最完整的除錯資訊可用。您可能需要使用 `-O1`，讓部分分析得以執行。否則，您的 debug 建置會缺少一些 release 建置中所沒有的警告。`-g3` 確保除錯工作階段有最完整的除錯資訊可用，包括符號常數與 `#defines`。`-ggdb` 包含協助在 GDB 下進行除錯工作階段的擴充。為求完整，Jan Krachtovil 在私人電子郵件中表示，`-ggdb` 目前沒有任何作用。

對於 x86 建置，請針對目標 CPU 與作業系統選擇推測執行（speculative-execution）的緩解措施。[GCC 的 `-mindirect-branch=thunk`](https://gcc.gnu.org/onlinedocs/gcc/x86-Options.html) 會將間接呼叫與跳躍取代為 call-and-return thunk；`-mfunction-return=thunk` 會轉換函式的返回。[Retpoline 緩解的是特定的 Spectre variant 2 攻擊路徑](https://www.kernel.org/doc/html/latest/admin-guide/hw-vuln/spectre.html)，而不是一般的推測執行弱點。請遵循目前的平台指引，而不是假設這些旗標能防護每個 Spectre 變體或 Meltdown。

Debug 建置也應定義 `DEBUG`，並確保沒有定義 `NDEBUG`。`NDEBUG` 會移除「program diagnostics」，並有不理想的行為與副作用，下文將更詳細地討論。這些定義應存在於所有程式碼中，而不只是程式本身。您對所有程式碼（您的程式與所引入的函式庫）都使用它，因為您也需要知道它們是如何失敗的（請記得，收到錯誤報告的是您，而不是第三方函式庫）。

此外，您應該使用其他相關旗標，例如 `-fno-omit-frame-pointer`。確保存在 frame pointer，可讓解讀堆疊追蹤更容易。由於 debug 建置不會出貨，將符號留在可執行檔中是沒問題的。含有除錯資訊的程式不會有效能損失。例如請參閱 [How does the gcc -g option affect performance?](https://gcc.gnu.org/ml/gcc-help/2005-03/msg00032.html)

最後，您應該確保您的專案包含額外的診斷函式庫，例如 `dmalloc` 與 [Address Sanitizer](https://github.com/google/sanitizers/tree/master/hwaddress-sanitizer)。一些記憶體檢查工具的比較可以在 [Comparison Of Memory Tools](https://github.com/google/sanitizers/wiki/AddressSanitizerComparisonOfMemoryTools) 找到。如果您的 debug 建置中沒有包含額外的診斷，那麼您應該開始使用它們，因為找到您原本沒在找的錯誤，是件好事。

#### Release 建置

Release 建置是您的客戶所收到的版本。它們是要在正式環境的硬體與伺服器上執行，應該可靠、安全且有效率。穩定的 release 建置，是開發期間辛勤努力的成果。

對於 release 建置，您應該將以下內容作為 release 建置的 `CFLAGS` 與 `CXXFLAGS` 的一部分：

```text
-On -g2
```

`-O`_`n`_ 設定針對速度或大小的最佳化（例如 `-Os` 或 `-O2`），而 `-g2` 確保會建立除錯資訊。

除錯資訊應被剝離（strip）並加以保留，以備需要為來自現場的當機報告還原符號（symbolication）時使用。雖然不理想，但除錯資訊可以保留在原處，而不會有效能損失。詳情請參閱 _[How does the gcc -g option affect performance?](https://gcc.gnu.org/ml/gcc-help/2005-03/msg00032.html)_。

Release 建置也應定義 `NDEBUG`，並確保沒有定義 `DEBUG`。除錯與診斷的時間已經結束，所以使用者拿到的是具備完整最佳化、沒有「programming diagnostics」，以及其他效率優勢的正式環境程式碼。如果您無法最佳化，或正在執行過度的記錄，通常意味著程式尚未準備好上線。

如果您一直依賴 `assert` 然後接著 `abort()`，那麼您一直在濫用「program diagnostics」，因為它在正式環境程式碼中沒有立足之地。如果您想要記憶體傾印（memory dump），請自行建立，這樣使用者就不必擔心機密與其他敏感資訊被寫入檔案系統並以純文字寄出。

對於 Windows，debug 建置使用 `/Od`，release 建置使用 `/Ox`、`/O2` 或 `/Os`。詳情請參閱 Microsoft 的 [/O Options (Optimize Code)](https://docs.microsoft.com/en-us/cpp/build/reference/o-options-optimize-code)。

#### Test 建置

Test 建置用來透過正面與負面的測試套件，提供啟發式（heuristic）的驗證。在 test 設定下，會測試所有介面，以確保它們符合規格與期望。「期望」是主觀的，但應包含沒有當機，也不會破壞您的記憶體配置區（memory arena），即使面對負面測試也一樣。

由於會測試所有介面（而不只是公開的介面），您的 `CFLAGS` 與 `CXXFLAGS` 應包含：

```text
-Dprotected=public -Dprivate=public
```

您也應該把 `__attribute__` `((visibility` `("hidden")))` 改成 `__attribute__` `((visibility` `("default")))`。

幾乎每個人都能把正面測試做對，所以不需要多說。負面的自我測試有趣得多，您應該專注於設法讓您的程式失敗，以便驗證它能優雅地失敗。請記住，壞人在嘗試讓您的程式失敗時不會客氣，而且透過錯誤報告或在 [Full Disclosure](https://nmap.org/mailman/listinfo/fulldisclosure) 或 [Bugtraq](https://www.securityfocus.com/archive) 上客串登場而丟臉的，是您的專案——不是您所引入的 `<some library>`。

#### Sanitizer 與 Valgrind

在啟用執行階段檢查的情況下執行您的測試，以抓到測試所涵蓋路徑上的錯誤。[AddressSanitizer（ASan）](https://clang.llvm.org/docs/AddressSanitizer.html)可以偵測越界存取與 use-after-free；[UndefinedBehaviorSanitizer（UBSan）](https://clang.llvm.org/docs/UndefinedBehaviorSanitizer.html)可以偵測未定義行為，例如有號整數溢位。使用 GCC 或 Clang 時，在編譯與連結 test 建置時加入這些旗標：

```text
-O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer -fno-sanitize-recover=all
```

`-O1`、`-g` 與 `-fno-omit-frame-pointer` 有助於產生有用的錯誤報告。大多數 UBSan 檢查[預設會回報錯誤並繼續執行](https://clang.llvm.org/docs/UndefinedBehaviorSanitizer.html)，所以測試可能在已回報錯誤的情況下仍然通過；`-fno-sanitize-recover=all` 會讓偵測到的錯誤以非零的結束狀態終止程式。請在開發與持續整合（CI）期間使用這個結合 ASan/UBSan 的建置，但不要出貨：[ASan 的執行階段是為測試而設計的](https://clang.llvm.org/docs/AddressSanitizer.html#security-considerations)，且通常會讓執行時間加倍。

在[受支援的平台](https://valgrind.org/info/platforms.html)上，當您無法重新建置某個可執行檔或它所使用的函式庫時，請在 [Valgrind Memcheck](https://valgrind.org/docs/manual/quick-start.html) 下執行未使用 ASan 建置的可執行檔。例如，`valgrind --leak-check=full --error-exitcode=1 ./test_suite` 會檢查記憶體錯誤並[詳細回報洩漏](https://valgrind.org/docs/manual/mc-manual.html)；[`--error-exitcode`](https://valgrind.org/docs/manual/manual-core.html) 會讓回報的錯誤使測試失敗。[Memcheck 無法偵測靜態或堆疊陣列的溢位](https://valgrind.org/docs/manual/quick-start.html)。對於您可以重新建置的程式碼，請在另一次測試執行中使用 ASan。

### Autotools

自動設定工具在許多基於 Linux 與 Unix 的系統上很普遍，這些工具包括 _Autoconf_、_Automake_、_config_ 與 _Configure_。這些工具共同運作，從腳本與範本檔案產生專案檔案。程序完成後，您的專案應該已設定好，可以用 `make` 建置。

使用自動設定工具時，有幾個值得一提的相關檔案。這些檔案是 Autotools 鏈的一部分，包括 `m4` 與各種 `*.in`、`*.ac`（Autoconf）及 `*.am`（Automake）檔案。有時，您必須開啟它們或產生出的 makefile，來調整「預設」設定。

工具鏈中的命令列設定工具有三個缺點：(1) 它們常常忽略使用者的要求、(2) 切換建置旗標可能重複使用先前設定所產生的物件檔，以及 (3) 安全性通常不是目標。

為了示範第一個問題，請以下列方式設定您的專案：`configure` `CFLAGS="-Wall` `-fPIE"` `CXXFLAGS="-Wall` `-fPIE"` `LDFLAGS="-pie"`。您可能會發現 Autotools 忽略了您的要求，這意味著下面的命令不會產生預期的結果。作為替代做法，您必須開啟 `m4` 腳本、`makefile.in` 或 `makefile.am`，並修正設定。

```bash
$ configure CFLAGS="-Wall -Wextra -Wconversion -fPIE -Wno-unused-parameter
    -Wformat=2 -Wformat-security -fstack-protector-all -Wstrict-overflow"
    LDFLAGS="-pie -z,noexecstack -z,noexecheap -z,relro -z,now"
```

對於第二點，請對不同設定使用[獨立的建置目錄](https://www.gnu.org/software/automake/manual/html_node/VPATH-Builds.html)。Make [會檢查先決條件與目標的修改時間](https://pubs.opengroup.org/onlinepubs/9699919799/utilities/make.html)，所以光是變更 `CFLAGS` 或 `CXXFLAGS`，並不能確保現有的物件檔會被重建。為 debug、test 與 release 建置使用獨立的建置目錄，有助於避免重複使用以不同強化旗標編譯的物件檔。

最後，您可能會失望地發現，Autoconf 與 Automake 等工具錯過了許多與安全相關的機會，並且開箱即不安全。有許多編譯器開關與連結器旗標能改善程式的防禦姿態，但它們預設並沒有「開啟」。像 Autoconf 這類本該處理這種情況的工具，往往提供的是服務最低共同標準的設定。

Automake 郵寄清單最近的一場討論說明了這個問題：_[Enabling compiler warning flags](https://lists.gnu.org/archive/html/autoconf/2012-12/msg00038.html)_。改善預設設定的嘗試遭遇阻力，並沒有採取任何行動。阻力的形式通常是：「`<some useful warning> also produces false positives`」或「`<some obscure platform> does not support <established security feature>`」。值得注意的是，_[Secure Programming for Linux and Unix HOWTO](https://dwheeler.com/secure-programs/)_ 的作者 David Wheeler，就是試圖改善這種姿態的人之一。

### Makefile

請將必要的強化旗標與使用者提供的選項分開。例如，`make CFLAGS=-O2` 可以[覆寫 makefile 預設的 `CFLAGS`](https://pubs.opengroup.org/onlinepubs/9699919799/utilities/make.html#tag_20_76_13_05)，並丟掉在那裡設定的堆疊保護旗標。

請檢查 release 建置的編譯器與連結器命令，然後[驗證所產生二進位檔中的保護機制](#verification)。

### 整合

專案層級的整合，提供了以領域專屬知識強化您的程式或函式庫的機會。例如，如果平台支援位置獨立可執行檔（Position Independent Executables，PIE 或 ASLR）與資料執行防止（data execution prevention，DEP），那麼您應該與它整合。不這麼做的後果，可能導致遭到利用。一個例子是 KingCope 在 2012 年 12 月針對 MySQL 公布的 0-day（CVE-2012-5579 與 CVE-2012-5612 等）。與平台安全機制整合，本可削弱其中許多 0-day。

您也有機會納入對業務邏輯支援非必要、但有幫助的函式庫。例如，如果您在有 [DMalloc](https://dmalloc.com) 或 [Address Sanitizer](https://github.com/google/sanitizers/tree/master/hwaddress-sanitizer) 的平台上工作，您或許應該在 debug 建置中使用它。

對於 Ubuntu，DMalloc 可從套件管理員取得，並可用 `sudo apt install libdmalloc5` 安裝。對於 Apple 平台，它以 scheme 選項的形式提供。Address Sanitizer 在許多平台的 [GCC 4.8 及以上版本](https://gcc.gnu.org/gcc-4.8/changes.html)中可用。

此外，專案層級的整合也是強化您所選擇引入的第三方函式庫的機會。因為是您選擇引入它們，所以您與您的使用者要對它們負責。如果您或您的使用者要接受 `SP800-53` 稽核，第三方函式庫將在範圍內，因為供應鏈也包含在內（特別是 SA-12 項目，供應鏈保護）。這些稽核不限於美國聯邦領域——金融機構也會進行審查。違反此指引的一個完美例子是 [CVE-2012-1525](https://nvd.nist.gov/vuln/detail/CVE-2012-1525)，這是由於 [Adobe 引入了有缺陷的 Sablotron 函式庫](https://www.agarri.fr/blog/index.html)。

另一個例子是引入 OpenSSL。您知道 (1) [SSLv2 不安全](https://www.schneier.com/academic/paperfiles/paper-ssl-revised.pdf)、(2) [SSLv3 不安全](https://blog.qualys.com/ssllabs/2014/10/15/ssl-3-is-dead-killed-by-the-poodle-attack)，以及 (3) [壓縮不安全](https://arstechnica.com/security/2012/09/crime-hijacks-https-sessions/)（以及其他）。此外，假設您不使用硬體與引擎，且只允許靜態連結。根據這些知識與規格，您會將 OpenSSL 函式庫設定如下：

```bash
$ Configure darwin64-x86_64-cc -no-hw -no-engine -no-comp -no-shared
    -no-dso -no-ssl2 -no-ssl3 --openssldir=…
```

_請特別注意_：您可能會想要引擎，尤其是在 Ivy Bridge 微架構（第 3 代 Intel Core i5 與 i7 處理器）上。若要讓 OpenSSL 使用處理器的亂數產生器（透過 `rdrand` 指令），您需要呼叫 OpenSSL 的 `ENGINE_load_rdrand()` 函式，然後以 `ENGINE_METHOD_RAND` 呼叫 `ENGINE_set_default`。詳情請參閱 [OpenSSL's Random Numbers](https://wiki.openssl.org/index.php/Random_Numbers)。

如果您在沒有這些開關的情況下設定，那麼您很可能會有易受攻擊的程式碼／函式庫，並有稽核不通過的風險。如果程式是遠端伺服器，則下列命令會顯示通道上是否啟用了壓縮：

```bash
echo "GET / HTTP1.0" | openssl s_client -connect <nowiki>example.com:443</nowiki>
```

`nm` 或 `openssl` `s_client` 會顯示用戶端已啟用壓縮。事實上，`OPENSSL_NO_COMP` 前置處理器巨集內的任何符號都可以作證，因為 `-no-comp` 會被轉譯為 `CFLAGS` 的定義。

```bash
$ nm /usr/local/ssl/iphoneos/lib/libcrypto.a 2>/dev/null | egrep -i "(COMP_CTX_new|COMP_CTX_free)"
0000000000000110 T COMP_CTX_free
0000000000000000 T COMP_CTX_new
```

更糟糕的是，對於明確詢問設定與協定的稽核員，所給的答案是：「我們不使用弱的／受損的／被破解的加密演算法」或「我們遵循最佳實務」。使用壓縮會告訴稽核員，您在不安全的設定中使用了受損的協定，並且沒有遵循最佳實務。這很可能會讓警鈴大作，並讓稽核員對更多項目更深入地調查。

## 前置處理器

### 設定

為每個[建置設定](#build-configurations)明確設定前置處理器的定義。如果專案使用 `DEBUG` 來啟用額外的檢查，請確保其 debug 建置讓 `NDEBUG` 保持未定義，以便標準斷言也會執行。

### ASSERT

使用 `assert` 在開發期間檢查內部假設。請讓輸入驗證與錯誤處理保持在一般的控制流程中，使它們在每個建置中都會執行。

[標準的 `assert` 巨集](https://pubs.opengroup.org/onlinepubs/9699919799/functions/assert.html)在檢查失敗時會呼叫 `abort()`。在引入 `<assert.h>` 之前定義 `NDEBUG`，會完全停用該檢查。請參閱下方的[範圍與錯誤檢查](#warning-suppression)。

### 其他巨集

其他巨集包括為了正確且安全整合所需的任何巨集。這包括將程式與平台（例如 MFC 或 Cocoa/CocoaTouch）及函式庫（例如 Crypto++ 或 OpenSSL）整合。這可能是個挑戰，因為您必須精通您的平台與所有引入的函式庫與框架。下方的清單說明了整合時所需要的細節程度。

雖然清單中缺少 Boost，但它似乎缺乏建議、額外的 debug 診斷與強化指南。詳情請參閱 _[BOOST Hardening Guide (Preprocessor Macros)](https://stackoverflow.com/questions/14927033/boost-hardening-guide-preprocessor-macros)_。此外，Tim Day 指出 _[\[boost.build\] should we not define \_SECURE_SCL=0 by default for all msvc toolsets](https://lists.boost.org/Archives/boost/2008/12/145749.php)_，這是最近一場與強化（或缺乏強化）相關的討論。

除了您應該定義什麼之外，定義某些巨集與取消定義另一些巨集，應該會觸發與安全相關的缺陷。例如，Linux 上的 `-U_FORTIFY_SOURCES`，以及 Windows 上的 `_CRT_SECURE_NO_WARNINGS=1`、`_SCL_SECURE_NO_WARNINGS`、`_ATL_SECURE_NO_WARNINGS` 或 `STRSAFE_NO_DEPRECATE`。

![AdditionalPlatformLibraryMacrosTable](../assets/C-Based_Toolchain_Hardening_AdditionalPlatformLibraryMacrosTable.png)

a) 使用來自發行版的預先編譯函式庫（例如 Boost）時，請小心 `_GLIBCXX_DEBUG`。存在 ABI 不相容的問題，結果很可能是當機。您必須以 `_GLIBCXX_DEBUG` 編譯 Boost，或省略 `_GLIBCXX_DEBUG`。

b) 詳情請參閱 libstdc++ 手冊的[第 5 章，Diagnostics](https://gcc.gnu.org/onlinedocs/libstdc++/manual/concept_checking.html)。

c) SQLite 的安全刪除會在銷毀時將記憶體清零（zeroize）。依需要定義，並且在美國聯邦機構中一律要定義，因為 FIPS 140-2 Level 1 要求清零。

d) _N_ 預設為 0644，這意味著每個人都有某種程度的存取權。

e) 強制暫存表使用記憶體（沒有未加密的資料寫入磁碟）。

## 編譯器與連結器

編譯器警告能在程式碼出貨前抓到一些常見的缺陷，例如格式字串錯誤與符號轉換錯誤。二進位緩解旗標會讓記憶體安全錯誤更難被利用。它們可能被繞過，且不能取代修復錯誤。

以下的旗標是 [OpenSSF Compiler Options Hardening Guide for C and C++](https://best.openssf.org/Compiler-Hardening-Guides/Compiler-Options-Hardening-Guide-for-C-and-C++.html#tldr-what-compiler-options-should-i-use) 基準的子集。完整清單、理由，以及編譯器與作業系統版本需求，請從那裡開始。

### GCC 與 Clang

GCC 與 Clang 使用大致相同的強化旗標。下方的 `-Wl,-z,...` 連結器選項適用於 Linux 與 BSD 等 ELF 目標，不適用於 macOS。請參閱 [GCC Instrumentation Options](https://gcc.gnu.org/onlinedocs/gcc/Instrumentation-Options.html)、[GCC Warning Options](https://gcc.gnu.org/onlinedocs/gcc/Warning-Options.html) 與 [Clang Command Line Reference](https://clang.llvm.org/docs/ClangCommandLineReference.html)。

#### 編譯期診斷與警告

- `-Wall -Wextra`：啟用基準的診斷警告，涵蓋部分未定義行為、未初始化的變數與常見的實作缺陷；無法抓到更深層的邏輯缺陷或架構性弱點。
- `-Wformat=2 -Wformat-security -Werror=format-security`：對非字面（non-literal）的格式字串發出警告，並在傳入且沒有引數時（例如 `printf(s)`）視為錯誤；這能減少但無法消除格式字串錯誤，所以請一律使用字面的格式字串。
- `-Wconversion`：對可能改變值或符號的隱含型別轉換發出警告；對無害的轉換可能產生吵雜的診斷，需要明確的轉型（cast）。
- `-Wimplicit-fallthrough`：當 switch 的 case 在沒有 break、return 或 fallthrough 標註的情況下直通（fall through）時發出警告；需要明確標註刻意的 fallthrough 情況。
- `-Werror`（或選擇性的 `-Werror=<warning>`）：將編譯器警告視為嚴重錯誤，以防止忽略編譯器所診斷出的缺陷；在更新引入新診斷的工具鏈時，可能導致建置失敗。

#### 堆疊與記憶體保護

- `-fstack-protector-strong`：在具有易受攻擊緩衝區的函式中插入堆疊金絲雀（stack canary），並在函式返回時檢查；能偵測到達返回位址的線性溢位，但無法偵測堆積（heap）溢位、其他區域變數的覆寫或任意寫入。
- `-fstack-clash-protection`：以逐頁探測堆疊的方式防範堆疊碰撞（stack-clash）攻擊，使動態堆疊配置無法繞過防護頁（guard page）；無法防止堆疊耗盡，或已配置框架（frame）內的緩衝區溢位。
- `-D_FORTIFY_SOURCE=3`（或 `-D_FORTIFY_SOURCE=2`）：透過在編譯期與執行期驗證緩衝區邊界，強化標準 C 函式庫的記憶體與字串函式；需要最佳化（`-O1` 或更高），且無法檢查編譯器無法判定大小的緩衝區。
- `-D_GLIBCXX_ASSERTIONS`（libstdc++）或 `-D_LIBCPP_HARDENING_MODE=_LIBCPP_HARDENING_MODE_FAST`（libc++）：為 C++ 標準函式庫容器啟用執行期邊界檢查；會增加執行期負擔。

#### 二進位配置與控制流程緩解

- `-fPIE`（編譯器）與 `-pie`（連結器）：產生位置獨立可執行檔，以啟用完整的位址空間配置隨機化（ASLR）；僅適用於可執行的二進位檔，且無法防止位址洩漏（資訊揭露）。
- `-Wl,-z,relro -Wl,-z,now`：透過在載入時解析符號，並將重定位表與全域偏移表（Global Offset Table）標記為唯讀，啟用完整的重定位唯讀（Relocation Read-Only，RELRO）；對於有許多動態符號的二進位檔，會增加程式啟動時間。
- `-Wl,-z,noexecstack`：將堆疊標記為不可執行（NX），使注入堆疊上的程式碼無法執行；無法防止重新利用現有可執行記憶體的程式碼重用（code-reuse）攻擊。
- `-fcf-protection=full`（僅限 x86）：為 Intel 控制流程強制技術（Control-flow Enforcement Technology，CET）的影子堆疊（shadow stack）與間接分支追蹤（indirect branch tracking，IBT）輸出標記。在 Linux 使用者空間，[只有影子堆疊會被強制執行](https://docs.kernel.org/arch/x86/shstk.html)，它保護返回位址免於返回導向程式設計（ROP）；而針對跳躍導向程式設計（JOP）的 IBT 則不會。需要 CPU、核心與 C 函式庫的支援。

#### 驗證

請使用 [checksec](https://github.com/slimm609/checksec) 之類的工具，確認 Linux 二進位檔具備哪些緩解措施（RELRO、堆疊金絲雀、NX、PIE、`_FORTIFY_SOURCE`）。

### Microsoft Visual C++（MSVC）

Microsoft Visual C++ 為 Windows 平台提供用於安全強化的編譯器與連結器開關。官方參考文件包括 [MSVC Compiler Options Listed by Category](https://learn.microsoft.com/en-us/cpp/build/reference/compiler-options-listed-by-category?view=msvc-170)、[MSVC Linker Options](https://learn.microsoft.com/en-us/cpp/build/reference/linker-options?view=msvc-170) 與 [Microsoft Security Best Practices for C++](https://learn.microsoft.com/en-us/cpp/security/security-best-practices-for-cpp?view=msvc-170)。

#### 編譯器警告與靜態分析

- [`/W4`](https://learn.microsoft.com/en-us/cpp/build/reference/compiler-option-warning-level?view=msvc-170)：啟用嚴格且實用的警告等級，涵蓋未初始化的變數、資料截斷與符號不一致；不會啟用 `/Wall` 所提供的所有可能的資訊性警告。
- [`/WX`](https://learn.microsoft.com/en-us/cpp/build/reference/compiler-option-warning-level?view=msvc-170)：將所有編譯器警告視為嚴重錯誤，以確保診斷在部署前已解決；在更新引入新警告的工具鏈時，可能導致建置失敗。
- [`/sdl`](https://learn.microsoft.com/en-us/cpp/build/reference/sdl-enable-additional-security-checks?view=msvc-170)：透過將與安全相關的警告視為錯誤，並強制執行嚴格的執行期緩衝區檢查，啟用額外的安全開發生命週期（Security Development Lifecycle）檢查；僅限於編譯器所定義的特定警告與檢查集合。
- [`/analyze`](https://learn.microsoft.com/en-us/cpp/build/reference/analyze-code-analysis?view=msvc-170)：執行編譯期的靜態程式碼分析，以偵測記憶體安全問題、空指標解參考（null pointer dereference）與 API 誤用；會增加建置時間。

#### 堆疊與記憶體保護

- [`/GS`](https://learn.microsoft.com/en-us/cpp/build/reference/gs-buffer-security-check?view=msvc-170)（緩衝區安全檢查）：預設為開啟；請勿停用。在具有易受攻擊緩衝區的函式之返回位址之前（在 x86 上還包括例外處理常式位址之前）放置安全 cookie；無法保護堆積緩衝區，或編譯器不視為易受攻擊的區域變數。

#### 控制流程完整性與二進位配置

- [`/guard:cf`](https://learn.microsoft.com/en-us/cpp/build/reference/guard-enable-control-flow-guard?view=msvc-170)（Control Flow Guard）：藉由驗證間接呼叫的目標指向編譯器核准的函式，來緩解控制流程劫持；必須同時在編譯器與連結器中啟用，且無法保護堆疊上的返回位址。
- [`/guard:ehcont`](https://learn.microsoft.com/en-us/cpp/build/reference/guard-enable-eh-continuation-metadata?view=msvc-170)（例外處理（EH）Continuation Guard）：產生列出有效例外處理接續目標的中繼資料，以防止例外展開（unwinding）期間的控制流程劫持。請同時傳給編譯器與連結器。僅支援 64 位元行程，且是為了與 CET 影子堆疊搭配使用；沒有啟用它所建置的模組不會受到保護。
- [`/DYNAMICBASE`](https://learn.microsoft.com/en-us/cpp/build/reference/dynamicbase-use-address-space-layout-randomization?view=msvc-170)（連結器，預設為開啟）：透過指示作業系統載入器隨機化二進位檔的載入位址來啟用 ASLR；無法防止揭露重定位基底位址的記憶體洩漏攻擊。
- [`/HIGHENTROPYVA`](https://learn.microsoft.com/en-us/cpp/build/reference/highentropyva-support-64-bit-aslr?view=msvc-170)（連結器）：啟用 64 位元高熵（high-entropy）ASLR，以增加位址隨機化的空間；僅適用於 64 位元目標，且需要 `/DYNAMICBASE`。
- [`/NXCOMPAT`](https://learn.microsoft.com/en-us/cpp/build/reference/nxcompat-compatible-with-data-execution-prevention?view=msvc-170)（連結器，預設為開啟）：將可執行檔標記為與資料執行防止（DEP）相容，防止從資料頁面執行程式碼；無法防止從現有可執行記憶體執行的程式碼重用攻擊。
- [`/CETCOMPAT`](https://learn.microsoft.com/en-us/cpp/build/reference/cetcompat?view=msvc-170)（連結器）：將可執行映像標記為與 CET 影子堆疊相容；僅限 x64，且需要支援 CET 的處理器與作業系統。

### 警告抑制

嚴格的警告等級會產生一些誤報，因為編譯器無法得知每個執行期不變式（invariant）。請在程式碼中抑制個別的誤報。不要全域關閉警告。

消除虛假警告能讓您專注於重要的警告。首先是未使用的參數（例如 `argc` 或 `argv`）。在現代 C++（C++17 及更新版本）中，優先使用標準的 `[[maybe_unused]]` 屬性；在 C 或較早的標準中，請定義一個未使用參數的巨集，或把參數轉型為 `void`：

```c
#define UNUSED_PARAMETER(x) ((void)(x))
…

int main(int argc, char* argv[])
{
    UNUSED_PARAMETER(argc);
    UNUSED_PARAMETER(argv);
    …
}
```

在抑制警告之前，先修復底層的轉換或截斷風險。請在 release 建置中保持這些檢查啟用。

- 如果某個值必須是非負數，請在將其轉換為無號型別之前，拒絕負數輸入。
- 剖析目的地連接埠時，請拒絕無效輸入，並在縮窄該值之前檢查 [16 位元連接埠範圍](https://www.rfc-editor.org/rfc/rfc6335.html#section-6)。
- 以 `snprintf` 建構路徑時，請在使用該路徑之前[檢查回傳值](https://www.man7.org/linux/man-pages/man3/snprintf.3.html#RETURN_VALUE)。負值表示錯誤。大於或等於緩衝區大小的結果表示發生截斷。

這個問題很普遍，而不只是無聊的使用者空間程式。像 SELinux 這種提供高完整性程式碼的專案，也會發生靜默截斷。以下取自一個已核准的 SELinux 修補程式，即使有人評論它在 `compute_create.c` 的 `security_compute_create_name` 函式中有靜默截斷的問題。

```c
12  int security_compute_create_raw(security_context_t scon,
13                                  security_context_t tcon,
14                                  security_class_t   tclass,
15                                  security_context_t * newcon)
16  {
17    char path[PATH_MAX];
18    char *buf;
19    size_t size;
20    int fd, ret;
21
22    if (!selinux_mnt) {
23      errno = ENOENT;
24      return -1;
25    }
26
27    snprintf(path, sizeof path, "%s/create", selinux_mnt);
28    fd = open(path, O_RDWR);
```

如果 `snprintf` 截斷了路徑，`open` 就可能存取到不同的檔案。

## 執行階段

前面的章節專注於讓您的專案準備好邁向成功。本節將探討以更多診斷與防禦執行的額外提示。並非所有平台都是平等的——對 GNU Linux 而言，要在[編譯與靜態連結之後才為程式加入強化](https://sourceware.org/ml/binutils/2012-03/msg00309.html)是困難甚至不可能的，而 Windows 則允許透過下載在建置之後進行強化。請記住，目標是快速找到第一個失敗點，以便改善程式碼的可靠性與安全性。

### Xcode

Xcode 提供額外的[程式碼診斷](https://developer.apple.com/documentation/code_diagnostics)，能協助找出記憶體錯誤與物件使用問題。可透過 _Products_ 選單項目、_Scheme_ 子選單項目，然後選擇 _Edit_ 來管理 scheme。從編輯器中，前往 _Diagnostics_ 分頁。在下圖中，為除錯循環啟用了四項額外的工具：Scribble guards、Edge guards、Malloc guards 與 Zombies。

![XCode2](../assets/C-Based_Toolchain_Hardening_XCode2.png)

使用某些防護有一個注意事項：Apple 只在模擬器上提供它們，而不提供給實體裝置。過去，這些防護在裝置與模擬器上都可用。

#### Windows

Visual Studio 提供許多在開發期間使用的除錯輔助功能。這些輔助功能稱為[受控偵錯助理（Managed Debugging Assistants，MDAs）](https://docs.microsoft.com/en-us/dotnet/framework/debug-trace-profile/diagnosing-errors-with-managed-debugging-assistants)。您可以在 _Debug_ 選單、_Exceptions_ 子選單中找到 MDA。MDA 讓您可以調整除錯體驗，例如篩選除錯器應該中斷的例外。更多詳情請參閱 Stephen Toub 的 _[Let The CLR Find Bugs For You With Managed Debugging Assistants](https://docs.microsoft.com/en-us/archive/msdn-magazine/2006/may/let-the-clr-find-bugs-for-you-with-managed-debugging-assistants)_。

![Windows1](../assets/C-Based_Toolchain_Hardening_Windows1.png)

最後，對於執行階段強化，Microsoft 提供了 **Windows Defender Exploit Guard** 與 **Process Mitigation Management Tool**。  
[Windows Defender Exploit Guard](https://learn.microsoft.com/en-us/defender-endpoint/exploit-protection) 取代了 EMET，並提供進階的漏洞利用防護功能。  

此外，[Process Mitigation Management Tool](https://learn.microsoft.com/en-us/defender-endpoint/customize-exploit-protection)（`ProcessMitigations` 模組）讓管理員可以透過 PowerShell 與群組原則設定漏洞利用緩解政策。

![Windows2](../assets/C-Based_Toolchain_Hardening_Windows2.png)

## 參考資料

- [OpenSSF: Compiler Options Hardening Guide for C and C++](https://best.openssf.org/Compiler-Hardening-Guides/Compiler-Options-Hardening-Guide-for-C-and-C++.html)
- [GCC: Instrumentation Options](https://gcc.gnu.org/onlinedocs/gcc/Instrumentation-Options.html)
- [Clang Compiler User’s Manual](https://clang.llvm.org/docs/UsersManual.html)
- [Microsoft: Security Best Practices for C++](https://learn.microsoft.com/en-us/cpp/security/security-best-practices-for-cpp?view=msvc-170)
