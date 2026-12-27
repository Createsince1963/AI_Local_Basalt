// Expert map like the Basalt console: 576 hex cells, colour = how busy, outline = served off the GPU.
import QtQuick

Item {
    id: page
    property var map: ({})        // {tier: [], routed: [], recent: [], per: n}
    property var share: ({})      // {vram, pcie, cpu} of the last request, 0..1
    property var capacity: ({})   // Strata: {slots, experts, mib}; it reports no live map
    property string engineTitle: "Basalt"
    readonly property bool onlyCapacity: !(map.tier && map.tier.length) && !!capacity.experts
    readonly property color muted: "#8696B3"

    function percent(v) { return v === undefined || v === null ? "–" : (v * 100).toFixed(1).replace(".", ",") + " %" }

    Rectangle { anchors.fill: parent; radius: 10; color: "#0B0D10"; border.color: "#1F2A44" }
    Text { x: 20; y: 16; text: "EXPERTEN  ·  letzte Anfrage"; color: page.muted; font.pixelSize: 12; font.letterSpacing: 1.5 }
    Text { id: big; x: 18; y: 34; text: page.percent(page.share.vram); color: "#E8EFFB"
           font.pixelSize: 62; font.bold: true }
    Text { anchors.left: big.right; anchors.leftMargin: 12; anchors.baseline: big.baseline; text: "⬢ VRAM"
           color: page.muted; font.pixelSize: 16 }
    Row {
        x: 20; y: 112; spacing: 24
        Text { text: "<font color='#9F86E0'>⬢</font> Über PCIe  <b>" + page.percent(page.share.pcie) + "</b>"
               textFormat: Text.StyledText; color: page.muted; font.pixelSize: 13 }
        Text { text: "⬡ CPU  <b>" + page.percent(page.share.cpu) + "</b>"
               textFormat: Text.StyledText; color: page.muted; font.pixelSize: 13 }
    }

    Canvas {
        id: cells
        x: 20; y: 146; width: parent.width - 40; height: Math.min(parent.height - 184, width * 0.56)
        property var heat: []
        onWidthChanged: requestPaint()
        onHeightChanged: requestPaint()

        // same ember scale as the console
        readonly property var scale_: [[0, [42, 51, 60]], [0.30, [90, 42, 30]], [0.48, [184, 64, 26]],
                                       [0.64, [242, 102, 43]], [0.82, [255, 181, 71]], [1, [255, 241, 214]]]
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
                ctx.fillStyle = "#8696B3"; ctx.fillText("Noch keine Experten-Daten vom " + page.engineTitle + "-Server", 0, 20)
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
                ctx.fillStyle = tier[i] >= 2 && h < 0.3 ? "#0B0D10" : tier[i] === 1 && h < 0.3 ? "#3B3357"
                                                                     : colour(0.12 + 0.82 * h, 1)
                ctx.fill()
                if (tier[i] >= 2) { ctx.strokeStyle = "#7C879B"; ctx.lineWidth = 1; ctx.stroke() }
            }
        }
    }
    onMapChanged: cells.feed()
    onCapacityChanged: cells.requestPaint()
    Text { x: 20; anchors.top: cells.bottom; anchors.topMargin: 10; color: page.muted; font.pixelSize: 12
           text: page.onlyCapacity
                 ? page.capacity.slots + " von " + page.capacity.experts + " Experten passen in den VRAM ("
                   + page.capacity.mib + " MiB)  ·  Fläche zeigt den Anteil, nicht welche"
                 : (page.map.per ? page.map.per + " Experten je Zelle  ·  " : "")
                   + "Leuchten: stärker genutzt als üblich  ·  Umriss: auf der CPU" }
}
