#!/usr/bin/env python3
"""Shared static site generator for Xu ecosystem product subdomains (Cloudflare Pages)."""
from __future__ import annotations

import argparse
import hashlib
from html import escape, unescape
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import shutil
import sys
from urllib.parse import unquote, urlsplit

KIT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(KIT_DIR))

from md_render import highlight_code, render_markdown
from og_gen import render_og_card

DEFAULT_ECOSYSTEM = KIT_DIR.parent / 'templates/ecosystem.json'
DEFAULT_SHELL_DIR = KIT_DIR.parent / 'www/shell/v1'
DEFAULT_XU_MARK = KIT_DIR.parent / 'www/xu_classic.svg'


def detect_versions(repo_root: Path, cfg: dict) -> tuple[str, str]:
    version = str(cfg.get('version', '0.1.0'))
    xu_sdk = str(cfg.get('xu_sdk', '0.18.6'))

    ver_file = repo_root / 'VERSION'
    if ver_file.is_file():
        v = ver_file.read_text(encoding='utf-8').strip()
        if v:
            version = v

    xu_xun = repo_root / 'xu.xun'
    if xu_xun.is_file():
        txt = xu_xun.read_text(encoding='utf-8')
        m_ver = re.search(r'(?m)^version:\s*(?:!ver\s+)?(\S+)', txt)
        if m_ver:
            version = m_ver[1]
        m_xu = re.search(r'(?m)^xu:\s*(?:!ver\s+)?(\S+)', txt)
        if m_xu:
            xu_sdk = m_xu[1]

    return version, xu_sdk


def _loc(val: object, lang: str) -> str:
    if isinstance(val, dict):
        return str(val.get(lang, val.get('en', '')))
    return str(val or '')


def _render_eco_menu(ecosystem: dict, current_id: str, lang: str) -> str:
    sites = ecosystem.get('sites', [])
    columns = [
        [
            ('Core & Language' if lang == 'en' else '核心与语言', ['xu']),
            ('Standards & UI' if lang == 'en' else '规范与设计', ['xun', 'ui']),
        ],
        [
            ('Systems & Engines' if lang == 'en' else '系统与引擎', ['os', 'xum', 'nexus', 'horizon']),
        ],
    ]
    by_id = {s['id']: s for s in sites}
    col_html: list[str] = []
    for col_groups in columns:
        group_blocks: list[str] = []
        for g_title, ids in col_groups:
            items: list[str] = []
            for sid in ids:
                s = by_id.get(sid)
                if not s:
                    continue
                href = s['domain'].rstrip('/') + ('/zh/' if (lang == 'zh' and 'zh' in s.get('locales', [])) else '/')
                cur = ' aria-current="true"' if sid == current_id else ''
                ver = f"v{escape(s['version'])}" if s.get('version') else ''
                label = _loc(s.get('label', s['name']), lang)
                tag = _loc(s.get('short_tagline') or s.get('tagline', ''), lang)
                items.append(
                    f'<a class="xu-eco-item" href="{escape(href)}"{cur}>'
                    '<span class="xu-eco-item-head">'
                    f'<span class="xu-eco-item-name">{escape(label)}</span>'
                    f'<span class="xu-eco-item-ver" data-eco-ver="{escape(sid)}">{ver}</span>'
                    '</span>'
                    f'<span class="xu-eco-item-desc">{escape(tag)}</span>'
                    '</a>'
                )
            group_blocks.append(f'<div class="xu-eco-group"><p class="xu-eco-group-title">{escape(g_title)}</p>{"".join(items)}</div>')
        col_html.append(f'<div class="xu-eco-col">{"".join(group_blocks)}</div>')

    eco_url = 'https://xulang.org/zh/ecosystem/' if lang == 'zh' else 'https://xulang.org/ecosystem/'
    eco_lbl = '探索完整生态 →' if lang == 'zh' else 'Explore full ecosystem →'
    return (
        '<div class="xu-eco-menu" id="xu-eco-menu" hidden>'
        f'<div class="xu-eco-groups">{"".join(col_html)}</div>'
        '<div class="xu-eco-footer">'
        f'<a href="{eco_url}">{eco_lbl}</a>'
        '<a href="https://fatext.com/" target="_blank" rel="noopener noreferrer">Fatext (fatext.com) ↗</a>'
        '</div>'
        '</div>'
    )


def _render_footer(ecosystem: dict, cfg: dict, lang: str) -> str:
    is_zh = lang == 'zh'
    prefix = 'https://xulang.org/zh' if is_zh else 'https://xulang.org'
    sites = ecosystem.get('sites', [])
    eco_links = []
    for s in sites:
        if s['id'] == 'xu':
            continue
        href = s['domain'].rstrip('/') + ('/zh/' if is_zh else '/')
        eco_links.append(f'<a href="{escape(href)}">{escape(_loc(s.get("label", s["name"]), lang))}</a>')
    eco_links.append(f'<a href="{prefix}/ecosystem/">{"全生态目录" if is_zh else "All Ecosystem"}</a>')

    return (
        '<footer class="xu-footer">'
        '<div class="xu-footer-grid">'
        '<div>'
        '<div class="xu-footer-brand"><img src="/assets/xu_classic.svg" alt="" width="26" height="26"><span>XU Ecosystem</span></div>'
        f'<p class="xu-footer-note">{escape(_loc(cfg["tagline"], lang))}</p>'
        '</div>'
        '<div class="xu-footer-col">'
        f'<h4>{"Xu 语言" if is_zh else "Xu Language"}</h4>'
        f'<a href="{prefix}/docs/">{"文档" if is_zh else "Docs"}</a>'
        f'<a href="{prefix}/api/">{"标准库 API" if is_zh else "Standard API"}</a>'
        f'<a href="{prefix}/playground/">{"在线演练场" if is_zh else "Playground"}</a>'
        f'<a href="{prefix}/benchmarks/">{"性能横测" if is_zh else "Benchmarks"}</a>'
        f'<a href="{prefix}/download/">{"下载 SDK" if is_zh else "Download"}</a>'
        '</div>'
        '<div class="xu-footer-col">'
        f'<h4>{"官方生态" if is_zh else "Ecosystem"}</h4>'
        + ''.join(eco_links)
        + '</div>'
        '<div class="xu-footer-col">'
        f'<h4>{"仓库与资源" if is_zh else "Resources"}</h4>'
        f'<a href="{escape(cfg["repo"])}" target="_blank" rel="noopener noreferrer">{escape(cfg["name"])} GitHub ↗</a>'
        '<a href="https://github.com/xulang-org" target="_blank" rel="noopener noreferrer">xulang-org ↗</a>'
        '<a href="https://fatext.com/" target="_blank" rel="noopener noreferrer">Fatext ↗</a>'
        f'<a href="{prefix}/brand/">{"品牌与 VI" if is_zh else "Brand & VI"}</a>'
        '<a href="/llms.txt">llms.txt</a>'
        '</div>'
        '</div>'
        '<div class="xu-footer-bottom">'
        f'<span>{escape(cfg["name"])} v{escape(cfg["_version"])} · {"MIT 开源协议" if is_zh else "MIT License"} · {"Xu 生态成员" if is_zh else "Part of the Xu Ecosystem"}</span>'
        '<span><a href="https://xulang.org/">xulang.org</a></span>'
        '</div>'
        '</footer>'
    )


