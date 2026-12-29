// Switchable result views of the test window, in the style of the expert views:
// cockpit, data flow, bars, honeycomb, radar and history. All of them draw the same plain object "d".
import QtQuick

Item {
    id: page
    property var d: ({})            // see test_views.py for the fields
    property var views: []          // view keys in display order
    property bool active: true      // false while hidden: stops the animation
    property real phase: 0
    signal picked(string key)

    readonly property color muted: "#8A97BD"
    readonly property color ink: "#E8EFFB"
    readonly property var names: ({ cockpit: "COCKPIT", fluss: "DATENFLUSS", balken: "VERGLEICH",
                                    waben: "WABEN", radar: "RADAR", verlauf: "VERLAUF" })
    readonly property int columns: views.length > 1 ? 2 : 1
    readonly property int rows: Math.max(1, Math.ceil(views.length / columns))
    readonly property real cardH: Math.max(320, (height - 8 * (Math.min(rows, 2) - 1)) / Math.min(rows, 2))

    Timer { interval: 40; repeat: true; running: page.active && page.views.indexOf("fluss") >= 0
            onTriggered: page.phase += 0.04 }

    Flickable {
        anchors.fill: parent; clip: true; contentWidth: width; contentHeight: grid.height
        boundsBehavior: Flickable.StopAtBounds
        Grid {
            id: grid
            width: parent.width; columns: page.columns; spacing: 8
            Repeater {
                model: page.views
                Rectangle {
                    id: card
                    readonly property string key: modelData
                    width: page.columns === 1 || (index === page.views.length - 1 && index % 2 === 0)
                           ? grid.width : (grid.width - 8) / 2
                    height: page.cardH; radius: 12; border.color: "#22305A"
                    gradient: Gradient {
                        GradientStop { position: 0; color: "#0E182E" }
                        GradientStop { position: 1; color: "#14244A" }
                    }
                    Text { x: 16; y: 12; color: page.muted; font.pixelSize: 12; font.letterSpacing: 1.5
                           text: page.names[card.key] + "  ·  " + (page.d.title || "") }
                    Loader {
                        x: 16; y: 36; width: card.width - 32; height: card.height - 48
                        sourceComponent: card.key === "cockpit" ? cockpit : card.key === "fluss" ? flow
                                       : card.key === "balken" ? bars : card.key === "waben" ? combs
                                       : card.key === "radar" ? radar : history
                    }
                }
            }
        }
    }

    Text { anchors.centerIn: parent; visible: !page.d.gauge && page.views.length > 0; color: page.muted
           font.pixelSize: 15; text: "Noch keine Ergebnisse: Test starten." }

    // ---------------------------------------------------------------- cockpit: ring, meters, tiles
    Component {
        id: cockpit
        Item {
            id: pit
            readonly property var g: page.d.gauge || ({})
            property real value: g.value || 0
            Behavior on value { NumberAnimation { duration: 600; easing.type: Easing.OutCubic } }
            onValueChanged: ring.requestPaint()
            readonly property real tilesH: 58
            readonly property real metersH: (page.d.meters || []).length * 34
            readonly property real size: Math.max(120, Math.min(width, height - tilesH - metersH - 16))
            Canvas {
                id: ring
                width: pit.size; height: pit.size; anchors.horizontalCenter: parent.horizontalCenter
                onWidthChanged: requestPaint()
                onPaint: {
                    var ctx = getContext("2d"); ctx.reset()
                    var c = width / 2, r = c - 6, n = 48
                    for (var i = 0; i < n; i++) {
                        var a = Math.PI * 0.75 + i * Math.PI * 1.5 / n
                        ctx.beginPath(); ctx.arc(c, c, r - 4, a, a + Math.PI * 1.5 / n * 0.72)
                        ctx.lineWidth = 10
                        ctx.strokeStyle = i / n < pit.value ? (i / n < 0.5 ? "#8B5CF6" : "#22D3EE") : "#1E2D54"
                        ctx.stroke()
                    }
                    ctx.beginPath(); ctx.arc(c, c, r - 20, 0, Math.PI * 2)
                    ctx.lineWidth = 1; ctx.strokeStyle = "#2A3D6B"; ctx.stroke()
                }
            }
            Column {
                anchors.centerIn: ring
                Text { anchors.horizontalCenter: parent.horizontalCenter; text: pit.g.big || "–"; color: page.ink
                       font.pixelSize: pit.size * 0.19; font.bold: true }
                Text { anchors.horizontalCenter: parent.horizontalCenter; text: pit.g.unit || ""; color: "#22D3EE"
                       font.pixelSize: 13 }
                Text { anchors.horizontalCenter: parent.horizontalCenter; text: pit.g.caption || ""; color: page.muted
                       font.pixelSize: 11; visible: pit.size >= 170 }
            }
            Column {
                anchors.bottom: tiles.top; anchors.bottomMargin: 8; width: parent.width
                Repeater {
                    model: page.d.meters || []
                    Item {
                        id: meter
                        readonly property var entry: modelData      // the inner Repeater has its own modelData
                        width: pit.width; height: 34
                        Text { text: modelData.label; color: page.ink; font.pixelSize: 12; font.bold: true }
                        Text { anchors.right: parent.right; text: modelData.text; color: modelData.color
                               font.pixelSize: 12; font.bold: true }
                        Row {
                            y: 19; spacing: 2
                            Repeater {
                                model: 40
                                Rectangle { width: (pit.width - 78) / 40; height: 9; radius: 2
                                            color: index < Math.round(meter.entry.frac * 40) ? meter.entry.color : "#1A2748" }
                            }
                        }
                    }
                }
            }
            Row {
                id: tiles
                anchors.bottom: parent.bottom; spacing: 8
                Repeater {
                    model: page.d.tiles || []
                    Rectangle {
                        width: (pit.width - 8 * ((page.d.tiles || []).length - 1)) / (page.d.tiles || []).length
                        height: pit.tilesH; radius: 9; color: "#101C38"; border.color: "#2A3D6B"
                        Rectangle { x: 10; width: parent.width - 20; height: 3; radius: 1; color: modelData.color }
                        Column {
                            anchors.centerIn: parent
                            Text { anchors.horizontalCenter: parent.horizontalCenter; text: modelData.label
                                   color: page.muted; font.pixelSize: 11 }
                            Text { anchors.horizontalCenter: parent.horizontalCenter; text: modelData.value
                                   color: page.ink; font.pixelSize: 17; font.bold: true }
                        }
                    }
                }
            }
        }
    }

    // ---------------------------------------------------------------- data flow: dots run at the measured rate
    Component {
        id: flow
        Canvas {
            id: stream
            property var f: page.d.flow || ({ lanes: [] })
            property real clock: page.phase
            onClockChanged: requestPaint()
            onFChanged: requestPaint()
            onWidthChanged: requestPaint()
            onPaint: {
                var ctx = getContext("2d"); ctx.reset()
                var lanes = f.lanes || [], n = lanes.length
                if (!n) return
                var hubX = width * 0.36, hubY = height / 2, boxW = Math.min(190, width * 0.36)
                var endX = width - boxW, gap = height / n
                function box(x, y, w, h, colour, title, text) {
                    ctx.fillStyle = "#101C38"; ctx.fillRect(x, y, w, h)
                    ctx.strokeStyle = colour; ctx.lineWidth = 1; ctx.strokeRect(x, y, w, h)
                    ctx.fillStyle = "#8A97BD"; ctx.font = "11px sans-serif"; ctx.fillText(title, x + 8, y + h / 2 - 4, w - 14)
                    ctx.fillStyle = "#E8EFFB"; ctx.font = "bold 13px sans-serif"; ctx.fillText(text, x + 8, y + h / 2 + 12, w - 14)
                }
                ctx.strokeStyle = "#35508C"; ctx.lineWidth = 9
                ctx.beginPath(); ctx.moveTo(86, hubY); ctx.lineTo(hubX - 40, hubY); ctx.stroke()
                for (var p = 0; p < 5; p++) {
                    var t = (clock * 0.7 + p / 5) % 1
                    ctx.beginPath(); ctx.arc(86 + t * (hubX - 126), hubY, 2.5, 0, 7); ctx.fillStyle = "#E8EFFB"; ctx.fill()
                }
                box(0, hubY - 24, 86, 48, "#8B5CF6", f.sourceTitle || "", f.source || "")
                for (var i = 0; i < n; i++) {
                    var lane = lanes[i], y = gap * i + gap / 2
                    var x0 = hubX + 40, cx = (x0 + endX) / 2
                    ctx.globalAlpha = 0.4; ctx.strokeStyle = lane.color; ctx.lineWidth = 3
                    ctx.beginPath(); ctx.moveTo(x0, hubY); ctx.bezierCurveTo(cx, hubY, cx, y, endX, y); ctx.stroke()
                    ctx.globalAlpha = 1
                    for (var k = 0; k < lane.dots; k++) {
                        var u = (clock * (0.12 + 0.75 * lane.speed) + k / lane.dots) % 1, v = 1 - u
                        var px = v * v * v * x0 + 3 * v * v * u * cx + 3 * v * u * u * cx + u * u * u * endX
                        var py = v * v * v * hubY + 3 * v * v * u * hubY + 3 * v * u * u * y + u * u * u * y
                        ctx.globalAlpha = 0.25; ctx.beginPath(); ctx.arc(px, py, 7, 0, 7); ctx.fillStyle = lane.color; ctx.fill()
                        ctx.globalAlpha = 1; ctx.beginPath(); ctx.arc(px, py, 3, 0, 7); ctx.fill()
                    }
                    var h = Math.min(44, gap - 6)
                    box(endX, y - h / 2, boxW - 1, h, lane.color, lane.label, lane.text)
                }
                ctx.globalAlpha = 0.18; ctx.fillStyle = "#8B5CF6"
                ctx.beginPath(); ctx.arc(hubX, hubY, 54 + 3 * Math.sin(clock * 3), 0, 7); ctx.fill()
                ctx.globalAlpha = 1
                ctx.beginPath(); ctx.arc(hubX, hubY, 40, 0, 7); ctx.fillStyle = "#14244A"; ctx.fill()
                ctx.strokeStyle = "#22D3EE"; ctx.lineWidth = 2
                ctx.beginPath(); ctx.arc(hubX, hubY, 46, clock * 2, clock * 2 + 2); ctx.stroke()
                ctx.fillStyle = "#22D3EE"; ctx.font = "bold 22px sans-serif"; ctx.textAlign = "center"
                ctx.fillText("AI", hubX, hubY + 4)
                ctx.fillStyle = "#8A97BD"; ctx.font = "10px sans-serif"; ctx.fillText(f.hub || "", hubX, hubY + 20, 74)
            }
        }
    }

    // ---------------------------------------------------------------- bars
    Component {
        id: bars
        ListView {
            id: list
            clip: true; spacing: 5; boundsBehavior: Flickable.StopAtBounds
            model: page.d.bars || []
            delegate: Item {
                width: list.width; height: modelData.head ? 24 : 20
                Text { visible: !!modelData.head; anchors.bottom: parent.bottom; text: modelData.head || ""
                       color: page.muted; font.pixelSize: 12; font.bold: true }
                Item {
                    visible: !modelData.head; anchors.fill: parent
                    Text { width: 140; elide: Text.ElideRight; anchors.verticalCenter: parent.verticalCenter
                           text: modelData.label || ""; color: page.ink; font.pixelSize: 12 }
                    Rectangle { x: 148; width: parent.width - 230; height: 12; y: 4; radius: 6; color: "#1A2748" }
                    Rectangle {
                        id: fill
                        property real frac: 0
                        x: 148; y: 4; height: 12; radius: 6; width: Math.max(4, (parent.width - 230) * frac)
                        gradient: Gradient {
                            orientation: Gradient.Horizontal
                            GradientStop { position: 0; color: Qt.darker(modelData.color || "#22D3EE", 1.8) }
                            GradientStop { position: 1; color: modelData.color || "#22D3EE" }
                        }
                        Behavior on frac { NumberAnimation { duration: 700; easing.type: Easing.OutCubic } }
                        Component.onCompleted: frac = modelData.frac || 0
                    }
                    Text { anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter
                           text: modelData.text || ""; color: page.ink; font.pixelSize: 12; font.bold: true }
                }
            }
        }
    }

    // ---------------------------------------------------------------- honeycomb: one cell per result
    Component {
        id: combs
        Item {
            id: hive
            property var list: page.d.cells || []
            property int hover: -1
            onListChanged: { hover = -1; comb.requestPaint() }
            function place() {
                var n = list.length, w = width, h = height - 40, r = 46
                while (r > 7) {
                    var cols = Math.max(1, Math.floor((w - r * 0.9) / (r * 1.732)))
                    if (Math.ceil(n / cols) * r * 1.5 + r * 0.5 <= h) break
                    r -= 1
                }
                return { r: r, cols: Math.max(1, Math.floor((w - r * 0.9) / (r * 1.732))) }
            }
            function centre(i, g) {
                var row = Math.floor(i / g.cols), col = i % g.cols
                return { x: g.r * 0.9 + col * g.r * 1.732 + (row % 2 ? g.r * 0.866 : 0), y: g.r + row * g.r * 1.5 }
            }
            Canvas {
                id: comb
                width: parent.width; height: parent.height - 40
                onWidthChanged: requestPaint()
                onHeightChanged: requestPaint()
                onPaint: {
                    var ctx = getContext("2d"); ctx.reset()
                    var g = hive.place()
                    function hex(x, y, r) {
                        ctx.beginPath()
                        for (var k = 0; k < 6; k++) {
                            var a = Math.PI / 3 * k - Math.PI / 2
                            if (k === 0) ctx.moveTo(x + Math.cos(a) * r, y + Math.sin(a) * r)
                            else ctx.lineTo(x + Math.cos(a) * r, y + Math.sin(a) * r)
                        }
                        ctx.closePath()
                    }
                    for (var i = 0; i < hive.list.length; i++) {
                        var c = hive.list[i], p = hive.centre(i, g)
                        ctx.globalAlpha = 0.18; hex(p.x, p.y, g.r * 1.12); ctx.fillStyle = c.color; ctx.fill()
                        ctx.globalAlpha = 0.3 + 0.7 * c.level; hex(p.x, p.y, g.r * 0.9); ctx.fill()
                        ctx.globalAlpha = 1
                        if (i === hive.hover) { ctx.strokeStyle = "#E8EFFB"; ctx.lineWidth = 2; ctx.stroke() }
                        if (g.r >= 24) {
                            ctx.fillStyle = "#06101F"; ctx.font = "bold 11px sans-serif"; ctx.textAlign = "center"
                            var label = c.label
                            if (ctx.measureText(label).width > g.r * 1.55) {
                                while (label.length > 1 && ctx.measureText(label + "…").width > g.r * 1.55)
                                    label = label.slice(0, -1)
                                label += "…"
                            }
                            ctx.fillText(label, p.x, p.y + 4)
                        }
                    }
                }
                MouseArea {
                    anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                    function find(mx, my) {
                        var g = hive.place()
                        for (var i = 0; i < hive.list.length; i++) {
                            var p = hive.centre(i, g)
                            if (Math.hypot(mx - p.x, my - p.y) < g.r * 0.87) return i
                        }
                        return -1
                    }
                    onPositionChanged: (m) => { var i = find(m.x, m.y); if (i !== hive.hover) { hive.hover = i; comb.requestPaint() } }
                    onClicked: (m) => { var i = find(m.x, m.y); if (i >= 0) page.picked(hive.list[i].key) }
                }
            }
            Text { anchors.bottom: parent.bottom; width: parent.width; wrapMode: Text.WordWrap; maximumLineCount: 2
                   elide: Text.ElideRight; color: page.muted; font.pixelSize: 12
                   text: hive.hover >= 0 && hive.list[hive.hover] ? hive.list[hive.hover].tip : (page.d.cellsHint || "") }
        }
    }

    // ---------------------------------------------------------------- radar
    Component {
        id: radar
        Item {
            id: net
            property var r_: page.d.radar || ({ axes: [], series: [] })
            onR_Changed: web.requestPaint()
            Canvas {
                id: web
                width: parent.width; height: parent.height - 22
                onWidthChanged: requestPaint()
                onHeightChanged: requestPaint()
                onPaint: {
                    var ctx = getContext("2d"); ctx.reset()
                    var axes = net.r_.axes || [], n = axes.length
                    if (n < 3) {
                        ctx.fillStyle = "#8A97BD"; ctx.fillText("Für das Radar sind mindestens drei Gruppen nötig.", 0, 20)
                        return
                    }
                    var cx = width / 2, cy = height / 2, R = Math.max(30, Math.min(width / 2 - 90, height / 2 - 24))
                    function point(i, v) {
                        var a = Math.PI * 2 * i / n - Math.PI / 2
                        return { x: cx + Math.cos(a) * R * v, y: cy + Math.sin(a) * R * v, c: Math.cos(a) }
                    }
                    function ring(values) {
                        ctx.beginPath()
                        for (var i = 0; i < n; i++) {
                            var p = point(i, values[i])
                            if (i === 0) ctx.moveTo(p.x, p.y); else ctx.lineTo(p.x, p.y)
                        }
                        ctx.closePath()
                    }
                    ctx.strokeStyle = "#263A66"; ctx.lineWidth = 1
                    for (var s = 1; s <= 4; s++) { var v = []; for (var i = 0; i < n; i++) v.push(s / 4); ring(v); ctx.stroke() }
                    ctx.font = "11px sans-serif"; ctx.fillStyle = "#8A97BD"
                    for (var a = 0; a < n; a++) {
                        var p = point(a, 1), q = point(a, 1.12)
                        ctx.beginPath(); ctx.moveTo(cx, cy); ctx.lineTo(p.x, p.y); ctx.stroke()
                        ctx.textAlign = q.c > 0.3 ? "left" : q.c < -0.3 ? "right" : "center"
                        ctx.fillText(axes[a], q.x, q.y + 4)
                    }
                    var series = net.r_.series || []
                    for (var k = 0; k < series.length; k++) {
                        ring(series[k].values)
                        ctx.globalAlpha = 0.16; ctx.fillStyle = series[k].color; ctx.fill()
                        ctx.globalAlpha = 1; ctx.strokeStyle = series[k].color; ctx.lineWidth = 2; ctx.stroke()
                        for (var j = 0; j < n; j++) {
                            var d = point(j, series[k].values[j])
                            ctx.beginPath(); ctx.arc(d.x, d.y, 3, 0, 7); ctx.fillStyle = series[k].color; ctx.fill()
                        }
                    }
                }
            }
            Row {
                anchors.bottom: parent.bottom; spacing: 16
                Repeater {
                    model: net.r_.series || []
                    Text { text: "⬢ " + modelData.name; color: modelData.color; font.pixelSize: 12 }
                }
            }
        }
    }

    // ---------------------------------------------------------------- history
    Component {
        id: history
        Item {
            id: past
            property var l: page.d.lines || ({ series: [], max: 1 })
            onLChanged: plot.requestPaint()
            Canvas {
                id: plot
                width: parent.width; height: parent.height - 22
                onWidthChanged: requestPaint()
                onHeightChanged: requestPaint()
                onPaint: {
                    var ctx = getContext("2d"); ctx.reset()
                    var series = past.l.series || [], top = past.l.max || 1, left = 34
                    ctx.strokeStyle = "#263A66"; ctx.fillStyle = "#8A97BD"; ctx.font = "10px sans-serif"
                    for (var s = 0; s <= 4; s++) {
                        var y = height - 6 - (height - 16) * s / 4
                        ctx.beginPath(); ctx.moveTo(left, y); ctx.lineTo(width, y); ctx.stroke()
                        ctx.fillText(Math.round(top * s / 4), 0, y + 3)
                    }
                    for (var k = 0; k < series.length; k++) {
                        var pts = series[k].points, step = (width - left - 6) / Math.max(1, pts.length - 1)
                        function px(i) { return left + i * step }
                        function py(i) { return height - 6 - (height - 16) * pts[i] / top }
                        ctx.beginPath(); ctx.moveTo(px(0), py(0))
                        for (var i = 1; i < pts.length; i++) ctx.lineTo(px(i), py(i))
                        ctx.strokeStyle = series[k].color; ctx.lineWidth = 2; ctx.stroke()
                        ctx.lineTo(px(pts.length - 1), height - 6); ctx.lineTo(px(0), height - 6); ctx.closePath()
                        ctx.globalAlpha = 0.10; ctx.fillStyle = series[k].color; ctx.fill(); ctx.globalAlpha = 1
                    }
                }
            }
            Row {
                anchors.bottom: parent.bottom; spacing: 16
                Repeater {
                    model: past.l.series || []
                    Text { text: "⬢ " + modelData.name; color: modelData.color; font.pixelSize: 12 }
                }
                Text { text: past.l.unit || ""; color: page.muted; font.pixelSize: 12 }
            }
        }
    }
}
