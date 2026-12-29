// Expert views, switchable: hex map (576 cells), block matrix, timeline, network, radar, galaxy,
// cockpit and data flow.
// Basalt's experts have no names; all views but the hex map group the cells into 18 equal blocks.
// Activity is relative to the busiest block, colour violet = mostly VRAM, cyan = mostly off the GPU.
import QtQuick

Item {
    id: page
    property var map: ({})        // {tier: [], routed: [], recent: [], per: n}
    property var share: ({})      // {vram, pcie, cpu} of the last request, 0..1
    property var capacity: ({})   // Strata: {slots, experts, mib}; it reports no live map
    property var link: ({})       // PCIe / OCuLink: {gen, width, max, rx, tx} in MB/s; empty without an NVIDIA GPU
    property var traffic: []      // rx + tx of the last samples, for the curve in the data flow view
    onLinkChanged: {
        if (link.rx === undefined || link.rx === null) return
        traffic = traffic.concat([link.rx + link.tx]).slice(-60)
    }
    property string engineTitle: "Basalt"
    readonly property bool onlyCapacity: !(map.tier && map.tier.length) && !!capacity.experts
    readonly property color muted: "#8A97BD"
    readonly property color violet: "#8B5CF6"
    readonly property color cyan: "#22D3EE"
    readonly property int blocks: 18
    readonly property int keep: 90
    property int view: 0              // 0 hex map, 1 matrix, 2 timeline, 3 network, 4 radar, 5 galaxy, 6 cockpit, 7 data flow
    property bool busy: false          // the newest sample had lookups
    property real phase: 0             // animation clock in seconds
    property var history: []          // one entry per sample: lookups per block
    property bool compact: false      // tile in the desktop window: one header line instead of the big figure
    property int tick: 50             // animation interval in ms
    property var feed: null            // live data from outside
    property var hardware: ({})       // {gpu, igpu, cpu}: names of this PC's hardware
    function take() {
        if (!feed) return
        hardware = feed.hardware || ({})
        capacity = feed.capacity || ({})
        share = feed.share || ({})
        link = feed.link || ({})
        map = feed.map || ({})
    }
    onFeedChanged: take()
    readonly property int top_: compact ? 36 : 146
    property var latest: []           // last sample with lookups
    property var onGpu: []            // per block: share served from VRAM, 0..1
    readonly property bool hasMap: !!(map.tier && map.tier.length)
    // some models report only the tier shares, no map of single experts
    readonly property bool sharesOnly: !hasMap && share.vram !== undefined
    readonly property string noMap: sharesOnly
        ? "Für dieses Modell meldet " + engineTitle + " keine Experten-Karte. Die Anteile zeigen Datenfluss und Cockpit."
        : "Noch keine Experten-Daten vom " + engineTitle + "-Server"

    function block(i, n) { return Math.min(blocks - 1, Math.floor(i * blocks / n)) }
    function name(b) { return "B" + (b < 9 ? "0" : "") + (b + 1) }
    function sample() {
        if (!(map.tier && map.tier.length)) { history = []; latest = []; onGpu = []; busy = false; return }
        var tier = map.tier, routed = map.routed || [], n = tier.length
        var sum = [], vram = [], cells = [], gpuCells = []
        for (var b = 0; b < blocks; b++) { sum.push(0); vram.push(0); cells.push(0); gpuCells.push(0) }
        for (var i = 0; i < n; i++) {
            var k = block(i, n), v = routed[i] || 0
            sum[k] += v; cells[k] += 1
            if (tier[i] === 0) { vram[k] += v; gpuCells[k] += 1 }
        }
        history = history.concat([sum]).slice(-keep)
        busy = sum.some(function(v) { return v > 0 })
        if (busy) {
            latest = sum
            onGpu = sum.map(function(v, k) { return v > 0 ? vram[k] / v : gpuCells[k] / Math.max(1, cells[k]) })
        }
    }

    function percent(v) { return v === undefined || v === null ? "–" : (v * 100).toFixed(1).replace(".", ",") + " %" }

    Rectangle {
        anchors.fill: parent; radius: 12; border.color: "#22305A"
        gradient: Gradient {
            GradientStop { position: 0; color: "#0E182E" }
            GradientStop { position: 1; color: "#14244A" }
        }
    }
    Text { x: 20; y: 14; color: page.muted; font.pixelSize: 12; font.letterSpacing: 1.5
           text: page.compact ? "EXPERTEN  ·  " + page.percent(page.share.vram) + " VRAM" : "EXPERTEN  ·  letzte Anfrage" }
    Text { id: big; visible: !page.compact; x: 18; y: 34; text: page.percent(page.share.vram); color: "#E8EFFB"
           font.pixelSize: 62; font.bold: true }
    Text { visible: !page.compact; anchors.left: big.right; anchors.leftMargin: 12; anchors.baseline: big.baseline; text: "⬢ VRAM"
           color: page.muted; font.pixelSize: 16 }
    Row {
        visible: !page.compact; x: 20; y: 112; spacing: 24
        Text { text: "<font color='#9F86E0'>⬢</font> Über PCIe  <b>" + page.percent(page.share.pcie) + "</b>"
               textFormat: Text.StyledText; color: page.muted; font.pixelSize: 13 }
        Text { text: "⬡ CPU  <b>" + page.percent(page.share.cpu) + "</b>"
               textFormat: Text.StyledText; color: page.muted; font.pixelSize: 13 }
    }

    Canvas {
        id: cells
        x: 20; y: page.top_; visible: page.view === 0; width: parent.width - 40; height: Math.min(parent.height - page.top_ - 38, width * 0.56)
        property var heat: []
        onWidthChanged: requestPaint()
        onHeightChanged: requestPaint()

        // GUI colours: navy, blue, violet, cyan
        readonly property var scale_: [[0, [30, 45, 84]], [0.30, [35, 66, 130]], [0.48, [59, 110, 220]],
                                       [0.64, [120, 92, 246]], [0.82, [60, 190, 240]], [1, [215, 250, 255]]]
        function colour(t, alpha) {
            var i = 1
            while (i < scale_.length - 1 && scale_[i][0] < t) i++
            var a = scale_[i - 1], b = scale_[i], k = Math.max(0, Math.min(1, (t - a[0]) / (b[0] - a[0])))
            var c = [0, 1, 2].map(function(n) { return Math.round(a[1][n] + (b[1][n] - a[1][n]) * k) })
            return "rgba(" + c[0] + "," + c[1] + "," + c[2] + "," + alpha + ")"
        }
        function hex(ctx, x, y, r) {
            ctx.beginPath()
            for (var k = 0; k < 6; k++) {
                var a = Math.PI / 3 * k - Math.PI / 2
                if (k === 0) ctx.moveTo(x + Math.cos(a) * r, y + Math.sin(a) * r)
                else ctx.lineTo(x + Math.cos(a) * r, y + Math.sin(a) * r)
            }
            ctx.closePath()
        }
        // heat rises at once and cools slowly; without any lookups the last picture stays
        function feed() {
            var routed = page.map.routed || []
            if (!routed.some(function(v) { return v > 0 })) { requestPaint(); return }
            var sorted = routed.slice().sort(function(a, b) { return a - b })
            var base = sorted[Math.floor(sorted.length * 0.3)]
            var span = Math.max(1, sorted[Math.floor(sorted.length * 0.97)] - base)
            var old = heat
            heat = routed.map(function(v, i) {
                var t = Math.max(0, Math.min(1, (v - base) / span)), h = old[i] || 0
                return t > h ? t : h + (t - h) * 0.5
            })
            requestPaint()
        }
        onPaint: {
            var ctx = getContext("2d"); ctx.reset()
            var tier = page.map.tier || []
            if (page.onlyCapacity) {          // one block of lit cells: how much fits, not which experts
                var lit = Math.round(576 * page.capacity.slots / page.capacity.experts)
                var w = width / 32.5, rad = Math.min(w / 1.732, height / 27.5)
                for (var n = 0; n < 576; n++) {
                    var line = Math.floor(n / 32), c = n % 32
                    hex(ctx, rad * 0.866 + c * rad * 1.732 + (line % 2 ? rad * 0.866 : 0), rad + line * rad * 1.5, rad * 0.9)
                    ctx.fillStyle = n < lit ? colour(0.5, 1) : colour(0, 1)
                    ctx.fill()
                }
                return
            }
            if (!tier.length) {
                ctx.fillStyle = "#8696B3"; ctx.fillText(page.noMap, 0, 20, width)
                return
            }
            var cols = 32, rows = Math.ceil(tier.length / cols)
            var r = Math.min(width / (cols + 0.5) / 1.732, height / (rows * 1.5 + 0.5))
            var sx = r * 1.732, sy = r * 1.5
            for (var i = 0; i < tier.length; i++) {
                var row = Math.floor(i / cols), col = i % cols
                var x = sx / 2 + col * sx + (row % 2 ? sx / 2 : 0), y = r + row * sy, h = heat[i] || 0
                if (h > 0.6) { hex(ctx, x, y, r * 1.55); ctx.fillStyle = colour(0.86, (h - 0.6) * 0.45); ctx.fill() }
                hex(ctx, x, y, r * 0.9)
                ctx.fillStyle = tier[i] >= 2 && h < 0.3 ? "#0E182E" : tier[i] === 1 && h < 0.3 ? "#3B3357"
                                                                     : colour(0.12 + 0.82 * h, 1)
                ctx.fill()
                if (tier[i] >= 2) { ctx.strokeStyle = "#7C879B"; ctx.lineWidth = 1; ctx.stroke() }
            }
        }
    }
    onMapChanged: { sample(); cells.feed() }
    onCapacityChanged: cells.requestPaint()
    Text { x: 20; anchors.top: cells.bottom; anchors.topMargin: 10; color: page.muted; font.pixelSize: 12
           visible: page.view === 0 && (page.hasMap || page.onlyCapacity)
           width: page.width - 40; wrapMode: Text.WordWrap
           text: page.onlyCapacity
                 ? page.capacity.slots + " von " + page.capacity.experts + " Experten passen in den VRAM ("
                   + page.capacity.mib + " MiB)  ·  Fläche zeigt den Anteil, nicht welche"
                 : (page.map.per ? page.map.per + " Experten je Zelle  ·  " : "")
                   + "Leuchten: stärker genutzt als üblich  ·  Umriss: auf der CPU" }

    // ---------------------------------------------------------------- matrix
    Grid {
        id: matrix
        visible: page.view === 1 && page.hasMap
        x: 20; y: page.top_; columns: 6; spacing: 8
        readonly property real tileW: (page.width - 40 - 5 * spacing) / 6
        readonly property real tileH: Math.max(80, Math.min(150, (page.height - page.top_ - 68) / 3 - spacing))
        readonly property real top_: Math.max(1, Math.max.apply(null, page.latest.concat([0])))
        Repeater {
            model: page.blocks
            Rectangle {
                id: tile
                readonly property real level: (page.latest[index] || 0) / matrix.top_
                readonly property color accent: (page.onGpu[index] || 0) >= 0.5 ? page.violet : page.cyan
                readonly property var trail: page.history.slice(-20).map(function(s) { return s[index] })
                readonly property real trailTop: Math.max(1, Math.max.apply(null, trail.concat([0])))
                width: matrix.tileW; height: matrix.tileH; radius: 10
                color: Qt.rgba(accent.r, accent.g, accent.b, 0.06 + 0.16 * level)
                border.color: level > 0.75 ? accent : "#2A3D6B"; border.width: level > 0.75 ? 2 : 1
                Text { x: 9; y: 7; text: page.name(index); color: "#E8EFFB"; font.bold: true; font.pixelSize: 14 }
                Text { x: 9; y: 27; text: Math.round(tile.level * 100) + " %"; color: tile.accent; font.pixelSize: 13 }
                Text { x: 9; y: 44; width: parent.width - 12; elide: Text.ElideRight
                       text: Math.round((page.onGpu[index] || 0) * 100) + " % VRAM"
                       color: page.muted; font.pixelSize: 10 }
                Row {
                    id: spark
                    x: 9; anchors.bottom: parent.bottom; anchors.bottomMargin: 7
                    width: parent.width - 18; height: Math.max(12, parent.height - 68); spacing: 1
                    Repeater {
                        model: tile.trail
                        Rectangle {
                            width: (spark.width - 19) / 20; radius: 1; color: tile.accent; opacity: 0.85
                            height: Math.max(1, spark.height * modelData / tile.trailTop)
                            y: spark.height - height
                        }
                    }
                }
            }
        }
    }

    // ---------------------------------------------------------------- timeline
    Canvas {
        id: timeline
        visible: page.view === 2 && page.hasMap
        x: 20; y: page.top_; width: page.width - 40; height: Math.max(100, page.height - page.top_ - 68)
        onVisibleChanged: requestPaint()
        onWidthChanged: requestPaint()
        onHeightChanged: requestPaint()
        Connections { target: page; function onHistoryChanged() { if (timeline.visible) timeline.requestPaint() } }
        onPaint: {
            var ctx = getContext("2d"); ctx.reset()
            var left = 36, rowH = (height - 18) / page.blocks, step = (width - left) / page.keep
            var top = 1
            page.history.forEach(function(s) { s.forEach(function(v) { top = Math.max(top, v) }) })
            ctx.font = "11px 'Segoe UI'"
            for (var b = 0; b < page.blocks; b++) {
                var y = b * rowH
                ctx.fillStyle = "#8A97BD"; ctx.fillText(page.name(b), 0, y + rowH / 2 + 4)
                ctx.fillStyle = "#132244"; ctx.fillRect(left, y + 1, width - left, rowH - 3)
                var c = (page.onGpu[b] || 0) >= 0.5 ? page.violet : page.cyan
                for (var i = 0; i < page.history.length; i++) {
                    var level = page.history[i][b] / top
                    if (level <= 0) continue
                    ctx.fillStyle = Qt.rgba(c.r, c.g, c.b, 0.15 + 0.85 * level)
                    ctx.fillRect(width - (page.history.length - i) * step, y + 1, step + 0.5, rowH - 3)
                }
            }
            ctx.fillStyle = "#8A97BD"; ctx.fillText("Jetzt", width - 28, height - 3)
            ctx.fillText("← letzte " + page.keep + " Messungen", left, height - 3)
        }
    }
    Text {
        visible: page.view > 0
        x: 20; anchors.bottom: parent.bottom; anchors.bottomMargin: 14; width: parent.width - 40; wrapMode: Text.WordWrap
        color: page.muted; font.pixelSize: 12
        text: !page.hasMap ? (page.sharesOnly && page.view >= 6 ? "Keine Experten-Karte für dieses Modell: nur die Anteile" : page.noMap)
              : "<font color='#8B5CF6'>■</font> überwiegend VRAM   <font color='#22D3EE'>■</font> überwiegend CPU"
                + "<br>18 Blöcke zu je ca. " + Math.round(page.map.tier.length / page.blocks) + " Zellen · " + (page.view === 2 ? "Helligkeit" : page.view >= 3 ? "Größe und Leuchten" : "Prozent") + " relativ zum stärksten "
                + (page.view === 2 ? "Wert im Zeitraum" : "Block")
        textFormat: Text.StyledText
    }

    // ---------------------------------------------------------------- network, radar, galaxy
    Timer {
        interval: page.tick; repeat: true
        running: page.visible && (page.view >= 6 || (page.view >= 3 && page.busy))
        onTriggered: page.phase += page.busy ? 0.05 : 0.012
    }
    Canvas {
        id: stage
        visible: page.view >= 3 && (page.hasMap || (page.view >= 6 && page.sharesOnly))
        x: 12; y: page.top_ - 8; width: page.width - 24; height: Math.max(200, page.height - page.top_ - 60)
        onVisibleChanged: requestPaint()
        onWidthChanged: requestPaint()
        onHeightChanged: requestPaint()
        Connections {
            target: page
            function onViewChanged() { stage.requestPaint() }
            function onPhaseChanged() { stage.requestPaint() }
            function onHistoryChanged() { stage.requestPaint() }
            function onShareChanged() { stage.requestPaint() }
        }

        function rgba(gpu, a) { return gpu ? "rgba(139,92,246," + a + ")" : "rgba(34,211,238," + a + ")" }
        function blocksNow() {
            var top = Math.max(1, Math.max.apply(null, page.latest.concat([0]))), out = []
            for (var b = 0; page.hasMap && b < page.blocks; b++)
                out.push({ i: b, level: (page.latest[b] || 0) / top, gpu: (page.onGpu[b] || 0) >= 0.5 })
            return out
        }
        function disc(ctx, x, y, r, fill) {
            ctx.beginPath(); ctx.arc(x, y, r, 0, 2 * Math.PI); ctx.fillStyle = fill; ctx.fill()
        }
        function node(ctx, x, y, r, b) {
            disc(ctx, x, y, r + 4 + 8 * b.level, rgba(b.gpu, 0.04 + 0.14 * b.level))
            disc(ctx, x, y, r, "#14244A")
            disc(ctx, x, y, r, rgba(b.gpu, 0.10 + 0.35 * b.level))
            ctx.strokeStyle = rgba(b.gpu, 0.5 + 0.5 * b.level); ctx.lineWidth = 1.5
            ctx.beginPath(); ctx.arc(x, y, r, 0, 2 * Math.PI); ctx.stroke()
            ctx.textAlign = "center"; ctx.fillStyle = "#E8EFFB"
            ctx.font = "bold 11px 'Segoe UI'"; ctx.fillText(page.name(b.i), x, y)
            ctx.font = "10px 'Segoe UI'"; ctx.fillStyle = "#C5D2F0"
            ctx.fillText(Math.round(b.level * 100) + " %", x, y + 12)
        }
        function hub(ctx, x, y, r) {
            disc(ctx, x, y, r + 14, "rgba(59,130,246,0.14)")
            disc(ctx, x, y, r, "#162A55")
            ctx.strokeStyle = "#3B82F6"; ctx.lineWidth = 2
            ctx.beginPath(); ctx.arc(x, y, r, 0, 2 * Math.PI); ctx.stroke()
            ctx.textAlign = "center"; ctx.fillStyle = "#35D0FF"
            ctx.font = "bold 20px 'Segoe UI'"; ctx.fillText("AI", x, y - 2)
            ctx.fillStyle = "#E8EFFB"; ctx.font = "11px 'Segoe UI'"
            ctx.fillText("18 Blöcke", x, y + 15)
        }

        function network(ctx, list) {
            var cx = width / 2, cy = height / 2
            var rx = Math.min(width / 2 - 40, height * 0.75), ry = height / 2 - 34
            var spots = list.map(function(b) {
                var a = -Math.PI / 2 + 2 * Math.PI * b.i / page.blocks, k = b.i % 2 ? 0.76 : 1
                return { x: cx + Math.cos(a) * rx * k, y: cy + Math.sin(a) * ry * k, b: b }
            })
            spots.forEach(function(p) {
                var mx = (cx + p.x) / 2 - (p.y - cy) * 0.12, my = (cy + p.y) / 2 + (p.x - cx) * 0.12
                ctx.beginPath(); ctx.moveTo(cx, cy); ctx.quadraticCurveTo(mx, my, p.x, p.y)
                ctx.strokeStyle = rgba(p.b.gpu, 0.15 + 0.6 * p.b.level); ctx.lineWidth = 0.8 + 2 * p.b.level
                ctx.stroke()
                if (!page.busy || p.b.level <= 0.02) return
                var t = (page.phase * (0.25 + 0.9 * p.b.level) + p.b.i * 0.137) % 1, u = 1 - t
                var x = u * u * cx + 2 * u * t * mx + t * t * p.x, y = u * u * cy + 2 * u * t * my + t * t * p.y
                disc(ctx, x, y, 6, rgba(p.b.gpu, 0.25)); disc(ctx, x, y, 2.2, "#E8F6FF")
            })
            spots.forEach(function(p) { node(ctx, p.x, p.y, 19, p.b) })
            hub(ctx, cx, cy, 40)
        }

        function radar(ctx, list) {
            var panel = width >= 520 ? 130 : 0
            var cx = (width - panel) / 2, cy = height / 2
            var outer = Math.max(70, Math.min((width - panel) / 2, height / 2) - 26), inner = outer * 0.34
            var step = 2 * Math.PI / page.blocks
            ctx.strokeStyle = "#2A3D6B"; ctx.lineWidth = 1
            for (var q = 1; q <= 4; q++) {
                ctx.beginPath(); ctx.arc(cx, cy, inner + (outer - inner) * q / 4, 0, 2 * Math.PI); ctx.stroke()
            }
            var sum = 0
            list.forEach(function(b) {
                var a = -Math.PI / 2 + step * b.i, r = inner + (outer - inner) * b.level
                sum += b.level
                ctx.beginPath(); ctx.arc(cx, cy, r, a - step * 0.36, a + step * 0.36, false)
                ctx.arc(cx, cy, inner, a + step * 0.36, a - step * 0.36, true); ctx.closePath()
                ctx.fillStyle = rgba(b.gpu, 0.45 + 0.5 * b.level); ctx.fill()
                ctx.textAlign = "center"; ctx.fillStyle = "#E8EFFB"; ctx.font = "11px 'Segoe UI'"
                ctx.fillText(page.name(b.i), cx + Math.cos(a) * (outer + 16), cy + Math.sin(a) * (outer + 16) + 4)
            })
            ctx.fillStyle = "#8A97BD"; ctx.font = "9px 'Segoe UI'"
            for (var p = 1; p <= 4; p++)
                ctx.fillText(p * 25 + "%", cx + 2, cy - inner - (outer - inner) * p / 4 + 10)
            disc(ctx, cx, cy, inner - 4, "#162A55")
            ctx.fillStyle = "#E8EFFB"; ctx.font = "bold 20px 'Segoe UI'"
            ctx.fillText(Math.round(100 * sum / page.blocks) + " %", cx, cy + 3)
            ctx.fillStyle = "#8A97BD"; ctx.font = "10px 'Segoe UI'"; ctx.fillText("Ø Aktivität", cx, cy + 18)
            if (!panel) return
            var x = width - panel + 6, gpu = list.filter(function(b) { return b.gpu }).length
            ctx.textAlign = "left"; ctx.font = "bold 12px 'Segoe UI'"; ctx.fillStyle = "#E8EFFB"
            ctx.fillText("Status", x, cy - 84); ctx.fillText("Spitzenreiter", x, cy + 6)
            ctx.fillStyle = "#8B5CF6"; ctx.fillRect(x, cy - 72, 10, 10)
            ctx.fillStyle = "#22D3EE"; ctx.fillRect(x, cy - 52, 10, 10)
            ctx.fillStyle = "#C5D2F0"; ctx.font = "12px 'Segoe UI'"
            ctx.fillText("VRAM (" + gpu + ")", x + 16, cy - 63)
            ctx.fillText("CPU (" + (page.blocks - gpu) + ")", x + 16, cy - 43)
            list.slice().sort(function(a, b) { return b.level - a.level }).slice(0, 3).forEach(function(b, n) {
                ctx.fillStyle = b.gpu ? "#8B5CF6" : "#22D3EE"; ctx.fillText(page.name(b.i), x, cy + 28 + 20 * n)
                ctx.fillStyle = "#E8EFFB"; ctx.fillText(Math.round(b.level * 100) + " %", x + 56, cy + 28 + 20 * n)
            })
        }

        function galaxy(ctx, list) {
            var cx = width / 2, cy = height / 2
            var rx = width / 2 - 38, ry = height / 2 - 34, spin = page.phase * 0.06
            // nebula glow and dust: two spiral arms, fixed pseudo-random offsets
            var glow = ctx.createRadialGradient(cx, cy, 10, cx, cy, Math.min(rx, ry))
            glow.addColorStop(0, "rgba(139,92,246,0.45)")
            glow.addColorStop(0.5, "rgba(59,130,246,0.14)")
            glow.addColorStop(1, "rgba(59,130,246,0)")
            disc(ctx, cx, cy, Math.min(rx, ry), glow)
            for (var i = 0; i < 900; i++) {
                var f = ((i >> 1) % 450) / 450, j = (i * 7919 % 97) / 97 - 0.5, k = (i * 6271 % 89) / 89 - 0.5
                var a = (i % 2 ? Math.PI : 0) + f * 2 * Math.PI + spin
                var x = cx + Math.cos(a) * rx * 0.9 * f + j * 34, y = cy + Math.sin(a) * ry * 0.7 * f + k * 22
                var size = i % 17 ? 1.6 : 3
                ctx.fillStyle = i % 3 ? "rgba(167,139,250," + (0.9 - 0.55 * f) + ")"
                                      : "rgba(150,220,255," + (0.9 - 0.55 * f) + ")"
                ctx.fillRect(x, y, size, size)
            }
            var spots = list.map(function(b) {
                var a = -Math.PI / 2 + 2 * Math.PI * b.i / page.blocks
                var d = [1, 0.66, 0.88][b.i % 3]
                var wob = Math.sin(page.phase * 0.8 + b.i) * 3
                return { x: cx + Math.cos(a) * rx * d, y: cy + Math.sin(a) * ry * d + wob, b: b }
            })
            spots.forEach(function(p) { node(ctx, p.x, p.y, 16 + 10 * p.b.level, p.b) })
            hub(ctx, cx, cy, 38)
        }

        // ------------------------------------------------------------ cockpit and data flow
        function text(ctx, t, x, y, size, color, align, bold) {
            ctx.font = (bold ? "bold " : "") + Math.round(size) + "px 'Segoe UI'"
            ctx.fillStyle = color; ctx.textAlign = align || "left"; ctx.fillText(t, x, y)
        }
        function halo(ctx, x, y, r, c, a) {
            var g = ctx.createRadialGradient(x, y, 0, x, y, Math.max(1, r))
            g.addColorStop(0, "rgba(" + c + "," + a + ")"); g.addColorStop(1, "rgba(" + c + ",0)")
            disc(ctx, x, y, r, g)
        }
        function box(ctx, x, y, w, h, r, fill, stroke) {
            ctx.beginPath()
            ctx.moveTo(x + r, y)
            ctx.arcTo(x + w, y, x + w, y + h, r); ctx.arcTo(x + w, y + h, x, y + h, r)
            ctx.arcTo(x, y + h, x, y, r); ctx.arcTo(x, y, x + w, y, r)
            ctx.closePath(); ctx.fillStyle = fill; ctx.fill()
            if (stroke) { ctx.strokeStyle = stroke; ctx.lineWidth = 1; ctx.stroke() }
        }
        function mix(t, a) {      // violet -> blue -> cyan
            var p = [[139, 92, 246], [59, 130, 246], [34, 211, 238]]
            var k = t < 0.5 ? 0 : 1, u = (t - k * 0.5) * 2
            var v = p[k].map(function(x, i) { return Math.round(x + (p[k + 1][i] - x) * u) })
            return "rgba(" + v.join(",") + "," + a + ")"
        }
        function pct(v) { return (100 * (v || 0)).toFixed(1).replace(".", ",") + " %" }
        readonly property var tiers: [["VRAM", "139,92,246", "vram"], ["Über PCIe", "59,130,246", "pcie"],
                                      ["CPU", "34,211,238", "cpu"]]

        function cockpit(ctx, list) {
            var vram = page.share.vram || 0
            var r = Math.max(60, Math.min(width / 2 - 24, (height - 204) / 2.02))
            var cx = width / 2, cy = r * 1.01 + 8
            var step = 2 * Math.PI / page.blocks
            halo(ctx, cx, cy, r * 1.05, "59,130,246", 0.20)
            // outer ring: one equalizer segment per block
            list.forEach(function(b) {
                var a = -Math.PI / 2 + step * b.i, inner = r * 0.74, outer = inner + r * (0.04 + 0.16 * b.level)
                function seg(r0, r1, fill) {
                    ctx.beginPath(); ctx.arc(cx, cy, r1, a - step * 0.40, a + step * 0.40, false)
                    ctx.arc(cx, cy, r0, a + step * 0.40, a - step * 0.40, true); ctx.closePath()
                    ctx.fillStyle = fill; ctx.fill()
                }
                seg(inner, inner + r * 0.20, "rgba(36,52,95,0.45)")
                seg(inner - 3, outer + 5, rgba(b.gpu, 0.14 * b.level))
                seg(inner, outer, rgba(b.gpu, 0.45 + 0.55 * b.level))
                text(ctx, page.name(b.i), cx + Math.cos(a) * r * 0.99, cy + Math.sin(a) * r * 0.99 + 4,
                     Math.max(9, r * 0.05), "#8A97BD", "center")
            })
            // inner tick gauge: share of lookups served from VRAM
            var n = 48, a0 = 0.75 * Math.PI, sweep = 1.5 * Math.PI
            for (var i = 0; i < n; i++) {
                var t = i / (n - 1), a = a0 + sweep * t, on = vram > 0 && t <= vram
                var x = Math.cos(a), y = Math.sin(a)
                if (on) {
                    ctx.strokeStyle = mix(t, 0.22); ctx.lineWidth = r * 0.055
                    ctx.beginPath(); ctx.moveTo(cx + x * r * 0.54, cy + y * r * 0.54)
                    ctx.lineTo(cx + x * r * 0.69, cy + y * r * 0.69); ctx.stroke()
                }
                ctx.strokeStyle = on ? mix(t, 1) : "#24345F"; ctx.lineWidth = r * 0.025
                ctx.beginPath(); ctx.moveTo(cx + x * r * 0.55, cy + y * r * 0.55)
                ctx.lineTo(cx + x * r * 0.67, cy + y * r * 0.67); ctx.stroke()
            }
            var tip = a0 + sweep * vram
            halo(ctx, cx + Math.cos(tip) * r * 0.61, cy + Math.sin(tip) * r * 0.61,
                 r * (0.09 + 0.02 * Math.sin(page.phase * 7)), "215,250,255", 0.85)
            ctx.strokeStyle = "rgba(139,92,246,0.5)"; ctx.lineWidth = 1.5
            for (var o = 0; o < 3; o++) {
                var s = page.phase * (0.9 + o * 0.35) + o * 2.1
                ctx.beginPath(); ctx.arc(cx, cy, r * (0.38 + o * 0.035), s, s + 1.3); ctx.stroke()
            }
            text(ctx, Math.round(100 * vram) + " %", cx, cy + r * 0.05, r * 0.21, "#FFFFFF", "center", true)
            text(ctx, "aus VRAM", cx, cy + r * 0.18, r * 0.075, "#8FD8F5", "center")

            var y0 = height - 178
            tiers.forEach(function(tr, j) {
                var yy = y0 + j * 34, x0 = 8, w = width - 16, cells = 48, cw = w / cells, v = page.share[tr[2]] || 0
                text(ctx, tr[0], x0, yy + 9, 12, "#E8EFFB", "left", true)
                text(ctx, pct(v), x0 + w, yy + 9, 13, "rgb(" + tr[1] + ")", "right", true)
                for (var c = 0; c < cells; c++) {
                    var lit = (c + 0.5) / cells <= v
                    if (lit) { ctx.fillStyle = "rgba(" + tr[1] + ",0.22)"; ctx.fillRect(x0 + c * cw - 1, yy + 13, cw, 14) }
                    ctx.fillStyle = lit ? "rgba(" + tr[1] + "," + (0.55 + 0.45 * c / cells) + ")" : "#1B2A52"
                    ctx.fillRect(x0 + c * cw, yy + 15, cw - 3, 10)
                }
            })
            var best = list.slice().sort(function(a, b) { return b.level - a.level })[0] || { i: 0, level: 0 }
            var active = list.filter(function(b) { return b.level > 0.05 }).length
            var sum = list.reduce(function(a, b) { return a + b.level }, 0)
            var items = [["Aktive Blöcke", active + " / " + page.blocks, "34,211,238"],
                         ["Stärkster Block", best.level > 0 ? page.name(best.i) : "–", "59,130,246"],
                         ["Ø Aktivität", Math.round(100 * sum / page.blocks) + " %", "139,92,246"],
                         ["Experten je Zelle", String(page.map.per || "–"), "34,197,94"]]
            if (!page.hasMap) {         // no expert map: the tiles show the link instead
                var l = page.link
                items = [["→ GPU", speed(l.rx), "59,130,246"], ["← PC", speed(l.tx), "34,211,238"],
                         ["Link", l.gen ? l.gen + ".0 ×" + l.width : "–", "139,92,246"],
                         ["Experten-Karte", "keine", "34,197,94"]]
            }
            var tw = (width - 16 - 24) / 4, ty = height - 62
            items.forEach(function(it, j) {
                var x = 8 + j * (tw + 8)
                box(ctx, x, ty, tw, 58, 10, "rgba(30,48,92,0.55)", "rgba(" + it[2] + ",0.45)")
                ctx.fillStyle = "rgb(" + it[2] + ")"; ctx.fillRect(x + 12, ty, tw - 24, 2.5)
                text(ctx, it[0], x + tw / 2, ty + 21, 11, "#8A97BD", "center")
                text(ctx, it[1], x + tw / 2, ty + 45, Math.min(19, tw / 6), "#FFFFFF", "center", true)
            })
        }

        function ribbon(ctx, x0, y0, x1, y1, w, c, offset, count) {
            var mx = (x0 + x1) / 2
            ctx.beginPath(); ctx.moveTo(x0, y0); ctx.bezierCurveTo(mx, y0, mx, y1, x1, y1)
            ctx.strokeStyle = "rgba(" + c + ",0.14)"; ctx.lineWidth = w + 7; ctx.stroke()
            ctx.strokeStyle = "rgba(" + c + ",0.55)"; ctx.lineWidth = w; ctx.stroke()
            for (var i = 0; i < count; i++) {
                var t = (page.phase * 0.45 + i / count + offset) % 1, u = 1 - t
                var x = u*u*u*x0 + 3*u*u*t*mx + 3*u*t*t*mx + t*t*t*x1
                var y = u*u*u*y0 + 3*u*u*t*y0 + 3*u*t*t*y1 + t*t*t*y1
                y += ((i * 37 % 11) / 10 - 0.5) * w * 0.7
                disc(ctx, x, y, 4, "rgba(" + c + ",0.35)"); disc(ctx, x, y, 1.7, "#F0FAFF")
            }
        }

        function level(mbs) {     // 0..1, logarithmic up to what the link can carry
            return mbs ? Math.min(1, Math.log(1 + mbs) / Math.log(1 + Math.max(1, page.link.max || 1))) : 0
        }
        function speed(mbs) {
            if (mbs === undefined || mbs === null) return "–"
            return mbs >= 1000 ? (mbs / 1000).toFixed(2).replace(".", ",") + " GB/s" : Math.round(mbs) + " MB/s"
        }
        function linkBox(ctx, y, w) {
            var l = page.link, top = y - 55
            if (w < 110 || height * 0.3 < 90) {        // small tile: three short lines
                box(ctx, 0, y - 32, w, 64, 11, "rgba(16,28,60,0.95)", "rgba(59,130,246,0.9)")
                text(ctx, l.width === 4 ? "OCuLink" : "PCIe", w / 2, y - 15, 12, "#35D0FF", "center", true)
                text(ctx, "→ " + speed(l.rx), w / 2, y + 5, 11, "#FFFFFF", "center", true)
                text(ctx, "← " + speed(l.tx), w / 2, y + 22, 11, "#FFFFFF", "center", true)
                return
            }
            halo(ctx, w / 2, y, w * 0.85, "59,130,246", 0.14 + 0.3 * level((l.rx || 0) + (l.tx || 0)))
            box(ctx, 0, top, w, 110, 11, "rgba(16,28,60,0.95)", "rgba(59,130,246,0.9)")
            text(ctx, l.width === 4 ? "OCuLink" : "PCIe", w / 2, top + 18, 13, "#35D0FF", "center", true)
            text(ctx, "PCIe " + l.gen + ".0 ×" + l.width, w / 2, top + 33, 10, "#8A97BD", "center")
            text(ctx, "→ GPU", 8, top + 55, 10, "#8FBBF5")
            text(ctx, speed(l.rx), w - 8, top + 55, 13, "#FFFFFF", "right", true)
            text(ctx, "← PC", 8, top + 74, 10, "#22D3EE")
            text(ctx, speed(l.tx), w - 8, top + 74, 13, "#FFFFFF", "right", true)
            text(ctx, "Experten " + pct(page.share.pcie), w / 2, top + 99, 10, "#8A97BD", "center")
            var space = height * 0.3 - 55 - 26, v = page.traffic     // curve only where it fits above the CPU box
            if (space < 62 || v.length < 2) return
            var peak = Math.max.apply(null, v.concat([1])), h = Math.min(44, space - 34), base = y + 55 + 8 + h
            ctx.beginPath(); ctx.moveTo(0, base)
            for (var i = 0; i < v.length; i++) ctx.lineTo(w * i / (v.length - 1), base - h * v[i] / peak)
            ctx.lineTo(w, base); ctx.closePath(); ctx.fillStyle = "rgba(59,130,246,0.25)"; ctx.fill()
            ctx.beginPath()
            for (var k = 0; k < v.length; k++) {
                var px = w * k / (v.length - 1), py = base - h * v[k] / peak
                if (k) ctx.lineTo(px, py); else ctx.moveTo(px, py)
            }
            ctx.strokeStyle = "#3B82F6"; ctx.lineWidth = 1.5; ctx.stroke()
            text(ctx, "Spitze " + speed(peak), w / 2, base + 14, 10, "#8A97BD", "center")
        }

        function flow(ctx, list) {
            var nw = Math.min(124, width * 0.2), bw = Math.min(104, width * 0.17)
            var cy = height / 2, core = Math.max(40, Math.min(width * 0.11, height * 0.14))
            var mx = nw + (width - nw - bw) * (page.hasMap ? 0.46 : 0.75)
            var row = (height - 6) / page.blocks
            var thick = Math.max(20, Math.min(54, height * 0.1))
            var offs = 0
            var linked = !!page.link.gen
            if (linked) {
                // both directions, width and particles on a logarithmic scale: idle traffic would vanish otherwise
                var ly = height * 0.5, rx = level(page.link.rx), tx = level(page.link.tx)
                ribbon(ctx, nw, ly - 12, mx - core * 0.85, cy - 9, 3 + thick * 0.45 * rx, "59,130,246", 0.11,
                       page.link.rx ? 1 + Math.round(9 * rx) : 0)
                ribbon(ctx, mx - core * 0.85, cy + 9, nw, ly + 12, 3 + thick * 0.45 * tx, "34,211,238", 0.57,
                       page.link.tx ? 1 + Math.round(9 * tx) : 0)
            }
            tiers.forEach(function(tr, j) {
                var v = page.share[tr[2]] || 0, y = height * (0.2 + 0.3 * j)
                if (v > 0.001 && !(linked && j === 1)) {
                    ribbon(ctx, nw, y, mx - core * 0.7, cy - thick / 2 + offs + thick * v / 2,
                           Math.max(2, thick * v), tr[1], j * 0.31, 3 + Math.round(10 * v))
                    offs += thick * v
                }
            })
            list.forEach(function(b) {
                var y = 3 + row * (b.i + 0.5), c = b.gpu ? "139,92,246" : "34,211,238"
                var from = cy + (b.i / (page.blocks - 1) - 0.5) * core * 0.9
                ribbon(ctx, mx + core * 0.75, from, width - bw, y, 1 + row * 0.55 * b.level, c, b.i * 0.173,
                       b.level > 0.05 ? 1 + Math.round(2 * b.level) : 0)
                box(ctx, width - bw, y - row / 2 + 1.5, bw, row - 3, 6, "rgba(16,28,60,0.95)",
                    "rgba(" + c + "," + (0.35 + 0.65 * b.level) + ")")
                ctx.fillStyle = "rgba(" + c + ",0.35)"
                ctx.fillRect(width - bw + 2, y - row / 2 + 3.5, (bw - 4) * b.level, row - 7)
                text(ctx, page.name(b.i), width - bw + 8, y + 4, 11, "#E8EFFB", "left", true)
                text(ctx, Math.round(100 * b.level) + " %", width - 8, y + 4, 11, "#C5D2F0", "right")
            })
            tiers.forEach(function(tr, j) {
                var y = height * (0.2 + 0.3 * j), v = page.share[tr[2]] || 0
                if (linked && j === 1) { linkBox(ctx, y, nw); return }
                halo(ctx, nw / 2, y, nw * 0.75, tr[1], 0.10 + 0.18 * v)
                box(ctx, 0, y - 26, nw, 52, 11, "rgba(16,28,60,0.95)", "rgba(" + tr[1] + ",0.9)")
                text(ctx, tr[0], nw / 2, y - 9, 11, "#8A97BD", "center")
                text(ctx, pct(v), nw / 2, y + 9, 16, "#FFFFFF", "center", true)
                var device = (tr[2] === "vram" ? page.hardware.gpu : tr[2] === "cpu" ? page.hardware.cpu : "") || ""
                if (device) text(ctx, device, nw / 2, y + 22, Math.max(7, Math.min(10, (nw - 8) * 1.8 / device.length)),
                                 "#8FD8F5", "center")
            })
            halo(ctx, mx, cy, core * (1.75 + 0.08 * Math.sin(page.phase * 4)), "139,92,246", 0.42)
            disc(ctx, mx, cy, core, "#101C42")
            ctx.lineWidth = 7; ctx.strokeStyle = "#263A70"
            ctx.beginPath(); ctx.arc(mx, cy, core - 6, 0, 2 * Math.PI); ctx.stroke()
            ctx.strokeStyle = "#22D3EE"
            ctx.beginPath(); ctx.arc(mx, cy, core - 6, -Math.PI / 2, -Math.PI / 2 + 2 * Math.PI * (page.share.vram || 0))
            ctx.stroke()
            for (var i = 0; i < 2; i++) {
                var s = page.phase * (i ? -1.6 : 1.2)
                ctx.strokeStyle = "rgba(139,92,246,0.6)"; ctx.lineWidth = 2
                ctx.beginPath(); ctx.arc(mx, cy, core + 7 + i * 6, s, s + 1.8); ctx.stroke()
            }
            text(ctx, "AI", mx, cy + 2, core * 0.46, "#35D0FF", "center", true)
            text(ctx, "Experten", mx, cy + core * 0.42, core * 0.22, "#E8EFFB", "center")
        }

        onPaint: {
            var ctx = getContext("2d"); ctx.reset()
            var list = blocksNow()
            if (page.view === 3) network(ctx, list)
            else if (page.view === 4) radar(ctx, list)
            else if (page.view === 5) galaxy(ctx, list)
            else if (page.view === 6) cockpit(ctx, list)
            else if (page.view === 7) flow(ctx, list)
        }
    }
}
