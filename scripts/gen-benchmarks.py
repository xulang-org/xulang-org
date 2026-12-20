#!/usr/bin/env python3
"""Generate official multi-architecture benchmark pages for English and Chinese from benchmarks.json."""
from __future__ import annotations

import json
import html
import math
import statistics
from pathlib import Path
import re
from benchmark_groups import platform_groups
from benchmark_fairness import compute_scope_metrics, dataset_fairness_version, workload_disclosure
from benchmark_results import FAILURES

ROOT = Path(__file__).resolve().parents[1]
DATA_FILE = ROOT / "www/benchmarks.json"
SOURCES_FILE = ROOT / "www/bench_sources.json"

SVG_BOLT = '<svg class="bench-icon bench-icon-bolt" viewBox="0 0 24 24" width="18" height="18" fill="currentColor" aria-hidden="true"><path d="M13 2L3 14h9l-1 8 10-12h-9l1-8z"/></svg>'
SVG_BRAIN = '<svg class="bench-icon bench-icon-brain" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 5a3 3 0 1 0-5.997.125 4 4 0 0 0-2.526 5.77 4 4 0 0 0 .556 6.588A4 4 0 1 0 12 18Z"/><path d="M12 5a3 3 0 1 1 5.997.125 4 4 0 0 1 2.526 5.77 4 4 0 0 1-.556 6.588A4 4 0 1 1 12 18Z"/><path d="M15 13a4.5 4.5 0 0 1-3-4 4.5 4.5 0 0 1-3 4"/><path d="M12 18v4"/><path d="M12 5V2"/></svg>'
SVG_BOX = '<svg class="bench-icon bench-icon-box" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m7.5 4.27 9 5.15"/><path d="M21 8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16Z"/><path d="m3.3 7 8.7 5 8.7-5"/><path d="M12 22V12"/></svg>'
SVG_CLOCK = '<svg class="bench-icon bench-icon-clock" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>'
SVG_TRENDS = '<svg class="bench-icon bench-icon-trends" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polyline points="22 7 13.5 15.5 8.5 10.5 2 17"/><polyline points="16 7 22 7 22 13"/></svg>'
SVG_RADAR = '<svg class="bench-icon bench-icon-radar" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polygon points="12 2 22 8.5 22 15.5 12 22 2 15.5 2 8.5 12 2"/><line x1="12" y1="22" x2="12" y2="15.5"/><polyline points="22 8.5 12 15.5 2 8.5"/><polyline points="2 15.5 12 8.5 22 15.5"/><line x1="12" y1="2" x2="12" y2="8.5"/></svg>'
SVG_COMPILE = '<svg class="bench-icon bench-icon-compile" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polyline points="4 17 10 11 4 5"/><line x1="12" y1="19" x2="20" y2="19"/></svg>'
SVG_SEARCH = '<svg class="bench-search-icon" viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/></svg>'
SVG_CONTROL = '<svg class="bench-icon bench-cat-svg" viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polyline points="16 3 21 3 21 8"/><line x1="4" y1="20" x2="21" y2="3"/><polyline points="21 16 21 21 16 21"/><line x1="15" y1="15" x2="21" y2="21"/><line x1="4" y1="4" x2="9" y2="9"/></svg>'
SVG_ALGO = '<svg class="bench-icon bench-cat-svg" viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="4" y="2" width="16" height="20" rx="2"/><line x1="8" y1="6" x2="16" y2="6"/><line x1="16" y1="14" x2="16" y2="18"/><path d="M16 10h.01"/><path d="M12 10h.01"/><path d="M8 10h.01"/><path d="M12 14h.01"/><path d="M8 14h.01"/><path d="M12 18h.01"/><path d="M8 18h.01"/></svg>'
SVG_DATA = '<svg class="bench-icon bench-cat-svg" viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polygon points="12 2 2 7 12 12 22 7 12 2"/><polyline points="2 17 12 22 22 17"/><polyline points="2 12 12 17 22 12"/></svg>'
SVG_STRING = '<svg class="bench-icon bench-cat-svg" viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/><polyline points="10 9 9 9 8 9"/></svg>'
SVG_CRYPTO = '<svg class="bench-icon bench-cat-svg" viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>'
SVG_CONCURRENCY = '<svg class="bench-icon bench-cat-svg" viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M22 12h-4l-3 9L9 3l-3 9H2"/></svg>'
SVG_WEB = '<svg class="bench-icon bench-cat-svg" viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="10"/><line x1="2" y1="12" x2="22" y2="12"/><path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/></svg>'
SVG_STORAGE = '<svg class="bench-icon bench-cat-svg" viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M21 12c0 1.66-4 3-9 3s-9-1.34-9-3"/><path d="M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5"/></svg>'
SVG_SYSTEMS = '<svg class="bench-icon bench-cat-svg" viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="4" y="4" width="16" height="16" rx="2"/><rect x="9" y="9" width="6" height="6"/><line x1="9" y1="1" x2="9" y2="4"/><line x1="15" y1="1" x2="15" y2="4"/><line x1="9" y1="20" x2="9" y2="23"/><line x1="15" y1="20" x2="15" y2="23"/><line x1="20" y1="9" x2="23" y2="9"/><line x1="20" y1="14" x2="23" y2="14"/><line x1="1" y1="9" x2="4" y2="9"/><line x1="1" y1="14" x2="4" y2="14"/></svg>'
SVG_GRAPHICS = '<svg class="bench-icon bench-cat-svg" viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="8.5" cy="8.5" r="1.5"/><polyline points="21 15 16 10 5 21"/></svg>'
SVG_AI = '<svg class="bench-icon bench-cat-svg" viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 2v4"/><path d="M12 18v4"/><path d="m4.93 4.93 2.83 2.83"/><path d="m16.24 16.24 2.83 2.83"/><path d="M2 12h4"/><path d="M18 12h4"/><path d="m4.93 19.07 2.83-2.83"/><path d="m16.24 7.76 2.83-2.83"/></svg>'

CATEGORIES_CONFIG = [
    {
        "key": "control",
        "name_zh": "控制流与语言底层机制",
        "name_en": "Control Flow & Language Primitives",
        "pill_zh": "控制流机制",
        "pill_en": "Control & Primitives",
        "desc_zh": "实测进程启动、整数与浮点循环、递归、嵌套循环、结构体方法及动态派发（接口、match/switch、函数值）。注：fib(34) 与 loop_sum/method_sum（带防折叠运行时上界）连同 startup 均单列于微基准口径，不计入单线程同构核心均值。",
        "desc_en": "Measured process startup, integer/f64 loops, recursion, nested loops, struct methods, and dynamic dispatch (interfaces, match/switch, function values). Note: fib(34) and loop_sum/method_sum (with anti-folding runtime bounds) are excluded alongside startup from the Core Single-Threaded cohort.",
        "icon": SVG_CONTROL,
    },
    {
        "key": "algo",
        "name_zh": "数值算法与密集计算",
        "name_en": "Numerical Algorithms & Compute",
        "pill_zh": "数值算法",
        "pill_en": "Algorithms",
        "desc_zh": "实测矩阵乘法、排序与二分查找、硬件位运算、素数筛法、SROA/前缀扫描及 Osprey 算法题；具体规模以各项源码为准。",
        "desc_en": "Measured matrix multiplication, sorting and binary search, hardware bit ops, prime sieves, SROA/prefix scans, and Osprey algorithmic workloads; see each source for input sizes.",
        "icon": SVG_ALGO,
    },
    {
        "key": "data",
        "name_zh": "数据结构与内存访问模式",
        "name_en": "Data Structures & Memory Access",
        "pill_zh": "数据结构",
        "pill_en": "Data Structures",
        "desc_zh": "实测动态数组、哈希表、二叉堆优先队列、环形缓冲区、LRU 缓存、布隆过滤器、块内存拷贝、下标追逐与拥有型二叉树。",
        "desc_en": "Measured dynamic arrays, hash maps, priority heaps, ring buffers, LRU cache, Bloom filters, block copy, pointer chasing, and owning binary trees.",
        "icon": SVG_DATA,
    },
    {
        "key": "string",
        "name_zh": "字符串处理与文本 I/O",
        "name_en": "Strings & Text I/O",
        "pill_zh": "文本与I/O",
        "pill_en": "Strings & I/O",
        "desc_zh": "实测字符串构建与切片视图、字节计数、文件读写往返、Hex/Base64 编解码及分词与词频统计。",
        "desc_en": "Measured string building, byte views, substring counting, file roundtrip I/O, hex/Base64 codecs, and token/word-frequency text scans.",
        "icon": SVG_STRING,
    },
    {
        "key": "web",
        "name_zh": "Web 后端、网络协议与序列化",
        "name_en": "Web, Protocols & Serialization",
        "pill_zh": "Web 与协议",
        "pill_en": "Web & Protocols",
        "desc_zh": "实测 HTTP/1.1 请求解析与 Trie 动态路由、RFC 6455 WebSocket 帧掩码编解码、Protobuf Varint/ZigZag 嵌套编解码、TOML 配置解析及 HTML 模板 XSS 转义渲染。",
        "desc_en": "Measured HTTP/1.1 parsing and trie routing, RFC 6455 WebSocket framing, Protobuf Varint/ZigZag nested RPC codecs, TOML config lexing, and HTML template compilation with XSS escaping.",
        "icon": SVG_WEB,
    },
    {
        "key": "storage",
        "name_zh": "数据库内核、存储与全文检索",
        "name_en": "Storage, Databases & Search",
        "pill_zh": "存储与检索",
        "pill_en": "Storage & Search",
        "desc_zh": "实测 B+ 树索引分裂与范围扫描、LSM-Tree 多路归并压实、BM25 全文倒排检索、列存 SQL 过滤聚合、一致性哈希环与 WAL 崩溃恢复。",
        "desc_en": "Measured B+ tree split/range scan, LSM-Tree multi-way compaction, BM25 inverted-index search, columnar SQL execution, consistent hashing, and WAL recovery.",
        "icon": SVG_STORAGE,
    },
    {
        "key": "systems",
        "name_zh": "系统编程、编译工具链与压缩",
        "name_en": "Systems, Tooling & Compression",
        "pill_zh": "系统与工具链",
        "pill_en": "Systems & Tooling",
        "desc_zh": "实测表达式前端编译与字节码 VM、Myers 最短编辑距离 Diff、分级 Slab 内存分配与页回收、分层时间轮调度、LZ4 块压缩及 UTF-8 校验解码与文本规范化。",
        "desc_en": "Measured bytecode VM compilation, Myers text diff, segregated slab allocator with page reclaim, hierarchical timing wheels, LZ4 block compression, and UTF-8 validation/normalization.",
        "icon": SVG_SYSTEMS,
    },
    {
        "key": "graphics",
        "name_zh": "图形渲染、图像处理与物理仿真",
        "name_en": "Graphics, Imaging & Physics",
        "pill_zh": "图形与物理",
        "pill_en": "Graphics & Physics",
        "desc_zh": "实测 3D 球面光线追踪反射阴影、二维高斯模糊与 Sobel 边缘卷积流水线、及基于空间网格的多体弹性碰撞物理仿真。",
        "desc_en": "Measured 3D sphere ray tracing, 2D Gaussian blur + Sobel edge convolution pipelines, and spatial-hash 2D rigid-body collision physics.",
        "icon": SVG_GRAPHICS,
    },
    {
        "key": "ai",
        "name_zh": "AI 推理、机器学习与量化金融",
        "name_en": "AI Inference, ML & Quant",
        "pill_zh": "AI 与金融",
        "pill_en": "AI & Quant",
        "desc_zh": "实测三层稠密 MLP 神经网络前向推理（ReLU / Argmax）、8 维 Lloyd K-Means 迭代聚类，及价格-时间优先限价订单簿高频撮合引擎。",
        "desc_en": "Measured 3-layer dense MLP forward inference (ReLU/argmax), 8D Lloyd K-Means clustering, and price-time priority limit order book matching.",
        "icon": SVG_AI,
    },
    {
        "key": "crypto",
        "name_zh": "现代密码学与安全",
        "name_en": "Modern Cryptography & Security",
        "pill_zh": "现代密码学",
        "pill_en": "Cryptography",
        "desc_zh": "实测 SHA-256 / MD5 哈希链、CRC32 流校验与 AES-128/192/256（加解密及密钥扩展）。注：fairness v2 下，9 项 AES 均使用对称纯软件字节代数并计入「单线程同构核心」；sha256_chain 与 md5_chain 调用各语言标准库/硬件路径（如 ARM64 SHA-256）并单列拆分。",
        "desc_en": "Measured SHA-256 and MD5 hash chains, CRC32 stream checksums, and AES-128/192/256 (encrypt, decrypt, key setup). Note: in fairness v2, the 9 AES benchmarks run symmetric pure-software byte algebra inside the Core Single-Threaded cohort, while sha256_chain and md5_chain use stdlib/hardware crypto paths and remain separated.",
        "icon": SVG_CRYPTO,
    },
    {
        "key": "concurrency",
        "name_zh": "高性能并发与多核并行",
        "name_en": "Concurrency & Parallelism",
        "pill_zh": "并发与并行",
        "pill_en": "Concurrency",
        "desc_zh": "实测 Xu M:N 协作式微协程调度、Channel 通信与并发吞吐。各题显式标注并发模型差异：Go 为同模型 goroutine；Rust 对照为 OS std::thread（skynet 为工作窃取线程池），部分负载提供 C pthreads/Win32 线程对照，全部并发项不计入单线程核心均值。",
        "desc_en": "Measured Xu M:N cooperative coroutine scheduling, channels, and concurrent throughput. Model parity is disclosed per workload: Go uses same-model goroutines, while Rust uses OS std::thread (or a thread pool in skynet) alongside C pthreads/Win32 threads where measured; concurrency is excluded from the Core Single-Threaded cohort.",
        "icon": SVG_CONCURRENCY,
    },
]

CATEGORY_EXTENSIONS = {
    "control": (
        {"awfy_richards", "brainfuck_vm"},
        " Also includes AWFY OS task scheduler simulation (Richards) and Brainfuck bytecode VM execution.",
        "同时涵盖 AWFY 操作系统任务调度模拟（Richards）与 Brainfuck 字节码虚拟机执行。",
    ),
    "algo": (
        {
            "plb2_nqueen", "plb2_sudoku", "scimark_montecarlo", "scimark_sor",
            "scimark_lu", "scimark_sparse", "scimark_fft", "huffman_coding", "astar_maze",
        },
        " Also includes PLB2 backtracking (15-Queens, kudoku), NIST SciMark2 numerical kernels (Monte Carlo, SOR, LU, CSR sparse, FFT), Huffman coding, and A* maze shortest-path search.",
        "同时涵盖 PLB2 组合回溯（15 皇后、kudoku）、NIST SciMark2 数值计算核（蒙特卡洛、SOR、LU、CSR 稀疏矩阵、FFT）、Huffman 编解码与 A* 迷宫最短路搜索。",
    ),
    "data": (
        {"avl_tree", "treap_ops", "plb2_bedcov"},
        " Also includes balanced trees (AVL, split/merge Treap) and PLB2 implicit interval tree overlap queries (bedcov).",
        "同时涵盖平衡搜索树（AVL、无旋转分裂合并 Treap）与 PLB2 隐式区间树重叠查询（bedcov）。",
    ),
    "string": (
        {"json_tokenizer", "awfy_json_parser", "lzw_codec", "regex_nfa", "levenshtein_dp", "csv_aggregate"},
        " Also includes LZW compression, JSON lexing and AWFY recursive-descent AST parsing, Thompson NFA regex matching, Levenshtein edit-distance DP, and fixed-point CSV aggregation.",
        "同时涵盖 LZW 压缩解压、JSON 词法扫描与 AWFY 递归下降 AST 解析、Thompson NFA 正则匹配、Levenshtein 编辑距离滚动 DP 及定点 CSV 聚合。",
    ),
    "crypto": (
        {"chacha20_stream"},
        " Also includes ChaCha20 stream cipher block generation.",
        "同时涵盖 ChaCha20 流密码块生成。",
    ),
    "concurrency": (
        {"thread_ring", "skynet"},
        " Also includes 503-node token ring scheduling (thread_ring) and 10-ary coroutine fan-out/fan-in (skynet).",
        "同时涵盖 503 节点令牌环调度（thread_ring）与 10 叉树协程扇出汇总（skynet）。",
    ),
}

BATCH_HK_EXTENSIONS = {
    "control": (
        {"awfy_deltablue", "awfy_havlak", "des_network_sim"},
        " Also covers AWFY DeltaBlue constraint solving, Havlak CFG loop recognition, and discrete-event network simulation.",
        " 另涵盖 AWFY DeltaBlue 增量约束求解、Havlak 控制流循环识别与离散事件网络仿真。",
    ),
    "algo": (
        {
            "gapbs_pagerank", "gapbs_sssp_dijkstra", "gapbs_triangle_count",
            "cdcl_sat_solver", "smith_waterman", "bwt_fm_index", "chess_alphabeta",
        },
        " Also covers GAPBS graph kernels (PageRank, Dijkstra SSSP, Triangle Count), CDCL SAT solving, Smith-Waterman alignment, BWT+FM-Index, and Chess Alpha-Beta search.",
        " 另涵盖 GAPBS 图计算（PageRank、Dijkstra 最短路、三角形计数）、CDCL SAT 求解、Smith-Waterman 基因比对、BWT+FM-Index 与国际象棋 Alpha-Beta 搜索。",
    ),
    "data": (
        {"related_post_gen"},
        " Also covers inverted-index related-post ranking (related_post_gen).",
        " 另涵盖倒排索引关联文章推荐排序（related_post_gen）。",
    ),
    "string": (
        {"markdown_render"},
        " Also covers CommonMark subset Markdown rendering (markdown_render).",
        " 另涵盖 CommonMark 子集 Markdown 渲染（markdown_render）。",
    ),
    "storage": (
        {"rtree_geospatial", "raft_sim"},
        " Also covers 2D R-Tree geospatial indexing (rtree_geospatial) and 5-node Raft consensus simulation (raft_sim).",
        " 另涵盖 2D R-Tree 空间索引（rtree_geospatial）与 5 节点 Raft 共识协议仿真（raft_sim）。",
    ),
    "systems": (
        {"deflate_codec", "riscv32_emulator", "ip_radix_lpm", "reed_solomon_gf256"},
        " Also covers RFC 1951 DEFLATE compression, RISC-V RV32I CPU emulation, IPv4 CIDR radix-trie LPM, and Reed-Solomon GF(2^8) erasure coding.",
        " 另涵盖 RFC 1951 DEFLATE 压缩、RISC-V RV32I 指令集模拟、IPv4 CIDR 前缀树最长匹配路由与 Reed-Solomon GF(2^8) 纠删码。",
    ),
    "graphics": (
        {"qoi_image_codec", "jpeg_dct_rle", "audio_biquad_dsp", "flexbox_layout", "lbm_fluid_2d"},
        " Also covers QOI lossless image codec, JPEG 8×8 2D-DCT/RLE, stereo Biquad/FIR audio DSP, CSS Flexbox layout, and D2Q9 Lattice Boltzmann 2D fluid CFD.",
        " 另涵盖 QOI 无损图像编解码、JPEG 8×8 二维 DCT/RLE、立体声 Biquad/FIR 音频 DSP、CSS Flexbox 排版与 D2Q9 格子玻尔兹曼 2D 流体仿真。",
    ),
    "ai": (
        {"bpe_tokenizer", "llama_quant_infer", "hnsw_ann_search", "blackscholes_opt"},
        " Also covers BPE subword tokenization, Q8 quantized Transformer autoregressive inference (llama_quant_infer), 4-level HNSW ANN vector search, and Black-Scholes option pricing.",
        " 另涵盖 BPE 子词分词、Q8 量化 Transformer 自回归推理（llama_quant_infer）、4 层 HNSW 向量近邻检索与 Black-Scholes 期权定价。",
    ),
    "crypto": (
        {"mlkem_ntt"},
        " Also covers post-quantum ML-KEM polynomial NTT (mlkem_ntt).",
        " 另涵盖后量子 ML-KEM 多项式数论变换（mlkem_ntt）。",
    ),
    "concurrency": (
        {"onebrc_parallel", "resp_kv_concurrent"},
        " Also covers 1BRC-style 8-worker parallel aggregation (onebrc_parallel) and an 8-worker concurrent RESP2 KV engine (resp_kv_concurrent).",
        " 另涵盖 1BRC 风格 8 Worker 并行聚合（onebrc_parallel）与 8 Worker 并发 RESP2 KV 引擎（resp_kv_concurrent）。",
    ),
}

