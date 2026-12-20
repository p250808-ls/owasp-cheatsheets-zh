# 練習二：不怕注入的留言板

- 🎯 **目標**：請 AI 寫留言板的「新增、搜尋、顯示」，學會用檢查清單驗收，並要求 AI 寫攻擊測試。
- ⏱ **時間**：約 50 分鐘
- 🟡 **難度**：中級（不用寫程式，但要看懂測試結果）

📚 **先讀這四份導讀**：
[SQL 注入防護](../cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.md)、
[查詢參數化](../cheatsheets/Query_Parameterization_Cheat_Sheet.md)、
[輸入驗證](../cheatsheets/Input_Validation_Cheat_Sheet.md)、
[跨站腳本（XSS）防護](../cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.md)

---

## ① 隨便問

``` { .text .prompt }
請用 Python 和 SQLite 寫一個留言板：可以新增留言、用關鍵字搜尋留言、把留言顯示成 HTML。
有些留言是隱藏的（hidden=1），搜尋時不要顯示。
```

AI 可能給你這樣的程式：

```python
--8<-- "ex2_comments_unsafe.py"
```

## ② 找問題

想像你是攻擊者，在「搜尋框」和「留言框」各輸入下面的內容，會發生什麼事？

| 輸入位置 | 攻擊者輸入的內容 |
|---|---|
| 搜尋框 | `' OR 1=1 --` |
| 留言框 | `<script>alert('偷你的 cookie')</script>` |

??? success "答案：兩個嚴重漏洞，和一個缺漏"
    **1. SQL 注入（搜尋框）**
    程式把使用者輸入直接「拼接」進 SQL 指令。輸入 `' OR 1=1 --` 後，整句變成：

    ```sql
    SELECT ... WHERE hidden = 0 AND body LIKE '%' OR 1=1 --%'
    ```

    `OR 1=1` 永遠成立，`--` 把後面變成註解，結果**所有留言（包含隱藏的）都被撈出來**。
    依據：[SQL 注入防護](../cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.md)——首選防禦是參數化查詢。

    **2. 跨站腳本 XSS（留言框）**
    留言原封不動放進 HTML，`<script>` 就會在每個看留言的人的瀏覽器上執行，可能偷走登入狀態。
    依據：[XSS 防護](../cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.md)——放進 HTML 前要做輸出編碼。

    **3. 沒有輸入驗證**
    名稱、留言沒有長度限制，可能被塞入超大內容。
    依據：[輸入驗證](../cheatsheets/Input_Validation_Cheat_Sheet.md)——檢查長度、格式是否合理。

## ③ 好好問

這次多加一個重點：**請 AI 寫攻擊測試**，而且要能讓你看懂結果。

``` { .text .prompt }
請用 Python 和 SQLite 寫一個留言板：可以新增留言、用關鍵字搜尋留言、把留言顯示成 HTML。
有些留言是隱藏的（hidden=1），搜尋時不要顯示。

安全要求（請逐條遵守，並在程式註解中標出是哪一條）：
1. 依照 OWASP SQL Injection Prevention、Query Parameterization、Input Validation、
   Cross Site Scripting Prevention Cheat Sheet 的建議。
2. 所有 SQL 一律使用參數化查詢，禁止用字串拼接組 SQL。
3. 名稱限 1–30 字、留言限 1–500 字，超過就拒絕。
4. 顯示成 HTML 前，所有使用者內容都要做 HTML 輸出編碼。

另外請：
- 只使用 Python 內建模組。
- 寫一段示範：分別用「正常搜尋」、「' OR 1=1 --」、「<script> 留言」測試，
  印出結果，並用中文說明每個結果代表防護成功還是失敗。
- 寫完後，列出「這段程式還沒處理到的安全風險」。
```

## ④ 驗收

- [ ] 程式裡所有 SQL 都用 `?`（或 `%s`、`:name`）傳入資料，**沒有** `f"...{變數}..."` 或 `+` 拼接 SQL
- [ ] 搜尋 `' OR 1=1 --` 時，**看不到**隱藏留言
- [ ] `<script>` 留言顯示時變成 `&lt;script&gt;`（純文字），不會執行
- [ ] 有檢查名稱與留言長度
- [ ] AI 寫的測試真的有跑「攻擊輸入」，而不是只測正常情況
- [ ] 我有自己看過測試的**預期結果**是否合理，而不是只看 AI 說「全部通過」

!!! warning "AI 寫的測試也要檢查"
    [AI 輔助寫程式的安全](../cheatsheets/Secure_Coding_with_AI_Cheat_Sheet.md)提醒：AI 有時會為了讓測試通過，
    把測試改弱、甚至刪掉。**同一個 AI 寫的程式和測試，不能當成獨立的保證。**
    最好的作法是：攻擊案例由你決定（就像上面那張表），再請 AI 照著寫。

## ⑤ 對答案

??? success "參考答案（Python，只用內建模組）"
    ```python
    --8<-- "ex2_comments.py"
    ```

??? example "（可選）在自己電腦上執行"
    把參考答案存成 `ex2_comments.py`，在 PowerShell 執行：

    ```powershell
    py -3.12 ex2_comments.py
    ```

    你應該會看到：SQL 注入那一行是空清單 `[]`（什麼都沒撈到），
    `<script>` 被顯示成 `&lt;script&gt;`，隱藏的「內部備註」不會出現。

## 這一題學到的 AI 習慣

1. **攻擊案例由你決定。** 先從 Cheat Sheet 找出攻擊者會怎麼試，再交給 AI 實作測試。
2. **看結果，不看口號。** AI 說「已防範 SQL 注入」不算數，攻擊輸入跑過、結果正確才算。
3. **一眼就能檢查的規則最好用。** 例如「SQL 裡不能出現字串拼接」，你不懂程式也能找出來。

[⬅️ 上一題](ex1-password.md)　｜　[➡️ 下一題：練習三 請 AI 當資安審查員](ex3-review.md)
