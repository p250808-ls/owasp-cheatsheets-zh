# 軟體供應鏈安全

## 簡介

沒有任何一套軟體是在真空中開發出來的；無論使用何種技術開發，軟體都嵌在軟體供應鏈（Software Supply Chain，SSC）之中。根據 [NIST](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-204D.pdf)，一個實體的 SSC 可定義為「一系列用來建立、轉換並評估軟體構件（artifact）之品質與政策符合性的步驟」。從開發人員的角度來看，這些步驟橫跨整個軟體開發生命週期（SDLC），並透過各式各樣的元件與工具完成。從開發人員的角度而言特別相關的元件，常見例子（絕非詳盡）包括：

- IDE 與程式碼編輯器
- 內部開發的原始碼
- 第三方軟體函式庫
- 版本控制系統（VCS）
- 建置工具（Maven、Rake、make、Grunt 等）
- CI/CD 軟體（Jenkins、CircleCI、TeamCity 等）
- 組態管理工具（Ansible、Puppet、Chef 等）
- 套件管理軟體與生態系（pip、npm、Composer 等）

這些元件每一個都必須受到保護；單一元件的缺陷，例如有漏洞的第三方相依套件或設定錯誤的 VCS，就可能危及整條 SSC。因此，為了強化軟體供應鏈安全（Software Supply Chain Security，SSCS），開發人員應該對 SSC 是什麼、針對它的常見威脅，以及可用來降低 SSC 風險的實務與技術，具備整體性的了解。

## 威脅態勢概觀