BATCH_L_EXTENSIONS = {
    "control": (
        {"wasm_stack_vm"},
        " Also includes a WebAssembly structured stack bytecode VM (wasm_stack_vm).",
        " 另涵盖 WebAssembly 结构化栈字节码虚拟机（wasm_stack_vm）。",
    ),
    "algo": (
        {"polybench_cholesky", "dinic_maxflow"},
        " Also includes PolyBench Cholesky LL^T factorization (polybench_cholesky) and Dinic blocking-flow maximum flow (dinic_maxflow).",
        " 另涵盖 PolyBench SPD 矩阵 Cholesky 分解求解（polybench_cholesky）与 Dinic 阻塞流最大流（dinic_maxflow）。",
    ),
    "storage": (
        {"roaring_bitmap_ops"},
        " Also includes Roaring hybrid array/bitmap set algebra and rank queries (roaring_bitmap_ops).",
        " 另涵盖 Roaring 混合容器压缩位图集合代数与 rank 查询（roaring_bitmap_ops）。",
    ),
    "systems": (
        {"rans_entropy_codec"},
        " Also includes table-driven 32-bit rANS entropy encoding and decoding (rans_entropy_codec).",
        " 另涵盖 32 位查表式 rANS 非对称数字系统熵编解码（rans_entropy_codec）。",
    ),
    "graphics": (
        {"polybench_fdtd_2d", "bvh_ray_mesh"},
        " Also includes PolyBench 2D Maxwell FDTD wave stencils (polybench_fdtd_2d) and 3D BVH construction with Möller-Trumbore ray-mesh intersection (bvh_ray_mesh).",
        " 另涵盖 PolyBench 2D Maxwell FDTD 电磁波差分模板（polybench_fdtd_2d）与 3D BVH 构建及 Möller-Trumbore 光线网格求交（bvh_ray_mesh）。",
    ),
    "crypto": (
        {"blake3_merkle"},
        " Also includes BLAKE3 chunked compression and binary Merkle tree hashing (blake3_merkle).",
        " 另涵盖 BLAKE3 分块压缩与二叉 Merkle 树哈希（blake3_merkle）。",
    ),
}


def render_category_desc(cat_cfg: dict, present_names: set[str], en: bool) -> str:
    """Build category description matching workloads actually present in the dataset."""
    base = cat_cfg["desc_en"] if en else cat_cfg["desc_zh"]
    ext = CATEGORY_EXTENSIONS.get(cat_cfg["key"])
    if ext is not None and (present_names & ext[0]):
        base = base + (ext[1] if en else ext[2])
    if cat_cfg["key"] == "crypto":
        has_hmac = "hmac_pbkdf2" in present_names
        has_x25519 = "x25519_dh" in present_names
        if has_hmac and has_x25519:
            base += (
                " Also covers HMAC-SHA256 authentication, PBKDF2 key derivation, and Curve25519 / X25519 DH."
                if en else
                " 另涵盖 HMAC-SHA256 签名认证、PBKDF2 密钥派生与 Curve25519 / X25519 密钥交换。"
            )
        elif has_hmac:
            base += (
                " Also covers HMAC-SHA256 authentication and PBKDF2 key derivation."
                if en else
                " 另涵盖 HMAC-SHA256 签名认证与 PBKDF2 密钥派生。"
            )
        elif has_x25519:
            base += (
                " Also covers Curve25519 / X25519 Diffie-Hellman key exchange."
                if en else
                " 另涵盖 Curve25519 / X25519 密钥交换。"
            )
    if cat_cfg["key"] == "concurrency" and "parallel_mapreduce" in present_names:
        base += (
            " Also includes 8-worker parallel MapReduce channel pipeline (parallel_mapreduce)."
            if en else
            " 另涵盖 8 Worker 并发 MapReduce 通道扇出归约流水线（parallel_mapreduce）。"
        )
    hk = BATCH_HK_EXTENSIONS.get(cat_cfg["key"])
    if hk is not None and (present_names & hk[0]):
        base = base + (hk[1] if en else hk[2])
    bl = BATCH_L_EXTENSIONS.get(cat_cfg["key"])
    if bl is not None and (present_names & bl[0]):
        base = base + (bl[1] if en else bl[2])
    return base

PLATFORMS_CONFIG = [
    {
        "id": "macos-arm64",
        "name_zh": "macOS",
        "name_en": "macOS",
        "arch_tag": "ARM64",
        "chip_zh": "Apple Silicon (M系列)",
        "chip_en": "Apple Silicon (M-Series)",
        "short_name": "Apple M-Series",
        "icon": "xi-apple",
        "color_cls": "p-macos-arm64",
    },
    {
        "id": "linux-arm64",
        "name_zh": "Linux",
        "name_en": "Linux",
        "arch_tag": "ARM64",
        "chip_zh": "ARM Neoverse-N2",
        "chip_en": "ARM Neoverse-N2",
        "short_name": "Linux Neoverse",
        "icon": "xi-linux",
        "color_cls": "p-linux-arm64",
    },
    {
        "id": "windows-arm64",
        "name_zh": "Windows",
        "name_en": "Windows",
        "arch_tag": "ARM64",
        "chip_zh": "Snapdragon X / WoA",
        "chip_en": "Snapdragon X / WoA",
        "short_name": "Snapdragon WoA",
        "icon": "xi-windows",
        "color_cls": "p-windows-arm64",
    },
    {
        "id": "macos-x64",
        "name_zh": "macOS",
        "name_en": "macOS",
        "arch_tag": "x86_64",
        "chip_zh": "Intel Core x86_64",
        "chip_en": "Intel Core (x86_64)",
        "short_name": "macOS Intel",
        "icon": "xi-apple",
        "color_cls": "p-macos-x64",
    },
    {
        "id": "linux-x64",
        "name_zh": "Linux",
        "name_en": "Linux",
        "arch_tag": "x86_64",
        "chip_zh": "AMD / Intel x86_64",
        "chip_en": "AMD / Intel (x86_64)",
        "short_name": "Linux x86_64",
        "icon": "xi-linux",
        "color_cls": "p-linux-x64",
    },
    {
        "id": "windows-x64",
        "name_zh": "Windows",
        "name_en": "Windows",
        "arch_tag": "x86_64",
        "chip_zh": "Windows Server x86_64",
        "chip_en": "Windows Server (x86_64)",
        "short_name": "Windows x86_64",
        "icon": "xi-windows",
        "color_cls": "p-windows-x64",
    },
]


def format_ms(val: float | None) -> str:
    if val is None:
        return "—"
    return f"{val:.2f}"


def format_ratio_badge(ratio: float | None) -> str:
    if ratio is None:
        return "—"
    if ratio <= 1.05:
        cls = "bench-badge-fast"
    elif ratio <= 1.5:
        cls = "bench-badge-close"
    elif ratio <= 2.2:
        cls = "bench-badge-mid"
    else:
        cls = "bench-badge-slow"
    return f'<span class="bench-badge {cls}">{ratio:.2f}×</span>'


def parse_fp_min(val_str: str | None) -> float | None:
    """Parse the lower bound number from a footprint range string, e.g. '1.45 – 17.45' -> 1.45."""
    if not val_str:
        return None
    try:
        parts = str(val_str).replace("~", "–").split("–")
        return float(parts[0].strip())
    except Exception:
        return None


BENCH_LANGS_CONFIG = [
    {
        "key": "Xu",
        "name": "Xu",
        "short_name": "Xu",
        "cls": "fill-xu",
        "row_cls": "row-xu",
        "color": "var(--bench-xu)",
        "is_main": True,
    },
    {
        "key": "c",
        "name": "C (best O1–O3)",
        "short_name": "Clang",
        "cls": "fill-c",
        "row_cls": "row-c",
        "color": "#0ea5e9",
        "is_main": False,
    },
    {
        "key": "cpp",
        "name": "C++ (Clang++ best O1–O3)",
        "short_name": "C++",
        "cls": "fill-cpp",
        "row_cls": "row-cpp",
        "color": "#8b5cf6",
        "is_main": False,
    },
    {
        "key": "rust",
        "name": "Rust (best O1–O3)",
        "short_name": "Rust",
        "cls": "fill-rust",
        "row_cls": "row-rust",
        "color": "#f97316",
        "is_main": False,
    },
    {
        "key": "go",
        "name": "Go",
        "short_name": "Go",
        "cls": "fill-go",
        "row_cls": "row-go",
        "color": "#10b981",
        "is_main": False,
    },
]


def dataset_has_cpp(platforms: dict) -> bool:
    """Return True when at least one platform carries C++ measurements or toolchain metadata."""
    for pdata in platforms.values():
        if not isinstance(pdata, dict):
            continue
        if (pdata.get("toolchains") or {}).get("clang++"):
            return True
        for b in pdata.get("benches", []):
            impls = b.get("implementations", {})
            if any(k.startswith("clang++ ") for k in impls):
                return True
            if comparable_metric(b.get("cpp_wall_ms")) or comparable_metric(b.get("ratio_vs_cpp")):
                return True
    return False


def active_langs_config(platforms: dict) -> list[dict]:
    if dataset_has_cpp(platforms):
        return list(BENCH_LANGS_CONFIG)
    return [cfg for cfg in BENCH_LANGS_CONFIG if cfg["key"] != "cpp"]

BENCH_METRICS_CONFIG = [
    {
        "key": "wall_ms",
        "unit": "ms",
        "title_zh": "运行耗时 (Wall Time)",
        "title_en": "Wall Time",
        "badge_zh": "ms · 越低越好",
        "badge_en": "ms · Lower is better",
        "icon": SVG_BOLT,
    },
    {
        "key": "compile_ms",
        "unit": "ms",
        "title_zh": "编译耗时 (Compile Time)",
        "title_en": "Compile Time (best-of-5)",
        "badge_zh": "ms · 5 次取最优 · 越低越好",
        "badge_en": "ms · Best of 5 · Lower is better",
        "icon": SVG_COMPILE,
    },
    {
        "key": "rss_mib",
        "unit": "MiB",
        "title_zh": "常驻内存 (Peak RSS)",
        "title_en": "Peak RSS Memory",
        "badge_zh": "MiB · 越低越好",
        "badge_en": "MiB · Lower is better",
        "icon": SVG_BRAIN,
    },
    {
        "key": "bytes",
        "unit": "KiB",
        "title_zh": "产物体积 (Binary Size)",
        "title_en": "Binary Size",
        "badge_zh": "KiB · 越小越好",
        "badge_en": "KiB · Smaller is better",
        "icon": SVG_BOX,
    },
]

BENCH_BAR_METRICS_CONFIG = list(BENCH_METRICS_CONFIG)


def dataset_has_compile_time(platforms: dict) -> bool:
    """Return True when at least one platform carries measured compile_ms values."""
    for pdata in platforms.values():
        if not isinstance(pdata, dict):
            continue
        for b in pdata.get("benches", []):
            for impl in (b.get("implementations") or {}).values():
                if isinstance(impl, dict) and impl.get("status", "ok") == "ok" and comparable_metric(impl.get("compile_ms")):
                    return True
    return False


def active_metrics_config(platforms: dict) -> list[dict]:
    if dataset_has_compile_time(platforms):
        return list(BENCH_METRICS_CONFIG)
    return [m for m in BENCH_METRICS_CONFIG if m["key"] != "compile_ms"]


def active_bar_metrics_config(platforms: dict) -> list[dict]:
    if dataset_has_compile_time(platforms):
        return list(BENCH_BAR_METRICS_CONFIG)
    return [m for m in BENCH_BAR_METRICS_CONFIG if m["key"] != "compile_ms"]


def comparable_metric(value: float | None) -> bool:
    return (isinstance(value, (int, float)) and not isinstance(value, bool)
            and math.isfinite(value) and value > 0)


def get_bench_impl_metric(b: dict | None, lang_key: str, metric_key: str) -> float | None:
    if not b:
        return None
    impls = b.get("implementations", {})
    target = None
    if lang_key == "Xu":
        target = impls.get("Xu")
    elif lang_key in ("c", "cpp", "rust"):
        prefix = "clang" if lang_key == "c" else ("clang++" if lang_key == "cpp" else "rustc")
        choices = [impls[f"{prefix} -O{i}"] for i in (1, 2, 3)
                   if comparable_metric(impls.get(f"{prefix} -O{i}", {}).get("wall_ms"))]
        # Keep RSS, CPU and size attached to the same fastest-wall-time
        # artifact selected by the importer, rather than mixing opt levels.
        target = min(choices, key=lambda impl: impl["wall_ms"]) if choices else None
    elif lang_key == "go":
        target = impls.get("go build")

    if not target or target.get('status', 'ok') != 'ok':
        return None
    val = target.get(metric_key)
    if (not isinstance(val, (int, float)) or isinstance(val, bool)
            or not math.isfinite(val) or val < 0):
        return None
    if val == 0 and metric_key not in ("wall_ms", "cpu_ms"):
        return None
    if metric_key == "bytes":
        return val / 1024.0  # KiB
    return float(val)


def workload_metric_values(b_name: str, platforms: dict, metric_key: str) -> dict:
    """Both chart and table use the same fixed six-platform cohort."""
    values = {lang["key"]: {} for lang in active_langs_config(platforms)}
    for cfg in PLATFORMS_CONFIG:
        pid = cfg["id"]
        platform = platforms.get(pid, {})
        bench = next((b for b in platform.get("benches", []) if b["name"] == b_name), None)
        for lang in values:
            value = get_bench_impl_metric(bench, lang, metric_key)
            if metric_key == "rss_mib" and platform.get("rss_validated") is False:
                value = None
            values[lang][pid] = value
    return values


def cross_platform_metric(values: dict) -> tuple[float | None, int, int]:
    samples = [values.get(cfg["id"]) for cfg in PLATFORMS_CONFIG]
    valid = [value for value in samples if comparable_metric(value)]
    return (statistics.median(valid) if valid else None, len(valid), len(samples))


def incomplete_metric_text(covered: int, total: int, en: bool) -> str:
    title = (f"Comparable measurements on {covered}/{total} target platforms."
             if en else f"目标平台可比实测数据：{covered}/{total}。")
    return f'— <small title="{title}">({covered}/{total})</small>'


def zero_timing_text(unit: str, en: bool) -> str:
    title = ("Below timer resolution; excluded from ratios and ranking."
             if en else "计时精度不足，不参与倍率与排名。")
    return f'<span title="{title}">0.00 {unit}*</span>'


def render_workload_metric_table(b_name: str, platforms: dict, m_cfg: dict, en: bool) -> str:
    """Render a comprehensive multi-platform table for a single metric (wall_ms, rss_mib, bytes, cpu_ms).
    Includes all 6 target platforms as columns plus a cross-platform median column.
    """
    mk = m_cfg["key"]
    unit = m_cfg["unit"]
    active_configs = [c for c in PLATFORMS_CONFIG if c["id"] in platforms]

    langs_def = [
        ("xu", "Xu", "Xu", True),
        ("c", "C <small>best O1–O3</small>", "c", False),
        *( [("cpp", "C++ <small>best O1–O3</small>", "cpp", False)] if dataset_has_cpp(platforms) else [] ),
        ("rs", "Rust <small>best O1–O3</small>", "rust", False),
        ("go", "Go <small>native</small>", "go", False),
    ]

    table_data = workload_metric_values(b_name, platforms, mk)

    p_best_map = {}
    for c in active_configs:
        pid = c["id"]
        col_vals = [table_data[lk][pid] for _, _, lk, _ in langs_def if table_data[lk].get(pid) is not None and table_data[lk][pid] > 0]
        if len(col_vals) >= 2:
            p_best_map[pid] = min(col_vals)

    summaries = {lk: cross_platform_metric(values) for lk, values in table_data.items()}
    lang_meds = {lk: summary[0] for lk, summary in summaries.items()}

    all_meds = [m for m in lang_meds.values() if m is not None and m > 0]
    complete_meds = [m for lk, m in lang_meds.items()
                     if m is not None and m > 0 and summaries[lk][1] == summaries[lk][2]]
    best_med = min(complete_meds) if len(complete_meds) >= 2 else (min(all_meds) if len(all_meds) >= 2 else None)

    th_cols = [f'<th class="bench-td-lang-cell" style="width: 14%;">{"Language" if en else "实现语言"}</th>']
    for c in active_configs:
        p_name = c["name_en"] if en else c["name_zh"]
        arch = c["arch_tag"]
        icon = c["icon"]
        arch_cls = "arch-arm" if "arm" in arch.lower() else "arch-x64"
        th_cols.append(
            f'<th class="bench-th-platform" style="width: 12.2%;">'
            f'  <div class="bench-th-pname"><i class="xi {icon}"></i> <span>{p_name}</span> <span class="btn-arch {arch_cls}">{arch}</span></div>'
            f'</th>'
        )

    med_hdr_title = "Cross-Platform" if en else "全平台中位数"
    med_hdr_sub = "6/6 for Best" if en else "6/6 参评最优"
    th_cols.append(
        f'<th class="bench-th-platform bench-th-median" style="width: 12.8%;">'
        f'  <div class="bench-th-pname"><i class="xi xi-chart-bar" style="color:var(--xu-brand);"></i> <span>{med_hdr_title}</span> <span class="bench-med-badge">{med_hdr_sub}</span></div>'
        f'</th>'
    )

    def format_metric_val(val: float | None) -> str:
        if val is None or val <= 0:
            return "—"
        if mk == "bytes":
            return f"{val:,.0f} KiB" if val >= 1000 else f"{val:.1f} KiB"
        elif mk == "rss_mib":
            return f"{val:.2f} MiB"
        elif mk == "compile_ms":
            if val >= 1000:
                return f"{val:,.1f}ms"
            return f"{val:.1f}ms" if val >= 100 else f"{val:.2f}ms"
        else:
            return f"{val:.2f}ms"

    rows_html = []
    for cls_key, label, lk, is_xu in langs_def:
        cells = [
            f'<td class="bench-td-lang-cell"><strong class="bench-bar-lang {cls_key}">{label}</strong></td>' if is_xu
            else f'<td class="bench-td-lang-cell"><span class="bench-bar-lang {cls_key}">{label}</span></td>'
        ]

        for c in active_configs:
            pid = c["id"]
            val = table_data[lk].get(pid)
            bench = next((b for b in platforms[pid].get('benches', []) if b['name'] == b_name), {})
            failed = bench.get('xu_status') if is_xu else None
            if failed in FAILURES:
                label = FAILURES[failed][0 if en else 1]
                error = html.escape(bench.get('xu_error', ''), quote=True)
                cells.append(f'<td class="bench-result-failed" title="{error}">{label}</td>')
                continue
            if val is not None and val > 0:
                p_best = p_best_map.get(pid)
                is_best = (p_best is not None and abs(val - p_best) < 1e-4)
                best_pill = f' <span class="bench-best-badge">{"Best" if en else "最优"}</span>' if is_best else ""
                val_text = format_metric_val(val)

                ratio_badge_html = ""
                if is_xu:
                    ratio_peers = ["c", *(["cpp"] if "cpp" in table_data else []), "rust"]
                    peers = [table_data[other_lk].get(pid) for other_lk in ratio_peers if table_data[other_lk].get(pid) is not None and table_data[other_lk][pid] > 0]
                    if peers:
                        best_peer = min(peers)
                        ratio = round(val / best_peer, 2)
                        ratio_badge_html = f'<div class="bench-ratio-sub">{format_ratio_badge(ratio)}</div>'

                if is_best:
                    best_cls = " bench-cell-best"
                    if is_xu:
                        cells.append(
                            f'<td class="bench-xu-col{best_cls}">'
                            f'  <div class="bench-cell-wrap">'
                            f'    <div class="bench-val-row">'
                            f'      <span class="bench-xu-val bench-val-best">{val_text}</span>{best_pill}'
                            f'    </div>'
                            f'    {ratio_badge_html}'
                            f'  </div>'
                            f'</td>'
                        )
                    else:
                        cells.append(
                            f'<td class="num bench-cell-best">'
                            f'  <div class="bench-cell-wrap">'
                            f'    <div class="bench-val-row">'
                            f'      <strong class="bench-val-best">{val_text}</strong>{best_pill}'
                            f'    </div>'
                            f'  </div>'
                            f'</td>'
                        )
                else:
                    if is_xu:
                        cells.append(
                            f'<td class="bench-xu-col">'
                            f'  <div class="bench-cell-wrap">'
                            f'    <div class="bench-val-row">'
                            f'      <span class="bench-xu-val">{val_text}</span>'
                            f'    </div>'
                            f'    {ratio_badge_html}'
                            f'  </div>'
                            f'</td>'
                        )
                    else:
                        cells.append(f'<td class="num">{val_text}</td>')
            elif val == 0:
                cells.append(f'<td class="meta">{zero_timing_text(unit, en)}</td>')
            else:
                cells.append('<td class="meta">—</td>')

        # 全平台中位数 / 实测均值
        m_val, covered, total = summaries[lk]
        if m_val is not None and m_val > 0:
            is_med_best = (covered == total and best_med is not None and abs(m_val - best_med) < 1e-4)
            best_pill = f' <span class="bench-best-badge">{"Best" if en else "最优"}</span>' if is_med_best else ""
            m_text = format_metric_val(m_val)
            sub_cov = f' <small title="{"Average across " + str(covered) + " passed platforms" if en else "已通过 " + str(covered) + " 个平台中位数"}" style="opacity:0.78; font-size:12px;">({covered}/{total})</small>' if covered < total else ''
            if is_med_best:
                cells.append(
                    f'<td class="num bench-cell-median bench-cell-best">'
                    f'  <div class="bench-cell-wrap">'
                    f'    <div class="bench-val-row">'
                    f'      <strong class="bench-val-best">{m_text}</strong>{best_pill}'
                    f'    </div>'
                    f'  </div>'
                    f'</td>'
                )
            else:
                cells.append(f'<td class="num bench-cell-median"><strong>{m_text}</strong>{sub_cov}</td>')
        else:
            cells.append(f'<td class="meta bench-cell-median">{incomplete_metric_text(covered, total, en)}</td>')

        row_cls = ' class="bench-row-xu"' if is_xu else ''
        rows_html.append(f'<tr{row_cls}>{"".join(cells)}</tr>')

    return f"""
    <table class="bench-workload-table">
      <thead>
        <tr>
          {''.join(th_cols)}
        </tr>
      </thead>
      <tbody>
        {''.join(rows_html)}
      </tbody>
    </table>
"""


