"""Shared navigation and page shell for the static official site."""
from __future__ import annotations

from html import escape, unescape
from html.parser import HTMLParser
from collections.abc import Iterable
import hashlib
import json
from pathlib import Path
import re
from string import Template

ALL_LANGS = ['en', 'zh', 'zh-tw', 'ja', 'ko', 'es', 'fr', 'de', 'ru', 'pt-br']

RESEARCH_LABELS = {
    'en': ('Research', 'Operating systems', 'AI development'),
    'zh': ('研发方向', '操作系统研发', 'AI 研发'),
    'zh-tw': ('研發方向', '作業系統研發', 'AI 研發'),
    'ja': ('開発分野', 'OS 開発', 'AI 開発'),
    'ko': ('개발 분야', '운영체제 개발', 'AI 개발'),
    'es': ('Investigación', 'Sistemas operativos', 'Desarrollo de IA'),
    'fr': ('Recherche', 'Systèmes d’exploitation', 'Développement IA'),
    'de': ('Forschung', 'Betriebssysteme', 'KI-Entwicklung'),
    'ru': ('Исследования', 'Разработка ОС', 'Разработка ИИ'),
    'pt-br': ('Pesquisa', 'Sistemas operacionais', 'Desenvolvimento de IA'),
}

DOC_GROUPS = [
    ('xi-bolt', '起步', 'Start', [
        ('start', '快速起步', 'Get started'),
        ('install', '安装', 'Install'),
        ('faq', '常见问题', 'FAQ'),
    ]),
    ('xi-code', '教程', 'Tutorial', [
        (f'tutorial/{i:02}', f'{i:02} {label}', f'{i:02} {label}')
        for i, label in enumerate('hello bindings control functions errors ownership arrays enum generics concurrency http fileserver context tcp udp ui'.split(), 1)
    ]),
    ('xi-ownership', '语言', 'Language', [
        ('lang/goals', '设计目标', 'Goals'), ('lang/syntax', '语法定稿', 'Syntax freeze'),
        ('lang/lexical', '词法', 'Lexical'), ('lang/structure', '程序结构', 'Structure'),
        ('lang/types', '类型', 'Types'), ('lang/functions', '函数与表达式', 'Functions'),
        ('lang/memory', '内存模型', 'Memory'), ('lang/concurrency', '并发', 'Concurrency'),
        ('lang/ebnf', 'EBNF', 'EBNF'), ('lang/stdlib', '标准库边界', 'Stdlib boundary'),
        ('lang/toolchain', '工具链', 'Toolchain'), ('lang/status', '规范快照', 'Spec snapshot'),
    ]),
    ('xi-layers', '指南', 'Guides', [
        ('os', '操作系统研发', 'Operating systems'),
        ('ai', 'AI 研发', 'AI development'),
        ('ui', 'UI / WebView', 'UI / WebView'),
        ('phone', '移动应用', 'Mobile apps'),
        ('modules', '模块与依赖', 'Modules & deps'),
        ('packages', '扩展包', 'External packages'),
        ('native', '原生模块与 .xulib', 'Native modules & .xulib'),
    ]),
    ('xi-terminal', '工具', 'Tools', [
        ('cli', '命令行', 'CLI'),
        ('vscode', 'VS Code', 'VS Code'),
        ('status', '限制与现状', 'Limitations'),
    ]),
]

DOC_GROUPS_LANGS = {
    'zh': {'起步': '起步', '教程': '教程', '语言': '语言', '指南': '指南', '工具': '工具'},
    'en': {'起步': 'Start', '教程': 'Tutorial', '语言': 'Language', '指南': 'Guides', '工具': 'Tools'},
    'zh-tw': {'起步': '起步', '教程': '教程', '语言': '語言', '指南': '研發指南', '工具': '工具'},
    'ja': {'起步': 'スタート', '教程': 'チュートリアル', '语言': '言語仕様', '指南': 'ガイド', '工具': 'ツール'},
    'ko': {'起步': '시작하기', '教程': '튜토리얼', '语言': '언어 사양', '指南': '가이드', '工具': '도구'},
    'es': {'起步': 'Inicio', '教程': 'Tutorial', '语言': 'Lenguaje', '指南': 'Guías', '工具': 'Herramientas'},
    'fr': {'起步': 'Débuter', '教程': 'Tutoriel', '语言': 'Langage', '指南': 'Guides', '工具': 'Outils'},
    'de': {'起步': 'Start', '教程': 'Tutorial', '语言': 'Sprache', '指南': 'Leitfäden', '工具': 'Werkzeuge'},
    'ru': {'起步': 'Начало работы', '教程': 'Учебник', '语言': 'Язык', '指南': 'Руководства', '工具': 'Инструменты'},
    'pt-br': {'起步': 'Início', '教程': 'Tutorial', '语言': 'Linguagem', '指南': 'Guias', '工具': 'Ferramentas'},
}

DOC_LABELS_LANGS = {
    'zh-tw': {
        'start': '快速起步', 'install': '編譯器安裝', 'faq': '常見問題 (FAQ)',
        'os': '作業系統研發', 'ai': 'AI 研發',
        'modules': '模組與依賴', 'packages': '擴充套件生態', 'native': '原生模組與 .xulib',
        'lang/goals': '設計目標', 'lang/syntax': '語法定稿', 'lang/lexical': '詞法結構',
        'lang/structure': '程式結構', 'lang/types': '型別系統', 'lang/functions': '函式與運算式',
        'lang/memory': '記憶體模型', 'lang/concurrency': '並行規格', 'lang/ebnf': 'EBNF',
        'lang/stdlib': '標準庫邊界', 'lang/toolchain': '工具鏈', 'lang/status': '規範快照',
        'cli': 'CLI 命令行工具', 'ui': 'UI / WebView', 'phone': '行動應用開發',
        'vscode': 'VS Code', 'status': '限制與現狀',
    },
    'ja': {
        'start': 'クイックスタート', 'install': 'インストール', 'faq': 'よくある質問 (FAQ)',
        'os': 'OS 開発', 'ai': 'AI 開発',
        'modules': 'モジュールと依存関係', 'packages': '外部パッケージ', 'native': 'ネイティブモジュールと .xulib',
        'lang/goals': '設計目標', 'lang/syntax': '構文仕様確定', 'lang/lexical': '字句構造',
        'lang/structure': 'プログラム構造', 'lang/types': '型システム', 'lang/functions': '関数と式',
        'lang/memory': 'メモリモデル', 'lang/concurrency': '並行処理', 'lang/ebnf': 'EBNF',
        'lang/stdlib': '標準ライブラリ境界', 'lang/toolchain': 'ツールチェーン', 'lang/status': '仕様スナップショット',
        'cli': 'CLI コマンドライン', 'ui': 'UI / WebView', 'phone': 'モバイルアプリ',
        'vscode': 'VS Code', 'status': 'プロジェクト状況と制限',
    },
    'ko': {
        'start': '시작하기', 'install': '설치', 'faq': '자주 묻는 질문 (FAQ)',
        'os': '운영체제 개발', 'ai': 'AI 개발',
        'modules': '모듈 및 종속성', 'packages': '외부 패키지', 'native': '네이티브 모듈 및 .xulib',
        'lang/goals': '설계 목표', 'lang/syntax': '구문 사양 확정', 'lang/lexical': '어휘 구조',
        'lang/structure': '프로그램 구조', 'lang/types': '타입 시스템', 'lang/functions': '함수 및 표현식',
        'lang/memory': '메모리 모델', 'lang/concurrency': '동시성', 'lang/ebnf': 'EBNF',
        'lang/stdlib': '표준 라이브러리 경계', 'lang/toolchain': '툴체인', 'lang/status': '사양 스냅샷',
        'cli': 'CLI 명령줄 도구', 'ui': 'UI / WebView', 'phone': '모바일 앱',
        'vscode': 'VS Code', 'status': '프로젝트 현황 및 제한',
    },
    'es': {
        'start': 'Primeros pasos', 'install': 'Instalación', 'faq': 'Preguntas frecuentes (FAQ)',
        'os': 'Sistemas operativos', 'ai': 'Desarrollo de IA',
        'modules': 'Módulos y dependencias', 'packages': 'Paquetes externos', 'native': 'Módulos nativos y .xulib',
        'lang/goals': 'Objetivos de diseño', 'lang/syntax': 'Sintaxis', 'lang/lexical': 'Estructura léxica',
        'lang/structure': 'Estructura del programa', 'lang/types': 'Tipos', 'lang/functions': 'Funciones y expresiones',
        'lang/memory': 'Modelo de memoria', 'lang/concurrency': 'Concurrencia', 'lang/ebnf': 'EBNF',
        'lang/stdlib': 'Límites de la biblioteca', 'lang/toolchain': 'Herramientas', 'lang/status': 'Instantánea de especificación',
        'cli': 'Línea de comandos CLI', 'ui': 'UI / WebView', 'phone': 'Aplicaciones móviles',
        'vscode': 'VS Code', 'status': 'Estado y limitaciones',
    },
    'fr': {
        'start': 'Premiers pas', 'install': 'Installation', 'faq': 'Foire aux questions (FAQ)',
        'os': 'Systèmes d’exploitation', 'ai': 'Développement IA',
        'modules': 'Modules et dépendances', 'packages': 'Paquets externes', 'native': 'Modules natifs et .xulib',
        'lang/goals': 'Objectifs de conception', 'lang/syntax': 'Syntaxe', 'lang/lexical': 'Structure lexicale',
        'lang/structure': 'Structure du programme', 'lang/types': 'Types', 'lang/functions': 'Fonctions et expressions',
        'lang/memory': 'Modèle de mémoire', 'lang/concurrency': 'Concurrence', 'lang/ebnf': 'EBNF',
        'lang/stdlib': 'Périmètre bibliothèque standard', 'lang/toolchain': 'Chaîne d\'outils', 'lang/status': 'Instantané de spécification',
        'cli': 'Ligne de commande CLI', 'ui': 'UI / WebView', 'phone': 'Applications mobiles',
        'vscode': 'VS Code', 'status': 'État et limites',
    },
    'de': {
        'start': 'Erste Schritte', 'install': 'Installation', 'faq': 'Häufig gestellte Fragen (FAQ)',
        'os': 'Betriebssysteme', 'ai': 'KI-Entwicklung',
        'modules': 'Module & Abhängigkeiten', 'packages': 'Externe Pakete', 'native': 'Native Module & .xulib',
        'lang/goals': 'Entwurfsziele', 'lang/syntax': 'Syntax', 'lang/lexical': 'Lexikalische Struktur',
        'lang/structure': 'Programmstruktur', 'lang/types': 'Typen', 'lang/functions': 'Funktionen & Ausdrücke',
        'lang/memory': 'Speichermodell', 'lang/concurrency': 'Nebenläufigkeit', 'lang/ebnf': 'EBNF',
        'lang/stdlib': 'Grenzen der Standardbibliothek', 'lang/toolchain': 'Toolchain', 'lang/status': 'Spezifikations-Snapshot',
        'cli': 'CLI-Befehlszeile', 'ui': 'UI / WebView', 'phone': 'Mobile Anwendungen',
        'vscode': 'VS Code', 'status': 'Status & Einschränkungen',
    },
    'ru': {
        'start': 'Начало работы', 'install': 'Установка', 'faq': 'Часто задаваемые вопросы (FAQ)',
        'os': 'Разработка ОС', 'ai': 'Разработка ИИ',
        'modules': 'Модули и зависимости', 'packages': 'Внешние пакеты', 'native': 'Нативные модули и .xulib',
        'lang/goals': 'Цели проектирования', 'lang/syntax': 'Синтаксис', 'lang/lexical': 'Лексическая структура',
        'lang/structure': 'Структура программы', 'lang/types': 'Система типов', 'lang/functions': 'Функции и выражения',
        'lang/memory': 'Модель памяти', 'lang/concurrency': 'Конкурентность', 'lang/ebnf': 'EBNF',
        'lang/stdlib': 'Границы стандартной библиотеки', 'lang/toolchain': 'Инструментарий', 'lang/status': 'Снимок спецификации',
        'cli': 'Командная строка CLI', 'ui': 'UI / WebView', 'phone': 'Мобильные приложения',
        'vscode': 'VS Code', 'status': 'Статус и ограничения',
    },
    'pt-br': {
        'start': 'Primeiros passos', 'install': 'Instalação', 'faq': 'Perguntas frequentes (FAQ)',
        'os': 'Sistemas operacionais', 'ai': 'Desenvolvimento de IA',
        'modules': 'Módulos e dependências', 'packages': 'Pacotes externos', 'native': 'Módulos nativos e .xulib',
        'lang/goals': 'Objetivos de design', 'lang/syntax': 'Sintaxe', 'lang/lexical': 'Estrutura léxica',
        'lang/structure': 'Estrutura do programa', 'lang/types': 'Tipos', 'lang/functions': 'Funções e expressões',
        'lang/memory': 'Modelo de memória', 'lang/concurrency': 'Concorrência', 'lang/ebnf': 'EBNF',
        'lang/stdlib': 'Limites da biblioteca padrão', 'lang/toolchain': 'Cadeia de ferramentas', 'lang/status': 'Instantâneo de especificação',
        'cli': 'Linha de comando CLI', 'ui': 'UI / WebView', 'phone': 'Aplicativos móveis',
        'vscode': 'VS Code', 'status': 'Status e limitações',
    },
}

_BILINGUAL_ONLY_DOCS = frozenset({'os', 'ai'})


def _doc_href(href: str, lang: str) -> str:
    if href in _BILINGUAL_ONLY_DOCS:
        base = '/zh' if lang in ('zh', 'zh-tw') else ''
        return base + '/docs/' + href
    prefix = f'/{lang}' if lang != 'en' else ''
    return prefix + '/docs/' + href

