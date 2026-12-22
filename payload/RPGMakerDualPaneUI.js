/*:
 * @target MV MZ
 * @plugindesc v1.3.0 RPG Maker MV/MZ layout helper: compact mode shifts only the bottom message window down by a small strip (default), dual-pane mode docks the original UI layer on any side, plus F10 mode cycle and runtime injection. No text rewriting.
 * @author DualPaneUI
 *
 * @param enabled
 * @text Enabled
 * @desc Start with the layout enabled. layoutMode controls which mode is used. (true / false)
 * @type boolean
 * @default true
 *
 * @param layoutMode
 * @text Layout mode
 * @desc compact = only move the bottom message window down by messageShift; dual = original two-pane layout; off = original screen.
 * @type select
 * @option compact
 * @option dual
 * @option off
 * @default compact
 *
 * @param messageShift
 * @text Bottom blank / message downshift (px)
 * @desc Compact mode only: height of the bottom blank strip and how far the bottom Window_Message moves down. 0-256. Also adjustable with the in-game slider.
 * @type number
 * @default 180
 *
 * @param windowScale
 * @text Window scale
 * @desc Compact mode: desktop window scale relative to the compact canvas (0.5-2.0). The control bar also has window +/- buttons.
 * @type number
 * @default 1.0
 *
 * @param side
 * @text UI pane side
 * @desc Which side of the scene the original UI layer is docked to.
 * @type select
 * @option right
 * @option left
 * @option top
 * @option bottom
 * @default right
 *
 * @param toggleKey
 * @text Toggle hotkey
 * @desc Keyboard shortcut to turn the current layout on/off, e.g. F9. Empty or "none" disables it.
 * @type string
 * @default F9
 *
 * @param modeKey
 * @text Mode cycle hotkey
 * @desc Cycle compact -> dual -> off (default F10). Empty or "none" disables it.
 * @type string
 * @default F10
 *
 * @param panelKey
 * @text Control bar hotkey
 * @desc Shortcut to collapse / expand the floating control bar. Empty or "none" disables it.
 * @type string
 * @default F8
 *
 * @param showControls
 * @text Show control bar
 * @desc Show a floating control bar inside the game: master on/off switch and Left / Top / Right / Bottom buttons.
 * @type boolean
 * @default true
 *
 * @param arrowKeys
 * @text Alt + Arrow docking
 * @desc Alt+Left / Alt+Right / Alt+Up / Alt+Down move the UI pane to that side (and turn the layout on).
 * @type boolean
 * @default true
 *
 * @param rememberSettings
 * @text Remember layout
 * @desc Save the chosen side and on/off state in localStorage, so the next MTool launch restores them.
 * @type boolean
 * @default true
 *
 * @param backdropColor
 * @text UI pane backdrop
 * @desc Solid background behind the UI pane. Use a CSS color like #10131a, or "none" to disable the backdrop.
 * @type string
 * @default #10131a
 *
 * @param backdropOpacity
 * @text Backdrop opacity
 * @desc Opacity (0 - 255) of the UI pane backdrop.
 * @type number
 * @default 255
 *
 * @param autoResizeWindow
 * @text Auto-fit window
 * @desc On NW.js, resize the desktop window so the dual-pane canvas fits the display (or fits as much as possible).
 * @type boolean
 * @default true
 *
 * @param extendSceneFilters
 * @text Extend scene filters
 * @desc Make scene-level filters (MZ fades / tints) cover the whole dual canvas.
 * @type boolean
 * @default true
 *
 * @help
 * RPGMakerDualPaneUI.js v1.3.0
 * ============================================================================
 * Default mode: compact message shift
 * ----------------------------------------------------------------------------
 * Only the bottom Window_Message is moved down by messageShift pixels. The
 * canvas grows by that small strip only (default 180px; it does NOT duplicate
 * the whole screen). The game scene and other windows keep their original
 * positions and may overlap the shifted message window. Text, wrapping,
 * faces, name box, choice list and MTool hooks are not rewritten.
 *
 * Press F10 to cycle: compact (message downshift) -> dual (four-side UI pane)
 * -> off (original single screen). The control bar also has a mode button.
 * In compact mode, drag the bar's "底部空白" slider (0-256px) to decide how
 * far the bottom message window moves down; the window +/- buttons adjust
 * the desktop window scale. F9 turns the current
 * layout on/off (off -> last used mode). Saved choices are restored on the
 * next launch when rememberSettings=true.
 *
 * Dual-pane mode (the original v1.1 layout)
 * ----------------------------------------------------------------------------
 * It places the complete original WindowLayer on a separate pane WITHOUT
 * rewriting any window layout, text wrapping, face placement, name box,
 * choice list or MTool text hook.
 *
 *   side=right (default)              side=left
 *   +-------------+-------------+     +-------------+-------------+
 *   |   scene     |  UI layer   |     |  UI layer   |   scene     |
 *   +-------------+-------------+     +-------------+-------------+
 *
 *   side=top                          side=bottom
 *   +---------------------------+     +---------------------------+
 *   |         UI layer          |     |           scene           |
 *   +---------------------------+     +---------------------------+
 *   |           scene           |     |         UI layer          |
 *   +---------------------------+     +---------------------------+
 *
 * - Engine logic width/height (Graphics.width/height, boxWidth/boxHeight)
 *   never changes. Only the actual canvas / PIXI renderer / input hit area
 *   grow by one original screen in the selected direction.
 * - The scene root is translated when the UI pane is left or top, while
 *   WindowLayer is offset so that the UI pane sits on the chosen side.
 * - WindowLayer is moved as one layer. Every window keeps its original local
 *   coordinates and sizes, so original line breaks, fonts, faces, choice
 *   logic and MTool text rendering remain intact.
 * - A solid backdrop sprite sits behind the UI pane.
 *
 * Controls (all enabled by default)
 * ----------------------------------------------------------------------------
 * - Floating control bar inside the game (top-left): layout on/off, mode
 *   button, compact-mode "底部空白" slider and window +/- buttons, and in
 *   dual mode [左][上][右][下] docking buttons. The bar can be collapsed.
 * - F9: toggle the current layout on/off.
 * - F10: cycle compact -> dual -> off.
 * - F8: collapse / expand the control bar.
 * - Alt+Left / Alt+Right / Alt+Up / Alt+Down: dock the UI pane to that side
 *   and switch to dual mode.
 * - Mode, side, compact shift, window scale and on/off state are remembered
 *   in localStorage when rememberSettings=true.
 *
 * MTool compatibility
 * ----------------------------------------------------------------------------
 * This plugin does NOT touch:
 *   - Window_Message / Window_ChoiceList / Window_NameBox / Window_Gold layout
 *   - Game_Message / $gameMessage text
 *   - Window_Base#convertEscapeCharacters
 *   - Bitmap#drawText, Bitmap#measureTextWidth, CanvasRenderingContext2D text
 * MTool keeps hooking the exact same window instances and original message
 * text, in the original 1:1 window. The floating control bar is plain DOM
 * above the canvas and does not use canvas text hooks.
 *
 * Known limits
 * ----------------------------------------------------------------------------
 * - The game window becomes about twice as wide (left/right docking) or about
 *   twice as tall (top/bottom docking). If it does not fit the screen, the
 *   whole two-pane view is scaled down unless autoResizeWindow is off.
 * - Standard scenes using Scene_Base#createWindowLayer / addWindow are
 *   covered. UI added directly to the scene root (not WindowLayer) stays with
 *   the scene pane.
 * - Menu scenes still show their own background snapshot (now captured from
 *   the original scene only); the live map is not kept behind menus.
 * - The game's logical screen resolution is expected to stay constant after
 *   boot.
 * - This plugin deliberately does not reflow text. Translations should keep
 *   the original window's line count / width (normal MTool exports do).
 *
 * Plugin commands
 * ----------------------------------------------------------------------------
 * MZ event command 357, plugin name = RPGMakerDualPaneUI:
 *     toggle | enable | disable | refresh | controls | cycleMode
 *     side  (argument "side": left / top / right / bottom)
 *     mode  (argument "mode": compact / dual / off)
 * MV event command 356:
 *     RPGMakerDualPaneUI toggle
 *     RPGMakerDualPaneUI mode compact
 *     RPGMakerDualPaneUI side left
 *     RPGMakerDualPaneUI controls
 * ("DualPaneUI" is also accepted in MV.)
 *
 * Console API (F12 developer tools)
 * ----------------------------------------------------------------------------
 *   DualPaneUI.isEnabled() / setEnabled(bool) / toggle()
 *   DualPaneUI.getMode() / setMode("compact"|"dual"|"off") / cycleMode()
 *   DualPaneUI.getMessageShift() / setMessageShift(px) / adjustMessageShift(delta)
 *   DualPaneUI.getBottomBlank() / setBottomBlank(px)   (aliases for messageShift)
 *   DualPaneUI.getWindowScale() / setWindowScale(scale) / adjustWindowScale(delta)
 *   DualPaneUI.getSide() / setSide("left"|"top"|"right"|"bottom") / cycleSide()
 *   DualPaneUI.setControlsCollapsed(bool) / toggleControls()
 *   DualPaneUI.resetPreferences()
 *   DualPaneUI.config.side = "top"; DualPaneUI.refresh();
 *   DualPaneUI.layout()
 */
