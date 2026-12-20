# 資料庫安全 Cheat Sheet

## 簡介

本 Cheat Sheet 提供安全設定 MySQL、PostgreSQL、MariaDB 與 Microsoft SQL Server 等 SQL 資料庫的指引。
主要對象是負責管理或操作關聯式資料庫的應用程式開發人員與系統管理員。

關於應用程式層的注入防禦，請參閱 [SQL Injection Prevention Cheat Sheet](SQL_Injection_Prevention_Cheat_Sheet.md)。
關於非關聯式系統（例如 MongoDB、Redis、Cassandra、DynamoDB）的指引，請參閱 [NoSQL Security Cheat Sheet](NoSQL_Security_Cheat_Sheet.md)

## 保護後端資料庫

應用程式的後端資料庫應與其他伺服器隔離，並且只與盡可能少的主機連線。這項工作取決於系統與網路架構。可考慮下列建議：

- 停用網路（TCP）存取，要求所有存取都經由本機 socket 檔案或具名管道（named pipe）。
- 將資料庫設定為只綁定（bind）在 localhost。
- 以防火牆規則將網路連接埠的存取限制在特定主機。
- 將資料庫伺服器放在專用的內部網路區段，與應用程式伺服器隔離。
- 以驗證、HTTPS 與網路限制保護任何網頁式管理工具（例如 phpMyAdmin、pgAdmin）。

當應用程式執行於不受信任的系統（例如胖用戶端，thick-client）時，應一律透過能夠實施適當存取控制與限制的 API 連線到後端。**絕對不要**讓胖用戶端直接連線到後端資料庫。

### 實作傳輸層保護

多數資料庫的預設設定都以未加密的網路連線開始，雖然有些會加密初始驗證（例如 Microsoft SQL Server）。即使初始驗證已加密，其餘流量仍未加密，各種敏感資訊都會以明文在網路上傳送。應採取下列步驟來避免未加密的流量：

