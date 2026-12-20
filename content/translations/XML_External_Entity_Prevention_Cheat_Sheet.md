# XML 外部實體（XXE）防護 Cheat Sheet

## 簡介

當 XML 處理器解析來自不受信任輸入的外部實體時，就會發生 XML 外部實體（XML External Entity，XXE）注入。這可能暴露本機檔案、造成伺服器端請求偽造（SSRF），或耗盡資源。[CWE-611](https://cwe.mitre.org/data/definitions/611.html) 描述了此弱點；本 cheat sheet 提供針對各剖析器的防範控制措施。

## 一般指引

**盡可能停用文件類型定義（DTD）。**如果剖析器支援，請拒絕 DOCTYPE 宣告。如果你的應用程式需要 DTD，請停用外部實體解析與外部 DTD 載入，並限制實體展開。

- 除非明確需要，否則請保持 XInclude 停用；它可以獨立於 DTD 載入資源。
- 除了 XML 剖析之外，在結構描述（schema）驗證與樣式表處理期間，也要限制外部存取。
- 將不支援的安全設定視為設定失敗。不要在只有部分強化的情況下繼續處理不受信任的 XML。

控制措施與預設值因剖析器而異；請參閱下方各語言的指引，以及（針對 Java）[JAXP Security Guide](https://docs.oracle.com/en/java/javase/25/security/java-api-xml-processing-jaxp-security-guide.html)。防範 XXE 並不能防止所有 XML 阻斷服務攻擊。有關實體展開與其他 XML 資源風險，請參閱 [XML Security Cheat Sheet](XML_Security_Cheat_Sheet.md#xml-entity-expansion)。

## C/C++

### libxml2 設定

列舉型別 [xmlParserOption](https://gnome.pages.gitlab.gnome.org/libxml2/html/parser_8h.html) 不應定義下列選項：

- `XML_PARSE_NOENT`：展開實體並以取代文字替換
- `XML_PARSE_DTDLOAD`：載入外部 DTD

注意：

根據：依據[這篇文章](https://mail.gnome.org/archives/xml/2012-October/msg00045.html)，從 libxml2 2.9 版開始，XXE 已預設停用，其提交的[修補程式](https://gitlab.gnome.org/GNOME/libxml2/commit/4629ee02ac649c27f9c0cf98ba017c6b5526070f)如連結所示。

請搜尋是否使用了下列 API，並確保參數中沒有定義 `XML_PARSE_NOENT` 與 `XML_PARSE_DTDLOAD`：

- `xmlCtxtReadDoc`
- `xmlCtxtReadFd`
- `xmlCtxtReadFile`
- `xmlCtxtReadIO`
- `xmlCtxtReadMemory`
- `xmlCtxtUseOptions`
- `xmlParseInNodeContext`
- `xmlReadDoc`
- `xmlReadFd`
- `xmlReadFile`
- `xmlReadIO`
- `xmlReadMemory`

### libxerces-c 設定

使用 `XercesDOMParser` 時，請這樣做以防止 XXE：

``` cpp
XercesDOMParser *parser = new XercesDOMParser;
parser->setCreateEntityReferenceNodes(true);
parser->setDisableDefaultEntityResolution(true);
```

使用 SAXParser 時，請這樣做以防止 XXE：

``` cpp
SAXParser* parser = new SAXParser;
parser->setDisableDefaultEntityResolution(true);
```

對於 `SAX2XMLReader`，請設定將會剖析文件的讀取器。[Xerces-C++ 功能文件](https://xerces.apache.org/xerces-c/program-sax2-3.html)描述了 `fgXercesDisableDefaultEntityResolution`：它會在 `resolveEntity` 回傳 `NULL` 時，防止退回（fallback）到預設解析。自訂的解析器也必須拒絕未經核准的資源。

``` cpp
SAX2XMLReader* reader = XMLReaderFactory::createXMLReader();
reader->setFeature(XMLUni::fgXercesDisableDefaultEntityResolution, true);
```

## ColdFusion 設定

根據[這篇部落格文章](https://www.hoyahaxa.com/2022/11/on-coldfusion-xxe-and-other-xml-attacks.html)，Adobe ColdFusion 與 Lucee 都內建了停用外部 XML 實體支援的機制。

### Adobe ColdFusion 設定

從 ColdFusion 2018 Update 14 與 ColdFusion 2021 Update 4 開始，所有處理 XML 的原生 ColdFusion 函式都有一個 XML 剖析器引數，可停用對外部 XML 實體的支援。由於沒有可停用外部實體的全域設定，開發人員必須確保每個 XML 函式呼叫都使用正確的安全選項。

根據 [XmlParse() 函式的文件](https://guides.adobe.com/coldfusion/en/docs/cfml-reference/xmlparse.html)，你可以用下列程式碼停用 XXE：

```
<cfset parseroptions = structnew()>
<cfset parseroptions.ALLOWEXTERNALENTITIES = false>
<cfscript>
a = XmlParse("xml.xml", false, parseroptions);
writeDump(a);
</cfscript>
```

你也可以將上述的 "parseroptions" 結構作為引數，用來保護其他處理 XML 的函式，例如：

```
XxmlSearch(xmldoc, xpath,parseroptions);

XmlTransform(xmldoc,xslt,parseroptions);

isXML(xmldoc,parseroptions);
```

### Lucee 設定

從 Lucee 5.3.4.51 及之後的版本開始，你可以在 Application.cfc 中加入下列內容來停用對 XML 外部實體的支援：

```
this.xmlFeatures = {
     externalGeneralEntities: false,
     secure: true,
     disallowDoctypeDecl: true
};
```

從 Lucee 5.4.2.10 與 Lucee 6.0.0.514 開始，預設已停用對外部 XML 實體的支援。

## Java 設定

下列範例使用 Java 9 或更新版本上內建的 Java API for XML Processing（JAXP）實作。`newDefaultInstance()`（StAX 則為 `newDefaultFactory()`）會選擇內建的實作，而不是透過 [JAXP 查找機制](https://docs.oracle.com/en/java/javase/25/docs/api/java.xml/module-summary.html#LookupMechanism)所選的供應者。對於其他供應者，請參閱[實作差異](#other-providers-and-required-dtds)。

這些是示範性的設定片段。應用程式需自行開啟與關閉輸入串流、提供受信任的結構描述與樣式表，並處理例外。**只要任何必要的安全設定失敗就停止處理；不要攔截例外後繼續剖析。**請傳入串流，而不是不受信任的檔名或 URL：外部實體控制並不限制直接傳給剖析或處理 API 的初始資源的存取。

### 依 API 的安全設定

| API | 建議做法 |
| --- | --- |
| [`DocumentBuilderFactory`](#documentbuilderfactory-dom) | 在建立文件樹之前拒絕 DOCTYPE 宣告 |
| [`SAXParserFactory` / `XMLReader`](#saxparserfactory-and-xmlreader) | 拒絕 DOCTYPE 宣告；透過已設定的讀取器進行剖析 |
| [`XMLInputFactory`](#xmlinputfactory-stax) | 停用 DTD 處理與外部實體 |
| [`TransformerFactory`](#transformerfactory-xslt) | 在編譯樣式表之前拒絕外部存取 |
| [`SchemaFactory` / `Validator`](#schemafactory-and-validator) | 在編譯與驗證期間拒絕外部存取 |
| [`XPath`](#xpath) | 針對以強化過的建構器所剖析的文件進行評估 |
| [`Unmarshaller`](#jaxb-unmarshaller) | 提供強化過的 StAX 讀取器 |

#### DocumentBuilderFactory（DOM）設定

對於文件物件模型（Document Object Model，DOM）剖析，請[拒絕 DOCTYPE 宣告](https://xerces.apache.org/xerces2-j/features.html#disallow-doctype-decl)，並保持 XInclude 停用。

``` java
DocumentBuilderFactory dbf = DocumentBuilderFactory.newDefaultInstance();
dbf.setFeature("http://apache.org/xml/features/disallow-doctype-decl", true);
dbf.setFeature(XMLConstants.FEATURE_SECURE_PROCESSING, true);

DocumentBuilder builder = dbf.newDocumentBuilder();
Document doc = builder.parse(untrustedStream);
```

[`setExpandEntityReferences(false)`](https://docs.oracle.com/en/java/javase/25/docs/api/java.xml/javax/xml/parsers/DocumentBuilderFactory.html#setExpandEntityReferences(boolean)) 控制的是實體參照在樹中的表示方式。不要將它當成阻擋外部資源的替代方案。

#### SAXParserFactory 與 XMLReader 設定

對於 XML 簡易 API（Simple API for XML，SAX）剖析，請在建立讀取器之前，先在工廠上拒絕 DOCTYPE 宣告。

``` java
SAXParserFactory spf = SAXParserFactory.newDefaultInstance();
spf.setNamespaceAware(true);
spf.setFeature("http://apache.org/xml/features/disallow-doctype-decl", true);
spf.setFeature(XMLConstants.FEATURE_SECURE_PROCESSING, true);

XMLReader reader = spf.newSAXParser().getXMLReader();
reader.setContentHandler(handler);  // application's SAX content handler
reader.parse(new InputSource(untrustedStream));
```

#### XMLInputFactory（StAX）設定

對於 XML 串流 API（Streaming API for XML，StAX），請同時設定 [DTD 與外部實體屬性](https://docs.oracle.com/en/java/javase/25/docs/api/java.xml/javax/xml/stream/XMLInputFactory.html)。DTD 處理預設為啟用；外部實體的預設值則未指定。

``` java
XMLInputFactory xif = XMLInputFactory.newDefaultFactory();
xif.setProperty(XMLInputFactory.SUPPORT_DTD, false);
xif.setProperty(XMLInputFactory.IS_SUPPORTING_EXTERNAL_ENTITIES, false);
xif.setXMLResolver((publicId, systemId, baseURI, namespace) -> {
    throw new XMLStreamException("External references are not allowed");
});
XMLStreamReader xsr = xif.createXMLStreamReader(untrustedStream);
```

停用 DTD 處理不一定會拒絕 DOCTYPE 宣告。StAX 不支援 `FEATURE_SECURE_PROCESSING`；當需要 DTD 時，請使用供應者的處理限制。

#### TransformerFactory（XSLT）設定

XSL 轉換（XSL Transformations，XSLT）可以透過樣式表的匯入、引入及 `document()` 載入資源，與外部實體無關。對於受信任、由應用程式擁有且不需要外部資源的樣式表，請在編譯之前設定[兩項外部存取限制](https://docs.oracle.com/en/java/javase/25/docs/api/java.xml/javax/xml/transform/TransformerFactory.html#setAttribute(java.lang.String,java.lang.Object))：

``` java
TransformerFactory factory = TransformerFactory.newDefaultInstance();
factory.setFeature(XMLConstants.FEATURE_SECURE_PROCESSING, true);
factory.setAttribute(XMLConstants.ACCESS_EXTERNAL_DTD, "");
factory.setAttribute(XMLConstants.ACCESS_EXTERNAL_STYLESHEET, "");

Transformer transformer =
        factory.newTransformer(new StreamSource(trustedStylesheetStream));
transformer.transform(new StreamSource(untrustedStream), result);
```

此設定會限制內部實體展開，但不是不受信任樣式表的沙箱。請在應用程式程式碼中選擇樣式表；不要信任輸入文件所提供的樣式表參照。對於其他供應者或必要的相依資源，請套用下方的[資源政策](#external-resources-for-transformations-and-validation)。

#### SchemaFactory 與 Validator 設定

結構描述的編譯與驗證都可能載入外部資源。對於受信任、由應用程式擁有且不需要外部資源的結構描述，請[在編譯結構描述之前，於工廠上限制存取](https://docs.oracle.com/en/java/javase/25/docs/api/java.xml/javax/xml/validation/SchemaFactory.html#setProperty(java.lang.String,java.lang.Object))；這些限制在驗證期間同樣適用：

``` java
SchemaFactory sf = SchemaFactory.newDefaultInstance();
sf.setFeature(XMLConstants.FEATURE_SECURE_PROCESSING, true);
sf.setProperty(XMLConstants.ACCESS_EXTERNAL_DTD, "");
sf.setProperty(XMLConstants.ACCESS_EXTERNAL_SCHEMA, "");
Schema schema = sf.newSchema(new StreamSource(trustedSchemaStream));

Validator validator = schema.newValidator();
validator.validate(new StreamSource(untrustedStream));
```

如果你安裝了解析器（resolver），請在工廠**以及每個驗證器**上設定：[驗證器不會繼承工廠的解析器](https://docs.oracle.com/en/java/javase/25/docs/api/java.xml/javax/xml/validation/SchemaFactory.html#setResourceResolver(org.w3c.dom.ls.LSResourceResolver))。`ValidatorHandler` 也是如此。

#### XPath 設定

避免使用 [`XPath.evaluate` 的 `InputSource` 多載](https://docs.oracle.com/en/java/javase/25/docs/api/java.xml/javax/xml/xpath/XPath.html#evaluate(java.lang.String,org.xml.sax.InputSource))，因為它們會在內部剖析文件。請使用[強化過的 DOM 建構器](#documentbuilderfactory-dom)，並針對所得到的文件進行評估：

``` java
Document doc = builder.parse(untrustedStream);
XPath xpath = XPathFactory.newDefaultInstance().newXPath();
NodeList nodes = (NodeList) xpath.evaluate("//user/name", doc, XPathConstants.NODESET);
```

#### JAXB Unmarshaller 設定

對於 Java XML 繫結架構（Java Architecture for XML Binding，JAXB），請將 [StAX 範例](#xmlinputfactory-stax)中的讀取器傳給 [`Unmarshaller.unmarshal`](https://jakarta.ee/specifications/xml-binding/4.0/apidocs/jakarta.xml.bind/jakarta/xml/bind/Unmarshaller.html#unmarshal(javax.xml.stream.XMLStreamReader))。直接傳入原始 XML 會把剖析器的設定委託給 JAXB 供應者。

``` java
Object result = jaxbContext.createUnmarshaller().unmarshal(xsr);
```

### 其他供應者與必要的 DTD

`newInstance()` 可能會選擇第三方供應者，其設定可能不同。請確認供應者文件中記載的控制措施，若必要的設定不被支援就應失敗。布林型功能使用 `setFeature`；外部存取屬性在 DOM 工廠上使用 `setAttribute`，在 SAX 剖析器或讀取器上使用 `setProperty`。

如果需要內部 DTD，請在 DOM 建構器或 SAX 讀取器上安裝一個 `EntityResolver`，對外部參照擲出 `SAXException`。回傳 `null` 會將解析委託給剖析器。請將這些 [Xerces/SAX 功能](https://xerces.apache.org/xerces2-j/features.html#external-general-entities)設為 `false`，而不是拒絕 DOCTYPE：

- `http://xml.org/sax/features/external-general-entities`
- `http://xml.org/sax/features/external-parameter-entities`
- `http://apache.org/xml/features/nonvalidating/load-external-dtd`

請保持 XInclude 停用。最後一項功能只控制非驗證式剖析；DTD 驗證則需要針對任何必要的外部 DTD 制定明確的政策。在支援的情況下，將適用的 `ACCESS_EXTERNAL_*` 屬性設為 `""`。解析器並不會限制內部實體展開：在支援的情況下請啟用 [`FEATURE_SECURE_PROCESSING`](https://docs.oracle.com/en/java/javase/25/docs/api/java.xml/javax/xml/XMLConstants.html#FEATURE_SECURE_PROCESSING)，並設定供應者的處理限制。單靠安全處理（secure processing）並不是外部存取限制的可攜式替代方案。

使用 SAX 解析器時，請直接呼叫 `reader.parse(...)`。[`SAXParser.parse(source, DefaultHandler)` 會用所提供的處理器取代讀取器的解析器](https://github.com/openjdk/jdk/blob/6c48f4ed707bf0b15f9b6098de30db8aae6fa40f/src/java.xml/share/classes/javax/xml/parsers/SAXParser.java#L389-L392)。

### 轉換與驗證的外部資源

對於其他轉換或驗證供應者，請透過具有強化過、感知命名空間的 `XMLReader` 的 [`SAXSource`](https://docs.oracle.com/en/java/javase/25/docs/api/java.xml/javax/xml/transform/sax/SAXSource.html) 來提供 XML、結構描述與樣式表。另外，為轉換安裝一個會拒絕的 `URIResolver`，為結構描述安裝 `LSResourceResolver`。輸入剖析器的設定並不控制樣式表或結構描述的相依資源。

當需要外部相依資源時，請使用[帶有 `RESOLVE=strict` 的目錄（catalog）](https://docs.oracle.com/en/java/javase/25/docs/api/java.xml/javax/xml/catalog/CatalogFeatures.html)，將已核准的識別碼對應到本機資源，或使用允許清單式的解析器。拒絕未核准的識別碼；回傳 `null` 會委託給預設解析。外部存取屬性限制的是通訊協定，而不是個別資源：允許 `https` 並不是資源允許清單。由你的解析器所回傳的資源，仍由你負責。

請在編譯前及處理期間套用此政策。在 `newTransformer` 之前，於轉換器工廠上設定 [`URIResolver`](https://docs.oracle.com/en/java/javase/25/docs/api/java.xml/javax/xml/transform/TransformerFactory.html#setURIResolver(javax.xml.transform.URIResolver))；轉換器預設會使用它。對於驗證，請如上所述在工廠與每個驗證器上安裝解析器。

### 包裝 JAXP 剖析器的剖析器

請為包裝器提供強化過的剖析器，並檢查它們是否會取代其解析器：

| 函式庫 | 設定 |
| --- | --- |
| dom4j | 以 [`SAXReader.setXMLReader`](https://javadoc.io/doc/org.dom4j/dom4j/latest/org/dom4j/io/SAXReader.html#setXMLReader(org.xml.sax.XMLReader)) 提供讀取器，並以 `SAXReader.setEntityResolver` 設定會拒絕的解析器；[dom4j 會取代讀取器的解析器](https://github.com/dom4j/dom4j/blob/8db3742e13860c6767971867458073e8dd0fa1d1/src/main/java/org/dom4j/io/SAXReader.java#L464-L476) |
| JDOM | 透過 [`SAXBuilder(XMLReaderJDOMFactory)`](https://www.jdom.org/docs/apidocs/org/jdom2/input/SAXBuilder.html#SAXBuilder-org.jdom2.input.sax.XMLReaderJDOMFactory-) 提供讀取器 |
| Commons Digester | 提供強化過的讀取器，並在剖析前呼叫 `Digester.setEntityResolver`；[Digester 會取代讀取器的解析器](https://github.com/apache/commons-digester/blob/0e6d183e1edba72b5d78208307c82f71bfdfb7ad/commons-digester3-core/src/main/java/org/apache/commons/digester3/Digester.java#L1869-L1876) |

### Oracle DOM 剖析器

對於 Oracle XML Developer's Kit（`oracle.xml.parser.v2`），請在 DOM 或 SAX 剖析器上呼叫 [`setSecureProcessing()`](https://docs.oracle.com/en/database/oracle/oracle-database/21/adxdk/security-considerations-oracle-xml-developers-kit.html)。它會停用實體解析並限制展開。在其 JAXP 繫結上，請啟用 `FEATURE_SECURE_PROCESSING`。

### java.beans.XMLDecoder 的處理

不要對不受信任的輸入使用 `XMLDecoder`。封鎖外部實體並不能消除它的[反序列化風險](Deserialization_Cheat_Sheet.md#other-deserialization-libraries-and-formats)。

### 安全的 JAXP 工廠來源

[Apache Commons Secure XML](https://commons.apache.org/proper/commons-secure-xml/) 提供預先設定好的工廠。請查閱其[威脅模型](https://github.com/apache/commons-secure-xml/blob/main/src/site/markdown/threat_model.md)，了解所支援的執行環境與限制。它的保護並不涵蓋直接傳給剖析 API 的 URI、在該函式庫之外建立的剖析器，或是你的解析器選擇提供的不受信任資源。請勿放寬其保留的安全設定。

## .NET

**有關 .NET 中 XXE 注入的最新資訊，直接取自 [Dean Fleming 的單元測試網頁應用程式](https://github.com/deanf1/dotnet-security-unit-tests)，該應用程式涵蓋所有目前支援的 .NET XML 剖析器，並有測試案例示範它們何時能防範 XXE 注入、何時不能，但這些測試僅針對從檔案注入，而不包括直接 DTD（DoS 攻擊所使用）。**

對於使用直接 DTD 的 DoS 攻擊（例如 [Billion laughs 攻擊](https://en.wikipedia.org/wiki/Billion_laughs_attack)），Bounce Security 的 Josh Grossman 建立了[另一個測試應用程式](https://github.com/BounceSecurity/BillionLaughsTester)，用於驗證 .NET >=4.5.2 能防範這些攻擊。

此前，這些資訊是基於一些較舊的文章，這些文章可能不是 100% 準確，包括：

- [James Jardine 精彩的 .NET XXE 文章](https://www.jardinesoftware.net/2016/05/26/xxe-and-net/)。
- [Microsoft 關於如何在 .NET 中防範 XXE 與 XML 阻斷服務的指引](https://learn.microsoft.com/en-us/archive/msdn-magazine/2009/november/xml-denial-of-service-attacks-and-defenses)。

### .NET 剖析器安全等級概覽

**下方是所有受支援的 .NET XML 剖析器及其預設安全等級的概覽。有關每個剖析器的更多細節包含在下文。**

#### XDocument (LINQ to XML) 預設安全等級

此剖析器在 .NET Framework 4.5.2 版即可防範外部實體，並在 4.5.2 或更高版本可防範 Billion Laughs，但在 4.5.2 之前的版本是否能防範 Billion Laughs 則不確定。

#### XmlDocument、XmlTextReader、XPathNavigator 預設安全等級

這些剖析器在低於 4.5.2 的版本容易受到外部實體攻擊與 Billion Laughs 攻擊，但在等於或高於 4.5.2 的版本則受到保護。

#### XmlDictionaryReader、XmlNodeReader、XmlReader 預設安全等級

這些剖析器在 4.5.2 版之前與之後都不會受到外部實體攻擊或 Billion Laughs 影響。此外，在 ≥4.5.2 的版本，這些函式庫預設甚至不會處理內嵌 DTD。即使你將預設值改為允許處理 DTD，如果發生 DoS 嘗試，仍會如上所述擲出例外。

### ASP.NET

.NET 4.5.2 以上的 ASP.NET 應用程式，還必須確保在其 `Web.config` 中將 `<httpRuntime targetFramework="..." />` 設為 ≥4.5.2，否則不論實際的 .NET 版本為何，都有風險。省略此標籤也會導致預設不安全的行為。

為了理解上述版本門檻，ASP.NET 應用程式的有效 .NET Framework 版本，是應用程式建置時所用的 .NET 版本，或 httpRuntime 的 `targetFramework`（Web.config）中，**較低的那一個**。

此設定標籤不應與類似的設定標籤混淆：`<compilation targetFramework="..." />` 或組件／專案的 targetFramework，這些**不足以**達成如上所述的預設安全行為。

### LINQ to XML 設定

**`System.Xml.Linq` 函式庫中的 `XElement` 與 `XDocument` 物件預設都能防範來自外部檔案的 XXE 注入與 DoS 攻擊。**`XElement` 只剖析 XML 檔案中的元素，因此完全忽略 DTD。`XDocument` 的 XmlResolver [預設為停用](https://learn.microsoft.com/en-us/dotnet/standard/linq/linq-xml-security)，所以能防範 SSRF。雖然 DTD [預設為啟用](https://github.com/microsoft/referencesource/blob/main/System.Xml.Linq/System/Xml/Linq/XLinq.cs#L1986-L1993)，但從 Framework 版本 ≥4.5.2 起，如前所述它**不會**受到 DoS 影響，不過在更早的 Framework 版本中可能受到影響。如需更多資訊，請參閱 [Microsoft 關於如何在 .NET 中防範 XXE 與 XML 阻斷服務的指引](https://learn.microsoft.com/en-us/archive/msdn-magazine/2009/november/xml-denial-of-service-attacks-and-defenses)

### XmlDictionaryReader 設定

**`System.Xml.XmlDictionaryReader` 預設是安全的，因為當它嘗試剖析 DTD 時，編譯器會擲出例外，表示「CData elements not valid at top level of an XML document」。如果以另一個不安全的 XML 剖析器來建構它，就會變得不安全。**

### XmlDocument 設定

**在 .NET Framework 4.5.2 版之前，`System.Xml.XmlDocument` 預設是不安全的。`XmlDocument` 物件內有一個 `XmlResolver` 物件，在 4.5.2 之前的版本需要將其設為 null。在 4.5.2 及以上的版本，此 `XmlResolver` 預設即為 null。**

下列範例顯示如何使它安全：

``` csharp
 static void LoadXML()
 {
   string xxePayload = "<!DOCTYPE doc [<!ENTITY win SYSTEM 'file:///C:/Users/testdata2.txt'>]>"
                     + "<doc>&win;</doc>";
   string xml = "<?xml version='1.0' ?>" + xxePayload;

   XmlDocument xmlDoc = new XmlDocument();
   // Setting this to NULL disables DTDs - Its NOT null by default.
   xmlDoc.XmlResolver = null;
   xmlDoc.LoadXml(xml);
   Console.WriteLine(xmlDoc.InnerText);
   Console.ReadLine();
 }
```

**對於 .NET Framework 版本 ≥4.5.2，這預設即為安全**。

如果你建立了自己的、非 null 且使用預設或不安全設定的 `XmlResolver`，`XmlDocument` 可能變得不安全。如果你需要啟用 DTD 處理，如何安全地做到這一點的說明，詳述於[所參考的 MSDN 文章](https://learn.microsoft.com/en-us/archive/msdn-magazine/2009/november/xml-denial-of-service-attacks-and-defenses)中。

### XmlNodeReader 設定

`System.Xml.XmlNodeReader` 物件預設是安全的，即使以不安全的剖析器建構，或被包裝在另一個不安全的剖析器中，也會忽略 DTD。

### XmlReader 設定

`System.Xml.XmlReader` 物件預設是安全的。

在 .NET Framework 4.0 及更早版本中，它們預設將 ProhibitDtd 屬性設為 false；在 .NET 4.0 及更新版本中，則預設將 `DtdProcessing` 屬性設為 Prohibit。

此外，在 .NET 4.5.2 及更新版本中，屬於 `XmlReader` 的 `XmlReaderSettings` 預設會將其 `XmlResolver` 設為 null，這提供了額外一層安全性。

因此，`XmlReader` 物件只有在 4.5.2 及以上版本中，同時將 `DtdProcessing` 屬性設為 Parse，且將 `XmlReaderSetting` 的 `XmlResolver` 設為非 null、使用預設或不安全設定的 XmlResolver 時，才會變得不安全。如果你需要啟用 DTD 處理，如何安全地做到這一點的說明，詳述於[所參考的 MSDN 文章](https://learn.microsoft.com/en-us/archive/msdn-magazine/2009/november/xml-denial-of-service-attacks-and-defenses)中。

### XmlTextReader 設定

在 4.5.2 之前的 .NET Framework 版本中，`System.Xml.XmlTextReader` 預設是**不安全**的。以下說明如何在各個 .NET 版本中使其安全：

#### .NET 4.0 之前

在 4.0 之前的 .NET Framework 版本中，像 `XmlTextReader` 這類 `XmlReader` 物件的 DTD 剖析行為，由 `System.Xml.XmlReaderSettings` 與 `System.Xml.XmlTextReader` 類別中的布林 `ProhibitDtd` 屬性控制。

將這些值設為 true 即可完全停用內嵌 DTD。

``` csharp
XmlTextReader reader = new XmlTextReader(stream);
// NEEDED because the default is FALSE!!
reader.ProhibitDtd = true;  
```

#### .NET 4.0 - .NET 4.5.2

**在 .NET Framework 4.0 版中，DTD 剖析行為已經改變。`ProhibitDtd` 屬性已被棄用，改由新的 `DtdProcessing` 屬性取代。**

**然而，他們並未改變預設設定，所以 `XmlTextReader` 預設仍然容易受到 XXE 攻擊。**

**將 `DtdProcessing` 設為 `Prohibit`，會使執行階段在 XML 中出現 `<!DOCTYPE>` 元素時擲出例外。**

自行設定此值時，看起來像這樣：

``` csharp
XmlTextReader reader = new XmlTextReader(stream);
// NEEDED because the default is Parse!!
reader.DtdProcessing = DtdProcessing.Prohibit;  
```

或者，你可以將 `DtdProcessing` 屬性設為 `Ignore`，這樣遇到 `<!DOCTYPE>` 元素時不會擲出例外，而是直接略過且不處理。最後，如果你確實想要允許並處理內嵌 DTD，可以將 `DtdProcessing` 設為 `Parse`。

#### .NET 4.5.2 及之後

在 .NET Framework 4.5.2 及以上的版本中，`XmlTextReader` 內部的 `XmlResolver` 預設為 null，使得 `XmlTextReader` 預設會忽略 DTD。如果你建立了自己的、非 null 且使用預設或不安全設定的 `XmlResolver`，`XmlTextReader` 可能變得不安全。

### XPathNavigator 設定

在 4.5.2 之前的 .NET Framework 版本中，`System.Xml.XPath.XPathNavigator` 預設是**不安全**的。

這是因為它實作了 `IXPathNavigable` 物件，如 `XmlDocument`，而這些物件在 4.5.2 之前的版本預設也是不安全的。

你可以在 `XPathDocument` 的建構函式中，提供像 `XmlReader`（預設即安全）這樣的安全剖析器，使 `XPathNavigator` 變得安全。

以下是一個範例：

``` csharp
XmlReader reader = XmlReader.Create("example.xml");
XPathDocument doc = new XPathDocument(reader);
XPathNavigator nav = doc.CreateNavigator();
string xml = nav.InnerXml.ToString();
```

對於 .NET Framework 版本 ≥4.5.2，XPathNavigator **預設即為安全**。

### XslCompiledTransform 設定

`System.Xml.Xsl.XslCompiledTransform`（一種 XML 轉換器）只要所給予的剖析器是安全的，預設就是安全的。

它預設是安全的，因為 `Transform()` 方法的預設剖析器是 `XmlReader`，而 `XmlReader` 預設是安全的（如上所述）。

[此方法的原始碼在這裡。](https://github.com/microsoft/referencesource/blob/main/System.Xml/System/Xml/Xslt/XslCompiledTransform.cs)

部分 `Transform()` 方法接受 `XmlReader` 或 `IXPathNavigable`（例如 `XmlDocument`）作為輸入，如果你傳入不安全的 XML 剖析器，那麼 `Transform` 也會變得不安全。

## iOS

### libxml2 設定

**iOS 包含上述的 C/C++ libxml2 函式庫，因此如果你直接使用 libxml2，該指引同樣適用。**

**然而，截至 iOS6 所提供的 libxml2 版本早於 libxml2 的 2.9 版（該版本預設即可防範 XXE）。**

### NSXMLDocument 設定

**iOS 也提供 `NSXMLDocument` 型別，它建構在 libxml2 之上。**

**然而，`NSXMLDocument` 提供了一些 libxml2 本身沒有的額外 XXE 防護。**

根據[此頁面](https://developer.apple.com/library/archive/releasenotes/Foundation/RN-Foundation-iOS/Foundation_iOS5.html)的「NSXMLDocument External Entity Restriction API」一節：

- iOS4 及更早版本：預設會載入所有外部實體。
- iOS5 及更新版本：僅載入不需要網路存取的實體。（較安全）

**然而，若要在任何版本的 iOS 中完全停用 `NSXMLDocument` 的 XXE，只需在建立 `NSXMLDocument` 時指定 `NSXMLNodeLoadExternalEntitiesNever` 即可。**

## PHP

在 libxml 2.9.0 或更新版本中，實體替換預設為停用。除非明確封鎖外部資源，否則不要對不受信任的 XML 啟用 `LIBXML_NOENT`、`LIBXML_DTDLOAD` 或 `LIBXML_DTDVALID`；這些選項可能需要[額外的外部實體載入防護](https://www.php.net/manual/en/function.libxml-disable-entity-loader.php)。

若要拒絕外部實體解析，請在處理不受信任的 XML 之前，安裝一個[會回傳 `null` 的解析器回呼](https://www.php.net/manual/en/function.libxml-set-external-entity-loader.php)，並在該操作期間保持其安裝狀態：

``` php
libxml_set_external_entity_loader(function () {
    return null;
});
```

直接將 `null` 傳給 `libxml_set_external_entity_loader()` 並不等同於讓回呼回傳 `null`，也不會阻擋外部實體載入，如 [PHP 安全公告的緩解措施](https://github.com/php/php-src/security/advisories/GHSA-3qrf-m4j2-pcrr)所示。

有一篇很好的 [SensePost 文章](https://sensepost.com/blog/2014/revisting-xxe-and-abusing-protocols/)，描述了一個已在 Facebook 修復、很酷的基於 PHP 的 XXE 弱點，其中說明了如何在 PHP 中濫用這一點。

## Python 設定

請遵循 Python 目前的 [XML 安全指引](https://docs.python.org/3/library/xml.html#xml-security)。內建的剖析器依賴 Expat，它可能隨 Python 一併打包，或由作業系統提供。請檢查已部署之直譯器中的 `pyexpat.EXPAT_VERSION`，並讓 Python 與 Expat 都保持更新。低於 2.7.2 的 Expat 版本，可能受到實體展開、大型權杖（large-token）或動態記憶體方面的阻斷服務弱點影響；僅憑 Python 版本無法確定所連結的 Expat 版本。

Expat 本身預設不會存取檔案或網路。較高階的 API 與自訂處理器仍需要外部資源政策。請另外限制輸入大小與解壓縮後的資料：標準函式庫的 `xmlrpc` 模組容易受到解壓縮炸彈（decompression bomb）攻擊。

對於不受信任的 XML，請使用 [defusedxml 的剖析介面](https://github.com/tiran/defusedxml#defusedxml)，取代對應的標準函式庫剖析函式。保持實體與外部資源的拒絕功能啟用，並在不需要 DTD 時，對提供此選項的 API 設定 `forbid_dtd=True`。這些介面會拒絕被禁止的結構；它們不會淨化 XML，也不能取代應用程式的資源限制。

## Semgrep 規則

[Semgrep](https://semgrep.dev/) 是用於離線靜態分析的命令列工具。可使用預先建置或自訂的規則，在你的程式碼庫中落實程式碼與安全標準。

### Java 規則

以下是針對 Java 中不同 XML 剖析器的規則

#### DocumentBuilderFactory 規則

識別 `javax.xml.parsers.DocumentBuilderFactory` 函式庫中的 XXE 弱點。
官方登錄的規則是 [documentbuilderfactory-disallow-doctype-decl-missing](https://semgrep.dev/r/java.lang.security.audit.xxe.documentbuilderfactory-disallow-doctype-decl-missing.documentbuilderfactory-disallow-doctype-decl-missing)。

#### SAXParserFactory 規則

識別 `javax.xml.parsers.SAXParserFactory` 函式庫中的 XXE 弱點。
官方登錄的規則是 [saxparserfactory-disallow-doctype-decl-missing](https://semgrep.dev/r/java.lang.security.audit.xxe.saxparserfactory-disallow-doctype-decl-missing.saxparserfactory-disallow-doctype-decl-missing)。

#### XMLInputFactory 規則

識別 `javax.xml.stream.XMLInputFactory` 函式庫中的 XXE 弱點。
官方登錄的規則是 [xmlinputfactory-possible-xxe](https://semgrep.dev/r/java.lang.security.xmlinputfactory-possible-xxe.xmlinputfactory-possible-xxe)。

## 參考資料

- [Oracle Java 25：JAXP 安全指南](https://docs.oracle.com/en/java/javase/25/security/java-api-xml-processing-jaxp-security-guide.html)
- [Python：XML 安全](https://docs.python.org/3/library/xml.html)
- [Morgan 與 Al Ibrahim：XML Schema、DTD 與實體攻擊](https://dl.packetstormsecurity.net/papers/general/XMLDTDEntityAttacks.pdf)