_CURATED_API_GROUPS = [
    ('xi-api', 'API', 'API', ['']),
    ('xi-cpu', '核心', 'Core', 'errors fmt flag cmp runtime runtime/core runtime/pprof time timer id testing testing/fstest testing/iotest'.split()),
    ('xi-channel', '并发与集合', 'Concurrency & Data', 'context sync sync/pool sync/errgroup sync/semaphore sync/singleflight rate maps slices sort container/heap container/list container/ring index/suffixarray'.split()),
    ('xi-file', '文本与模板', 'Text & Templates', 'strings bytes bytes/aligned bytes/span strconv unicode unicode/utf8 unicode/utf16 unicode/norm regexp html html/query html/template text/scanner text/tabwriter text/template mime mime/multipart mime/quotedprintable'.split()),
    ('xi-terminal', 'IO 与系统', 'IO & OS', 'io io/fs bufio bufio/file os os/exec os/fsnotify os/mmap os/signal os/user path path/filepath log log/slog ffi ffi/dl xacp'.split()),
    ('xi-globe', '网络', 'Net', 'net net/http net/http2 net/http/cookiejar net/http/httptest net/http/httputil net/websocket net/netip net/url net/poller net/pool net/stream net/mail net/smtp net/textproto net/apns'.split()),
    ('xi-binary', '编码', 'Encoding', 'encoding/json encoding/hex encoding/base64 encoding/xun encoding/toml encoding/yaml encoding/cbor encoding/xml encoding/csv encoding/binary encoding/base32 encoding/ascii85 encoding/asn1 encoding/pem'.split()),
    ('xi-file-archive', '压缩与归档', 'Compression', 'compress/gzip compress/zlib compress/zstd compress/brotli compress/flate compress/bzip2 compress/lz4 compress/lzw archive/tar archive/zip'.split()),
    ('xi-calculator', '数学与张量', 'Math & Tensor', 'math math/big math/bits math/cmplx math/rand simd tensor tile'.split()),
    ('xi-image', '图像', 'Image', 'image image/color image/draw image/codec image/png image/jpeg image/gif image/bmp image/webp'.split()),
    ('xi-image', '音视频与媒体', 'Audio & Media', 'audio/stream media/container media/video media/wav media/xumbridge'.split()),
    ('xi-code', '脚本引擎', 'Scripting', 'script/aot script/bytecode script/compiler script/vm'.split()),
    ('xi-gpu', '图形与窗口', 'Graphics & Window', 'gpu gpu/layout gpu/video window window/events app'.split()),
    ('xi-database', '数据库', 'Database', 'database/sql database/sql/driver database/sqlite'.split()),
    ('xi-fingerprint', '哈希校验', 'Hash', 'hash hash/adler32 hash/crc32 hash/crc64 hash/fnv hash/maphash hash/xxhash'.split()),
    ('xi-shield-check', '密码与国密', 'Crypto', 'crypto crypto/tls crypto/gmtls crypto/x509 crypto/x509/pkix crypto/jwt crypto/aes crypto/cipher crypto/chacha20poly1305 crypto/des crypto/rc4 crypto/rsa crypto/rsa/oaep crypto/ecdsa crypto/ed25519 crypto/ecdh crypto/secp256k1 crypto/ristretto255 crypto/kem crypto/mlkem crypto/mldsa crypto/hpke crypto/sha256 crypto/sha512 crypto/sha3 crypto/sha1 crypto/md5 crypto/blake2b crypto/blake3 crypto/hmac crypto/poly1305 crypto/hkdf crypto/pbkdf2 crypto/scrypt crypto/argon2 crypto/password crypto/rand crypto/subtle crypto/ring crypto/sm2 crypto/sm3 crypto/sm4 crypto/sm9 crypto/zuc'.split()),
    ('xi-chip', '裸机与内核', 'Bare-metal & OS', 'core/acpi core/addr core/ahci core/alloc core/arch core/backtrace core/crc core/disk core/ds core/elf core/fdt core/fmt core/mem core/mmio core/mmu core/net core/nvme core/pci core/rtc core/sync core/task core/uart core/uefi core/virtio core/xhci'.split()),
    ('xi-motherboard', '嵌入式与无线', 'Embedded & MCU', 'embedded/hal embedded/chips/esp32 embedded/chips/esp32c3 embedded/chips/esp32/flash embedded/chips/esp32/wifi_radio embedded/chips/esp32/wifi_raw_ccmp embedded/chips/esp32/wifi_rx_layout embedded/wifi embedded/wifi/ccmp embedded/wifi/ipv4 embedded/wifi/key_data embedded/wifi/session embedded/wifi/tcp embedded/bluetooth embedded/bluetooth/control embedded/display embedded/display/geometry embedded/display/memory embedded/mqtt'.split()),
    ('xi-package', '扩展包', 'Extensions', ['packages/' + name for name in
        'agent a2a mcp openai anthropic gemini cohere gateway prompt rag guardrails eval synth gpu llm_metal metal metal_native cuda_native vulkan_native mysql postgres sqlite sqlite_native mongodb clickhouse cassandra influxdb neo4j qdrant milvus chroma elasticsearch meilisearch redis memcached kafka rabbitmq nats mqtt s3 grpc websocket dns smtp consul etcd nacos zookeeper prometheus transport'.split()]),
    ('xi-xuui', 'UI', 'UI', 'ui ui/draw ui/layout ui/chart ui/phone ui/widgets ui/webview ui/font'.split()),
]

_EXTENSION_TOPIC_GROUPS = [
    ('xi-sparkles', 'AI 与智能体', 'AI & Agents', [
        'packages/' + name for name in
        'agent a2a mcp openai anthropic gemini cohere gateway prompt rag guardrails eval synth'.split()
    ]),
    ('xi-gpu', '多后端 GPU', 'GPU Compute', [
        'packages/' + name for name in
        'gpu llm_metal metal metal_native cuda_native vulkan_native'.split()
    ]),
    ('xi-database', '数据库与向量', 'Databases & Vectors', [
        'packages/' + name for name in
        'mysql postgres sqlite sqlite_native mongodb clickhouse cassandra influxdb neo4j qdrant milvus chroma elasticsearch meilisearch'.split()
    ]),
    ('xi-bolt', '缓存与消息', 'Cache & Messaging', [
        'packages/' + name for name in
        'redis memcached kafka rabbitmq nats mqtt'.split()
    ]),
    ('xi-cloud', '云与基础设施', 'Cloud & Infra', [
        'packages/' + name for name in
        's3 grpc websocket dns smtp consul etcd nacos zookeeper prometheus transport'.split()
    ]),
]


def api_pages(root: Path | None = None) -> set[str]:
    api_root = (root or Path(__file__).resolve().parents[1]) / 'content/en/api'
    return {
        page.relative_to(api_root).with_suffix('').as_posix()
        for page in api_root.rglob('*.html')
        if page.name != 'index.html' and 'preview' not in page.relative_to(api_root).parts
    }


def group_api_packages(packages: Iterable[str]) -> list[tuple[str, str, str, list[str]]]:
    on_disk = set(packages)
    groups = [
        (icon, zh, en, [package for package in packages if not package or package in on_disk])
        for icon, zh, en, packages in _CURATED_API_GROUPS
    ]
    namespaces = {
        package.partition('/')[0]: index
        for index, (_icon, _zh, _en, packages) in enumerate(_CURATED_API_GROUPS)
        for package in packages if package
    }
    listed = {package for _icon, _zh, _en, packages in groups for package in packages}
    other = []
    for package in sorted(on_disk - listed):
        index = namespaces.get(package.partition('/')[0])
        (groups[index][3] if index is not None else other).append(package)
    if other:
        groups.append(('xi-package', '其他', 'Other', other))
    return [group for group in groups if group[3]]


def api_groups(root: Path | None = None) -> list[tuple[str, str, str, list[str]]]:
    return group_api_packages(api_pages(root))


def widget_catalog(root: Path | None = None) -> dict:
    path = (root or Path(__file__).resolve().parents[1]) / 'templates/widgets.json'
    return json.loads(path.read_text(encoding='utf-8')) if path.is_file() else {}


def api_sections(packages: Iterable[str], root: Path | None = None) -> list[tuple]:
    standard, ui, extensions = [], [], []
    for icon, zh, en, members in group_api_packages(packages):
        if en == 'API':
            continue
        if en == 'UI':
            modules = [p for p in members if not p.startswith('ui/widgets/')]
            widgets = set(members) - set(modules)
            if modules:
                ui.append((icon, '包', 'Packages', modules))
            catalog = widget_catalog(root)
            for category, labels in catalog.get('groups', {}).items():
                paths = ['ui/widgets/' + c['slug'] for c in catalog['components']
                         if c['group'] == category and 'ui/widgets/' + c['slug'] in widgets]
                if paths:
                    ui.append(('xi-package', labels[0], labels[1], paths))
                    widgets.difference_update(paths)
            if widgets:
                ui.append(('xi-package', '其他控件', 'Other widgets', sorted(widgets)))
        elif en == 'Extensions':
            remaining = list(members)
            for ext_icon, ext_zh, ext_en, ext_pkgs in _EXTENSION_TOPIC_GROUPS:
                matched = [p for p in ext_pkgs if p in remaining]
                if matched:
                    extensions.append((ext_icon, ext_zh, ext_en, matched))
                    matched_set = set(matched)
                    remaining = [p for p in remaining if p not in matched_set]
            if remaining:
                extensions.append((icon, '其他集成', 'Other integrations', remaining))
        else:
            standard.append((icon, zh, en, members))
    return [
        ('standard-library', 'xi-cpu', '标准库', 'Standard library', standard),
        ('ui', 'xi-xuui', 'UI', 'UI', ui),
        ('extensions', 'xi-package', '扩展包', 'Extensions', extensions),
    ]


API_GROUPS = api_groups()


class PackageInventory(HTMLParser):
    def __init__(self, source: str):
        super().__init__()
        self.packages = set()
        self.feed(source)

    def handle_starttag(self, tag, attrs):
        href = dict(attrs).get('href', '')
        match = re.fullmatch(r'/(?:zh/)?api/([^#?]+)', href)
        if tag == 'a' and match and not match[1].startswith('preview/'):
            self.packages.add(match[1])


def shared_content(root: Path) -> dict[str, dict[str, str]]:
    inventories = {}
    for lang in ('en', 'zh'):
        inventory = PackageInventory((root / f'content/{lang}/api/index.html').read_text(encoding='utf-8')).packages
        for package in inventory:
            if not (root / f'content/{lang}/api/{package}.html').is_file():
                raise ValueError(f'API inventory points to a missing package: {lang}/{package}')
        inventories[lang] = inventory
    if not inventories['en'] or inventories['en'] != inventories['zh']:
        raise ValueError('API package inventories must be nonempty and match in EN/ZH')
    external = sum(p.startswith('packages/') for p in inventories['en'])
    releases = release_entries(root)
    values = {}
    
    release_label = {
        'en': 'release', 'zh': '正式版', 'zh-tw': '正式版',
        'ja': 'リリース', 'ko': '정식 릴리스', 'es': 'versión',
        'fr': 'version', 'de': 'Release', 'ru': 'релиз', 'pt-br': 'lançamento'
    }

    for l in ALL_LANGS:
        lbl = release_label.get(l, 'release')
        notes_list = []
        blog_list = []
        for item in releases:
            v_id = item["version"].replace(".", "-")
            note_content = item['notes'].get(l, item['notes']['en'])
            blog_content = item['blog_entry'].get(l, item['blog_entry']['en'])
            notes_list.append(f'<h2 id="v{v_id}">{item["version"]} {lbl}</h2>\n{note_content}')
            blog_list.append(f'<li>{blog_content}</li>')

        values[l] = {
            'api_standard_count': str(len(inventories['en']) - external),
            'api_external_count': str(external),
            'release_notes': '\n'.join(notes_list),
            'release_blog_entries': '\n'.join(blog_list),
        }
    return values


def release_entries(root: Path) -> list[dict]:
    return json.loads((root / 'templates/releases.json').read_text(encoding='utf-8'))

HEADER_SOCIAL_PROFILES = [
    ('GitHub', 'xulang-org/xu', 'https://github.com/xulang-org/xu', 'github'),
    ('X', 'xulang_org', 'https://x.com/xulang_org', 'x'),
]
FOOTER_SOCIAL_PROFILES = [
    ('GitHub', 'xulang-org', 'https://github.com/xulang-org/xu', 'github'),
    ('X', 'xulang_org', 'https://x.com/xulang_org', 'x'),
]
SOCIAL_PROFILES = FOOTER_SOCIAL_PROFILES
SOCIAL_ICONS = {
    'github': '<path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38l-.01-1.49c-2.23.48-2.7-1.08-2.7-1.08-.36-.92-.89-1.17-.89-1.17-.73-.5.06-.49.06-.49.8.06 1.22.82 1.22.82.71 1.22 1.87.87 2.33.67.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.96 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82a7.65 7.65 0 0 1 4 0c1.53-1.03 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.28.82 2.15 0 3.08-1.87 3.75-3.65 3.95.29.25.54.74.54 1.48l-.01 2.34c0 .21.15.46.55.38A8.01 8.01 0 0 0 16 8c0-4.42-3.58-8-8-8Z"/>',
    'x': '<path d="M12.6 1h2.3L9.9 6.7 15.8 15h-4.6L7.6 10 3.2 15H.9l5.6-6.4L.8 1h4.7l3.3 4.6L12.6 1ZM11.8 13.5h1.3L4.8 2.4H3.4l8.4 11.1Z"/>',
}


def social_links(en: bool | str, compact: bool = False, profiles: list[tuple] | None = None) -> str:
    links = []
    lang = en if isinstance(en, str) else ('en' if en else 'zh')
    new_tab = {
        'en': 'opens in a new tab', 'zh': '在新标签页打开', 'zh-tw': '在新分頁開啟',
        'ja': '新しいタブで開く', 'ko': '새 탭에서 열기', 'es': 'se abre en una nueva pestaña',
        'fr': 's\'ouvre dans un nouvel onglet', 'de': 'öffnet in neuem Tab',
        'ru': 'открывается в новой вкладке', 'pt-br': 'abre em uma nova aba'
    }.get(lang, 'opens in a new tab')
    selected = profiles if profiles is not None else (HEADER_SOCIAL_PROFILES if compact else FOOTER_SOCIAL_PROFILES)
    for platform, handle, href, icon in selected:
        label = f'{platform} · @{handle} · {new_tab}'
        svg = ('<svg class="social-icon" viewBox="0 0 16 16" width="18" height="18" '
               'fill="currentColor" aria-hidden="true" focusable="false">' + SOCIAL_ICONS[icon] + '</svg>')
        text = '' if compact else f'<span>{platform} <span class="social-handle">@{handle}</span></span>'
        links.append(f'<a class="social-link" href="{href}" target="_blank" rel="me noopener noreferrer" '
                     f'aria-label="{escape(label)}" title="{escape(label)}">{svg}{text}</a>')
    return ''.join(links)


def side_link(href: str, label: str, route: str, tooltip: bool = False) -> str:
    active = ' class="on" aria-current="page"' if route == href else ''
    title_attr = f' title="{escape(label)}"' if tooltip else ''
    return f'<li><a{active}{title_attr} href="{href}">{escape(label)}</a></li>'


def api_sidebar_sections(route: str, en: bool, tree: list[tuple], root: Path | None = None) -> list[str]:
    prefix = '' if en else '/zh'
    index = prefix + '/api'
    widget_names = {'ui/widgets/' + c['slug']: c['name']
                    for c in widget_catalog(root).get('components', [])}
    index_active = ' class="on" aria-current="page"' if route == index else ''
    index_label = 'API index' if en else 'API 索引'
    sections = [
        f'<ul class="side-api-index"><li><a{index_active} href="{index}">'
        f'<i class="xi xi-grid" aria-hidden="true"></i> <span>{escape(index_label)}</span></a></li></ul>'
    ]
    for key, icon, zh, english, topics in tree:
        paths = [p for _icon, _zh, _en, members in topics for p in members]
        is_open = route in [index + '/' + p for p in paths] or (route == index and key == 'standard-library')
        opened = ' open' if is_open else ''
        widget_pages = sum(1 for p in paths if p.startswith('ui/widgets/'))
        if key == 'ui' and widget_pages:
            pkg_count = len(paths) - widget_pages
            badge_text = f'{pkg_count}+{widget_pages}'
            badge_title = (
                f'{pkg_count} UI packages + {widget_pages} widget pages'
                if en else f'{pkg_count} 个 UI 包 + {widget_pages} 个组件详情页'
            )
            bucket_badge = f'<span class="side-badge" title="{escape(badge_title, quote=True)}">{badge_text}</span>'
        else:
            bucket_badge = f'<span class="side-badge">{len(paths)}</span>'
        sections.append(
            f'<details class="side-api-bucket" data-api-section="{key}"{opened}>'
            f'<summary>'
            f'<span class="side-h-title"><i class="xi {icon}" aria-hidden="true"></i> <span>{escape(english if en else zh)}</span></span>'
            f'<span class="side-h-meta">{bucket_badge}<i class="xi xi-chevron-down side-chevron" aria-hidden="true"></i></span>'
            f'</summary>'
        )
        for _icon, topic_zh, topic_en, members in topics:
            opened = ' open' if any(route == index + '/' + p for p in members) else ''
            sections.append(
                f'<details class="side-api-topic"{opened}>'
                f'<summary>'
                f'<span class="side-api-topic-name"><span>{escape(topic_en if en else topic_zh)}</span></span>'
                f'<span class="side-h-meta"><span class="side-badge">{len(members)}</span><i class="xi xi-chevron-down side-chevron" aria-hidden="true"></i></span>'
                f'</summary>'
                f'<ul class="side-api-links">'
            )
            for package in members:
                label = '#' + package.removeprefix('packages/')
                if package.startswith('ui/widgets/'):
                    label = widget_names.get(package, package.rsplit('/', 1)[1])
                sections.append(side_link(index + '/' + package, label, route, tooltip=True))
            sections.append('</ul></details>')
        sections.append('</details>')
    return sections


