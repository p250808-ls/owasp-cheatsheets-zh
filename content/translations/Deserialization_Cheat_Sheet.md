# Deserialization Cheat Sheet

## 簡介

本文著重於提供清楚、可執行的指引，說明如何在你的應用程式中安全地反序列化不受信任的資料。

## 什麼是反序列化

**序列化（Serialization）**是把某個物件轉換成日後可以還原的資料格式的過程。人們經常序列化物件，以便儲存，或作為通訊的一部分傳送。

**反序列化（Deserialization）**則是此過程的相反：取得以某種格式組織的資料，並將其重建為物件。現今最常用於序列化資料的格式是 JSON。在此之前則是 XML。

然而，許多程式語言都有原生的物件序列化方式。這些原生格式通常提供比 JSON 或 XML 更多的功能，包括自訂序列化過程。

不幸的是，這些原生反序列化機制的功能，在處理不受信任的資料時，有時可能被挪用於惡意目的。針對反序列化器的攻擊，已被發現可能導致阻斷服務（denial-of-service）、存取控制繞過，或遠端程式碼執行（remote code execution，RCE）攻擊。

## 安全地反序列化物件的指引

以下依語言分類的指引，試圖列舉出反序列化無法信任之資料時的安全方法。

### PHP

#### 明箱審查（Clear-box Review）

