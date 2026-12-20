"""MkDocs hook：把中英文記號換成可切換的 <div> 區塊。"""
import re

_MARK = re.compile(r"<!--lang-(zh|en)-(start|end)-->")


def on_page_content(html, page, config, files):
    return _MARK.sub(lambda m: f'<div class="lang-{m.group(1)}">' if m.group(2) == "start" else "</div>", html)
