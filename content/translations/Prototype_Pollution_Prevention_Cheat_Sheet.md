# 原型污染防範 Cheat Sheet

## 說明

原型污染（Prototype Pollution）是一種嚴重的漏洞，攻擊者可藉此操控應用程式的 JavaScript 物件與屬性，進而造成未經授權存取資料、權限提升，甚至遠端程式碼執行等嚴重的安全問題。

關於為何這種漏洞很危險的範例，請參閱下方[其他資源](#other-resources)一節中的連結。

## 建議的防護機制

### 使用「new Set()」或「new Map()」

開發人員應使用 `new Set()` 或 `new Map()`，而不是使用物件實字（object literal）：

```javascript
let allowedTags = new Set();
allowedTags.add('b');
if(allowedTags.has('b')){
  //...
}

let options = new Map();
options.set('spaces', 1);
let spaces = options.get('spaces')
```

### 若必須使用物件或物件實字

如果必須使用物件，則應以 `Object.create(null)` API 建立，以確保它們不會繼承自 Object 原型：

```javascript
let obj = Object.create(null);
```

如果必須使用物件實字，作為最後手段，可以使用 `__proto__` 屬性：

```javascript
let obj = {__proto__:null};
```

### 使用物件的「freeze」與「seal」機制

以 [`Object.freeze()`](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Object/freeze) 凍結內建原型，可防止新增或移除其屬性，並使既有的資料屬性不可寫入。凍結是淺層的：這些屬性所參照的物件仍然可以被修改，除非另外凍結。請先測試相容性，因為會修改內建原型的函式庫可能因此損壞。

[`Object.seal()`](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Object/seal) 只能防止新增或移除屬性以及變更其設定；既有可寫入屬性的值仍然可以被改變。請勿依賴封裝（seal）來防止這類修改。

### Node.js 設定旗標

Node.js 也提供使用 `--disable-proto=delete` 旗標完全移除 `__proto__` 屬性的功能。請注意，這是一項縱深防禦措施。

使用 `constructor.prototype` 屬性仍然可能發生原型污染，但移除 `__proto__` 有助於縮小攻擊面，並防止某些攻擊。

### 其他資源

- [What is prototype pollution? (Portswigger Web Security Academy)](https://portswigger.net/web-security/prototype-pollution)
- [Prototype pollution (Snyk Learn)](https://learn.snyk.io/lessons/prototype-pollution/javascript/)

### 致謝

感謝 [Gareth Hayes](https://garethheyes.co.uk/) 在[這則留言](https://github.com/OWASP/ASVS/issues/1563#issuecomment-1470027723)中提供最初的防護指引。

## 參考資料

- [MDN: JavaScript prototype pollution](https://developer.mozilla.org/en-US/docs/Web/Security/Attacks/Prototype_pollution)
- [Node.js: Command-line API](https://nodejs.org/download/release/v26.5.1/docs/api/cli.html)