def _render_shell(
    cfg: dict,
    ecosystem: dict,
    lang: str,
    route: str,
    title: str,
    description: str,
    main_html: str,
    other_route: str,
    extra_head: str = '',
    extra_body: str = '',
) -> str:
    is_zh = lang == 'zh'
    domain = cfg['domain'].rstrip('/')
    canon = domain + route
    en_route = route.removeprefix('/zh') or '/'
    zh_route = route if route.startswith('/zh') else ('/zh' + ('' if route == '/' else route))
    en_url = domain + en_route
    zh_url = domain + zh_route

    home_href = '/zh/' if is_zh else '/'
    nav_items = cfg.get('nav', [])
    nav_links: list[str] = []
    for item in nav_items:
        base_path = item['href']
        href = ('/zh' + ('' if base_path == '/' else base_path)) if is_zh else base_path
        active = (route == href) or (base_path != '/' and route.startswith(href.rstrip('/') + '/'))
        cur = ' aria-current="page"' if active else ''
        nav_links.append(f'<a href="{escape(href)}"{cur}>{escape(_loc(item["label"], lang))}</a>')

    other_lang = 'en' if is_zh else 'zh'
    other_label = 'EN' if is_zh else '中文'
    search_lbl = '搜索' if is_zh else 'Search'
    skip_lbl = '跳到正文' if is_zh else 'Skip to content'

    json_ld = json.dumps({
        '@context': 'https://schema.org',
        '@type': 'SoftwareApplication',
        'name': cfg['name'],
        'applicationCategory': cfg.get('schema_category', 'DeveloperApplication'),
        'softwareVersion': cfg['_version'],
        'url': canon,
        'description': description,
        'license': f'{cfg["repo"]}/blob/main/LICENSE',
        'publisher': {
            '@type': 'Organization',
            '@id': 'https://xulang.org/#organization',
            'name': 'Xu Programming Language Organization',
            'url': 'https://xulang.org/',
        },
    }, ensure_ascii=False)

    cur_lang_js = json.dumps('zh' if is_zh else 'en')
    other_route_js = json.dumps(other_route)
    fouc_guard = (
        '<script>(function(){try{'
        'var sp=new URLSearchParams(location.search);'
        'var h=location.hostname||"";'
        'var dom=(h==="xulang.org"||h.endsWith(".xulang.org"))?"; Domain=.xulang.org; Secure":"";'
        'function setC(k,v){if(dom)document.cookie=k+"=; Max-Age=0; Path=/; SameSite=Lax";document.cookie=k+"="+encodeURIComponent(v)+"; Max-Age=31536000; Path=/; SameSite=Lax"+dom;}'
        'function getC(k){var m=(document.cookie||"").match(new RegExp("(?:^|;\\\\s*)"+k+"=([^;]+)"));return m?decodeURIComponent(m[1]):"";}'
        'var q=sp.get("theme");'
        'var ct=getC("xu-theme");'
        'var ls="";try{ls=localStorage.getItem("xu-theme")||"";}catch(_){}'
        'var t=(q==="light"||q==="dark")?q:(ct==="light"||ct==="dark")?ct:(ls==="light"||ls==="dark")?ls:"dark";'
        'document.documentElement.setAttribute("data-theme",t);'
        'if(q==="light"||q==="dark"){try{localStorage.setItem("xu-theme",q);}catch(_){}setC("xu-theme",q);}'
        'else if(ct==="light"||ct==="dark"){try{localStorage.setItem("xu-theme",ct);}catch(_){}}'
        'var ql=(sp.get("lang")||"").toLowerCase();'
        'var cl=(getC("xu-lang")||"").toLowerCase();'
        'var ll="";try{ll=(localStorage.getItem("xu-lang")||"").toLowerCase();}catch(_){}'
        'function normL(v){if(!v)return "";if(v.startsWith("zh"))return "zh";if(/^(en|ja|ko|es|fr|de|ru|pt-br)$/.test(v))return "en";return "";}'
        'var nl=normL(ql)||normL(cl)||normL(ll);'
        'if(normL(ql)){try{localStorage.setItem("xu-lang",normL(ql));}catch(_){}setC("xu-lang",normL(ql));}'
        'else if(normL(cl)){try{localStorage.setItem("xu-lang",normL(cl));}catch(_){}}'
        f'var cur={cur_lang_js},other={other_route_js},eq=normL(ql);'
        'if(eq){if(eq!==cur){location.replace(other+location.search+location.hash);return;}}'
        'else if((location.pathname==="/"||location.pathname==="/index.html")&&cur==="en"){'
        'if(nl==="zh"||(!nl&&/^zh(?:-cn|-hans|-tw|-hant)?$/i.test(navigator.language||""))){'
        'location.replace(other+location.search+location.hash);return;}}'
        '}catch(_){}})();</script>'
    )

    eco_menu = _render_eco_menu(ecosystem, cfg['id'], lang)
    footer = _render_footer(ecosystem, cfg, lang)
    og_img = f'{domain}/assets/og-card.png'
    html_lang = 'zh-CN' if is_zh else 'en'
    hub_home = 'https://xulang.org/zh/' if is_zh else 'https://xulang.org/'

    return f'''<!doctype html>
<html lang="{html_lang}" data-theme="dark" data-product="{escape(cfg['id'])}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="color-scheme" content="dark light">
  <meta name="theme-color" content="#09090b">
  <title>{escape(title)}</title>
  <meta name="description" content="{escape(description)}">
  <meta name="robots" content="index, follow, max-image-preview:large">
  <link rel="canonical" href="{escape(canon)}">
  <link rel="alternate" hreflang="en" href="{escape(en_url)}">
  <link rel="alternate" hreflang="zh-CN" href="{escape(zh_url)}">
  <link rel="alternate" hreflang="x-default" href="{escape(en_url)}">
  <link rel="alternate" type="text/markdown" href="/llms.txt" title="LLM Context">
  <link rel="icon" href="{escape(cfg.get('favicon_path', '/assets/favicon.svg'))}" type="image/svg+xml">
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="{escape(cfg['name'])}">
  <meta property="og:title" content="{escape(title)}">
  <meta property="og:description" content="{escape(description)}">
  <meta property="og:url" content="{escape(canon)}">
  <meta property="og:image" content="{escape(og_img)}">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{escape(title)}">
  <meta name="twitter:description" content="{escape(description)}">
  <meta name="twitter:image" content="{escape(og_img)}">
  <script type="application/ld+json">{json_ld}</script>
  {fouc_guard}
  <link rel="stylesheet" href="/assets/shell/tokens.css?v={escape(cfg.get('_shell_ver', '1'))}">
  <link rel="stylesheet" href="/assets/shell/shell.css?v={escape(cfg.get('_shell_ver', '1'))}">
  {extra_head}
  <script src="/assets/shell/shell.js?v={escape(cfg.get('_shell_ver', '1'))}" defer></script>
</head>
<body>
  <a class="skip-link" href="#main">{skip_lbl}</a>
  <header class="xu-topbar">
    <div class="xu-topbar-inner">
      <div class="xu-brand-cluster">
        <a class="xu-brand-home" href="{hub_home}" title="Xu Ecosystem">
          <img src="/assets/xu_classic.svg" width="28" height="28" alt="XU">
          <span>XU</span>
        </a>
        <span class="xu-brand-sep" aria-hidden="true">/</span>
        <div class="xu-eco-switcher">
          <button type="button" class="xu-eco-trigger" id="xu-eco-btn" aria-expanded="false" aria-controls="xu-eco-menu">
            <span class="xu-eco-dot" aria-hidden="true"></span>
            <span>{escape(cfg['name'])}</span>
            <span class="xu-eco-caret" aria-hidden="true">▾</span>
          </button>
          {eco_menu}
        </div>
      </div>
      <nav class="xu-nav" aria-label="Primary">{"".join(nav_links)}</nav>
      <div class="xu-controls">
        <button type="button" class="xu-ctl-btn" id="xu-search-btn" aria-label="{search_lbl}">
          <span>⌕</span><span class="xu-ctl-label">{search_lbl}</span><kbd>⌘K</kbd>
        </button>
        <a class="xu-ctl-btn" id="xu-lang-toggle" href="{escape(other_route)}?lang={other_lang}" data-lang="{other_lang}" hreflang="{"en" if other_lang == "en" else "zh-CN"}">{other_label}</a>
        <button type="button" class="xu-ctl-btn" id="xu-theme-toggle" aria-pressed="false">
          <span class="xu-theme-icon" aria-hidden="true">☾</span><span class="xu-ctl-label">{"深色" if is_zh else "Dark"}</span>
        </button>
        <a class="xu-ctl-btn" href="{escape(cfg['repo'])}" target="_blank" rel="noopener noreferrer" aria-label="GitHub">GitHub</a>
        <button type="button" class="xu-ctl-btn xu-mobile-btn" id="xu-mobile-toggle" aria-expanded="false" aria-controls="xu-mobile-drawer">☰</button>
      </div>
    </div>
  </header>
  <div class="xu-mobile-drawer" id="xu-mobile-drawer" hidden>
    <nav aria-label="Mobile navigation">{"".join(nav_links)}</nav>
  </div>
  <main class="xu-main" id="main" tabindex="-1">
    {main_html}
  </main>
  {footer}
  {extra_body}
</body>
</html>
'''