def render_workload_block(b_name: str, ref_bench: dict, platforms: dict, cat_cfg: dict, en: bool, label: str | None = None, fairness_version: int | None = None) -> str:
    """Render a self-contained workload block (e.g. startup) with platforms as columns (horizontal) and languages as rows (vertical). Highlights per-platform best cells."""
    desc = label or (ref_bench["desc_en"] if en else ref_bench["desc_zh"])
    cat_pill = cat_cfg["pill_en"] if en else cat_cfg["pill_zh"]
    fv = fairness_version if fairness_version is not None else dataset_fairness_version({"platforms": platforms})
    disc = workload_disclosure(ref_bench, fv, en)
    active_configs = [c for c in PLATFORMS_CONFIG if c["id"] in platforms]

    # 收集 6 个平台的原始数据
    p_map = {}
    xu_vals = []
    for c in active_configs:
        pid = c["id"]
        b_list = platforms[pid].get("benches", [])
        item = next((x for x in b_list if x["name"] == b_name), None)
        p_map[pid] = item
        if item and item.get("xu_wall_ms") is not None and item["xu_wall_ms"] > 0:
            xu_vals.append((item["xu_wall_ms"], c))

    min_xu_val = min(x[0] for x in xu_vals) if xu_vals else None
    fastest_cfg = next((x[1] for x in xu_vals if x[0] == min_xu_val), None) if min_xu_val else None

    # 计算每一个平台的跨语言最优（绝对最小值）
    p_best_map = {}
    for c in active_configs:
        pid = c["id"]
        item = p_map.get(pid)
        if not item:
            continue
        vals = [
            v for v in [
                item.get("xu_wall_ms"),
                item.get("c_wall_ms"),
                item.get("cpp_wall_ms"),
                item.get("rust_wall_ms"),
                item.get("go_wall_ms"),
            ]
            if v is not None and v > 0
        ]
        if vals:
            p_best_map[pid] = min(vals)

    all_ratios = []
    has_c_peer = False
    has_cpp_peer = False
    has_rust_peer = False
    for pid, item in p_map.items():
        if not item or item.get("xu_wall_ms") is None or item["xu_wall_ms"] <= 0:
            continue
        xu_ms = item["xu_wall_ms"]
        c_ms = item.get("c_wall_ms")
        cpp_ms = item.get("cpp_wall_ms")
        rust_ms = item.get("rust_wall_ms")
        peers = []
        if c_ms is not None and c_ms > 0:
            has_c_peer = True
            peers.append(c_ms)
        if cpp_ms is not None and cpp_ms > 0:
            has_cpp_peer = True
            peers.append(cpp_ms)
        if rust_ms is not None and rust_ms > 0:
            has_rust_peer = True
            peers.append(rust_ms)
        if peers:
            all_ratios.append(xu_ms / min(peers))

    median_ratio = statistics.median(all_ratios) if all_ratios else None

    fastest_str = ""
    if fastest_cfg:
        f_name = fastest_cfg["name_en"] if en else fastest_cfg["name_zh"]
        lbl_fast = "Fastest:" if en else "最优耗时:"
        fastest_str = (
            f'<span class="bench-meta-tag bench-meta-fastest">'
            f'{SVG_BOLT} <span>{lbl_fast} '
            f'<strong>{f_name} {fastest_cfg["arch_tag"]} ({min_xu_val:.2f}ms)</strong></span>'
            f'</span>'
        )

    ratio_str = ""
    if median_ratio:
        badge = format_ratio_badge(median_ratio)
        peer_labels = [lbl for present, lbl in ((has_c_peer, "C"), (has_cpp_peer, "C++"), (has_rust_peer, "Rust")) if present]
        lbl_ratio = (
            (f"vs {'/'.join(peer_labels)}:" if en else f"对 {'/'.join(peer_labels)}:")
            if peer_labels else ("vs Peers:" if en else "对基准:")
        )
        ratio_str = (
            f'<span class="bench-meta-tag bench-meta-ratio">'
            f'<span>{lbl_ratio}</span> {badge}'
            f'</span>'
        )

    bars_matrix_html = render_workload_bars_matrix(b_name, platforms, en)

    btn_text = "View Source" if en else "查看源码"

    metrics_cfg = active_metrics_config(platforms)
    has_ct = dataset_has_compile_time(platforms)

    table_panes = []
    for idx, m_cfg in enumerate(metrics_cfg):
        mk = m_cfg["key"]
        t_html = render_workload_metric_table(b_name, platforms, m_cfg, en)
        is_active = (idx == 0)
        disp_style = "" if is_active else ' style="display: none;"'
        active_cls = " active" if is_active else ""
        table_panes.append(
            f'<div class="bench-table-pane{active_cls}" data-metric="{mk}"{disp_style}>\n{t_html}\n</div>'
        )

    tab_btns = []
    for idx, m_cfg in enumerate(metrics_cfg):
        mk = m_cfg["key"]
        icon = m_cfg["icon"]
        metric_values = workload_metric_values(b_name, platforms, mk)
        summaries = {lk: cross_platform_metric(values) for lk, values in metric_values.items()}
        title = m_cfg["title_en"] if en else m_cfg["title_zh"]
        is_active = (idx == 0)
        active_cls = " active" if is_active else ""
        tab_btns.append(
            f'<button type="button" class="bench-table-tab{active_cls}" data-metric="{mk}" onclick="switchWorkloadTableMetric(\'{b_name}\', \'{mk}\')">'
            f'{icon} <span>{title}</span>'
            f'</button>'
        )

    if has_ct:
        table_heading = (
            "6-Platform Raw Measurements (Wall Time / Compile Time / Peak RSS / Binary Size)"
            if en
            else "6 平台完整原始数据表（运行耗时 / 编译耗时 / 常驻内存 / 产物体积）"
        )
        table_hint = (
            f"6 platforms × {len(metrics_cfg)} metrics · Wall / Compile / RSS / Size"
            if en
            else f"6 平台 × {len(metrics_cfg)} 维度 · 运行 / 编译 / 内存 / 体积"
        )
    else:
        table_heading = (
            "6-Platform Raw Measurements (Wall Time / Peak RSS / Binary Size)"
            if en
            else "6 平台完整原始数据表（运行耗时 / 常驻内存 / 产物体积）"
        )
        table_hint = (
            f"6 platforms × {len(metrics_cfg)} metrics · Wall / RSS / Size"
            if en
            else f"6 平台 × {len(metrics_cfg)} 维度 · 运行 / 内存 / 体积"
        )
    failure_rows = []
    for c in active_configs:
        item = p_map.get(c['id'])
        if item and item.get('xu_status') in FAILURES:
            status = FAILURES[item['xu_status']][0 if en else 1]
            error = html.escape(item.get('xu_error', ''))
            failure_rows.append(f"<li><strong>{c['name_en']} {c['arch_tag']}: {status}</strong><pre>{error}</pre></li>")
    failures = ('<details class="bench-failure-detail"><summary>Xu: '
                + (f'{len(failure_rows)} platform failures' if en else f'{len(failure_rows)} 个平台失败')
                + '</summary><ul>' + ''.join(failure_rows) + '</ul></details>') if failure_rows else ''

    fairness_badge_html = ""
    fairness_note_html = ""
    if disc:
        fairness_badge_html = f'<span class="bench-fairness-badge is-{html.escape(disc["kind"])}">{html.escape(disc["badge"])}</span>'
        models_html = ""
        if disc.get("models"):
            pills = "".join(
                f'<span class="bench-model-pill is-{parity}"><strong>{html.escape(lang)}:</strong> {html.escape(desc_txt)}</span>'
                for lang, desc_txt, parity in disc["models"]
            )
            models_html = f'<div class="bench-model-pills">{pills}</div>'
        fairness_note_html = (
            f'<div class="bench-fairness-note is-{html.escape(disc["kind"])}">'
            f'<p>{html.escape(disc["note"])}</p>{models_html}</div>'
        )

    return f"""
<div class="bench-workload-block" id="workload-{b_name}" data-name="{b_name.lower()}" data-desc="{desc.lower()}" data-category="{cat_cfg['key']}">
  <div class="bench-workload-header">
    <div class="bench-workload-title-group">
      <code class="bench-workload-code">{b_name}</code>
      <span class="bench-workload-title">{desc}</span>
      <span class="bench-workload-cat-pill" data-cat-pill="{cat_cfg['key']}">{cat_pill}</span>
      {fairness_badge_html}
    </div>
    <div class="bench-workload-meta">
      {fastest_str}
      {ratio_str}
      <button type="button" class="bench-src-modal-btn" onclick="openBenchCodeModal('{b_name}', '{html.escape(desc, quote=True)}')">
        <i class="xi xi-code"></i> <span>{btn_text}</span>
      </button>
    </div>
  </div>
  {fairness_note_html}
  {failures}
  {bars_matrix_html}
  <details class="bench-table-disclosure">
    <summary class="bench-table-disclosure-summary">
      <span class="bench-table-disclosure-title"><i class="xi xi-table xi-brand"></i> <span>{table_heading}</span></span>
      <span class="bench-table-disclosure-hint">{table_hint}</span>
    </summary>
    <div class="bench-workload-table-toolbar">
      <div class="bench-table-metric-tabs">
        {''.join(tab_btns)}
      </div>
    </div>
    <div class="bench-workload-table-wrap">
      {''.join(table_panes)}
    </div>
  </details>
</div>
"""


def render_category_integrated_section(cat_cfg: dict, platforms: dict, en: bool, fairness_version: int | None = None) -> str:
    ck = cat_cfg["key"]
    cat_title = cat_cfg["name_en"] if en else cat_cfg["name_zh"]
    fv = fairness_version if fairness_version is not None else dataset_fairness_version({"platforms": platforms})

    groups = [g for g in platform_groups(platforms) if g['category'] == ck]
    if not groups:
        return ""
    present_names = {v['bench']['name'] for g in groups for v in g['variants']}
    cat_desc = render_category_desc(cat_cfg, present_names, en)

    blocks = []
    for group in groups:
        variants = group['variants']
        body = ''.join(render_workload_block(v['bench']['name'], v['bench'], platforms, cat_cfg, en,
                                             v['label_en' if en else 'label_zh'], fairness_version=fv) for v in variants)
        if len(variants) > 1:
            title = html.escape(group['title_en' if en else 'title_zh'])
            labels = html.escape(' · '.join(v['label_en' if en else 'label_zh'] for v in variants))
            count = f"{len(variants)} variants" if en else f"{len(variants)} 个变体"
            body = f'''<details class="bench-workload-group" id="group-{group['id']}" data-group-title="{title.lower()}">
  <summary><span class="bench-group-title">{title}</span><span class="bench-cat-count">{count}</span>
    <span class="bench-group-variants">{labels}</span></summary>
  <div class="bench-group-content">{body}</div>
</details>'''
        blocks.append(body)

    variant_count = sum(len(g['variants']) for g in groups)
    cat_count_text = (f"{len(groups)} groups · {variant_count} variants" if en
                      else f"{len(groups)} 个项目组 · {variant_count} 个变体")

    return f"""
<div class="bench-cat-section bench-sec-{ck}" id="cat-{ck}" data-category="{ck}">
  <div class="bench-cat-section-header">
    <div class="bench-cat-title-wrap">
      <span class="bench-cat-icon">{cat_cfg["icon"]}</span>
      <h3 class="bench-cat-title">{cat_title}</h3>
      <span class="bench-cat-count">{cat_count_text}</span>
    </div>
    <p class="bench-cat-desc">{cat_desc}</p>
  </div>
  <div class="bench-workload-list">
    {''.join(blocks)}
  </div>
</div>
"""


def _geomean(values: list[float]) -> float | None:
    pos = [v for v in values if v is not None and v > 0]
    if not pos:
        return None
    return math.exp(sum(math.log(v) for v in pos) / len(pos))


def _ratio_chip_cls(ratio: float | None) -> str:
    if ratio is None:
        return ""
    if ratio <= 1.0:
        return "is-fast"
    if ratio <= 1.2:
        return "is-close"
    return "is-slow"