(function() {
    "use strict";

    var PLUGIN_NAME = "RPGMakerDualPaneUI";
    var VERSION = "1.3.1";
    var PREF_PREFIX = "DualPaneUI.";
    var SIDES = ["right", "left", "top", "bottom"];
    var CONTROLS_ID = "dual-pane-ui-controls";

    if (
        typeof window === "undefined" ||
        typeof PluginManager === "undefined" ||
        typeof Graphics === "undefined" ||
        typeof SceneManager === "undefined" ||
        typeof Scene_Base === "undefined" ||
        typeof WindowLayer === "undefined" ||
        typeof Sprite === "undefined" ||
        typeof Bitmap === "undefined"
    ) {
        try {
            console.warn("[DualPaneUI] RPG Maker graphics classes are not ready; plugin skipped.");
        } catch (e) {}
        return;
    }

    if (window.__RPGMakerDualPaneUIInstalled) {
        return;
    }
    window.__RPGMakerDualPaneUIInstalled = true;

    var IS_MZ = false;
    try {
        IS_MZ = !!(typeof Utils !== "undefined" && String(Utils.RPGMAKER_NAME).toUpperCase() === "MZ");
    } catch (e) {}
    if (!IS_MZ && typeof Window_Base !== "undefined" && typeof Window_Base.prototype.baseTextRect === "function") {
        IS_MZ = true;
    }

    // ------------------------------------------------------------------------
    // Parameters
    // ------------------------------------------------------------------------

    var RAW_PARAMS = {};
    try {
        RAW_PARAMS = PluginManager.parameters(PLUGIN_NAME) || {};
    } catch (e) {
        RAW_PARAMS = {};
    }

    var DEFAULTS = {
        enabled: true,
        layoutMode: "compact",
        side: "right",
        messageShift: 180,
        windowScale: 1.0,
        toggleKey: "F9",
        modeKey: "F10",
        panelKey: "F8",
        showControls: true,
        arrowKeys: true,
        rememberSettings: true,
        backdropColor: "#10131a",
        backdropOpacity: 255,
        autoResizeWindow: true,
        extendSceneFilters: true,
        avoidMapTouchOnUiPane: true
    };

    // Optional runtime bootstrap for launchers that inject this plugin while
    // the game is already running. Explicit saved preferences still win.
    try {
        var launchBootstrap = window.__DualPaneUIBootstrap;
        if (launchBootstrap && typeof launchBootstrap === "object") {
            var bootstrapKeys = Object.keys(DEFAULTS);
            for (var bootstrapIndex = 0; bootstrapIndex < bootstrapKeys.length; bootstrapIndex++) {
                var bootstrapKey = bootstrapKeys[bootstrapIndex];
                if (Object.prototype.hasOwnProperty.call(launchBootstrap, bootstrapKey)) {
                    RAW_PARAMS[bootstrapKey] = launchBootstrap[bootstrapKey];
                }
            }
        }
    } catch (e) {}

    function clamp(value, min, max) {
        if (typeof value !== "number" || isNaN(value)) {
            return min;
        }
        if (value < min) {
            return min;
        }
        if (value > max) {
            return max;
        }
        return value;
    }

    function toNumber(value, fallback) {
        var n = typeof value === "number" ? value : parseFloat(String(value));
        return isFinite(n) ? n : fallback;
    }

    function toBool(value, fallback) {
        if (typeof value === "boolean") {
            return value;
        }
        if (value === undefined || value === null || value === "") {
            return fallback;
        }
        var s = String(value).toLowerCase();
        return !(s === "false" || s === "0" || s === "off" || s === "no");
    }

    function readParam(key, fallback) {
        var value = RAW_PARAMS[key];
        if (value === undefined || value === null || value === "") {
            return fallback;
        }
        return value;
    }

    function normalizeSideValue(value) {
        var s = String(value === undefined || value === null ? "" : value).toLowerCase();
        if (s === "up" || s === "north") { s = "top"; }
        if (s === "down" || s === "south") { s = "bottom"; }
        return SIDES.indexOf(s) >= 0 ? s : "right";
    }

    var MODES = ["compact", "dual", "off"];
    var MODE_LABELS = { compact: "下移", dual: "双区", off: "原版" };

    function normalizeModeValue(value) {
        var s = String(value === undefined || value === null ? "" : value).toLowerCase();
        if (s === "dual" || s === "wide" || s === "split" || s === "dual-pane") {
            return "dual";
        }
        if (s === "off" || s === "original" || s === "single" || s === "none") {
            return "off";
        }
        return "compact";
    }

    function readKeyParam(key, fallback) {
        return RAW_PARAMS[key] === undefined ? fallback : String(RAW_PARAMS[key] || "").trim();
    }

    var rawLayoutMode = readParam("layoutMode", "");
    var initialMode = rawLayoutMode
        ? normalizeModeValue(rawLayoutMode)
        : (toBool(readParam("enabled", DEFAULTS.enabled), DEFAULTS.enabled) ? DEFAULTS.layoutMode : "off");

    var config = {
        enabled: initialMode !== "off",
        layoutMode: initialMode,
        lastLayoutMode: initialMode !== "off" ? initialMode : "compact",
        side: normalizeSideValue(readParam("side", DEFAULTS.side)),
        messageShift: toNumber(readParam("messageShift", DEFAULTS.messageShift), DEFAULTS.messageShift),
        windowScale: toNumber(readParam("windowScale", DEFAULTS.windowScale), DEFAULTS.windowScale),
        toggleKey: readKeyParam("toggleKey", DEFAULTS.toggleKey),
        modeKey: readKeyParam("modeKey", DEFAULTS.modeKey),
        panelKey: readKeyParam("panelKey", DEFAULTS.panelKey),
        showControls: toBool(readParam("showControls", DEFAULTS.showControls), DEFAULTS.showControls),
        arrowKeys: toBool(readParam("arrowKeys", DEFAULTS.arrowKeys), DEFAULTS.arrowKeys),
        rememberSettings: toBool(readParam("rememberSettings", DEFAULTS.rememberSettings), DEFAULTS.rememberSettings),
        backdropColor: String(readParam("backdropColor", DEFAULTS.backdropColor)).trim(),
        backdropOpacity: toNumber(readParam("backdropOpacity", DEFAULTS.backdropOpacity), DEFAULTS.backdropOpacity),
        autoResizeWindow: toBool(readParam("autoResizeWindow", DEFAULTS.autoResizeWindow), DEFAULTS.autoResizeWindow),
        extendSceneFilters: toBool(readParam("extendSceneFilters", DEFAULTS.extendSceneFilters), DEFAULTS.extendSceneFilters),
        avoidMapTouchOnUiPane: toBool(
            readParam("avoidMapTouchOnUiPane", DEFAULTS.avoidMapTouchOnUiPane),
            DEFAULTS.avoidMapTouchOnUiPane
        )
    };

    function normalizeConfig(cfg) {
        cfg.layoutMode = normalizeModeValue(cfg.layoutMode);
        cfg.lastLayoutMode = normalizeModeValue(cfg.lastLayoutMode);
        if (cfg.lastLayoutMode === "off") {
            cfg.lastLayoutMode = "compact";
        }
        cfg.enabled = cfg.layoutMode !== "off";
        cfg.side = normalizeSideValue(cfg.side);
        cfg.messageShift = Math.round(clamp(toNumber(cfg.messageShift, DEFAULTS.messageShift), 0, 256));
        cfg.windowScale = Math.round(clamp(toNumber(cfg.windowScale, DEFAULTS.windowScale), 0.5, 2.0) * 100) / 100;
        cfg.toggleKey = String(cfg.toggleKey === undefined ? "" : cfg.toggleKey).trim();
        cfg.modeKey = String(cfg.modeKey === undefined ? "" : cfg.modeKey).trim();
        cfg.panelKey = String(cfg.panelKey === undefined ? "" : cfg.panelKey).trim();
        cfg.showControls = !!cfg.showControls;
        cfg.arrowKeys = !!cfg.arrowKeys;
        cfg.rememberSettings = !!cfg.rememberSettings;
        cfg.backdropColor = String(cfg.backdropColor === undefined ? "" : cfg.backdropColor).trim();
        if (!cfg.backdropColor) {
            cfg.backdropColor = "none";
        }
        cfg.backdropOpacity = Math.round(clamp(cfg.backdropOpacity, 0, 255));
        cfg.autoResizeWindow = !!cfg.autoResizeWindow;
        cfg.extendSceneFilters = !!cfg.extendSceneFilters;
        cfg.avoidMapTouchOnUiPane = !!cfg.avoidMapTouchOnUiPane;
        return cfg;
    }

    normalizeConfig(config);

    function loadPreferences() {
        if (!config.rememberSettings) {
            return;
        }
        try {
            if (typeof localStorage === "undefined" || !localStorage) {
                return;
            }
            var savedSide = localStorage.getItem(PREF_PREFIX + "side");
            if (savedSide && SIDES.indexOf(String(savedSide).toLowerCase()) >= 0) {
                config.side = normalizeSideValue(savedSide);
            }
            var savedMode = localStorage.getItem(PREF_PREFIX + "layoutMode");
            var savedEnabled = localStorage.getItem(PREF_PREFIX + "enabled");
            if (savedMode !== null && savedMode !== "") {
                config.layoutMode = normalizeModeValue(savedMode);
            } else if (savedEnabled === "false") {
                // Migration from v1.1.x: remember an explicitly disabled state.
                config.layoutMode = "off";
            }
            var savedLast = localStorage.getItem(PREF_PREFIX + "lastLayoutMode");
            if (savedLast !== null && savedLast !== "" && normalizeModeValue(savedLast) !== "off") {
                config.lastLayoutMode = normalizeModeValue(savedLast);
            } else if (config.layoutMode !== "off") {
                config.lastLayoutMode = config.layoutMode;
            } else {
                config.lastLayoutMode = normalizeModeValue(config.lastLayoutMode);
                if (config.lastLayoutMode === "off") {
                    config.lastLayoutMode = DEFAULTS.layoutMode;
                }
            }
            var savedShift = localStorage.getItem(PREF_PREFIX + "messageShift");
            if (savedShift !== null && savedShift !== "") {
                config.messageShift = toNumber(savedShift, config.messageShift);
            }
            var savedScale = localStorage.getItem(PREF_PREFIX + "windowScale");
            if (savedScale !== null && savedScale !== "") {
                config.windowScale = toNumber(savedScale, config.windowScale);
            }
        } catch (e) {}
    }

    function savePreferences() {
        if (!config.rememberSettings) {
            return;
        }
        try {
            if (typeof localStorage === "undefined" || !localStorage) {
                return;
            }
            localStorage.setItem(PREF_PREFIX + "side", getSide());
            localStorage.setItem(PREF_PREFIX + "enabled", getMode() !== "off" ? "true" : "false");
            localStorage.setItem(PREF_PREFIX + "layoutMode", getMode());
            localStorage.setItem(PREF_PREFIX + "lastLayoutMode", config.lastLayoutMode);
            localStorage.setItem(PREF_PREFIX + "messageShift", String(messageShiftValue()));
            localStorage.setItem(PREF_PREFIX + "windowScale", String(config.windowScale));
        } catch (e) {}
    }

    function clearSavedPreferences() {
        try {
            if (typeof localStorage === "undefined" || !localStorage) {
                return;
            }
            var keys = ["side", "enabled", "layoutMode", "lastLayoutMode", "messageShift", "windowScale"];
            for (var i = 0; i < keys.length; i++) {
                localStorage.removeItem(PREF_PREFIX + keys[i]);
            }
        } catch (e) {}
    }

    loadPreferences();
    normalizeConfig(config);

    var State = {
        active: config.layoutMode !== "off",
        booted: false,
        renderActive: false
    };

    var base = {
        width: 0,
        height: 0,
        boxWidth: 0,
        boxHeight: 0
    };

    var controlsCollapsed = true;
    var controlsHovered = false;
    var controlsDragging = false;
    var controlsHideTimer = null;
    var controls = null;
    var savedPageOverflow = null;

    var warned = {};
    function warnOnce(key, detail) {
        if (warned[key]) {
            return;
        }
        warned[key] = true;
        try {
            console.warn("[DualPaneUI] " + key, detail || "");
        } catch (e) {}
    }

    function getSide() {
        return normalizeSideValue(config.side);
    }

    function getMode() {
        return normalizeModeValue(config.layoutMode);
    }

    function messageShiftValue() {
        return Math.round(clamp(toNumber(config.messageShift, DEFAULTS.messageShift), 0, 256));
    }

    function isCompactLayout() {
        return !!(State.booted && State.active && getMode() === "compact");
    }

    // In vertical docking modes the desktop window is narrower than the
    // original canvas. Hidden DOM overlays (e.g. optional video elements)
    // sized to the original width would otherwise create page scrollbars and
    // shrink the usable viewport. Hide page overflow while the dual view is
    // active and restore the original values when it is switched off.
    function updatePageOverflow() {
        if (typeof document === "undefined" || !document.documentElement) {
            return;
        }
        try {
            if (isCompactLayout() || isWide()) {
                if (!savedPageOverflow) {
                    savedPageOverflow = {
                        html: document.documentElement.style.overflow,
                        body: document.body ? document.body.style.overflow : ""
                    };
                }
                document.documentElement.style.overflow = "hidden";
                if (document.body) {
                    document.body.style.overflow = "hidden";
                }
            } else if (savedPageOverflow) {
                document.documentElement.style.overflow = savedPageOverflow.html;
                if (document.body) {
                    document.body.style.overflow = savedPageOverflow.body;
                }
                savedPageOverflow = null;
            }
        } catch (e) {}
    }

    // ------------------------------------------------------------------------
    // Effective render geometry
    // ------------------------------------------------------------------------

    function isWide() {
        return !!(State.booted && State.active && State.renderActive && getMode() === "dual");
    }

    function isRenderExpanded() {
        if (!State.booted || !State.active) {
            return false;
        }
        var mode = getMode();
        if (mode === "dual") {
            return true;
        }
        if (mode === "compact") {
            return messageShiftValue() > 0;
        }
        return false;
    }

    function isHorizontalSide(side) {
        var s = side || getSide();
        return s === "right" || s === "left";
    }

    function renderWidth() {
        if (State.booted) {
            return isWide() && isHorizontalSide() ? base.width * 2 : base.width;
        }
        return Graphics.width;
    }

    function renderHeight() {
        if (State.booted) {
            if (isCompactLayout()) {
                return base.height + messageShiftValue();
            }
            return isWide() && !isHorizontalSide() ? base.height * 2 : base.height;
        }
        return Graphics.height;
    }

    function leftBoxX() {
        return Math.floor((base.width - base.boxWidth) / 2);
    }

    function topBoxY() {
        return Math.floor((base.height - base.boxHeight) / 2);
    }

    // World-space translation applied to the scene root when the UI pane is
    // docked on the left or top.
    function sceneOffset() {
        var s = getSide();
        if (s === "left") {
            return { x: base.width, y: 0 };
        }
        if (s === "top") {
            return { x: 0, y: base.height };
        }
        return { x: 0, y: 0 };
    }

    // World-space rectangle of the UI pane backdrop.
    function paneWorldRect() {
        var s = getSide();
        if (s === "left" || s === "top") {
            return { x: 0, y: 0, width: base.width, height: base.height };
        }
        if (s === "bottom") {
            return { x: 0, y: base.height, width: base.width, height: base.height };
        }
        return { x: base.width, y: 0, width: base.width, height: base.height };
    }

    // World-space position of the UI layer's box origin.
    function paneLayerWorldPos() {
        var s = getSide();
        var lx = leftBoxX();
        var ty = topBoxY();
        if (s === "left" || s === "top") {
            return { x: lx, y: ty };
        }
        if (s === "bottom") {
            return { x: lx, y: base.height + ty };
        }
        return { x: base.width + lx, y: ty };
    }

    function isPointInUiPane(x, y) {
        var s = getSide();
        if (s === "left") {
            return x < base.width;
        }
        if (s === "top") {
            return y < base.height;
        }
        if (s === "bottom") {
            return y >= base.height;
        }
        return x >= base.width;
    }

    function captureBaseLayout() {
        if (State.booted) {
            return true;
        }
        var w = Graphics.width;
        var h = Graphics.height;
        if (!(w > 0) || !(h > 0)) {
            return false;
        }
        base.width = w;
        base.height = h;
        base.boxWidth = Graphics.boxWidth > 0 ? Graphics.boxWidth : w;
        base.boxHeight = Graphics.boxHeight > 0 ? Graphics.boxHeight : h;
        State.booted = true;
        return true;
    }

    function renderSizeChanged() {
        try {
            if (IS_MZ && Graphics._app && Graphics._app.renderer) {
                Graphics._app.renderer.resize(renderWidth(), renderHeight());
            }
            Graphics._updateAllElements();
        } catch (e) {
            warnOnce("render resize failed", e);
        }
    }

    function getNwWindow() {
        try {
            if (typeof nw !== "undefined" && nw.Window && typeof nw.Window.get === "function") {
                return nw.Window.get();
            }
        } catch (e) {}
        return null;
    }

    function ensureNwResizable() {
        var nwWindow = getNwWindow();
        if (!nwWindow) {
            return;
        }
        try {
            if (typeof nwWindow.setResizable === "function") {
                nwWindow.setResizable(true);
            }
        } catch (e) {}
        try {
            nwWindow.resizable = true;
        } catch (e) {}
    }

    // Distinguish dual mode (fit entire 2x canvas to screen) from compact
    // mode (honour the user-adjustable windowScale, clamped to the screen).
    function fitNwWindow(force) {
        if (!force && !config.autoResizeWindow) {
            return;
        }
        try {
            if (typeof Utils === "undefined" || !Utils.isNwjs || !Utils.isNwjs()) {
                return;
            }
            if (typeof window.resizeBy !== "function" || typeof window.moveBy !== "function") {
                return;
            }
            var mode = getMode();
            if (!State.active || mode === "off") {
                return;
            }
            var rw = renderWidth();
            var rh = renderHeight();
            if (!(rw > 0) || !(rh > 0)) {
                return;
            }
            var screenW = window.screen && window.screen.availWidth ? window.screen.availWidth : window.innerWidth;
            var screenH = window.screen && window.screen.availHeight ? window.screen.availHeight : window.innerHeight;
            var maxW = Math.max(480, screenW - 32);
            var maxH = Math.max(320, screenH - 80);
            var scale;
            if (mode === "compact") {
                scale = clamp(toNumber(config.windowScale, DEFAULTS.windowScale), 0.5, 2.0);
                scale = Math.min(scale, maxW / rw, maxH / rh);
                if (!(scale > 0.25)) {
                    scale = 0.25;
                }
            } else {
                scale = Math.min(1, maxW / rw, maxH / rh);
                if (!(scale > 0.25)) {
                    scale = 0.25;
                }
            }
            // Leave a 2px safety margin so fractional CSS sizes can never
            // introduce window scrollbars in tall (top/bottom) modes.
            var targetW = Math.max(320, Math.floor(rw * scale) - 2);
            var targetH = Math.max(240, Math.floor(rh * scale) - 2);
            var dw = targetW - window.innerWidth;
            var dh = targetH - window.innerHeight;
            if (Math.abs(dw) >= 2 || Math.abs(dh) >= 2) {
                window.moveBy(-Math.round(dw / 2), -Math.round(dh / 2));
                window.resizeBy(dw, dh);
            }
        } catch (e) {
            warnOnce("window fit failed", e);
        }
    }

    // ------------------------------------------------------------------------
    // Graphics hooks: only the actual canvas / renderer is enlarged.
    // Graphics.width / Graphics.height stay at the engine's original values.
    // ------------------------------------------------------------------------

    var _origUpdateRealScale = Graphics._updateRealScale;
    Graphics._updateRealScale = function() {
        if (!isRenderExpanded()) {
            return _origUpdateRealScale.apply(this, arguments);
        }
        var rw = renderWidth();
        var rh = renderHeight();
        if (this._stretchEnabled && rw > 0 && rh > 0) {
            var h;
            var v;
            if (IS_MZ) {
                h = this._stretchWidth() / rw;
                v = this._stretchHeight() / rh;
                this._realScale = Math.min(h, v);
                window.scrollTo(0, 0);
            } else {
                h = window.innerWidth / rw;
                v = window.innerHeight / rh;
                if (h >= 1 && h - 0.01 <= 1) {
                    h = 1;
                }
                if (v >= 1 && v - 0.01 <= 1) {
                    v = 1;
                }
                this._realScale = Math.min(h, v);
            }
        } else {
            this._realScale = IS_MZ ? this._defaultScale : this._scale;
        }
    };

    var _origUpdateCanvas = Graphics._updateCanvas;
    Graphics._updateCanvas = function() {
        if (!isRenderExpanded()) {
            return _origUpdateCanvas.apply(this, arguments);
        }
        this._canvas.width = renderWidth();
        this._canvas.height = renderHeight();
        this._canvas.style.zIndex = 1;
        this._centerElement(this._canvas);
    };

    if (typeof Graphics._updateRenderer === "function") {
        // MV: _updateAllElements resizes the PIXI renderer here.
        var _origUpdateRenderer = Graphics._updateRenderer;
        Graphics._updateRenderer = function() {
            if (!isRenderExpanded()) {
                return _origUpdateRenderer.apply(this, arguments);
            }
            if (this._renderer) {
                this._renderer.resize(renderWidth(), renderHeight());
            }
        };
    }

    if (typeof Graphics._updateUpperCanvas === "function") {
        // MV: this overlay canvas receives mouse / touch events.
        var _origUpdateUpperCanvas = Graphics._updateUpperCanvas;
        Graphics._updateUpperCanvas = function() {
            if (!isRenderExpanded()) {
                return _origUpdateUpperCanvas.apply(this, arguments);
            }
            this._upperCanvas.width = renderWidth();
            this._upperCanvas.height = renderHeight();
            this._upperCanvas.style.zIndex = 3;
            this._centerElement(this._upperCanvas);
        };
    }

    var _origUpdateVideo = Graphics._updateVideo;
    Graphics._updateVideo = function() {
        if (!isRenderExpanded()) {
            return _origUpdateVideo.apply(this, arguments);
        }
        if (IS_MZ) {
            var width = renderWidth() * this._realScale;
            var height = renderHeight() * this._realScale;
            if (typeof Video !== "undefined" && Video.resize) {
                Video.resize(width, height);
            }
        } else if (this._video) {
            this._video.width = renderWidth();
            this._video.height = renderHeight();
            this._video.style.zIndex = 2;
            this._centerElement(this._video);
        }
    };

    var _origIsInsideCanvas = Graphics.isInsideCanvas;
    Graphics.isInsideCanvas = function(x, y) {
        if (!isRenderExpanded()) {
            return _origIsInsideCanvas.apply(this, arguments);
        }
        return x >= 0 && y >= 0 && x < renderWidth() && y < renderHeight();
    };

    // Scene snapshots (menu backgrounds / transitions) must capture the
    // original scene area, not the UI pane. Neutralise the scene offset only
    // while Bitmap.snap renders into its original-sized render texture.
    if (typeof Bitmap.snap === "function") {
        var _origBitmapSnap = Bitmap.snap;
        Bitmap.snap = function(stage) {
            if (!isWide() || !stage || stage !== SceneManager._scene) {
                return _origBitmapSnap.apply(this, arguments);
            }
            var oldX = stage.x;
            var oldY = stage.y;
            var oldFilterArea = stage.filterArea;
            var ownFilterArea = !!stage._dualPaneFilterAreaApplied;
            stage.x = 0;
            stage.y = 0;
            if (ownFilterArea && typeof PIXI !== "undefined" && PIXI.Rectangle) {
                stage.filterArea = new PIXI.Rectangle(0, 0, base.width, base.height);
            }
            try {
                return _origBitmapSnap.apply(this, arguments);
            } finally {
                stage.x = oldX;
                stage.y = oldY;
                stage.filterArea = oldFilterArea;
            }
        };
    }

    // ------------------------------------------------------------------------
    // Scene decoration
    // ------------------------------------------------------------------------

    function applySceneTransform(scene) {
        if (!scene || !State.booted) {
            return;
        }
        if (isWide()) {
            var off = sceneOffset();
            scene.x = off.x;
            scene.y = off.y;
        } else {
            scene.x = 0;
            scene.y = 0;
        }
    }

    function positionWindowLayer(scene) {
        if (!scene || !scene._windowLayer || !State.booted) {
            return;
        }
        if (isWide()) {
            var world = paneLayerWorldPos();
            var off = sceneOffset();
            scene._windowLayer.x = world.x - off.x;
            scene._windowLayer.y = world.y - off.y;
        } else {
            scene._windowLayer.x = leftBoxX();
            scene._windowLayer.y = topBoxY();
        }
    }

    function backdropEnabled() {
        var color = config.backdropColor;
        if (!color || /^(none|off|transparent)$/i.test(color)) {
            return false;
        }
        return config.backdropOpacity > 0;
    }

    function removeBackdrop(scene) {
        if (!scene || !scene._dualPaneBackdrop) {
            return;
        }
        var sprite = scene._dualPaneBackdrop;
        scene._dualPaneBackdrop = null;
        try {
            if (sprite.parent && sprite.parent.removeChild) {
                sprite.parent.removeChild(sprite);
            }
        } catch (e) {}
        try {
            if (sprite.bitmap && typeof sprite.bitmap.destroy === "function") {
                sprite.bitmap.destroy();
            }
        } catch (e) {}
        try {
            if (typeof sprite.destroy === "function") {
                sprite.destroy({ children: true });
            }
        } catch (e) {}
    }

    function backdropGeometry() {
        if (!backdropEnabled()) {
            return null;
        }
        if (isWide()) {
            var pane = paneWorldRect();
            var off = sceneOffset();
            return {
                mode: "dual",
                x: pane.x - off.x,
                y: pane.y - off.y,
                width: base.width,
                height: base.height
            };
        }
        if (isCompactLayout() && messageShiftValue() > 0) {
            // Only the small strip newly added below the original scene.
            return {
                mode: "compact",
                x: 0,
                y: base.height,
                width: base.width,
                height: messageShiftValue()
            };
        }
        return null;
    }

    function positionBackdrop(scene, sprite) {
        if (!scene || !sprite || !State.booted) {
            return;
        }
        var geometry = backdropGeometry();
        if (!geometry) {
            return;
        }
        sprite.x = geometry.x;
        sprite.y = geometry.y;
    }

    function insertBackdrop(scene, sprite) {
        var wl = scene._windowLayer;
        if (
            wl &&
            wl.parent === scene &&
            typeof scene.getChildIndex === "function" &&
            typeof scene.addChildAt === "function"
        ) {
            var wlIndex = scene.getChildIndex(wl);
            var currentIndex = sprite.parent === scene ? scene.getChildIndex(sprite) : -1;
            if (currentIndex === wlIndex - 1) {
                return;
            }
            if (sprite.parent === scene && typeof scene.removeChild === "function") {
                scene.removeChild(sprite);
            }
            // Recompute after removal, then insert directly below WindowLayer.
            scene.addChildAt(sprite, scene.getChildIndex(wl));
            return;
        }
        var alreadyFirst = sprite.parent === scene && scene.getChildIndex && scene.getChildIndex(sprite) === 0;
        if (alreadyFirst) {
            return;
        }
        if (sprite.parent !== scene) {
            scene.addChild(sprite);
        }
        if (typeof scene.setChildIndex === "function") {
            scene.setChildIndex(sprite, 0);
        }
    }

    function ensureBackdrop(scene) {
        if (!scene) {
            return;
        }
        var geometry = backdropGeometry();
        if (!geometry) {
            removeBackdrop(scene);
            return;
        }
        var existing = scene._dualPaneBackdrop;
        if (
            existing &&
            existing._dualPaneColor === config.backdropColor &&
            existing._dualPaneOpacity === config.backdropOpacity &&
            existing._dualPaneBackdropMode === geometry.mode &&
            existing._dualPaneBackdropWidth === geometry.width &&
            existing._dualPaneBackdropHeight === geometry.height &&
            existing.parent === scene
        ) {
            insertBackdrop(scene, existing);
            positionBackdrop(scene, existing);
            return;
        }
        removeBackdrop(scene);
        var bitmap = new Bitmap(geometry.width, geometry.height);
        bitmap.fillAll(config.backdropColor);
        var sprite = new Sprite(bitmap);
        sprite.opacity = config.backdropOpacity;
        sprite._dualPaneColor = config.backdropColor;
        sprite._dualPaneOpacity = config.backdropOpacity;
        sprite._dualPaneBackdropMode = geometry.mode;
        sprite._dualPaneBackdropWidth = geometry.width;
        sprite._dualPaneBackdropHeight = geometry.height;
        scene._dualPaneBackdrop = sprite;
        positionBackdrop(scene, sprite);
        insertBackdrop(scene, sprite);
    }

    function applySceneFilters(scene) {
        if (!scene) {
            return;
        }
        if (isWide() && config.extendSceneFilters) {
            try {
                if (typeof PIXI !== "undefined" && PIXI.Rectangle) {
                    // filterArea is in world coordinates for PIXI v4/v5.
                    scene.filterArea = new PIXI.Rectangle(0, 0, renderWidth(), renderHeight());
                    scene._dualPaneFilterAreaApplied = true;
                }
            } catch (e) {
                warnOnce("scene filter area failed", e);
            }
        } else if (scene._dualPaneFilterAreaApplied) {
            try {
                scene.filterArea = null;
            } catch (e) {}
            scene._dualPaneFilterAreaApplied = false;
        }
    }

    function installMessageShiftHook() {
        if (
            typeof Window_Message === "undefined" ||
            !Window_Message.prototype ||
            typeof Window_Message.prototype.updatePlacement !== "function" ||
            Window_Message.prototype.__dualPanePlacementHooked
        ) {
            return;
        }
        var originalUpdatePlacement = Window_Message.prototype.updatePlacement;
        Window_Message.prototype.updatePlacement = function() {
            var ret = originalUpdatePlacement.apply(this, arguments);
            try {
                if (isCompactLayout()) {
                    var atBottom = this._positionType === 2;
                    if (!atBottom && typeof this._positionType === "undefined") {
                        atBottom = this.y + this.height >= base.height - 2;
                    }
                    if (atBottom) {
                        // original updatePlacement() always computes from the
                        // original box height, so adding the shift is idempotent.
                        this.y += messageShiftValue();
                    }
                }
            } catch (e) {
                warnOnce("message shift placement failed", e);
            }
            return ret;
        };
        Window_Message.prototype.__dualPanePlacementHooked = true;
    }

    installMessageShiftHook();

    function refreshMessageWindows(scene) {
        if (!scene) {
            return;
        }
        var constructors = [];
        if (typeof Window_Message !== "undefined") {
            constructors.push(Window_Message);
        }
        if (typeof Window_NameBox !== "undefined") {
            constructors.push(Window_NameBox);
        }
        if (typeof Window_ChoiceList !== "undefined") {
            constructors.push(Window_ChoiceList);
        }
        if (!constructors.length) {
            return;
        }
        var seen = [];
        var containers = [scene];
        if (scene._windowLayer) {
            containers.push(scene._windowLayer);
        }
        for (var c = 0; c < containers.length; c++) {
            var children = containers[c] && containers[c].children;
            if (!children) {
                continue;
            }
            for (var i = 0; i < children.length; i++) {
                var child = children[i];
                for (var k = 0; k < constructors.length; k++) {
                    if (child instanceof constructors[k]) {
                        if (seen.indexOf(child) < 0) {
                            seen.push(child);
                            try {
                                if (typeof child.updatePlacement === "function") {
                                    child.updatePlacement();
                                }
                            } catch (e) {}
                        }
                        break;
                    }
                }
            }
        }
    }

    function decorateScene(scene) {
        if (!scene || !State.booted) {
            return;
        }
        applySceneTransform(scene);
        positionWindowLayer(scene);
        ensureBackdrop(scene);
        applySceneFilters(scene);
        refreshMessageWindows(scene);
    }

    function installSceneHooks() {
        if (typeof Scene_Base !== "undefined" && Scene_Base.prototype.createWindowLayer) {
            var _origCreateWindowLayer = Scene_Base.prototype.createWindowLayer;
            Scene_Base.prototype.createWindowLayer = function() {
                var ret = _origCreateWindowLayer.apply(this, arguments);
                try {
                    applySceneTransform(this);
                    positionWindowLayer(this);
                } catch (e) {
                    warnOnce("window layer placement failed", e);
                }
                return ret;
            };
        }

        var _origOnSceneCreate = SceneManager.onSceneCreate;
        SceneManager.onSceneCreate = function() {
            var ret = _origOnSceneCreate.apply(this, arguments);
            try {
                decorateScene(this._scene);
            } catch (e) {
                warnOnce("scene create decoration failed", e);
            }
            return ret;
        };

        var _origOnSceneStart = SceneManager.onSceneStart;
        SceneManager.onSceneStart = function() {
            var ret = _origOnSceneStart.apply(this, arguments);
            try {
                decorateScene(this._scene);
            } catch (e) {
                warnOnce("scene start decoration failed", e);
            }
            return ret;
        };
    }

    installSceneHooks();

    // Map touches need special handling:
    //  - touches on the UI pane must not fall through to the map;
    //  - in left/top docking mode, map touches arrive in canvas/world
    //    coordinates, so translate them back to scene-local coordinates.
    if (typeof Scene_Map !== "undefined" && Scene_Map.prototype.processMapTouch) {
        var _origProcessMapTouch = Scene_Map.prototype.processMapTouch;
        Scene_Map.prototype.processMapTouch = function() {
            if (!isWide()) {
                return _origProcessMapTouch.apply(this, arguments);
            }
            try {
                var tx = TouchInput.x;
                var ty = TouchInput.y;
                if (config.avoidMapTouchOnUiPane && isPointInUiPane(tx, ty)) {
                    return;
                }
                var off = sceneOffset();
                if (off.x !== 0 || off.y !== 0) {
                    var oldX = TouchInput._x;
                    var oldY = TouchInput._y;
                    TouchInput._x = oldX - off.x;
                    TouchInput._y = oldY - off.y;
                    try {
                        return _origProcessMapTouch.apply(this, arguments);
                    } finally {
                        TouchInput._x = oldX;
                        TouchInput._y = oldY;
                    }
                }
            } catch (e) {
                warnOnce("map touch translation failed", e);
            }
            return _origProcessMapTouch.apply(this, arguments);
        };
    }

    // ------------------------------------------------------------------------
    // Boot integration
    // ------------------------------------------------------------------------

    function bootActivate() {
        if (!captureBaseLayout()) {
            return;
        }
        State.active = getMode() !== "off";
        State.renderActive = !!State.active;
        ensureNwResizable();
        updatePageOverflow();
        if (State.active) {
            renderSizeChanged();
            if (config.autoResizeWindow) {
                fitNwWindow();
                renderSizeChanged();
            }
        }
        try {
            decorateScene(SceneManager._scene);
        } catch (e) {
            warnOnce("boot decoration failed", e);
        }
        try {
            ensureControls();
            updateControls();
        } catch (e) {
            warnOnce("boot controls failed", e);
        }
    }

    // If a launcher injects this plugin after Scene_Boot has already run,
    // the boot hooks above can no longer fire. Wait until a real game scene
    // exists, then capture the original layout and activate immediately.
    function lateBootTick() {
        if (State.booted) {
            return true;
        }
        try {
            if (typeof Graphics === "undefined" || typeof SceneManager === "undefined") {
                return false;
            }
            if (!(Graphics.width > 0) || !(Graphics.height > 0)) {
                return false;
            }
            var currentScene = SceneManager._scene;
            if (!currentScene) {
                return false;
            }
            if (typeof Scene_Boot !== "undefined" && currentScene instanceof Scene_Boot) {
                return false;
            }
            bootActivate();
            return State.booted;
        } catch (e) {
            warnOnce("late boot failed", e);
            return false;
        }
    }

    if (IS_MZ) {
        if (typeof Scene_Boot !== "undefined" && Scene_Boot.prototype.resizeScreen) {
            var _origResizeScreen = Scene_Boot.prototype.resizeScreen;
            Scene_Boot.prototype.resizeScreen = function() {
                var ret = _origResizeScreen.apply(this, arguments);
                try {
                    bootActivate();
                } catch (e) {
                    warnOnce("boot activation failed", e);
                }
                return ret;
            };
        }
    } else {
        // MV: Graphics is initialized from SceneManager.initGraphics.
        var _origInitGraphics = SceneManager.initGraphics;
        SceneManager.initGraphics = function() {
            var ret = _origInitGraphics.apply(this, arguments);
            try {
                bootActivate();
            } catch (e) {
                warnOnce("boot activation failed", e);
            }
            return ret;
        };
    }

    // ------------------------------------------------------------------------
    // Runtime state / config API
    // ------------------------------------------------------------------------

    function applyActiveState(rebuildBackdrop) {
        if (!State.booted) {
            State.active = getMode() !== "off";
            updateControls();
            return;
        }
        State.active = getMode() !== "off";
        State.renderActive = !!State.active;
        ensureNwResizable();
        updatePageOverflow();
        renderSizeChanged();
        var scene = null;
        try {
            scene = SceneManager._scene;
        } catch (e) {}
        if (scene) {
            if (rebuildBackdrop) {
                removeBackdrop(scene);
            }
            decorateScene(scene);
        }
        if (State.active && config.autoResizeWindow) {
            fitNwWindow();
            renderSizeChanged();
        }
        refreshMessageWindows(scene);
        updateControls();
    }

    function setMode(value) {
        var next = normalizeModeValue(value);
        var previous = getMode();
        if (next !== "off") {
            config.lastLayoutMode = next;
        }
        if (next === previous) {
            config.enabled = next !== "off";
            State.active = config.enabled;
            if (!State.booted) {
                ensureControls();
            }
            updateControls();
            savePreferences();
            return next;
        }
        config.layoutMode = next;
        config.enabled = next !== "off";
        State.active = config.enabled;
        if (State.booted) {
            applyActiveState(true);
        } else {
            ensureControls();
            updateControls();
        }
        savePreferences();
        return next;
    }

    function cycleMode() {
        var order = ["compact", "dual", "off"];
        var index = order.indexOf(getMode());
        return setMode(order[(index + 1) % order.length]);
    }

    function setEnabled(value) {
        var next = !!value;
        if (next) {
            if (getMode() === "off") {
                setMode(config.lastLayoutMode || "compact");
            } else {
                State.active = true;
                config.enabled = true;
                updateControls();
                savePreferences();
            }
        } else if (getMode() !== "off") {
            setMode("off");
        }
        return State.active;
    }

    function toggle() {
        return setEnabled(getMode() === "off");
    }

    function setSide(side) {
        var next = normalizeSideValue(side);
        var changed = next !== getSide();
        config.side = next;
        if (changed && State.booted && getMode() === "dual" && State.active) {
            applyActiveState(false);
        } else {
            updateControls();
        }
        savePreferences();
        return getSide();
    }

    function cycleSide() {
        var order = ["right", "bottom", "left", "top"];
        var idx = order.indexOf(getSide());
        return setSide(order[(idx + 1) % order.length]);
    }

    function setMessageShift(value) {
        var next = Math.round(clamp(toNumber(value, config.messageShift), 0, 256));
        var changed = next !== messageShiftValue();
        config.messageShift = next;
        normalizeConfig(config);
        if (changed && isCompactLayout()) {
            renderSizeChanged();
            if (config.autoResizeWindow) {
                fitNwWindow();
                renderSizeChanged();
            }
            var scene = null;
            try {
                scene = SceneManager._scene;
            } catch (e) {}
            if (scene) {
                removeBackdrop(scene);
                decorateScene(scene);
            }
        }
        updateControls();
        savePreferences();
        return messageShiftValue();
    }

    function adjustMessageShift(delta) {
        return setMessageShift(messageShiftValue() + toNumber(delta, 0));
    }

    function setWindowScale(value) {
        var next = Math.round(clamp(toNumber(value, config.windowScale), 0.5, 2.0) * 100) / 100;
        var changed = next !== config.windowScale;
        config.windowScale = next;
        normalizeConfig(config);
        if (changed && isCompactLayout()) {
            fitNwWindow(true);
            renderSizeChanged();
        }
        updateControls();
        savePreferences();
        return config.windowScale;
    }

    function adjustWindowScale(delta) {
        return setWindowScale(config.windowScale + toNumber(delta, 0));
    }

    function refresh() {
        normalizeConfig(config);
        State.active = getMode() !== "off";
        if (State.booted) {
            applyActiveState(true);
        } else {
            ensureControls();
            updateControls();
        }
        savePreferences();
        return State.active;
    }

    function applyConfig(partial) {
        if (partial && typeof partial === "object") {
            var hadMode = Object.prototype.hasOwnProperty.call(partial, "layoutMode");
            var hadEnabled = Object.prototype.hasOwnProperty.call(partial, "enabled");
            var oldMode = getMode();
            var keys = Object.keys(config);
            for (var i = 0; i < keys.length; i++) {
                var key = keys[i];
                if (Object.prototype.hasOwnProperty.call(partial, key)) {
                    config[key] = partial[key];
                }
            }
            if (hadMode) {
                config.layoutMode = normalizeModeValue(partial.layoutMode);
                if (config.layoutMode !== "off") {
                    config.lastLayoutMode = config.layoutMode;
                }
            } else if (hadEnabled) {
                if (!toBool(partial.enabled, true)) {
                    if (oldMode !== "off") {
                        config.lastLayoutMode = oldMode;
                    }
                    config.layoutMode = "off";
                } else if (normalizeModeValue(config.layoutMode) === "off") {
                    config.layoutMode = normalizeModeValue(config.lastLayoutMode || "compact");
                    if (config.layoutMode === "off") {
                        config.layoutMode = "compact";
                    }
                }
            }
        }
        normalizeConfig(config);
        State.active = getMode() !== "off";
        if (State.booted) {
            applyActiveState(true);
        } else {
            ensureControls();
            updateControls();
        }
        savePreferences();
        return config;
    }

    function resetPreferences() {
        clearSavedPreferences();
        return true;
    }

    function getLayoutInfo() {
        var mode = getMode();
        var wide = isWide();
        var side = getSide();
        var off = wide ? sceneOffset() : { x: 0, y: 0 };
        var world = wide ? paneLayerWorldPos() : { x: leftBoxX(), y: topBoxY() };
        var pane = wide ? paneWorldRect() : { x: 0, y: 0, width: 0, height: 0 };
        return {
            active: !!State.active,
            enabled: getMode() !== "off",
            booted: !!State.booted,
            ready: !!(State.booted && State.active),
            mode: mode,
            layoutMode: mode,
            dualActive: wide,
            compact: isCompactLayout(),
            side: side,
            messageShift: messageShiftValue(),
            bottomBlank: mode === "compact" ? messageShiftValue() : 0,
            messageWindowOffsetY: mode === "compact" ? messageShiftValue() : 0,
            windowScale: config.windowScale,
            baseWidth: base.width,
            baseHeight: base.height,
            boxWidth: base.boxWidth,
            boxHeight: base.boxHeight,
            renderWidth: renderWidth(),
            renderHeight: renderHeight(),
            sceneX: off.x,
            sceneY: off.y,
            windowLayerLocalX: world.x - off.x,
            windowLayerLocalY: world.y - off.y,
            windowLayerWorldX: world.x,
            windowLayerWorldY: world.y,
            paneWorldX: pane.x,
            paneWorldY: pane.y,
            paneWidth: pane.width,
            paneHeight: pane.height
        };
    }

    // ------------------------------------------------------------------------
    // Floating control bar (plain DOM above the canvas)
    // ------------------------------------------------------------------------

    var CONTROLS_CSS = [
        "#dual-pane-ui-controls{position:fixed;left:50%;bottom:0;top:auto;transform:translateX(-50%);z-index:2147483600;display:flex;align-items:flex-end;justify-content:center;font-family:'Microsoft YaHei','Segoe UI',sans-serif;font-size:12px;line-height:1;color:#e8edf5;user-select:none;-webkit-user-select:none;pointer-events:auto}",
        "#dual-pane-ui-controls *{box-sizing:border-box}",
        "#dual-pane-ui-controls .dpui-bar{display:flex;flex-wrap:nowrap;align-items:center;gap:4px;max-width:calc(100vw - 8px);overflow-x:auto;padding:5px 8px 6px;border-radius:8px 8px 0 0;border:1px solid rgba(150,180,220,.45);border-bottom:0;background:rgba(16,19,26,.92);box-shadow:0 -2px 12px rgba(0,0,0,.45)}",
        "#dual-pane-ui-controls .dpui-group{display:flex;align-items:center;gap:4px}",
        "#dual-pane-ui-controls button{appearance:none;-webkit-appearance:none;margin:0;padding:4px 8px;min-width:28px;border-radius:5px;border:1px solid rgba(255,255,255,.2);background:rgba(255,255,255,.08);color:#e8edf5;font:inherit;font-size:12px;line-height:1;cursor:pointer;white-space:nowrap}",
        "#dual-pane-ui-controls button:hover{background:rgba(255,255,255,.18)}",
        "#dual-pane-ui-controls button:active{transform:translateY(1px)}",
        "#dual-pane-ui-controls button:disabled{opacity:.35;cursor:default}",
        "#dual-pane-ui-controls .dpui-toggle{min-width:72px;font-weight:bold}",
        "#dual-pane-ui-controls .dpui-mode{min-width:76px;font-weight:bold}",
        "#dual-pane-ui-controls .dpui-value{min-width:36px;text-align:center;color:#cfe2f7;font-size:11px;padding:0 1px}",
        "#dual-pane-ui-controls .dpui-slider{width:104px;height:16px;margin:0;padding:0;cursor:pointer;accent-color:#7cc6ff}",
        "#dual-pane-ui-controls .dpui-slider:disabled{opacity:.35;cursor:default}",
        "#dual-pane-ui-controls .dpui-on{background:#276a46;border-color:#79d2a1;color:#f2fff8}",
        "#dual-pane-ui-controls .dpui-off{background:rgba(255,255,255,.06);color:#b8c3d2}",
        "#dual-pane-ui-controls .dpui-side-active{background:#2d6b99;border-color:#7cc6ff;color:#fff}",
        "#dual-pane-ui-controls .dpui-label{padding:0 2px;color:#9fb3cc;font-size:11px;letter-spacing:.5px}",
        "#dual-pane-ui-controls .dpui-collapse{padding:4px 6px;min-width:24px}",
        "#dual-pane-ui-controls [data-act='expand']{display:none;min-width:64px;padding:3px 16px 2px;border-radius:7px 7px 0 0;border:1px solid rgba(150,180,220,.35);border-bottom:0;background:rgba(16,19,26,.55);color:rgba(232,237,245,.82);font-size:10px;letter-spacing:1px;box-shadow:0 -1px 6px rgba(0,0,0,.3);opacity:.65;transition:opacity .15s,background .15s}",
        "#dual-pane-ui-controls [data-act='expand']:hover{opacity:1;background:rgba(16,19,26,.88)}",
        "#dual-pane-ui-controls.collapsed .dpui-bar{display:none}",
        "#dual-pane-ui-controls.collapsed [data-act='expand']{display:inline-flex;align-items:center;justify-content:center}"
    ].join("");

    var CONTROLS_HTML = [
        "<div class=\"dpui-bar\">",
        "<button type=\"button\" class=\"dpui-toggle\" data-act=\"toggle\" title=\"布局开 / 关（F9）\">布局：关</button>",
        "<button type=\"button\" class=\"dpui-mode\" data-act=\"mode\" title=\"切换模式：下移消息窗 / 双区 / 原版（F10）\">模式：下移</button>",
        "<span class=\"dpui-group\" data-group=\"compact\">",
        "<span class=\"dpui-label\">底部空白</span>",
        "<input type=\"range\" class=\"dpui-slider\" data-role=\"shift-slider\" min=\"0\" max=\"256\" step=\"4\" value=\"180\" title=\"拖动调整底部空白高度（消息窗下移量）\">",
        "<span class=\"dpui-value\" data-role=\"shift-value\">180px</span>",
        "<span class=\"dpui-label\">窗口</span>",
        "<button type=\"button\" data-act=\"window-minus\" title=\"游戏窗口缩小 10%\">−</button>",
        "<span class=\"dpui-value\" data-role=\"window-value\">100%</span>",
        "<button type=\"button\" data-act=\"window-plus\" title=\"游戏窗口放大 10%\">+</button>",
        "</span>",
        "<span class=\"dpui-group\" data-group=\"dual\">",
        "<span class=\"dpui-label\">UI</span>",
        "<button type=\"button\" data-side=\"left\" title=\"把原 UI 放到左侧（Alt+←）\">左</button>",
        "<button type=\"button\" data-side=\"top\" title=\"把原 UI 放到上方（Alt+↑）\">上</button>",
        "<button type=\"button\" data-side=\"right\" title=\"把原 UI 放到右侧（Alt+→）\">右</button>",
        "<button type=\"button\" data-side=\"bottom\" title=\"把原 UI 放到下方（Alt+↓）\">下</button>",
        "</span>",
        "<button type=\"button\" class=\"dpui-collapse\" data-act=\"collapse\" title=\"收起控制条（F8）\">—</button>",
        "</div>",
        "<button type=\"button\" data-act=\"expand\" title=\"展开控制条（悬停或点击 / F8）\">···</button>"
    ].join("");

    function ensureControls() {
        if (!config.showControls) {
            if (controls && controls.root) {
                controls.root.style.display = "none";
            }
            return;
        }
        if (typeof document === "undefined" || !document.body) {
            return;
        }
        if (controls && controls.root && controls.root.parentNode) {
            updateControls();
            return;
        }
        var style = document.getElementById(CONTROLS_ID + "-style");
        if (!style) {
            style = document.createElement("style");
            style.id = CONTROLS_ID + "-style";
            style.type = "text/css";
            style.appendChild(document.createTextNode(CONTROLS_CSS));
            (document.head || document.body).appendChild(style);
        }
        var root = document.createElement("div");
        root.id = CONTROLS_ID;
        root.setAttribute("role", "toolbar");
        root.setAttribute("aria-label", "布局控制（下移消息窗 / 双区 / 原版）");
        root.innerHTML = CONTROLS_HTML;
        document.body.appendChild(root);

        var sideBtns = [];
        var nodes = root.querySelectorAll("[data-side]");
        for (var i = 0; i < nodes.length; i++) {
            sideBtns.push(nodes[i]);
        }
        controls = {
            root: root,
            toggleBtn: root.querySelector("[data-act='toggle']"),
            modeBtn: root.querySelector("[data-act='mode']"),
            collapseBtn: root.querySelector("[data-act='collapse']"),
            expandBtn: root.querySelector("[data-act='expand']"),
            sideBtns: sideBtns,
            compactGroup: root.querySelector("[data-group='compact']"),
            dualGroup: root.querySelector("[data-group='dual']"),
            shiftSlider: root.querySelector("[data-role='shift-slider']"),
            windowMinusBtn: root.querySelector("[data-act='window-minus']"),
            windowPlusBtn: root.querySelector("[data-act='window-plus']"),
            shiftValueEl: root.querySelector("[data-role='shift-value']"),
            windowValueEl: root.querySelector("[data-role='window-value']")
        };

        // Keep panel clicks away from the game's document-level touch/mouse
        // handlers, and stop Space/Enter on focused buttons from reaching the
        // game's keyboard handler.
        var blockEvents = [
            "mousedown", "mouseup", "click", "dblclick",
            "pointerdown", "pointerup", "pointermove",
            "touchstart", "touchend", "wheel", "contextmenu"
        ];
        var stop = function(event) {
            event.stopPropagation();
        };
        for (var b = 0; b < blockEvents.length; b++) {
            root.addEventListener(blockEvents[b], stop, false);
        }
        root.addEventListener("keydown", function(event) {
            event.stopPropagation();
        }, false);

        controls.toggleBtn.addEventListener("click", function(event) {
            event.preventDefault();
            toggle();
        });
        if (controls.modeBtn) {
            controls.modeBtn.addEventListener("click", function(event) {
                event.preventDefault();
                cycleMode();
            });
        }
        if (controls.shiftSlider) {
            controls.shiftSlider.addEventListener("input", function(event) {
                event.preventDefault();
                setMessageShift(this.value);
            });
        }
        if (controls.windowMinusBtn) {
            controls.windowMinusBtn.addEventListener("click", function(event) {
                event.preventDefault();
                adjustWindowScale(-0.1);
            });
        }
        if (controls.windowPlusBtn) {
            controls.windowPlusBtn.addEventListener("click", function(event) {
                event.preventDefault();
                adjustWindowScale(0.1);
            });
        }
        controls.collapseBtn.addEventListener("click", function(event) {
            event.preventDefault();
            clearTimeout(controlsHideTimer);
            controlsHovered = false;
            setControlsCollapsed(true);
        });
        controls.expandBtn.addEventListener("click", function(event) {
            event.preventDefault();
            clearTimeout(controlsHideTimer);
            setControlsCollapsed(false);
        });
        var cancelAutoHide = function() {
            if (controlsHideTimer) {
                clearTimeout(controlsHideTimer);
                controlsHideTimer = null;
            }
        };
        var scheduleAutoHide = function() {
            cancelAutoHide();
            controlsHideTimer = setTimeout(function() {
                controlsHideTimer = null;
                if (!controlsHovered && !controlsDragging) {
                    setControlsCollapsed(true);
                }
            }, 300);
        };
        root.addEventListener("mouseenter", function() {
            controlsHovered = true;
            cancelAutoHide();
            if (controlsCollapsed) {
                setControlsCollapsed(false);
            }
        }, false);
        root.addEventListener("mouseleave", function() {
            controlsHovered = false;
            scheduleAutoHide();
        }, false);
        root.addEventListener("mousedown", function() {
            controlsDragging = true;
            cancelAutoHide();
        }, false);
        window.addEventListener("mouseup", function() {
            if (controlsDragging) {
                controlsDragging = false;
                if (!controlsHovered) {
                    scheduleAutoHide();
                }
            }
        }, false);
        // Auto-expand when pointer hovers near the bottom center edge.
        document.addEventListener("mousemove", function(event) {
            if (!config.showControls || controlsDragging) {
                return;
            }
            var vh = window.innerHeight || document.documentElement.clientHeight || 0;
            var vw = window.innerWidth || document.documentElement.clientWidth || 0;
            var nearBottom = vh > 0 && event.clientY >= vh - 26;
            var nearCenter = vw <= 0 || Math.abs(event.clientX - vw / 2) <= Math.max(220, vw * 0.35);
            if (nearBottom && nearCenter) {
                cancelAutoHide();
                if (controlsCollapsed) {
                    setControlsCollapsed(false);
                }
            } else if (!controlsHovered && !controlsCollapsed && vh > 0 && event.clientY < vh - 64) {
                if (!controlsHideTimer) {
                    scheduleAutoHide();
                }
            }
        }, false);
        for (var k = 0; k < controls.sideBtns.length; k++) {
            controls.sideBtns[k].addEventListener("click", function(event) {
                event.preventDefault();
                var side = this.getAttribute("data-side");
                if (getSide() !== side) {
                    setSide(side);
                }
                if (getMode() !== "dual") {
                    setMode("dual");
                } else if (!State.active) {
                    setEnabled(true);
                }
            });
        }
        updateControls();
    }

    function updateControls() {
        if (!controls || !controls.root) {
            return;
        }
        controls.root.style.display = config.showControls ? "" : "none";
        if (!config.showControls) {
            return;
        }
        var mode = getMode();
        var active = State.active && mode !== "off";
        if (active) {
            controls.toggleBtn.textContent = "布局：开";
            controls.toggleBtn.classList.add("dpui-on");
            controls.toggleBtn.classList.remove("dpui-off");
        } else {
            controls.toggleBtn.textContent = "布局：关";
            controls.toggleBtn.classList.remove("dpui-on");
            controls.toggleBtn.classList.add("dpui-off");
        }
        if (controls.modeBtn) {
            controls.modeBtn.textContent = "模式：" + (MODE_LABELS[mode] || MODE_LABELS.compact);
        }
        if (controls.compactGroup) {
            controls.compactGroup.style.display = mode === "compact" ? "flex" : "none";
        }
        if (controls.dualGroup) {
            controls.dualGroup.style.display = mode === "dual" ? "flex" : "none";
        }
        var shift = messageShiftValue();
        if (controls.shiftValueEl) {
            controls.shiftValueEl.textContent = shift + "px";
        }
        if (controls.windowValueEl) {
            controls.windowValueEl.textContent = Math.round(config.windowScale * 100) + "%";
        }
        if (controls.shiftSlider) {
            controls.shiftSlider.value = String(shift);
            controls.shiftSlider.disabled = mode !== "compact";
        }
        if (controls.windowMinusBtn) {
            controls.windowMinusBtn.disabled = config.windowScale <= 0.5 + 1e-9;
        }
        if (controls.windowPlusBtn) {
            controls.windowPlusBtn.disabled = config.windowScale >= 2.0 - 1e-9;
        }
        var side = getSide();
        for (var i = 0; i < controls.sideBtns.length; i++) {
            var btn = controls.sideBtns[i];
            if (btn.getAttribute("data-side") === side) {
                btn.classList.add("dpui-side-active");
            } else {
                btn.classList.remove("dpui-side-active");
            }
        }
        if (controlsCollapsed) {
            controls.root.classList.add("collapsed");
        } else {
            controls.root.classList.remove("collapsed");
        }
    }

    function setControlsCollapsed(value) {
        controlsCollapsed = !!value;
        if (controlsCollapsed) {
            ensureControls();
        }
        updateControls();
        return controlsCollapsed;
    }

    function toggleControls() {
        if (!config.showControls) {
            return controlsCollapsed;
        }
        return setControlsCollapsed(!controlsCollapsed);
    }

    var API = {
        version: VERSION,
        config: config,
        isEnabled: function() {
            return State.active;
        },
        setEnabled: setEnabled,
        toggle: toggle,
        getMode: getMode,
        setMode: setMode,
        cycleMode: cycleMode,
        getMessageShift: messageShiftValue,
        setMessageShift: setMessageShift,
        adjustMessageShift: adjustMessageShift,
        getBottomBlank: messageShiftValue,
        setBottomBlank: setMessageShift,
        getWindowScale: function() {
            return config.windowScale;
        },
        setWindowScale: setWindowScale,
        adjustWindowScale: adjustWindowScale,
        modeLabel: function() {
            return MODE_LABELS[getMode()] || MODE_LABELS.compact;
        },
        getSide: getSide,
        setSide: setSide,
        cycleSide: cycleSide,
        refresh: refresh,
        applyConfig: applyConfig,
        resetPreferences: resetPreferences,
        setControlsCollapsed: setControlsCollapsed,
        toggleControls: toggleControls,
        layout: getLayoutInfo
    };
    window.DualPaneUI = API;

    // ------------------------------------------------------------------------
    // Hotkeys
    // ------------------------------------------------------------------------

    function isEditableTarget(target) {
        if (!target || !target.tagName) {
            return false;
        }
        var tag = String(target.tagName).toUpperCase();
        return tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT" || target.isContentEditable === true;
    }

    function parseHotkey(spec) {
        if (!spec) {
            return null;
        }
        var cleaned = String(spec).trim();
        if (!cleaned || /^(none|off|disabled)$/i.test(cleaned)) {
            return null;
        }
        var parts = cleaned.split("+");
        var key = parts.pop();
        var mods = {
            ctrl: false,
            alt: false,
            shift: false,
            meta: false
        };
        for (var i = 0; i < parts.length; i++) {
            var p = parts[i].trim().toLowerCase();
            if (p === "ctrl" || p === "control") {
                mods.ctrl = true;
            } else if (p === "alt" || p === "option") {
                mods.alt = true;
            } else if (p === "shift") {
                mods.shift = true;
            } else if (p === "meta" || p === "cmd" || p === "command") {
                mods.meta = true;
            }
        }
        return {
            key: key.trim(),
            mods: mods
        };
    }

    function hotkeyMatches(event, hotkey) {
        if (!hotkey || !event) {
            return false;
        }
        var mods = hotkey.mods;
        if (
            !!event.ctrlKey !== mods.ctrl ||
            !!event.altKey !== mods.alt ||
            !!event.shiftKey !== mods.shift ||
            !!event.metaKey !== mods.meta
        ) {
            return false;
        }
        var target = hotkey.key;
        var key = String(event.key || "");
        var code = String(event.code || "");
        if (target.length === 1) {
            return key.toLowerCase() === target.toLowerCase() || code === "Key" + target.toUpperCase();
        }
        if (/^space(bar)?$/i.test(target)) {
            return key === " " || key === "Spacebar" || code === "Space";
        }
        if (/^esc(ape)?$/i.test(target)) {
            return key === "Escape" || code === "Escape";
        }
        return key.toLowerCase() === target.toLowerCase() || code.toLowerCase() === target.toLowerCase();
    }

    function arrowDockSide(event) {
        if (!config.arrowKeys || !event.altKey || event.ctrlKey || event.metaKey) {
            return "";
        }
        var key = String(event.key || "");
        var code = String(event.code || "");
        if (key === "ArrowLeft" || code === "ArrowLeft") { return "left"; }
        if (key === "ArrowRight" || code === "ArrowRight") { return "right"; }
        if (key === "ArrowUp" || code === "ArrowUp") { return "top"; }
        if (key === "ArrowDown" || code === "ArrowDown") { return "bottom"; }
        return "";
    }

    function swallowEvent(event) {
        event.preventDefault();
        if (typeof event.stopPropagation === "function") {
            event.stopPropagation();
        }
        if (typeof event.stopImmediatePropagation === "function") {
            event.stopImmediatePropagation();
        }
    }

    function onKeyDown(event) {
        if (!event || event.repeat || event.isComposing || isEditableTarget(event.target)) {
            return;
        }
        var dockSide = arrowDockSide(event);
        if (dockSide) {
            swallowEvent(event);
            if (getSide() !== dockSide) {
                setSide(dockSide);
            }
            if (getMode() !== "dual") {
                setMode("dual");
            } else if (!State.active) {
                setEnabled(true);
            }
            return;
        }
        if (hotkeyMatches(event, parseHotkey(config.modeKey))) {
            swallowEvent(event);
            cycleMode();
            return;
        }
        if (hotkeyMatches(event, parseHotkey(config.toggleKey))) {
            swallowEvent(event);
            toggle();
            return;
        }
        if (hotkeyMatches(event, parseHotkey(config.panelKey))) {
            swallowEvent(event);
            toggleControls();
        }
    }

    try {
        window.addEventListener("keydown", onKeyDown, true);
    } catch (e) {
        warnOnce("hotkey registration failed", e);
    }

    // ------------------------------------------------------------------------
    // Plugin commands
    // ------------------------------------------------------------------------

    if (typeof PluginManager.registerCommand === "function") {
        try {
            PluginManager.registerCommand(PLUGIN_NAME, "toggle", function() {
                API.toggle();
            });
            PluginManager.registerCommand(PLUGIN_NAME, "enable", function() {
                API.setEnabled(true);
            });
            PluginManager.registerCommand(PLUGIN_NAME, "disable", function() {
                API.setEnabled(false);
            });
            PluginManager.registerCommand(PLUGIN_NAME, "refresh", function() {
                API.refresh();
            });
            PluginManager.registerCommand(PLUGIN_NAME, "controls", function() {
                API.toggleControls();
            });
            PluginManager.registerCommand(PLUGIN_NAME, "mode", function(args) {
                var mode = args && (args.mode || args[0]);
                if (mode) {
                    API.setMode(mode);
                }
            });
            PluginManager.registerCommand(PLUGIN_NAME, "cycleMode", function() {
                API.cycleMode();
            });
            PluginManager.registerCommand(PLUGIN_NAME, "messageShift", function(args) {
                var value = args && (args.value !== undefined ? args.value : args[0]);
                if (value !== undefined) {
                    API.setMessageShift(value);
                }
            });
            PluginManager.registerCommand(PLUGIN_NAME, "side", function(args) {
                var side = args && (args.side || args.direction || args[0]);
                if (side) {
                    API.setSide(side);
                }
            });
        } catch (e) {
            warnOnce("registerCommand failed", e);
        }
    }

    if (
        typeof Game_Interpreter !== "undefined" &&
        typeof Game_Interpreter.prototype.pluginCommand === "function"
    ) {
        var _origPluginCommand = Game_Interpreter.prototype.pluginCommand;
        Game_Interpreter.prototype.pluginCommand = function(command, args) {
            if (command === PLUGIN_NAME || command === "DualPaneUI") {
                var sub = String((args && args[0]) || "toggle").toLowerCase();
                if (sub === "on" || sub === "enable") {
                    API.setEnabled(true);
                } else if (sub === "off" || sub === "disable") {
                    API.setEnabled(false);
                } else if (sub === "refresh") {
                    API.refresh();
                } else if ((sub === "mode" || sub === "layoutmode") && args && args[1]) {
                    API.setMode(args[1]);
                } else if (sub === "cyclemode") {
                    API.cycleMode();
                } else if (sub === "shift" && args && args[1] !== undefined) {
                    API.setMessageShift(args[1]);
                } else if (sub === "side" && args && args[1]) {
                    API.setSide(args[1]);
                } else if (sub === "controls") {
                    API.toggleControls();
                } else if (sub === "status") {
                    try {
                        console.log("[DualPaneUI] enabled=" + API.isEnabled() + " mode=" + API.getMode() +
                            " side=" + API.getSide() + " shift=" + API.getMessageShift() +
                            " windowScale=" + API.getWindowScale());
                    } catch (e) {}
                } else {
                    API.toggle();
                }
                return;
            }
            return _origPluginCommand.apply(this, arguments);
        };
    }

    try {
        ensureControls();
        updateControls();
    } catch (e) {
        warnOnce("initial controls failed", e);
    }

    try {
        console.log("[DualPaneUI] v" + VERSION + " loaded (" + (IS_MZ ? "MZ" : "MV") +
            ", mode=" + getMode() + ", side=" + getSide() + ", shift=" + messageShiftValue() +
            ", windowScale=" + config.windowScale + ")");
    } catch (e) {}

    try {
        if (!lateBootTick() && typeof setInterval === "function") {
            var lateBootTimer = setInterval(function() {
                if (lateBootTick()) {
                    clearInterval(lateBootTimer);
                }
            }, 150);
        }
    } catch (e) {
        warnOnce("late boot scheduling failed", e);
    }
})();
