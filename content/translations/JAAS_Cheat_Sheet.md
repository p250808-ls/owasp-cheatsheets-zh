# JAAS Cheat Sheet

## 簡介：什麼是 JAAS 驗證

驗證使用者或其他系統身分的過程稱為驗證（authentication）。

[JAAS](https://docs.oracle.com/javase/8/docs/technotes/guides/security/jaas/JAASRefGuide.html) 是一個驗證框架，負責管理已驗證使用者的身分與憑證，範圍涵蓋從登入到登出。

[JAAS 驗證生命週期](https://docs.oracle.com/en/java/javase/11/docs/api/java.base/javax/security/auth/spi/LoginModule.html)：

1. 應用程式使用設定好的登入名稱與回呼處理器（callback handler）建立 `LoginContext`。
2. `LoginContext` 讀取設定，並實例化所設定的 `LoginModule`。
3. `LoginContext` 以共用的 `Subject` 及其他內容呼叫每個模組的 `initialize()`。
4. 應用程式呼叫 `LoginContext.login()`，它會依各模組的控制旗標（control flag）呼叫所設定模組的 `login()` 方法。
5. 若整體驗證成功，`LoginContext` 會呼叫各模組的 `commit()` 方法；否則呼叫它們的 `abort()` 方法。

## 設定檔

JAAS 設定檔中，每個可用於登入應用程式的 `LoginModule` 都有一個對應的 `LoginModule` 區段（stanza）。

JAAS 設定檔中的一個區段範例：

```text
Branches
{
    USNavy.AppLoginModule required
    debug=true
    succeeded=true;
}
```

請注意分號的位置，它同時用來結束 `LoginModule` 項目與區段。

required 一詞表示在登入使用者時，`LoginContext` 的 `login()` 方法必須成功。`LoginModule` 專屬的值 `debug` 與 `succeeded` 會被傳遞給 `LoginModule`。

這些值由 `LoginModule` 定義，其用法也在 `LoginModule` 內部管理。請注意，選項是以鍵值配對的方式設定，例如 `debug="true"`，鍵與值之間應以 `=` 符號分隔。

## Main.java（用戶端）

- 執行語法：

```text
Java –Djava.security.auth.login.config==packageName/packageName.config
        packageName.Main Stanza1

Where:
    packageName is the directory containing the config file.
    packageName.config specifies the config file in the Java package, packageName.
    packageName.Main specifies Main.java in the Java package, packageName.
    Stanza1 is the name of the stanza Main() should read from the config file.
```

- 執行時，第 1 個命令列引數是設定檔中的區段名稱，該區段會指定要使用的 `LoginModule`。第 2 個引數是 `CallbackHandler`。
- 以傳給 `Main.java` 的引數建立新的 `LoginContext`。
    - `loginContext = new LoginContext (args[0], new AppCallbackHandler());`
- 呼叫 LoginContext 的登入模組：
    - `loginContext.login();`
- 驗證成功時，`LoginContext.login()` 不回傳值直接返回；失敗時則擲出 `LoginException`。
- 登入成功後，使用 `loginContext.getSubject()` 取得已驗證的 `Subject`。

## LoginModule.java

`LoginModule` 必須具備下列驗證方法：

- `initialize()`
- `login()`
- `commit()`
- `abort()`
- `logout()`

### initialize()

在 `Main()` 中，`LoginContext` 從設定檔讀取正確的區段後，會實例化該區段所指定的 `LoginModule`。

- `initialize()` 方法簽章：
    - `public void initialize(Subject subject, CallbackHandler callbackHandler, Map<String, ?> sharedState, Map<String, ?> options)`
- 上述引數應如下保存：
    - `this.subject = subject;`
    - `this.callbackHandler = callbackHandler;`
    - `this.sharedState = sharedState;`
    - `this.options = options;`
- `initialize()` 方法的作用：
    - 儲存傳入的共用 `Subject`；`commit()` 成功後，會將已驗證的主體（principal）與憑證關聯到該物件。
    - 設定 `CallbackHandler`，由它與使用者互動以收集登入資訊。
    - 若 `LoginContext` 指定了 2 個或更多 LoginModule（這是合法的），它們可以透過 `sharedState` 對應表共用資訊。
    - 將 debug、succeeded 等狀態資訊儲存在 options 對應表中。

### login()

擷取使用者提供的登入資訊。下面的程式碼片段宣告了一個包含兩個回呼物件的陣列；將它傳給 `callbackHandler.java` 程式中的 `callbackHandler.handle` 方法後，陣列會被載入使用者以互動方式提供的使用者名稱與密碼：

```java
NameCallback nameCB = new NameCallback("Username");
PasswordCallback passwordCB = new PasswordCallback ("Password", false);
Callback[] callbacks = new Callback[] { nameCB, passwordCB };
callbackHandler.handle (callbacks);
```

- 驗證使用者
- 從回呼物件中取得使用者提供的資訊：
    - `String ID = nameCallback.getName ();`
    - `char[] tempPW = passwordCallback.getPassword ();`
- 將 `name` 與 `tempPW` 與儲存在 LDAP 等儲存庫中的值比對。
- 設定變數 succeeded 的值，並返回 `Main()`。

### commit()

在 `login()` 期間成功驗證使用者的憑證後，JAAS 驗證框架會視需要將憑證與 subject 關聯。

[`Subject` 依保護與共用需求來區分憑證](https://docs.oracle.com/en/java/javase/11/docs/api/java.base/javax/security/auth/Subject.html)：

- 公開憑證（public credentials）用於共用，例如公開金鑰憑證。
- 私有憑證（private credentials）需要特別保護，例如密碼與私密密碼編譯金鑰。

主體（principal，即 subject 除登入名稱以外的其他身分），例如員工編號或使用者群組的會員編號，會被加入 subject 中。

請使用 `login()` 所保存的驗證狀態來實作 [`commit()`](https://docs.oracle.com/en/java/javase/11/docs/api/java.base/javax/security/auth/spi/LoginModule.html#commit())。只有在此模組的驗證成功時，才將主體與憑證關聯到共用的 `Subject`；否則清理其保存的狀態。成功時回傳 `true`，模組被忽略時回傳 `false`，失敗時擲出 `LoginException`。

### abort()

驗證未成功時會呼叫 `abort()` 方法。在 `abort()` 方法離開 `LoginModule` 之前，應注意重設狀態，包括使用者名稱與密碼輸入欄位。

### logout()

呼叫 `LoginContext.logout` 時，釋放使用者的主體與憑證：

```java
public boolean logout() {
    if (!subject.isReadOnly()) {
        Set principals = subject.getPrincipals(UserGroupPrincipal.class);
        subject.getPrincipals().removeAll(principals);
        Set creds = subject.getPublicCredentials(UsernameCredential.class);
        subject.getPublicCredentials().removeAll(creds);
        return true;
    } else {
        return false;
    }
}
```

## CallbackHandler.java

`callbackHandler` 放在與任何單一 `LoginModule` 分開的原始碼（`.java`）檔案中，使它能為眾多回呼物件各不相同的 LoginModule 提供服務：

- 建立 `CallbackHandler` 類別的實例，且只有一個方法 `handle()`。
- 為需要使用者名稱與密碼才能登入的 LoginModule 提供服務的 `CallbackHandler`：

```java
public void handle(Callback[] callbacks) {
    for (int i = 0; i < callbacks.length; i++) {
        Callback callback = callbacks[i];
        if (callback instanceof NameCallback) {
            NameCallback nameCallBack = (NameCallback) callback;
            nameCallBack.setName(username);
    }  else if (callback instanceof PasswordCallback) {
            PasswordCallback passwordCallBack = (PasswordCallback) callback;
            passwordCallBack.setPassword(password.toCharArray());
        }
    }
}
```

## 相關文章

- [JAAS in Action](https://jaasbook.wordpress.com/2009/09/27/intro/)，Michael Coté，發表於 2009 年 9 月 27 日，網址擷取日期為 2012 年 5 月 14 日。
- Pistoia Marco、Nagaratnam Nataraj、Koved Larry、Nadalin Anthony，書籍 ["Enterprise Java Security" - Addison-Wesley, 2004](https://www.oreilly.com/library/view/enterprise-javatm-security/0321118898/)。

## 揭露聲明

隨附的 JAAS cheat sheet 中所有程式碼，均原封不動複製自這個[免費來源](https://jaasbook.wordpress.com/2009/09/27/intro/)。

## 參考資料

- [Oracle JAAS Reference Guide](https://docs.oracle.com/javase/8/docs/technotes/guides/security/jaas/JAASRefGuide.html)
- [Oracle JAAS: LoginModule Developer's Guide](https://docs.oracle.com/en/java/javase/13/security/java-authentication-and-authorization-service-jaas-loginmodule-developers-guide1.html)