def detect_lang(route: str, en: bool | str | None = None) -> str:
    for l in ('zh-tw', 'pt-br', 'ja', 'ko', 'es', 'fr', 'de', 'ru', 'zh'):
        if route == f'/{l}' or route.startswith(f'/{l}/'):
            return l
    if isinstance(en, str) and en in ALL_LANGS:
        return en
    if isinstance(en, bool) and not en:
        return 'zh'
    return 'en'


def sidebar(route: str, en: bool | str | None = None, xu_version: str = '', root: Path | None = None) -> str:
    lang = detect_lang(route, en)
    resolved_root = root or Path(__file__).resolve().parents[1]
    prefix = f'/{lang}' if lang != 'en' else ''
    rest = route.removeprefix(prefix) if prefix else route
    groups = []
    api_tree = None

    group_labels = DOC_GROUPS_LANGS.get(lang, DOC_GROUPS_LANGS['en'])
    doc_labels = DOC_LABELS_LANGS.get(lang, {})
    has_docs_hub = (resolved_root / f'content/{lang}/docs/index.html').is_file()

    if rest == '/docs' or rest.startswith('/docs/'):
        for icon, zh, english, links in DOC_GROUPS:
            group_title = group_labels.get(zh, english if lang == 'en' else zh)
            group_links = []
            if zh == '起步' and has_docs_hub:
                overview_label = '概览' if lang in ('zh', 'zh-tw') else 'Overview'
                group_links.append((prefix + '/docs', overview_label))
            for href, zh_label, english_label in links:
                if lang in ('zh', 'zh-tw'):
                    fallback = zh_label if lang == 'zh' else doc_labels.get(href, zh_label)
                elif lang == 'en':
                    fallback = english_label
                else:
                    fallback = english_label
                link_title = doc_labels.get(href, fallback)
                group_links.append((_doc_href(href, lang), link_title))
            groups.append((icon, group_title, group_links))
    elif rest == '/api/preview' or rest.startswith('/api/preview/'):
        preview_title = 'Development preview' if lang == 'en' else ('开发预览' if lang == 'zh' else 'Preview API')
        index_label = 'Index' if lang == 'en' else ('索引' if lang == 'zh' else 'Index')
        sdk_label = 'Released SDK API' if lang == 'en' else ('正式 SDK API' if lang == 'zh' else 'SDK API')
        groups.append(('xi-xuui', preview_title, [
            (prefix + '/api/preview', index_label),
            *[(prefix + '/api/preview/' + package, '#' + package)
              for package in ('ui', 'ui/draw', 'ui/layout', 'ui/chart', 'ui/widgets', 'ui/webview')],
            (prefix + '/api', sdk_label),
        ]))
    elif rest == '/api' or rest.startswith('/api/'):
        api_tree = api_sections(api_pages(root), root)
    elif rest == '/blog' or rest.startswith('/blog/'):
        blog_index = 'Index' if lang == 'en' else ('博客索引' if lang == 'zh' else 'Blog Index')
        lsp_label = 'Xu LSP & vscode-xu' if lang != 'zh' else 'Xu LSP 与 vscode-xu'
        groups.append(('xi-chat', 'Blog' if lang != 'zh' else '博客', [
            (prefix + '/blog', blog_index),
            *[(prefix + '/blog/xu-' + item['version'].replace('.', '-'), 'Xu ' + item['version'])
              for item in release_entries(root or Path(__file__).resolve().parents[1])],
            (prefix + '/blog/xu-lsp-and-vscode', lsp_label),
            (prefix + '/blog/xu-0-8-13', 'Xu 0.8.13'),
            (prefix + '/blog/xu-0-8-12', 'Xu 0.8.12'),
            (prefix + '/blog/xu-0-8-11', 'Xu 0.8.11'),
            (prefix + '/blog/xu-0-8-8', 'Xu 0.8.8'),
            (prefix + '/blog/xu-0-8-4', 'Xu 0.8.x · 0.8.4'),
            (prefix + '/blog/packages-0-1-1', 'packages 0.1.1'),
            (prefix + '/blog/xu-0-1-0', 'Xu 0.1.0'),
        ]))
    if not groups and api_tree is None:
        return ''

    matched_idx = -1
    for idx, (_, _, links) in enumerate(groups):
        if any(href == route for href, _ in links):
            matched_idx = idx
            break

    sections = api_sidebar_sections(route, lang == 'en', api_tree, root) if api_tree is not None else []
    for idx, (icon, label, links) in enumerate(groups):
        if matched_idx >= 0:
            is_open = (idx == matched_idx)
        else:
            is_open = (idx < 2) if (rest == '/docs' or rest.startswith('/docs/') or rest.startswith('/api')) else True

        open_cls = ' is-open' if is_open else ''
        expanded_attr = 'true' if is_open else 'false'
        count = len(links)
        count_tag = f'<span class="side-badge">{count}</span>' if count > 1 else ''
        links_html = ''.join(side_link(href, text, route) for href, text in links)

        sections.append(
            f'<div class="side-group{open_cls}" data-group-index="{idx}">'
            f'  <button type="button" class="side-h" aria-expanded="{expanded_attr}" onclick="toggleSideGroup(this)">'
            f'    <span class="side-h-title"><i class="xi {icon}" aria-hidden="true"></i> <span>{escape(label)}</span></span>'
            f'    <span class="side-h-meta">{count_tag}<i class="xi xi-chevron-down side-chevron" aria-hidden="true"></i></span>'
            f'  </button>'
            f'  <ul class="side-list">'
            f'    {links_html}'
            f'  </ul>'
            f'</div>'
        )

    toggle_all_title = {
        'en': 'Toggle all sections', 'zh': '折叠/展开全部菜单', 'zh-tw': '折疊/展開全部選單',
        'ja': 'すべてのセクションを開閉', 'ko': '모든 섹션 접기/펼치기', 'es': 'Alternar todas las secciones',
        'fr': 'Basculer toutes les sections', 'de': 'Alle Abschnitte umschalten',
        'ru': 'Свернуть/развернуть все', 'pt-br': 'Alternar todas as seções'
    }.get(lang, 'Toggle all sections')
    scroll_top_title = {
        'en': 'Back to top of menu', 'zh': '回到目录顶部', 'zh-tw': '回到目錄頂部',
        'ja': 'メニューの一番上へ', 'ko': '메뉴 상단으로', 'es': 'Volver al principio del menú',
        'fr': 'Haut du menu', 'de': 'Zum Menüanfang',
        'ru': 'Вверх меню', 'pt-br': 'Voltar ao topo do menu'
    }.get(lang, 'Back to top of menu')
    sections_header = {
        'en': 'Sections', 'zh': '目录导航', 'zh-tw': '目錄導航',
        'ja': 'セクション', 'ko': '목차 탐색', 'es': 'Secciones',
        'fr': 'Sections', 'de': 'Abschnitte',
        'ru': 'Разделы', 'pt-br': 'Seções'
    }.get(lang, 'Sections')

    is_api_side = api_tree is not None
    filter_placeholder = (
        ('筛选包名，如 http、gpu…' if lang == 'zh' else ('篩選套件名…' if lang == 'zh-tw' else 'Filter packages…'))
        if is_api_side else
        {
            'en': 'Filter navigation…', 'zh': '筛选文档目录…', 'zh-tw': '篩選文件目錄…',
            'ja': '目次を絞り込み…', 'ko': '목차 필터…', 'es': 'Filtrar navegación…',
            'fr': 'Filtrer le menu…', 'de': 'Navigation filtern…',
            'ru': 'Фильтр разделов…', 'pt-br': 'Filtrar menu…',
        }.get(lang, 'Filter navigation…')
    )
    filter_clear_label = '清空筛选' if lang in ('zh', 'zh-tw') else 'Clear filter'
    filter_empty_text = '无匹配目录项' if lang == 'zh' else ('無相符項目' if lang == 'zh-tw' else 'No matching items')

    side_header = (
        f'<div class="side-header">'
        f'  <span class="side-header-title">{sections_header}</span>'
        f'  <button type="button" class="side-toggle-all-btn" onclick="toggleAllSideGroups(this)" title="{toggle_all_title}" aria-label="{toggle_all_title}">'
        f'    <i class="xi xi-sliders" aria-hidden="true"></i>'
        f'  </button>'
        f'</div>'
        f'<div class="side-filter" data-side-filter hidden>'
        f'  <i class="xi xi-search side-filter-icon" aria-hidden="true"></i>'
        f'  <input type="search" class="side-filter-input" autocomplete="off" spellcheck="false" placeholder="{escape(filter_placeholder, quote=True)}" aria-label="{escape(filter_placeholder, quote=True)}">'
        f'  <button type="button" class="side-filter-clear" hidden aria-label="{escape(filter_clear_label, quote=True)}" title="{escape(filter_clear_label, quote=True)}"><i class="xi xi-close" aria-hidden="true"></i></button>'
        f'</div>'
    )

    ver_display = f'v{escape(xu_version)}' if xu_version else 'SDK'
    side_footer = (
        f'<div class="side-footer">'
        f'  <div class="side-footer-meta"><i class="xi xi-git-tag xi-brand" aria-hidden="true"></i> <span>XU {ver_display}</span></div>'
        f'  <div class="side-footer-actions">'
        f'    <button type="button" class="side-footer-btn" onclick="scrollSideToTop(this)" title="{scroll_top_title}" aria-label="{scroll_top_title}">'
        f'      <i class="xi xi-arrow-up" aria-hidden="true"></i>'
        f'    </button>'
        f'  </div>'
        f'</div>'
    )

    contents = side_header + f'<div class="side-content">{"".join(sections)}<p class="side-filter-empty" hidden>{escape(filter_empty_text)}</p></div>' + side_footer
    if rest == '/api' or rest.startswith('/api/'):
        browse_label = 'Browse API directory' if lang == 'en' else ('浏览 API 目录' if lang == 'zh' else 'Browse API')
        contents = ('<details class="api-directory" id="api-directory" open>'
                    f'<summary>{browse_label}<i class="xi xi-chevron-down" aria-hidden="true"></i></summary>'
                    '<div class="api-directory-body">' + contents + '</div></details>')
    else:
        is_blog = rest == '/blog' or rest.startswith('/blog/')
        browse_label = (
            ('浏览博客目录' if lang == 'zh' else ('瀏覽部落格目錄' if lang == 'zh-tw' else 'Browse blog'))
            if is_blog else
            {
                'en': 'Browse documentation', 'zh': '浏览文档目录', 'zh-tw': '瀏覽文件目錄',
                'ja': 'ドキュメント目次', 'ko': '문서 목차', 'es': 'Explorar documentación',
                'fr': 'Parcourir la documentation', 'de': 'Dokumentation durchsuchen',
                'ru': 'Оглавление документации', 'pt-br': 'Navegar na documentação',
            }.get(lang, 'Browse documentation')
        )
        contents = ('<details class="side-directory" id="side-directory" open>'
                    f'<summary>{escape(browse_label)}<i class="xi xi-chevron-down" aria-hidden="true"></i></summary>'
                    '<div class="side-directory-body">' + contents + '</div></details>')
    return '<aside class="side">' + contents + '</aside>'


def api_tools(route: str, en: bool, root: Path) -> str:
    prefix = '' if en else '/zh'
    relative = route.removeprefix(prefix + '/api').strip('/')
    crumbs = [f'<a href="{prefix}/api">API</a>']
    pieces = relative.split('/') if relative else []
    for depth in range(1, len(pieces)):
        parent = '/'.join(pieces[:depth])
        label = escape(pieces[depth - 1])
        if parent != 'index' and (root / 'content' / ('en' if en else 'zh') / 'api' / (parent + '.html')).is_file():
            crumbs.append(f'<a href="{prefix}/api/{escape(parent, quote=True)}">{label}</a>')
        else:
            crumbs.append(f'<span>{label}</span>')
    if relative:
        crumbs.append(f'<span aria-current="page">{escape(pieces[-1])}</span>')
    return ('<div class="api-toolbar">'
            f'<nav class="api-breadcrumbs" aria-label="{"API location" if en else "API 位置"}">'
            + '<span aria-hidden="true">/</span>'.join(crumbs) + '</nav>'
            '<div class="api-toolbar-actions">'
            f'<button type="button" data-api-search hidden><i class="xi xi-search" aria-hidden="true"></i>'
            f'<span>{"Search API" if en else "搜索 API"}</span><kbd>/</kbd></button>'
            f'<button type="button" data-api-copy hidden>{"Copy link" if en else "复制链接"}</button>'
            '</div><span class="api-feedback" role="status" data-api-feedback></span></div>')