檢查 [`unserialize()`](https://www.php.net/manual/en/function.unserialize.php) 函式的使用情形，並審查外部參數是如何被接受的。如果需要將序列化資料傳遞給使用者，請使用安全的標準資料交換格式，例如 JSON（透過 `json_decode()` 與 `json_encode()`）。

### Python

#### 黑箱審查（Opaque-box Review）

如果流量資料結尾含有句點符號 `.`，該資料很可能是以序列化方式傳送的。這僅在資料沒有使用 Base64 或十六進位編碼時才成立。如果資料有被編碼，最好透過檢視參數值開頭的字元，來檢查是否可能正在進行序列化。例如，如果資料是以 Base64 編碼，則很可能以 `gASV` 開頭。

#### 明箱審查（Clear-box Review）

請審查下列 API 是否有不受信任的輸入：

1. 使用 [`pickle.load()` 或 `pickle.loads()`](https://docs.python.org/3/library/pickle.html#pickle.loads)。Unpickle 可能執行任意程式碼；絕不要對不受信任的資料進行 unpickle。`pickle.loads()` 需要類似位元組（bytes-like）的輸入，而不是 Python 3 的字串。

2. 使用 [PyYAML 的不安全載入器](https://github.com/yaml/pyyaml/blob/6.0.3/lib/yaml/__init__.py#L74-L156)，例如 `yaml.unsafe_load()`，或搭配 `Loader=yaml.Loader` 或 `Loader=yaml.UnsafeLoader` 的 `yaml.load()`。對於不受信任的 YAML，請使用 [`yaml.safe_load()`](https://pyyaml.org/wiki/PyYAMLDocumentation#the-yaml-package)，且不要註冊允許建立任意物件的自訂建構器（constructor）。目前的 PyYAML 要求 `yaml.load()` 必須明確指定 `Loader` 引數。

3. 對不受信任的輸入使用 [`jsonpickle.decode()`](https://jsonpickle.readthedocs.io/en/latest/api.html#jsonpickle.decode)。

#### 當 pickle 暫時無法移除時

改用僅含資料的格式（例如 JSON）仍是首選的修正方式。絕不要對不受信任的資料進行 unpickle。如果舊有應用程式必須繼續對來自受信任來源的資料使用 pickle，下列措施可作為縱深防禦以降低風險：

- **限制全域解析：** 只透過覆寫 `find_class()` 的 `Unpickler` 子類別來載入 pickle，僅允許一份簡短、明確的預期型別清單，其餘一律引發 `pickle.UnpicklingError`。請參閱 Python 的 [Restricting Globals](https://docs.python.org/3/library/pickle.html#restricting-globals) 指引。請仔細檢視該允許清單；這項限制可降低風險，但無法使不受信任的 pickle 資料變得安全。
- **稽核類別與函式的解析：** 在 Python 3.8 及更新版本中，以 [`sys.addaudithook()`](https://docs.python.org/3/library/sys.html#sys.addaudithook) 註冊一個 hook，記錄 `pickle.find_class` 稽核事件，其中包含正被解析的模組與名稱。這些事件有助於在引入受限的 `find_class()` 覆寫之前，盤點應用程式查詢的類別與函式。然而，直接回傳允許物件的覆寫會繞過預設實作，且不會發出此稽核事件。如果在引入這種覆寫後仍需要監控，請在覆寫內部明確記錄解析與拒絕的決定。稽核 hook 主要是為了監控而設計，不是安全邊界或沙箱；不要依賴它們來讓不受信任的 pickle 資料變得安全。

請把這些措施視為搭配「反序列化前先驗證資料」（請參閱[只反序列化已簽章的資料](#only-deserialize-signed-data)）的縱深防禦，而不是接受來自不受信任來源之 pickle 的理由。

### Java

有關 Java 反序列化與防禦性允許清單的歷史研究，請參閱 [Java Deserialization Attacks — German OWASP Day 2016](../assets/Deserialization_Cheat_Sheet_GOD16Deserialization.pdf)。

使用 [Java 的 Serializable 格式](https://docs.oracle.com/javase/7/docs/api/java/io/Serializable.html)時，下列技術可降低風險。

實作建議：

- 在讀取物件之前，使用應用程式專屬的類別允許清單與資源限制來設定[序列化過濾器（serialization filter）](https://docs.oracle.com/en/java/javase/17/core/serialization-filtering1.html)。
- 如果要維護 `resolveClass()` 覆寫，請留意其[下列限制](#harden-your-own-javaioobjectinputstream)；僅靠類別檢查無法限制資源消耗。
- 在 Java 17 及更新版本中，當多個元件或第三方函式庫會建立反序列化串流時，請使用 [JEP 415 情境專屬的過濾器工廠](https://openjdk.org/jeps/415)。

#### 明箱審查（Clear-box Review）

請留意下列可能造成序列化弱點的 Java API 使用方式。

1. 搭配外部使用者定義參數的 `XMLdecoder`

2. 使用 `fromXML` 方法的 `XStream`（xstream 版本 <= v1.4.6 存在序列化問題）

3. 使用 `readObject` 的 `ObjectInputStream`

4. 使用 `readObject`、`readObjectNoData`、`readResolve` 或 `readExternal`

5. `ObjectInputStream.readUnshared`

6. `Serializable`

#### 黑箱審查（Opaque-box Review）

如果擷取到的流量資料包含下列模式，可能表示該資料是以 Java 序列化串流傳送的：

- 十六進位的 `AC ED 00 05`
- Base64 的 `rO0`
- HTTP 回應的 `Content-type` 標頭設為 `application/x-java-serialized-object`

#### 防止資料外洩與受信任欄位被覆寫

如果物件中有些資料成員，不應在反序列化期間被終端使用者控制，或在序列化期間暴露給使用者，則應將其宣告為 [`transient` 關鍵字](https://docs.oracle.com/javase/7/docs/platform/serialization/spec/serial-arch.html#7231)（請見 *Protecting Sensitive Information* 一節）。

對於定義為 Serializable 的類別，敏感資訊變數應宣告為 `private transient`。

例如，在 `myAccount` 類別中，變數 'profit' 與 'margin' 被宣告為 transient，以防止它們被序列化。

```java
public class myAccount implements Serializable
{
    private transient double profit; // declared transient

    private transient double margin; // declared transient
    ....
```

#### 防止領域物件被反序列化

你的某些應用程式物件可能因其繼承階層而被迫實作 `Serializable`。為保證你的應用程式物件無法被反序列化，應宣告一個（帶有 `final` 修飾詞的）`readObject()` 方法，並讓它一律擲出例外：

```java
private final void readObject(ObjectInputStream in) throws java.io.IOException {
    throw new java.io.IOException("Cannot be deserialized");
}
```

#### 強化你自己的 java.io.ObjectInputStream

`java.io.ObjectInputStream` 類別用於反序列化物件。在下列情況下，自訂的類別解析允許清單可能很有用：

- 你可以修改執行反序列化的程式碼；
- 你知道預期要反序列化哪些類別。

一般的概念是覆寫 `ObjectInputStream.resolveClass()`，以限制反序列化期間一般的類別解析。

這並不會檢查每個物件：[序列化規格](https://docs.oracle.com/en/java/javase/17/docs/specs/serialization/input.html#the-objectinputstream-class)會另外處理字串，並透過 `resolveProxyClass()` 解析動態代理類別描述子。

下列範例只允許 `Bicycle` 通過 `resolveClass()`。這只是示範性的類別檢查，並非完整的反序列化防禦：

```java
public class LookAheadObjectInputStream extends ObjectInputStream {

    public LookAheadObjectInputStream(InputStream inputStream) throws IOException {
        super(inputStream);
    }

    /**
    * Restrict ordinary class resolution to our expected Bicycle class
    */
    @Override
    protected Class<?> resolveClass(ObjectStreamClass desc) throws IOException, ClassNotFoundException {
        if (!desc.getName().equals(Bicycle.class.getName())) {
            throw new InvalidClassException("Unauthorized deserialization attempt", desc.getName());
        }
        return super.resolveClass(desc);
    }
}
```

請使用[序列化過濾](https://docs.oracle.com/en/java/javase/17/core/serialization-filtering1.html)，將類別允許清單與物件圖深度、參照數量、陣列長度及串流位元組數的限制結合。此外，也要另外限制序列化輸入的大小：過濾器不會針對具體編碼的字串或基本型別被呼叫。過濾並不會讓任意不受信任的反序列化變得安全。

如果你維護的是舊有的 `ObjectInputStream` 子類別程式碼，[Apache Commons IO `ValidatingObjectInputStream`](https://commons.apache.org/proper/commons-io/javadocs/api-2.5/org/apache/commons/io/serialization/ValidatingObjectInputStream.html) 提供了以 `resolveClass()` 為基礎的允許清單包裝器，不過仍建議優先採用內建的 [JDK 序列化過濾](https://docs.oracle.com/en/java/javase/21/core/serialization-filtering1.html)。

#### 使用 JDK 序列化過濾（JEP 290 與 JEP 415）

與其為每個串流建立子類別，或依賴被動式的 gadget 類別拒絕清單，不如設定內建的 JDK 序列化過濾。被動式拒絕清單不足以作為主要防禦，因為應用程式、相依套件或 JDK classpath 上任何反序列化時會觸發副作用的可序列化類別，都可能形成新的 gadget 鏈。

- **使用 JEP 290（`ObjectInputFilter`）設定允許清單與資源限制：** [JEP 290](https://openjdk.org/jeps/290) 引入了 [`ObjectInputFilter`](https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/io/ObjectInputFilter.html)，同時支援針對每個串流的過濾（`ObjectInputStream.setObjectInputFilter`）與整個 JVM 範圍的靜態過濾（`-Djdk.serialFilter`、`conf/security/java.security`，或 `ObjectInputFilter.Config.setSerialFilter`）。請優先使用應用程式專屬的[允許清單](https://docs.oracle.com/en/java/javase/21/core/allow-lists-and-reject-lists.html)，並搭配資源限制（`maxdepth`、`maxrefs`、`maxbytes` 與 `maxarray`），這些限制會在類別模式之前被評估。請明確拒絕未比對到的類別，因為模式過濾器會讓它們維持 `UNDECIDED`（預設為允許）：在 Java 9–16 中，以 `!*` 結束模式過濾器，或撰寫自訂過濾器，對未比對到的類別明確回傳 `Status.REJECTED`；在 Java 17+ 中，可以用 `ObjectInputFilter.rejectUndecidedClass()` 包裝過濾器，將 `UNDECIDED` 的類別結果對應為 `REJECTED`。
- **使用 JEP 415 過濾器工廠（Java 17+）制定情境專屬的政策：** 單一靜態的全域允許清單，無法順暢地擴展到多函式庫的應用程式（往往變得過於寬鬆，或破壞合法的呼叫者），而針對每個串流的呼叫也無法涵蓋在第三方函式庫內部開啟的 `ObjectInputStream` 實例。[JEP 415](https://openjdk.org/jeps/415) 新增了 JVM 範圍的過濾器工廠（`-Djdk.serialFilterFactory` 或 `ObjectInputFilter.Config.setSerialFilterFactory`），每當任何串流被建構或更新時就會被呼叫。過濾器工廠提供的是選擇與組合機制，而不是安全的預設政策。請注意，`ObjectInputFilter.merge()`（Java 17+）並非允許清單的交集：任一過濾器回傳 `REJECTED` 則結果為 `REJECTED`，否則任一過濾器回傳 `ALLOWED` 則結果為 `ALLOWED`，其他情況結果為 `UNDECIDED`。因此，情境專屬過濾器的 `ALLOWED` 結果會覆蓋另一個過濾器的 `UNDECIDED` 結果。僅呼叫 `merge()` 並不保證安全的組合——請審慎設計過濾器工廠，使強制性的限制不會被較寬鬆的情境專屬或串流專屬過濾器繞過。
- **檢查 Java 版本相容性：** 標準的 `java.io.ObjectInputFilter` API 適用於 **Java 9+**，而 JEP 415 過濾器工廠，以及 `ObjectInputFilter.merge()` 與 `ObjectInputFilter.rejectUndecidedClass()` 等輔助方法，則需要 **Java 17+**。Java 8（`8u121+`）收到了一個支援 `jdk.serialFilter` 與內部 `sun.misc.ObjectInputFilter` API 的向後移植，記載於 [Java SE 8 Serialization Filtering 指南](https://docs.oracle.com/javase/8/docs/technotes/guides/serialization/filters/serialization-filtering.html)；請不要暗示或假設標準的 Java 9+ API 或 Java 17 的 JEP 415 功能可在 Java 8 上使用。
- **考量過濾器的限制：**
    - 應用程式專屬的序列化過濾**預設並未啟用**（JDK 只對 RMI Registry、RMI Distributed Garbage Collector 與 JMX 啟用內建的起始過濾器）。
    - 過濾**無法**讓反序列化任意不受信任的 Java 資料變得安全；被允許的類別仍可能含有不安全的反序列化回呼，例如 `readObject()` 或 `readResolve()`。
    - 基本型別與具體編碼的 `String` 值不會觸發類別過濾（不過陣列會觸發針對陣列型別與長度的檢查），而且已檢查過的類別的後續實例，不一定會再依類別重新檢查。
    - [以模式為基礎的過濾器](https://docs.oracle.com/en/java/javase/21/core/creating-pattern-based-filters.html)是無狀態的，無法依元素型別改變 `maxarray`，會將空白字元視為有意義，而且除非串流中明確參照了被反序列化類別所實作的介面，否則不會比對這些介面。
    - 全域過濾器與過濾器工廠在每個 JVM 生命週期中只設定一次；在 `ObjectInputFilter.Config` 初始化之後呼叫 `System.setProperty` 沒有效果，而無效的設定會在建立串流時造成 `IllegalStateException`。

#### 其他反序列化函式庫與格式

雖然上述建議著重於 [Java 的 Serializable 格式](https://docs.oracle.com/javase/7/docs/api/java/io/Serializable.html)，但還有許多其他函式庫使用其他格式進行反序列化。如果設定不正確，這些函式庫中有許多可能存在類似的安全問題。本節列出其中一些函式庫，以及在反序列化不受信任資料時，避免安全問題的建議設定選項：

**使用預設設定即可安全使用：**

下列函式庫在預設設定下即可安全使用：

- **[fastjson2](https://github.com/alibaba/fastjson2)**（JSON）- 只要沒有開啟 [**autotype**](https://github.com/alibaba/fastjson2/wiki/fastjson2_autotype_cn) 選項，即可安全使用
- **[jackson-databind](https://github.com/FasterXML/jackson-databind)**（JSON）- 只要沒有使用多型（polymorphism），即可安全使用（[請見部落格文章](https://cowtowncoder.medium.com/on-jackson-cves-dont-panic-here-is-what-you-need-to-know-54cd0d6e8062)）
- **[Kryo v5.0.0+](https://github.com/EsotericSoftware/kryo)**（自訂格式）- 只要沒有將類別註冊（class registration）**關閉**，即可安全使用（[請見文件](https://github.com/EsotericSoftware/kryo#optional-registration)與[此 issue](https://github.com/EsotericSoftware/kryo/issues/929)）
- **[YamlBeans v1.16+](https://github.com/EsotericSoftware/yamlbeans)**（YAML）- 只要沒有使用 **UnsafeYamlConfig** 類別，即可安全使用（請見[此 commit](https://github.com/EsotericSoftware/yamlbeans/commit/b1122588e7610ae4e0d516c50d08c94ee87946e6)）
    - *注意：由於這些版本並未發布在 Maven Central，可改用[一個 fork](https://github.com/Contrast-Security-OSS/yamlbeans)。*
- **[XStream v1.4.17+](https://x-stream.github.io/)**（JSON 與 XML）- 只要沒有放寬允許清單與其他安全控制，即可安全使用（[請見文件](https://x-stream.github.io/security.html)）

**需先設定才能安全使用：**

下列函式庫必須先設定某些選項，才能安全使用：

- **[fastjson v1.2.68+](https://github.com/alibaba/fastjson)**（JSON）- 除非開啟 [**safemode**](https://github.com/alibaba/fastjson/wiki/fastjson_safemode_en) 選項（會停用任何類別的反序列化），否則無法安全使用（[請見文件](https://github.com/alibaba/fastjson/wiki/enable_autotype)）。先前的版本並不安全。
- **[json-io](https://github.com/jdereg/json-io)**（JSON）- 無法安全使用，因為 JSON 中 **@type** 屬性的使用允許反序列化任何類別。只有在下列情況下才能安全使用：
    - 在[非型別模式](https://github.com/jdereg/json-io/blob/master/user-guide.md#non-typed-usage)下使用 **JsonReader.USE_MAPS** 設定，這會關閉一般物件的反序列化
    - [搭配自訂的反序列化器](https://github.com/jdereg/json-io/blob/master/user-guide.md#customization-technique-4-custom-serializer)，控制哪些類別可被反序列化
- **[Kryo < v5.0.0](https://github.com/EsotericSoftware/kryo)**（自訂格式）- 除非將類別註冊**開啟**（會停用任何類別的反序列化），否則無法安全使用（[請見文件](https://github.com/EsotericSoftware/kryo#optional-registration)與[此 issue](https://github.com/EsotericSoftware/kryo/issues/929)）
    - *注意：還有其他圍繞 Kryo 的包裝器，例如 [Chill](https://github.com/twitter/chill)，無論底層使用哪個版本的 Kryo，它們也可能預設不要求類別註冊*
- **[SnakeYAML](https://bitbucket.org/snakeyaml/snakeyaml/src)**（YAML）- 除非使用 **org.yaml.snakeyaml.constructor.SafeConstructor** 類別（會停用任何類別的反序列化），否則無法安全使用（[請見文件](https://bitbucket.org/snakeyaml/snakeyaml/wiki/CVE-2022-1471)）

**無法安全使用：**

下列函式庫要不是已不再維護，就是無法安全地處理不受信任的輸入：

- **[Castor](https://github.com/castor-data-binding/castor)**（XML）- 似乎已被棄置，自 2016 年起沒有任何 commit
- **[fastjson < v1.2.68](https://github.com/alibaba/fastjson)**（JSON）- 這些版本允許反序列化任何類別（[請見文件](https://github.com/alibaba/fastjson/wiki/enable_autotype)）
- **[JDK 中的 XMLDecoder](https://docs.oracle.com/javase/8/docs/api/java/beans/XMLDecoder.html)**（XML）- *「對於來自不受信任輸入、此格式的 Java 物件，幾乎不可能安全地反序列化」*（「Red Hat Defensive Coding Guide」，[第 2.6.5 節結尾](https://redhat-crypto.gitlab.io/defensive-coding-guide/#sect-Defensive_Coding-Tasks-Serialization-XML)）
- **[XStream < v1.4.17](https://x-stream.github.io/)**（JSON 與 XML）- 這些版本允許反序列化任何類別（請見[文件](https://x-stream.github.io/security.html#explicit)）
- **[YamlBeans < v1.16](https://github.com/EsotericSoftware/yamlbeans)**（YAML）- 這些版本允許反序列化任何類別（請見[此文件](https://github.com/Contrast-Security-OSS/yamlbeans/blob/main/SECURITY.md)）

### .Net CSharp

#### 明箱審查（Clear-box Review）

在原始碼中搜尋下列詞彙：

1. `TypeNameHandling`
2. `JavaScriptTypeResolver`

尋找任何型別由使用者可控制的變數所設定的序列化器。

#### 黑箱審查（Opaque-box Review）

搜尋以下列內容開頭的 base64 編碼內容：

```text
AAEAAAD/////
```

搜尋含有下列文字的內容：

1. `TypeObject`
2. `$type:`

#### 一般預防措施

Microsoft 已表示 `BinaryFormatter` 型別很危險，且無法被保護。因此不應使用它。完整細節請見 [BinaryFormatter 安全指南](https://docs.microsoft.com/en-us/dotnet/standard/serialization/binaryformatter-security-guide)。

不要讓資料串流自行定義它將被反序列化成的物件型別。你可以透過（例如）盡可能使用 `DataContractSerializer` 或 `XmlSerializer` 來防止這種情況。

使用 `JSON.Net` 時，請確保 `TypeNameHandling` 只設為 `None`。

```csharp
TypeNameHandling = TypeNameHandling.None
```

如果要使用 `JavaScriptSerializer`，就不要搭配 `JavaScriptTypeResolver` 使用。

如果你必須反序列化會自行定義型別的資料串流，請限制允許被反序列化的型別。應意識到這仍有風險，因為許多原生 .Net 型別本身就可能具有危險性。例如：

```csharp
System.IO.FileInfo
```

參照伺服器上實際存在之檔案的 `FileInfo` 物件，在被反序列化時，可以變更這些檔案的屬性，例如改成唯讀，進而造成潛在的阻斷服務攻擊。

即使你已限制了可被反序列化的型別，也要記得有些型別具有有風險的屬性。例如 `System.ComponentModel.DataAnnotations.ValidationException` 有一個型別為 `Object` 的 `Value` 屬性。如果此型別是被允許反序列化的型別，攻擊者就能把 `Value` 屬性設為他們選擇的任何物件型別。

應防止攻擊者操控將被實例化的型別。如果這是可能的，那麼即使是 `DataContractSerializer` 或 `XmlSerializer` 也可能被顛覆，例如：

```csharp
// Action below is dangerous if the attacker can change the data in the database
var typename = GetTransactionTypeFromDatabase();

var serializer = new DataContractJsonSerializer(Type.GetType(typename));

var obj = serializer.ReadObject(ms);
```

在反序列化期間，某些 .Net 型別內部就可能發生程式碼執行。建立如下所示的控制措施是無效的。

```csharp
var suspectObject = myBinaryFormatter.Deserialize(untrustedData);

//Check below is too late! Execution may have already occurred.
if (suspectObject is SomeDangerousObjectType)
{
    //generate warnings and dispose of suspectObject
}
```

對於 `JSON.Net`，可以使用自訂的 `SerializationBinder` 建立更安全的允許清單控制。

請盡量持續掌握已知的 .Net 不安全反序列化 gadget，並特別注意你的反序列化流程可能建立這類型別的地方。**反序列化器只能實例化它所知道的型別**。

請盡量將可能建立潛在 gadget 的任何程式碼，與任何具有網際網路連線的程式碼分開。例如，WPF 應用程式中使用的 `System.Windows.Data.ObjectDataProvider` 是已知允許任意方法呼叫的 gadget。如果在一個會反序列化不受信任資料的 REST 服務專案中參照此組件，將會有風險。

#### 已知的 .NET RCE Gadget

- `System.Configuration.Install.AssemblyInstaller`
- `System.Activities.Presentation.WorkflowDesigner`
- `System.Windows.ResourceDictionary`
- `System.Windows.Data.ObjectDataProvider`
- `System.Windows.Forms.BindingSource`
- `Microsoft.Exchange.Management.SystemManager.WinForms.ExchangeSettingsProvider`
- `System.Data.DataViewManager, System.Xml.XmlDocument/XmlDataDocument`
- `System.Management.Automation.PSObject`

## 與語言無關的安全反序列化方法

### 使用替代的資料格式

避免使用原生的（反）序列化格式，可大幅降低風險。改用 JSON 或 XML 這類純資料格式，可以減少自訂反序列化邏輯被挪用於惡意目的的機會。

許多應用程式依賴[資料傳輸物件模式（data-transfer object pattern）](https://en.wikipedia.org/wiki/Data_transfer_object)，也就是為了資料傳輸的明確目的，另外建立一組獨立的物件領域。當然，在純資料物件被剖析之後，應用程式仍有可能犯下安全上的錯誤。

### 只反序列化已簽章的資料

如果應用程式在反序列化之前就知道哪些訊息需要被處理，就可以在序列化過程中對這些訊息簽章。然後應用程式就可以選擇不反序列化任何沒有通過驗證之簽章的訊息。

## 偵測工具

- [針對滲透測試人員的 Java 反序列化 cheat sheet](https://github.com/GrrrDog/Java-Deserialization-Cheat-Sheet)
- [用於產生可利用不安全 Java 物件反序列化之酬載的概念驗證工具。](https://github.com/frohoff/ysoserial)
- [Java 反序列化工具組](https://github.com/brianwrf/hackUtils)
- [Java 反序列化工具](https://github.com/frohoff/ysoserial)
- [.Net 酬載產生器](https://github.com/pwntester/ysoserial.net)
- [Burp Suite 擴充套件](https://github.com/federicodotta/Java-Deserialization-Scanner/releases)
- [Serianalyzer 是針對反序列化的靜態位元組碼分析器](https://github.com/mbechler/serianalyzer)
- [酬載產生器](https://github.com/mbechler/marshalsec)
- [Android Java 反序列化弱點測試器](https://github.com/modzero/modjoda)
- Burp Suite 擴充套件
    - [JavaSerialKiller](https://github.com/NetSPI/JavaSerialKiller)
    - [Java Deserialization Scanner](https://github.com/federicodotta/Java-Deserialization-Scanner)
    - [Burp-ysoserial](https://github.com/summitt/burp-ysoserial)
    - [SuperSerial](https://github.com/DirectDefense/SuperSerial)
    - [SuperSerial-Active](https://github.com/DirectDefense/SuperSerial-Active)

## 參考資料

- [Oracle Java 21: Serialization Filtering](https://docs.oracle.com/en/java/javase/21/core/serialization-filtering1.html)
- [OpenJDK JEP 415: Context-Specific Deserialization Filters](https://openjdk.org/jeps/415)
- [Microsoft: Deserialization Risks in Use of BinaryFormatter and Related Types](https://learn.microsoft.com/en-us/dotnet/standard/serialization/binaryformatter-security-guide)
- [Python: pickle Security Warning](https://docs.python.org/3/library/pickle.html)
