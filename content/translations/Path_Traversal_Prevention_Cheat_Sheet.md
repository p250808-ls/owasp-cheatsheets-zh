# 路徑遍歷防護 Cheat Sheet

## 簡介

當應用程式以使用者輸入組成檔案系統路徑，而該輸入能讓路徑指向應用程式原本打算使用的目錄之外時，就會發生路徑遍歷（path traversal）。像 `../` 這類序列、絕對路徑或符號連結，都能讓攻擊者讀取、寫入或引入（include）設定檔、憑證或原始碼等檔案（[CWE-22](https://cwe.mitre.org/data/definitions/22.html)）。

本 cheat sheet 涵蓋如何安全地以不受信任的輸入建立檔案路徑。關於儲存上傳的檔案，請參考 [File Upload Cheat Sheet](File_Upload_Cheat_Sheet.md)。關於測試，請參考 [WSTG-ATHZ-01 Testing Directory Traversal File Include](https://wstg.owasp.org/v4.2/4-Web_Application_Security_Testing/05-Authorization_Testing/01-Testing_Directory_Traversal_File_Include/)。

## 避免在檔案路徑中使用使用者輸入

最可靠的防禦，是完全不要把使用者輸入放進路徑：

- 以識別碼來引用檔案，例如資料庫 ID 或由伺服器產生的隨機名稱，並在伺服器端將其對應到真正的路徑。
- 如果使用者是從固定的檔案或範本集合中挑選，請在允許清單（allowlist）中查詢該名稱，並使用儲存的路徑，而不是輸入值。
- 將使用者內容儲存在路徑無關緊要的地方，例如資料庫，或以 ID 為鍵值的物件儲存區。

當應用程式必須接受使用者提供的名稱時，也要將其限制在簡單的字元允許清單內，例如字母、數字、`-` 與 `_`，且不含路徑分隔字元。這是額外的一層防護，而不是下述包含性檢查的替代品，因為字元過濾無法涵蓋作業系統解讀路徑的所有方式（[CWE-22](https://cwe.mitre.org/data/definitions/22.html)）。

## 驗證解析後的路徑

如果輸入必須成為路徑的一部分，請先解析出完整路徑，然後檢查結果是否仍位於預期的基底目錄之內：

1. 在使用輸入之前先完整解碼（URL 解碼、Unicode 正規化），之後不要再解碼一次。
2. 將其接到固定的基底目錄後面，並解析為絕對的、已正規化的路徑。在平台允許的情況下，也要解析符號連結。
3. 檢查解析後的路徑位於基底目錄之內。比較路徑的各個組成部分，或是在確定基底以路徑分隔字元結尾之後才比較字串，這樣 `/srv/uploads-old` 才不會通過對 `/srv/uploads` 的檢查。
4. 使用你檢查過的那個路徑，不要再從原始輸入重新組建。

不要嘗試改為從輸入中移除 `../`。這種過濾無法處理在同時接受 `\` 作為分隔字元的系統上的 `\`；只移除一次出現時，可能會留下 `../`；在檢查之後才被解碼的輸入（例如 `%2e%2e%2f`）可繞過它；而且對絕對路徑完全沒有作用（[CWE-22](https://cwe.mitre.org/data/definitions/22.html)）。

許多路徑串接函式在第二個引數是絕對路徑時，會捨棄基底目錄。Python 的 `os.path.join('/srv/uploads', '/etc/passwd')` 會回傳 `/etc/passwd`（[Python `os.path.join`](https://docs.python.org/3/library/os.path.html#os.path.join)），.NET 的 `Path.Combine` 在第二個路徑是絕對路徑時會回傳第二個路徑（[.NET `Path.Combine`](https://learn.microsoft.com/en-us/dotnet/api/system.io.path.combine)），而 Node 的 `path.resolve` 會從最後一個絕對路徑片段重新開始（[Node.js `path.resolve`](https://nodejs.org/api/path.html#pathresolvepaths)）。解析之後的包含性檢查可以攔截這種情況。

以下範例是最精簡的版本，並假設 `userPath` 是不受信任的。請依你的應用程式調整錯誤處理。

**Go 1.24 及以後版本**：透過 [`os.Root`](https://pkg.go.dev/os#Root) 開啟檔案，它會拒絕任何指向目錄之外位置的名稱，包括透過 `..` 或符號連結的情況。它不會阻止存取目錄內的掛載點、`/proc` 檔案或裝置。若只需對相對路徑做純字面上的檢查，請使用 [`filepath.IsLocal`](https://pkg.go.dev/path/filepath#IsLocal)。

```go
root, err := os.OpenRoot("/srv/uploads")
if err != nil {
    return err
}
defer root.Close()

f, err := root.Open(userPath) // fails if userPath escapes /srv/uploads
```

**Java**：`Path.startsWith` 比較的是名稱元素，而不是字元（[Java `Path.startsWith`](https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/nio/file/Path.html#startsWith(java.nio.file.Path))）。

```java
Path base = Path.of("/srv/uploads").toRealPath();
Path target = base.resolve(userPath).normalize();
if (!target.startsWith(base)) {
    throw new SecurityException("Invalid path");
}
```

**Python**：[`os.path.realpath`](https://docs.python.org/3/library/os.path.html#os.path.realpath) 會解析符號連結，而 [`os.path.commonpath`](https://docs.python.org/3/library/os.path.html#os.path.commonpath) 會比較完整的路徑組成部分。在 Windows 上，當路徑位於不同磁碟機時，`commonpath` 會引發 `ValueError`（像 `D:foo` 這樣的輸入就會造成此情況），因此也應將其視為拒絕。

```python
base = os.path.realpath("/srv/uploads")
target = os.path.realpath(os.path.join(base, user_path))
try:
    contained = os.path.commonpath([base, target]) == base
except ValueError:
    contained = False
if not contained:
    raise ValueError("Invalid path")
```

**.NET**：[`Path.GetFullPath(path, basePath)`](https://learn.microsoft.com/en-us/dotnet/api/system.io.path.getfullpath#system-io-path-getfullpath(system-string-system-string)) 會根據固定的基底解析輸入。進行前綴檢查時，基底要保留結尾的分隔字元，且在 Windows 上要使用不分大小寫的比較。

```csharp
string baseDir = Path.GetFullPath("/srv/uploads/");
string target = Path.GetFullPath(userPath, baseDir);
StringComparison comparison = OperatingSystem.IsWindows()
    ? StringComparison.OrdinalIgnoreCase
    : StringComparison.Ordinal;
if (!target.StartsWith(baseDir, comparison))
{
    throw new UnauthorizedAccessException("Invalid path");
}
```

**Node.js**：檢查 [`path.relative`](https://nodejs.org/api/path.html#pathrelativefrom-to) 的結果，而不是比較字串前綴。

```javascript
const base = path.resolve('/srv/uploads');
const target = path.resolve(base, userPath);
const rel = path.relative(base, target);
if (rel === '..' || rel.startsWith('..' + path.sep) || path.isAbsolute(rel)) {
  throw new Error('Invalid path');
}
```

Java、Python、.NET 與 Node.js 的範例都接受基底目錄本身。Java、.NET 與 Node.js 的範例是以字面方式檢查路徑，所以基底目錄內的符號連結仍可能指向其外部。Python 的範例會先用 `realpath` 解析既有的連結，但在檢查之後才建立的連結仍然可能造成問題。請參閱下一節。

## 符號連結與競爭條件

對路徑字串的檢查，並不會考量基底目錄內已存在或之後被建立的符號連結。在檢查之前先解析連結雖有幫助，但仍留下檢查時間到使用時間（time-of-check to time-of-use，TOCTOU）的競爭條件：能寫入該目錄的攻擊者，可以在檢查之後、開啟檔案之前，將某個路徑組成部分替換為連結（[Go blog: Traversal-resistant file APIs](https://go.dev/blog/osroot)）。

- 不要讓不受信任的使用者，在應用程式以路徑讀取或寫入的目錄中建立檔案或連結。
- 優先使用在開啟檔案時就強制執行限制的 API，例如 Go 的 `os.Root` 或 Linux 的 [`openat2` 搭配 `RESOLVE_BENEATH`](https://man7.org/linux/man-pages/man2/openat2.2.html)（Linux 5.6 及以後），只要解析過程的任何部分離開該目錄就會失敗。
- 以所需的最低檔案系統權限執行應用程式，使路徑遍歷所能觸及的範圍越小越好。

## 壓縮檔解壓縮

壓縮檔中的項目是由建立該壓縮檔的人所選的檔名。解壓縮名為 `../../app/config.yml` 的項目或絕對路徑，會寫到目的目錄之外，這個問題稱為 [Zip Slip](https://github.com/snyk/zip-slip-vulnerability)。壓縮檔也可能包含指向目的目錄之外的符號連結或硬連結，後續的項目就會透過它們被寫出去。

- 在寫入每個項目之前，先以上述的包含性檢查驗證其名稱，只要有任何項目未通過就拒絕整個壓縮檔。
- 除非應用程式需要，否則拒絕或略過符號連結與硬連結項目。
- 若函式庫有安全的解壓縮模式，就使用它。Python 的 `tarfile` 解壓縮過濾器（extraction filters）就是如此，從 Python 3.14 起預設使用 `data` 過濾器。在較舊的版本請明確傳入 `filter='data'`，並使用包含 2025 年 6 月 `tarfile` 安全修補的 Python 版本，因為較早的版本會讓精心設計的壓縮檔繞過過濾器（[Python tarfile extraction filters](https://docs.python.org/3/library/tarfile.html#extraction-filters)、[CPython issue 135034](https://github.com/python/cpython/issues/135034)）。

## Windows 路徑

Windows 接受的路徑形式，常是為 Unix 撰寫的檢查所遺漏的（[Microsoft: Naming Files, Paths, and Namespaces](https://learn.microsoft.com/en-us/windows/win32/fileio/naming-a-file)）：

- `\` 與 `/` 都是分隔字元，而以磁碟機代號（`C:\`）或 UNC 前綴（`\\server\share\`）開頭的路徑是絕對路徑。
- 保留的裝置名稱，例如 `CON`、`NUL`、`COM1` 與 `LPT1`，即使帶有像 `NUL.txt` 的副檔名，仍然指向裝置。
- 以空格或句點結尾的檔名不受 Windows 工具支援，因此應拒絕。
- 在 NTFS 上，`file.txt::$DATA` 是 `file.txt` 的另一個名稱，而 `file.txt:name` 指向它的具名資料流（named stream），所以對名稱或副檔名的檢查，所看到的字串可能與實際開啟的檔案不同。應拒絕檔名中的 `:`（[Microsoft: File Streams](https://learn.microsoft.com/en-us/windows/win32/fileio/file-streams)）。
- 名稱預設不分大小寫，所以比較時也要不分大小寫。
- 以 `\\?\` 開頭的路徑會略過移除結尾空格與句點的正規化，而以 `\\.\` 開頭的路徑則直接定址到裝置。兩者都應拒絕。

遇到這些情況，請使用平台的路徑函式，而不是自行解析路徑。

## 檔案引入

將使用者輸入傳給 `include`、`require`、範本載入器或類似函式，會讓攻擊者載入非預期的檔案，並視語言而定，將其作為程式碼執行。請將輸入對應到固定的範本或模組允許清單，而不要把它當作路徑使用。在 PHP 中，[`open_basedir`](https://www.php.net/manual/en/ini.core.php#ini.open-basedir) 會限制 `include` 與 `fopen()` 能存取的目錄樹，這是有用的額外防護層，但不能取代不把輸入當作路徑使用的做法。

## 參考資料

- [CWE-22: Improper Limitation of a Pathname to a Restricted Directory](https://cwe.mitre.org/data/definitions/22.html)
- [OWASP WSTG-ATHZ-01 Testing Directory Traversal File Include](https://wstg.owasp.org/v4.2/4-Web_Application_Security_Testing/05-Authorization_Testing/01-Testing_Directory_Traversal_File_Include/)
- [Microsoft: Naming Files, Paths, and Namespaces](https://learn.microsoft.com/en-us/windows/win32/fileio/naming-a-file)