def api_index_presentation(body: str, en: bool) -> str:
    if 'class="api-section-nav"' not in body:
        return body
    descriptions = {
        '核心': ('错误处理、格式化、运行时与火焰图剖析、时间及基准/模糊测试', 'Errors, formatting, runtime & flamegraph pprof, time and bench/fuzz testing'),
        '并发与集合': ('上下文取消、多核同步、限流、映射切片与容器', 'Context, multi-core sync, rate limiting and collections'),
        '文本与模板': ('字符串、零拷贝字节视图、正则、HTML/文本模板与 MIME', 'Strings, zero-copy byte spans, regex, templates and MIME'),
        'IO 与系统': ('文件树遍历、fsnotify 监控、进程、mmap、日志、动态 FFI 与 XACP', 'FS walk/glob, fsnotify, processes, mmap, logging, dynamic FFI and XACP'),
        '网络': ('HTTP/1.1 & HTTP/2、WebSocket、事件轮询与传输协议', 'HTTP/1.1 & HTTP/2, WebSocket, netpoller and protocols'),
        '编码': ('JSON、CBOR、YAML、XUN、TOML、XML、CSV、ASN.1 与二进制', 'JSON, CBOR, YAML, XUN, TOML, XML, CSV, ASN.1 and binary codecs'),
        '压缩': ('zstd、brotli、gzip、zlib、flate、lz4 与 bzip2 数据压缩', 'zstd, brotli, gzip, zlib, flate, lz4 and bzip2 compression'),
        '数学与张量': ('数值数学、大整数、NEON/SSE2 #simd、#tensor 与矩阵分块', 'Math, big ints, NEON/SSE2 #simd, #tensor and GEMM tiling'),
        '图像': ('PNG、JPEG、GIF、BMP、WebP 编解码与像素缓冲', 'PNG, JPEG, GIF, BMP, WebP codecs and pixel buffers'),
        '图形与窗口': ('无头 #gpu 计算、视频表面、窗口与原生应用宿主', 'Headless #gpu compute, video surfaces, windows and app host'),
        '数据库': ('通用 SQL 连接池、驱动接口与内置 SQLite 支撑', 'SQL connection pools, driver interfaces and SQLite support'),
        '哈希校验': ('CRC32/64、xxHash、FNV、Adler32 与 MapHash 校验', 'CRC32/64, xxHash, FNV, Adler32 and MapHash digests'),
        '密码与国密': ('纯 Xu TLS 1.3、ML-KEM/ML-DSA 抗量子、HPKE、AEAD 与 SM2/3/4/9/ZUC 国密', 'Pure-Xu TLS 1.3, ML-KEM/ML-DSA PQC, HPKE, AEAD and SM2/3/4/9/ZUC'),
        '裸机与内核': ('裸机硬件接口、MMU、UEFI、ACPI、PCI、NVMe 与 VirtIO', 'Bare-metal hardware, MMU, UEFI, ACPI, PCI, NVMe and VirtIO'),
        '嵌入式与无线': ('通用外设 HAL、ESP32/ESP32-C3、Wi-Fi、蓝牙、显示屏与嵌入式 MQTT', 'Embedded HAL, ESP32/ESP32-C3, Wi-Fi, Bluetooth, displays and MQTT'),
        '其他': ('归档格式、后缀数组索引与扩展实用工具', 'Archive formats, suffix-array index and utilities'),
        '包': ('构建窗口、绘图、保留布局、图表、控件与 WebView', 'Windows, drawing, layout, charts, widgets and WebView'),
        'AI 与智能体': ('主流大模型客户端、网关、MCP/A2A、Agent 编排、RAG 与评测', 'LLM clients, gateway, MCP/A2A, Agent orchestration, RAG and eval'),
        '多后端 GPU': ('统一 GPU 调度、Apple Metal/LLM、CUDA 与 Vulkan 计算后端', 'Unified GPU dispatch, Metal/LLM, CUDA and Vulkan backends'),
        '数据库与向量': ('关系型、时序、图、文档、全文检索与向量数据库客户端', 'SQL, time-series, graph, search and vector database drivers'),
        '缓存与消息': ('Redis、Memcached 与 Kafka/RabbitMQ/NATS/MQTT 消息队列', 'Redis, Memcached and Kafka/RabbitMQ/NATS/MQTT brokers'),
        '云与基础设施': ('对象存储 S3、gRPC、WebSocket、服务发现、监控与传输层', 'S3 storage, gRPC, WebSocket, service discovery and telemetry'),
        '其他集成': ('更多官方扩展包与服务集成', 'Additional official extension packages and integrations'),
        '集成': ('连接数据库、消息队列与外部服务', 'Connect databases, messaging and services'),
    }
    english = {zh: english for _icon, zh, english, _members in _CURATED_API_GROUPS}
    english.update({zh: en_label for _icon, zh, en_label, _members in _EXTENSION_TOPIC_GROUPS})
    english.update({'其他': 'Other', '包': 'Packages', '集成': 'Integrations', '其他集成': 'Other integrations'})
    topic_descriptions = {english.get(key, key) if en else key: values[en] for key, values in descriptions.items()}

    def topic(match):
        label, count, packages = match.groups()
        text = topic_descriptions.get(unescape(label), '')
        description = f'<span class="api-topic-description">{escape(text)}</span>' if text else ''
        return ('<details class="api-topic" open><summary><span class="api-topic-title">'
                + label + f'<span class="api-topic-count">{count}</span></span>' + description
                + '</summary>' + packages + '</details>')

    body = re.sub(r'<details class="api-topic"[^>]*><summary>(.*?) <span class="api-topic-count">(\d+)</span></summary>\s*(<ul class="api-package-list">.*?</ul>)</details>',
                  topic, body, flags=re.DOTALL)
    quick = []
    for path, zh, english in [
        ('core/arch', '内核与硬件接口', 'Kernel and hardware APIs'),
        ('math', '数值计算', 'Numerical computing'),
        ('net/http', '构建 HTTP 服务', 'Build HTTP services'),
        ('ui/widgets', '构建用户界面', 'Build interfaces'),
    ]:
        link = re.search(r'href="([^"#]*/api/(?:preview/)?' + re.escape(path) + r')"', body)
        if link:
            quick.append(f'<a href="{link[1]}"><span>{english if en else zh}</span><code>#{path}</code>'
                         '<i class="xi xi-arrow-right" aria-hidden="true"></i></a>')
    quick_html = ('<nav class="api-quick-links" aria-label="' + ('Common tasks' if en else '常用任务')
                  + '">' + ''.join(quick) + '</nav>') if quick else ''
    controls = ('<div class="api-catalog-search" data-api-catalog-search hidden>'
                '<label for="api-catalog-query">' + ('Find a package' if en else '查找包') + '</label>'
                '<div class="api-catalog-input"><i class="xi xi-search" aria-hidden="true"></i>'
                '<input id="api-catalog-query" type="search" autocomplete="off" spellcheck="false" placeholder="'
                + ('Search names or topics, e.g. strings, HTTP, database' if en else '输入包名或用途，例如 strings、HTTP、数据库')
                + '"><button type="button" data-api-catalog-clear>' + ('Clear' if en else '清空') + '</button></div>'
                '<p data-api-catalog-status role="status" aria-live="polite"></p></div>')
    intro = ('Find the right package. Jump straight to its API.' if en else '按用途找到包，直达你需要的 API。')
    body = re.sub(r'(<h1>.*?</h1>)', '<p class="api-eyebrow">XU / API REFERENCE</p>\\1'
                  + f'<p class="api-intro">{intro}</p>', body, count=1)
    body = body.replace('<nav class="api-section-nav"', quick_html + controls + '<nav id="api-catalog" class="api-section-nav"', 1)
    body = body.replace('aria-label="API 分类">', 'aria-label="API 分类"><a href="#api-catalog" data-api-all>全部包</a>', 1) if not en else body.replace(
        'aria-label="API sections">', 'aria-label="API sections"><a href="#api-catalog" data-api-all>All packages</a>', 1)
    return '<div class="api-catalog">' + body + '<p class="api-empty" data-api-catalog-empty hidden>' + (
        'No matching packages. Try another keyword or select All packages.' if en else '没有找到匹配的包。试试其他关键词，或切换到「全部包」。') + '</p></div>'


class FAQParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.entities = []
        self.active = False
        self.summary = False
        self.question = []
        self.answer = []

    def handle_starttag(self, tag, attrs):
        if tag == 'details' and 'faq-item' in dict(attrs).get('class', '').split():
            self.active = True
            self.question, self.answer = [], []
        elif self.active and tag == 'summary':
            self.summary = True
        elif self.active and tag in ('p', 'li', 'br'):
            self.answer.append(' ')

    def handle_data(self, data):
        if self.active:
            (self.question if self.summary else self.answer).append(data)

    def handle_endtag(self, tag):
        if tag == 'summary':
            self.summary = False
        elif self.active and tag == 'details':
            self.entities.append({
                '@type': 'Question',
                'name': ' '.join(''.join(self.question).split()),
                'acceptedAnswer': {
                    '@type': 'Answer',
                    'text': ' '.join(''.join(self.answer).split()),
                },
            })
            self.active = False


OG_LOCALES = {
    'en': 'en_US', 'zh': 'zh_CN', 'zh-tw': 'zh_TW',
    'ja': 'ja_JP', 'ko': 'ko_KR', 'es': 'es_ES',
    'fr': 'fr_FR', 'de': 'de_DE', 'ru': 'ru_RU', 'pt-br': 'pt_BR'
}

IN_LANGUAGES = {
    'en': 'en', 'zh': 'zh-CN', 'zh-tw': 'zh-TW',
    'ja': 'ja', 'ko': 'ko', 'es': 'es',
    'fr': 'fr', 'de': 'de', 'ru': 'ru', 'pt-br': 'pt-BR'
}

META_KEYWORDS = {
    'en': 'Xu, xulang, systems programming, operating system development, bare-metal kernels, AI inference, AOT compiler, zero GC, WebAssembly',
    'zh': 'Xu, 序语言, Xu语言, 系统编程, 操作系统研发, 裸机内核, AI 推理, AOT 编译器, 零 GC, WebAssembly',
    'zh-tw': 'Xu, 序語言, Xu語言, 系統編程, 作業系統研發, 裸機核心, AI 推論, AOT 編譯器, 零 GC, WebAssembly',
    'ja': 'Xu, xulang, システムプログラミング, OS開発, ベアメタルカーネル, AI推論, AOTコンパイラ, ゼロGC, WebAssembly',
    'ko': 'Xu, xulang, 시스템 프로그래밍, 운영체제 개발, 베어메탈 커널, AI 추론, AOT 컴파일러, 제로 GC, WebAssembly',
    'es': 'Xu, xulang, programación de sistemas, desarrollo de sistemas operativos, núcleos bare-metal, inferencia de IA, compilador AOT, sin GC, WebAssembly',
    'fr': 'Xu, xulang, programmation système, développement OS, noyaux bare-metal, inférence IA, compilateur AOT, zéro GC, WebAssembly',
    'de': 'Xu, xulang, Systemprogrammierung, Betriebssystementwicklung, Bare-Metal-Kernel, KI-Inferenz, AOT-Compiler, ohne GC, WebAssembly',
    'ru': 'Xu, xulang, системное программирование, разработка ОС, ядра bare-metal, ИИ-инференс, AOT-компилятор, без GC, WebAssembly',
    'pt-br': 'Xu, xulang, programação de sistemas, sistemas operacionais, kernels bare-metal, inferência de IA, compilador AOT, sem GC, WebAssembly',
}

OG_IMAGE_ALT = {
    'en': 'Xu Programming Language — Order at the metal, freedom in every line. Zero-GC native AOT systems language',
    'zh': 'Xu（序语言）— 底层自有秩序，表达再无束缚。面向内核、多核并发与 AI 的零 GC 原生 AOT 系统语言',
    'zh-tw': 'Xu（序語言）— 底層自有秩序，表達再無束縛。面向核心、多核並行與 AI 的零 GC 原生 AOT 系統語言',
    'ja': 'Xu プログラミング言語 — 低レイヤに宿る秩序、制約なき表現力。ゼロ GC ネイティブ AOT システム言語',
    'ko': 'Xu 프로그래밍 언어 — 밑바탕에 깃든 질서, 거침없는 표현. 제로 GC 네이티브 AOT 시스템 언어',
    'es': 'Lenguaje Xu — Orden a nivel de metal, libertad en cada línea. Lenguaje de sistemas AOT nativo sin GC',
    'fr': 'Langage Xu — L’ordre au cœur du système, la liberté à chaque ligne. Langage système AOT natif zéro GC',
    'de': 'Programmiersprache Xu — Ordnung bis aufs Metall, Freiheit in jeder Zeile. Native Zero-GC-AOT-Systemsprache',
    'ru': 'Язык программирования Xu — Порядок на уровне железа, свобода в каждой строке. Нативный AOT-язык без GC',
    'pt-br': 'Linguagem Xu — Ordem no nível do metal, liberdade em cada linha. Linguagem de sistemas AOT nativa sem GC',
}

BREADCRUMB_HOME = {
    'en': 'Home', 'zh': '首页', 'zh-tw': '首頁', 'ja': 'ホーム', 'ko': '홈',
    'es': 'Inicio', 'fr': 'Accueil', 'de': 'Startseite', 'ru': 'Главная', 'pt-br': 'Início',
}

BREADCRUMB_DOCS = {
    'en': 'Docs', 'zh': '文档', 'zh-tw': '文件', 'ja': 'ドキュメント', 'ko': '문서',
    'es': 'Documentación', 'fr': 'Documentation', 'de': 'Dokumentation', 'ru': 'Документация', 'pt-br': 'Documentação',
}

BREADCRUMB_BLOG = {
    'en': 'Blog', 'zh': '博客', 'zh-tw': '部落格', 'ja': 'ブログ', 'ko': '블로그',
    'es': 'Blog', 'fr': 'Blog', 'de': 'Blog', 'ru': 'Блог', 'pt-br': 'Blog',
}

_BRAND_TOKEN_RE = re.compile(r'(?i)(?<![a-z0-9])xu(?![a-z0-9])')
_SUMMARY_COMMENT_RE = re.compile(r'<!--summary:\s*(.*?)-->', re.S)
_DATE_TIME_RE = re.compile(r'<time[^>]*datetime=["\'](\d{4}-\d{2}-\d{2})["\']')
_DATE_META_RE = re.compile(r'<p[^>]*class=["\']meta["\'][^>]*>[^<]*?(\d{4}-\d{2}-\d{2})')
_PARA_RE = re.compile(r'<p([^>]*)>(.*?)</p>', re.S)


def format_page_title(title: str, bare_path: str) -> str:
    """Append concise Xu brand context to titles that do not already mention Xu."""
    if _BRAND_TOKEN_RE.search(title):
        return title
    if bare_path.startswith('api/'):
        return f'{title} — Xu API'
    return f'{title} — Xu'


def _truncate_seo_text(text: str, lang: str) -> str:
    cleaned = ' '.join(text.replace('`', '').split())
    limit = 96 if lang in ('zh', 'zh-tw', 'ja', 'ko') else 158
    if len(cleaned) <= limit:
        return cleaned
    cut = cleaned[:limit - 1]
    if lang not in ('zh', 'zh-tw', 'ja', 'ko') and ' ' in cut:
        word_cut = cut.rsplit(' ', 1)[0]
        if len(word_cut) >= limit // 2:
            cut = word_cut
    return cut.rstrip(' ,.;:-—，。、；：') + '…'


def _extract_blog_description(body: str, title: str, lang: str) -> str:
    summary = _SUMMARY_COMMENT_RE.search(body)
    if summary:
        return _truncate_seo_text(unescape(summary.group(1)), lang)
    for attrs, inner in _PARA_RE.findall(body):
        if re.search(r'class=["\'][^"\']*\b(?:crumb|meta|banner)\b', attrs):
            continue
        plain = unescape(re.sub(r'<[^>]+>', ' ', inner))
        if plain.strip():
            return _truncate_seo_text(plain, lang)
    return {
        'en': f"{title} — Engineering updates and release notes from the Xu programming language team.",
        'zh': f"{title} — Xu 编程语言团队技术动态与版本发布说明。",
        'zh-tw': f"{title} — Xu 程式語言團隊技術動態與版本釋出說明。",
    }.get(lang, f"{title} — Xu Programming Language blog.")


def _extract_blog_date(body: str) -> str:
    match = _DATE_TIME_RE.search(body) or _DATE_META_RE.search(body)
    return match.group(1) if match else ''


