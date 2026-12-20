"""Zero-dependency Markdown renderer and VI v2.6.0 syntax highlighter for Xu subsites."""
from __future__ import annotations

from html import escape
import re


_XU_KEYWORDS = {
    'fn', 'struct', 'enum', 'interface', 'impl', 'pub', 'const', 'let', 'mut',
    'if', 'else', 'for', 'in', 'match', 'while', 'loop', 'xu', 'chan', 'unsafe',
    'extern', 'type', 'as', 'true', 'false', 'nil', 'defer',
}
_XU_TYPES = {
    'int', 'i8', 'i16', 'i32', 'i64', 'u8', 'u16', 'u32', 'u64', 'usize', 'isize',
    'f32', 'f64', 'bool', 'string', 'str', 'byte', 'void', 'raw', 'any',
}


def slugify(text: str, seen: dict[str, int]) -> str:
    plain = re.sub(r'`([^`]*)`', r'\1', text)
    plain = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', plain)
    slug = re.sub(r'[^a-z0-9\u4e00-\u9fff]+', '-', plain.lower()).strip('-')
    if not slug:
        slug = 'section'
    count = seen.get(slug, 0) + 1
    seen[slug] = count
    return slug if count == 1 else f'{slug}-{count}'


def highlight_xu_line(line: str) -> str:
    stripped = line.lstrip()
    indent = escape(line[:len(line) - len(stripped)])
    if stripped.startswith('//'):
        return indent + f'<span class="syn-cmt">{escape(stripped)}</span>'
    if re.match(r'^#\s*[a-zA-Z0-9_./-]+', stripped):
        m = re.match(r'^(#)([a-zA-Z0-9_./-]+)(.*)$', stripped)
        if m:
            return (
                indent
                + f'<span class="syn-import"><span class="hash">{escape(m[1])}</span>{escape(m[2])}</span>'
                + highlight_xu_inline(m[3])
            )
    if re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*\s+#[a-zA-Z0-9_./"-]+', stripped):
        m = re.match(r'^([a-zA-Z_][a-zA-Z0-9_]*\s+)(#)([^\s]+)(.*)$', stripped)
        if m:
            return (
                indent + escape(m[1])
                + f'<span class="syn-import"><span class="hash">#</span>{escape(m[3])}</span>'
                + highlight_xu_inline(m[4])
            )
    return indent + highlight_xu_inline(stripped)


def highlight_xu_inline(text: str) -> str:
    token_re = re.compile(
        r'(//[^\n]*)'
        r'|("(?:\\.|[^"\\])*")'
        r'|(\$&\w+)'
        r'|(@[a-zA-Z_][a-zA-Z0-9_]*)'
        r'|(>>>|<<|>>|<-|->|:=)'
        r'|(\b\d+(?:\.\d+)?(?:ms|s|us|ns)?\b)'
        r'|(\b[A-Za-z_][A-Za-z0-9_]*\b)'
    )
    out: list[str] = []
    pos = 0
    for m in token_re.finditer(text):
        if m.start() > pos:
            out.append(escape(text[pos:m.start()]))
        pos = m.end()
        cmt, s_lit, borrow, attr, flow, num, ident = m.groups()
        if cmt:
            out.append(f'<span class="syn-cmt">{escape(cmt)}</span>')
        elif s_lit:
            out.append(f'<span class="syn-str">{escape(s_lit)}</span>')
        elif borrow:
            out.append(f'<span class="syn-borrow">{escape(borrow)}</span>')
        elif attr:
            out.append(f'<span class="syn-kw">{escape(attr)}</span>')
        elif flow:
            out.append(f'<span class="syn-flow">{escape(flow)}</span>')
        elif num:
            out.append(f'<span class="syn-num">{escape(num)}</span>')
        elif ident:
            if ident in _XU_KEYWORDS:
                out.append(f'<span class="syn-kw">{escape(ident)}</span>')
            elif ident in _XU_TYPES or (ident[0].isupper() and any(c.islower() for c in ident)):
                out.append(f'<span class="syn-type">{escape(ident)}</span>')
            elif pos < len(text) and text[pos:pos + 1] == '(':
                out.append(f'<span class="syn-fn">{escape(ident)}</span>')
            else:
                out.append(escape(ident))
    if pos < len(text):
        out.append(escape(text[pos:]))
    return ''.join(out)