def render_platform_scorecard(platforms: dict, en: bool, fairness_version: int | None = None) -> str:
    """Render an interactive 6-platform executive summary grid directly below the hero."""
    preferred_order = (
        "macos-arm64", "macos-x64",
        "linux-arm64", "linux-x64",
        "windows-arm64", "windows-x64",
    )
    order_rank = {pid: idx for idx, pid in enumerate(preferred_order)}
    active_configs = sorted(
        [c for c in PLATFORMS_CONFIG if c["id"] in platforms],
        key=lambda c: order_rank.get(c["id"], len(preferred_order)),
    )
    if not active_configs:
        return ""
    fv = fairness_version if fairness_version is not None else dataset_fairness_version({"platforms": platforms})

    first_ws = platforms[active_configs[0]["id"]].get("benches", [])
    core_sample = compute_scope_metrics(first_ws, "core", fv)
    all_sample = compute_scope_metrics(first_ws, "all", fv)
    core_n = core_sample["count"]
    all_n = all_sample["count"]

    title = "Six-Platform Executive Scorecard" if en else "六大原生平台实测总览计分板"
    sub_core = (
        f"Geometric mean ratios across {core_n} core single-threaded isomorphic workloads (excluding concurrency, startup/folded microbenchmarks, and stdlib/HW-asymmetric crypto; lower is faster). Switch scope to inspect the full {all_n}-workload suite."
        if en else
        f"默认展示 {core_n} 项「单线程同构核心」几何均值倍率（已剔除并发模型差异项、微基准冷启动/折叠项及标准库/软硬件非对称密码项，越小越快）；可切换查看 {all_n} 项全量口径。"
    )
    if fv >= 2:
        sub_all = (
            f"Geometric mean ratios across all {all_n} measured workloads (Xu / best peer O1–O3 median; lower is faster). Includes mixed-model concurrency, microbenchmarks, and stdlib crypto workloads."
            if en else
            f"全量 {all_n} 项工作负载实测几何均值倍率（Xu / 对手最佳 O1–O3 中位数，越小越快）；包含并发模型差异项、微基准及标准库密码项。"
        )
    else:
        sub_all = (
            f"Geometric mean ratios across all {all_n} measured workloads (Xu / best peer O1–O3 median; lower is faster). Includes mixed-model concurrency, microbenchmarks, and asymmetric 0.18.2 crypto workloads."
            if en else
            f"全量 {all_n} 项工作负载实测几何均值倍率（Xu / 对手最佳 O1–O3 中位数，越小越快）；包含并发模型差异项、微基准及 0.18.2 非对称密码项。"
        )

    has_cpp = dataset_has_cpp(platforms)
    peer_defs = [
        ("c", "vs Clang"),
        *( [("cpp", "vs Clang++")] if has_cpp else [] ),
        ("rust", "vs rustc"),
        ("go", "vs Go"),
    ]

    def _scope_payload(scope_stats: dict) -> dict:
        peers_out = {}
        total = scope_stats["count"]
        for pkey, _plbl in peer_defs:
            st = scope_stats["peers"][pkey]
            geo = st["geo"]
            compared = st["compared"]
            is_partial = (compared > 0 and compared < total * 0.5)
            if compared == 0 or geo is None:
                peers_out[pkey] = {
                    "val": "—",
                    "cls": "",
                    "sub": "N/A" if en else "未测",
                    "partial": False,
                    "unavailable": True,
                    "title": "Not measured on this platform" if en else "该平台暂未提供实测",
                }
            else:
                cell_title = (
                    f"Xu faster/equal on {st['wins']}/{compared} compared workloads"
                    + (f" (partial subset of {total})" if is_partial else "")
                    if en else
                    f"Xu 在 {compared} 项可比负载中领先或持平 {st['wins']} 项"
                    + (f"（当前仅覆盖 {compared}/{total} 项子集）" if is_partial else "")
                )
                peers_out[pkey] = {
                    "val": f"{geo:.3f}×",
                    "cls": _ratio_chip_cls(geo),
                    "sub": f"{st['wins']}/{compared}",
                    "partial": is_partial,
                    "unavailable": False,
                    "title": cell_title,
                }
        return {
            "pass": f"{scope_stats['ok_count']}/{scope_stats['count']}",
            "peers": peers_out,
        }

    cards = []
    conc_go_geos = []
    conc_rust_geos = []

    for cfg in active_configs:
        pid = cfg["id"]
        pdata = platforms[pid]
        ws = pdata.get("benches", [])
        core_stats = compute_scope_metrics(ws, "core", fv)
        all_stats = compute_scope_metrics(ws, "all", fv)
        conc_stats = compute_scope_metrics(ws, "concurrency", fv)
        if conc_stats["peers"]["go"]["geo"] is not None:
            conc_go_geos.append(conc_stats["peers"]["go"]["geo"])
        if conc_stats["peers"]["rust"]["geo"] is not None:
            conc_rust_geos.append(conc_stats["peers"]["rust"]["geo"])

        scopes_payload = {
            "core": _scope_payload(core_stats),
            "all": _scope_payload(all_stats),
        }
        cur = scopes_payload["core"]
        p_name = cfg["name_en"] if en else cfg["name_zh"]
        arch = cfg["arch_tag"]
        scopes_attr = html.escape(json.dumps(scopes_payload, ensure_ascii=False), quote=True)
        peer_cells = []
        for pkey, plbl in peer_defs:
            pinfo = cur["peers"][pkey]
            extra_cls = ""
            if pinfo["partial"]:
                extra_cls += " is-partial"
            if pinfo["unavailable"]:
                extra_cls += " is-unavailable"
            tag_html = ""
            p_title = html.escape(pinfo["title"], quote=True)
            peer_cells.append(
                f'    <div class="bench-sc-cell{extra_cls}" data-sc-peer="{pkey}" title="{p_title}">'
                f'<span class="bench-sc-lbl">{plbl}{tag_html}</span>'
                f'<strong class="bench-sc-val {pinfo["cls"]}">{pinfo["val"]}</strong>'
                f'<small>{pinfo["sub"]}</small>'
                f'</div>'
            )
        metrics_cls = f"bench-scorecard-metrics has-{len(peer_defs)}-peers"
        cards.append(
            f'<button type="button" class="bench-scorecard-card" data-pid="{pid}" data-scopes="{scopes_attr}" onclick="selectBenchPlatform(\'{pid}\')">'
            f'  <div class="bench-scorecard-head">'
            f'    <span class="bench-scorecard-plat"><i class="xi {cfg["icon"]}"></i> <span>{p_name}</span> <span class="bench-scorecard-arch">{arch}</span></span>'
            f'    <span class="bench-scorecard-pass">{cur["pass"]}</span>'
            f'  </div>'
            f'  <div class="{metrics_cls}">'
            f'{"".join(peer_cells)}'
            f'  </div>'
            f'</button>'
        )

    conc_go_str = f"{_geomean(conc_go_geos):.3f}×" if conc_go_geos else "—"
    conc_rust_str = f"{_geomean(conc_rust_geos):.3f}×" if conc_rust_geos else "—"
    if fv >= 2:
        conc_note = (
            f'<strong>Scope &amp; Concurrency Disclosure (fairness v2):</strong> Default <em>Core ({core_n})</em> excludes 7 concurrency workloads, 2 stdlib hash chains (<code>sha256_chain</code>, <code>md5_chain</code>), and 4 microbenchmarks (<code>startup</code>, <code>fib</code>, <code>loop_sum</code>, <code>method_sum</code>), while the 9 symmetric pure-software AES workloads are included in Core. '
            f'Across the 7 concurrency workloads, Xu M:N coroutines average <strong>{conc_go_str} vs Go goroutines</strong> (same scheduler model) and <strong>{conc_rust_str} vs Rust <code>std::thread</code></strong> (OS-thread cross-model reference; C pthreads/Win32 threads are also measured on 3/7 workloads).'
            if en else
            f'<strong>口径与并发说明（fairness v2）：</strong>默认「单线程同构核心（{core_n} 项）」已纳入 9 项对称纯软件 AES，并剔除 7 项并发、2 项标准库哈希链（<code>sha256_chain</code>、<code>md5_chain</code>）与 4 项微基准（<code>startup</code>、<code>fib</code>、<code>loop_sum</code>、<code>method_sum</code>）。'
            f'7 项并发负载中，Xu M:N 协程相对 <strong>Go goroutine（同模型）6 平台均值 {conc_go_str}</strong>，相对 <strong>Rust <code>std::thread</code>（OS 线程跨模型参照）均值 {conc_rust_str}</strong>（其中 3/7 负载同时实测了 C pthreads/Win32 线程）。'
        )
    else:
        conc_note = (
            f'<strong>Scope &amp; Concurrency Disclosure:</strong> Default <em>Core ({core_n})</em> excludes 7 concurrency workloads, 9 AES workloads (HW vs SW in 0.18.2), 2 stdlib hash chains (<code>sha256_chain</code>, <code>md5_chain</code>), and 4 microbenchmarks (<code>startup</code>, <code>fib</code>, <code>loop_sum</code>, <code>method_sum</code>). '
            f'Across the 7 concurrency workloads, Xu M:N coroutines average <strong>{conc_go_str} vs Go goroutines</strong> (same scheduler model) and <strong>{conc_rust_str} vs Rust <code>std::thread</code></strong> (OS-thread cross-model reference; 0.18.2 has no C concurrency data).'
            if en else
            f'<strong>口径与并发说明：</strong>默认「单线程同构核心（{core_n} 项）」已剔除 7 项并发、9 项 AES（0.18.2 软硬件非对称）、2 项标准库哈希链（<code>sha256_chain</code>、<code>md5_chain</code>）与 4 项微基准（<code>startup</code>、<code>fib</code>、<code>loop_sum</code>、<code>method_sum</code>）。'
            f'7 项并发负载中，Xu M:N 协程相对 <strong>Go goroutine（同模型）6 平台均值 {conc_go_str}</strong>，相对 <strong>Rust <code>std::thread</code>（OS 线程跨模型参照）均值 {conc_rust_str}</strong>（0.18.2 暂无 C 并发数据）。'
        )
    return f"""
<section class="bench-scorecard-section" aria-label="{title}">
  <div class="bench-scorecard-header">
    <div>
      <h2>{title}</h2>
      <p id="bench-scorecard-sub" data-sub-core="{html.escape(sub_core, quote=True)}" data-sub-all="{html.escape(sub_all, quote=True)}">{sub_core}</p>
    </div>
    <div class="bench-scorecard-actions">
      <div class="bench-scope-pills" role="group" aria-label="{'Scorecard cohort' if en else '计分板统计口径'}">
        <button type="button" class="bench-scope-pill active" data-scope="core" aria-pressed="true" onclick="selectBenchScorecardScope('core')">{f'Core ({core_n})' if en else f'同构核心 ({core_n})'}</button>
        <button type="button" class="bench-scope-pill" data-scope="all" aria-pressed="false" onclick="selectBenchScorecardScope('all')">{f'All ({all_n})' if en else f'全量 ({all_n})'}</button>
      </div>
      <button type="button" class="bench-scorecard-reset" data-pid="all" onclick="selectBenchPlatform('all')">{'Reset to All Architectures' if en else '恢复全架构视图'}</button>
    </div>
  </div>
  <div class="bench-scorecard-grid">
    {''.join(cards)}
  </div>
  <p class="bench-scorecard-footnote">{conc_note}</p>
</section>
"""


def render_compile_time_section(platforms: dict, en: bool) -> str:
    """Render a prominent 6-platform best-of-5 compile-time comparison table below the scorecard."""
    if not dataset_has_compile_time(platforms):
        return ""

    preferred_order = (
        "macos-arm64", "macos-x64",
        "linux-arm64", "linux-x64",
        "windows-arm64", "windows-x64",
    )
    order_rank = {pid: idx for idx, pid in enumerate(preferred_order)}
    active_configs = sorted(
        [c for c in PLATFORMS_CONFIG if c["id"] in platforms],
        key=lambda c: order_rank.get(c["id"], len(preferred_order)),
    )
    if not active_configs:
        return ""

    has_cpp = dataset_has_cpp(platforms)
    langs_def = [
        ("xu", "Xu", "Xu", True),
        ("c", "C <small>best O1–O3</small>", "c", False),
        *( [("cpp", "C++ <small>best O1–O3</small>", "cpp", False)] if has_cpp else [] ),
        ("rs", "Rust <small>best O1–O3</small>", "rust", False),
        ("go", "Go <small>native</small>", "go", False),
    ]

    def _fmt_ct(ms: float) -> str:
        if ms >= 1000:
            return f"{ms:,.1f} ms"
        return f"{ms:.1f} ms"

    # Compute per-platform per-language compile times and matched Xu/peer geomean ratios.
    stats_by_lang: dict[str, dict[str, dict]] = {lk: {} for _, _, lk, _ in langs_def}
    all_vals_by_lang: dict[str, list[float]] = {lk: [] for _, _, lk, _ in langs_def}
    all_ratios_by_lang: dict[str, list[float]] = {lk: [] for _, _, lk, _ in langs_def if lk != "Xu"}

    for cfg in active_configs:
        pid = cfg["id"]
        benches = platforms[pid].get("benches", [])
        xu_by_name: dict[str, float] = {}
        for b in benches:
            v = get_bench_impl_metric(b, "Xu", "compile_ms")
            if comparable_metric(v):
                xu_by_name[b["name"]] = float(v)
        for _, _, lk, _ in langs_def:
            vals: list[float] = []
            ratios: list[float] = []
            for b in benches:
                v = get_bench_impl_metric(b, lk, "compile_ms")
                if not comparable_metric(v):
                    continue
                fv = float(v)
                vals.append(fv)
                all_vals_by_lang[lk].append(fv)
                if lk != "Xu" and b["name"] in xu_by_name:
                    r = xu_by_name[b["name"]] / fv
                    ratios.append(r)
                    all_ratios_by_lang[lk].append(r)
            stats_by_lang[lk][pid] = {
                "median": statistics.median(vals) if vals else None,
                "min": min(vals) if vals else None,
                "max": max(vals) if vals else None,
                "ratio": _geomean(ratios),
                "count": len(vals),
            }

    p_best_med: dict[str, float] = {}
    for cfg in active_configs:
        pid = cfg["id"]
        col_meds = [
            stats_by_lang[lk][pid]["median"]
            for _, _, lk, _ in langs_def
            if stats_by_lang[lk][pid]["median"] is not None
        ]
        if len(col_meds) >= 2:
            p_best_med[pid] = min(col_meds)

    cross_meds: dict[str, tuple[float | None, int]] = {}
    for _, _, lk, _ in langs_def:
        plat_meds = [
            stats_by_lang[lk][cfg["id"]]["median"]
            for cfg in active_configs
            if stats_by_lang[lk][cfg["id"]]["median"] is not None
        ]
        cross_meds[lk] = (statistics.median(plat_meds) if plat_meds else None, len(plat_meds))

    complete_cross = [
        med for med, cov in cross_meds.values()
        if med is not None and cov == len(active_configs)
    ]
    best_cross_med = min(complete_cross) if len(complete_cross) >= 2 else None

    th_cols = [f'<th class="bench-td-lang-cell" style="width: 14%;">{"Language" if en else "实现语言"}</th>']
    for cfg in active_configs:
        p_name = cfg["name_en"] if en else cfg["name_zh"]
        arch = cfg["arch_tag"]
        icon = cfg["icon"]
        arch_cls = "arch-arm" if "arm" in arch.lower() else "arch-x64"
        th_cols.append(
            f'<th class="bench-th-platform" style="width: 12.2%;">'
            f'  <div class="bench-th-pname"><i class="xi {icon}"></i> <span>{p_name}</span> <span class="btn-arch {arch_cls}">{arch}</span></div>'
            f'</th>'
        )
    med_hdr_title = "Cross-Platform" if en else "6 平台中位数"
    med_hdr_sub = "Median" if en else "全平台汇总"
    th_cols.append(
        f'<th class="bench-th-platform bench-th-median" style="width: 12.8%;">'
        f'  <div class="bench-th-pname"><i class="xi xi-chart-bar" style="color:var(--xu-brand);"></i> <span>{med_hdr_title}</span> <span class="bench-med-badge">{med_hdr_sub}</span></div>'
        f'</th>'
    )

    rows_html = []
    for cls_key, label, lk, is_xu in langs_def:
        cells = [
            f'<td class="bench-td-lang-cell"><strong class="bench-bar-lang {cls_key}">{label}</strong></td>'
            if is_xu else
            f'<td class="bench-td-lang-cell"><span class="bench-bar-lang {cls_key}">{label}</span></td>'
        ]
        for cfg in active_configs:
            pid = cfg["id"]
            st = stats_by_lang[lk][pid]
            med = st["median"]
            if med is None:
                cells.append('<td class="meta">—</td>')
                continue
            best_val = p_best_med.get(pid)
            is_best = best_val is not None and abs(med - best_val) < 1e-6
            best_pill = f' <span class="bench-best-badge">{"Best" if en else "最优"}</span>' if is_best else ""
            val_text = _fmt_ct(med)
            if is_xu:
                sub_text = f'{st["min"]:.1f}–{st["max"]:.0f} ms'
                sub_html = f'<div class="bench-compile-sub">{sub_text}</div>'
                val_cls = "bench-xu-val bench-val-best" if is_best else "bench-xu-val"
                td_cls = "bench-xu-col bench-cell-best" if is_best else "bench-xu-col"
                cells.append(
                    f'<td class="{td_cls}">'
                    f'  <div class="bench-cell-wrap">'
                    f'    <div class="bench-val-row"><span class="{val_cls}">{val_text}</span>{best_pill}</div>'
                    f'    {sub_html}'
                    f'  </div>'
                    f'</td>'
                )
            else:
                ratio = st["ratio"]
                sub_html = ""
                if ratio is not None:
                    r_cls = _ratio_chip_cls(ratio)
                    r_title = (
                        f"Geometric mean of Xu / {lk} compile time across {st['count']} workloads (< 1.00× means Xu compiles faster)"
                        if en else
                        f"在 {st['count']} 项负载上 Xu / {lk} 编译耗时几何均值（低于 1.00× 表示 Xu 编译更快）"
                    )
                    sub_html = f'<div class="bench-compile-sub {r_cls}" title="{html.escape(r_title, quote=True)}">Xu {ratio:.2f}×</div>'
                td_cls = "num bench-cell-best" if is_best else "num"
                val_html = f'<strong class="bench-val-best">{val_text}</strong>{best_pill}' if is_best else val_text
                cells.append(
                    f'<td class="{td_cls}">'
                    f'  <div class="bench-cell-wrap">'
                    f'    <div class="bench-val-row">{val_html}</div>'
                    f'    {sub_html}'
                    f'  </div>'
                    f'</td>'
                )

        c_med, c_cov = cross_meds[lk]
        if c_med is None:
            cells.append('<td class="meta bench-cell-median">—</td>')
        else:
            is_c_best = (
                c_cov == len(active_configs)
                and best_cross_med is not None
                and abs(c_med - best_cross_med) < 1e-6
            )
            best_pill = f' <span class="bench-best-badge">{"Best" if en else "最优"}</span>' if is_c_best else ""
            c_text = _fmt_ct(c_med)
            if is_xu:
                all_v = all_vals_by_lang["Xu"]
                sub_html = f'<div class="bench-compile-sub">{min(all_v):.1f}–{max(all_v):.0f} ms</div>' if all_v else ""
            else:
                all_r = _geomean(all_ratios_by_lang[lk])
                r_cls = _ratio_chip_cls(all_r)
                sub_html = f'<div class="bench-compile-sub {r_cls}">Xu {all_r:.2f}×</div>' if all_r is not None else ""
            td_cls = "num bench-cell-median bench-cell-best" if is_c_best else "num bench-cell-median"
            val_html = f'<strong class="bench-val-best">{c_text}</strong>{best_pill}' if is_c_best else f'<strong>{c_text}</strong>'
            cells.append(
                f'<td class="{td_cls}">'
                f'  <div class="bench-cell-wrap">'
                f'    <div class="bench-val-row">{val_html}</div>'
                f'    {sub_html}'
                f'  </div>'
                f'</td>'
            )

        row_cls = ' class="bench-row-xu"' if is_xu else ''
        rows_html.append(f'<tr{row_cls}>{"".join(cells)}</tr>')

    title = (
        "Six-Platform Compile Time Comparison (Best of 5)"
        if en else
        "六大原生平台编译耗时对比（best-of-5）"
    )
    desc = (
        "Median best-of-5 single-file compile time across all measured workloads (already-built compilers). "
        "C, C++, and Rust use the exact O1–O3 build that achieved their fastest runtime. "
        "Sub-labels show Xu’s min–max range or Xu / peer geometric mean ratio (< 1.00× means Xu compiles faster)."
        if en else
        "全量实测负载的单文件编译耗时中位数（已构建编译器 5 次编译取最优）。"
        "C、C++ 与 Rust 均取各自取得最快运行耗时所对应的 O1–O3 编译配置；"
        "副标签展示 Xu 最小–最大区间或 Xu 相对各语言的几何均值倍率（低于 1.00× 表示 Xu 编译更快）。"
    )

    return f"""
<section class="bench-compile-section" id="bench-compile-section" aria-label="{title}">
  <div class="bench-compile-header">
    <div>
      <h2>{title}</h2>
      <p>{desc}</p>
    </div>
  </div>
  <div class="bench-workload-table-wrap">
    <table class="bench-workload-table">
      <thead>
        <tr>
          {''.join(th_cols)}
        </tr>
      </thead>
      <tbody>
        {''.join(rows_html)}
      </tbody>
    </table>
  </div>
</section>
"""