def get_seo_meta(route: str, title: str, en: bool | str, xu_version: str, body: str = '') -> dict[str, str]:
    origin = "https://xulang.org"
    lang = detect_lang(route, en)

    # Bare route extraction
    bare_route = route
    for l in ('zh-tw', 'pt-br', 'ja', 'ko', 'es', 'fr', 'de', 'ru', 'zh'):
        if bare_route == f'/{l}' or bare_route.startswith(f'/{l}/'):
            bare_route = bare_route[len(l) + 1:] or '/'
            break

    url_en = f"{origin}{bare_route.rstrip('/')}/" if bare_route != '/' else f"{origin}/"
    urls = {'url_en': url_en}
    for l in ('zh', 'zh-tw', 'ja', 'ko', 'es', 'fr', 'de', 'ru', 'pt-br'):
        key = f"url_{l.replace('-', '_')}"
        urls[key] = f"{origin}/{l}{bare_route.rstrip('/')}/" if bare_route != '/' else f"{origin}/{l}/"

    bare_path = bare_route.strip('/')

    if route == '/404':
        canonical_url = f"{origin}/404.html"
        robots_meta = 'noindex, nofollow'
    elif bare_path == 'docs/hello':
        canonical_url = f"{origin}/docs/tutorial/01/" if lang == 'en' else f"{origin}/{lang}/docs/tutorial/01/"
        robots_meta = 'noindex, follow'
    else:
        canonical_url = url_en if lang == 'en' else urls[f"url_{lang.replace('-', '_')}"]
        robots_meta = 'index, follow, max-image-preview:large'

    if not bare_path:
        desc = {
            'en': 'Xu — Order at the metal, freedom in every line. Zero-GC systems language with inferred ownership, M:N coroutines, and self-hosted native AOT for OS and AI.',
            'zh': 'Xu（序语言）— 底层自有秩序，表达再无束缚。编译期推导所有权、零 GC 且无需生命周期注解，内置无染色多核协程与自举原生 AOT，覆盖裸机内核、AI 与跨平台应用。',
            'zh-tw': 'Xu（序語言）— 底層自有秩序，表達再無束縛。編譯期推導所有權、零 GC 且無需生命週期註解，內建無染色多核協程與自舉原生 AOT，涵蓋裸機核心、AI 與跨平台應用。',
            'ja': 'Xu — 低レイヤに宿る秩序、制約なき表現力。所有権推論とゼロ GC、関数染色なき M:N コルーチンを備え、ベアメタル OS から AI まで単一コマンドで AOT コンパイル。',
            'ko': 'Xu — 밑바탕에 깃든 질서, 거침없는 표현. 소유권 추론과 제로 GC, M:N 코루틴 및 셀프호스팅 네이티브 AOT로 베어메탈 커널부터 AI까지 컴파일합니다.',
            'es': 'Xu — Orden a nivel de metal, libertad en cada línea. Lenguaje de sistemas sin GC con propiedad inferida, corrutinas M:N y AOT nativo para kernels de SO e IA.',
            'fr': 'Xu — L’ordre au cœur du système, la liberté à chaque ligne. Langage système zéro GC avec propriété inférée, coroutines M:N et AOT natif pour noyaux OS et IA.',
            'de': 'Xu — Ordnung bis aufs Metall, Freiheit in jeder Zeile. Zero-GC-Systemsprache mit inferiertem Ownership, M:N-Koroutinen und nativem AOT für OS-Kernel und KI.',
            'ru': 'Xu — Порядок на уровне железа, свобода в каждой строке. Системный язык без GC с выводом владения, корутинами M:N и нативным AOT для ядер ОС и ИИ.',
            'pt-br': 'Xu — Ordem no nível do metal, liberdade em cada linha. Linguagem de sistemas sem GC com propriedade inferida, corrotinas M:N e AOT nativo para SO e IA.',
        }[lang]
    elif bare_path == 'benchmarks':
        desc = {
            'en': 'Cross-language runtime, CPU time, peak memory, and binary-size measurements for Xu vs Clang, rustc, and Go across 6 native ARM64 and x86_64 platforms.',
            'zh': 'Xu 跨语言性能横测：对比 Clang、rustc 与 Go 在 Linux、macOS 与 Windows 六大 ARM64/x86_64 平台上的运行耗时、峰值内存与二进制体积。',
            'zh-tw': 'Xu 跨語言效能評測：對比 Clang、rustc 與 Go 在 Linux、macOS 與 Windows 六大 ARM64/x86_64 平台的執行耗時、峰值記憶體與二進位體積。',
            'ja': 'Linux・macOS・Windows の ARM64/x86_64 計 6 環境における Xu と Clang・rustc・Go の実行時間・メモリ使用量・バイナリサイズ比較。',
            'ko': 'Linux·macOS·Windows ARM64 및 x86_64 6개 플랫폼에서 Clang·rustc·Go와 비교한 Xu 실행 시간·메모리·바이너리 크기 벤치마크.',
            'es': 'Comparativa de rendimiento entre Xu, Clang, rustc y Go en 6 plataformas nativas ARM64 y x86_64 de Linux, macOS y Windows.',
            'fr': 'Mesures de performance de Xu face à Clang, rustc et Go sur 6 plateformes natives ARM64 et x86_64 (Linux, macOS et Windows).',
            'de': 'Sprachübergreifende Laufzeit-, Speicher- und Binärgrößen-Benchmarks für Xu gegen Clang, rustc und Go auf 6 ARM64- und x86_64-Plattformen.',
            'ru': 'Сравнение производительности Xu с Clang, rustc и Go на 6 платформах ARM64 и x86_64 (Linux, macOS, Windows): время, память и размер бинарников.',
            'pt-br': 'Medições de desempenho de Xu contra Clang, rustc e Go em 6 plataformas nativas ARM64 e x86_64 de Linux, macOS e Windows.',
        }[lang]
    elif bare_path == 'playground':
        desc = {
            'en': f"Interactive in-browser WebAssembly playground for Xu v{xu_version}. Compile, borrow-check, and run Xu code, Canvas 2D, widgets, and WebGL 3D client-side.",
            'zh': f"Xu 编程语言 (v{xu_version}) 在线 WebAssembly 演练场：在浏览器本地编译、所有权检查并运行 Xu 代码、Canvas 2D、控件与 WebGL 3D 示例。",
            'zh-tw': f"Xu 程式語言 (v{xu_version}) 線上 WebAssembly 演練場：於瀏覽器本機編譯、檢查所有權並執行 Xu 程式碼、Canvas 2D、控制項與 WebGL 3D 範例。",
            'ja': f"Xu v{xu_version} のインタラクティブな WebAssembly プレイグラウンド。ブラウザ上でコンパイル、所有権チェック、Canvas 2D・WebGL 3D を実行できます。",
            'ko': f"Xu v{xu_version} 브라우저 WebAssembly 플레이그라운드. 클라이언트 측에서 Xu 코드 컴파일, 소유권 검사, Canvas 2D 및 WebGL 3D를 실행해 보세요.",
            'es': f"Playground interactivo en WebAssembly para Xu v{xu_version}. Compila, verifica propiedad y ejecuta código Xu, Canvas 2D y WebGL 3D en el navegador.",
            'fr': f"Bac à sable WebAssembly interactif pour Xu v{xu_version}. Compilez, vérifiez la propriété et exécutez du code Xu, Canvas 2D et WebGL 3D dans le navigateur.",
            'de': f"Interaktiver WebAssembly-Playground für Xu v{xu_version}. Xu-Code, Canvas 2D, Widgets und WebGL 3D direkt im Browser kompilieren und ausführen.",
            'ru': f"Интерактивная WebAssembly-песочница для Xu v{xu_version}. Компиляция, проверка владения и запуск кода Xu, Canvas 2D и WebGL 3D прямо в браузере.",
            'pt-br': f"Playground WebAssembly interativo para Xu v{xu_version}. Compile, verifique propriedade e execute código Xu, Canvas 2D e WebGL 3D no navegador.",
        }[lang]
    elif bare_path == 'mascot':
        desc = {
            'en': 'Interactive 3D showcase of the Xu Totem Cradle Panda v9 — 35 procedural clearcoat PBR components generated directly by Nexus Engine inside zero-GC Xu WebAssembly with zero GLB files and instant switching to quadruped run mode.',
            'zh': 'Xu 图腾摇篮熊猫 v9 纯 Nexus 3D 交互展台：由零 GC Xu WebAssembly (wasm32-wasi) 调用 Nexus Engine 直接实时合成 35 个清漆 PBR 部件，无需任何 GLB 模型文件并支持瞬时切换四足跑动形态。',
            'zh-tw': 'Xu 圖騰搖籃熊貓 v9 純 Nexus 3D 互動展台：由零 GC Xu WebAssembly (wasm32-wasi) 呼叫 Nexus Engine 直接即時合成 35 個清漆 PBR 部件，無需任何 GLB 模型檔案並支援瞬時切換四足跑動形態。',
            'ja': '純 Xu 製ゼロ GC WebAssembly (wasm32-wasi) が Nexus Engine で 35 個のクリアコート PBR パーツを直接生成する Xu トーテムゆりかごパンダ v9 3D 展示。GLB 不要で四足ランモードへ瞬時に切替可能です。',
            'ko': '순수 Xu 제로 GC WebAssembly(wasm32-wasi)가 Nexus Engine으로 35개 클리어코트 PBR 부품을 직접 절차적 생성하는 Xu 토템 요람 판다 v9 3D 스튜디오. GLB 파일 없이 네발 달리기 모드로 즉시 전환됩니다.',
            'es': 'Estudio 3D interactivo del Panda Cuna Tótem Xu v9: 35 piezas PBR clearcoat generadas procedimentalmente por Nexus Engine en WebAssembly sin GC ni archivos GLB, con cambio instantáneo al modo de carrera cuadrúpede.',
            'fr': 'Studio 3D interactif du Panda Berceau Totem Xu v9 : 35 pièces PBR clearcoat générées directement par Nexus Engine en WebAssembly zéro-GC sans fichier GLB, avec bascule instantanée vers le mode course.',
            'de': 'Interaktives 3D-Studio des Xu Totem-Wiegen-Pandas v9: 35 prozedural von Nexus Engine in Zero-GC Xu WebAssembly erzeugte Clearcoat-PBR-Bauteile ganz ohne GLB-Dateien, sofort umschaltbar auf den Vierbeiner-Laufmodus.',
            'ru': 'Интерактивная 3D-студия талисмана Панда-тотем Xu v9: 35 лаковых PBR-деталей, процедурно создаваемых движком Nexus Engine в WebAssembly без GC и без GLB-файлов, с мгновенным переключением в режим бега.',
            'pt-br': 'Estúdio 3D interativo do Panda Berço Totem Xu v9: 35 peças clearcoat PBR geradas diretamente pelo Nexus Engine em WebAssembly zero-GC sem arquivos GLB, alternando instantaneamente para o modo corrida quadrúpede.',
        }[lang]
    elif bare_path == 'download':
        desc = {
            'en': f"Download official Xu v{xu_version} compiler SDK and toolchain for macOS, Linux, and Windows with SHA-256 verification.",
            'zh': f"下载官方 Xu (v{xu_version}) 编译器 SDK 与工具链，支持 macOS、Linux 与 Windows，并附带 SHA-256 校验和。",
            'zh-tw': f"下載官方 Xu (v{xu_version}) 編譯器 SDK 與工具鏈，支援 macOS、Linux 與 Windows 並附 SHA-256 校驗碼。",
            'ja': f"macOS・Linux・Windows 向けの公式 Xu v{xu_version} コンパイラ SDK とツールチェーンをダウンロード（SHA-256 検証付き）。",
            'ko': f"macOS, Linux, Windows용 공식 Xu v{xu_version} 컴파일러 SDK 및 툴체인을 다운로드하세요 (SHA-256 검증 지원).",
            'es': f"Descarga el SDK y la cadena de herramientas oficiales de Xu v{xu_version} para macOS, Linux y Windows con verificación SHA-256.",
            'fr': f"Téléchargez le SDK et la chaîne d’outils officiels Xu v{xu_version} pour macOS, Linux et Windows avec vérification SHA-256.",
            'de': f"Offizielles Xu v{xu_version} Compiler-SDK und Toolchain für macOS, Linux und Windows mit SHA-256-Prüfsummen herunterladen.",
            'ru': f"Скачайте официальный SDK и инструментарий Xu v{xu_version} для macOS, Linux и Windows с проверкой контрольных сумм SHA-256.",
            'pt-br': f"Baixe o SDK e toolchain oficiais do Xu v{xu_version} para macOS, Linux e Windows com verificação SHA-256.",
        }[lang]
    elif bare_path == 'releases':
        desc = {
            'en': f"Release history, compiler improvements, standard library updates, and migration notes for Xu through v{xu_version}.",
            'zh': f"Xu 编程语言历史版本发布记录：汇总至 v{xu_version} 的编译器演进、标准库更新、修复项与迁移说明。",
            'zh-tw': f"Xu 程式語言版本釋出記錄：彙整至 v{xu_version} 的編譯器演進、標準函式庫更新與遷移說明。",
            'ja': f"Xu v{xu_version} までのリリース履歴、コンパイラ改善、標準ライブラリ更新、移行ガイド一覧。",
            'ko': f"Xu v{xu_version}까지의 릴리스 기록, 컴파일러 개선 사항, 표준 라이브러리 업데이트 및 마이그레이션 안내.",
            'es': f"Historial de versiones, mejoras del compilador, actualizaciones de biblioteca estándar y notas de migración de Xu hasta v{xu_version}.",
            'fr': f"Historique des versions, améliorations du compilateur et notes de migration de Xu jusqu’à la v{xu_version}.",
            'de': f"Versionsverlauf, Compiler-Verbesserungen, Standardbibliothek-Updates und Migrationshinweise für Xu bis v{xu_version}.",
            'ru': f"История выпусков Xu до версии v{xu_version}: улучшения компилятора, обновления стандартной библиотеки и заметки по миграции.",
            'pt-br': f"Histórico de lançamentos, melhorias no compilador, atualizações da biblioteca padrão e notas de migração do Xu até a v{xu_version}.",
        }[lang]
    elif bare_path == 'docs':
        desc = {
            'en': f"Xu v{xu_version} documentation hub: quickstart, 16-lesson tutorial, language specification, OS and AI guides, CLI tools, and stdlib API.",
            'zh': f"Xu (v{xu_version}) 文档中心：快速起步、16 课实战教程、语言规范、操作系统与 AI 研发指南、工具链与标准库 API。",
            'zh-tw': f"Xu (v{xu_version}) 文件中心：快速開始、16 課實戰教學、語言規範、作業系統與 AI 研發指南、CLI 工具與標準函式庫 API。",
            'ja': f"Xu v{xu_version} ドキュメントハブ：クイックスタート、全16回チュートリアル、言語仕様、OS/AI 開発ガイド、CLI と標準ライブラリ API。",
            'ko': f"Xu v{xu_version} 문서 허브: 빠른 시작, 16강 튜토리얼, 언어 사양, OS·AI 개발 가이드, CLI 도구 및 표준 라이브러리 API.",
            'es': f"Centro de documentación de Xu v{xu_version}: inicio rápido, tutorial de 16 lecciones, especificación del lenguaje, guías de SO e IA y API estándar.",
            'fr': f"Centre de documentation Xu v{xu_version} : démarrage rapide, tutoriel en 16 leçons, spécification du langage, guides OS/IA, CLI et API standard.",
            'de': f"Xu v{xu_version} Dokumentationszentrum: Schnelleinstieg, 16-Lektionen-Tutorial, Sprachspezifikation, OS-/KI-Leitfäden, CLI und Standard-API.",
            'ru': f"Центр документации Xu v{xu_version}: быстрый старт, учебник из 16 уроков, спецификация языка, руководства по ОС и ИИ, CLI и API.",
            'pt-br': f"Central de documentação do Xu v{xu_version}: início rápido, tutorial de 16 lições, especificação da linguagem, guias de SO/IA, CLI e API.",
        }[lang]
    elif bare_path == 'docs/start':
        desc = {
            'en': f"Get started with Xu v{xu_version}: language introduction, environment setup, and writing and compiling your first zero-GC program.",
            'zh': f"Xu (v{xu_version}) 快速起步：语言介绍、环境配置与编写编译第一个零 GC 程序。",
            'zh-tw': f"Xu (v{xu_version}) 快速開始：語言介紹、環境設定與編寫編譯第一個零 GC 程式。",
            'ja': f"Xu v{xu_version} 入門ガイド：言語概要、環境構築、最初のゼロ GC プログラムの作成とネイティブコンパイル。",
            'ko': f"Xu v{xu_version} 빠른 시작: 언어 소개, 환경 설정 및 첫 번째 제로 GC 프로그램 작성·컴파일.",
            'es': f"Primeros pasos con Xu v{xu_version}: introducción al lenguaje, configuración del entorno y compilación de tu primer programa sin GC.",
            'fr': f"Bien démarrer avec Xu v{xu_version} : présentation du langage, configuration et compilation de votre premier programme zéro GC.",
            'de': f"Erste Schritte mit Xu v{xu_version}: Spracheinführung, Einrichtung der Umgebung und erstes Programm ohne Garbage Collector.",
            'ru': f"Начало работы с Xu v{xu_version}: обзор языка, настройка окружения и компиляция первой программы без сборщика мусора.",
            'pt-br': f"Primeiros passos com Xu v{xu_version}: introdução à linguagem, configuração de ambiente e compilação do primeiro programa sem GC.",
        }[lang]
    elif bare_path == 'docs/os':
        desc = ('Build a freestanding Xu kernel for x64, ARM64, RISC-V 64, or UEFI. Explore ELF output, memory-mapped I/O, ACPI/PCI, and core hardware APIs.'
                if lang != 'zh' else '使用 Xu 构建 x64、ARM64、RISC-V 64 或 UEFI 裸机内核，了解 ELF 产物、内存映射 I/O、ACPI/PCI 与核心硬件 API。')
    elif bare_path == 'docs/ai':
        desc = ('Pure-Xu AI stack in Xu v' + xu_version + ': #tensor primitives, MIR SIMD fusion, multi-core CPU (--threads N) & Metal/CUDA/Vulkan GPU inference, VLM, GBNF, training, and Agent/RAG packages.'
                if lang != 'zh' else 'Xu v' + xu_version + ' 纯 Xu 全栈 AI 体系：#tensor 数值原语、MIR SIMD 融合、多核 CPU (--threads N) 与 Metal/CUDA/Vulkan GPU 推理、VLM、GBNF、微调及 Agent/RAG 扩展包。')
    elif bare_path.startswith('docs/faq'):
        desc = {
            'en': "Xu FAQ: installation, errors, concurrency, bare-metal OS, desktop & mobile UI, testing, AI/GPU, XACP, and stability.",
            'zh': "Xu 常见问题：安装更新、错误处理、并发模型、裸机与内核、桌面与移动端 UI、测试工具链、AI/GPU、XACP 与稳定性。",
            'zh-tw': "Xu 常見問題：安裝更新、錯誤處理、並發模型、裸機與核心、桌面與行動端 UI、測試工具鏈、AI/GPU、XACP 與穩定性。",
            'ja': "Xu FAQ：インストール、エラー処理、並行性、ベアメタル OS、デスクトップ・モバイル UI、テスト、AI/GPU、XACP、安定性。",
            'ko': "Xu FAQ: 설치, 오류 처리, 동시성, 베어메탈 OS, 데스크톱·모바일 UI, 테스트, AI/GPU, XACP 및 안정성.",
            'es': "Preguntas frecuentes de Xu: instalación, errores, concurrencia, SO bare-metal, UI móvil y de escritorio, pruebas, AI y XACP.",
            'fr': "FAQ Xu : installation, erreurs, concurrence, OS bare-metal, UI bureau et mobile, tests, IA/GPU, XACP et stabilité.",
            'de': "Xu FAQ: Installation, Fehlerbehandlung, Nebenläufigkeit, Bare-Metal-OS, Desktop/Mobile-UI, Tests, KI/GPU, XACP.",
            'ru': "Частые вопросы по Xu: установка, ошибки, конкурентность, ОС bare-metal, UI для ПК и мобильных, тесты, ИИ/GPU, XACP.",
            'pt-br': "Perguntas frequentes do Xu: instalação, erros, concorrência, SO bare-metal, UI desktop e mobile, testes, IA/GPU e XACP.",
        }[lang]
    elif bare_path.startswith('docs/tutorial'):
        desc = {
            'en': f"{title} — Hands-on step-by-step tutorial for the Xu programming language, covering syntax, ownership, concurrency, and systems networking.",
            'zh': f"{title} — Xu 编程语言实战系列教程，系统讲解语法结构、所有权机制、高并发通道与系统级网络编程。",
            'zh-tw': f"{title} — Xu 程式語言實戰教學課程，系統講解語法結構、所有權機制、高並行通道與系統級網路編程。",
            'ja': f"{title} — 構文、所有権、チャネル並行処理、システムネットワークを段階的に学ぶ Xu 実践チュートリアル。",
            'ko': f"{title} — 문법, 소유권, 채널 동시성 및 시스템 네트워킹을 단계별로 다루는 Xu 실전 튜토리얼.",
            'es': f"{title} — Tutorial práctico paso a paso de Xu sobre sintaxis, propiedad, concurrencia y programación de red.",
            'fr': f"{title} — Tutoriel pratique Xu étape par étape couvrant la syntaxe, la propriété, la concurrence et le réseau système.",
            'de': f"{title} — Praxisnahes Schritt-für-Schritt-Tutorial zu Xu über Syntax, Eigentum, Nebenläufigkeit und Systemnetzwerke.",
            'ru': f"{title} — Пошаговое практическое руководство по Xu: синтаксис, владение, конкурентность и системные сети.",
            'pt-br': f"{title} — Tutorial prático passo a passo de Xu cobrindo sintaxe, propriedade, concorrência e redes de sistema.",
        }[lang]
    elif bare_path.startswith('docs/lang'):
        desc = {
            'en': f"{title} — Official language specification, memory model, concurrency architecture, and formal grammar for Xu.",
            'zh': f"{title} — Xu 编程语言官方规范：语法定义、内存模型与所有权语义、并发调度架构与 EBNF 文法。",
            'zh-tw': f"{title} — Xu 程式語言官方規範：語法定義、記憶體模型與所有權語意、並行排程架構與 EBNF 文法。",
            'ja': f"{title} — Xu 公式言語仕様：構文定義、メモリモデルと所有権、並行実行アーキテクチャと EBNF 文法。",
            'ko': f"{title} — Xu 공식 언어 사양: 문법 정의, 메모리 모델과 소유권, 동시성 아키텍처 및 EBNF 형식 문법.",
            'es': f"{title} — Especificación oficial del lenguaje Xu: sintaxis, modelo de memoria, concurrencia y gramática EBNF.",
            'fr': f"{title} — Spécification officielle du langage Xu : syntaxe, modèle mémoire, concurrence et grammaire EBNF.",
            'de': f"{title} — Offizielle Sprachspezifikation für Xu: Syntax, Speichermodell, Nebenläufigkeit und EBNF-Grammatik.",
            'ru': f"{title} — Официальная спецификация языка Xu: синтаксис, модель памяти, конкурентность и грамматика EBNF.",
            'pt-br': f"{title} — Especificação oficial da linguagem Xu: sintaxe, modelo de memória, concorrência e gramática EBNF.",
        }[lang]
    elif bare_path == 'ecosystem':
        desc = (
            'Xu Ecosystem Directory: XUOS microkernel OS, xum media/AI engine, Nexus 2D/3D game engine, Horizon browser & WebView, XUN notation, XUUI design system, and 55 official packages.'
            if lang != 'zh' else
            'Xu 全生态矩阵总览：XUOS 微内核操作系统、xum 音视频与 AI 引擎、Nexus 2D/3D 游戏引擎、Horizon 浏览器与 WebView、XUN 配置记法、XUUI 设计系统与 55 个官方扩展包。'
        )
    elif bare_path == 'brand':
        desc = (
            'Official Xu Visual Identity (VI v2.6.0) brand kit: Obsidian & Paper color system, #import syntax palette, Oracle Totem SVG lockups, and sub-brand marks.'
            if lang != 'zh' else
            'Xu 官方视觉识别系统 (VI v2.6.0) 品牌规范与下载中心：曜石黑与宣纸白双模色板、#import 语法高亮专色、甲骨图腾 SVG 组合与子品牌标识。'
        )
    elif bare_path.startswith('docs'):
        desc = {
            'en': f"{title} — Official Xu v{xu_version} engineering documentation, tooling reference, and runtime guarantees.",
            'zh': f"{title} — Xu v{xu_version} 官方研发文档、工具链参考与运行时边界说明。",
            'zh-tw': f"{title} — Xu v{xu_version} 官方研發文件、工具鏈參考與執行期邊界說明。",
            'ja': f"{title} — Xu v{xu_version} 公式ドキュメント、ツールチェーンリファレンスおよび実行時ガイド。",
            'ko': f"{title} — Xu v{xu_version} 공식 문서, 툴체인 레퍼런스 및 런타임 가이드.",
            'es': f"{title} — Documentación oficial de Xu v{xu_version}, referencia de herramientas y guías del entorno.",
            'fr': f"{title} — Documentation officielle de Xu v{xu_version}, référence d’outillage et guides d’exécution.",
            'de': f"{title} — Offizielle Xu v{xu_version} Dokumentation, Werkzeug-Referenz und Laufzeit-Leitfäden.",
            'ru': f"{title} — Официальная документация Xu v{xu_version}, справочник инструментов и руководства.",
            'pt-br': f"{title} — Documentação oficial do Xu v{xu_version}, referência de ferramentas e guias de execução.",
        }[lang]
    elif bare_path == 'api/preview' or bare_path.startswith('api/preview/'):
        desc = (f'Unreleased Xu development API reference: {title}. Use the SDK version and source digest shown on the page.'
                if lang != 'zh' else f'Xu 开发预览 API：{title}。尚未发布，请使用页面标明的 SDK 版本与源码摘要。')
    elif bare_path == 'api/xacp':
        if lang == 'en':
            desc = f"Xu v{xu_version} SDK #xacp control core: POSIX native stdio/TCP, proc.output, Screen attach, PNG screenshots, and XAR1 ui.record pass smoke checks; Windows timed stdio unverified."
        elif lang in ('zh', 'zh-tw'):
            desc = f"Xu v{xu_version} SDK #xacp 控制协议：POSIX 原生 stdio/TCP、proc.output、Screen 附着、PNG 截图与 XAR1 采样已过冒烟；Windows 限时 stdio 仍待验。"
        else:
            desc = f"Xu v{xu_version} SDK #xacp safety core: sessions, permissions, XUN checks, and frame limits."
    elif bare_path.startswith('api'):
        desc = (f"Official API reference for {title} in the Xu v{xu_version} standard library and extended package ecosystem."
                if lang != 'zh' else f"Xu 编程语言 (v{xu_version}) 标准库与扩展包官方 API 参考文档：{title}。")
    elif bare_path == 'blog':
        desc = (
            "Engineering blog, release notes, compiler deep dives, and ecosystem milestones from the Xu programming language team."
            if lang != 'zh' else
            "Xu 编程语言团队官方技术博客：版本发布说明、编译器架构演进与生态动态。"
        )
    elif bare_path.startswith('blog/'):
        desc = _extract_blog_description(body, title, lang)
    else:
        desc = {
            'en': f"{title} — Xu Programming Language documentation, guides, and tools.",
            'zh': f"{title} — Xu 编程语言文档、指南与工具参考。",
            'zh-tw': f"{title} — Xu 程式語言文件、指南與工具參考。",
            'ja': f"{title} — Xu プログラミング言語のドキュメント・ガイド・ツール。",
            'ko': f"{title} — Xu 프로그래밍 언어 문서, 가이드 및 도구.",
            'es': f"{title} — Documentación, guías y herramientas del lenguaje Xu.",
            'fr': f"{title} — Documentation, guides et outils du langage Xu.",
            'de': f"{title} — Dokumentation, Leitfäden und Werkzeuge für Xu.",
            'ru': f"{title} — Документация, руководства и инструменты языка Xu.",
            'pt-br': f"{title} — Documentação, guias e ferramentas da linguagem Xu.",
        }[lang]

    keywords = META_KEYWORDS.get(lang, META_KEYWORDS['en'])
    og_image_alt = OG_IMAGE_ALT.get(lang, OG_IMAGE_ALT['en'])
    og_type = "website" if bare_path in ('', 'playground', 'benchmarks', 'mascot', 'download', 'releases', 'ecosystem', 'brand', '404') else "article"
    og_locale = OG_LOCALES.get(lang, 'en_US')
    og_image = f"{origin}/img/og-card.png"
    publisher_obj = {
        "@type": "Organization",
        "@id": f"{origin}/#organization",
        "name": "Xu Programming Language",
        "url": f"{origin}/",
        "logo": f"{origin}/xu_classic.svg"
    }
    author_obj = {
        "@type": "Organization",
        "@id": f"{origin}/#organization",
        "name": "Xu Programming Language Organization",
        "url": f"{origin}/"
    }

    faq_parser = FAQParser()
    faq_parser.feed(body)
    faq_entities = faq_parser.entities

    def make_breadcrumbs_schema(origin_url: str, crumbs: list[tuple[str, str]]) -> dict:
        return {
            "@type": "BreadcrumbList",
            "itemListElement": [
                {
                    "@type": "ListItem",
                    "position": i + 1,
                    "name": name,
                    "item": f"{origin_url}{path.rstrip('/')}/" if path != '/' else f"{origin_url}/"
                }
                for i, (name, path) in enumerate(crumbs)
            ]
        }

    in_lang_code = IN_LANGUAGES.get(lang, 'en')
    home_lbl = BREADCRUMB_HOME.get(lang, 'Home')
    docs_lbl = BREADCRUMB_DOCS.get(lang, 'Docs')
    blog_lbl = BREADCRUMB_BLOG.get(lang, 'Blog')
    home_target = f'/{lang}' if lang != 'en' else '/'
    self_path = (f'/{lang}/' if lang != 'en' else '/') + bare_path

    if not bare_path:
        schema = {
            "@context": "https://schema.org",
            "@graph": [
                {
                    "@type": "WebSite",
                    "@id": f"{origin}/#website",
                    "url": f"{origin}/",
                    "name": "Xu Programming Language",
                    "alternateName": ["序语言", "xulang"],
                    "description": desc,
                    "inLanguage": ["en", "zh-CN", "zh-TW", "ja", "ko", "es", "fr", "de", "ru", "pt-BR"],
                    "potentialAction": {
                        "@type": "SearchAction",
                        "target": {
                            "@type": "EntryPoint",
                            "urlTemplate": f"{origin}/api/?q={{search_term_string}}"
                        },
                        "query-input": "required name=search_term_string"
                    }
                },
                {
                    "@type": "Organization",
                    "@id": f"{origin}/#organization",
                    "name": "Xu Programming Language Organization",
                    "url": f"{origin}/",
                    "logo": f"{origin}/xu_classic.svg",
                    "sameAs": [
                        "https://github.com/xulang-org",
                        "https://x.com/xulang_org"
                    ]
                },
                {
                    "@type": "SoftwareApplication",
                    "@id": f"{origin}/#software",
                    "name": "Xu",
                    "alternateName": "序语言",
                    "operatingSystem": "macOS, Linux, Windows, WebAssembly",
                    "applicationCategory": "DeveloperApplication",
                    "softwareVersion": xu_version,
                    "license": "https://github.com/xulang-org/xu/blob/main/LICENSE",
                    "offers": {
                        "@type": "Offer",
                        "price": "0",
                        "priceCurrency": "USD"
                    }
                },
                {
                    "@type": "FAQPage",
                    "@id": f"{origin}/#faq",
                    "name": "Xu FAQ",
                    "mainEntity": faq_entities
                }
            ]
        }
    elif bare_path == 'docs/faq':
        docs_target = f'/{lang}/docs' if lang != 'en' else '/docs'
        doc_crumbs = [(home_lbl, home_target), (docs_lbl, docs_target), (title, self_path)]
        schema = {
            "@context": "https://schema.org",
            "@graph": [
                {
                    "@type": "FAQPage",
                    "headline": title,
                    "description": desc,
                    "url": canonical_url,
                    "inLanguage": in_lang_code,
                    "mainEntity": faq_entities,
                    "publisher": publisher_obj
                },
                make_breadcrumbs_schema(origin, doc_crumbs)
            ]
        }
    elif bare_path.startswith('api'):
        api_target = '/zh/api' if lang == 'zh' else '/api'
        api_crumbs = [(home_lbl, home_target), ('API', api_target)]
        if bare_path == 'api':
            primary_node = {
                "@type": "CollectionPage",
                "headline": title,
                "name": title,
                "description": desc,
                "url": canonical_url,
                "mainEntityOfPage": canonical_url,
                "inLanguage": in_lang_code,
                "image": og_image,
                "programmingLanguage": "Xu",
                "softwareVersion": xu_version,
                "publisher": publisher_obj
            }
        else:
            api_crumbs.append((title, self_path))
            primary_node = {
                "@type": ["TechArticle", "APIReference"],
                "headline": title,
                "name": title,
                "description": desc,
                "url": canonical_url,
                "mainEntityOfPage": canonical_url,
                "inLanguage": in_lang_code,
                "image": og_image,
                "author": author_obj,
                "programmingLanguage": "Xu",
                "softwareVersion": xu_version,
                "targetPlatform": ["Linux", "macOS", "Windows", "WebAssembly"],
                "publisher": publisher_obj
            }
        schema = {
            "@context": "https://schema.org",
            "@graph": [
                primary_node,
                make_breadcrumbs_schema(origin, api_crumbs)
            ]
        }
    elif bare_path.startswith('docs'):
        docs_target = f'/{lang}/docs' if lang != 'en' else '/docs'
        doc_crumbs = [(home_lbl, home_target), (docs_lbl, docs_target)]
        if bare_path == 'docs':
            primary_node = {
                "@type": "CollectionPage",
                "headline": title,
                "name": title,
                "description": desc,
                "url": canonical_url,
                "mainEntityOfPage": canonical_url,
                "inLanguage": in_lang_code,
                "image": og_image,
                "publisher": publisher_obj
            }
        else:
            doc_crumbs.append((title, self_path))
            primary_node = {
                "@type": "TechArticle",
                "headline": title,
                "description": desc,
                "url": canonical_url,
                "mainEntityOfPage": canonical_url,
                "inLanguage": in_lang_code,
                "image": og_image,
                "author": author_obj,
                "programmingLanguage": "Xu",
                "softwareVersion": xu_version,
                "publisher": publisher_obj
            }
        schema = {
            "@context": "https://schema.org",
            "@graph": [
                primary_node,
                make_breadcrumbs_schema(origin, doc_crumbs)
            ]
        }
    elif bare_path.startswith('blog'):
        blog_target = '/zh/blog' if lang == 'zh' else '/blog'
        blog_crumbs = [(home_lbl, home_target), (blog_lbl, blog_target)]
        if bare_path == 'blog':
            primary_node = {
                "@type": "Blog",
                "headline": title,
                "name": title,
                "description": desc,
                "url": canonical_url,
                "mainEntityOfPage": canonical_url,
                "inLanguage": in_lang_code,
                "image": og_image,
                "publisher": publisher_obj
            }
        else:
            blog_crumbs.append((title, self_path))
            primary_node = {
                "@type": "BlogPosting",
                "headline": title,
                "description": desc,
                "url": canonical_url,
                "mainEntityOfPage": canonical_url,
                "inLanguage": in_lang_code,
                "image": og_image,
                "author": author_obj,
                "publisher": publisher_obj
            }
            pub_date = _extract_blog_date(body)
            if pub_date:
                primary_node["datePublished"] = pub_date
        schema = {
            "@context": "https://schema.org",
            "@graph": [
                primary_node,
                make_breadcrumbs_schema(origin, blog_crumbs)
            ]
        }
    elif route == '/404':
        schema = {
            "@context": "https://schema.org",
            "@type": "WebPage",
            "headline": title,
            "description": desc,
            "url": canonical_url,
            "inLanguage": in_lang_code,
            "publisher": publisher_obj
        }
    else:
        schema = {
            "@context": "https://schema.org",
            "@graph": [
                {
                    "@type": "WebPage",
                    "headline": title,
                    "name": title,
                    "description": desc,
                    "url": canonical_url,
                    "mainEntityOfPage": canonical_url,
                    "inLanguage": in_lang_code,
                    "image": og_image,
                    "publisher": publisher_obj
                },
                make_breadcrumbs_schema(origin, [(home_lbl, home_target), (title, self_path)])
            ]
        }

    schema_json_ld = f'<script type="application/ld+json">\n{json.dumps(schema, ensure_ascii=False, indent=2)}\n  </script>'
    page_title = format_page_title(title, bare_path)

    return {
        'page_title': escape(page_title),
        'meta_description': escape(desc, quote=True),
        'meta_keywords': escape(keywords, quote=True),
        'robots_meta': robots_meta,
        'og_image_alt': escape(og_image_alt, quote=True),
        'canonical_url': canonical_url,
        'og_type': og_type,
        'og_locale': og_locale,
        'schema_json_ld': schema_json_ld,
        **urls
    }