def highlight_xun_line(line: str) -> str:
    if line.lstrip().startswith('#'):
        return f'<span class="syn-cmt">{escape(line)}</span>'
    m = re.match(r'^(\s*)([a-zA-Z0-9_.-]+:)(\s*)(.*)$', line)
    if not m:
        return escape(line)
    indent, key, sp, rest = m.groups()
    if rest.startswith('!'):
        tm = re.match(r'^(!\S+)(\s*)(.*)$', rest)
        if tm:
            return (
                f'{escape(indent)}<span class="syn-type">{escape(key)}</span>{escape(sp)}'
                f'<span class="syn-kw">{escape(tm[1])}</span>{escape(tm[2])}'
                f'<span class="syn-str">{escape(tm[3])}</span>'
            )
    if rest == '|':
        return f'{escape(indent)}<span class="syn-type">{escape(key)}</span>{escape(sp)}<span class="syn-flow">|</span>'
    return (
        f'{escape(indent)}<span class="syn-type">{escape(key)}</span>{escape(sp)}'
        + (f'<span class="syn-str">{escape(rest)}</span>' if rest else '')
    )


def highlight_code(code: str, lang: str) -> str:
    norm = (lang or '').strip().lower()
    if norm in ('xu', 'xulang'):
        return '\n'.join(highlight_xu_line(line) for line in code.splitlines())
    if norm == 'xun':
        return '\n'.join(highlight_xun_line(line) for line in code.splitlines())
    if norm in ('sh', 'bash', 'shell', 'zsh', 'powershell', 'ps1'):
        lines = []
        for line in code.splitlines():
            if line.lstrip().startswith('#'):
                lines.append(f'<span class="syn-cmt">{escape(line)}</span>')
            else:
                lines.append(escape(line))
        return '\n'.join(lines)
    return escape(code)


def _rewrite_link(url: str, link_map: dict[str, str], repo_blob_base: str) -> str:
    if url.startswith(('http://', 'https://', 'mailto:', '#')):
        return url
    path, hash_sep, frag = url.partition('#')
    norm = path.lstrip('./')
    if norm in link_map:
        return link_map[norm] + (hash_sep + frag if frag else '')
    if path in link_map:
        return link_map[path] + (hash_sep + frag if frag else '')
    if repo_blob_base and path:
        return f'{repo_blob_base.rstrip("/")}/{norm}' + (hash_sep + frag if frag else '')
    return url


def render_inline(text: str, link_map: dict[str, str], repo_blob_base: str) -> str:
    codes: list[str] = []

    def stash_code(m: re.Match) -> str:
        codes.append(f'<code>{escape(m[1])}</code>')
        return f'\x00CODE{len(codes) - 1}\x00'

    text = re.sub(r'`([^`]+)`', stash_code, text)

    def repl_img(m: re.Match) -> str:
        alt, url = escape(m[1]), escape(_rewrite_link(m[2].strip(), link_map, repo_blob_base), quote=True)
        return f'<img src="{url}" alt="{alt}" loading="lazy">'

    text = re.sub(r'!\[([^\]]*)\]\(([^)]+)\)', repl_img, text)

    links: list[str] = []

    def stash_link(m: re.Match) -> str:
        label = escape(m[1])
        href = _rewrite_link(m[2].strip(), link_map, repo_blob_base)
        ext = ' target="_blank" rel="noopener noreferrer"' if href.startswith(('http://', 'https://')) and 'xulang.org' not in href else ''
        links.append(f'<a href="{escape(href, quote=True)}"{ext}>{label}</a>')
        return f'\x00LINK{len(links) - 1}\x00'

    text = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', stash_link, text)
    escaped = escape(text)
    escaped = re.sub(r'\*\*([^*]+)\*\*', r'<strong>\1</strong>', escaped)
    escaped = re.sub(r'(?<!\*)\*([^*]+)\*(?!\*)', r'<em>\1</em>', escaped)

    def restore_link(m: re.Match) -> str:
        return links[int(m[1])]

    def restore_code(m: re.Match) -> str:
        return codes[int(m[1])]

    escaped = re.sub(r'\x00LINK(\d+)\x00', restore_link, escaped)
    escaped = re.sub(r'\x00CODE(\d+)\x00', restore_code, escaped)
    return escaped


