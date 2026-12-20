# 學習路線

144 份文件一次讀完不切實際。這條路線挑出最重要的約 40 份，分成 8 站，**由淺入深、前一站是後一站的基礎**。
每站大約 1～2 週（每天讀 1 份導讀），全部走完你會對「一個網站從登入到上線，哪些地方會出事、怎麼防」有完整的概念。

```text
第1站 建立觀念
   ↓
第2站 登入與密碼 ──→ 第3站 登入後能做什麼（權限）
                         ↓
第4站 壞資料進來（注入） ──→ 第5站 瀏覽器端的攻擊
                         ↓
第6站 API 與資料保護
   ↓
第7站 上線與維運（雲端、日誌、供應鏈）
   ↓
第8站 新興主題：AI 安全
```

## 第 1 站：建立觀念 { #1 }

先知道資安在保護什麼、攻擊者怎麼想。

- [ ] [資安術語](cheatsheets/Security_Terminology_Cheat_Sheet.md) —— 先把常見名詞搞懂
- [ ] [安全產品設計](cheatsheets/Secure_Product_Design_Cheat_Sheet.md) —— 在設計階段就把安全想進去
- [ ] [威脅建模](cheatsheets/Threat_Modeling_Cheat_Sheet.md) —— 「誰會攻擊我？從哪裡？」的思考方法
- [ ] [濫用案例](cheatsheets/Abuse_Case_Cheat_Sheet.md) —— 從壞人的角度寫需求
- [ ] [攻擊面分析](cheatsheets/Attack_Surface_Analysis_Cheat_Sheet.md) —— 找出系統所有對外的入口

## 第 2 站：登入與密碼 { #2 }

幾乎所有系統都有登入，這也是最常被攻擊的地方。

- [ ] [身分驗證](cheatsheets/Authentication_Cheat_Sheet.md)
- [ ] [密碼儲存](cheatsheets/Password_Storage_Cheat_Sheet.md)
- [ ] [多因素驗證](cheatsheets/Multifactor_Authentication_Cheat_Sheet.md)
- [ ] [忘記密碼](cheatsheets/Forgot_Password_Cheat_Sheet.md)
- [ ] [撞庫攻擊防護](cheatsheets/Credential_Stuffing_Prevention_Cheat_Sheet.md)
- [ ] [Session 管理](cheatsheets/Session_Management_Cheat_Sheet.md)

## 第 3 站：登入後能做什麼 { #3 }

「你是誰」之後的問題是「你可以做什麼」。權限錯誤是 OWASP Top 10 第一名。

- [ ] [授權](cheatsheets/Authorization_Cheat_Sheet.md)
- [ ] [授權設計模式](cheatsheets/Authorization_Patterns_Cheat_Sheet.md)
- [ ] [不安全的直接物件參考（IDOR）](cheatsheets/Insecure_Direct_Object_Reference_Prevention_Cheat_Sheet.md)
- [ ] [大量賦值（Mass Assignment）](cheatsheets/Mass_Assignment_Cheat_Sheet.md)
- [ ] [商業邏輯安全](cheatsheets/Business_Logic_Security_Cheat_Sheet.md)

## 第 4 站：壞資料進來 { #4 }

使用者輸入的東西永遠不能直接相信。

- [ ] [輸入驗證](cheatsheets/Input_Validation_Cheat_Sheet.md)
- [ ] [SQL 注入防護](cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.md)
- [ ] [查詢參數化](cheatsheets/Query_Parameterization_Cheat_Sheet.md)
- [ ] [注入攻擊防護總覽](cheatsheets/Injection_Prevention_Cheat_Sheet.md)
- [ ] [作業系統指令注入](cheatsheets/OS_Command_Injection_Defense_Cheat_Sheet.md)
- [ ] [檔案上傳](cheatsheets/File_Upload_Cheat_Sheet.md)
- [ ] [伺服器端請求偽造（SSRF）](cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.md)