def _render_showcase(cfg: dict, lang: str) -> str:
    sc = cfg.get('showcase')
    if not isinstance(sc, dict):
        return ''
    is_zh = lang == 'zh'
    kind = sc.get('type', 'gallery')

    if kind == 'gallery':
        items = sc.get('items', [])
        if not items:
            return ''
        tabs_html: list[str] = []
        panels_html: list[str] = []
        for idx, item in enumerate(items):
            active = idx == 0
            tid = f'xu-sc-tab-{idx}'
            pid = f'xu-sc-panel-{idx}'
            tabs_html.append(
                f'<button type="button" class="xu-sc-tab" id="{tid}" role="tab" '
                f'aria-controls="{pid}" aria-selected="{"true" if active else "false"}" '
                f'tabindex="{"0" if active else "-1"}" data-tab-target="{pid}">'
                f'{escape(_loc(item["label"], lang))}</button>'
            )
            tags = ''.join(f'<span>{escape(str(t))}</span>' for t in item.get('tags', []))
            eager = 'eager' if active else 'lazy'
            hid = '' if active else ' hidden'
            panels_html.append(
                f'<div class="xu-sc-panel" id="{pid}" role="tabpanel" aria-labelledby="{tid}"{hid}>'
                '<div class="xu-showcase-stage">'
                f'<img src="{escape(item["image"])}" alt="{escape(_loc(item.get("alt", item["caption"]), lang))}" loading="{eager}" decoding="async">'
                '</div>'
                '<div class="xu-showcase-foot">'
                f'<p>{escape(_loc(item["caption"], lang))}</p>'
                f'<div class="xu-sc-pills">{tags}</div>'
                '</div>'
                '</div>'
            )
        title = escape(_loc(sc.get('title', cfg['name']), lang))
        return (
            '<section class="xu-showcase" data-xu-tabs aria-label="Product Showcase">'
            '<div class="xu-showcase-bar">'
            '<div class="xu-showcase-win">'
            '<span class="xu-win-dots" aria-hidden="true"><i></i><i></i><i></i></span>'
            f'<span class="xu-showcase-title">{title}</span>'
            '</div>'
            f'<div class="xu-sc-tabs" role="tablist">{"".join(tabs_html)}</div>'
            '</div>'
            f'{"".join(panels_html)}'
            '</section>'
        )

    if kind == 'media_bench':
        media_items = sc.get('media', [])
        bars = sc.get('bars', [])
        tabs_html = []
        panels_html = []
        for idx, item in enumerate(media_items):
            active = idx == 0
            tid = f'xu-mb-tab-{idx}'
            pid = f'xu-mb-panel-{idx}'
            tabs_html.append(
                f'<button type="button" class="xu-sc-tab" id="{tid}" role="tab" '
                f'aria-controls="{pid}" aria-selected="{"true" if active else "false"}" '
                f'tabindex="{"0" if active else "-1"}" data-tab-target="{pid}">'
                f'{escape(_loc(item["label"], lang))}</button>'
            )
            hid = '' if active else ' hidden'
            panels_html.append(
                f'<div class="xu-sc-panel" id="{pid}" role="tabpanel" aria-labelledby="{tid}"{hid}>'
                '<div class="xu-showcase-stage is-media">'
                f'<img src="{escape(item["image"])}" alt="{escape(_loc(item["caption"], lang))}" loading="{"eager" if active else "lazy"}" decoding="async">'
                '</div>'
                '<div class="xu-showcase-foot">'
                f'<p>{escape(_loc(item["caption"], lang))}</p>'
                f'<code class="xu-cmd-pill">{escape(item.get("cmd", ""))}</code>'
                '</div>'
                '</div>'
            )
        bar_rows: list[str] = []
        max_mult = max([float(b.get('mult', 1.0)) for b in bars] or [1.0])
        for b in bars:
            mult = float(b.get('mult', 1.0))
            pct = max(14.0, min(100.0, (mult / max_mult) * 100.0))
            bar_rows.append(
                '<div class="xu-bench-row">'
                f'<div class="xu-bench-meta"><span class="xu-bench-name">{escape(_loc(b["label"], lang))}</span>'
                f'<span class="xu-bench-time">{escape(str(b.get("detail", "")))}</span></div>'
                '<div class="xu-bench-track">'
                f'<div class="xu-bench-fill" style="width:{pct:.1f}%"></div>'
                f'<strong class="xu-bench-val">{escape(str(b.get("badge", f"{mult:.2f}×")))}</strong>'
                '</div>'
                '</div>'
            )
        bench_title = 'Apple M4 实测对比 FFmpeg 9.0.1' if is_zh else 'Apple M4 vs FFmpeg 9.0.1'
        bench_link = '/zh/benchmarks/' if is_zh else '/benchmarks/'
        bench_cta = '完整 34 项评测 →' if is_zh else 'All 34 Benchmarks →'
        return (
            '<section class="xu-showcase-bento">'
            '<div class="xu-showcase" data-xu-tabs>'
            '<div class="xu-showcase-bar">'
            f'<span class="xu-showcase-title">{escape(_loc(sc.get("media_title", "xum CLI Outputs"), lang))}</span>'
            f'<div class="xu-sc-tabs" role="tablist">{"".join(tabs_html)}</div>'
            '</div>'
            f'{"".join(panels_html)}'
            '</div>'
            '<div class="xu-bench-card">'
            '<div class="xu-bench-head">'
            f'<h3>{bench_title}</h3>'
            f'<a href="{bench_link}">{bench_cta}</a>'
            '</div>'
            f'<div class="xu-bench-bars">{"".join(bar_rows)}</div>'
            '</div>'
            '</section>'
        )

    if kind == 'os_visual':
        has_img = bool(sc.get('image'))
        t0_lbl = (
            ('1280×800 实机桌面' if is_zh else '1280×800 Live Desktop')
            if has_img else
            ('1280×800 桌面合成器' if is_zh else '1280×800 Desktop Compositor')
        )
        t1_lbl = '6 层内核 · 5 大硬件目标' if is_zh else '6-Layer Core · 5 Hardware Targets'
        targets_href = '/zh/targets/' if is_zh else '/targets/'
        targets_cta = '查看 5 架构验证矩阵 →' if is_zh else 'Hardware Verification Matrix →'
        title_txt = escape(_loc(sc.get('title', 'XUOS Studio · Freestanding #ui/widgets'), lang))
        if has_img:
            alt_txt = escape(_loc(sc.get('alt', title_txt), lang))
            desktop_panel = (
                '<div class="xu-sc-panel" id="xu-os-panel-0" role="tabpanel" aria-labelledby="xu-os-tab-0">'
                '<div class="xu-showcase-stage">'
                f'<img src="{escape(sc["image"])}" alt="{alt_txt}" loading="eager" decoding="async">'
                '</div>'
                '</div>'
            )
            bar_title = (
                '<div class="xu-showcase-win">'
                '<span class="xu-win-dots" aria-hidden="true"><i></i><i></i><i></i></span>'
                f'<span class="xu-showcase-title">{title_txt}</span>'
                '</div>'
            )
        else:
            daemons = ['XuHerald', 'Display', 'Net', 'XuXunpD', 'Pkg', 'Audio', 'Lifecycle', 'Power', 'Portal']
            daemon_pills = ''.join(f'<span>{escape(d)}</span>' for d in daemons)
            desktop_panel = (
                '<div class="xu-sc-panel" id="xu-os-panel-0" role="tabpanel" aria-labelledby="xu-os-tab-0">'
                '<div class="xu-os-desktop">'
                '<div class="xu-os-menubar">'
                '<div class="xu-os-menu-left"><span class="xu-os-dot"></span><strong>XUOS Studio</strong><span>System</span><span>Shell</span><span>Drivers</span></div>'
                '<span class="xu-os-status">XuHerald · 9/9 Daemons OK</span>'
                '</div>'
                '<div class="xu-os-windows">'
                '<div class="xu-os-win">'
                '<div class="xu-os-win-head"><span class="xu-win-dots" aria-hidden="true"><i></i><i></i><i></i></span><span>XuPrompt · uart0</span></div>'
                '<pre class="xu-os-term"><code>'
                '<span class="t-cmd">$ xucore --boot-info</span>\n'
                'kernel   XuCore 6-layer DAG (Zero-GC)\n'
                'caps     HandleTable · Vmo · XuRing SQPOLL\n'
                'crypto   XuXunpD (X25519 + ML-KEM-768)\n'
                'bridges  Static ELF64 · Mach-O · PE32+ .sys\n'
                '<span class="t-ok">ready    5 targets compiled &amp; QEMU verified</span>'
                '</code></pre>'
                '</div>'
                '<div class="xu-os-win">'
                '<div class="xu-os-win-head"><span>XuScope · Capabilities &amp; Surfaces</span></div>'
                '<div class="xu-os-meters">'
                '<div class="xu-os-meter"><div><span>DriverHost Surfaces</span><strong>1280×800</strong></div><i><b style="width:84%"></b></i></div>'
                '<div class="xu-os-meter"><div><span>XuRing Zero-Copy IPC</span><strong>SQPOLL</strong></div><i><b style="width:92%"></b></i></div>'
                '<div class="xu-os-meter"><div><span>Signed .xex Binaries</span><strong>SHA-256</strong></div><i><b style="width:76%"></b></i></div>'
                '</div>'
                '<div class="xu-os-daemons">' + daemon_pills + '</div>'
                '</div>'
                '</div>'
                '</div>'
                '</div>'
            )
            bar_title = f'<span class="xu-showcase-title">{title_txt}</span>'
        arch_panel = (
            '<div class="xu-sc-panel" id="xu-os-panel-1" role="tabpanel" aria-labelledby="xu-os-tab-1" hidden>'
            '<div class="xu-os-arch">'
            '<div class="xu-arch-tier">'
            '<strong>' + ('Ring 3 用户态治理与跨系统桥' if is_zh else 'Ring 3 Daemons & Foreign Bridges') + '</strong>'
            '<span>XuHerald · XuXunpD · XuDisplayD · Linux ELF64 · macOS Mach-O · Windows PE32+</span>'
            '</div>'
            '<div class="xu-arch-arrow" aria-hidden="true">↓ HandleTable · XuChannel · SQPOLL XuRing ↓</div>'
            '<div class="xu-arch-tier is-core">'
            '<strong>' + ('XuCore 6 层无环能力微内核 (Zero GC)' if is_zh else 'XuCore 6-Layer Acyclic Microkernel (Zero GC)') + '</strong>'
            '<span>Capability Rights · Vmo · WaitSet · DmaFence · XuDF / libxudf DriverHost</span>'
            '</div>'
            '<div class="xu-arch-arrow" aria-hidden="true">↓ Hardware Isolation &amp; Boot Targets ↓</div>'
            '<div class="xu-arch-targets">'
            '<div><strong>x86_64</strong><span>CR3 · W^X · PKU</span></div>'
            '<div><strong>AArch64</strong><span>TTBR0/1 · SMMUv3</span></div>'
            '<div><strong>ESP32-P4</strong><span>Dual RISC-V · PMP</span></div>'
            '<div><strong>RV32</strong><span>RV32IMAC · PMP</span></div>'
            '<div><strong>Cortex-M4</strong><span>ARMv7E-M · MPU</span></div>'
            '</div>'
            '</div>'
            '</div>'
        )
        foot_txt = escape(_loc(
            sc['caption'], lang
        )) if sc.get('caption') else (
            '单套纯 Xu 代码库覆盖桌面合成器到裸机微控制器' if is_zh else 'Single pure-Xu codebase from desktop compositor to bare-metal MCUs'
        )
        return (
            '<section class="xu-showcase" data-xu-tabs aria-label="XUOS Visual Preview">'
            '<div class="xu-showcase-bar">'
            f'{bar_title}'
            '<div class="xu-sc-tabs" role="tablist">'
            f'<button type="button" class="xu-sc-tab" id="xu-os-tab-0" role="tab" aria-controls="xu-os-panel-0" aria-selected="true" tabindex="0" data-tab-target="xu-os-panel-0">{t0_lbl}</button>'
            f'<button type="button" class="xu-sc-tab" id="xu-os-tab-1" role="tab" aria-controls="xu-os-panel-1" aria-selected="false" tabindex="-1" data-tab-target="xu-os-panel-1">{t1_lbl}</button>'
            '</div>'
            '</div>'
            f'{desktop_panel}{arch_panel}'
            '<div class="xu-showcase-foot">'
            f'<p>{foot_txt}</p>'
            f'<a class="xu-sc-link" href="{targets_href}">{targets_cta}</a>'
            '</div>'
            '</section>'
        )

    if kind == 'xun_compare':
        cases = sc.get('cases', [])
        if not cases:
            return ''
        tabs_html = []
        panels_html = []
        play_href = '/zh/playground/' if is_zh else '/playground/'
        play_cta = '打开 XUN 在线校验器 →' if is_zh else 'Open Live Validator →'
        for idx, case in enumerate(cases):
            active = idx == 0
            tid = f'xu-xc-tab-{idx}'
            pid = f'xu-xc-panel-{idx}'
            tabs_html.append(
                f'<button type="button" class="xu-sc-tab" id="{tid}" role="tab" '
                f'aria-controls="{pid}" aria-selected="{"true" if active else "false"}" '
                f'tabindex="{"0" if active else "-1"}" data-tab-target="{pid}">'
                f'{escape(_loc(case["label"], lang))}</button>'
            )
            hid = '' if active else ' hidden'
            panels_html.append(
                f'<div class="xu-sc-panel" id="{pid}" role="tabpanel" aria-labelledby="{tid}"{hid}>'
                '<div class="xu-compare-grid">'
                '<div class="xu-compare-pane is-bad">'
                '<div class="xu-compare-head"><span>YAML</span><span class="xu-pill is-warn">' + escape(_loc(case['yaml_badge'], lang)) + '</span></div>'
                f'<pre><code>{escape(case["yaml_code"])}</code></pre>'
                f'<div class="xu-compare-out"><span>{"解析结果" if is_zh else "Parsed"}:</span> <code>{escape(_loc(case["yaml_out"], lang))}</code></div>'
                '</div>'
                '<div class="xu-compare-pane is-good">'
                '<div class="xu-compare-head"><span>XUN (.xun)</span><span class="xu-pill is-ok">' + escape(_loc(case['xun_badge'], lang)) + '</span></div>'
                f'<pre><code>{escape(case["xun_code"])}</code></pre>'
                f'<div class="xu-compare-out"><span>{"解析结果" if is_zh else "Parsed"}:</span> <code>{escape(_loc(case["xun_out"], lang))}</code></div>'
                '</div>'
                '</div>'
                '</div>'
            )
        return (
            '<section class="xu-showcase" data-xu-tabs aria-label="XUN vs YAML Comparison">'
            '<div class="xu-showcase-bar">'
            f'<span class="xu-showcase-title">{"一目了然：为什么需要 XUN" if is_zh else "At a Glance: XUN vs YAML"}</span>'
            f'<div class="xu-sc-tabs" role="tablist">{"".join(tabs_html)}</div>'
            '</div>'
            f'{"".join(panels_html)}'
            '<div class="xu-showcase-foot">'
            f'<p>{"20 个显式 !tag 标签 · 7 种语言官方一致实现" if is_zh else "20 explicit !tags · 7 conformant official SDKs"}</p>'
            f'<a class="xu-sc-link" href="{play_href}">{play_cta}</a>'
            '</div>'
            '</section>'
        )

    return ''


