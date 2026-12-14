/* Browser-local Xu execution. User programs run in a WebAssembly worker. */
(function () {
  var script = document.currentScript;
  var workerUrl = new URL('xu-play-worker.js', script.src);
  var examplesUrl = new URL('xu-play-examples.json', script.src);
  var wasmUrl = new URL('xu-play.wasm', script.src);
  workerUrl.search = examplesUrl.search = wasmUrl.search = new URL(script.src).search;
  var available = script.getAttribute('data-wasm-available') !== 'false';
  var isZh = /^zh\b/i.test((document.documentElement && document.documentElement.lang) || '');
  var en = !isZh;
  function text(zh, english) { return en ? english : zh; }

  var sharedInline = null;
  var compiledModule = null;

  function loadModule() {
    if (!compiledModule) {
      // Start only on a run/warmup request. Async compilation avoids the
      // browser's main-thread synchronous WASM size limit. Instantiation and
      // all Xu execution remain in the worker; Module cloning shares code.
      compiledModule = fetch(wasmUrl).then(function (response) {
        if (!response.ok) throw new Error('Could not load Xu playground (HTTP ' + response.status + ')');
        return response.arrayBuffer();
      }).then(function (bytes) {
        return window.WebAssembly.compile(bytes);
      }).catch(function (error) {
        compiledModule = null;
        throw error;
      });
    }
    return compiledModule;
  }

  function getSharedInline() {
    if (sharedInline) return sharedInline;
    var worker = null;
    var ready = false;
    var starting = false;
    var timer = null;
    var activeRunner = null;
    var readyCallbacks = [];

    function clearWorker() {
      clearTimeout(timer);
      if (worker) {
        worker.terminate();
        worker = null;
      }
      ready = starting = false;
      timer = null;
      // don't null activeRunner on initial start
      readyCallbacks = [];
    }

    function startWorker(onReady, onFailure) {
      if (ready && worker) {
        if (onReady) onReady();
        return;
      }
      if (starting && worker) {
        if (onReady) readyCallbacks.push(onReady);
        return;
      }

      clearWorker();
      if (onReady) readyCallbacks.push(onReady);
      starting = true;
      var current;
      try {
        current = new Worker(workerUrl, {type: 'module'});
      } catch (error) {
        clearWorker();
        var msg = text('在线运行器启动失败：', 'Could not start the playground: ') + error.message;
        if (onFailure) onFailure(msg);
        return;
      }
      worker = current;
      timer = setTimeout(function () {
        var msg = text('在线运行器加载超时，请重试。', 'The playground took too long to load. Please retry.');
        clearWorker();
        if (onFailure) onFailure(msg);
      }, 30000);

      current.onmessage = function (event) {
        if (worker !== current) return;
        var result = event.data;
        if (result.type === 'ready') {
          clearTimeout(timer);
          ready = true;
          starting = false;
          var cbs = readyCallbacks.slice();
          readyCallbacks = [];
          cbs.forEach(function (cb) { cb(); });
        } else if (result.type === 'result') {
          clearTimeout(timer);
          var runner = activeRunner;
          activeRunner = null;
          if (runner) runner.onResult(result);
        } else if (result.type === 'error') {
          var runner = activeRunner;
          clearWorker();
          if (runner) runner.onFailure(result.message);
          else if (onFailure) onFailure(result.message);
        }
      };

      current.onerror = function () {
        if (worker !== current) return;
        var msg = text('在线运行器发生错误，请重试。', 'The playground encountered an error. Please retry.');
        var runner = activeRunner;
        clearWorker();
        if (runner) runner.onFailure(msg);
        else if (onFailure) onFailure(msg);
      };

      loadModule().then(function (module) {
        if (worker === current) current.postMessage({type: 'init', module: module});
      }).catch(function (error) {
        if (worker !== current) return;
        var runner = activeRunner;
        clearWorker();
        if (onFailure) onFailure(error.message);
        else if (runner) runner.onFailure(error.message);
      });
    }

    sharedInline = {
      isReady: function () { return ready && !!worker; },
      warmup: function () {
        if (!ready && !starting) startWorker();
      },
      run: function (runner, program, seconds) {
        if (activeRunner && activeRunner !== runner) {
          var prev = activeRunner;
          activeRunner = runner;
          clearWorker();
          prev.onStopped();
          startWorker(function () {
            sharedInline.run(runner, program, seconds);
          });
          return;
        }
        activeRunner = runner;
        clearTimeout(timer);
        timer = setTimeout(function () {
          var msg = text('运行超过 ' + seconds + ' 秒，已停止。请检查循环或缩小输入。',
            'Execution stopped after ' + seconds + ' seconds. Check loops or reduce the input.');
          clearWorker();
          activeRunner = null;
          runner.onTimeout(msg);
        }, seconds * 1000);
        worker.postMessage({type: 'run', source: program, events: []});
      },
      stop: function (runner) {
        var r = runner || activeRunner;
        if (activeRunner === runner || starting) {
          clearWorker();
          activeRunner = null;
          if (r && r.onStopped) r.onStopped();
        }
      },
      startAndRun: function (runner, program, seconds, onRunning) {
        if (activeRunner && activeRunner !== runner) {
          var previous = activeRunner;
          clearWorker();
          previous.onStopped();
        }
        activeRunner = runner;
        if (ready && worker) {
          if (onRunning) onRunning();
          sharedInline.run(runner, program, seconds);
          return;
        }
        startWorker(function () {
          if (onRunning) onRunning();
          sharedInline.run(runner, program, seconds);
        }, function (msg) {
          activeRunner = null;
          runner.onFailure(msg);
        });
      },
      terminate: clearWorker
    };
    return sharedInline;
  }

  function bind(options) {
    var inline = !!options;
    var source = inline ? options.source : document.getElementById('xu-play-src');
    var select = inline ? null : document.getElementById('xu-play-ex');
    var button = inline ? options.button : document.getElementById('xu-play-run');
    var output = inline ? options.output : document.getElementById('xu-play-out');
    var meta = inline ? options.meta : document.getElementById('xu-play-meta');
    var help = inline ? null : document.getElementById('xu-play-help');
    var workspace = inline ? null : window.XuPlayWorkspace;
    var library = inline ? null : window.XuPlayLibrary;
    var panel = inline ? null : document.getElementById('xu-play-ui');
    var canvas = inline ? null : document.getElementById('xu-play-canvas');
    var uiStatus = inline ? null : document.getElementById('xu-play-ui-status');
    if (!source || !button || !output) return;
    if (typeof source.setAttribute === 'function') {
      source.setAttribute('autocorrect', 'off');
      source.setAttribute('autocapitalize', 'off');
      source.setAttribute('autocomplete', 'off');
    }

    if (inline) {
      var running = false;
      var inlineManager = getSharedInline();

      function label(stopping) {
        button.innerHTML = stopping
          ? '<i class="xi xi-stop"></i> <span>' + text('停止运行', 'Stop') + '</span>'
          : '<i class="xi xi-play"></i> <span>' + text('运行', 'Run') + '</span>';
      }
      function status(val) { if (meta) meta.textContent = val; }
      function show(val, err) {
        output.textContent = val;
        output.className = 'xu-play-out' + (err ? ' is-err' : '');
      }

      var runner = {
        onResult: function (result) {
          running = false;
          label(false);
          var value = result.stderr + result.stdout;
          if (result.truncated) value += text('\n…输出过长，已截断。', '\n…Output truncated.');
          show(value || text('（无输出）', '(no output)'), result.exit !== 0);
          status('exit ' + result.exit);
        },
        onFailure: function (message) {
          running = false;
          label(false);
          button.disabled = false;
          button.textContent = text('重试', 'Retry');
          status(text('加载失败', 'Load failed'));
          show(message, true);
        },
        onTimeout: function (message) {
          running = false;
          label(false);
          status(text('已超时', 'Timed out'));
          show(message, true);
        },
        onStopped: function () {
          running = false;
          label(false);
          status(text('已停止', 'Stopped'));
          show(text('运行已停止。', 'Execution stopped.'), false);
        }
      };

      function run() {
        if (!available) {
          status(text('暂不可用', 'Unavailable'));
          show(text('此版本暂未启用在线运行。可下载 Xu，在本机运行这些示例。',
            'Online execution is not enabled for this deployment. Download Xu to run these examples locally.'), false);
          return;
        }
        if (!window.Worker || !window.WebAssembly) {
          status(text('浏览器不支持', 'Unsupported browser'));
          show(text('此浏览器不支持在线运行，请使用支持 WebAssembly 的现代浏览器。',
            'Use a modern browser with WebAssembly support to run these examples.'), true);
          return;
        }
        if (running) {
          inlineManager.stop(runner);
          return;
        }
        var program = source.value;
        var seconds = /(?:^|\n)\s*#ui\/widgets\b/.test(program) ? 30 : 10;
        running = true;
        label(true);
        if (inlineManager.isReady()) {
          show(text('正在运行…', 'Running…'), false);
          status(text('运行中', 'Running'));
          inlineManager.run(runner, program, seconds);
        } else {
          show(options.loadingMessage || text('正在初始化 WebAssembly 运行时与预热…', 'Initializing WebAssembly runtime & warming up…'), false);
          status(options.loadingStatus || text('正在初始化…', 'Initializing…'));
          inlineManager.startAndRun(runner, program, seconds, function () {
            show(text('正在运行…', 'Running…'), false);
            status(text('运行中', 'Running'));
          });
        }
      }

      button.disabled = false;
      return run;
    }

    var examples = {};
    var worker = null;
    var ready = false;
    var running = false;
    var timer = null;
    var pendingRun = false;
    var examplesLoading = false;
    var clicks = [];
    var activeSource = null;
    var interactive = false;
    var inputMode = false;
    var queuedInputs = [];
    var pointerActive = false;
    var activePointerId = null;
    var dragCursor = '';
    var lastPointerPos = null;
    var lastClipboardSeq = 0;
    var clickStreak = 0;
    var lastDownAt = 0;
    var lastDownX = -999;
    var lastDownY = -999;
    var interactionRunning = false;
    var hoverTimer = null;
    var leaveTimer = null;
    var hasPointerHover = false;
    var lastHoverPos = null;
    var pendingHover = null;
    var escapeStreak = 0;
    var suppressBlurCancel = false;
    var lastPasteAt = 0;
    var pendingClipboardRead = null;
    var imeProxy = null;
    var imePreview = null;
    var imeComposing = false;
    var imeTextActive = false;
    var imeTouchTap = false;
    var imeTouchStartPos = null;
    var pointerBlurGuard = false;
    var pointerBlurGuardTimer = null;
    var imeResetTimer = null;
    var imeLastCommitted = null;
    var imeKeyDownHandled = null;
    var imeBeforeInputHandled = null;
    button.disabled = true;

    function label(stopping) {
      button.innerHTML = stopping
        ? '<i class="xi xi-stop"></i> ' + text('停止运行', 'Stop')
        : '<i class="xi xi-play"></i> ' + text('运行代码', 'Run Code');
    }
    function mainSource(example) {
      return example.files ? example.files[example.entry || 'main.xu'] : example.source;
    }
    function currentSource() {
      try { return workspace ? workspace.getSource() : source.value; }
      catch (_) { return null; }
    }
    function readyStatus() {
      var isMobile = typeof window !== 'undefined' && typeof window.innerWidth === 'number' && (window.innerWidth <= 640 || /Android|iPhone|iPad|iPod|Mobile/i.test(navigator.userAgent || ''));
      return isMobile
        ? text('就绪 · 点击「运行代码」', 'Ready · Tap Run Code')
        : text('就绪', 'Ready');
    }
    function status(value) { if (meta && meta.textContent !== value) meta.textContent = value; }
    function show(value, error) {
      var nextClass = 'xu-play-out' + (error ? ' is-err' : '');
      if (output.textContent !== value) output.textContent = value;
      if (output.className !== nextClass) output.className = nextClass;
    }
    function clearUI() {
      if (window.XuPlayMobile) window.XuPlayMobile.cancelRun();
      if (window.XuPlayCanvas && typeof window.XuPlayCanvas.stop === 'function') window.XuPlayCanvas.stop(canvas);
      clearTimeout(hoverTimer);
      hoverTimer = null;
      clearTimeout(leaveTimer);
      leaveTimer = null;
      clearTimeout(pendingClipboardRead);
      pendingClipboardRead = null;
      clearTimeout(pointerBlurGuardTimer);
      pointerBlurGuardTimer = null;
      clearTimeout(imeResetTimer);
      imeResetTimer = null;
      interactive = false;
      interactionRunning = false;
      clicks = [];
      queuedInputs = [];
      inputMode = pointerActive = false;
      activePointerId = null;
      hasPointerHover = false;
      lastHoverPos = null;
      pendingHover = null;
      escapeStreak = 0;
      imeComposing = false;
      imeTextActive = false;
      imeTouchTap = false;
      imeTouchStartPos = null;
      pointerBlurGuard = false;
      imeLastCommitted = null;
      imeKeyDownHandled = null;
      imeBeforeInputHandled = null;
      hideImePreview();
      if (imeProxy) {
        if (typeof document !== 'undefined' && document.activeElement === imeProxy && typeof imeProxy.blur === 'function') {
          suppressBlurCancel = true;
          try { imeProxy.blur(); } finally { suppressBlurCancel = false; }
        }
        imeProxy.value = '';
      }
      dragCursor = '';
      lastPointerPos = null;
      lastClipboardSeq = 0;
      clickStreak = 0;
      lastDownAt = 0;
      lastDownX = -999;
      lastDownY = -999;
      activeSource = null;
      if (panel) panel.hidden = true;
      if (canvas) canvas.setAttribute('aria-disabled', 'true');
      if (canvas) canvas.removeAttribute('data-widget-input');
      if (canvas && canvas.style) canvas.style.cursor = '';
    }
    function hideImePreview() {
      if (!imePreview) return;
      imePreview.textContent = '';
      imePreview.hidden = true;
    }
    function isInternalFocusTarget(target) {
      return target === button || target === canvas || target === imeProxy ||
        (!!target && typeof target.closest === 'function' && !!target.closest('.play-preview-actions'));
    }
    function fallbackCopyText(value) {
      if (typeof document === 'undefined' || !document.createElement || !document.body || typeof document.execCommand !== 'function') return;
      var prev = document.activeElement;
      var area = document.createElement('textarea');
      area.value = value;
      area.setAttribute('readonly', '');
      if (area.style) {
        area.style.position = 'fixed';
        area.style.opacity = '0';
        area.style.pointerEvents = 'none';
      }
      suppressBlurCancel = true;
      try {
        document.body.appendChild(area);
        if (area.select) area.select();
        try { document.execCommand('copy'); } catch (_) {}
        if (area.parentNode) area.parentNode.removeChild(area);
        if (prev && typeof prev.focus === 'function') prev.focus({preventScroll: true});
      } finally {
        suppressBlurCancel = false;
      }
    }
    function writeBrowserClipboard(value) {
      if (typeof navigator !== 'undefined' && navigator.clipboard && typeof navigator.clipboard.writeText === 'function') {
        Promise.resolve(navigator.clipboard.writeText(value)).catch(function () { fallbackCopyText(value); });
        return;
      }
      fallbackCopyText(value);
    }
    function syncClipboard() {
      var clip = window.XuPlayCanvas && window.XuPlayCanvas.clipboardOf ? window.XuPlayCanvas.clipboardOf(canvas) : null;
      if (clip && clip.seq > 0 && clip.seq !== lastClipboardSeq) {
        lastClipboardSeq = clip.seq;
        writeBrowserClipboard(clip.text);
      }
    }
    function showUI(result) {
      interactive = false;
      if (!panel || !canvas || !result.ui || result.exit !== 0 || activeSource !== currentSource()) {
        if (panel) panel.hidden = true;
        return false;
      }
      if (!window.XuPlayCanvas) throw new Error('Canvas host is unavailable');
      inputMode = !!result.ui.input;
      var committed = window.XuPlayCanvas.render(canvas, result.ui.commands);
      panel.hidden = !committed;
      if (committed) syncClipboard();
      if (committed && workspace) {
        var previewTab = document.getElementById('xu-play-preview-tab');
        if (previewTab && (!previewTab.getAttribute || previewTab.getAttribute('aria-selected') !== 'true')) previewTab.click();
      }
      interactive = committed && result.ui.interactive && activeSource === currentSource();
      canvas.setAttribute('aria-disabled', String(!interactive));
      canvas.dataset.widgetInput = String(inputMode && interactive);
      if (workspace && typeof workspace.getCurrentKey === 'function') canvas.dataset.example = workspace.getCurrentKey();
      else if (workspace && workspace.currentExample) canvas.dataset.example = workspace.currentExample;
      else if (select) canvas.dataset.example = select.value;
      if (canvas.style) {
        if (!interactive) canvas.style.cursor = '';
        else if (!inputMode) canvas.style.cursor = 'pointer';
        else updateCanvasCursor(lastPointerPos);
      }
      if (uiStatus) {
        var nextStatus = result.ui.interactive
          ? (inputMode
              ? text('真实控件 · 悬停/点击/滚轮交互 · Tab 切换 · Enter/空格激活 · 双击 Esc 或 Shift+Esc 离开画布。', 'Real widgets · Hover/click/wheel · Tab to focus · Enter/Space to activate · Double-Esc or Shift+Esc to leave.')
              : text('点击画布，或聚焦画布后按 Enter 点击中心。', 'Click the canvas, or focus it and press Enter to click its center.'))
          : text('静态画面 · 修改代码后重新运行。', 'Static drawing · Edit the source and run again.');
        if (uiStatus.textContent !== nextStatus) uiStatus.textContent = nextStatus;
      }
      return committed;
    }
    function clearWorker() {
      clearTimeout(timer);
      if (worker) worker.terminate();
      worker = null;
      ready = running = false;
      interactionRunning = false;
      interactive = false;
      label(false);
    }
    function failure(message) {
      pendingRun = false;
      clearWorker();
      clearUI();
      button.disabled = false;
      button.textContent = text('重试', 'Retry');
      status(text('加载失败', 'Load failed'));
      show(message, true);
    }
    function startWorker() {
      clearWorker();
      button.disabled = true;
      status(text('正在加载…', 'Loading…'));
      var current;
      try {
        current = new Worker(workerUrl, {type: 'module'});
      } catch (error) {
        failure(text('在线运行器启动失败：', 'Could not start the playground: ') + error.message);
        return;
      }
      worker = current;
      timer = setTimeout(function () {
        failure(text('在线运行器加载超时，请重试。', 'The playground took too long to load. Please retry.'));
      }, 30000);
      current.onmessage = function (event) {
        if (worker !== current) return;
        var result = event.data;
        clearTimeout(timer);
        if (result.type === 'ready') {
          ready = true;
          button.disabled = false;
          label(false);
          status(readyStatus());
          if (pendingRun) {
            pendingRun = false;
            run();
          } else maybeAutoRun();
        } else if (result.type === 'result') {
          running = false;
          interactionRunning = false;
          if (!pointerActive && !queuedInputs.length) label(false);
          var value = result.stderr + result.stdout;
          if (result.truncated) value += text('\n…输出过长，已截断。', '\n…Output truncated.');
          show(value || text('（无输出）', '(no output)'), result.exit !== 0);
          status('exit ' + result.exit);
          try {
            var hasUI = showUI(result);
            if (window.XuPlayMobile) window.XuPlayMobile.completeRun(!!hasUI);
            if (inputMode && queuedInputs.length && activeSource === currentSource()) {
              var maxEv = (window.XuPlayCanvas && window.XuPlayCanvas.maxEvents) || 100000;
              clicks = clicks.concat(queuedInputs.splice(0, Math.max(0, maxEv - clicks.length)));
              if (interactive) execute(true);
              else queuedInputs = [];
            }
          }
          catch (error) {
            clearUI();
            status(text('UI 渲染失败', 'UI rendering failed'));
            show(text('UI 渲染失败：', 'UI rendering failed: ') + error.message, true);
          }
        } else if (result.type === 'error') {
          failure(result.message);
        }
      };
      current.onerror = function () {
        if (worker === current) failure(text('在线运行器发生错误，请重试。', 'The playground encountered an error. Please retry.'));
      };
      loadModule().then(function (module) {
        if (worker === current) current.postMessage({type: 'init', module: module});
      }).catch(function (error) {
        if (worker === current) failure(error.message);
      });
    }

    if (select) {
      select.disabled = true;
      select.addEventListener('change', function () {
        var example = examples[select.value];
        clearUI();
        if (!example && !(workspace && select.value === 'custom')) return;
        if (running) {
          clearWorker();
          startWorker();
        }
        if (workspace) workspace.setExample(select.value, example || source.value);
        else source.value = mainSource(example);
        if (library) library.setActive(select.value);
        if (help) help.textContent = example ? (example.description ? (example.description[en ? 'en' : 'zh'] || example.description.en || example.description.zh || '') : '') : text('自定义项目', 'Custom project');
        show(text('点击「运行代码」查看结果。', 'Click Run Code to see the result.'), false);
        if (ready && !running) status(readyStatus());
      });
    }
    var autoRunCode = null;
    var hasAutoRun = false;
    var pendingQuickExample = null;
    function maybeAutoRun() {
      if (!autoRunCode || hasAutoRun || !ready) return;
      hasAutoRun = true;
      setTimeout(function () {
        if (!button.disabled && !running) button.click();
      }, 60);
    }
    function selectExampleKey(key) {
      if (select) {
        select.value = key;
        if (typeof Event === 'function' && typeof select.dispatchEvent === 'function') {
          select.dispatchEvent(new Event('change'));
        } else if (select.listeners && typeof select.listeners.change === 'function') {
          select.listeners.change();
        } else if (workspace && typeof workspace.setExample === 'function') {
          workspace.setExample(key, examples[key]);
        }
      } else if (workspace && typeof workspace.setExample === 'function') {
        workspace.setExample(key, examples[key]);
      } else {
        source.value = mainSource(examples[key]);
      }
    }
    function launchQuickExample(key) {
      if (!key) return;
      if (examples[key]) {
        pendingQuickExample = null;
        selectExampleKey(key);
        if (running) {
          clearUI();
          pendingRun = true;
          startWorker();
        } else if (ready) {
          if (!button.disabled) run();
        } else {
          pendingRun = true;
          if (!worker) load();
        }
      } else {
        pendingQuickExample = key;
        if (!ready && !worker) {
          pendingRun = true;
          load();
        }
      }
    }

    function load() {
      loadExamples();
      if (!available) {
        button.disabled = true;
        status(text('暂不可用', 'Unavailable'));
        show(text('此版本暂未启用在线运行。可下载 Xu，在本机运行这些示例。',
          'Online execution is not enabled for this deployment. Download Xu to run these examples locally.'), false);
        return;
      }
      if (!window.Worker || !window.WebAssembly) {
        button.disabled = true;
        status(text('浏览器不支持', 'Unsupported browser'));
        show(text('此浏览器不支持在线运行，请使用支持 WebAssembly 的现代浏览器。',
          'Use a modern browser with WebAssembly support to run these examples.'), true);
        return;
      }
      button.disabled = true;
      status(text('正在加载…', 'Loading…'));
      startWorker();
    }
    function loadExamples() {
      if (examplesLoading) return;
      examplesLoading = true;
      fetch(examplesUrl)
        .then(function (response) {
          if (!response.ok) throw new Error('HTTP ' + response.status);
          return response.json();
        })
        .then(function (loaded) {
          var catalog = loaded.projects ? loaded : {projects: loaded, groups: []};
          examples = catalog.projects;
          if (library) library.load(catalog, workspace && workspace.getSavedProjects);
          if (select) select.disabled = false;
          var customCode = null;
          try {
            if (typeof sessionStorage !== 'undefined' && sessionStorage && sessionStorage.getItem) {
              customCode = sessionStorage.getItem('xu-playground-code');
              if (customCode) sessionStorage.removeItem('xu-playground-code');
            }
            if (!customCode && typeof window !== 'undefined' && window.location && window.location.search) {
              var urlParams = new URLSearchParams(window.location.search);
              customCode = urlParams.get('code');
            }
          } catch (e) {}
          if (customCode) {
            autoRunCode = customCode;
            if (workspace) workspace.setSource(customCode);
            else source.value = customCode;
            if (library) library.setActive('custom');
            if (help) help.textContent = text('来自文档与 API 的示例代码', 'Example code from documentation');
            maybeAutoRun();
          } else if (pendingQuickExample && examples[pendingQuickExample]) {
            var quickKey = pendingQuickExample;
            pendingQuickExample = null;
            if (select) select.value = quickKey;
            if (workspace && typeof workspace.setExample === 'function') workspace.setExample(quickKey, examples[quickKey]);
            else source.value = mainSource(examples[quickKey]);
            if (library) library.setActive(quickKey);
            if (help) help.textContent = examples[quickKey].description ? (examples[quickKey].description[en ? 'en' : 'zh'] || examples[quickKey].description.en || examples[quickKey].description.zh || '') : '';
            autoRunCode = currentSource() || source.value;
            hasAutoRun = true;
            if (running) {
              clearUI();
              pendingRun = true;
              startWorker();
            } else if (ready) {
              if (!button.disabled) run();
            } else {
              pendingRun = true;
            }
          } else {
            var hasExplicitSelection = false;
            try {
              var params = new URL(window.location.href).searchParams;
              var selected = params.get('example');
              if (!selected && params.get('widget')) {
                var widgetSlug = params.get('widget');
                if (examples['widget-' + widgetSlug]) selected = 'widget-' + widgetSlug;
                else if (examples['ui-' + widgetSlug]) selected = 'ui-' + widgetSlug;
              }
              if (select && examples[selected]) {
                select.value = selected;
                hasExplicitSelection = true;
                if (workspace) workspace.setExample(selected, examples[selected]);
                else source.value = mainSource(examples[selected]);
                autoRunCode = source.value;
              }
            } catch (_) {}
            if (!hasExplicitSelection && select && library && typeof library.getLastKey === 'function') {
              var hasSessionProject = workspace && typeof workspace.hasRestoredSession === 'function' && workspace.hasRestoredSession();
              if (!hasSessionProject) {
                var lastKey = library.getLastKey();
                if (lastKey && examples[lastKey]) select.value = lastKey;
              }
            }
            var current = examples[select && select.value] || (select && select.value === 'custom' ? null : examples.hello);
            if (workspace && current) workspace.setExample(select.value || 'hello', current);
            if (library) library.setActive(select.value || 'hello');
            if (help) help.textContent = current ? (current.description ? (current.description[en ? 'en' : 'zh'] || current.description.en || current.description.zh || '') : '') : text('自定义项目', 'Custom project');
          }
          if (autoRunCode && ready && !running && !hasAutoRun) { hasAutoRun = true; run(); }
        })
        .catch(function () {
          examplesLoading = false;
          failure(text('示例加载失败，请重试。', 'Could not load examples. Please retry.'));
        });
    }
    function run() {
      if (running) {
        if (interactionRunning) {
          clearUI();
          pendingRun = true;
          startWorker();
        } else {
          show(text('运行已停止。', 'Execution stopped.'), false);
          startWorker();
        }
        return;
      }
      if (!ready) { load(); return; }
      var program;
      try {
        if (workspace) workspace.showConsole();
        program = workspace ? workspace.getSource() : source.value;
      } catch (error) {
        show(error.message, true);
        status(text('项目暂不支持运行', 'Project cannot run yet'));
        return;
      }
      clearUI();
      activeSource = program;
      if (window.XuPlayMobile) window.XuPlayMobile.beginRun();
      execute();
    }
    function execute(interaction) {
      running = true;
      interactionRunning = !!interaction;
      if (canvas && !interaction) canvas.setAttribute('aria-disabled', 'true');
      if (!interaction) label(true);
      if (!interaction) {
        show(text('正在运行…', 'Running…'), false);
        status(text('运行中', 'Running'));
      }
      var program = activeSource || source.value;
      var seconds = /(?:^|\n)\s*#ui\/widgets\b/.test(program) ? 30 : 10;
      timer = setTimeout(function () {
        show(text('运行超过 ' + seconds + ' 秒，已停止。请检查循环或缩小输入。',
          'Execution stopped after ' + seconds + ' seconds. Check loops or reduce the input.'), true);
        startWorker();
      }, seconds * 1000);
      worker.postMessage({type: 'run', source: program, events: clicks.slice()});
    }
    button.addEventListener('click', run);
    source.addEventListener('input', clearUI);
    var resetBtn = typeof document.getElementById === 'function' ? document.getElementById('xu-play-reset') : null;
    if (resetBtn && typeof resetBtn.addEventListener === 'function') {
      resetBtn.addEventListener('click', clearUI);
    }
    var quickButtons = typeof document.querySelectorAll === 'function' ? document.querySelectorAll('[data-quick-example]') : null;
    if (quickButtons && typeof quickButtons.length === 'number') {
      for (var qi = 0; qi < quickButtons.length; qi++) {
        (function (btn) {
          if (btn && typeof btn.addEventListener === 'function' && typeof btn.getAttribute === 'function' && btn.getAttribute('data-quick-example')) {
            btn.addEventListener('click', function () {
              launchQuickExample(btn.getAttribute('data-quick-example'));
            });
          }
        })(quickButtons[qi]);
      }
    }
    if (canvas) {
      var SHORTCUT_EDIT_KEYS = new Set([
        'a', 'A', 'c', 'C', 'v', 'V', 'x', 'X', 'z', 'Z',
        'ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown',
        'Backspace', 'Delete', 'Home', 'End'
      ]);
      var RELEASE_KEYS = new Set([
        ' ', 'Enter', 'Tab', 'Escape',
        'ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown',
        'Home', 'End', 'PageUp', 'PageDown'
      ]);
      var CONTROL_KEYS = new Set([
        'Escape', 'Tab', 'Enter', 'Backspace', 'Delete',
        'ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown',
        'Home', 'End', 'PageUp', 'PageDown', 'Insert',
        'F1', 'F2', 'F3', 'F4', 'F5', 'F6', 'F7', 'F8', 'F9', 'F10', 'F11', 'F12'
      ]);
      var IME_SENTINEL = '\u200B';
      function stripImeSentinel(str) {
        return String(str || '').replace(/\u200B/g, '');
      }
      function resetImeProxy(proxy) {
        if (!proxy || imeComposing) return;
        proxy.value = IME_SENTINEL;
        if (typeof proxy.setSelectionRange === 'function') {
          try { proxy.setSelectionRange(1, 1); } catch (_) {}
        }
      }
      function scheduleImeReset(proxy) {
        clearTimeout(imeResetTimer);
        imeResetTimer = setTimeout(function () {
          imeResetTimer = null;
          if (proxy && !imeComposing && inputMode) resetImeProxy(proxy);
        }, 0);
      }
      function armPointerBlurGuard() {
        pointerBlurGuard = true;
        clearTimeout(pointerBlurGuardTimer);
        pointerBlurGuardTimer = setTimeout(function () {
          pointerBlurGuardTimer = null;
          pointerBlurGuard = false;
        }, 160);
      }
      function clearPointerBlurGuard() {
        clearTimeout(pointerBlurGuardTimer);
        pointerBlurGuardTimer = null;
        pointerBlurGuard = false;
      }
      function syncImePreviewPosition() {
        if (!imePreview || !imePreview.style || !imeProxy || !imeProxy.style) return;
        var baseLeft = parseFloat(imeProxy.style.left) || (typeof canvas.offsetLeft === 'number' ? canvas.offsetLeft : 0);
        var baseTop = parseFloat(imeProxy.style.top) || (typeof canvas.offsetTop === 'number' ? canvas.offsetTop : 0);
        var offLeft = typeof canvas.offsetLeft === 'number' ? canvas.offsetLeft : 0;
        var offTop = typeof canvas.offsetTop === 'number' ? canvas.offsetTop : 0;
        var cw = typeof canvas.clientWidth === 'number' && canvas.clientWidth > 0 ? canvas.clientWidth : 640;
        var maxLeft = offLeft + Math.max(0, cw - 120);
        imePreview.style.left = Math.max(offLeft, Math.min(maxLeft, Math.round(baseLeft))) + 'px';
        imePreview.style.top = Math.max(offTop, Math.round(baseTop - 28)) + 'px';
      }
      function positionImeProxy(proxy, pt) {
        if (proxy && proxy.style && pt &&
            typeof canvas.clientWidth === 'number' && canvas.clientWidth > 0 &&
            typeof canvas.clientHeight === 'number' && canvas.clientHeight > 0 &&
            typeof canvas.offsetLeft === 'number' && typeof canvas.offsetTop === 'number') {
          var pxLeft = Math.max(canvas.offsetLeft, Math.min(canvas.offsetLeft + Math.max(0, canvas.clientWidth - 2), Math.round(canvas.offsetLeft + (pt.x / 640) * canvas.clientWidth)));
          var pxTop = Math.max(canvas.offsetTop, Math.min(canvas.offsetTop + Math.max(0, canvas.clientHeight - 2), Math.round(canvas.offsetTop + (pt.y / 360) * canvas.clientHeight)));
          proxy.style.left = pxLeft + 'px';
          proxy.style.top = pxTop + 'px';
          syncImePreviewPosition();
        }
      }
      function updateImePreview(raw) {
        var display = stripImeSentinel(raw);
        if (!imeComposing || !display) {
          hideImePreview();
          return;
        }
        if (!imePreview && canvas.parentNode && typeof document.createElement === 'function') {
          var el = document.createElement('div');
          el.className = 'xu-play-ime-preview';
          el.setAttribute('aria-hidden', 'true');
          el.hidden = true;
          canvas.parentNode.appendChild(el);
          imePreview = el;
        }
        if (!imePreview) return;
        imePreview.textContent = display;
        imePreview.hidden = false;
        syncImePreviewPosition();
      }
      function focusImeProxy(pt) {
        var proxy = ensureImeProxy();
        if (!proxy) return null;
        if (pt) positionImeProxy(proxy, pt);
        if (!imeComposing && String(proxy.value || '') !== IME_SENTINEL) {
          resetImeProxy(proxy);
        }
        if (typeof proxy.focus === 'function') {
          suppressBlurCancel = true;
          try {
            try { proxy.focus({preventScroll: true}); }
            catch (_) { proxy.focus(); }
          } finally {
            suppressBlurCancel = false;
          }
        }
        return proxy;
      }
      function isRecentHandled(slot, kind) {
        return !!(slot && slot.kind === kind && Date.now() - slot.at < 40);
      }
      function emitImeDelete(inputType) {
        if (!inputMode) return;
        if (inputType === 'deleteContentForward') {
          if (isRecentHandled(imeKeyDownHandled, 'delete')) return;
          appendInput({kind: 78, key: 260, modifiers: 0, repeat: 0});
          return;
        }
        if (isRecentHandled(imeKeyDownHandled, 'backspace')) return;
        var mods = inputType === 'deleteWordBackward' ? 2 : 0;
        appendInput({kind: 78, key: 259, modifiers: mods, repeat: 0});
      }
      function clickAt(x, y) {
        if (!interactive || running || !ready || activeSource !== currentSource()) return;
        interactive = false;
        clicks.push({x: x, y: y});
        if (canvas) canvas.setAttribute('aria-disabled', 'true');
        execute(true);
      }
      function handleKeyDown(event, targetEl) {
        if (event.key !== 'Escape') escapeStreak = 0;
        if (inputMode) {
          if (event.isComposing || imeComposing || event.key === 'Process' || event.keyCode === 229 || event.key === 'Unidentified') return;
          if ((event.ctrlKey || event.metaKey) && !SHORTCUT_EDIT_KEYS.has(event.key)) return;
          if (event.key === 'Escape') {
            if (event.shiftKey || escapeStreak >= 1) {
              escapeStreak = 0;
              imeTextActive = false;
              imeTouchTap = false;
              hideImePreview();
              if (event.preventDefault) event.preventDefault();
              if (typeof canvas.blur === 'function') canvas.blur();
              if (imeProxy && typeof imeProxy.blur === 'function') imeProxy.blur();
              return;
            }
            escapeStreak = 1;
          }
          if ((event.ctrlKey || event.metaKey) && !event.altKey && (event.key === 'v' || event.key === 'V')) {
            if (typeof navigator !== 'undefined' && navigator.clipboard && typeof navigator.clipboard.readText === 'function') {
              clearTimeout(pendingClipboardRead);
              pendingClipboardRead = setTimeout(function () {
                pendingClipboardRead = null;
                if (Date.now() - lastPasteAt > 50) {
                  Promise.resolve(navigator.clipboard.readText()).then(function (clipText) {
                    if (clipText && Date.now() - lastPasteAt > 50) pasteTextIntoCanvas(clipText);
                  }).catch(function () {});
                }
              }, 20);
              return;
            }
            if (targetEl === imeProxy) return;
          }
          if (targetEl === imeProxy && !(event.ctrlKey || event.metaKey) && !CONTROL_KEYS.has(event.key)) {
            return;
          }
          var mapped = inputEventKey(event);
          if (mapped) {
            if (targetEl === imeProxy) {
              if (event.key === 'Backspace') imeKeyDownHandled = {kind: 'backspace', at: Date.now()};
              else if (event.key === 'Delete') imeKeyDownHandled = {kind: 'delete', at: Date.now()};
              else if (event.key === 'Enter') imeKeyDownHandled = {kind: 'enter', at: Date.now()};
              else imeKeyDownHandled = null;
              imeBeforeInputHandled = null;
              imeLastCommitted = null;
            }
            if (event.preventDefault) event.preventDefault();
            appendInput({kind: 78, key: mapped.key, modifiers: mapped.modifiers, repeat: event.repeat ? 1 : 0});
          }
        } else if (event.key === 'Enter' || event.key === ' ') {
          if (event.preventDefault) event.preventDefault();
          clickAt(320, 180);
        }
      }
      function handleKeyUp(event) {
        if (!inputMode || !RELEASE_KEYS.has(event.key)) return;
        var key = inputKey(event.key);
        if (key) {
          if (event.preventDefault) event.preventDefault();
          appendInput({kind: 79, key: key, modifiers: inputModifiers(event)});
        }
      }
      function handlePaste(event) {
        if (!inputMode) return;
        lastPasteAt = Date.now();
        clearTimeout(pendingClipboardRead);
        pendingClipboardRead = null;
        var clip = event.clipboardData && typeof event.clipboardData.getData === 'function' ? event.clipboardData.getData('text/plain') : '';
        if (clip) {
          if (event.preventDefault) event.preventDefault();
          pasteTextIntoCanvas(clip);
        }
        if (imeProxy) {
          if (inputMode) resetImeProxy(imeProxy);
          else imeProxy.value = '';
        }
      }
      function handleBlur(event) {
        if (suppressBlurCancel || isInternalFocusTarget(event && event.relatedTarget)) return;
        if (pointerBlurGuard && event && event.target === imeProxy && !event.relatedTarget) return;
        if (imeComposing && imeProxy) {
          var pending = stripImeSentinel(imeProxy.value);
          imeComposing = false;
          hideImePreview();
          imeProxy.value = '';
          if (inputMode && pending) {
            imeLastCommitted = {text: pending, at: Date.now()};
            pasteTextIntoCanvas(pending);
          }
        }
        imeTextActive = false;
        imeTouchTap = false;
        imeTouchStartPos = null;
        clearPointerBlurGuard();
        lastPointerPos = null;
        activePointerId = null;
        clearTimeout(hoverTimer);
        hoverTimer = null;
        clearTimeout(leaveTimer);
        leaveTimer = null;
        pendingHover = null;
        lastHoverPos = null;
        hasPointerHover = false;
        if (inputMode) { pointerActive = false; dragCursor = ''; appendInput({kind: 77}); }
        if (canvas.style) canvas.style.cursor = '';
      }
      function ensureImeProxy() {
        if (imeProxy) return imeProxy;
        if (!canvas.parentNode || typeof document.createElement !== 'function' || typeof canvas.blur !== 'function') return null;
        var proxy = document.createElement('textarea');
        proxy.className = 'xu-play-ime-proxy';
        proxy.setAttribute('aria-label', text('画布文本输入', 'Canvas text input'));
        proxy.setAttribute('tabindex', '-1');
        proxy.setAttribute('autocomplete', 'off');
        proxy.setAttribute('autocorrect', 'off');
        proxy.setAttribute('autocapitalize', 'off');
        proxy.setAttribute('spellcheck', 'false');
        proxy.setAttribute('enterkeyhint', 'enter');
        proxy.setAttribute('wrap', 'off');
        resetImeProxy(proxy);
        proxy.addEventListener('keydown', function (event) { handleKeyDown(event, proxy); });
        proxy.addEventListener('keyup', handleKeyUp);
        proxy.addEventListener('paste', handlePaste);
        proxy.addEventListener('compositionstart', function () {
          imeComposing = true;
          imeLastCommitted = null;
          clearTimeout(imeResetTimer);
          imeResetTimer = null;
        });
        proxy.addEventListener('compositionupdate', function (event) {
          imeComposing = true;
          updateImePreview((event && event.data) || proxy.value);
        });
        proxy.addEventListener('compositionend', function (event) {
          imeComposing = false;
          hideImePreview();
          var committed = stripImeSentinel(proxy.value) || stripImeSentinel(event && event.data);
          if (inputMode && committed) {
            if (!(imeLastCommitted && imeLastCommitted.text === committed && Date.now() - imeLastCommitted.at < 80)) {
              imeLastCommitted = {text: committed, at: Date.now()};
              pasteTextIntoCanvas(committed);
            }
          }
          resetImeProxy(proxy);
          scheduleImeReset(proxy);
        });
        proxy.addEventListener('beforeinput', function (event) {
          if (!inputMode || imeComposing || (event && event.isComposing)) return;
          var it = (event && event.inputType) || '';
          if (it === 'insertLineBreak' || it === 'insertParagraph') {
            if (isRecentHandled(imeKeyDownHandled, 'enter')) {
              if (event.preventDefault) event.preventDefault();
            }
            return;
          }
          if (it === 'deleteContentBackward' || it === 'deleteWordBackward' ||
              it === 'deleteSoftLineBackward' || it === 'deleteHardLineBackward' ||
              it === 'deleteContentForward') {
            var kind = it === 'deleteContentForward' ? 'delete' : 'backspace';
            if (isRecentHandled(imeKeyDownHandled, kind)) {
              if (event.preventDefault) event.preventDefault();
              return;
            }
            if (!String(proxy.value || '')) {
              emitImeDelete(it);
              imeBeforeInputHandled = {kind: kind, at: Date.now()};
              resetImeProxy(proxy);
            }
          }
        });
        proxy.addEventListener('input', function (event) {
          var it = (event && event.inputType) || '';
          if (imeComposing) {
            if (event && event.isComposing === false && it && it !== 'insertCompositionText') {
              imeComposing = false;
              hideImePreview();
            } else {
              updateImePreview(proxy.value || (event && event.data));
              return;
            }
          }
          if (event && event.isComposing) {
            imeComposing = true;
            updateImePreview(proxy.value || (event && event.data));
            return;
          }
          if (it === 'insertFromPaste' && Date.now() - lastPasteAt < 80) {
            resetImeProxy(proxy);
            return;
          }
          if (it === 'insertFromComposition') {
            resetImeProxy(proxy);
            return;
          }
          if (it === 'deleteContentBackward' || it === 'deleteWordBackward' ||
              it === 'deleteSoftLineBackward' || it === 'deleteHardLineBackward' ||
              it === 'deleteContentForward') {
            var delKind = it === 'deleteContentForward' ? 'delete' : 'backspace';
            if (isRecentHandled(imeBeforeInputHandled, delKind)) {
              imeBeforeInputHandled = null;
            } else {
              emitImeDelete(it);
            }
            resetImeProxy(proxy);
            return;
          }
          if (it === 'insertLineBreak' || it === 'insertParagraph') {
            if (!isRecentHandled(imeKeyDownHandled, 'enter') && inputMode) {
              appendInput({kind: 78, key: 258, modifiers: 0, repeat: 0});
            }
            imeKeyDownHandled = null;
            resetImeProxy(proxy);
            return;
          }
          var raw = String(proxy.value || '');
          var clean = stripImeSentinel(raw);
          if (!clean) {
            if (raw.indexOf(IME_SENTINEL) === -1 && inputMode) {
              if (isRecentHandled(imeBeforeInputHandled, 'backspace')) {
                imeBeforeInputHandled = null;
              } else {
                emitImeDelete('deleteContentBackward');
              }
            }
            resetImeProxy(proxy);
            return;
          }
          if (imeLastCommitted && clean === imeLastCommitted.text && Date.now() - imeLastCommitted.at < 80) {
            imeLastCommitted = null;
            resetImeProxy(proxy);
            return;
          }
          if (clean === '\n' && isRecentHandled(imeKeyDownHandled, 'enter')) {
            imeKeyDownHandled = null;
            resetImeProxy(proxy);
            return;
          }
          imeLastCommitted = null;
          imeKeyDownHandled = null;
          imeBeforeInputHandled = null;
          resetImeProxy(proxy);
          if (inputMode) pasteTextIntoCanvas(clean);
        });
        proxy.addEventListener('blur', handleBlur);
        canvas.parentNode.appendChild(proxy);
        imeProxy = proxy;
        return imeProxy;
      }
      canvas.addEventListener('touchstart', function () {
        if (inputMode && (running || interactive)) armPointerBlurGuard();
      }, {passive: true});
      canvas.addEventListener('touchend', function () {
        if (inputMode && imeTextActive && (running || interactive)) focusImeProxy(null);
      }, {passive: true});
      canvas.addEventListener('touchcancel', function () {
        clearPointerBlurGuard();
      }, {passive: true});
      canvas.addEventListener('click', function (event) {
        if (inputMode) {
          if (imeTextActive && (running || interactive)) {
            var clickPt = canvasPoint(event);
            var clickCursor = clickPt && window.XuPlayCanvas && typeof window.XuPlayCanvas.cursorAt === 'function'
              ? window.XuPlayCanvas.cursorAt(canvas, clickPt.x, clickPt.y)
              : '';
            if (!clickPt || clickCursor === 'text') focusImeProxy(clickPt);
          }
          return;
        }
        var bounds = canvas.getBoundingClientRect();
        if (!bounds.width || !bounds.height) return;
        clickAt(Math.max(0, Math.min(639, Math.floor((event.clientX - bounds.left) * 640 / bounds.width))),
          Math.max(0, Math.min(359, Math.floor((event.clientY - bounds.top) * 360 / bounds.height))));
      });
      canvas.addEventListener('keydown', function (event) { handleKeyDown(event, canvas); });
      canvas.addEventListener('paste', handlePaste);
      canvas.addEventListener('compositionend', function (event) {
        if (inputMode && event && event.data) pasteTextIntoCanvas(event.data);
      });
      function pasteTextIntoCanvas(value) {
        if (!inputMode || !value || !ready || activeSource !== currentSource() || (!running && !interactive)) return;
        var maxEv = (window.XuPlayCanvas && window.XuPlayCanvas.maxEvents) || 100000;
        var chars = Array.from(String(value));
        var batch = [];
        for (var i = 0; i < chars.length && i < 256; i++) {
          var cp = chars[i].codePointAt(0);
          if (cp === 13) continue;
          if (cp === 10) batch.push({kind: 78, key: 258, modifiers: 0, repeat: 0});
          else if (cp >= 32 && cp <= 1114111) batch.push({kind: 78, key: cp, modifiers: 16, repeat: 0});
        }
        var room = Math.max(0, maxEv - clicks.length - queuedInputs.length);
        if (batch.length > room) batch = batch.slice(0, room);
        if (!batch.length) return;
        if (running) queuedInputs = queuedInputs.concat(batch);
        else {
          clicks = clicks.concat(batch);
          execute(true);
        }
      }
      function appendInput(input) {
        if (!inputMode || !ready || activeSource !== currentSource() || (!running && !interactive) ||
            clicks.length + queuedInputs.length >= ((window.XuPlayCanvas && window.XuPlayCanvas.maxEvents) || 100000)) return;
        if (running) queuedInputs.push(input);
        else { clicks.push(input); execute(true); }
      }
      function inputModifiers(event) {
        return (event.shiftKey ? 1 : 0) | (event.ctrlKey ? 2 : 0) | (event.altKey ? 4 : 0) | (event.metaKey ? 8 : 0);
      }
      function inputKey(key) {
        var map = {
          ' ': 32, Escape: 256, Tab: 257, Enter: 258, Backspace: 259, Delete: 260,
          ArrowLeft: 261, ArrowRight: 262, ArrowUp: 263, ArrowDown: 264,
          Home: 265, End: 266, PageUp: 267, PageDown: 268, Insert: 269,
          F1: 288, F2: 289, F3: 290, F4: 291, F5: 292, F6: 293,
          F7: 294, F8: 295, F9: 296, F10: 297, F11: 298, F12: 299
        };
        if (Object.prototype.hasOwnProperty.call(map, key)) return map[key];
        if (typeof key === 'string' && key.length === 1) {
          var code = key.charCodeAt(0);
          if (code >= 97 && code <= 122) return code - 32;
          if (code >= 32 && code <= 126) return code;
        }
        return 0;
      }
      function inputEventKey(event) {
        var mods = inputModifiers(event);
        if (typeof event.key === 'string' && event.key.length === 1) {
          var code = event.key.charCodeAt(0);
          if (code >= 65 && code <= 90 && !event.shiftKey && !event.ctrlKey && !event.metaKey && !event.altKey) {
            return {key: code, modifiers: mods | 1};
          }
          if (!event.ctrlKey && !event.metaKey && !event.altKey && event.shiftKey &&
              !((code >= 65 && code <= 90) || (code >= 97 && code <= 122) || (code >= 48 && code <= 57) || code === 32)) {
            return {key: code, modifiers: mods | 16};
          }
        }
        var key = inputKey(event.key);
        if (key) return {key: key, modifiers: mods};
        if (typeof event.key === 'string') {
          var chars = Array.from(event.key);
          if (chars.length === 1) {
            var cp = chars[0].codePointAt(0);
            if (cp > 126 && cp <= 1114111 && !event.ctrlKey && !event.metaKey) {
              return {key: cp, modifiers: mods | 16};
            }
          }
        }
        return null;
      }
      function canvasPoint(event) {
        if (!canvas || typeof canvas.getBoundingClientRect !== 'function') return null;
        if (!event || typeof event.clientX !== 'number' || typeof event.clientY !== 'number' ||
            !Number.isFinite(event.clientX) || !Number.isFinite(event.clientY)) return null;
        var bounds = canvas.getBoundingClientRect();
        if (!bounds.width || !bounds.height) return null;
        return {
          x: Math.max(0, Math.min(639, Math.floor((event.clientX - bounds.left) * 640 / bounds.width))),
          y: Math.max(0, Math.min(359, Math.floor((event.clientY - bounds.top) * 360 / bounds.height)))
        };
      }
      function setLastPointer(event) {
        if (event && typeof event.clientX === 'number' && typeof event.clientY === 'number') {
          lastPointerPos = {clientX: event.clientX, clientY: event.clientY};
        }
      }
      function updateCanvasCursor(event) {
        if (!canvas || !canvas.style) return;
        if (!interactive) { canvas.style.cursor = ''; return; }
        if (!inputMode) { canvas.style.cursor = 'pointer'; return; }
        if (pointerActive && dragCursor) { canvas.style.cursor = dragCursor; return; }
        var pt = event ? canvasPoint(event) : null;
        var hit = pt && window.XuPlayCanvas && typeof window.XuPlayCanvas.cursorAt === 'function'
          ? window.XuPlayCanvas.cursorAt(canvas, pt.x, pt.y)
          : '';
        canvas.style.cursor = hit || '';
      }
      function pointerInput(kind, event, repeatCount) {
        var pt = canvasPoint(event);
        if (!pt) return;
        var btnNum = event.pointerType === 'touch' && (event.button === undefined || event.button === -1) ? 0 : event.button;
        var payload = {
          kind: kind,
          x: pt.x,
          y: pt.y,
          button: btnNum === 0 ? 1 : btnNum === 2 ? 2 : btnNum === 1 ? 3 : 0,
          buttons: event.buttons || 0,
          modifiers: inputModifiers(event)
        };
        if (repeatCount > 1) {
          payload.repeat = repeatCount;
          if (kind === 72 || kind === 73) payload.click_count = repeatCount;
        }
        appendInput(payload);
      }
      function flushHover() {
        hoverTimer = null;
        if (!inputMode || pointerActive || !interactive || !pendingHover) return;
        if (lastHoverPos && lastHoverPos.x === pendingHover.x && lastHoverPos.y === pendingHover.y &&
            lastHoverPos.modifiers === pendingHover.modifiers) return;
        lastHoverPos = pendingHover;
        hasPointerHover = true;
        appendInput({
          kind: 74,
          x: pendingHover.x,
          y: pendingHover.y,
          button: 0,
          buttons: 0,
          modifiers: pendingHover.modifiers
        });
      }
      canvas.addEventListener('pointerdown', function (event) {
        var isTouch = event.pointerType === 'touch';
        var btn = isTouch && (event.button === undefined || event.button === -1) ? 0 : event.button;
        if (!inputMode || ![0,1,2].includes(btn) || (!running && !interactive)) return;
        if (pointerActive && activePointerId !== null && event.pointerId !== undefined && event.pointerId !== activePointerId) return;
        if (isTouch) armPointerBlurGuard();
        escapeStreak = 0;
        clearTimeout(hoverTimer);
        hoverTimer = null;
        clearTimeout(leaveTimer);
        leaveTimer = null;
        setLastPointer(event);
        var pt = canvasPoint(event);
        hasPointerHover = true;
        lastHoverPos = pt ? {x: pt.x, y: pt.y, modifiers: inputModifiers(event)} : null;
        var hitCursor = pt && window.XuPlayCanvas && typeof window.XuPlayCanvas.cursorAt === 'function'
          ? window.XuPlayCanvas.cursorAt(canvas, pt.x, pt.y)
          : '';
        var isTextHit = hitCursor === 'text';
        imeTextActive = isTextHit;
        imeTouchTap = isTouch && isTextHit;
        imeTouchStartPos = isTouch && pt ? {x: pt.x, y: pt.y} : null;
        if (!imeTouchTap && event.preventDefault) event.preventDefault();
        var proxy = isTextHit ? focusImeProxy(pt) : null;
        if (!proxy && canvas.focus) {
          suppressBlurCancel = true;
          try { canvas.focus({preventScroll: true}); } finally { suppressBlurCancel = false; }
        }
        var now = Date.now();
        if (btn === 0 && pt && now - lastDownAt <= 450 && Math.abs(pt.x - lastDownX) <= 6 && Math.abs(pt.y - lastDownY) <= 6) {
          clickStreak = Math.min(3, clickStreak + 1);
        } else {
          clickStreak = btn === 0 ? 1 : 0;
        }
        lastDownAt = now;
        if (pt) { lastDownX = pt.x; lastDownY = pt.y; }
        activePointerId = event.pointerId !== undefined && event.pointerId !== null ? event.pointerId : null;
        pointerActive = true;
        dragCursor = hitCursor;
        updateCanvasCursor(event);
        if (!imeTouchTap) {
          try {
            if (canvas.setPointerCapture) canvas.setPointerCapture(event.pointerId);
          } catch (_) {}
        }
        pointerInput(72, event, clickStreak);
      });
      canvas.addEventListener('pointermove', function (event) {
        setLastPointer(event);
        updateCanvasCursor(event);
        if (inputMode && pointerActive) {
          if (event.pointerType === 'touch' && imeTouchTap && imeTouchStartPos) {
            var movePt = canvasPoint(event);
            if (movePt && Math.abs(movePt.x - imeTouchStartPos.x) <= 6 && Math.abs(movePt.y - imeTouchStartPos.y) <= 6) return;
            imeTouchTap = false;
          }
          if (queuedInputs.length && queuedInputs[queuedInputs.length - 1].kind === 74) queuedInputs.pop();
          pointerInput(74, event, 0);
        } else if (inputMode && !pointerActive && interactive && event.pointerType !== 'touch') {
          var pt = canvasPoint(event);
          pendingHover = pt ? {x: pt.x, y: pt.y, modifiers: inputModifiers(event)} : null;
          if (leaveTimer) { clearTimeout(leaveTimer); leaveTimer = null; }
          if (pendingHover && !hoverTimer) {
            hoverTimer = setTimeout(flushHover, 48);
          }
        }
      });
      canvas.addEventListener('pointerup', function (event) {
        if (!inputMode || !pointerActive) return;
        if (activePointerId !== null && event.pointerId !== undefined && event.pointerId !== activePointerId) return;
        var refocusIme = event.pointerType === 'touch' && imeTextActive;
        imeTouchTap = false;
        imeTouchStartPos = null;
        clearPointerBlurGuard();
        activePointerId = null;
        clearTimeout(hoverTimer);
        hoverTimer = null;
        clearTimeout(leaveTimer);
        leaveTimer = null;
        setLastPointer(event);
        var pt = canvasPoint(event);
        hasPointerHover = true;
        lastHoverPos = pt ? {x: pt.x, y: pt.y, modifiers: inputModifiers(event)} : null;
        pointerActive = false;
        dragCursor = '';
        pointerInput(73, event, 0);
        updateCanvasCursor(event);
        if (refocusIme) focusImeProxy(pt);
      });
      canvas.addEventListener('pointerleave', function (event) {
        if (event && event.pointerType === 'touch') return;
        lastPointerPos = null;
        clearTimeout(hoverTimer);
        hoverTimer = null;
        pendingHover = null;
        lastHoverPos = null;
        if (canvas.style && !pointerActive) canvas.style.cursor = '';
        if (inputMode && !pointerActive && interactive && hasPointerHover) {
          clearTimeout(leaveTimer);
          leaveTimer = setTimeout(function () {
            leaveTimer = null;
            if (inputMode && !pointerActive && interactive && hasPointerHover) {
              hasPointerHover = false;
              appendInput({kind: 76, x: 0, y: 0, button: 0, buttons: 0, modifiers: 0});
            }
          }, 16);
        }
      });
      canvas.addEventListener('contextmenu', function (event) {
        if (inputMode) event.preventDefault();
      });
      canvas.addEventListener('wheel', function (event) {
        if (!inputMode || !ready || activeSource !== currentSource() || (!running && !interactive)) return;
        event.preventDefault();
        var bounds = canvas.getBoundingClientRect();
        if (!bounds.width || !bounds.height) return;
        var unit = event.deltaMode === 1 ? 16 : event.deltaMode === 2 ? 360 : 1;
        var cx = typeof event.clientX === 'number' && Number.isFinite(event.clientX) ? event.clientX : bounds.left + bounds.width / 2;
        var cy = typeof event.clientY === 'number' && Number.isFinite(event.clientY) ? event.clientY : bounds.top + bounds.height / 2;
        var rawDx = typeof event.deltaX === 'number' && Number.isFinite(event.deltaX) ? event.deltaX : 0;
        var rawDy = typeof event.deltaY === 'number' && Number.isFinite(event.deltaY) ? event.deltaY : 0;
        var input = {
          kind: 80,
          x: Math.max(0, Math.min(639, Math.floor((cx - bounds.left) * 640 / bounds.width))),
          y: Math.max(0, Math.min(359, Math.floor((cy - bounds.top) * 360 / bounds.height))),
          dx: Math.max(-100000, Math.min(100000, rawDx * unit)),
          dy: Math.max(-100000, Math.min(100000, rawDy * unit)),
          modifiers: inputModifiers(event)
        };
        if (running && queuedInputs.length) {
          var last = queuedInputs[queuedInputs.length - 1];
          if (last.kind === 80 && (last.modifiers || 0) === (input.modifiers || 0)) {
            last.x = input.x;
            last.y = input.y;
            last.dx = Math.max(-100000, Math.min(100000, last.dx + input.dx));
            last.dy = Math.max(-100000, Math.min(100000, last.dy + input.dy));
            return;
          }
        }
        appendInput(input);
      }, {passive: false});
      canvas.addEventListener('pointercancel', function () {
        imeTouchTap = false;
        imeTouchStartPos = null;
        clearPointerBlurGuard();
        lastPointerPos = null;
        activePointerId = null;
        if (inputMode && pointerActive) {
          pointerActive = false;
          dragCursor = '';
          if (imeTextActive && imeProxy && typeof document !== 'undefined' && document.activeElement === imeProxy) {
            appendInput({kind: 73, x: lastHoverPos ? lastHoverPos.x : 0, y: lastHoverPos ? lastHoverPos.y : 0, button: 1, buttons: 0, modifiers: 0});
          } else {
            appendInput({kind: 77});
          }
        }
        if (canvas.style) canvas.style.cursor = '';
      });
      canvas.addEventListener('lostpointercapture', function () {
        activePointerId = null;
        if (inputMode && pointerActive) { pointerActive = false; dragCursor = ''; appendInput({kind: 77}); }
        updateCanvasCursor(lastPointerPos);
      });
      canvas.addEventListener('keyup', handleKeyUp);
      canvas.addEventListener('blur', handleBlur);
      var handleViewportResize = function () {
        if (!inputMode || !imeProxy || typeof document === 'undefined' || document.activeElement !== imeProxy) return;
        if (typeof canvas.scrollIntoView === 'function') {
          try { canvas.scrollIntoView({block: 'nearest', inline: 'nearest'}); } catch (_) {}
        }
      };
      if (typeof window !== 'undefined' && window.visualViewport && typeof window.visualViewport.addEventListener === 'function') {
        window.visualViewport.addEventListener('resize', handleViewportResize);
      }
    }
    source.addEventListener('keydown', function (event) {
      if (event.key === 'Enter' && (event.ctrlKey || event.metaKey)) {
        event.preventDefault();
        if (!button.disabled) button.click();
      }
    });
    var workspaceEl = typeof document.getElementById === 'function' ? document.getElementById('xu-play-workspace') : null;
    if (workspaceEl && typeof workspaceEl.addEventListener === 'function') {
      workspaceEl.addEventListener('keydown', function (event) {
        if (!event || event.target === source || event.key !== 'Enter' || !(event.ctrlKey || event.metaKey)) return;
        var libraryDialog = document.getElementById('xu-play-library');
        if (libraryDialog && libraryDialog.open) return;
        var target = event.target;
        if (target && target.tagName === 'INPUT') return;
        if (typeof event.preventDefault === 'function') event.preventDefault();
        if (!button.disabled) button.click();
      });
    }

    window.addEventListener('pagehide', function () {
      if (typeof window !== 'undefined' && window.visualViewport && typeof window.visualViewport.removeEventListener === 'function' && typeof handleViewportResize === 'function') {
        window.visualViewport.removeEventListener('resize', handleViewportResize);
      }
      clearWorker();
    });
    load();
    return run;
  }

  window.addEventListener('pagehide', function () {
    if (sharedInline) sharedInline.terminate();
  });

  window.XuPlay = {
    bind: bind,
    warmup: function () {
      if (available && window.Worker && window.WebAssembly) {
        getSharedInline().warmup();
      }
    }
  };

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', function () { bind(); });
  else bind();
})();