def render_quick_matrix(platforms: dict, groups: list[dict], en: bool) -> str:
    """Render a compact sortable 121-workload quick-comparison matrix panel."""
    active_configs = [c for c in PLATFORMS_CONFIG if c["id"] in platforms]
    has_ct = dataset_has_compile_time(platforms)
    has_cpp = dataset_has_cpp(platforms)
    cat_lookup = {c["key"]: c for c in CATEGORIES_CONFIG}
    rows = []
    for g in groups:
        ck = g["category"]
        cat_cfg = cat_lookup.get(ck, {"pill_en": ck, "pill_zh": ck})
        cat_label = cat_cfg["pill_en"] if en else cat_cfg["pill_zh"]
        for v in g["variants"]:
            ref = v["bench"]
            wname = ref["name"]
            desc = v.get("label_en" if en else "label_zh") or ref.get("desc_en" if en else "desc_zh", wname)
            p_payload = {}
            all_xu, all_ct, all_c, all_cpp, all_r, all_g, all_rss, all_bytes = [], [], [], [], [], [], [], []
            for cfg in active_configs:
                pid = cfg["id"]
                item = next((x for x in platforms[pid].get("benches", []) if x["name"] == wname), None)
                if not item:
                    continue
                xm = item.get("xu_wall_ms") if item.get("xu_status", "ok") == "ok" else None
                ct = get_bench_impl_metric(item, "Xu", "compile_ms") if has_ct else None
                cm = item.get("c_wall_ms")
                cppm = item.get("cpp_wall_ms") if has_cpp else None
                rm = item.get("rust_wall_ms")
                gm = item.get("go_wall_ms")
                rss = item.get("xu_rss_mib")
                byt = item.get("xu_bytes")
                rc = item.get("ratio_vs_c")
                rcpp = item.get("ratio_vs_cpp") if has_cpp else None
                rr = item.get("ratio_vs_rust")
                if xm and xm > 0: all_xu.append(xm)
                if ct and ct > 0: all_ct.append(ct)
                if cm and cm > 0: all_c.append(cm)
                if cppm and cppm > 0: all_cpp.append(cppm)
                if rm and rm > 0: all_r.append(rm)
                if gm and gm > 0: all_g.append(gm)
                if rss and rss > 0: all_rss.append(rss)
                if byt and byt > 0: all_bytes.append(byt / 1024.0)
                p_payload[pid] = {
                    "xu": xm, **({"ct": ct} if has_ct else {}),
                    "c": cm, **({"cpp": cppm} if has_cpp else {}),
                    "r": rm, "g": gm,
                    "rc": rc, **({"rcpp": rcpp} if has_cpp else {}),
                    "rr": rr, "rss": rss, "kb": (byt / 1024.0) if byt else None,
                }
            agg_xu = statistics.median(all_xu) if all_xu else None
            agg_ct = statistics.median(all_ct) if all_ct else None
            agg_c = statistics.median(all_c) if all_c else None
            agg_cpp = statistics.median(all_cpp) if all_cpp else None
            agg_r = statistics.median(all_r) if all_r else None
            agg_g = statistics.median(all_g) if all_g else None
            agg_rc = _geomean([v.get("rc") for v in p_payload.values() if v.get("rc")])
            agg_rcpp = _geomean([v.get("rcpp") for v in p_payload.values() if v.get("rcpp")]) if has_cpp else None
            agg_rr = _geomean([v.get("rr") for v in p_payload.values() if v.get("rr")])
            agg_rss = statistics.median(all_rss) if all_rss else None
            agg_kb = statistics.median(all_bytes) if all_bytes else None
            p_payload["all"] = {
                "xu": agg_xu, **({"ct": agg_ct} if has_ct else {}),
                "c": agg_c, **({"cpp": agg_cpp} if has_cpp else {}),
                "r": agg_r, "g": agg_g,
                "rc": agg_rc, **({"rcpp": agg_rcpp} if has_cpp else {}),
                "rr": agg_rr, "rss": agg_rss, "kb": agg_kb,
            }
            payload_attr = html.escape(json.dumps(p_payload), quote=True)
            xu_str = format_ms(agg_xu) if agg_xu else "—"
            ct_str = (f"{agg_ct:.1f}" if agg_ct >= 100 else format_ms(agg_ct)) if agg_ct else "—"
            c_str = format_ms(agg_c) if agg_c else "—"
            cpp_str = format_ms(agg_cpp) if agg_cpp else "—"
            r_str = format_ms(agg_r) if agg_r else "—"
            rc_str = f"{agg_rc:.2f}×" if agg_rc else "—"
            rcpp_str = f"{agg_rcpp:.2f}×" if agg_rcpp else "—"
            rr_str = f"{agg_rr:.2f}×" if agg_rr else "—"
            rss_str = f"{agg_rss:.1f} MiB" if agg_rss else "—"
            kb_str = f"{agg_kb:.0f} KiB" if agg_kb else "—"
            ct_cell = f'  <td class="bench-m-val" data-col="ct">{ct_str}</td>\n' if has_ct else ''
            cpp_cells = (
                f'  <td class="bench-m-val" data-col="cpp">{cpp_str}</td>\n'
                f'  <td class="bench-m-val bench-m-ratio {_ratio_chip_cls(agg_rcpp)}" data-col="rcpp">{rcpp_str}</td>\n'
                if has_cpp else ''
            )
            rows.append(
                f'<tr class="bench-matrix-row" data-name="{wname.lower()}" data-desc="{html.escape(desc.lower(), quote=True)}" data-category="{ck}" data-metrics="{payload_attr}">'
                f'  <td><button type="button" class="bench-matrix-jump" onclick="jumpToWorkloadCard(\'{wname}\')"><code>{wname}</code><span>{html.escape(desc)}</span></button></td>'
                f'  <td><span class="bench-matrix-cat">{cat_label}</span></td>'
                f'  <td class="bench-m-val bench-m-xu" data-col="xu">{xu_str}</td>'
                f'{ct_cell}'
                f'  <td class="bench-m-val" data-col="c">{c_str}</td>'
                f'  <td class="bench-m-val bench-m-ratio {_ratio_chip_cls(agg_rc)}" data-col="rc">{rc_str}</td>'
                f'{cpp_cells}'
                f'  <td class="bench-m-val" data-col="r">{r_str}</td>'
                f'  <td class="bench-m-val bench-m-ratio {_ratio_chip_cls(agg_rr)}" data-col="rr">{rr_str}</td>'
                f'  <td class="bench-m-val" data-col="rss">{rss_str}</td>'
                f'  <td class="bench-m-val" data-col="kb">{kb_str}</td>'
                f'  <td><button type="button" class="bench-matrix-src" onclick="openBenchCodeModal(\'{wname}\', \'{html.escape(desc, quote=True)}\')" title="{"Source" if en else "源码"}"><i class="xi xi-code"></i></button></td>'
                f'</tr>'
            )

    ct_hdr = [("Compile", "ct")] if has_ct else []
    ct_hdr_zh = [("Xu 编译", "ct")] if has_ct else []
    cpp_hdr = [("Clang++", "cpp"), ("vs Clang++", "rcpp")] if has_cpp else []
    cpp_hdr_zh = [("Clang++", "cpp"), ("对 Clang++", "rcpp")] if has_cpp else []
    headers = (
        [("Workload", ""), ("Domain", ""), ("Xu", "xu"), *ct_hdr, ("Clang", "c"), ("vs Clang", "rc"), *cpp_hdr, ("rustc", "r"), ("vs rustc", "rr"), ("RSS", "rss"), ("Size", "kb"), ("Code", "")]
        if en else
        [("工作负载", ""), ("领域", ""), ("Xu", "xu"), *ct_hdr_zh, ("Clang", "c"), ("对 Clang", "rc"), *cpp_hdr_zh, ("rustc", "r"), ("对 rustc", "rr"), ("内存 RSS", "rss"), ("二进制", "kb"), ("源码", "")]
    )
    ths = []
    for label, key in headers:
        if key:
            ths.append(f'<th><button type="button" class="bench-matrix-sort" data-sort="{key}" onclick="sortBenchMatrix(\'{key}\', this)">{label} <span aria-hidden="true">↕</span></button></th>')
        else:
            ths.append(f'<th>{label}</th>')

    return f"""
<section class="bench-quick-matrix-wrap" id="bench-quick-matrix" hidden>
  <div class="bench-quick-matrix-scroll">
    <table class="bench-quick-matrix">
      <thead><tr>{''.join(ths)}</tr></thead>
      <tbody id="bench-quick-matrix-body">
        {''.join(rows)}
      </tbody>
    </table>
  </div>
</section>
"""


def render_category_directory(populated_cats: list[dict], groups: list[dict], en: bool, platforms: dict | None = None) -> str:
    """Render a domain overview directory grid for one-click category filtering."""
    if not populated_cats:
        return ""
    dir_title = "Engineering Domains Directory" if en else "软件工程领域分类导航"
    dir_sub = (
        "Click any domain card to filter the matrix below. Domain badges show geometric mean ratios only for peers covering 100% of workloads in that domain and update with platform selection; individual algorithms and input sizes remain separate below."
        if en else
        "点击任意工程领域卡片即可在下方精准筛选该分类实测。卡片仅在对手覆盖该领域全部工作负载（100%）时显示几何均值倍率，并随上方平台切换联动；下方各算法与输入规模仍保持独立展示。"
    )
    active_configs = [c for c in PLATFORMS_CONFIG if platforms and c["id"] in platforms]
    by_platform_name = {
        c["id"]: {w["name"]: w for w in platforms[c["id"]].get("benches", [])}
        for c in active_configs
    }

    def _complete_peer_geo(names: list[str], ratio_key: str, by_name: dict[str, dict]) -> float | None:
        if not names:
            return None
        ratios: list[float] = []
        for name in names:
            w = by_name.get(name)
            if not w or w.get("xu_status", "ok") != "ok":
                return None
            if not comparable_metric(w.get("xu_wall_ms")):
                return None
            ratio = w.get(ratio_key)
            if not comparable_metric(ratio):
                return None
            ratios.append(float(ratio))
        return _geomean(ratios)

    def _peer_entries(geos_by_peer: dict[str, float | None], scope_label: str, n: int) -> list[dict]:
        entries: list[dict] = []
        for k, label in (("c", "vs C"), ("cpp", "vs C++"), ("rust", "vs Rust")):
            val = geos_by_peer.get(k)
            if val is not None:
                entries.append({
                    "text": f"{label} {val:.2f}×",
                    "cls": _ratio_chip_cls(val),
                    "title": f"{scope_label} · {n}/{n} workloads" if en else f"{scope_label} · {n}/{n} 项全覆盖",
                })
        if not entries and geos_by_peer.get("go") is not None:
            val = geos_by_peer["go"]
            entries.append({
                "text": f"vs Go {val:.2f}×",
                "cls": _ratio_chip_cls(val),
                "title": f"{scope_label} · {n}/{n} workloads" if en else f"{scope_label} · {n}/{n} 项全覆盖",
            })
        return entries

    cards = []
    peer_keys = ("c", "cpp", "rust", "go") if dataset_has_cpp(platforms) else ("c", "rust", "go")
    for cat_cfg in populated_cats:
        ck = cat_cfg["key"]
        cat_groups = [g for g in groups if g.get("category") == ck]
        variant_names = [v["bench"]["name"] for g in cat_groups for v in g["variants"]]
        present_names = set(variant_names)
        cat_desc = render_category_desc(cat_cfg, present_names, en)
        cat_name = cat_cfg["name_en"] if en else cat_cfg["name_zh"]
        count_text = (
            f"{len(cat_groups)} groups · {len(variant_names)} variants"
            if en else f"{len(cat_groups)} 组 · {len(variant_names)} 项"
        )
        geo_badge = ""
        geos_payload: dict[str, list[dict]] = {}
        if active_configs and variant_names:
            per_plat: dict[str, dict[str, float | None]] = {}
            for cfg in active_configs:
                pid = cfg["id"]
                p_geos = {
                    k: _complete_peer_geo(variant_names, f"ratio_vs_{k}", by_platform_name[pid])
                    for k in peer_keys
                }
                per_plat[pid] = p_geos
                scope_p = f"{cfg['name_en'] if en else cfg['name_zh']} {cfg['arch_tag']}"
                geos_payload[pid] = _peer_entries(p_geos, scope_p, len(variant_names))

            all_geos: dict[str, float | None] = {}
            for k in peer_keys:
                vals = [per_plat[cfg["id"]][k] for cfg in active_configs]
                all_geos[k] = _geomean(vals) if all(v is not None for v in vals) else None
            scope_all = f"All {len(active_configs)} platforms" if en else f"全 {len(active_configs)} 平台"
            geos_payload["all"] = _peer_entries(all_geos, scope_all, len(variant_names))

            initial_entries = geos_payload.get("all", [])
            if initial_entries:
                parts = [
                    f'<span class="bench-domain-geo {e["cls"]}" title="{html.escape(e["title"], quote=True)}">{html.escape(e["text"])}</span>'
                    for e in initial_entries
                ]
                geo_badge = '<div class="bench-domain-geos">' + "".join(parts) + '</div>'

        geos_attr = (
            f' data-geos="{html.escape(json.dumps(geos_payload, ensure_ascii=False), quote=True)}"'
            if geos_payload else ""
        )
        preview = variant_names[:4]
        chips = "".join(f'<code>{html.escape(n)}</code>' for n in preview)
        if len(variant_names) > 4:
            chips += f'<span class="bench-domain-more">+{len(variant_names) - 4}</span>'
        cards.append(
            f'<button type="button" class="bench-domain-card" data-cat="{ck}" aria-pressed="false"{geos_attr} onclick="selectBenchCategory(\'{ck}\', true)">'
            f'  <div class="bench-domain-card-top">'
            f'    <span class="bench-cat-icon">{cat_cfg["icon"]}</span>'
            f'    <span class="bench-domain-card-title">{cat_name}</span>'
            f'    <span class="bench-cat-count">{count_text}</span>'
            f'  </div>'
            f'  {geo_badge}'
            f'  <p class="bench-domain-card-desc">{cat_desc}</p>'
            f'  <div class="bench-domain-chips">{chips}</div>'
            f'</button>'
        )
    return f"""
<section class="bench-domain-directory" id="bench-domain-directory">
  <div class="bench-domain-dir-header">
    <h3 class="bench-domain-dir-title">{dir_title}</h3>
    <p class="bench-domain-dir-sub">{dir_sub}</p>
  </div>
  <div class="bench-domain-grid">
    {''.join(cards)}
  </div>
</section>
"""


def render_workload_bars_matrix(b_name: str, platforms: dict, en: bool) -> str:
    active_configs = [c for c in PLATFORMS_CONFIG if c["id"] in platforms]
    p_keys = ["all"] + [c["id"] for c in active_configs]
    langs_cfg = active_langs_config(platforms)
    bar_metrics = active_bar_metrics_config(platforms)

    panels = []
    for m_cfg in bar_metrics:
        mk = m_cfg["key"]
        unit = m_cfg["unit"]
        title = m_cfg["title_en"] if en else m_cfg["title_zh"]
        badge = m_cfg["badge_en"] if en else m_cfg["badge_zh"]
        icon = m_cfg["icon"]
        metric_values = workload_metric_values(b_name, platforms, mk)
        summaries = {lk: cross_platform_metric(values) for lk, values in metric_values.items()}

        # 计算每个平台的数据
        p_data = {}
        for pid in p_keys:
            lang_vals = []
            for lcfg in langs_cfg:
                lk = lcfg["key"]
                if pid == "all":
                    val_final = summaries[lk][0]
                else:
                    val_final = metric_values[lk][pid]
                lang_vals.append((lk, val_final))

            valid_nums = [v for lk, v in lang_vals if v is not None and v > 0]
            max_v = max(valid_nums) if valid_nums else 1.0

            if pid == "all":
                complete_nums = [summaries[lcfg["key"]][0] for lcfg in langs_cfg
                                 if summaries[lcfg["key"]][0] is not None
                                 and summaries[lcfg["key"]][0] > 0
                                 and summaries[lcfg["key"]][1] == summaries[lcfg["key"]][2]]
                min_v = min(complete_nums) if len(complete_nums) >= 2 else (min(valid_nums) if valid_nums else None)
            else:
                min_v = min(valid_nums) if len(valid_nums) >= 2 else None

            p_map = {}
            for lk, v in lang_vals:
                cov_info = summaries[lk] if pid == "all" else None
                is_partial = (cov_info is not None and cov_info[1] < cov_info[2])
                if v is None:
                    pct = 0.0
                    _, covered, total = summaries[lk]
                    txt = incomplete_metric_text(covered, total, en) if pid == "all" else "—"
                elif v == 0:
                    pct = 0.0
                    txt = zero_timing_text(unit, en)
                else:
                    pct = (v / max_v) * 100.0
                    ratio = round(v / min_v, 1) if min_v is not None else None
                    v_str = f"{v:.2f}" if v < 100 else f"{v:.1f}"
                    if unit == "KiB" and v >= 1000:
                        v_str = f"{v:,.0f}"

                    is_best = (min_v is not None and abs(v - min_v) < 1e-4 and not is_partial)
                    badge_best = f' <span class="bench-bar-badge-best">{"Best" if en else "最优"}</span>' if is_best else ""

                    if is_partial:
                        covered, total = cov_info[1], cov_info[2]
                        ratio_str = f" · {ratio:.1f}×" if (ratio is not None and abs(ratio - 1.0) >= 0.04) else ""
                        txt = f'{v_str} {unit} <small style="opacity:0.7">({covered}/{total}{ratio_str})</small>'
                    elif ratio is None or is_best or abs(ratio - 1.0) < 0.04:
                        txt = f"{v_str} {unit}{badge_best}"
                    else:
                        txt = f'{v_str} {unit} <small style="opacity:0.7">({ratio:.1f}×)</small>'
                p_map[lk] = {"pct": pct, "txt": txt}
            p_data[pid] = p_map

        bar_rows = []
        for lcfg in langs_cfg:
            lk = lcfg["key"]
            name = lcfg["name"]
            short_name = lcfg.get("short_name", name)
            fill_cls = lcfg["cls"]
            row_cls = lcfg["row_cls"]

            attrs = []
            for pid in p_keys:
                info = p_data[pid][lk]
                attrs.append(f'data-pct-{pid}="{info["pct"]:.1f}"')
                escaped_txt = html.escape(info["txt"], quote=True)
                attrs.append(f'data-txt-{pid}="{escaped_txt}"')

            def_info = p_data["all"][lk]
            def_pct = def_info["pct"]
            def_txt = def_info["txt"]

            bar_rows.append(
                f'<div class="bench-bar-row {row_cls}">'
                f'  <div class="bench-bar-label" title="{html.escape(name, quote=True)}">{html.escape(short_name)}</div>'
                f'  <div class="bench-bar-track">'
                f'    <div class="bench-bar-fill {fill_cls}" style="width: {def_pct:.1f}%;" {" ".join(attrs)}></div>'
                f'  </div>'
                f'  <div class="bench-bar-val"><span>{def_txt}</span></div>'
                f'</div>'
            )

        card_title_hint = f'Click to inspect {title} multi-platform table' if en else f'点击联动在下方切换查看 {title} 详细数据表'
        panels.append(
            f'<div class="bench-bar-panel" data-metric="{mk}" onclick="switchWorkloadTableMetric(\'{b_name}\', \'{mk}\')" title="{card_title_hint}">'
            f'  <div class="bench-bar-panel-header">'
            f'    <div class="bench-bar-panel-title">{icon} <span>{title}</span></div>'
            f'    <span class="bench-bar-panel-unit">{badge}</span>'
            f'  </div>'
            f'  <div class="bench-bar-rows">'
            f'    {"".join(bar_rows)}'
            f'  </div>'
            f'</div>'
        )

    if len(bar_metrics) == 4:
        bars_title = "4 Core Dimensions (Wall Time · Compile Time · Peak RSS · Binary Size)" if en else "4 核心维度横向条形对比（运行耗时 · 编译耗时 · 常驻内存 · 产物体积）"
        grid_cls = "bench-workload-bars-grid has-4-metrics"
    else:
        bars_title = "3 Core Dimensions (Wall Time · Peak RSS · Binary Size)" if en else "3 核心维度横向条形对比（运行耗时 · 常驻内存 · 产物体积）"
        grid_cls = "bench-workload-bars-grid"
    bars_hint = (
        "Cross-platform aggregate (6/6 required for Best) · * Below timer resolution"
        if en
        else "全架构按已通过平台实测综合 (未满6平台不参评最优) · * 计时精度不足"
    )

    return f"""
<div class="bench-workload-bars-wrap">
  <div class="bench-workload-bars-header">
    <div class="bench-workload-bars-title">
      <i class="xi xi-chart-bar xi-brand"></i>
      <span>{bars_title}</span>
    </div>
    <div class="bench-workload-bars-hint">
      {bars_hint}
    </div>
  </div>
  <div class="{grid_cls}">
    {''.join(panels)}
  </div>
</div>
"""


def render_coverage_overview_section(platforms: dict, en: bool) -> str:
    """Count real valid measurements; do not imply an aggregate speed score."""
    names = {b['name'] for p in platforms.values() for b in p.get('benches', [])}
    total = len(names) * len(PLATFORMS_CONFIG)
    metrics_cfg = active_metrics_config(platforms)
    headers = ''.join('<th>' + html.escape(m['title_en' if en else 'title_zh']) + '</th>'
                      for m in metrics_cfg)
    rows = []
    for language in active_langs_config(platforms):
        cells = []
        for metric in metrics_cfg:
            count = 0
            for cfg in PLATFORMS_CONFIG:
                platform = platforms.get(cfg['id'], {})
                if metric['key'] == 'rss_mib' and platform.get('rss_validated') is False:
                    continue
                count += sum(comparable_metric(get_bench_impl_metric(b, language['key'], metric['key']))
                             for b in platform.get('benches', []))
            cells.append(f'<td class="num" data-language="{language["key"]}" data-metric="{metric["key"]}">{count}/{total}</td>')
        rows.append('<tr><th>' + html.escape(language['name']) + '</th>' + ''.join(cells) + '</tr>')
    title = 'Measurement coverage' if en else '实测覆盖情况'
    explanation = ('Valid results / scheduled platform-workload pairs. Failed, unavailable and below-resolution measurements are excluded. Each algorithm and input size keeps its own results below.'
                   if en else '有效结果数 / 计划的平台负载组合数。失败、缺测和低于计时精度的结果不计入有效覆盖；各算法和输入规模的结果在下方分别展示。')
    return f'''
<div class="bench-cat-section bench-sec-radar">
  <div class="bench-cat-section-header"><h3 class="bench-cat-title">{title}</h3>
    <p class="bench-cat-desc">{explanation}</p></div>
  <div class="bench-workload-table-wrap"><table class="bench-workload-table">
    <thead><tr><th>{'Language' if en else '语言'}</th>{headers}</tr></thead>
    <tbody>{''.join(rows)}</tbody>
  </table></div>
</div>
'''