def render_markdown(
    source: str,
    link_map: dict[str, str] | None = None,
    repo_blob_base: str = '',
) -> tuple[str, str, list[tuple[int, str, str]]]:
    """Return (title, html_body, toc_entries[(level, id, plain_text)])."""
    links = link_map or {}
    lines = source.replace('\r\n', '\n').split('\n')
    out: list[str] = []
    toc: list[tuple[int, str, str]] = []
    seen_slugs: dict[str, int] = {}
    doc_title = ''
    i = 0
    n = len(lines)

    while i < n:
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        # HTML comment / badge line passthrough (strip raw html paragraphs like <p align="center">)
        if stripped.startswith('<!--') and stripped.endswith('-->'):
            i += 1
            continue

        # Fenced code block
        fence = re.match(r'^```([a-zA-Z0-9_+-]*)\s*$', stripped)
        if fence:
            lang = fence[1]
            i += 1
            code_lines: list[str] = []
            while i < n and not lines[i].strip().startswith('```'):
                code_lines.append(lines[i])
                i += 1
            i += 1
            code_html = highlight_code('\n'.join(code_lines), lang)
            cls = f' class="language-{escape(lang)}"' if lang else ''
            out.append(f'<pre><code{cls}>{code_html}</code></pre>')
            continue

        # ATX Headings
        hm = re.match(r'^(#{1,4})\s+(.+?)\s*#*$', stripped)
        if hm:
            lvl = len(hm[1])
            raw_text = hm[2]
            plain = re.sub(r'`([^`]*)`', r'\1', re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', raw_text))
            if lvl == 1 and not doc_title:
                doc_title = plain
            hid = slugify(raw_text, seen_slugs)
            if lvl in (2, 3):
                toc.append((lvl, hid, plain))
            out.append(f'<h{lvl} id="{hid}">{render_inline(raw_text, links, repo_blob_base)}</h{lvl}>')
            i += 1
            continue

        # Horizontal rule
        if re.match(r'^(-{3,}|\*{3,}|_{3,})$', stripped):
            out.append('<hr>')
            i += 1
            continue

        # Blockquote
        if stripped.startswith('>'):
            bq: list[str] = []
            while i < n and lines[i].strip().startswith('>'):
                bq.append(lines[i].strip().lstrip('>').strip())
                i += 1
            out.append(f'<blockquote><p>{render_inline(" ".join(bq), links, repo_blob_base)}</p></blockquote>')
            continue

        # GFM Table
        if '|' in line and i + 1 < n and re.match(r'^\s*\|?[\s:|-]+\|[\s:|-]*$', lines[i + 1]):
            def split_row(r: str) -> list[str]:
                r = r.strip()
                if r.startswith('|'):
                    r = r[1:]
                if r.endswith('|'):
                    r = r[:-1]
                return [c.strip() for c in r.split('|')]

            headers = split_row(line)
            i += 2
            rows: list[list[str]] = []
            while i < n and '|' in lines[i] and lines[i].strip():
                rows.append(split_row(lines[i]))
                i += 1
            th = ''.join(f'<th>{render_inline(h, links, repo_blob_base)}</th>' for h in headers)
            tb = ''.join(
                '<tr>' + ''.join(f'<td>{render_inline(c, links, repo_blob_base)}</td>' for c in row) + '</tr>'
                for row in rows
            )
            out.append(f'<div class="table-scroll"><table><thead><tr>{th}</tr></thead><tbody>{tb}</tbody></table></div>')
            continue

        # Lists (unordered or ordered)
        if re.match(r'^\s*(?:[-*+]|\d+\.)\s+', line):
            ordered = bool(re.match(r'^\s*\d+\.\s+', line))
            tag = 'ol' if ordered else 'ul'
            items: list[str] = []
            while i < n and re.match(r'^\s*(?:[-*+]|\d+\.)\s+', lines[i]):
                item_text = re.sub(r'^\s*(?:[-*+]|\d+\.)\s+', '', lines[i]).strip()
                i += 1
                while i < n and lines[i].strip() and not re.match(r'^\s*(?:[-*+]|\d+\.|#{1,4}\s|```|>|\|)', lines[i]):
                    item_text += ' ' + lines[i].strip()
                    i += 1
                items.append(f'<li>{render_inline(item_text, links, repo_blob_base)}</li>')
            out.append(f'<{tag}>' + ''.join(items) + f'</{tag}>')
            continue

        # Paragraph
        para: list[str] = []
        while i < n and lines[i].strip():
            cur = lines[i].strip()
            if (cur.startswith(('```', '>', '#'))
                    or re.match(r'^(-{3,}|\*{3,}|_{3,})$', cur)
                    or re.match(r'^\s*(?:[-*+]|\d+\.)\s+', lines[i])):
                break
            para.append(cur)
            i += 1
        joined = ' '.join(para)
        if joined.startswith('<p align=') or joined.startswith('<div ') or joined.startswith('</div'):
            continue
        out.append(f'<p>{render_inline(joined, links, repo_blob_base)}</p>')

    return doc_title, '\n'.join(out), toc
