---
title_zh: 反序列化安全
category: injection
level: 進階
summary: 別把來路不明的資料還原成程式物件，否則攻擊者可能藉此在你的伺服器上執行程式。
---

## 一句話重點

不要用語言內建的反序列化功能處理不可信的資料，改用 JSON 這類純資料格式。

## 白話解釋

「序列化（serialization）」就像把一件組裝好的家具拆成扁平包裝，方便運送或存放；「反序列化（deserialization）」則是收到包裹後依照說明書重新組裝。問題在於，許多程式語言內建的包裝格式功能很強，說明書裡不只能寫「怎麼組裝」，還能寫「組裝時順便做某些事」。

攻擊者若能控制你收到的資料，就可以偷偷塞入一份惡意說明書。伺服器在還原物件的過程中，會自動呼叫某些特殊方法，攻擊者便能串接程式庫裡原本無害的類別（稱為「gadget 鏈」），最後造成阻斷服務（DoS）、繞過存取控制，甚至遠端程式碼執行（RCE），也就是整台伺服器被接管。

重點是：檢查常常來不及。原文用 .NET 舉例，若先反序列化、再檢查物件是不是危險類型，程式碼在還原的瞬間可能就已經被執行了。

## 核心觀念

- **改用純資料格式**：優先使用 JSON 或 XML，避免語言原生格式（PHP 的 `unserialize()`、Python 的 `pickle`、Java 的 `Serializable`、.NET 的 `BinaryFormatter`）。
- **只反序列化有簽章的資料**：若事先知道會處理哪些訊息，就在序列化時簽章，收到後驗證通過才還原。
- **類別白名單**：Java 要設定序列化過濾器（JEP 290／JEP 415），列出允許的類別，並搭配深度、參照數、位元組等資源上限；只靠「黑名單」擋已知 gadget 並不夠。
- **不要讓資料決定型別**：.NET 的 `TypeNameHandling` 應設為 `None`；JSON.Net 不使用使用者可控的型別資訊；`JavaScriptSerializer` 不搭配 `JavaScriptTypeResolver`。
- **Python 用安全載入器**：不可 `pickle.loads()` 不可信資料；YAML 用 `yaml.safe_load()`。
- **敏感欄位標記不序列化**：Java 的 `transient` 可避免敏感欄位被送出或被使用者覆寫。
- **BinaryFormatter 不要用**：微軟明說它無法被保護。
- **檢查程式庫設定**：例如 fastjson 要開 safemode、SnakeYAML 要用 SafeConstructor、Kryo 不要關閉類別註冊。

## 實際例子

情境：某網站把登入狀態以 Base64 編碼的 Python pickle 放在 Cookie 裡，伺服器收到後直接還原。攻擊者自己做一個惡意 pickle 放進 Cookie，伺服器一還原就執行了攻擊者的指令。

```python
# ❌ 不安全：還原不可信資料
import pickle
session = pickle.loads(cookie_bytes)

# ✅ 安全：用純資料格式，並在使用前驗證內容
import json
session = json.loads(cookie_text)
```

YAML 也有類似問題：

```python
# ❌ 不安全
yaml.load(data, Loader=yaml.UnsafeLoader)

# ✅ 安全
yaml.safe_load(data)
```

原文也提供「黑箱」辨識線索：Java 序列化資料的十六進位開頭是 `AC ED 00 05`，Base64 開頭是 `rO0`；Python pickle 的 Base64 常以 `gASV` 開頭；.NET 則可找 `AAEAAAD/////`。

## 自我檢查清單

- [ ] 專案裡有沒有 `pickle.load(s)`、`unserialize()`、`ObjectInputStream.readObject`、`BinaryFormatter` 等呼叫？
- [ ] 這些呼叫處理的資料是否可能來自使用者、Cookie、API 或訊息佇列？
- [ ] 能否改成 JSON 等純資料格式？
- [ ] 必須用原生格式時，是否已驗證簽章後才反序列化？
- [ ] Java 是否設定了序列化過濾器（白名單加資源上限）？
- [ ] .NET 的 `TypeNameHandling` 是否為 `None`？
- [ ] YAML 是否一律使用 safe 載入器？
- [ ] 使用的 JSON／YAML／Kryo／XStream 等程式庫版本與設定是否符合原文建議？

## 常見誤解

- **誤解**：反序列化之後再檢查物件型別就安全了。
  **事實**：還原過程本身就可能執行程式碼，事後檢查太遲。
- **誤解**：只要擋掉已知的危險類別（黑名單）就夠了。
  **事實**：只要類別路徑上有任何會產生副作用的可序列化類別，就可能形成新的 gadget 鏈；原文建議以白名單為主。
- **誤解**：Java 的序列化過濾器開了，就能安全處理任意不可信資料。
  **事實**：原文指出過濾器並不能讓任意不可信的反序列化變安全，被允許的類別仍可能有危險的回呼方法。

## 延伸閱讀

- [輸入驗證](Input_Validation_Cheat_Sheet.md)
- [XML 外部實體（XXE）防護](XML_External_Entity_Prevention_Cheat_Sheet.md)
- [.NET 安全](DotNet_Security_Cheat_Sheet.md)
- [Django REST Framework 安全](Django_REST_Framework_Cheat_Sheet.md)