def render_footprint_integrated_section(platforms: dict, en: bool) -> str:
    """Render memory footprint and binary size: platforms as columns (horizontal), languages as rows (vertical). Highlights per-platform best cells."""
    active_configs = [c for c in PLATFORMS_CONFIG if c["id"] in platforms]

    # 横向表头：6 个目标平台
    th_cols_rss = [f'<th class="bench-td-lang-cell" style="width: 13%;">{"Language" if en else "实现语言"}</th>']
    th_cols_size = [f'<th class="bench-td-lang-cell" style="width: 16%;">{"Language" if en else "实现语言"}</th>']
    for c in active_configs:
        p_name = c["name_en"] if en else c["name_zh"]
        arch = c["arch_tag"]
        icon = c["icon"]
        arch_cls = "arch-arm" if "arm" in arch.lower() else "arch-x64"
        col_html_rss = (
            f'<th class="bench-th-platform" style="width: 11.5%;">'
            f'  <div class="bench-th-pname"><i class="xi {icon}"></i> <span>{p_name}</span> <span class="btn-arch {arch_cls}">{arch}</span></div>'
            f'</th>'
        )
        col_html_size = (
            f'<th class="bench-th-platform" style="width: 14%;">'
            f'  <div class="bench-th-pname"><i class="xi {icon}"></i> <span>{p_name}</span> <span class="btn-arch {arch_cls}">{arch}</span></div>'
            f'</th>'
        )
        th_cols_rss.append(col_html_rss)
        th_cols_size.append(col_html_size)

    th_cols_rss.append(f'<th style="width: 18%; text-align: left; padding-left: 14px;">{"GC Architecture" if en else "内存管理机制"}</th>')

    # 各语言配置定义
    langs_def = [
        ("xu", "Xu", "Xu", "零 GC · 编译期借用与 RAII 确定性析构", "Zero GC / RAII Scope Drop", True),
        ("c", "C <small>-O3</small>", "Clang -O3", "手动 free / 无运行时开销", "Manual free / Zero runtime", False),
        *( [("cpp", "C++ <small>-O3</small>", "Clang++ -O3", "零 GC · RAII 作用域析构", "Zero GC / RAII Scope Drop", False)] if dataset_has_cpp(platforms) else [] ),
        ("rs", "Rust <small>-O3</small>", "rustc", "零 GC · 所有权生命周期与 Drop", "Zero GC / Ownership Drop", False),
        ("go", "Go <small>native</small>", "Go", "并发三色标记清除 GC 运行时", "Concurrent Tracing GC Runtime", False),
    ]

    rss_rows = []
    size_rows = []

    for cls_key, label, match_prefix, gc_zh, gc_en, is_xu in langs_def:
        rss_cells = [f'<td class="bench-td-lang-cell"><strong class="bench-bar-lang {cls_key}">{label}</strong></td>' if is_xu else f'<td class="bench-td-lang-cell"><span class="bench-bar-lang {cls_key}">{label}</span></td>']
        size_cells = [f'<td class="bench-td-lang-cell"><strong class="bench-bar-lang {cls_key}">{label}</strong></td>' if is_xu else f'<td class="bench-td-lang-cell"><span class="bench-bar-lang {cls_key}">{label}</span></td>']

        for c in active_configs:
            pid = c["id"]
            p = platforms[pid]
            fp_list = p.get("footprint", [])
            fp = next((f for f in fp_list if match_prefix.lower() in f["impl"].lower()), None)
            
            if p.get("rss_validated") is False:
                rss_cells.append(f'<td class="meta">{"Pending retest" if en else "待复测"}</td>')
            elif fp and fp.get("rss"):
                rss_cells.append(f'<td class="num">{fp["rss"]} MiB</td>')
            else:
                rss_cells.append('<td class="meta">—</td>')
            if fp and fp.get("size"):
                size_cells.append(f'<td class="num">{fp["size"]} KiB</td>')
            else:
                size_cells.append('<td class="meta">—</td>')

        # 内存管理机制说明单元格
        gc_text = gc_en if en else gc_zh
        rss_cells.append(f'<td style="text-align: left; padding-left: 14px;"><small>{gc_text}</small></td>')

        row_cls = ' class="bench-row-xu"' if is_xu else ''
        rss_rows.append(f'<tr{row_cls}>{"".join(rss_cells)}</tr>')
        size_rows.append(f'<tr{row_cls}>{"".join(size_cells)}</tr>')

    sec_title = "Memory Footprint & Binary Size (All Platforms & Languages)" if en else "全平台内存与独立二进制体积"
    sec_desc = (
        "Each cell spans different workloads, not a matched-workload memory ranking. "
        if en else "每格覆盖不同负载，不能用范围下限评整体最优。"
    )
    sec_desc += rss_method_note(platforms, en)

    h3_rss = "1. Range of per-workload median peak RSS (MiB; no overall ranking)" if en else "1. 各负载峰值 RSS 中位数范围（MiB，不作整体排名）"
    h3_size = "2. Binary-size range across workloads (unstripped KiB; no overall ranking)" if en else "2. 不同负载的未裁剪二进制体积范围（KiB，不作整体排名）"

    return f"""
<div class="bench-cat-section bench-sec-footprint">
  <div class="bench-cat-section-header">
    <div class="bench-cat-title-wrap">
      <span class="bench-cat-icon">{SVG_BRAIN}</span>
      <h3 class="bench-cat-title">{sec_title}</h3>
      <span class="bench-cat-count">{'All Peers Compared' if en else (f'{len(langs_def)} 语言全平台横测')}</span>
    </div>
    <p class="bench-cat-desc">{sec_desc}</p>
  </div>

  <!-- 1. RSS 对比表：横向各平台，纵向各语言 -->
  <div class="bench-subtable-title"><strong>{h3_rss}</strong></div>
  <div class="bench-workload-table-wrap" style="margin-bottom: 24px;">
    <table class="bench-workload-table">
      <thead>
        <tr>
          {''.join(th_cols_rss)}
        </tr>
      </thead>
      <tbody>
        {''.join(rss_rows)}
      </tbody>
    </table>
  </div>

  <!-- 2. Binary Size 对比表：横向各平台，纵向各语言 -->
  <div class="bench-subtable-title"><strong>{h3_size}</strong></div>
  <div class="bench-workload-table-wrap">
    <table class="bench-workload-table">
      <thead>
        <tr>
          {''.join(th_cols_size)}
        </tr>
      </thead>
      <tbody>
        {''.join(size_rows)}
      </tbody>
    </table>
  </div>
</div>
"""


def render_transparency_charter_section(meta: dict, en: bool) -> str:
    badge_text = "Openness & Transparency Charter" if en else "阳光公开与可审计承诺"
    title_text = "Transparent, Auditable Cross-Language Benchmarks" if en else "全源码公开、可审计的跨语言性能实测"
    desc_text = (
        "Every benchmark runs automatically inside GitHub Actions cloud runners across isolated OS environments. "
        "Test implementations, compilation flags, execution environments, and raw metrics are 100% open-source and publicly auditable, "
        "with known path or model asymmetries (HW vs SW crypto, compiler recurrence/periodic folding, M:N coroutines vs OS threads) disclosed per workload and separated from the Core Single-Threaded cohort."
        if en else
        "所有基准测试均由 GitHub Actions CI 在多系统隔离云端环境下全自动化执行。"
        "全部语言测试源码、环境配置、编译指令与原始测量数据全部透明开放，接受全球开发者审阅；"
        "软硬件密码路径差异、编译器折叠特化与并发调度模型差异均在各卡片显式披露，并从「单线程同构核心」均值中单列拆分。"
    )

    run_url = html.escape(meta.get("run_url", "https://github.com/xulang-org/bench"), quote=True)
    commit = html.escape(meta.get("xu_commit", "unrecorded"))

    pills = [
        f'<span class="bench-charter-pill"><i class="xi xi-server"></i> <span>{"Automated CI: GitHub Actions" if en else "全自动 CI: GitHub Actions 云端流水线"}</span></span>',
        f'<span class="bench-charter-pill"><i class="xi xi-check-circle"></i> <span>{"Compiler Bootstrap Verified: Gen2 = Gen3" if en else "编译器闭包核验: Gen2 = Gen3 自举一致"}</span></span>',
        f'<a class="bench-charter-pill pill-link" href="{run_url}" target="_blank" rel="noopener noreferrer"><i class="xi xi-external-link"></i> <span>{"Source Actions Run" if en else "来源 Actions 运行"} (<code>{commit}</code>)</span></a>',
        f'<a class="bench-charter-pill pill-link" href="https://github.com/xulang-org/bench" target="_blank" rel="noopener noreferrer"><i class="xi xi-github"></i> <span>{"github.com/xulang-org/bench" if en else "评测套件开源仓库"}</span></a>',
        f'<a class="bench-charter-pill pill-link" href="/benchmarks.json" target="_blank"><i class="xi xi-download"></i> <span>{"Raw Dataset: benchmarks.json" if en else "原始全量数据集: benchmarks.json"}</span></a>',
    ]

    p1_title = "100% Open-Source Implementations" if en else "100% 评测源码透明开放"
    workload_count = meta["total_benches"]
    p1_desc = (
        f"Implementations for all {workload_count} workloads are publicly accessible, with Xu, C, C++, Rust, and Go references where available. Inspect algorithm structure with the in-page 'View Source' modal or browse on GitHub."
        if en else
        f"全部 {workload_count} 项负载的实现源码公开，按适用范围提供 Xu、C、C++、Rust、Go 对照。可在页面卡片点击【查看源码】对比算法结构，或直接查看 GitHub 仓库。"
    )

    p2_title = "Same-Algorithm Ports & Fairness Disclosures" if en else "同构算法与差异显式披露"
    fv = int(meta.get("suite_fairness_version") or 1)
    if fv >= 2:
        p2_desc = (
            "Workloads use matched algorithmic logic across languages, with C, C++, and Rust selecting the lowest measured median among O1–O3. Under fairness v2, symmetric pure-software AES runs inside the Core cohort, while stdlib/HW crypto, microbenchmarks with anti-folding runtime bounds, and M:N coroutines vs OS threads are disclosed explicitly and excluded from the Core Single-Threaded cohort."
            if en else
            "各语言遵循相同算法结构，C、C++ 与 Rust 自动选取 O1~O3 最优实测中位数，Go 采用官方标准编译参数。fairness v2 口径下纯软件 AES 计入核心队列，标准库/硬件密码、带防折叠运行时上界微基准及并发模型差异均已显式披露，并从单线程同构核心均值单列拆分。"
        )
    else:
        p2_desc = (
            "Workloads use matched algorithmic logic across languages, with C and Rust selecting the lowest measured median among O1–O3. Known differences in 0.18.2 (HW AES vs SW lookup, recurrence/periodic folding on fib/loop_sum, and M:N coroutines vs OS threads) are disclosed explicitly and excluded from the Core Single-Threaded cohort."
            if en else
            "各语言遵循相同算法结构，C 与 Rust 自动选取 O1~O3 最优实测中位数，Go 采用官方标准编译参数。0.18.2 快照中存在的 AES 软硬件路径差异、fib/loop_sum 折叠及并发模型差异均已显式披露，并从单线程同构核心口径中拆分。"
        )

    p3_title = "Automated Dual-Arch 6-Platform CI" if en else "双架构 6 平台自动化 CI 并行"
    p3_desc = (
        "Concurrently measured across macOS, Linux, and Windows on both ARM64 and x86_64 architectures. Every data point is generated in cloud runners without manual local machine selection."
        if en else
        "涵盖 macOS、Linux、Windows 三大操作系统及 ARM64 与 x86_64 双架构。所有数据均由云端自动化流水线并行采集并实时出具，杜绝任何人工挑选的单机数据。"
    )

    p4_title = "7-Run Median & Open Dataset" if en else "7 次冷启动中位数与全量数据开放"
    p4_desc = (
        "Seven independent whole-program executions per implementation; wall time uses the median, accounting for cold launch overhead. Peak RSS and unstripped binary size are reported faithfully with full JSON datasets."
        if en else
        "每项负载独立运行 7 次整进程取中位数（计入进程冷启动开销）；真实展示峰值物理 RSS 与未裁剪二进制体积；提供全量原始结构化数据集供全球查验复现。"
    )

    return f"""
<div class="bench-charter-card">
  <div class="bench-charter-top">
    <div class="bench-charter-badge">
      <i class="xi xi-shield-check"></i>
      <span>{badge_text}</span>
    </div>
    <h2 class="bench-charter-title">
      <i class="xi xi-verified xi-brand" style="color: #10b981;"></i>
      <span>{title_text}</span>
    </h2>
    <p class="bench-charter-desc">{desc_text}</p>
    <div class="bench-charter-meta-row">
      {''.join(pills)}
    </div>
  </div>
  <div class="bench-charter-grid">
    <div class="bench-pillar-card">
      <div class="bench-pillar-header">
        <span class="bench-pillar-icon icon-green"><i class="xi xi-code"></i></span>
        <h4 class="bench-pillar-title">{p1_title}</h4>
      </div>
      <p class="bench-pillar-body">{p1_desc}</p>
    </div>
    <div class="bench-pillar-card">
      <div class="bench-pillar-header">
        <span class="bench-pillar-icon icon-blue"><i class="xi xi-check-circle"></i></span>
        <h4 class="bench-pillar-title">{p2_title}</h4>
      </div>
      <p class="bench-pillar-body">{p2_desc}</p>
    </div>
    <div class="bench-pillar-card">
      <div class="bench-pillar-header">
        <span class="bench-pillar-icon icon-purple"><i class="xi xi-server"></i></span>
        <h4 class="bench-pillar-title">{p3_title}</h4>
      </div>
      <p class="bench-pillar-body">{p3_desc}</p>
    </div>
    <div class="bench-pillar-card">
      <div class="bench-pillar-header">
        <span class="bench-pillar-icon icon-orange"><i class="xi xi-database"></i></span>
        <h4 class="bench-pillar-title">{p4_title}</h4>
      </div>
      <p class="bench-pillar-body">{p4_desc}</p>
    </div>
  </div>
</div>
"""


def render_methodology_audit_section(platforms: dict, meta: dict, en: bool) -> str:
    sec_title = "Benchmark Methodology & Execution Environment" if en else "评测方法与运行环境"
    rss_note = rss_method_note(platforms, en)
    fixed_point = {'gen2_gen3': 'Gen2 = Gen3', 'gen3_gen4': 'Gen3 = Gen4'}.get(meta.get('fixed_point_pair'))
    fixed_point_note = ''
    if fixed_point:
        fixed_point_note = (f' Bootstrap fixed point: {fixed_point}.' if en
                            else f'自举定点为 {fixed_point}。')
    has_ct = dataset_has_compile_time(platforms)
    ct_note = (
        " Compile time records the best of 5 invocations of already-built compilers (with C, C++, and Rust matched to their fastest-wall-time O1–O3 artifact)."
        if en else
        " 编译耗时为已构建编译器 5 次单文件编译的最优耗时（C、C++ 与 Rust 取各自取得最快运行耗时所对应的 O1–O3 编译配置）。"
    ) if has_ct else ""
    desc = (
        f"Seven whole-program executions per implementation; reported wall time is the median including process launch. "
        f"The rankings use default Xu optimization. C, C++, and Rust select the lowest measured median among O1/O2/O3.{ct_note} {rss_note} "
        f"Only successful, output-verified runs carry metrics. Failures retain their status and diagnostics. Compiler identities and source closures were verified.{fixed_point_note}"
        f" The upstream xulang-org/bench repository also evolves with additional engineering-domain workloads (Web protocols & serialization, storage/databases, systems/tooling, graphics/AI, GAPBS, Transformer/HNSW, RISC-V/DEFLATE, Raft, ML-KEM, PLB2, SciMark2, AWFY, and concurrency); new domains and suites appear here automatically once measured across all six CI platforms."
        if en else
        f"每项实现独立运行七次整进程，展示包含进程冷启动的 Wall 耗时中位数。"
        f"排行使用 Xu 默认优化，C、C++ 与 Rust 取同平台 O1/O2/O3 中位数的最小值。{ct_note}{rss_note}"
        f"仅成功且通过输出校验的运行记录实测指标，失败项保留状态和诊断。已核验编译器身份与源码闭包。{fixed_point_note}"
        f" 上游 xulang-org/bench 仓库持续按软件工程全领域扩充跨语言负载（涵盖 Web 与协议序列化、数据库存储与 Raft、系统工具链/RISC-V/DEFLATE、图形与 Transformer/HNSW、GAPBS、ML-KEM、PLB2、SciMark2、AWFY 与并发套件等）；新增分类与套件在完成六平台统一 CI 实测并导入后即自动呈现在本看板。"
    )

    t1_title = "Audited Platform & Telemetry Matrix" if en else "6 大目标测试机环境与遥测机制"
    th_p = "Target Platform" if en else "测试目标平台"
    th_arch = "Architecture" if en else "芯片架构"
    th_telemetry = "Memory & Time Accounting" if en else "统计口径与遥测机制"

    platforms_rows = [
        ("macOS ARM64", "Apple Silicon (M-series)", "wait4 · 整进程峰值物理 RSS 与 CPU 耗时"),
        ("Linux ARM64", "ARM64 (Ubuntu Cloud)", "exec 后独立地址空间峰值 RSS (排除跟踪开销)"),
        ("Windows ARM64", "ARM64 (Windows)", "目标进程工作集峰值 (Peak Working Set)"),
        ("macOS x86_64", "Intel Core x86_64", "wait4 · 整进程峰值物理 RSS 与 CPU 耗时"),
        ("Linux x86_64", "AMD64 / x86_64 (Ubuntu Cloud)", "exec 后独立地址空间峰值 RSS (排除跟踪开销)"),
        ("Windows x86_64", "AMD64 / x86_64 (Windows)", "目标进程工作集峰值 (Peak Working Set)"),
    ] if not en else [
        ("macOS ARM64", "Apple Silicon (M-series)", "wait4: whole-process peak RSS & CPU time"),
        ("Linux ARM64", "ARM64 (Ubuntu Cloud)", "post-exec address space peak RSS (tracing excluded)"),
        ("Windows ARM64", "ARM64 (Windows)", "Target process peak working set"),
        ("macOS x86_64", "Intel Core x86_64", "wait4: whole-process peak RSS & CPU time"),
        ("Linux x86_64", "AMD64 / x86_64 (Ubuntu Cloud)", "post-exec address space peak RSS (tracing excluded)"),
        ("Windows x86_64", "AMD64 / x86_64 (Windows)", "Target process peak working set"),
    ]

    p_trs = []
    for pname, parch, ptelemetry in platforms_rows:
        p_trs.append(
            f'<tr><td><strong>{pname}</strong></td><td><code>{parch}</code></td><td><small>{ptelemetry}</small></td></tr>'
        )

    has_cpp = dataset_has_cpp(platforms)
    t2_title = (
        f"{5 if has_cpp else 4} Compiler Toolchains & Optimization Flags"
        if en else
        f"{5 if has_cpp else 4} 大语言体系编译器基准与参数"
    )
    th_lang = "Language / Toolchain" if en else "语言体系 / 编译器"
    th_flag = "Build Flags" if en else "构建参数 / 优化级别"
    th_rt = "Runtime & Memory Model" if en else "运行时与内存机制"

    compilers_rows = [
        ("Xu", "xu build（版本默认优化参数）", "零 GC · 编译期借用生命周期与 RAII 确定性析构"),
        ("C (Clang)", "clang -O1 / -O2 / -O3 (取最优，Unix 附加 -lm)", "手动 free · 零运行时开销 (性能标尺)"),
        *( [("C++ (Clang++)", "clang++ -std=c++20 -O1 / -O2 / -O3 (取最优)", "零 GC · RAII 作用域析构与标准库容器")] if has_cpp else [] ),
        ("Rust (rustc)", "rustc -C opt-level=1 / 2 / 3 (取最优)", "零 GC · 所有权生命周期与 Scope Drop"),
        ("Go", "go build (native)", "并发三色标记清除 GC 运行时 (含并发调度器)"),
    ] if not en else [
        ("Xu", "xu build (versioned defaults)", "Zero GC / RAII Scope Drop / Native machine-code backend"),
        ("C (Clang)", "clang -O1 / -O2 / -O3 (lowest median, -lm on Unix)", "Manual memory management / Zero runtime"),
        *( [("C++ (Clang++)", "clang++ -std=c++20 -O1 / -O2 / -O3 (lowest median)", "Zero GC / RAII Scope Drop / STL")] if has_cpp else [] ),
        ("Rust (rustc)", "rustc -C opt-level=1 / 2 / 3 (lowest median)", "Zero GC / Ownership Drop / LLVM Backend"),
        ("Go", "go build (native)", "Concurrent Tracing GC runtime & Scheduler"),
    ]

    c_trs = []
    for clang, cflag, crt in compilers_rows:
        c_trs.append(
            f'<tr><td><strong>{clang}</strong></td><td><code>{cflag}</code></td><td><small>{crt}</small></td></tr>'
        )

    bench_commit = meta.get('bench_commit', '')
    checkout = f'git checkout {bench_commit} && ' if re.fullmatch(r'[0-9a-f]{40}', bench_commit) else ''
    repro_cmd = html.escape('git clone https://github.com/xulang-org/bench.git && cd bench && '
                           + checkout + f'XU_ROOT=/path/to/xu-source-{meta["xu_version"]} '
                           + 'python3 scripts/bench_crosslang.py '
                           + f'--xu /path/to/xu-sdk-{meta["xu_version"]}/bin/xu '
                           + '--iters 7 --out reports/crosslang.txt', quote=True)
    source_commit = html.escape(meta.get('xu_commit', 'unrecorded'))
    repro_note = (f'Replace both /path/to paths: XU_ROOT is the Xu source checkout at {source_commit}; --xu is the matching published SDK executable (xu.exe on Windows).'
                  if en else f'请替换两个 /path/to 路径：XU_ROOT 指向提交 {source_commit} 的 Xu 源码检出，--xu 指向对应正式 SDK 的可执行文件（Windows 为 xu.exe）。')
    copy_btn_txt = "Copy Command" if en else "复制复现指令"

    return f"""
<div class="bench-audit-box">
  <div class="bench-audit-header">
    <h3 class="bench-audit-title">
      <i class="xi xi-shield-check xi-brand"></i>
      <span>{sec_title}</span>
    </h3>
    <p class="bench-audit-desc">{desc}</p>
  </div>

  <div class="bench-audit-grid">
    <div class="bench-audit-card">
      <div class="bench-audit-card-title"><i class="xi xi-server"></i> <span>{t1_title}</span></div>
      <table class="bench-audit-table">
        <thead>
          <tr><th>{th_p}</th><th>{th_arch}</th><th>{th_telemetry}</th></tr>
        </thead>
        <tbody>
          {''.join(p_trs)}
        </tbody>
      </table>
    </div>

    <div class="bench-audit-card">
      <div class="bench-audit-card-title"><i class="xi xi-terminal"></i> <span>{t2_title}</span></div>
      <table class="bench-audit-table">
        <thead>
          <tr><th>{th_lang}</th><th>{th_flag}</th><th>{th_rt}</th></tr>
        </thead>
        <tbody>
          {''.join(c_trs)}
        </tbody>
      </table>
    </div>
  </div>

  <p class="meta">{repro_note}</p>
  <div class="bench-repro-console">
    <div><span style="opacity: 0.6; user-select: none;">$ </span><span>{repro_cmd}</span></div>
    <button type="button" class="bench-repro-btn" onclick="copyBenchReproCmd(this, '{repro_cmd}')">
      <i class="xi xi-copy"></i> <span>{copy_btn_txt}</span>
    </button>
  </div>
</div>
"""