def _render_home_body(cfg: dict, lang: str) -> str:
    is_zh = lang == 'zh'
    ver = cfg['_version']
    sdk = cfg['_xu_sdk']
    mark = cfg.get('mark_path', '/assets/xu_classic.svg')
    eyebrow = _loc(cfg['eyebrow'], lang).replace('{{version}}', ver).replace('{{xu_sdk}}', sdk)
    headline_html = _loc(cfg['headline_html'], lang)
    lead = _loc(cfg['tagline'], lang)

    ctas: list[str] = []
    for idx, cta in enumerate(cfg.get('ctas', [])):
        href = cta['href']
        if href.startswith('/') and is_zh:
            href = '/zh' + ('' if href == '/' else href)
        cls = 'xu-btn primary' if idx == 0 else 'xu-btn'
        ext = ' target="_blank" rel="noopener noreferrer"' if href.startswith(('http://', 'https://')) and 'xulang.org' not in href else ''
        ctas.append(f'<a class="{cls}" href="{escape(href)}"{ext}>{escape(_loc(cta["label"], lang))}</a>')

    showcase_html = _render_showcase(cfg, lang)

    stats_html = ''
    if cfg.get('metrics'):
        items = ''.join(
            f'<div class="xu-stat"><strong>{escape(m["value"])}</strong><span>{escape(_loc(m["label"], lang))}</span></div>'
            for m in cfg['metrics']
        )
        stats_html = f'<section class="xu-stats">{items}</section>'

    cards_html = ''
    if cfg.get('cards'):
        cards = []
        raw_cards = cfg['cards']
        cols = 2 if len(raw_cards) in (2, 4) else 3
        for c in raw_cards:
            href = c.get('href', '')
            if href and href.startswith('/') and is_zh:
                href = '/zh' + ('' if href == '/' else href)
            tag_open = f'<a class="xu-card" href="{escape(href)}">' if href else '<article class="xu-card">'
            tag_close = '</a>' if href else '</article>'
            tags = ''
            if c.get('tags'):
                tags = '<div class="xu-card-tags">' + ''.join(f'<span>{escape(str(t))}</span>' for t in c['tags']) + '</div>'
            cards.append(
                f'{tag_open}'
                f'<span class="xu-card-kicker">{escape(_loc(c["kicker"], lang))}</span>'
                f'<strong>{escape(_loc(c["title"], lang))}</strong>'
                f'<p>{_loc(c["body_html"], lang)}</p>'
                f'{tags}'
                f'{tag_close}'
            )
        title = '核心能力' if is_zh else 'Core Capabilities'
        cards_html = f'<h2 class="xu-section-title">{title}</h2><section class="xu-cards" data-cols="{cols}">{"".join(cards)}</section>'

    panel_html = ''
    if cfg.get('quickstart'):
        qs = cfg['quickstart']
        code_html = highlight_code('\n'.join(qs['lines']), qs.get('lang', 'sh'))
        link_href = qs.get('link', cfg['repo'])
        if link_href.startswith('/') and is_zh:
            link_href = '/zh' + ('' if link_href == '/' else link_href)
        panel_html = (
            '<section class="xu-panel">'
            '<div class="xu-panel-head">'
            f'<span>{escape(_loc(qs["title"], lang))}</span>'
            f'<a href="{escape(link_href)}">{escape(_loc(qs["link_label"], lang))}</a>'
            '</div>'
            f'<pre><code>{code_html}</code></pre>'
            '</section>'
        )

    bridge_html = ''
    if cfg.get('bridge'):
        b = cfg['bridge']
        b_href = _loc(b['href'], lang)
        bridge_html = (
            '<section class="xu-bridge">'
            f'<div><h3>{escape(_loc(b["title"], lang))}</h3><p>{escape(_loc(b["body"], lang))}</p></div>'
            f'<a class="xu-btn" href="{escape(b_href)}">{escape(_loc(b["cta"], lang))} →</a>'
            '</section>'
        )

    return (
        '<div class="xu-container">'
        '<section class="xu-hero">'
        f'<img class="xu-hero-mark" src="{escape(mark)}" width="68" height="68" alt="{escape(cfg["name"])}">'
        f'<span class="xu-hero-eyebrow">{escape(eyebrow)}</span>'
        f'<h1>{headline_html}</h1>'
        f'<p class="xu-hero-lead">{escape(lead)}</p>'
        f'<div class="xu-cta-row">{"".join(ctas)}</div>'
        '</section>'
        f'{showcase_html}{stats_html}{cards_html}{panel_html}{bridge_html}'
        '</div>'
    )