## 第 5 站：瀏覽器端的攻擊 { #5 }

攻擊者不只打伺服器，也會利用使用者的瀏覽器。

- [ ] [跨站腳本（XSS）防護](cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.md)
- [ ] [跨站請求偽造（CSRF）防護](cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.md)
- [ ] [內容安全政策（CSP）](cheatsheets/Content_Security_Policy_Cheat_Sheet.md)
- [ ] [點擊劫持防禦](cheatsheets/Clickjacking_Defense_Cheat_Sheet.md)
- [ ] [HTTP 安全標頭](cheatsheets/HTTP_Headers_Cheat_Sheet.md)

## 第 6 站：API 與資料保護 { #6 }

- [ ] [REST API 安全](cheatsheets/REST_Security_Cheat_Sheet.md)
- [ ] [JSON Web Token](cheatsheets/JSON_Web_Token_Cheat_Sheet.md)
- [ ] [傳輸層安全（TLS）](cheatsheets/Transport_Layer_Security_Cheat_Sheet.md)
- [ ] [加密儲存](cheatsheets/Cryptographic_Storage_Cheat_Sheet.md)
- [ ] [機密管理（Secrets）](cheatsheets/Secrets_Management_Cheat_Sheet.md)
- [ ] [使用者隱私保護](cheatsheets/User_Privacy_Protection_Cheat_Sheet.md)

## 第 7 站：上線與維運 { #7 }

- [ ] [日誌記錄](cheatsheets/Logging_Cheat_Sheet.md)
- [ ] [錯誤處理](cheatsheets/Error_Handling_Cheat_Sheet.md)
- [ ] [阻斷服務防護](cheatsheets/Denial_of_Service_Cheat_Sheet.md)
- [ ] [Docker 安全](cheatsheets/Docker_Security_Cheat_Sheet.md)
- [ ] [有漏洞的相依套件管理](cheatsheets/Vulnerable_Dependency_Management_Cheat_Sheet.md)
- [ ] [軟體供應鏈安全](cheatsheets/Software_Supply_Chain_Security_Cheat_Sheet.md)
- [ ] [CI/CD 安全](cheatsheets/CI_CD_Security_Cheat_Sheet.md)

## 第 8 站：新興主題 —— AI 安全 { #8 }

- [ ] [LLM Prompt Injection 防護](cheatsheets/LLM_Prompt_Injection_Prevention_Cheat_Sheet.md)
- [ ] [AI Agent 安全](cheatsheets/AI_Agent_Security_Cheat_Sheet.md)
- [ ] [MCP 安全](cheatsheets/MCP_Security_Cheat_Sheet.md)
- [ ] [用 AI 寫程式的安全注意事項](cheatsheets/Secure_Coding_with_AI_Cheat_Sheet.md)

## 動手練習：用 AI 寫安全程式 { #practice }

讀完第 2、4、8 站之後，就可以挑戰這四個練習，把讀到的知識用在「請 AI 寫程式」上：

- [ ] [練習一：安全的登入功能](exercises/ex1-password.md)（搭配第 2 站）
- [ ] [練習二：不怕注入的留言板](exercises/ex2-comments.md)（搭配第 4、5 站）
- [ ] [練習三：請 AI 當資安審查員](exercises/ex3-review.md)（搭配第 7、8 站）
- [ ] [練習四（總結）：一個功能走完五道資安關卡](exercises/ex4-lifecycle.md)（前三題做完再做）

## 走完之後

- 到[全部文件清單](all.md)挑你工作或興趣相關的語言、框架（例如 Django、React、Node.js）。
- 想更系統化，可以接著看 OWASP 的 [Top 10](https://owasp.org/Top10/) 與 [ASVS](https://owasp.org/www-project-application-security-verification-standard/)。

!!! tip "小提醒"
    這頁的打勾框也會記住。點文件連結去讀，讀完回來打勾，或在文件頁按「標記為已讀」都可以。