def rss_method_note(platforms: dict, en: bool) -> str:
    if any(p.get("rss_validated") is False for p in platforms.values()):
        return (
            "Legacy Linux RSS includes launcher memory and is withheld pending a retest."
            if en else "旧 Linux 采样混入启动进程内存，RSS 暂不展示，等待复测。"
        )
    return (
        "Linux peak RSS is collected in a separate post-exec run; tracing is excluded from wall time. "
        "macOS uses wait4 and Windows uses peak working set; these OS accounting methods differ."
        if en else
        "Linux 另次运行读取 exec 后目标地址空间的峰值 RSS，跟踪开销不计入耗时。"
        "macOS 使用 wait4，Windows 使用峰值工作集；各系统的内存统计口径不同。"
    )


def render_toolchain_versions(platforms: dict, version: str, en: bool) -> str:
    title = "Toolchain versions from this run" if en else "本轮实测工具链版本"
    absent = "Unavailable" if en else "本轮未提供"
    has_cpp = dataset_has_cpp(platforms)
    tool_keys = ("clang", "clang++", "rustc", "go") if has_cpp else ("clang", "rustc", "go")
    tool_hdrs = "<th>Clang</th><th>Clang++</th><th>Rust</th><th>Go</th>" if has_cpp else "<th>Clang</th><th>Rust</th><th>Go</th>"
    rows = []
    for target, data in platforms.items():
        versions = data.get("toolchains", {})
        values = [target, "Xu " + version] + [versions.get(key) or absent for key in tool_keys]
        rows.append("<tr>" + "".join("<td><code>" + html.escape(value) + "</code></td>" for value in values) + "</tr>")
    return (f'<h2>{title}</h2><div class="doc-table-wrap"><table class="bench-toolchains">'
            f'<thead><tr><th>Platform</th><th>Xu</th>{tool_hdrs}</tr></thead>'
            '<tbody>' + "".join(rows) + '</tbody></table></div>')


def render_pending_workloads(sources: dict, platforms: dict, en: bool) -> str:
    measured = {
        bench["name"]
        for platform in platforms.values()
        for bench in platform.get("benches", [])
        if bench.get("xu_wall_ms") is not None
    }
    if "http_concurrent" not in sources or "http_concurrent" in measured:
        return ""
    title = "Workloads awaiting measurement" if en else "等待统一测量的负载"
    description = (
        "HTTP concurrency: 16 workers × 200 loopback requests, with Xu, Go and Rust source. "
        "This workload is excluded from the official measured workload count and ratios until matching measurements are available."
        if en else
        "HTTP 并发：16 个 worker × 200 次自环回请求，提供 Xu、Go 和 Rust 源码。"
        "该负载等待统一测量，暂不计入正式实测负载数量与性能比值。"
    )
    button = "View HTTP workload source" if en else "查看 HTTP 负载源码"
    return f'''<section class="bench-section" id="pending-workloads">
  <h2>{title}</h2>
  <p>{description}</p>
  <button type="button" class="bench-src-modal-btn" onclick="openBenchCodeModal('http_concurrent', 'HTTP concurrency')">{button}</button>
</section>'''


def render_outcome_summary(platforms: dict, en: bool) -> str:
    rows = []
    total = failed = 0
    for cfg in PLATFORMS_CONFIG:
        benches = platforms.get(cfg['id'], {}).get('benches', [])
        failures = sum(b.get('xu_status', 'ok') != 'ok' for b in benches)
        total += len(benches)
        failed += failures
        rows.append(f"<li>{cfg['name_en']} {cfg['arch_tag']}: "
                    + (f'{len(benches) - failures} passed / {failures} failed' if en
                       else f'{len(benches) - failures} 项通过 / {failures} 项失败') + '</li>')
    if not failed:
        return ''
    title = (f'Xu: {total - failed}/{total} platform-workload checks passed; {failed} failed'
             if en else f'Xu：{total - failed}/{total} 次平台负载检查通过，{failed} 项失败')
    explanation = ('Failed workloads remain in the suite with diagnostics. They have no performance metrics or ranking.'
                   if en else '失败负载继续保留并显示诊断，不填写性能指标、不参与排名。')
    return (f'<aside class="bench-outcome-summary" data-failed-count="{failed}"><strong>{title}</strong>'
            f'<p>{explanation}</p><ul>{"".join(rows)}</ul></aside>')


def render_peer_failures(platforms: dict, en: bool) -> str:
    rows = []
    peers = set()
    for cfg in PLATFORMS_CONFIG:
        for bench in platforms.get(cfg['id'], {}).get('benches', []):
            for name, result in bench.get('implementations', {}).items():
                status = result.get('status', 'ok')
                if name == 'Xu' or status not in FAILURES:
                    continue
                peers.add(name)
                label = FAILURES[status][0 if en else 1]
                heading = f"{cfg['name_en']} {cfg['arch_tag']} · {bench['name']} · {name}: {label}"
                rows.append(f'<li><strong>{html.escape(heading)}</strong>'
                            f'<pre>{html.escape(result.get("error", ""))}</pre></li>')
    if not rows:
        return ''
    title = (f'Comparison measurements: {len(rows)} failed' if en
             else f'比较程序测量：{len(rows)} 项失败')
    title += ' (' + ', '.join(sorted(peers)) + ')'
    explanation = ('Failed comparison results have no metrics, ratios or ranking.' if en
                   else '失败的比较结果不填写性能指标，不计算倍率、不参与排名。')
    details = 'View failure diagnostics' if en else '查看失败诊断'
    return (f'<aside class="bench-outcome-summary" data-peer-failed-count="{len(rows)}">'
            f'<strong>{html.escape(title)}</strong><p>{explanation}</p><details><summary>{details}</summary>'
            f'<ul>{"".join(rows)}</ul></details></aside>')