- 將資料庫設定為只允許加密連線。
- 在伺服器上安裝受信任的數位憑證。
- 用戶端應用程式應使用 TLSv1.2 以上版本，搭配現代加密套件（例如 AES-GCM 或 ChaCha20）連線。建議使用 [TLS 1.3 搭配 `X25519MLKEM768`](Transport_Layer_Security_Cheat_Sheet.md#set-the-appropriate-diffie-hellman-groups)。
- 用戶端應用程式應驗證數位憑證是否正確。

[Transport Layer Security Cheat Sheet](Transport_Layer_Security_Cheat_Sheet.md) 包含更多安全設定 TLS 的指引。

## 設定安全的驗證

資料庫應一律要求驗證，包括來自本機伺服器的連線。資料庫帳號應：

- 以強度足夠且唯一的密碼保護。
- 僅供單一應用程式或服務使用。
- 依[下方權限章節](#creating-secure-permissions)所述，設定為所需的最小權限。

與任何擁有自身使用者帳號的系統一樣，應遵循一般的帳號管理流程，包括：

- 定期審查帳號，確認仍然需要。
- 定期審查權限。
- 應用程式停用時移除其使用者帳號。
- 人員離職，或有理由相信密碼可能已外洩時，更換密碼。

對於 Microsoft SQL Server，可考慮使用 [Windows 或整合式驗證（Integrated-Authentication）](https://learn.microsoft.com/en-us/dotnet/framework/data/adonet/sql/authentication-in-sql-server)，它使用既有的 Windows 帳號而非 SQL Server 帳號。這也免除了在應用程式中儲存憑證的需求，因為它會以所執行之 Windows 使用者的憑證連線。[Windows Native Authentication Plugins](https://dev.mysql.com/doc/connector-net/en/connector-net-programming-authentication-windows-native.html) 為 MySQL 提供類似的功能。

### 安全儲存資料庫憑證

資料庫憑證絕不應儲存在應用程式原始碼中，尤其是未加密的情況。它們應改為儲存在符合下列條件的設定檔中：

- 位於網站根目錄（web root）之外。
- 具有適當的權限，只有所需的使用者可以讀取。
- 不會被提交到原始碼儲存庫。

在可能的情況下，這些憑證也應使用內建功能加以加密或以其他方式保護，例如 [ASP.NET](https://learn.microsoft.com/en-us/dotnet/framework/data/adonet/connection-strings-and-configuration-files#encrypting-configuration-file-sections-using-protected-configuration) 提供的 `web.config` 加密。

## 建立安全的權限

開發人員在為資料庫使用者帳號指派權限時，應採用最小權限原則（即帳號只應具備應用程式運作所需的最小權限）。依資料庫所提供的功能，這項原則可套用在多個越來越細緻的層級。在所有環境中都可以做到下列幾點：

- 不要使用內建的 `root`、`sa` 或 `SYS` 帳號。
- 不要授予帳號對資料庫執行個體（instance）的管理權限。
- 確保帳號只能從允許的主機連線。通常是 `localhost` 或應用程式伺服器的位址。
- 帳號應只存取其所需的特定資料庫。開發、UAT 與正式環境都應使用各自獨立的資料庫與帳號。
- 只授予資料庫上所需的權限。多數應用程式只需要 `SELECT`、`UPDATE` 與 `DELETE` 權限。帳號不應是資料庫的擁有者，因為這可能導致權限提升漏洞。
- 避免使用資料庫連結（database link）或連結伺服器（linked server）。必須使用時，請使用僅被授予最少必要資料庫、資料表與系統權限的帳號。

多數對安全要求高的應用程式，會在更細緻的層級套用權限，包括：

- 資料表層級權限。
- 欄位層級權限。
- 資料列層級權限
- 封鎖對底層資料表的存取，並要求所有存取都透過受限的[檢視表（view）](<https://en.wikipedia.org/wiki/View_(SQL)>)。

## 資料庫設定與強化

資料庫伺服器的底層作業系統，應以 [CIS Benchmarks](https://www.cisecurity.org/cis-benchmarks/) 或 [Microsoft Security Baselines](https://learn.microsoft.com/en-us/windows/security/threat-protection/windows-security-baselines) 等安全基準為基礎進行強化。

資料庫應用程式本身也應妥善設定與強化。下列原則適用於任何資料庫應用程式與平台：

- 安裝所有必要的安全更新與修補程式。
- 將資料庫服務設定為以低權限的使用者帳號執行。
- 移除任何預設帳號與資料庫。
- 將[交易記錄檔（transaction log）](https://en.wikipedia.org/wiki/Transaction_log)儲存在與主要資料庫檔案不同的磁碟上。
- 設定資料庫的定期備份。確保備份以適當的權限保護，最好加密。

除了上述較通用的建議之外，以下各節針對特定資料庫軟體提供一些進一步的建議。

### 強化 Microsoft SQL Server

- 停用 `xp_cmdshell`、`xp_dirtree` 及其他不需要的預存程序（stored procedure）。
- 停用 Common Language Runtime（CLR）執行。
- 停用 SQL Browser 服務。
- 除非必要，否則停用[混合模式驗證（Mixed Mode Authentication）](https://learn.microsoft.com/en-us/sql/relational-databases/security/choose-an-authentication-mode?view=sql-server-ver15)。
- 確保已移除範例的 [Northwind 與 AdventureWorks 資料庫](https://learn.microsoft.com/en-us/dotnet/framework/data/adonet/sql/linq/downloading-sample-databases)。
- 請參閱 Microsoft 關於[保護 SQL Server](https://learn.microsoft.com/en-us/sql/relational-databases/security/securing-sql-server) 的文章。

### 強化 MySQL 或 MariaDB 伺服器

- 執行 `mysql_secure_installation` 指令稿，以移除預設資料庫與帳號。
- 對所有使用者停用 [FILE](https://dev.mysql.com/doc/refman/8.0/en/privileges-provided.html#priv_file) 權限，以防止他們讀取或寫入檔案。
- 請參閱 [Oracle MySQL](https://dev.mysql.com/doc/refman/8.0/en/security-guidelines.html) 與 [MariaDB](https://mariadb.com/kb/en/library/securing-mariadb/) 的強化指南。

### 強化 PostgreSQL 伺服器

- 請參閱 [PostgreSQL Server Setup and Operation 文件](https://www.postgresql.org/docs/current/runtime.html)與較舊的 [Security 文件](https://www.postgresql.org/docs/7.0/security.htm)。

### MongoDB

- 關於保護 NoSQL 資料庫的一般指引，請參閱 [NoSQL Security Cheat Sheet](NoSQL_Security_Cheat_Sheet.md)。
- 請參閱 [MongoDB 安全檢查清單](https://docs.mongodb.com/manual/administration/security-checklist/)。

### Redis

- 請參閱 [Redis 安全指南](https://redis.io/topics/security)。

## 參考資料

- [Microsoft: Securing SQL Server](https://learn.microsoft.com/en-us/sql/relational-databases/security/securing-sql-server)
- [PostgreSQL: Secure TCP/IP Connections with SSL](https://www.postgresql.org/docs/current/ssl-tcp.html)
