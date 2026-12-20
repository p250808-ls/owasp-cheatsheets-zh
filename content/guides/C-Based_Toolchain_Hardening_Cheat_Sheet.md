---
title_zh: C/C++ 工具鏈強化
category: frameworks
level: 進階
summary: 用編譯器與連結器的設定，讓 C/C++ 程式更難被記憶體漏洞攻破。
---

## 一句話重點

在建置設定中開啟警告與防護旗標，讓 C/C++ 程式先天就更耐攻擊。

## 白話解釋

蓋房子時，裝修師傅可以選擇加裝防火門、安全玻璃，或什麼都不加。C/C++ 程式也一樣：同一份原始碼，用不同的編譯器與連結器設定，做出來的執行檔防禦力差很多。可惜多數專案（不論用 Autotools、makefile、Visual Studio 或 Xcode）都沒有認真設定這些選項。

C/C++ 容易出現緩衝區溢位、格式字串、整數轉換等記憶體問題。攻擊者利用這些漏洞可以蓋掉回傳位址、執行注入的程式碼。編譯器警告能在出貨前抓出一部分錯誤；防護旗標（如堆疊保護、位址隨機化）則讓漏洞更難被利用，但它們可以被繞過，不能取代修掉漏洞本身。

原文特別強調：這些防護必須在建置階段做，因為在某些平台上，執行檔發佈後很難或不可能再補上強化。工具鏈強化也不是萬靈丹，仍要搭配靜態分析、動態分析、安全撰碼與負面測試。

## 核心觀念

- **分成 Debug、Release、Test 三種建置**：Debug 不最佳化、完整除錯資訊（如 `-O0 -g3`）並定義 `DEBUG`；Release 最佳化並定義 `NDEBUG`；Test 讓所有介面都可被測試。
- **善用 Sanitizer 與 Valgrind**：測試建置加上 `-fsanitize=address,undefined -fno-sanitize-recover=all`，抓越界與未定義行為；ASan 只用於測試，不要出貨。
- **開啟警告並當成錯誤**：`-Wall -Wextra`、`-Wformat=2 -Wformat-security -Werror=format-security`、`-Wconversion`；MSVC 用 `/W4 /WX /sdl /analyze`。個別誤報就地抑制，不要全域關閉警告。
- **堆疊與記憶體防護**：`-fstack-protector-strong`、`-fstack-clash-protection`、`-D_FORTIFY_SOURCE=3`（需開最佳化）；MSVC 的 `/GS` 預設開啟，不要關。
- **位址與控制流程防護**：`-fPIE -pie`（ASLR）、`-Wl,-z,relro -Wl,-z,now`、`-Wl,-z,noexecstack`；MSVC 用 `/guard:cf`、`/DYNAMICBASE`、`/NXCOMPAT` 等。
- **把必要的強化旗標與使用者自訂選項分開**：例如 `make CFLAGS=-O2` 可能蓋掉 makefile 裡的 `CFLAGS`，連帶丟掉防護旗標。
- **assert 只做內部假設檢查**：輸入驗證與錯誤處理要寫在一般流程，因為 `NDEBUG` 會讓 assert 完全消失。
- **管理第三方函式庫**：你選用的函式庫就是你的責任，例如編譯 OpenSSL 時關掉不安全的 SSLv2、SSLv3 與壓縮功能。
- **驗證結果**：用 checksec 之類的工具確認 Linux 執行檔實際有哪些防護（RELRO、堆疊 canary、NX、PIE、FORTIFY）。

## 實際例子

**情境：格式字串與路徑截斷**

```c
/* ❌ 不安全：使用者輸入直接當格式字串 */
printf(user_input);

/* ✅ 安全：永遠使用字面格式字串 */
printf("%s", user_input);
```

編譯時加上 `-Wformat-security -Werror=format-security`，第一種寫法會直接建置失敗。

另一個例子：用 `snprintf` 組出檔案路徑，若被截斷就可能開到別的檔案。原文提醒要檢查回傳值：負值表示錯誤，大於等於緩衝區大小表示被截斷，再使用該路徑。

**情境：GCC 發佈建置的一組範例旗標**

```text
-O2 -Wall -Wextra -Wformat=2 -Werror=format-security
-fstack-protector-strong -D_FORTIFY_SOURCE=3 -fPIE
連結：-pie -Wl,-z,relro -Wl,-z,now -Wl,-z,noexecstack
```

這只是原文旗標的子集，完整清單請參考原文引用的 OpenSSF 編譯器強化指南。

## 自我檢查清單

- [ ] 專案是否分別有 Debug、Release、Test 建置，且各自定義 `DEBUG`／`NDEBUG`？
- [ ] 測試與 CI 是否用 ASan／UBSan（或 Valgrind）跑過？
- [ ] 是否啟用 `-Wall -Wextra`、格式字串警告，並讓關鍵警告變成錯誤？
- [ ] Release 是否開啟堆疊保護、FORTIFY、PIE、RELRO、noexecstack（或 MSVC 對應選項）？
- [ ] 強化旗標是否不會被使用者傳入的 `CFLAGS` 覆蓋？
- [ ] 不同設定是否使用獨立的建置目錄，避免沿用舊物件檔？
- [ ] 是否用 checksec 之類工具檢查過實際產出的執行檔？
- [ ] 第三方函式庫是否也用安全設定編譯？

## 常見誤解

- **誤解**：開了堆疊保護和 ASLR，程式就安全了。
  **事實**：這些是緩解措施，可以被繞過；原文明確說它們不能取代修掉漏洞。
- **誤解**：assert 可以拿來檢查使用者輸入。
  **事實**：Release 通常定義 `NDEBUG`，assert 會被移除；輸入驗證要用一般的程式流程。
- **誤解**：警告太多很吵，直接全域關掉就好。
  **事實**：應修正根本問題，個別誤報才就地抑制，不要全域關閉。

## 延伸閱讀

- [CI/CD 安全](CI_CD_Security_Cheat_Sheet.md)
- [軟體供應鏈安全](Software_Supply_Chain_Security_Cheat_Sheet.md)
- [輸入驗證](Input_Validation_Cheat_Sheet.md)
