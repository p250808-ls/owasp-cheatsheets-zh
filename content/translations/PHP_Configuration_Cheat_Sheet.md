# PHP 設定 Cheat Sheet

## 簡介

本頁旨在協助您將 PHP 及其所執行的網頁伺服器設定得非常安全。

下方提供 `php.ini` 檔案的適當設定，以及 Apache、Nginx 和 Caddy 網頁伺服器的設定說明。

關於一般 PHP 程式碼的安全性，請參考以下兩份優秀的指南：

- [Paragonie's 2018 PHP Security Guide](https://paragonie.com/blog/2017/12/2018-guide-building-secure-php-software)
- [Awesome PHP Security](https://github.com/guardrailsio/awesome-php-security)

## PHP 設定與部署

### php.ini

下列部分設定需依您的系統調整，特別是 `session.save_path`、`session.cookie_path`（例如 `/var/www/mysite`）以及 `session.cookie_domain`（例如 `ExampleSite.com`）。

請使用列於官方 [Supported Versions](https://www.php.net/supported-versions.php) 頁面上的 PHP 分支，並在其安全性支援結束日期之前規劃升級。發行版廠商可能提供另外的延長支援，但這並不代表上游的 PHP 分支仍受支援。若要查閱 `php.ini` 設定檔中每個值的完整參考，請參閱 PHP Manual 的 [core `php.ini` directives](https://www.php.net/manual/ini.core.php)。

您可以在[這裡的現成 `php.ini` 檔案](https://github.com/danehrlich1/very-secure-php-ini)中找到以下數值的副本。

#### PHP 錯誤處理

```text
expose_php              = Off
error_reporting         = E_ALL
display_errors          = Off
display_startup_errors  = Off
log_errors              = On
error_log               = /valid_path/PHP-logs/php_error.log
ignore_repeated_errors  = Off
```

請記得，正式環境伺服器上必須將 `display_errors` 設為 `Off`，而且經常查看日誌是個好習慣。

#### PHP 一般設定

```text
doc_root                = /path/DocumentRoot/PHP-scripts/
open_basedir            = /path/DocumentRoot/PHP-scripts/
include_path            = /path/PHP-pear/
extension_dir           = /path/PHP-extensions/
allow_url_fopen         = Off
allow_url_include       = Off
variables_order         = "GPCS"
session.gc_maxlifetime  = 600
```

`allow_url_*` 可避免[本地檔案引入（LFI）](https://www.acunetix.com/blog/articles/local-file-inclusion-lfi/)輕易升級為[遠端檔案引入（RFI）](https://www.acunetix.com/blog/articles/remote-file-inclusion-rfi/)。

#### PHP 檔案上傳處理

```text
file_uploads            = On
upload_tmp_dir          = /path/PHP-uploads/
upload_max_filesize     = 2M
max_file_uploads        = 2
```

如果您的應用程式不使用檔案上傳，例如使用者唯一會輸入／上傳的資料是不需要附加文件的表單，則應將 `file_uploads` 設為 `Off`。

#### PHP 可執行功能處理

```text
enable_dl               = Off
disable_functions       = system, exec, shell_exec, passthru, phpinfo, show_source, highlight_file, popen, proc_open, dbase_open, putenv, move_uploaded_file, chdir, mkdir, rmdir, chmod, rename, posix_mkfifo
disable_classes         =
```

這些是危險的 PHP 函式。您應該停用所有不會用到的函式。

#### PHP 工作階段處理

工作階段（session）設定是設定時最重要的數值之一。將 `session.name` 改成新的名稱是個好習慣。

```text
 session.save_path                = /path/PHP-session/
 session.name                     = myPHPSESSID
 session.auto_start               = Off
 session.use_trans_sid            = 0
 session.cookie_domain            = full.qualified.domain.name
 #session.cookie_path             = /application/path/
 session.use_strict_mode          = 1
 session.use_cookies              = 1
 session.use_only_cookies         = 1
 session.cookie_lifetime          = 14400 # 4 hours
 session.cookie_secure            = 1
 session.cookie_httponly          = 1
 session.cookie_samesite          = Strict
 session.cache_expire             = 30
```

請讓 `session.sid_length` 和 `session.sid_bits_per_character` 維持預設值，這會產生 32 個字元的十六進位工作階段 ID。自 PHP 8.4 起，變更這些設定已被棄用（[PHP 8.4 deprecated features](https://www.php.net/manual/en/migration84.deprecated.php#migration84.deprecated.session)）。同一個版本也棄用了變更 `session.use_only_cookies` 和 `session.use_trans_sid`，上方已將它們列為預設值。

#### 更多偏執的安全檢查

```text
memory_limit            = 50M
post_max_size           = 20M
max_execution_time      = 60
report_memleaks         = On
html_errors             = Off
zend.exception_ignore_args = On
```

### Snuffleupagus

[Snuffleupagus](https://snuffleupagus.readthedocs.io) 是 Suhosin 在 PHP 7 及之後版本的精神繼承者，具備[現代化的功能](https://snuffleupagus.readthedocs.io/features.html)。它被認為相當穩定，可用於正式環境。

## 參考資料

- [PHP Manual: Core php.ini Directives](https://www.php.net/manual/ini.core.php)
- [Snuffleupagus: Security Features](https://snuffleupagus.readthedocs.io/features.html)