def _render_doc_page(
    cfg: dict,
    lang: str,
    slug: str,
    title: str,
    body_html: str,
    toc: list[tuple[int, str, str]],
    doc_entries: list[dict],
    source_path: str,
) -> str:
    is_zh = lang == 'zh'
    prefix = '/zh' if is_zh else ''
    side_links = [f'<a href="{prefix}/docs/"{" aria-current=\"page\"" if slug == "" else ""}>{"文档总览" if is_zh else "Documentation"}</a>']
    cur_idx = -1
    for idx, d in enumerate(doc_entries):
        d_href = f'{prefix}/docs/{d["slug"]}/'
        active = ' aria-current="page"' if d['slug'] == slug else ''
        if d['slug'] == slug:
            cur_idx = idx
        side_links.append(f'<a href="{d_href}"{active}>{escape(_loc(d["title"], lang))}</a>')

    toc_html = ''
    if len(toc) >= 2:
        toc_links = ''.join(
            f'<a class="toc-l{lvl}" href="#{escape(hid)}">{escape(txt)}</a>'
            for lvl, hid, txt in toc
        )
        toc_html = (
            '<aside class="xu-doc-toc">'
            f'<p class="xu-doc-toc-title">{"本页目录" if is_zh else "On this page"}</p>'
            f'{toc_links}'
            '</aside>'
        )

    pager = ''
    if cur_idx >= 0:
        prev_link = ''
        next_link = ''
        if cur_idx > 0:
            p = doc_entries[cur_idx - 1]
            prev_link = f'<a href="{prefix}/docs/{p["slug"]}/">← {escape(_loc(p["title"], lang))}</a>'
        if cur_idx + 1 < len(doc_entries):
            nx = doc_entries[cur_idx + 1]
            next_link = f'<a href="{prefix}/docs/{nx["slug"]}/">{escape(_loc(nx["title"], lang))} →</a>'
        if prev_link or next_link:
            pager = f'<div class="xu-doc-pager"><div>{prev_link}</div><div>{next_link}</div></div>'

    gh_src = f'{cfg["repo"].rstrip("/")}/blob/main/{source_path}' if source_path else cfg['repo']
    meta = (
        '<div class="xu-doc-meta">'
        f'<span>{escape(cfg["name"])} v{escape(cfg["_version"])}</span>'
        f'<a href="{escape(gh_src)}" target="_blank" rel="noopener noreferrer">{"在 GitHub 查看原文 ↗" if is_zh else "View source on GitHub ↗"}</a>'
        '</div>'
    )
    shell_cls = 'xu-doc-shell' if toc_html else 'xu-doc-shell no-toc'
    return (
        f'<div class="{shell_cls}">'
        '<aside class="xu-doc-side">'
        f'<p class="xu-doc-side-title">{escape(cfg["name"])} Docs</p>'
        f'{"".join(side_links)}'
        '</aside>'
        f'<article class="xu-prose">{meta}{body_html}{pager}</article>'
        f'{toc_html}'
        '</div>'
    )