def doc_breadcrumbs(route: str, en: bool | str | None = None, root: Path | None = None) -> str:
    lang = detect_lang(route, en)
    resolved_root = root or Path(__file__).resolve().parents[1]
    prefix = f'/{lang}' if lang != 'en' else ''
    rel = route.removeprefix(prefix + '/docs').strip('/')
    group_name = ''
    item_name = ''
    group_labels = DOC_GROUPS_LANGS.get(lang, DOC_GROUPS_LANGS['en'])
    doc_labels = DOC_LABELS_LANGS.get(lang, {})

    for _icon, zh_g, en_g, links in DOC_GROUPS:
        for href, zh, english in links:
            if href == rel:
                group_name = group_labels.get(zh_g, english if lang == 'en' else zh_g)
                item_name = doc_labels.get(href, english if lang == 'en' else zh)
                break
        if item_name:
            break
    if not item_name:
        return ''
    docs_title = "Docs" if lang in ('en', 'es', 'fr', 'de', 'pt-br') else ("文档" if lang == 'zh' else ("文件" if lang == 'zh-tw' else ("ドキュメント" if lang == 'ja' else ("문서" if lang == 'ko' else "Документация"))))
    aria_label = "Documentation hierarchy" if lang == 'en' else ("文档层级导航" if lang == 'zh' else "Hierarchy")
    docs_href = f'{prefix}/docs' if (resolved_root / f'content/{lang}/docs/index.html').is_file() else f'{prefix}/docs/start'
    return (
        f'<nav class="doc-breadcrumbs" aria-label="{aria_label}">'
        f'<a href="{docs_href}">{docs_title}</a>'
        f'<span class="sep" aria-hidden="true">/</span>'
        f'<span>{escape(group_name)}</span>'
        f'<span class="sep" aria-hidden="true">/</span>'
        f'<span aria-current="page">{escape(item_name)}</span>'
        f'</nav>'
    )