鑑於 SSC 的廣度與複雜度，SSC 的威脅態勢同樣廣泛也不令人意外。威脅包括[相依性混淆（dependency confusion）](https://fossa.com/blog/dependency-confusion-understanding-preventing-attacks/)、上游供應商基礎設施遭入侵、程式碼簽章憑證遭竊，以及 CI/CD 系統遭利用。更廣泛地說，威脅可依其企圖入侵的供應鏈元件分為四類（[Google supply-chain threat categories](https://cloud.google.com/software-supply-chain-security/docs/attack-vectors)、[SLSA 1.0 threats](https://slsa.dev/spec/v1.0/threats)）：

- 原始碼威脅。這類威脅著重於破壞原始碼的完整性，這些原始碼之後會被建置與部署，或可能被其他軟體專案使用。此類別的威脅包括 VCS 遭利用、將惡意或有漏洞的程式碼引入程式碼庫，或從未經授權的分支建置程式碼。
- 建置環境威脅。這些威脅會修改軟體構件，但不更動底層原始碼，也不利用建置流程本身。例子包括建置快取污染、入侵建置工具所使用的特權帳號，或發布從不受信任來源建置出的軟體。
- 相依性相關威脅。因使用直接與傳遞性（transitive）軟體相依套件而產生的威脅。最常見的威脅是使用有漏洞或已遭入侵的相依套件。
- 部署與執行階段威脅。這些威脅利用部署流程或執行環境。常見例子包括入侵特權 CI/CD 帳號、軟體設定錯誤，以及部署遭入侵的二進位檔。

企圖利用 SSC 的威脅行為者，其特徵同樣多元。雖然 SSC 入侵常與高度精密的威脅行為者聯想在一起，但攻擊 SSC 並不必然需要那樣的精密度，特別是當攻擊著重於入侵安全實務不佳之實體的 SSC 時。威脅行為者的動機也差異甚大。SSC 遭利用可能導致任何組織資產的機密性、完整性及（或）可用性受損，進而達成間諜活動或財務利益等各式各樣的攻擊者目標。

最後，必須認知到許多 SSC 威脅有能力在許多實體間傳播。這是由於 SSC 中不可或缺的消費者與供應商關係。例如，如果一個大規模的軟體供應商（無論是專有或開源）遭到入侵，許多下游的使用實體也可能因此受到影響。2020 年的 SolarWinds 與 2021 年的 Codecov 事件，就是這方面絕佳的真實案例。

## 緩解措施與安全最佳實務

緩解 SSC 相關風險看似令人卻步，但其實不必如此。即使是可能著重於入侵上游供應商的精密攻擊，個別組織仍可採取合理步驟來保護自身資產，即使供應商遭到入侵也能降低風險。雖然 SSCS 的某些部分可能仍在開發團隊的直接控制範圍之外，這些團隊仍必須盡自己的一份力量來改善其組織的 SSCS；以下指引旨在作為開發人員做到這點的起點。

### 一般性措施

以下所述的實務是一般性的技術，可用來緩解各種威脅類型的相關風險。

#### 實施強健的存取控制

  遭入侵的帳號，特別是特權帳號，對 SSC 構成重大威脅。帳號接管可讓攻擊者執行各種惡意行為，包括將程式碼注入合法的相依套件、操縱 CI/CD pipeline 的執行，以及以惡意構件取代良性構件。因此，針對建置、開發、版本控制及類似環境的強健存取控制至關重要。最佳實務包括遵守最小權限與職責分離這兩項基本安全原則、強制啟用 MFA、輪替憑證，並確保憑證絕不以明文儲存或傳輸，也不提交到原始碼控制中。

#### 日誌與監控

  考慮 SSCS 時，不應忽視偵測型控制的重要性；這些控制對於偵測攻擊並促成迅速回應至關重要。在 SSCS 的情境中，日誌紀錄是關鍵。SSC 中涉及的所有系統，包括 VCS、建置工具、交付機制、構件儲存庫，以及負責執行應用程式的系統，都應設定為記錄驗證嘗試、設定變更，以及其他有助於辨識異常行為或對事件回應工作可能至關重要的事件。整條 SSC 的日誌在深度與廣度上都必須足以支援偵測與回應。

  然而，只記錄事件是不夠的。這些日誌必須受到監控，並在必要時採取行動。尤其考量到 SSC 的複雜性，建議使用集中式 SIEM、日誌彙整器或類似工具。無論使用何種技術，基本目標不變：日誌資料應該是可據以行動的。

#### 善用安全自動化

對於複雜的 SSC，掃描、監控與測試等安全任務的自動化至關重要。這類自動化雖然不能取代人工審查及由專業人員執行的其他行動，卻能以人力介入難以達到的規模與一致性，偵測（在某些情況下還能回應）漏洞與潛在攻擊。支援自動化的工具類型包括 SAST、DAST、SCA、容器映像檔掃描器等。最能為組織帶來價值的確切工具，會因組織的特性而有顯著差異。然而，無論使用何種類型的工具與廠商，都必須認知到這些工具本身也必須被維護、受到保護並正確設定。未能做到這點，實際上可能增加組織的 SSC 風險，或至少無法為組織帶來有意義的效益。最後，必須清楚理解這些工具只是整體 SSCS 計畫的一個組成部分；它們不能被視為全面的解決方案，也不能依賴它們找出所有漏洞。

### 緩解原始碼威脅

以下所述的實務有助於降低與原始碼及開發相關的 SSC 風險。

#### 同儕審查

人工的程式碼審查是降低 SSC 風險的重要且成本相對較低的技術；這些審查可同時作為偵測型控制與嚇阻措施。審查應由同時具備所用技術經驗與安全程式撰寫流程經驗的同儕執行，並應在程式碼於原始碼控制系統中合併之前進行（[Google source safeguards](https://cloud.google.com/software-supply-chain-security/docs/safeguard-source)）。審查應同時找出無意間造成的安全缺陷，以及可能用於惡意目的的蓄意程式碼。審查結果應予以記錄，以便日後需要時再次檢視。

#### 版本控制系統的安全設定

原始碼控制系統遭入侵或濫用，一向被認為是重大的 SSC 風險（[Google supply-chain threat categories](https://cloud.google.com/software-supply-chain-security/docs/attack-vectors)、[SLSA 1.0 threats](https://slsa.dev/spec/v1.0/threats)）。強健存取控制與日誌及監控這些一般安全最佳實務，是協助保護 VCS 的兩種方法。也應善用 VCS 系統特有的安全功能，例如 Git 中的受保護分支與合併政策。你可以在這份[文件](https://policies.legitify.dev/)中找到各式各樣的建議政策。有一些工具可協助管理 SCM 系統的設定，例如 [Legitify](https://github.com/Legit-Labs/legitify)，這是由 [Legit security](https://www.legitsecurity.com/) 推出的開源工具。Legitify 旨在偵測 GitHub 與 GitLab 的設定錯誤，並協助實施最佳實務。無論對 VCS 加上了哪些安全控制，都必須記住：絕不應將機密提交到這些系統。

#### 安全的開發平台

IDE、開發外掛及類似工具可協助開發流程。然而，如同所有軟體，這些元件可能存在漏洞並成為攻擊途徑。因此，重要的是不僅要採取步驟確保這些工具被安全地使用，也要保護底層系統。開發系統應安裝端點安全軟體，並應對其進行威脅評估（[ESF developer practices](https://www.nsa.gov/Press-Room/Digital-Media-Center/Document-Gallery/igphoto/2003068942/)）。開發流程中只應使用受信任且經過充分審查的軟體；這不僅包括 IDE 等「核心」開發工具，也包括任何外掛或擴充功能。此外，這些工具應納入組織的系統清冊（inventory）。

### 緩解相依性威脅

以下說明與安全使用相依套件相關的最佳實務與技術。

#### 評估供應商

在將第三方服務、產品或軟體元件納入 SSC 之前，應對供應商及其特定產品都進行徹底的安全評估。這適用於開源與專有產品。分析的形式與範圍，會依所考慮元件的關鍵性與性質而有很大的不同。元件的成熟度、安全歷史，以及供應商對過往漏洞的回應，在幾乎所有情況下都是有用的資訊。對於較大的供應商或服務產品，了解某個解決方案是否已通過第三方評估與認證，例如針對 [FedRAMP](https://marketplace.fedramp.gov/products)、[CSA](https://cloudsecurityalliance.org/star/registry) 或各種 ISO 標準（ISO/IEC 27001、ISO/IEC 15408、
ISO/IEC 27034）所做的評估，可以是有用的參考資料，但不可完全依賴。

由於開源專案本身具透明性，它們提供了額外的評估機會。可以考慮的問題包括（[OpenSSF component evaluation](https://best.openssf.org/Concise-Guide-for-Evaluating-Open-Source-Software)）：

- 該專案是否有持續維護？
- 該專案在相關社群中是否夠受歡迎、夠知名？
- 該專案是否夠成熟？
- 所評估的產品或版本是否為「正式發行」版本，例如不是 alpha、beta 或類似的版本？
- 考量專案的複雜度，專案是否有足夠數量的維護者與貢獻者？
- 專案是否讓其相依套件保持更新？
- 專案是否有足夠的測試覆蓋率，且測試是否包含與安全相關的規則？
- 專案是否有完善的文件，且文件中是否包含如何安全使用該元件的指引？
- 專案是否有既定且有文件記載的漏洞通報流程，這些漏洞是否被及時處理？
- 專案的預期用途是否與專案的授權一致？

#### 了解並監控軟體相依套件

雖然第三方軟體相依套件可大幅加速開發流程，但它們也是現代應用程式的主要風險之一。相依套件不僅必須在納入應用程式之前審慎選擇，還必須在整個 SDLC 中審慎地監控與維護。為了做到這點，洞察軟體所使用的各種相依套件是關鍵的第一步。為此可使用 SBOM。這些 SBOM 的產生與使用都應自動化，最好是作為組織 CI/CD 流程的一部分。

一旦組織盤點了相依套件，也必須監控它們是否有已知漏洞。這也應盡可能自動化；[OWASP Dependency Check](https://owasp.org/www-project-dependency-check/) 或 [retire.js](https://retirejs.github.io/retire.js/) 等工具可協助此流程。此外，也可以監控 [NVD](https://nvd.nist.gov/)、[OSV](https://osv.dev/list) 或 [CISA KEV 目錄](https://www.cisa.gov/known-exploited-vulnerabilities-catalog)等來源，以掌握與組織 SSC 中所用相依套件相關的已知漏洞。

#### SAST

雖然使用 SAST 偵測自行開發程式碼中潛在的安全缺陷是廣泛使用的安全技術，它也可用於 SSC 中的 OSS 元件（[ESF developer practices](https://www.nsa.gov/Press-Room/Digital-Media-Center/Document-Gallery/igphoto/2003068942/)）。如同對內部開發的程式碼使用 SAST，必須認知到這些工具可能產生誤報與漏報。因此，SAST 的結果在未經人工驗證前不得接受，也不應被解讀為提供了專案安全性的全面視圖。然而，只要了解其限制，SAST 掃描在分析內部開發與 OSS 程式碼時都可證明是有用的。

#### Lockfile／版本鎖定

為降低遭入侵或有漏洞的版本在不知情下被拉進應用程式的可能性，應將應用程式的相依套件限制在先前已驗證為合法且安全的特定版本。這通常透過 lockfile 達成，例如 npm 使用的 package-lock.json 檔案。

### 建置威脅

以下各節說明與緩解建置相關威脅特別相關的技術。

#### 盤點建置工具

了解 SSC 中使用的元件，對該 SSC 的安全至關重要。這個概念也延伸到建置工具。應自動收集並維護所有建置工具的清冊，包括版本與任何外掛。也必須監控漏洞資料庫、廠商的安全公告及其他來源，以掌握與已識別建置工具相關的任何漏洞。

#### 強化建置工具

遭入侵的建置工具可促成各式各樣的攻擊，因此成為攻擊者眼中誘人的目標。所以，建置流程中使用的所有基礎架構與工具都必須加以強化以降低風險。強化建置環境的技術包括（[ESF developer practices](https://www.nsa.gov/Press-Room/Digital-Media-Center/Document-Gallery/igphoto/2003068942/)）：

- 確保建置工具位於適當隔離的網路中。
- 使用 DLP 及其他工具與技術，偵測並防止資料外洩。
- 停用／移除任何未使用的服務。
- 使用版本控制系統來管理與儲存 pipeline 設定。

#### 強制執行程式碼簽章

從軟體使用者的角度來看，只接受已數位簽章的元件，並在使用軟體之前驗證簽章，是確保元件真實且未被竄改的重要步驟。對於執行程式碼簽章的人而言，務必徹底強化程式碼簽章基礎架構。未能做到這點，可能導致程式碼簽章系統遭入侵，並引發進一步的攻擊，包括針對軟體使用者的攻擊。

請讓受信任的金鑰與允許的演算法保持可更新。在切換簽署者之前，先部署並測試驗證。要求新發行版本採用新政策。對於較舊的構件，請重新簽署已知良好的副本，或在設定的到期日之前，透過獨立驗證過的發行清冊允許其摘要值（digest）。請參閱 [PQC 遷移指引](Post_Quantum_Cryptography_Cheat_Sheet.md)。

遷移涵蓋的是整條驗證鏈，而不僅是簽章金鑰。請盤點驗證所依賴的密碼學相依項目，例如（適用時）憑證簽發、透明度日誌、時間戳記與信任根的散布，並找出其中哪些需要由外部供應商進行遷移。請參閱 [NIST CSWP 39, Section 5.3](https://doi.org/10.6028/NIST.CSWP.39-upd1)、[Sigstore client specification](https://github.com/sigstore/architecture-docs/blob/main/client-spec.md) 與 [TUF key management and migration](https://theupdateframework.github.io/specification/latest/#key-management-and-migration)。在認定遷移完成之前，請確認這些相依項目符合 [PQC 遷移指引](Post_Quantum_Cryptography_Cheat_Sheet.md)。在過渡期間請保持簽章與來源證明（provenance）驗證為啟用狀態，這與 [SLSA artifact verification guidance](https://slsa.dev/spec/v1.2/verifying-artifacts) 一致。

#### 使用私有構件儲存庫

使用私有構件儲存庫，可增加組織對 SSC 中所用各種構件的控制。構件在被允許進入私有儲存庫之前應先經過審查，且組織必須確保這些儲存庫的使用無法被繞過。雖然使用私有儲存庫可能增加額外的維護工作或降低敏捷性，但它們也可以是 SSCS 的重要組成部分，特別是對於敏感或關鍵的應用程式。

#### 對建置腳本與設定使用原始碼控制

VCS 的好處可延伸到原始碼之外的項目；對於與 CI/CD pipeline 相關的設定與腳本尤其如此。對這些檔案強制使用版本控制，可讓你把審查、合併規則及類似控制納入設定更新流程。使用 VCS 也增加了對所引入任何變更（無論惡意或良性）的可見度（[ESF developer practices](https://www.nsa.gov/Press-Room/Digital-Media-Center/Document-Gallery/igphoto/2003068942/)）。

#### 驗證來源證明／確保產生足夠的中繼資料

確保 SSC 元件來自受信任的來源且未被竄改，是 SSCS 的重要部分。產生與使用來源證明（provenance）是其中重要的一環，[SLSA 1.0](https://slsa.dev/spec/v1.0/provenance) 將其定義為「描述某物在何處、何時以及如何被產出的可驗證資訊」。來源證明應由建置平台（而非本機開發系統）產生，攻擊者必須很難偽造，並包含能將結果準確連結回建置者所需的所有細節（[SLSA 1.0 provenance requirements](https://slsa.dev/spec/v1.0/requirements#provenance-generation)）。符合 SLSA 1.0 的來源證明可使用 [FRSCA](https://github.com/buildsec/frsca) 或 [GitHub Actions](https://github.com/slsa-framework/slsa-github-generator) 等建置者產生，並[使用 SLSA Verifier](https://github.com/slsa-framework/slsa-verifier?tab=readme-ov-file) 驗證。

#### 短暫、隔離的建置

重複使用與共用建置環境，可能讓攻擊者得以進行快取污染，或更容易地注入惡意程式碼。建置應在隔離、暫時（「ephemeral」）的環境中進行。這可透過使用 VM 或容器進行建置，並確保環境在建置後立即被銷毀等技術達成。

#### 限制參數的使用

雖然將使用者可控制的參數傳入建置流程可增加彈性，也會增加風險。如果使用者可以修改參數來改變建置的執行方式，擁有足夠權限的攻擊者同樣能夠修改這些參數，並可能入侵建置流程（[Google build safeguards](https://cloud.google.com/software-supply-chain-security/docs/safeguard-builds)）。因此應努力將使用者可控制的建置參數降到最少或完全消除。

### 部署與執行階段威脅

以下各節概述數種可在部署與執行階段保護軟體的技術。

#### 掃描最終建置的二進位檔

建置流程結束後，不應只是假設最終結果是安全的。二進位組成分析（binary composition analysis）有助於偵測外洩的機密、偵測未經授權的元件或內容，並驗證完整性（[ESF developer practices](https://www.nsa.gov/Press-Room/Digital-Media-Center/Document-Gallery/igphoto/2003068942/)）。供應商與使用者都應執行這項工作。

#### 監控已部署軟體的漏洞

SSCS 不會隨著軟體部署而結束；已部署的軟體必須被監控與維護，以降低風險。新的漏洞，無論是因更新而引入，或只是新近被發現（或被公開），都是軟體系統中持續存在的關注點（[Google supply-chain threat categories](https://cloud.google.com/software-supply-chain-security/docs/attack-vectors)）。進行這項監控時，必須採取整體性的做法；程式碼相依套件、容器映像檔、網頁伺服器與作業系統元件，只是必須考慮項目的其中一部分。為支援這項監控，準確且最新的系統元件清冊至關重要。此外，不安全的設定變更必須被監控並採取行動。

## 參考資料

- [NIST SP 800-204D: Strategies for the Integration of Software Supply Chain Security in DevSecOps CI/CD Pipelines](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-204D.pdf)
- [Securing the Software Supply Chain: Recommended Practices Guide for Developers](https://www.nsa.gov/Press-Room/Digital-Media-Center/Document-Gallery/igphoto/2003068942/)
- [SLSA 1.0: Requirements](https://slsa.dev/spec/v1.0/requirements#provenance-generation)