class _LinkChecker(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.links: list[str] = []

    def handle_starttag(self, tag: str, attrs) -> None:
        for k, v in attrs:
            if k in ('href', 'src') and v:
                self.links.append(v)


def _check_dist(output: Path) -> None:
    errors: list[str] = []
    for page in sorted(output.rglob('*.html')):
        text = page.read_text(encoding='utf-8')
        if '{{' in text and '}}' in text:
            # Allow JS template strings only inside <script> if any, reject unresolved {{version}}
            if re.search(r'\{\{(?:version|xu_sdk)\}\}', text):
                errors.append(f'{page.relative_to(output)}: unresolved template placeholder')
        parser = _LinkChecker()
        parser.feed(text)
        for val in parser.links:
            u = urlsplit(val)
            if u.scheme or u.netloc or not u.path:
                continue
            p = unquote(u.path)
            target = (output / p.lstrip('/')) if p.startswith('/') else (page.parent / p)
            if target.is_dir():
                target = target / 'index.html'
            if not target.is_file() or not target.resolve().is_relative_to(output.resolve()):
                errors.append(f'{page.relative_to(output)}: broken local link {val}')
    og = output / 'assets/og-card.png'
    if not og.is_file() or og.read_bytes()[:8] != b'\x89PNG\r\n\x1a\n':
        errors.append('assets/og-card.png is missing or invalid PNG')
    if errors:
        raise ValueError('Site verification failed:\n' + '\n'.join(sorted(set(errors))))


def _write_page(output: Path, route: str, html: str) -> None:
    rel = route.strip('/')
    target = (output / 'index.html') if not rel else (output / rel / 'index.html')
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(html, encoding='utf-8')


def build_site(
    repo_root: Path,
    output: Path,
    ecosystem_path: Path = DEFAULT_ECOSYSTEM,
    shell_dir: Path = DEFAULT_SHELL_DIR,
) -> dict:
    site_dir = repo_root / 'site'
    cfg = json.loads((site_dir / 'site.json').read_text(encoding='utf-8'))
    ecosystem = json.loads(ecosystem_path.read_text(encoding='utf-8'))
    version, xu_sdk = detect_versions(repo_root, cfg)
    cfg['_version'] = version
    cfg['_xu_sdk'] = xu_sdk

    if output.exists():
        shutil.rmtree(output)
    output.mkdir(parents=True, exist_ok=True)

    # Copy shared shell and site assets
    shutil.copytree(shell_dir, output / 'assets/shell')
    shell_hash = hashlib.sha256()
    for fname in ('tokens.css', 'shell.css', 'shell.js'):
        fp = shell_dir / fname
        if fp.is_file():
            shell_hash.update(fname.encode())
            shell_hash.update(fp.read_bytes())
    cfg['_shell_ver'] = shell_hash.hexdigest()[:12]
    assets_dst = output / 'assets'
    if (site_dir / 'assets').is_dir():
        for item in (site_dir / 'assets').iterdir():
            if item.is_file():
                shutil.copy2(item, assets_dst / item.name)
    if not (assets_dst / 'xu_classic.svg').is_file() and DEFAULT_XU_MARK.is_file():
        shutil.copy2(DEFAULT_XU_MARK, assets_dst / 'xu_classic.svg')
    if not (assets_dst / 'favicon.svg').is_file():
        shutil.copy2(assets_dst / 'xu_classic.svg', assets_dst / 'favicon.svg')

    # Generate 1200x630 PNG OG card
    render_og_card(
        assets_dst / 'og-card.png',
        cfg['name'],
        _loc(cfg['tagline'], 'en'),
        cfg['domain'].removeprefix('https://'),
        cfg.get('accent_dark', '#fb7185'),
        cfg.get('og_badges', []),
    )

    doc_entries = cfg.get('docs', [])
    repo_blob_base = f'{cfg["repo"].rstrip("/")}/blob/main'
    link_map_en: dict[str, str] = {}
    link_map_zh: dict[str, str] = {}
    for d in doc_entries:
        src = d['source']
        src_zh = d.get('source_zh')
        link_map_en[src] = f'/docs/{d["slug"]}/'
        link_map_en[Path(src).name] = f'/docs/{d["slug"]}/'
        link_map_zh[src] = f'/zh/docs/{d["slug"]}/'
        link_map_zh[Path(src).name] = f'/zh/docs/{d["slug"]}/'
        if src_zh:
            link_map_en[src_zh] = f'/docs/{d["slug"]}/'
            link_map_en[Path(src_zh).name] = f'/docs/{d["slug"]}/'
            link_map_zh[src_zh] = f'/zh/docs/{d["slug"]}/'
            link_map_zh[Path(src_zh).name] = f'/zh/docs/{d["slug"]}/'
    for pg in cfg.get('pages', []):
        pg_src = pg.get('source')
        pg_zh = pg.get('source_zh')
        pg_slug = str(pg.get('slug', '')).strip('/')
        if pg_src and pg_slug:
            link_map_en[pg_src] = f'/{pg_slug}/'
            link_map_en[Path(pg_src).name] = f'/{pg_slug}/'
            link_map_zh[pg_src] = f'/zh/{pg_slug}/'
            link_map_zh[Path(pg_src).name] = f'/zh/{pg_slug}/'
        if pg_zh and pg_slug:
            link_map_en[pg_zh] = f'/{pg_slug}/'
            link_map_en[Path(pg_zh).name] = f'/{pg_slug}/'
            link_map_zh[pg_zh] = f'/zh/{pg_slug}/'
            link_map_zh[Path(pg_zh).name] = f'/zh/{pg_slug}/'

    routes: list[str] = []
    search_entries: dict[str, list[dict[str, str]]] = {'en': [], 'zh': []}

    # 1. Home pages (/ and /zh/)
    for lang, route, other_route in (('en', '/', '/zh/'), ('zh', '/zh/', '/')):
        page_title = f'{cfg["name"]} — {_loc(cfg["short_title"], lang)}'
        desc = _loc(cfg['tagline'], lang)
        html = _render_shell(cfg, ecosystem, lang, route, page_title, desc, _render_home_body(cfg, lang), other_route)
        _write_page(output, route, html)
        routes.append(route)
        search_entries[lang].append({
            'title': cfg['name'],
            'category': 'doc',
            'desc': desc,
            'href': route,
        })

    # 2. Docs Hub (/docs/ and /zh/docs/) + individual Markdown docs
    if doc_entries:
        for lang, prefix, other_prefix in (('en', '/docs/', '/zh/docs/'), ('zh', '/zh/docs/', '/docs/')):
            cards_list = ''.join(
                f'<a class="xu-card" href="{prefix}{d["slug"]}/">'
                f'<span class="xu-card-kicker">{escape(_loc(d.get("group", "DOC"), lang))}</span>'
                f'<strong>{escape(_loc(d["title"], lang))}</strong>'
                f'<p>{escape(_loc(d.get("summary", ""), lang))}</p>'
                '</a>'
                for d in doc_entries
            )
            hub_body = (
                f'<h1>{escape(cfg["name"])} {"文档中心" if lang == "zh" else "Documentation"}</h1>'
                f'<p>{escape(_loc(cfg["tagline"], lang))}</p>'
                f'<div class="xu-cards">{cards_list}</div>'
            )
            doc_html = _render_doc_page(cfg, lang, '', f'{cfg["name"]} Docs', hub_body, [], doc_entries, '')
            html = _render_shell(
                cfg, ecosystem, lang, prefix,
                f'Docs — {cfg["name"]}', _loc(cfg['tagline'], lang), doc_html, other_prefix
            )
            _write_page(output, prefix, html)
            routes.append(prefix)

        for d in doc_entries:
            src_path = repo_root / d['source']
            if not src_path.is_file():
                raise FileNotFoundError(f'Missing doc source: {src_path}')
            raw_md = src_path.read_text(encoding='utf-8')
            for lang, prefix, other_prefix, lmap in (
                ('en', '/docs/', '/zh/docs/', link_map_en),
                ('zh', '/zh/docs/', '/docs/', link_map_zh),
            ):
                src_lang = d.get(f'source_{lang}', d['source'])
                md_path = repo_root / src_lang
                md_text = md_path.read_text(encoding='utf-8') if md_path.is_file() else raw_md
                _, body_html, toc = render_markdown(md_text, lmap, repo_blob_base)
                route = f'{prefix}{d["slug"]}/'
                other_route = f'{other_prefix}{d["slug"]}/'
                doc_html = _render_doc_page(cfg, lang, d['slug'], _loc(d['title'], lang), body_html, toc, doc_entries, src_lang)
                title = f'{_loc(d["title"], lang)} — {cfg["name"]}'
                desc = _loc(d.get('summary', cfg['tagline']), lang)
                _write_page(output, route, _render_shell(cfg, ecosystem, lang, route, title, desc, doc_html, other_route))
                routes.append(route)
                search_entries[lang].append({
                    'title': _loc(d['title'], lang),
                    'category': 'doc',
                    'desc': _loc(d.get('summary', ''), lang) or f'{cfg["name"]} Docs',
                    'href': route,
                })

    # 3. Custom pages (e.g., benchmarks, mcp, targets, sdks, playground)
    for page in cfg.get('pages', []):
        slug = page['slug'].strip('/')
        for lang, prefix, other_prefix in (('en', '/', '/zh/'), ('zh', '/zh/', '/')):
            route = f'{prefix}{slug}/'
            other_route = f'{other_prefix}{slug}/'
            extra_body = ''
            extra_head = ''
            if page.get('source'):
                md_src = page.get(f'source_{lang}', page['source'])
                md_path = repo_root / md_src
                _, md_html, toc = render_markdown(md_path.read_text(encoding='utf-8'), link_map_zh if lang == 'zh' else link_map_en, repo_blob_base)
                inner = f'<div class="xu-container"><article class="xu-prose">{md_html}</article></div>'
            elif page.get('playground') == 'xun':
                # Copy browser-bundled xun parser
                js_src = repo_root / 'javascript/src'
                js_dst = output / 'assets/xun-js'
                if js_src.is_dir() and not js_dst.exists():
                    shutil.copytree(js_src, js_dst)
                inner, extra_body = _render_xun_playground(lang)
            else:
                inner = f'<div class="xu-container">{_loc(page.get("html", ""), lang)}</div>'
            title = f'{_loc(page["title"], lang)} — {cfg["name"]}'
            desc = _loc(page.get('summary', cfg['tagline']), lang)
            _write_page(output, route, _render_shell(cfg, ecosystem, lang, route, title, desc, inner, other_route, extra_head, extra_body))
            routes.append(route)
            search_entries[lang].append({
                'title': _loc(page['title'], lang),
                'category': 'doc',
                'desc': desc,
                'href': route,
            })

    # 4. 404.html
    body_404 = (
        '<div class="xu-container" style="text-align:center;padding:72px 20px">'
        '<h1>404 · Page Not Found</h1>'
        '<p class="xu-hero-lead">The page you requested does not exist on this site.</p>'
        '<div class="xu-cta-row">'
        '<a class="xu-btn primary" href="/?lang=en">English Home</a>'
        '<a class="xu-btn" href="/zh/?lang=zh">中文首页</a>'
        '<a class="xu-btn" href="https://xulang.org/">xulang.org</a>'
        '</div></div>'
    )
    (output / '404.html').write_text(
        _render_shell(cfg, ecosystem, 'en', '/404.html', f'404 — {cfg["name"]}', 'Page not found', body_404, '/zh/'),
        encoding='utf-8',
    )

    # 5. Machine-readable ecosystem, search, SEO, GEO, and Cloudflare Pages files
    domain = cfg['domain'].rstrip('/')
    manifest = {
        'schema': 'xulang.site-manifest/v1',
        'id': cfg['id'],
        'name': cfg['name'],
        'domain': domain,
        'repo': cfg['repo'],
        'version': version,
        'xu_sdk': xu_sdk,
        'status': cfg.get('status', 'active'),
        'category': cfg.get('category', 'engine'),
        'locales': ['en', 'zh'],
        'tagline': cfg['tagline'],
        'metrics': cfg.get('metrics', []),
        'sitemap': f'{domain}/sitemap.xml',
        'llms_txt': f'{domain}/llms.txt',
        'search_index': {
            'en': f'{domain}/search-index-en.json',
            'zh': f'{domain}/search-index-zh.json',
        },
    }
    (output / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    for lang in ('en', 'zh'):
        (output / f'search-index-{lang}.json').write_text(
            json.dumps(search_entries[lang], ensure_ascii=False, separators=(',', ':')),
            encoding='utf-8',
        )

    # sitemap.xml
    sm_entries: list[str] = []
    for route in sorted(set(routes)):
        en_r = route.removeprefix('/zh') or '/'
        zh_r = '/zh' + ('' if en_r == '/' else en_r)
        prio = '1.0' if route in ('/', '/zh/') else ('0.9' if route in ('/docs/', '/zh/docs/') else '0.8')
        sm_entries.append(
            '  <url>\n'
            f'    <loc>{escape(domain + route)}</loc>\n'
            f'    <priority>{prio}</priority>\n'
            f'    <xhtml:link rel="alternate" hreflang="en" href="{escape(domain + en_r)}"/>\n'
            f'    <xhtml:link rel="alternate" hreflang="zh-CN" href="{escape(domain + zh_r)}"/>\n'
            f'    <xhtml:link rel="alternate" hreflang="x-default" href="{escape(domain + en_r)}"/>\n'
            '  </url>'
        )
    (output / 'sitemap.xml').write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"\n'
        '        xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
        + '\n'.join(sm_entries) + '\n</urlset>\n',
        encoding='utf-8',
    )

    # robots.txt (Xu Commercial License 1.0 Section 3 opt-out)
    ai_crawlers = (
        'GPTBot', 'ClaudeBot', 'Claude-Web', 'Claude-User', 'Claude-SearchBot',
        'anthropic-ai', 'Google-Extended', 'CCBot', 'Bytespider',
        'Applebot-Extended', 'meta-externalagent', 'Amazonbot',
    )
    ai_rules = '\n\n'.join(f'User-agent: {bot}\nDisallow: /' for bot in ai_crawlers)
    (output / 'robots.txt').write_text(
        f'# robots.txt for {domain}\n'
        '# Under Xu Commercial License 1.0, unauthorized AI/ML training, scraping for\n'
        '# dataset creation, and automated data mining are prohibited without prior\n'
        '# written commercial authorization (EU Directive 2019/790 Art. 4(3) opt-out).\n'
        'User-agent: *\nAllow: /\n\n'
        '# Disallow unauthorized AI/ML training and automated data-mining crawlers\n'
        '# (Xu Commercial License 1.0 Section 3)\n'
        f'{ai_rules}\n\n'
        f'Sitemap: {domain}/sitemap.xml\n# llms.txt: {domain}/llms.txt\n',
        encoding='utf-8',
    )

    # llms.txt
    llms_lines = [
        f'# {cfg["name"]}',
        '',
        f'> {_loc(cfg["tagline"], "en")}',
        '',
        f'- Website: {domain}/',
        f'- Chinese Site: {domain}/zh/',
        f'- Repository: {cfg["repo"]}',
        f'- Version: {version} (Xu SDK {xu_sdk})',
        '- Parent Ecosystem: https://xulang.org/ (LLM index: https://xulang.org/llms.txt)',
        '',
        '## Documentation & Pages',
        '',
    ]
    for d in doc_entries:
        llms_lines.append(f'- {_loc(d["title"], "en")}: {domain}/docs/{d["slug"]}/')
    for p in cfg.get('pages', []):
        llms_lines.append(f'- {_loc(p["title"], "en")}: {domain}/{p["slug"].strip("/")}/')
    if cfg.get('quickstart'):
        llms_lines.extend(['', '## Quickstart', '', '```' + cfg['quickstart'].get('lang', 'sh')])
        llms_lines.extend(cfg['quickstart']['lines'])
        llms_lines.append('```')
    (output / 'llms.txt').write_text('\n'.join(llms_lines) + '\n', encoding='utf-8')

    # Cloudflare Pages _headers & _redirects
    (output / '_headers').write_text(
        '/*\n'
        '  X-Content-Type-Options: nosniff\n'
        '  Referrer-Policy: strict-origin-when-cross-origin\n'
        '  X-Frame-Options: SAMEORIGIN\n\n'
        '/manifest.json\n'
        '  Access-Control-Allow-Origin: *\n'
        '  Cache-Control: public, max-age=300\n\n'
        '/search-index-*.json\n'
        '  Access-Control-Allow-Origin: *\n'
        '  Cache-Control: public, max-age=300\n\n'
        '/assets/*\n'
        '  Cache-Control: public, max-age=3600\n',
        encoding='utf-8',
    )
    (output / '_redirects').write_text(
        '/en / 301\n/en/* /:splat 301\n/zh-CN /zh/ 301\n/zh-CN/* /zh/:splat 301\n',
        encoding='utf-8',
    )

    _check_dist(output)
    return {'id': cfg['id'], 'version': version, 'pages': len(set(routes))}


def _render_xun_playground(lang: str) -> tuple[str, str]:
    is_zh = lang == 'zh'
    title = 'XUN 在线验证与 JSON 转换器' if is_zh else 'XUN Live Validator & JSON Converter'
    sub = (
        '基于官方 xun JavaScript 解析器在浏览器本地实时解析 .xun，校验缩进/!tag 语法与错误码并导出类型化 JSON。'
        if is_zh else
        'Runs the official xun JavaScript parser directly in your browser to validate indentation, !tag types, error codes, and JSON output.'
    )
    sample = (
        'server:\n'
        '  host: localhost\n'
        '  port: !n 8080\n'
        '  bind: !ip ::1\n'
        '  tls:\n'
        '    cert: /etc/ssl/cert.pem\n'
        '    mode: !o 755\n'
        '\n'
        'version: !ver 3.10\n'
        'country: NO\n'
        'timeout: !du 30s\n'
        'limit: !sz 10MiB\n'
        'color: !xb FF00AA\n'
        'tags:\n'
        '  - systems\n'
        '  - zero-coercion\n'
    )
    html = (
        f'<div class="xu-container"><h1>{title}</h1>'
        f'<p class="xu-hero-lead" style="margin:0 0 18px;max-width:none;">{sub}</p>'
        '<div class="xun-play-grid">'
        '<div class="xun-play-box">'
        '<div class="xun-play-bar"><strong>config.xun</strong>'
        '<div style="display:flex;gap:6px;">'
        '<button type="button" class="xu-ctl-btn" data-xun-preset="basic">Config</button>'
        '<button type="button" class="xu-ctl-btn" data-xun-preset="inline">RFC-0002</button>'
        '<button type="button" class="xu-ctl-btn" data-xun-preset="err">Error Demo</button>'
        '</div></div>'
        f'<textarea id="xun-play-input" spellcheck="false" aria-label="XUN input">{escape(sample)}</textarea>'
        '</div>'
        '<div class="xun-play-box">'
        '<div class="xun-play-bar"><strong id="xun-play-status">Parsing…</strong>'
        '<span class="xu-hero-eyebrow" id="xun-play-badge">xun-js</span></div>'
        '<pre id="xun-play-output"></pre>'
        '</div></div></div>'
    )
    script = '''<script type="module">
import { parse, XunError } from '/assets/xun-js/xun.js';
const PRESETS = {
  basic: `server:\\n  host: localhost\\n  port: !n 8080\\n  bind: !ip ::1\\nversion: !ver 3.10\\ncountry: NO\\ntimeout: !du 30s\\nlimit: !sz 10MiB\\ncolor: !xb FF00AA\\n`,
  inline: `service: xu-gateway\\nendpoints:\\n  - { host: api.xulang.org, port: !n 443, tls: !b true }\\n  - { host: os.xulang.org, port: !n 443, tls: !b true }\\nend\\n`,
  err: `bad_tab:\\n\\tport: !n 80\\n`
};
const input = document.getElementById('xun-play-input');
const output = document.getElementById('xun-play-output');
const statusEl = document.getElementById('xun-play-status');
const badgeEl = document.getElementById('xun-play-badge');
function evaluate() {
  try {
    const doc = parse(input.value);
    const json = JSON.stringify(doc, (k, v) => (typeof v === 'bigint' ? v.toString() : v instanceof Uint8Array ? Array.from(v) : v), 2);
    output.textContent = json;
    statusEl.textContent = 'Valid XUN';
    badgeEl.textContent = 'OK';
  } catch (err) {
    statusEl.textContent = err instanceof XunError && err.line ? ('Line ' + err.line) : 'XunError';
    badgeEl.textContent = 'ERR';
    output.textContent = err && err.message ? err.message : String(err);
  }
}
input.addEventListener('input', evaluate);
document.querySelectorAll('[data-xun-preset]').forEach((btn) => {
  btn.addEventListener('click', () => {
    input.value = PRESETS[btn.getAttribute('data-xun-preset')] || PRESETS.basic;
    evaluate();
  });
});
evaluate();
</script>'''
    return html, script


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', type=Path, required=True, help='Sub-repository root containing site/site.json')
    parser.add_argument('--output', type=Path, help='Output dist directory (default: <repo>/site/dist)')
    parser.add_argument('--ecosystem', type=Path, default=DEFAULT_ECOSYSTEM)
    parser.add_argument('--shell-dir', type=Path, default=DEFAULT_SHELL_DIR)
    args = parser.parse_args()
    out = args.output or (args.repo / 'site/dist')
    res = build_site(args.repo, out, args.ecosystem, args.shell_dir)
    print(f"Built {res['id']} v{res['version']} ({res['pages']} pages) -> {out}")


if __name__ == '__main__':
    main()