def doc_pagination(route: str, en: bool | str | None = None) -> str:
    lang = detect_lang(route, en)
    prefix = f'/{lang}' if lang != 'en' else ''
    rel = route.removeprefix(prefix + '/docs').strip('/')
    doc_labels = DOC_LABELS_LANGS.get(lang, {})

    prev_word = {'zh': '← 上一篇', 'zh-tw': '← 上一篇', 'ja': '← 前へ', 'ko': '← 이전', 'es': '← Anterior', 'fr': '← Précédent', 'de': '← Zurück', 'ru': '← Назад', 'pt-br': '← Anterior'}.get(lang, '← Previous')
    next_word = {'zh': '下一篇 →', 'zh-tw': '下一篇 →', 'ja': '次へ →', 'ko': '다음 →', 'es': 'Siguiente →', 'fr': 'Suivant →', 'de': 'Weiter →', 'ru': 'Далее →', 'pt-br': 'Próximo →'}.get(lang, 'Next →')

    for _icon, _zh_g, _en_g, links in DOC_GROUPS:
        for i, (href, zh, english) in enumerate(links):
            if href == rel:
                prev_link = links[i - 1] if i > 0 else None
                next_link = links[i + 1] if i + 1 < len(links) else None
                if not prev_link and not next_link:
                    return ''
                prev_html = ''
                if prev_link:
                    p_href, p_zh, p_en = prev_link
                    p_label = doc_labels.get(p_href, p_en if lang == 'en' else p_zh)
                    prev_html = (
                        f'<a class="doc-pagination-link prev" href="{escape(_doc_href(p_href, lang))}/">'
                        f'<span class="doc-pagination-sub">{prev_word}</span>'
                        f'<span class="doc-pagination-title">{escape(p_label)}</span>'
                        f'</a>'
                    )
                next_html = ''
                if next_link:
                    n_href, n_zh, n_en = next_link
                    n_label = doc_labels.get(n_href, n_en if lang == 'en' else n_zh)
                    next_html = (
                        f'<a class="doc-pagination-link next" href="{escape(_doc_href(n_href, lang))}/">'
                        f'<span class="doc-pagination-sub">{next_word}</span>'
                        f'<span class="doc-pagination-title">{escape(n_label)}</span>'
                        f'</a>'
                    )
                return f'<nav class="doc-pagination" aria-label="Pagination">{prev_html}{next_html}</nav>'
    return ''


NAV_TAB_LABELS = {
    'en': ('Docs', 'API', 'Playground', 'Benchmarks', 'Download', 'Blog'),
    'zh': ('文档', 'API', '演练场', '横测', '下载', '博客'),
    'zh-tw': ('文件', 'API', '演練場', '效能評測', '下載', '部落格'),
    'ja': ('ドキュメント', 'API', 'プレイグラウンド', 'ベンチマーク', 'ダウンロード', 'ブログ'),
    'ko': ('문서', 'API', '플레이그라운드', '벤치마크', '다운로드', '블로그'),
    'es': ('Docs', 'API', 'Playground', 'Benchmarks', 'Descargar', 'Blog'),
    'fr': ('Docs', 'API', 'Bac à sable', 'Performances', 'Télécharger', 'Blog'),
    'de': ('Docs', 'API', 'Playground', 'Benchmarks', 'Download', 'Blog'),
    'ru': ('Документация', 'API', 'Песочница', 'Бенчмарки', 'Скачать', 'Блог'),
    'pt-br': ('Docs', 'API', 'Playground', 'Benchmarks', 'Baixar', 'Blog'),
}


DOC_TOC_LABELS = {
    'en': 'On this page',
    'zh': '本页目录',
    'zh-tw': '本頁目錄',
    'ja': 'このページの内容',
    'ko': '이 페이지의 내용',
    'es': 'En esta página',
    'fr': 'Sur cette page',
    'de': 'Auf dieser Seite',
    'ru': 'На этой странице',
    'pt-br': 'Nesta página',
}

_H2_RE = re.compile(r'(?s)<h2(\s[^>]*)?>(.*?)</h2>')
_ID_ATTR_RE = re.compile(r'\bid\s*=\s*(?:"([^"]*)"|\'([^\']*)\')')


def _build_doc_toc(body: str, lang: str) -> tuple[str, str]:
    used_ids = {
        g1 or g2
        for g1, g2 in _ID_ATTR_RE.findall(body)
        if (g1 or g2)
    }
    toc_items: list[tuple[str, str]] = []
    counter = 0

    def assign_h2(match: re.Match[str]) -> str:
        nonlocal counter
        attrs = match.group(1) or ''
        inner = match.group(2)
        plain_text = ' '.join(unescape(re.sub(r'<[^>]+>', '', inner)).split())
        id_match = _ID_ATTR_RE.search(attrs)
        if id_match:
            hid = id_match.group(1) if id_match.group(1) is not None else id_match.group(2)
            if hid:
                used_ids.add(hid)
                toc_items.append((hid, plain_text))
                return match.group(0)
        slug = re.sub(r'[^a-z0-9]+', '-', plain_text.lower()).strip('-')
        if not slug or slug in used_ids:
            counter += 1
            while f'section-{counter}' in used_ids:
                counter += 1
            hid = f'section-{counter}'
        else:
            hid = slug
        used_ids.add(hid)
        toc_items.append((hid, plain_text))
        return f'<h2 id="{escape(hid, quote=True)}"{attrs}>{inner}</h2>'

    updated_body = _H2_RE.sub(assign_h2, body)
    if len(toc_items) < 3:
        return body, ''
    label = DOC_TOC_LABELS.get(lang, DOC_TOC_LABELS['en'])
    items = ''.join(
        f'<li><a href="#{escape(hid, quote=True)}">{escape(text)}</a></li>'
        for hid, text in toc_items
    )
    toc_html = (
        f'<nav class="doc-toc" aria-label="{escape(label, quote=True)}">'
        f'<p class="doc-toc-title">{escape(label)}</p>'
        f'<ol>{items}</ol></nav>'
    )
    return updated_body, toc_html


def build_ecosystem_switcher(lang: str, root: Path | None = None) -> str:
    """Render the unified header Ecosystem Switcher dropdown from templates/ecosystem.json."""
    resolved = root or Path(__file__).resolve().parents[1]
    eco_file = resolved / 'templates/ecosystem.json'
    is_zh = lang in ('zh', 'zh-tw')
    if eco_file.is_file():
        ecosystem = json.loads(eco_file.read_text(encoding='utf-8'))
        sites = ecosystem.get('sites', [])
    else:
        sites = [
            {'id': 'xu', 'name': 'XU', 'domain': 'https://xulang.org', 'version': '', 'locales': ['en', 'zh'], 'label': {'en': 'XU Language', 'zh': 'XU 语言'}, 'tagline': {'en': 'Systems language & WASM playground', 'zh': '系统编程语言与 WASM 演练场'}},
            {'id': 'os', 'name': 'XUOS', 'domain': 'https://os.xulang.org', 'version': '', 'locales': ['en', 'zh'], 'label': {'en': 'XUOS', 'zh': 'XUOS 操作系统'}, 'tagline': {'en': 'Capability microkernel OS', 'zh': '能力微内核操作系统'}},
            {'id': 'xum', 'name': 'xum', 'domain': 'https://xum.xulang.org', 'version': '', 'locales': ['en', 'zh'], 'label': {'en': 'xum', 'zh': 'xum 媒体引擎'}, 'tagline': {'en': 'GPU media & AI engine', 'zh': 'GPU 音视频与 AI 引擎'}},
            {'id': 'nexus', 'name': 'Nexus Engine', 'domain': 'https://nexus.xulang.org', 'version': '', 'locales': ['en', 'zh'], 'label': {'en': 'Nexus Engine', 'zh': 'Nexus 游戏引擎'}, 'tagline': {'en': '2D/3D game engine in Xu', 'zh': '纯 Xu 2D/3D 游戏引擎'}},
            {'id': 'horizon', 'name': 'Horizon', 'domain': 'https://horizon.xulang.org', 'version': '', 'locales': ['en', 'zh'], 'label': {'en': 'Horizon Browser', 'zh': 'Horizon 浏览器'}, 'tagline': {'en': 'Pure-Xu browser & WebView', 'zh': '纯 Xu 浏览器与 WebView'}},
            {'id': 'xun', 'name': 'XUN', 'domain': 'https://xun.xulang.org', 'version': '', 'locales': ['en', 'zh'], 'label': {'en': 'XUN Notation', 'zh': 'XUN 配置记法'}, 'tagline': {'en': 'Unquoted config notation', 'zh': '无引号现代配置记法'}},
            {'id': 'ui', 'name': 'XUUI', 'domain': 'https://ui.xulang.org', 'version': '', 'locales': ['en', 'zh'], 'label': {'en': 'XUUI Design', 'zh': 'XUUI 设计系统'}, 'tagline': {'en': 'Design tokens & components', 'zh': '设计规范与组件展厅'}},
        ]

    by_id = {s['id']: s for s in sites}
    columns = [
        [
            ('核心与语言' if is_zh else 'Core & Language', ['xu']),
            ('规范与设计' if is_zh else 'Standards & UI', ['xun', 'ui']),
        ],
        [
            ('系统与引擎' if is_zh else 'Systems & Engines', ['os', 'xum', 'nexus', 'horizon']),
        ],
    ]
    cols: list[str] = []
    for col_groups in columns:
        group_blocks: list[str] = []
        for g_title, ids in col_groups:
            items: list[str] = []
            for sid in ids:
                s = by_id.get(sid)
                if not s:
                    continue
                if sid == 'xu':
                    href = f'/{lang}/' if lang != 'en' else '/'
                else:
                    href = s['domain'].rstrip('/') + ('/zh/' if (is_zh and 'zh' in s.get('locales', [])) else '/')
                cur = ' aria-current="true"' if sid == 'xu' else ''
                ver = f"v{escape(str(s['version']))}" if s.get('version') else ''
                lbl_obj = s.get('label', s['name'])
                lbl = lbl_obj.get('zh' if is_zh else 'en', s['name']) if isinstance(lbl_obj, dict) else str(lbl_obj)
                tag_obj = s.get('short_tagline') or s.get('tagline', '')
                tag = tag_obj.get('zh' if is_zh else 'en', '') if isinstance(tag_obj, dict) else str(tag_obj)
                items.append(
                    f'<a class="xu-eco-item" href="{escape(href)}"{cur}>'
                    '<span class="xu-eco-item-head">'
                    f'<span class="xu-eco-item-name">{escape(lbl)}</span>'
                    f'<span class="xu-eco-item-ver" data-eco-ver="{escape(sid)}">{ver}</span>'
                    '</span>'
                    f'<span class="xu-eco-item-desc">{escape(tag)}</span>'
                    '</a>'
                )
            group_blocks.append(f'<div class="xu-eco-group"><p class="xu-eco-group-title">{escape(g_title)}</p>{"".join(items)}</div>')
        cols.append(f'<div class="xu-eco-col">{"".join(group_blocks)}</div>')

    trigger_lbl = '生态' if is_zh else 'Ecosystem'
    all_href = '/zh/ecosystem/' if lang == 'zh' else '/ecosystem/'
    all_lbl = '探索完整生态 →' if is_zh else 'Explore full ecosystem →'
    brand_href = '/zh/brand/' if lang == 'zh' else '/brand/'
    brand_lbl = '品牌规范 & VI' if is_zh else 'Brand & VI Kit'
    return (
        '<div class="xu-eco-switcher">'
        '<button type="button" class="xu-eco-trigger" id="xu-eco-btn" aria-expanded="false" aria-controls="xu-eco-menu">'
        f'<span class="xu-eco-dot" aria-hidden="true"></span><span>{trigger_lbl}</span><span class="xu-eco-caret" aria-hidden="true">▾</span>'
        '</button>'
        '<div class="xu-eco-menu" id="xu-eco-menu" hidden>'
        f'<div class="xu-eco-groups">{"".join(cols)}</div>'
        '<div class="xu-eco-footer">'
        f'<a href="{all_href}">{all_lbl}</a>'
        f'<a href="{brand_href}">{brand_lbl}</a>'
        '<a href="https://fatext.com/" target="_blank" rel="noopener noreferrer">Fatext ↗</a>'
        '</div></div></div>'
    )