def render_page(data: dict, lang: str) -> str:
    en = lang == "en"
    meta = data["metadata"]
    fv = dataset_fairness_version(data)
    version = meta.get("xu_version", "")
    if not re.fullmatch(r"(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)", version):
        raise ValueError(f"Official benchmark requires an official release (x.y.z), got: {version}")
    platforms = data.get("platforms", {})
    categories = data["categories"]
    workload_count = meta["total_benches"]
    group_count = len(platform_groups(platforms))

    title = (
        "Benchmarks — Cross-Language & Multi-Architecture Performance"
        if en
        else f"横向测评 — {workload_count} 项跨语言与双架构性能实测"
    )

    h1_text = (
        "Multi-Architecture Cross-Language Benchmarks"
        if en
        else "全量跨语言与双架构性能基准评测"
    )

    if dataset_has_cpp(platforms):
        peers_en = "C (best Clang O1–O3), C++20 (best Clang++ O1–O3), Rust (best rustc O1–O3), and Go (go build)"
        peers_zh = "C（Clang O1–O3 最佳）、C++20（Clang++ O1–O3 最佳）、Rust（rustc O1–O3 最佳）及 Go（go build）"
    else:
        peers_en = "C (best Clang O1–O3), Rust (best rustc O1–O3), and Go (go build)"
        peers_zh = "C（Clang O1–O3 最佳）、Rust（rustc O1–O3 最佳）及 Go（go build）"
    lead_text = (
        f"Rigorous, reproducible cross-language benchmarks comparing Xu v{meta['xu_version']} "
        f"against {peers_en} across {group_count} groups and {workload_count} measured workload variants. "
        f"Concurrently verified across dual architectures (ARM64 & x86_64) on macOS, Linux, and Windows."
        if en
        else f"严谨、可复现的跨语言横向评测：在 {group_count} 个项目组、{workload_count} 个实测负载变体下，将 Xu v{meta['xu_version']} "
        f"与 {peers_zh} 进行同算法全维度对照。"
        f"覆盖 ARM64 与 x86_64 双架构，以及 macOS、Linux、Windows 三大操作系统自动化 CI 实测。"
    )

    meta_text = (
        f"Updated: {meta['date']} · Measured Xu v{meta['xu_version']} · Dual-Architecture (ARM64 + x86_64)"
        if en
        else f"更新于 {meta['date']} · 实测 Xu v{meta['xu_version']} · 双架构（ARM64 + x86_64）多平台实测"
    )

    banner_text = (
        'Continuous benchmarks run automatically in GitHub Actions CI across macOS, Linux, and Windows (ARM64 + x86_64). '
        'Suite source code and test harness are fully open-source in the '
        '<a href="https://github.com/xulang-org/bench" target="_blank" rel="noopener noreferrer">bench repository</a>. '
        'Raw dataset: <a href="/benchmarks.json">benchmarks.json</a>.'
        if en
        else '横向基准测试由 GitHub Actions CI 自动化流水线在 macOS、Linux、Windows 双架构（ARM64 + x86_64）环境下并行运行。'
        '全量评测源码与测量方法完全开源于 '
        '<a href="https://github.com/xulang-org/bench" target="_blank" rel="noopener noreferrer">bench 仓库</a>。'
        '原始结构化数据集：<a href="/benchmarks.json">benchmarks.json</a>。'
    )

    run_url = html.escape(meta.get("run_url", "https://github.com/xulang-org/bench"), quote=True)
    commit = html.escape(meta.get("xu_commit", "unrecorded"))
    fairness_en = (
        'In fairness v2, AES workloads use symmetric pure-software byte algebra in the Core cohort, while stdlib crypto (<code>sha256_chain</code>/<code>md5_chain</code>; ARM64 hardware SHA-256), '
        'anti-folded microbenchmarks (<code>startup</code>/<code>fib</code>/<code>loop_sum</code>/<code>method_sum</code>), and mixed-model concurrency (Xu M:N coroutines vs Go goroutines, Rust <code>std::thread</code>, and C pthreads/Win32 threads) are separated from the Core Single-Threaded cohort.'
        if fv >= 2 else
        'In 0.18.2, Xu #crypto/aes uses hardware AES-NI/ARMv8 Crypto while peers use software tables; '
        'SHA-256 uses hardware instructions on ARM64; fib(34)/loop_sum/method_sum reflect compiler folding; concurrency compares Xu M:N coroutines against Go goroutines and Rust std::thread OS threads. '
        'These items are separated from the Core Single-Threaded cohort.'
    )
    fairness_zh = (
        'fairness v2 口径下，AES 用例以对称纯软件字节代数归入核心队列；标准库密码（<code>sha256_chain</code>/<code>md5_chain</code>，ARM64 使用硬件 SHA-256 指令）、带防折叠运行时上界的微基准（<code>startup</code>/<code>fib</code>/<code>loop_sum</code>/<code>method_sum</code>）与并发对照（Xu M:N 协程对比 Go goroutine、Rust <code>std::thread</code> 与 C pthreads/Win32 线程）均已从单线程同构核心均值单列拆分。'
        if fv >= 2 else
        '0.18.2 快照中，Xu #crypto/aes 使用硬件指令而对照侧为纯软件查表；SHA-256 在 ARM64 上使用硬件指令；fib(34)/loop_sum/method_sum 存在编译器折叠；并发项对比 Xu M:N 协程与 Go goroutine / Rust std::thread OS 线程。以上项目均已从单线程同构核心均值单列拆分。'
    )
    ratio_peers_en = "C/C++/Rust" if dataset_has_cpp(platforms) else "C/Rust"
    ratio_peers_zh = "C、C++、Rust" if dataset_has_cpp(platforms) else "C、Rust"
    banner_text += (
        f' <a href="{run_url}">Source Actions run</a> · Xu <code>{commit}</code>. '
        f'Ratios use the lowest same-platform {ratio_peers_en} O1–O3 median. A dash means no measurement. '
        'Different runner timings are not speedup evidence. ' + fairness_en
        if en else
        f' <a href="{run_url}">来源 Actions 运行</a> · Xu <code>{commit}</code>。'
        f'倍数使用同平台 {ratio_peers_zh} O1–O3 中位数的最小值；横线表示没有实测数据。不同机器的绝对耗时不能作为加速证据。' + fairness_zh
    )
    banner_text += (' Related workloads share a display group. Each algorithm, input size, source and result remains separate; variants are never pooled.'
                    if en else ' 同类负载合并展示；不同算法、输入规模、源码和测量结果分别保留，不合并计算。')

    bench_commit_raw = str(meta.get("bench_commit", "")).strip()
    bench_commit_ok = bool(re.fullmatch(r"[0-9a-f]{7,40}", bench_commit_raw))
    bench_commit_esc = html.escape(bench_commit_raw, quote=True)
    bench_commit_short = html.escape(bench_commit_raw[:10]) if bench_commit_ok else ""
    bench_commit_pill = (
        f'<a class="bench-repo-pill" href="https://github.com/xulang-org/bench/tree/{bench_commit_esc}" target="_blank" rel="noopener noreferrer">'
        f'<i class="xi xi-code"></i> <span>{"Suite Commit" if en else "评测套件提交"} <code>{bench_commit_short}</code></span>'
        f'</a>'
        if bench_commit_ok else ""
    )
    hero_repo_bar_html = f"""    <div class="bench-repo-bar">
      <div class="bench-repo-links">
        <a class="bench-repo-cta" href="https://github.com/xulang-org/bench" target="_blank" rel="noopener noreferrer">
          <i class="xi xi-github"></i>
          <span>{'Benchmark Suite Repository:' if en else '横测开源仓库：'} <strong>github.com/xulang-org/bench</strong></span>
          <i class="xi xi-external-link"></i>
        </a>
        {bench_commit_pill}
        <a class="bench-repo-pill" href="{run_url}" target="_blank" rel="noopener noreferrer">
          <i class="xi xi-server"></i> <span>{'Source CI Run' if en else '来源 CI 运行'}</span>
        </a>
        <a class="bench-repo-pill" href="/benchmarks.json">
          <i class="xi xi-database"></i> <span>{'Raw Dataset: benchmarks.json' if en else '原始数据集: benchmarks.json'}</span>
        </a>
      </div>
      <p class="bench-provenance-note">{banner_text}</p>
    </div>"""

    # 1. 功能大类平铺区块列表 & 领域筛选条
    category_sections = []
    populated_cats = []
    groups = platform_groups(platforms)
    all_pill_label = "All" if en else "全部"
    anchor_buttons = [
        f'<button type="button" class="bench-anchor-pill bench-cat-filter-pill active" data-cat="all" aria-pressed="true" onclick="selectBenchCategory(\'all\', false)">'
        f'<span>{all_pill_label}</span> <span class="badge">{group_count}</span>'
        f'</button>'
    ]

    for cat_cfg in CATEGORIES_CONFIG:
        ck = cat_cfg["key"]
        sec_html = render_category_integrated_section(cat_cfg, platforms, en, fairness_version=fv)
        if sec_html:
            category_sections.append(sec_html)
            populated_cats.append(cat_cfg)
            pill_name = cat_cfg["pill_en"] if en else cat_cfg["pill_zh"]
            count = len([g for g in groups if g['category'] == ck])
            count_tag = f'<span class="badge">{count}</span>' if count else ""
            anchor_buttons.append(
                f'<button type="button" class="bench-anchor-pill bench-cat-filter-pill" data-cat="{ck}" aria-pressed="false" onclick="selectBenchCategory(\'{ck}\', true)">'
                f'<span>{pill_name}</span> {count_tag}'
                f'</button>'
            )

    domain_directory_html = render_category_directory(populated_cats, groups, en, platforms)
    scorecard_html = render_platform_scorecard(platforms, en, fairness_version=fv)
    compile_time_section = render_compile_time_section(platforms, en)
    quick_matrix_html = render_quick_matrix(platforms, groups, en)

    # Summaries report measured coverage and observed ranges only.
    coverage_section = render_coverage_overview_section(platforms, en)
    footprint_section = render_footprint_integrated_section(platforms, en)

    # 阳光公开与严谨复现承诺 (Transparency Charter)
    charter_section = render_transparency_charter_section(meta, en)

    # 评测准则与环境审计公示 (Methodology Audit Box)
    method_audit_section = render_methodology_audit_section(platforms, meta, en)

    search_placeholder = "Search workload or algorithm across all sections..." if en else "全局搜索算法用例或说明 (如 startup, matmul, aes)..."

    sources_json_str = "{}"
    if SOURCES_FILE.is_file():
        sources_json_str = SOURCES_FILE.read_text(encoding="utf-8")
    pending_workloads = render_pending_workloads(json.loads(sources_json_str), platforms, en)

    modal_title = "Source Code" if en else "算法实现源码"
    modal_copy_text = "Copy Code" if en else "复制代码"
    modal_footer_desc = (
        "Workload implementations and available language ports"
        if en
        else "负载实现与可用的语言对照"
    )
    modal_repo_link_text = (
        "View Full Suite on GitHub" if en else "在 GitHub 仓库查看完整工程"
    )

    modal_html = f"""
<!-- 源码查看弹窗模态框 (Source Code Modal) -->
<div id="bench-src-modal" class="bench-modal-backdrop" style="display: none;" onclick="handleBenchBackdropClick(event)">
  <div class="bench-modal-dialog" role="dialog" aria-modal="true" aria-labelledby="bench-modal-title">
    <div class="bench-modal-header">
      <div class="bench-modal-title-group">
        <i class="xi xi-code xi-brand" style="font-size: 16px;"></i>
        <code id="bench-modal-wname" class="bench-workload-code" style="font-size: 14px;">startup</code>
        <span id="bench-modal-title" class="bench-modal-title">{modal_title}</span>
      </div>
      <div class="bench-modal-actions">
        <button type="button" class="bench-modal-btn-copy" id="bench-modal-copy-btn" onclick="copyBenchCode()">
          <i class="xi xi-copy"></i> <span id="bench-modal-copy-text">{modal_copy_text}</span>
        </button>
        <button type="button" class="bench-modal-btn-close" onclick="closeBenchCodeModal()" aria-label="Close">
          <i class="xi xi-close"></i>
        </button>
      </div>
    </div>
    <div class="bench-modal-lang-tabs" id="bench-modal-tabs"></div>
    <div class="bench-modal-body">
      <pre class="bench-modal-code-pre"><code id="bench-modal-code"></code></pre>
    </div>
    <div class="bench-modal-footer">
      <div class="bench-modal-footer-info">
        <i class="xi xi-info"></i>
        <span id="bench-modal-footer-desc">{modal_footer_desc}</span>
      </div>
      <a id="bench-modal-github-link" class="bench-modal-repo-link" href="https://github.com/xulang-org/bench" target="_blank" rel="noopener noreferrer">
        <span>{modal_repo_link_text}</span> <i class="xi xi-external-link"></i>
      </a>
    </div>
  </div>
</div>
"""

    copy_success_text = "✓ Copied" if en else "✓ 已复制"

    bench_script_template = """
<script>
window.BENCH_SOURCES = __SOURCES_JSON__;

var BENCH_MODAL_LANGS = [
  { key: 'xu', name: 'Xu', pathTpl: 'tests/bench/{w}.xu' },
  { key: 'c', name: 'C (-O3)', pathTpl: 'tests/bench/cross/{w}.c' },
  { key: 'cpp', name: 'C++ (-O3)', pathTpl: 'tests/bench/cross/{w}.cpp' },
  { key: 'rust', name: 'Rust (-O3)', pathTpl: 'tests/bench/cross/{w}.rs' },
  { key: 'go', name: 'Go', pathTpl: 'tests/bench/cross/{w}.go' }
];

var currentBenchWorkload = '';
var currentBenchLang = 'xu';

function openBenchCodeModal(wname, desc) {
  var sources = (window.BENCH_SOURCES && window.BENCH_SOURCES[wname]) || {};
  currentBenchWorkload = wname;

  var wnameEl = document.getElementById('bench-modal-wname');
  if (wnameEl) wnameEl.textContent = wname;

  var titleEl = document.getElementById('bench-modal-title');
  if (titleEl) titleEl.textContent = desc || wname;

  var tabsWrap = document.getElementById('bench-modal-tabs');
  if (tabsWrap) {
    tabsWrap.innerHTML = '';
    var firstLang = null;
    BENCH_MODAL_LANGS.forEach(function(lcfg) {
      if (sources[lcfg.key]) {
        if (!firstLang) firstLang = lcfg.key;
        var btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'bench-modal-lang-tab' + (lcfg.key === currentBenchLang ? ' active' : '');
        btn.setAttribute('data-lang', lcfg.key);
        btn.innerHTML = '<span class="bench-lang-dot dot-' + lcfg.key + '" aria-hidden="true"></span><span>' + lcfg.name + '</span>';
        btn.onclick = function() { switchBenchModalLang(lcfg.key); };
        tabsWrap.appendChild(btn);
      }
    });

    if (!sources[currentBenchLang] && firstLang) {
      currentBenchLang = firstLang;
    }
    var activeBtn = tabsWrap.querySelector('[data-lang="' + currentBenchLang + '"]');
    if (activeBtn) activeBtn.classList.add('active');
  }

  updateBenchModalCodeDisplay();

  var modal = document.getElementById('bench-src-modal');
  if (modal) {
    modal.style.display = 'flex';
    document.body.style.overflow = 'hidden';
  }
}

function switchBenchModalLang(langKey) {
  currentBenchLang = langKey;
  document.querySelectorAll('.bench-modal-lang-tab').forEach(function(tab) {
    if (tab.getAttribute('data-lang') === langKey) {
      tab.classList.add('active');
    } else {
      tab.classList.remove('active');
    }
  });
  updateBenchModalCodeDisplay();
}

function updateBenchModalRepoLink() {
  var ghLink = document.getElementById('bench-modal-github-link');
  if (!ghLink) return;
  if (!currentBenchWorkload) {
    ghLink.href = 'https://github.com/xulang-org/bench';
    return;
  }
  var matched = null;
  for (var i = 0; i < BENCH_MODAL_LANGS.length; i++) {
    if (BENCH_MODAL_LANGS[i].key === currentBenchLang) {
      matched = BENCH_MODAL_LANGS[i];
      break;
    }
  }
  var relPath = matched
    ? matched.pathTpl.replace('{w}', currentBenchWorkload)
    : ('tests/bench/' + currentBenchWorkload + '.xu');
  ghLink.href = 'https://github.com/xulang-org/bench/blob/main/' + relPath;
}

function updateBenchModalCodeDisplay() {
  var codeEl = document.getElementById('bench-modal-code');
  if (!codeEl) return;
  var sources = (window.BENCH_SOURCES && window.BENCH_SOURCES[currentBenchWorkload]) || {};
  var code = sources[currentBenchLang] || '// No implementation available for this language.';
  codeEl.textContent = code;
  updateBenchModalRepoLink();
}

function closeBenchCodeModal() {
  var modal = document.getElementById('bench-src-modal');
  if (modal) {
    modal.style.display = 'none';
    document.body.style.overflow = '';
  }
}

function handleBenchBackdropClick(e) {
  if (e.target && e.target.id === 'bench-src-modal') {
    closeBenchCodeModal();
  }
}

document.addEventListener('keydown', function(e) {
  if (e.key === 'Escape' || e.keyCode === 27) {
    closeBenchCodeModal();
  }
});

function copyBenchCode() {
  var codeEl = document.getElementById('bench-modal-code');
  if (!codeEl) return;
  var code = codeEl.textContent || '';
  navigator.clipboard.writeText(code).then(function() {
    var txtEl = document.getElementById('bench-modal-copy-text');
    if (txtEl) {
      var orig = txtEl.textContent;
      txtEl.textContent = '__COPY_SUCCESS__';
      setTimeout(function() { txtEl.textContent = orig; }, 1500);
    }
  });
}

function copyBenchReproCmd(btn, cmd) {
  navigator.clipboard.writeText(cmd).then(function() {
    var orig = btn.innerHTML;
    btn.innerHTML = '<i class="xi xi-check"></i> <span>__COPY_SUCCESS__</span>';
    setTimeout(function() { btn.innerHTML = orig; }, 1500);
  });
}

function switchWorkloadTableMetric(wname, metricKey) {
  var block = document.getElementById('workload-' + wname);
  if (!block) return;
  var disc = block.querySelector('.bench-table-disclosure');
  if (disc) disc.open = true;
  block.querySelectorAll('.bench-table-tab').forEach(function(tab) {
    if (tab.getAttribute('data-metric') === metricKey) {
      tab.classList.add('active');
    } else {
      tab.classList.remove('active');
    }
  });
  block.querySelectorAll('.bench-table-pane').forEach(function(pane) {
    if (pane.getAttribute('data-metric') === metricKey) {
      pane.style.display = 'block';
      pane.classList.add('active');
    } else {
      pane.style.display = 'none';
      pane.classList.remove('active');
    }
  });
}

function selectBenchPlatform(pid) {
  document.querySelectorAll('.bench-platform-pill, .bench-scorecard-card, .bench-scorecard-reset').forEach(function(b) {
    var active = b.getAttribute('data-pid') === pid;
    if (active) {
      b.classList.add('active');
    } else {
      b.classList.remove('active');
    }
    if (b.classList.contains('bench-platform-pill')) {
      b.setAttribute('aria-pressed', active ? 'true' : 'false');
    }
  });
  document.querySelectorAll('.bench-bar-fill').forEach(function(el) {
    var p = el.getAttribute('data-pct-' + pid) || el.getAttribute('data-pct-all');
    if (p !== null) el.style.width = p + '%';
  });
  document.querySelectorAll('.bench-bar-row').forEach(function(row) {
    var fill = row.querySelector('.bench-bar-fill');
    var valWrap = row.querySelector('.bench-bar-val');
    if (fill && valWrap) {
      var t = fill.getAttribute('data-txt-' + pid) || fill.getAttribute('data-txt-all');
      if (t !== null) valWrap.innerHTML = '<span>' + t + '</span>';
    }
  });
  if (typeof refreshBenchMatrixPlatform === 'function') {
    refreshBenchMatrixPlatform(pid);
  }
  if (typeof refreshBenchDomainDirectoryPlatform === 'function') {
    refreshBenchDomainDirectoryPlatform(pid);
  }
}

function jumpToBenchSection(secKey) {
  var catSec = document.querySelector('.bench-sec-' + secKey + '[data-category]');
  if (catSec && typeof selectBenchCategory === 'function') {
    selectBenchCategory(secKey, true);
    return;
  }
  var drawer = document.getElementById('bench-overview-drawer');
  if (drawer && (secKey === 'radar' || secKey === 'footprint')) {
    drawer.open = true;
  }
  var target = document.querySelector('.bench-sec-' + secKey);
  if (target) {
    var offset = typeof benchStickyOffset === 'function' ? benchStickyOffset() : 220;
    var targetTop = target.getBoundingClientRect().top + window.pageYOffset - offset;
    window.scrollTo({ top: Math.max(0, targetTop), behavior: 'smooth' });
  }
}

</script>
<script src="/bench-groups.js" defer></script>
"""
    bench_script = bench_script_template.replace("__SOURCES_JSON__", sources_json_str).replace("__COPY_SUCCESS__", copy_success_text)

    platform_pills = []
    pills_cfg = [
        ("all", "All" if en else "全架构"),
        ("macos-arm64", "macOS ARM64"),
        ("linux-arm64", "Linux ARM64"),
        ("windows-arm64", "Win ARM64"),
        ("macos-x64", "macOS x64"),
        ("linux-x64", "Linux x64"),
        ("windows-x64", "Win x64"),
    ]
    for pid, plabel in pills_cfg:
        active_cls = " active" if pid == "all" else ""
        pressed_val = "true" if pid == "all" else "false"
        platform_pills.append(
            f'<button type="button" class="bench-platform-pill{active_cls}" data-pid="{pid}" aria-pressed="{pressed_val}" onclick="selectBenchPlatform(\'{pid}\')">'
            f'<span>{plabel}</span>'
            f'</button>'
        )

    overview_summary = (
        f"Coverage Matrix & Footprint Analysis · {workload_count} workloads · Binary Size & Peak RSS"
        if en else
        f"全量覆盖范围矩阵、峰值内存与二进制体积分布分析 · {workload_count} 项负载"
    )
    charter_summary = (
        "Methodology Audit, Transparency Charter & Toolchain Versions"
        if en else
        "透明承诺书、测量方法审计与 6 平台工具链完整版本清单"
    )

    return f"""<!--title: {title}-->
<div class="hero bench-hero">
  <div>
    <p class="banner"><i class="xi xi-benchmark xi-brand"></i> {meta_text}</p>
    <h1>{h1_text}</h1>
    <p class="lead">{lead_text}</p>
    <div class="bench-hero-kpis">
      <div class="bench-hero-kpi"><strong>{workload_count}</strong><span>{'Measured Workloads' if en else '实测工作负载'}</span></div>
      <div class="bench-hero-kpi"><strong>{group_count}</strong><span>{'Algorithm Groups' if en else '独立算法分组'}</span></div>
      <div class="bench-hero-kpi"><strong>{len(populated_cats)}</strong><span>{'Engineering Domains' if en else '软件工程领域'}</span></div>
      <div class="bench-hero-kpi"><strong>6</strong><span>{'OS × Arch Targets' if en else '原生双架构平台'}</span></div>
      <div class="bench-hero-kpi bench-kpi-pass"><strong>0</strong><span>{'Xu Failures' if en else 'Xu 失败用例'}</span></div>
    </div>
{hero_repo_bar_html}
    {render_outcome_summary(platforms, en)}
    {render_peer_failures(platforms, en)}
  </div>
</div>

{scorecard_html}

{compile_time_section}

<div class="bench-explorer-header">
  <div class="bench-sticky-title-group">
    <h2 class="bench-dock-heading">{'Benchmark Explorer' if en else '性能评测浏览器'}</h2>
    <span class="meta bench-dock-stats">{f'{len(populated_cats)} Domains · {group_count} Groups · {workload_count} Workloads' if en else f'{len(populated_cats)} 个领域 · {group_count} 组 · {workload_count} 项'}</span>
  </div>
  <div class="bench-explorer-actions">
    <a class="bench-repo-inline-link" href="https://github.com/xulang-org/bench" target="_blank" rel="noopener noreferrer">
      <i class="xi xi-github"></i> <span>github.com/xulang-org/bench</span> <i class="xi xi-external-link"></i>
    </a>
  <button type="button" class="bench-jump-link" onclick="jumpToBenchSection('radar')">
    {SVG_RADAR} <span>{'Coverage & Footprint' if en else '覆盖与内存'}</span>
  </button>
  </div>
</div>

<div class="bench-tabs-wrapper">
  <div class="bench-control-row">
    <div class="bench-platform-pills" role="group" aria-label="{'Target platform' if en else '实测平台'}">
      {''.join(platform_pills)}
    </div>
    <div class="bench-control-right">
      <div class="bench-search-toolbar">
        <label class="bench-search-label" for="bench-search">{SVG_SEARCH}<span class="sr-only">{'Search workloads' if en else '搜索负载'}</span>
          <input id="bench-search" type="search" oninput="searchBenchAll(this.value)" placeholder="{'Filter workloads...' if en else '搜索负载...'}">
        </label>
        <div class="bench-filter-status" id="bench-filter-status" hidden data-tpl-shown="{'Showing {shown} / {total}' if en else '{shown} / {total} 项'}" data-label-reset="{'Reset' if en else '重置'}"></div>
      </div>
      <div class="bench-toolbar-actions">
        <button type="button" class="bench-util-btn" id="bench-matrix-toggle-btn" aria-pressed="false" data-label-cards="{'Cards' if en else '图表'}" data-label-matrix="{'Matrix' if en else '对比表'}" onclick="toggleBenchMatrixView(this)">
          <i class="xi xi-table"></i> <span>{'Matrix' if en else '对比表'}</span>
        </button>
        <button type="button" class="bench-util-btn" id="bench-compact-btn" aria-pressed="false" data-label-full="{'Full' if en else '展开'}" data-label-compact="{'Compact' if en else '精简'}" onclick="toggleBenchCompactMode(this)">
          <span>{'Compact' if en else '精简'}</span>
        </button>
        <button type="button" class="bench-util-btn" id="bench-groups-toggle-btn" data-expanded="false" data-label-expand="{'Expand' if en else '展开组'}" data-label-collapse="{'Collapse' if en else '折叠组'}" onclick="toggleAllBenchGroups(this)">
          <span>{'Expand' if en else '展开组'}</span>
        </button>
      </div>
    </div>
  </div>
  <div class="bench-anchor-bar">
    <div class="bench-anchor-links" role="group" aria-label="{'Filter benchmarks by domain' if en else '按工程领域筛选负载'}">
      {''.join(anchor_buttons)}
    </div>
  </div>
</div>

{domain_directory_html}

{quick_matrix_html}

<!-- 2. 功能大类全平台合一平铺 (每个功能内部均包含 4 维度条形矩阵 + 可折叠 6 平台详细数据表) -->
<div id="bench-workloads-root" class="bench-workloads-root">
  {''.join(category_sections)}
</div>
<div id="bench-empty-state" class="bench-empty-state" hidden>
  <p>{'No workloads match the current domain filter and search query.' if en else '当前领域筛选与搜索关键词下暂无匹配的基准负载。'}</p>
  <button type="button" class="bench-filter-reset-btn" onclick="resetBenchFilters()">{'Show All Workloads' if en else '查看全部负载'}</button>
</div>

<details class="bench-section-drawer" id="bench-overview-drawer">
  <summary><i class="xi xi-chart-bar xi-brand"></i> <span>{overview_summary}</span></summary>
  <div class="bench-section-drawer-body">
    {coverage_section}
    {footprint_section}
  </div>
</details>

{pending_workloads}

<details class="bench-section-drawer" id="bench-audit-drawer">
  <summary><i class="xi xi-shield-check xi-brand"></i> <span>{charter_summary}</span></summary>
  <div class="bench-section-drawer-body">
    {charter_section}
    {render_toolchain_versions(platforms, version, en)}
    {method_audit_section}
  </div>
</details>

<p class="meta">
  <a href="/docs/status">{'View Limitations & Status' if en else '查看语言规范与现状限制'}</a> ·
  <a href="/download">{'Download Compiler' if en else '下载 Xu 编译器'}</a> ·
  <a href="https://github.com/xulang-org/bench" target="_blank" rel="noopener noreferrer">{'Benchmark Suite on GitHub' if en else 'GitHub 基准测试套件源码'}</a>
</p>
{modal_html}
{bench_script}
"""


def main():
    if not DATA_FILE.is_file():
        raise SystemExit(f"Data file missing: {DATA_FILE}")

    data = json.loads(DATA_FILE.read_text(encoding="utf-8"))

    zh_content = render_page(data, "zh")
    en_content = render_page(data, "en")

    zh_out = ROOT / "content/zh/benchmarks.html"
    en_out = ROOT / "content/en/benchmarks.html"

    zh_out.write_text("\n".join(line.rstrip() for line in zh_content.splitlines()) + "\n", encoding="utf-8")
    en_out.write_text("\n".join(line.rstrip() for line in en_content.splitlines()) + "\n", encoding="utf-8")

    print(f"Generated {zh_out}")
    print(f"Generated {en_out}")

    i18n_headers = {
        "de": ("<!--title: Benchmarks — Reale Messwerte über Sprachen und Architekturen-->", "<h1>Sprachübergreifende Multi-Architektur-Benchmarks</h1>"),
        "es": ("<!--title: Pruebas de rendimiento — Mediciones reales entre lenguajes y arquitecturas-->", "<h1>Pruebas de rendimiento multiarquitectura entre lenguajes</h1>"),
        "fr": ("<!--title: Performances — Mesures comparatives multi-langages et multi-architectures-->", "<h1>Tests de performance multi-architectures entre langages</h1>"),
        "ja": ("<!--title: ベンチマーク — クロス言語・クロスアーキテクチャ実測-->", "<h1>マルチアーキテクチャ・クロス言語ベンチマーク</h1>"),
        "ko": ("<!--title: 벤치마크 — 다중 언어 및 아키텍처 실측 데이터-->", "<h1>다중 아키텍처 크로스 언어 벤치마크</h1>"),
        "pt-br": ("<!--title: Benchmarks — Medições reais entre linguagens e arquiteturas-->", "<h1>Benchmarks multiarquitetura entre linguagens</h1>"),
        "ru": ("<!--title: Бенчмарки — Кросс-языковые тесты производительности-->", "<h1>Кросс-языковые тесты производительности на различных архитектурах</h1>"),
    }

    for lang, (title, h1) in i18n_headers.items():
        content = en_content
        content = re.sub(r"<!--title: [^>]+-->", title, content, count=1)
        content = re.sub(r"<h1>[^<]+</h1>", h1, content, count=1)
        out_file = ROOT / f"content/{lang}/benchmarks.html"
        out_file.write_text("\n".join(line.rstrip() for line in content.splitlines()) + "\n", encoding="utf-8")
        print(f"Generated {out_file}")

    tw_out = ROOT / "content/zh-tw/benchmarks.html"
    try:
        import opencc
        cc = opencc.OpenCC("s2twp")
        tw_content = cc.convert(zh_content)
    except Exception:
        tw_content = zh_content

    total_benches = data["metadata"]["total_benches"]
    date_str = data["metadata"]["date"]
    version_str = data["metadata"]["xu_version"]
    tw_title = f"<!--title: 橫向測評 — {total_benches} 項跨語言與雙架構效能實測-->"
    tw_h1 = "<h1>全量跨語言與雙架構效能基準評測</h1>"
    tw_banner = f'    <p class="banner"><i class="xi xi-benchmark xi-brand"></i> Updated: {date_str} · Measured Xu v{version_str} · Dual-Architecture (ARM64 + x86_64)</p>'

    tw_content = re.sub(r"<!--title: [^>]+-->", tw_title, tw_content, count=1)
    tw_content = re.sub(r"<h1>[^<]+</h1>", tw_h1, tw_content, count=1)
    tw_content = re.sub(r'    <p class="banner"><i class="xi xi-benchmark xi-brand"></i> [^<]+</p>', tw_banner, tw_content, count=1)

    tw_out.write_text("\n".join(line.rstrip() for line in tw_content.splitlines()) + "\n", encoding="utf-8")
    print(f"Generated {tw_out}")


if __name__ == "__main__":
    main()