def render(root: Path, title: str, route: str, body: str, xu_version: str) -> str:
    lang = detect_lang(route)
    en = lang == 'en'
    prefix = f'/{lang}' if not en else ''
    home = prefix or '/'
    api_route = route == prefix + '/api' or route.startswith(prefix + '/api/')
    api_assets = ''
    rest = route.removeprefix(prefix) if prefix else route

    has_docs_hub = (root / f'content/{lang}/docs/index.html').is_file()

    if rest.startswith('/docs/'):
        doc_crumb_html = doc_breadcrumbs(route, lang, root)
        if doc_crumb_html:
            if re.search(r'<p\s+class=[\'"]crumb[\'"]>.*?</p>\s*', body):
                body = re.sub(r'<p\s+class=[\'"]crumb[\'"]>.*?</p>\s*', doc_crumb_html, body, count=1)
            else:
                body = doc_crumb_html + body
        pagination = doc_pagination(route, lang)
        if pagination:
            body = body + pagination
    if api_route:
        digest = hashlib.sha256()
        for name in ('api-browser.css', 'api-browser.js'):
            digest.update((root / 'www' / name).read_bytes())
        version = digest.hexdigest()[:16]
        api_assets = (f'<link rel="stylesheet" href="/api-browser.css?v={version}">'
                      f'<script src="/api-browser.js?v={version}" defer></script>')
        body = re.sub(r'<p class="crumb">.*?</p>\s*', '', body, count=1, flags=re.DOTALL)
        body = re.sub(r'<nav class="widget-crumb"[^>]*>.*?</nav>\s*', '', body, count=1, flags=re.DOTALL)
        body = api_tools(route, en, root) + api_index_presentation(body, en)

    nav = []
    tabs = NAV_TAB_LABELS.get(lang, NAV_TAB_LABELS['en'])
    nav_items = [
        ('/docs', 'book', tabs[0]),
        ('/api', 'api', tabs[1]),
        ('/playground', 'play', tabs[2]),
        ('/benchmarks', 'benchmark', tabs[3]),
        ('/download', 'download', tabs[4]),
        ('/blog', 'chat', tabs[5]),
    ]
    for href, icon, tab_label in nav_items:
        if lang not in ('en', 'zh') and href in ('/api', '/blog'):
            target = href
        elif href == '/docs' and not has_docs_hub:
            target = prefix + '/docs/start'
        else:
            target = prefix + href
        if href == '/docs':
            active = route == target or route == prefix + '/docs' or route.startswith(prefix + '/docs/')
        elif href == '/api':
            active = route == target or route.startswith('/api/') or (prefix and route.startswith(prefix + '/api/'))
        elif href == '/blog':
            active = route == target or route.startswith('/blog/') or (prefix and route.startswith(prefix + '/blog/'))
        else:
            active = route == target
        cls = 'nav-tab-btn active' if active else 'nav-tab-btn'
        current = ' aria-current="page"' if active else ''
        nav.append(f'<a class="{cls}"{current} href="{target}"><i class="xi xi-{icon}"></i> {tab_label}</a>')

    is_home = route in ('/', '/zh', '/ru') or any(route == f'/{l}' for l in ALL_LANGS)
    is_play = any(route == f'/{l}/playground' for l in ALL_LANGS if l != 'en') or route == '/playground'
    is_bench = any(route == f'/{l}/benchmarks' for l in ALL_LANGS if l != 'en') or route == '/benchmarks'
    is_mascot = any(route == f'/{l}/mascot' for l in ALL_LANGS if l != 'en') or route == '/mascot'
    is_ecosystem = any(route == f'/{l}/ecosystem' for l in ALL_LANGS if l != 'en') or route == '/ecosystem'
    is_brand = any(route == f'/{l}/brand' for l in ALL_LANGS if l != 'en') or route == '/brand'
    is_download = route == prefix + '/download'
    is_blog_index = route == prefix + '/blog'
    is_docs_hub = route == prefix + '/docs'

    if is_home:
        main = '<main class="home home-index">' + body + '</main>'
    elif is_play:
        main = '<main class="home playground-page">' + body + '</main>'
    elif is_bench:
        main = '<main class="home bench-page">' + body + '</main>'
    elif is_mascot:
        main = '<main class="home mascot-page">' + body + '</main>'
    elif is_ecosystem:
        main = '<main class="home ecosystem-page">' + body + '</main>'
    elif is_brand:
        main = '<main class="home brand-page">' + body + '</main>'
    else:
        cls = (
            'doc download' if is_download
            else ('doc api-page' if api_route
                  else ('doc blog-index' if is_blog_index
                        else ('doc docs-hub' if is_docs_hub else 'doc')))
        )
        toc_html = ''
        if not api_route and not is_download and not is_blog_index and not is_docs_hub:
            body, toc_html = _build_doc_toc(body, lang)
        page_cls = 'page page-with-side page-with-toc' if toc_html else 'page page-with-side'
        main = (
            f'<div class="{page_cls}">'
            + sidebar(route, lang, xu_version, root)
            + f'<main class="{cls}">' + body + '</main>'
            + toc_html + '</div>'
        )

    # Relative paths for dropdown
    bare_route = rest.rstrip('/')
    bare_clean = bare_route.strip('/')
    dropdown_urls = {}
    active_flags = {}
    translated_languages = []

    for l in ALL_LANGS:
        key = f"url_{l.replace('-', '_')}_rel"
        act_key = f"active_{l.replace('-', '_')}"
        active_flags[act_key] = ' active' if lang == l else ''

        if route == '/404':
            dropdown_urls[key] = '/' if l == 'en' else f'/{l}/'
        else:
            if not bare_clean:
                exists = (root / f'content/{l}/home.html').is_file()
            else:
                exists = (
                    (root / f'content/{l}' / (bare_clean + '.html')).is_file()
                    or (root / f'content/{l}' / bare_clean / 'index.html').is_file()
                )
            if exists:
                translated_languages.append(l)
                dropdown_urls[key] = (bare_route or '') + '/' if l == 'en' else f'/{l}' + (bare_route or '') + '/'
            else:
                dropdown_urls[key] = '/' if l == 'en' else f'/{l}/'

    # For the language switch button (maintains test invariants):
    if lang == 'en':
        other = ('/zh' if route == '/' else '/zh' + route)
        other_code = 'zh-CN'
        lang_title = '中文'
        lang_label = '中文'
    else:
        other = (route.removeprefix(prefix) or '/')
        other_code = 'en'
        lang_title = 'English'
        lang_label = 'EN'
    if route == '/404':
        other = '/zh' if lang == 'en' else '/'

    meta = get_seo_meta(route, title, lang, xu_version, body)
    indexable_alternates = route != '/404' and bare_clean != 'docs/hello'
    alternate_links = []
    og_locale_alternates = []
    if indexable_alternates:
        alternate_links = [
            f'<link rel="alternate" hreflang="{IN_LANGUAGES[l]}" href="{meta["url_" + l.replace("-", "_")]}">'
            for l in translated_languages
        ]
        if 'en' in translated_languages:
            alternate_links.append(f'<link rel="alternate" hreflang="x-default" href="{meta["url_en"]}">')
        og_locale_alternates = [
            f'<meta property="og:locale:alternate" content="{OG_LOCALES[l]}">'
            for l in translated_languages
            if l != lang and l in OG_LOCALES
        ]
    template = Template((root / 'templates/page.html').read_text(encoding='utf-8'))
    playground_assets = '<script src="/xu-play.js" defer></script>'

    home_title = {
        'en': 'Xu Home', 'zh': 'Xu 官网首页', 'zh-tw': 'Xu 官網首頁',
        'ja': 'Xu 公式ホーム', 'ko': 'Xu 공식 홈', 'es': 'Xu Inicio',
        'fr': 'Xu Accueil', 'de': 'Xu Startseite',
        'ru': 'Xu Главная', 'pt-br': 'Xu Início'
    }.get(lang, 'Xu Home')
    search_label = {
        'en': 'Search', 'zh': '搜索', 'zh-tw': '搜尋',
        'ja': '検索', 'ko': '검색', 'es': 'Buscar',
        'fr': 'Rechercher', 'de': 'Suche',
        'ru': 'Поиск', 'pt-br': 'Buscar'
    }.get(lang, 'Search')
    theme_label = {
        'en': 'Switch theme', 'zh': '切换主题', 'zh-tw': '切換主題',
        'ja': 'テーマ切替', 'ko': '테마 전환', 'es': 'Cambiar tema',
        'fr': 'Changer de thème', 'de': 'Thema wechseln',
        'ru': 'Сменить тему', 'pt-br': 'Alternar tema'
    }.get(lang, 'Switch theme')
    social_label = 'Official accounts' if lang != 'zh' else '官方帐号'
    menu_label = 'Navigation menu' if lang != 'zh' else '导航菜单'
    nav_label = 'Main navigation' if lang != 'zh' else '主导航'
    ecosystem_label = {
        'en': 'Xu Ecosystem', 'zh': 'Xu 生态站点', 'zh-tw': 'Xu 生態站點',
        'ja': 'Xu エコシステム', 'ko': 'Xu 생태계', 'es': 'Ecosistema Xu',
        'fr': 'Écosystème Xu', 'de': 'Xu-Ökosystem',
        'ru': 'Экосистема Xu', 'pt-br': 'Ecossistema Xu',
    }.get(lang, 'Xu Ecosystem')
    ecosystem_sites = [
        ('XUUI', 'https://ui.xulang.org'),
        ('XUOS', 'https://os.xulang.org'),
        ('Nexus', 'https://nexus.xulang.org'),
        ('Horizon', 'https://horizon.xulang.org'),
        ('xum', 'https://xum.xulang.org'),
        ('XUN', 'https://xun.xulang.org'),
        ('Fatext', 'https://fatext.com'),
    ]
    footer_ecosystem = (
        f'<span class="footer-ecosystem-label">{escape(ecosystem_label)}</span>'
        + ''.join(
            f'<a href="{escape(href + ("/zh/" if (lang in ("zh", "zh-tw") and href != "https://fatext.com") else ""))}"'
            + (' target="_blank" rel="noopener noreferrer"' if href == 'https://fatext.com' else '')
            + f'>{escape(label)}</a>'
            for label, href in ecosystem_sites
        )
    )
    eco_switcher_html = build_ecosystem_switcher(lang, root)
    footer_text = (
        '<a href="/LICENSE">MIT + NO CLAUDE (MITNC-1.0)</a> · Zero GC · Inferred Ownership · Custom AOT'
        if lang not in ('zh', 'zh-tw') else
        '<a href="/LICENSE">MIT + NO CLAUDE (MITNC-1.0)</a> · 零 GC · 所有權推斷 · 自研 AOT'
    )
    docs_footer_href = prefix + ('/docs' if has_docs_hub else '/docs/start')
    if lang == 'zh':
        footer_text = '<a href="/LICENSE">MIT + NO CLAUDE (MITNC-1.0)</a> · 零 GC · 所有权推断 · 自研 AOT'
        footer_nav_items = [
            (docs_footer_href, '文档'), (prefix + '/api', '标准库 API'),
            (prefix + '/playground', '演练场'), (prefix + '/benchmarks', '性能横测'),
            (prefix + '/ecosystem', '全生态'), (prefix + '/brand', '品牌 VI'),
            (prefix + '/download', '下载'), (prefix + '/releases', '版本记录'),
            (prefix + '/blog', '博客'),
        ]
    else:
        api_blog_prefix = ''
        eco_prefix = '' if lang != 'zh' else '/zh'
        footer_nav_items = [
            (docs_footer_href, 'Docs'), (api_blog_prefix + '/api', 'API'),
            (prefix + '/playground', 'Playground'), (prefix + '/benchmarks', 'Benchmarks'),
            (eco_prefix + '/ecosystem', 'Ecosystem'), (eco_prefix + '/brand', 'Brand'),
            (prefix + '/download', 'Download'), (prefix + '/releases', 'Releases'),
            (api_blog_prefix + '/blog', 'Blog'),
        ]
    footer_links = ''.join(f'<a href="{escape(href)}">{escape(label)}</a>' for href, label in footer_nav_items)

    return template.substitute(
        lang=IN_LANGUAGES.get(lang, 'en'),
        title=escape(title), home=home,
        home_title=home_title,
        version_badge=('' if is_home else f'<span class="badge">v{escape(xu_version)}</span>'),
        footer_identity='XU' if is_home else 'XU v' + escape(xu_version),
        ecosystem_switcher=eco_switcher_html,
        nav=''.join(nav), main=main,
        alternate_links='\n  '.join(alternate_links),
        og_locale_alternates='\n  '.join(og_locale_alternates),
        search_label=search_label,
        playground_assets=playground_assets,
        page_assets=api_assets + ('<script src="/xu-play-webgl.js" defer></script>'
                     '<script src="/xu-play-canvas.js" defer></script>'
                     if is_home else '') + ('<script src="/xu-mascot-3d.js" defer></script>'
                     if is_mascot else '') + ('<link rel="stylesheet" href="/playground-design.css"><link rel="stylesheet" href="/widgets.css">'
                     if '/api/ui/widgets' in route else '') + ('<link rel="stylesheet" href="/playground.css">'
                     '<link rel="stylesheet" href="/playground-design.css">'
                     '<link rel="stylesheet" href="/widgets.css">'
                     '<script src="/xu-play-webgl.js" defer></script>'
                     '<script src="/xu-play-canvas.js" defer></script>'
                     '<script src="/xu-play-preview.js" defer></script>'
                     '<script src="/xu-play-workspace.js" defer></script>'
                     '<script src="/xu-play-library.js" defer></script>'
                     '<script src="/widget-experience.js" defer></script>'
                     if is_play else ''),
        other_lang=other, other_lang_code=other_code,
        lang_title=lang_title, lang_label=lang_label,
        theme_label=theme_label, ui_href=prefix + '/docs/ui',
        footer_text=footer_text,
        footer_links=footer_links,
        ecosystem_label=ecosystem_label,
        footer_ecosystem=footer_ecosystem,
        header_social=social_links(lang, compact=True), footer_social=social_links(lang),
        social_label=social_label,
        menu_label=menu_label,
        nav_label=nav_label,
        **dropdown_urls,
        **active_flags,
        **meta,
    )
