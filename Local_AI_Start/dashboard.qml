// Live dashboard with the tabs model, hardware and security. Python sets the single property "d" (see live_view.py).
import QtQuick

Rectangle {
    id: root
    color: "transparent"
    property var d: ({})
    readonly property color card: "#111C36"
    readonly property color edge: "#22305A"
    readonly property color textColor: "#E8EFFB"
    readonly property color muted: "#8A97BD"
    readonly property color blue: "#8FBBF5"
    readonly property color green: "#9BD62F"
    readonly property color cyan: "#22D3EE"
    readonly property color violet: "#8B5CF6"
    signal openConsole()
    signal priceStep(int cents)
    signal monitorStep(string kind, int watts)
    signal toggleMonitor(string name)
    signal exportPower()
    property int period: 0             // history table: 0 days, 1 months, 2 years
    signal toggleDesk()
    property bool deskOpen: false      // is the desktop window open? set by Python
    signal savePrefs(string json)
    property var prefs: ({})           // saved button order and loop time per tab
    function store(key, values) {
        var all = JSON.parse(JSON.stringify(prefs || {}))
        all[key] = values
        savePrefs(JSON.stringify(all))
    }
    property int tab: 0
    readonly property var hw: d.hardware || ({})
    readonly property var sec: d.security || ({})
    readonly property var pw: d.power || ({})

    component Card: Rectangle {
        color: root.card; border.color: root.edge; radius: 12
    }
    component Label: Text {
        color: root.textColor; font.family: "Segoe UI"; font.pixelSize: 13
    }
    component Tile: Card {
        property string title; property string value: "–"; property string note
        property color accent: root.cyan
        height: 78
        Rectangle { x: 0; y: 10; width: 3; height: parent.height - 20; color: parent.accent; radius: 2 }
        Label { x: 12; y: 8; text: parent.title; color: root.muted; font.pixelSize: 12 }
        Label { x: 12; y: 27; width: parent.width - 18; elide: Text.ElideRight; text: parent.value
                font.pixelSize: 20; font.bold: true }
        Label { x: 12; y: 56; width: parent.width - 18; elide: Text.ElideRight; text: parent.note
                color: root.muted; font.pixelSize: 11 }
    }

    component Chip: Rectangle {
        property string text
        property bool on: false
        signal picked()
        width: chipText.implicitWidth + 18; height: 24; radius: 6
        color: on ? "#1F3159" : "#0F1A36"; border.color: on ? root.cyan : root.edge
        Label { id: chipText; anchors.centerIn: parent; text: parent.text; font.pixelSize: 12
                color: parent.on ? root.textColor : root.muted }
        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: parent.picked() }
    }

    // Filled, smoothed line chart. Each series is scaled to its own maximum.
    component AreaChart: Canvas {
        property var first: []
        property var second: []
        property color firstColor: root.blue
        property color secondColor: root.green
        property bool sharedScale: false
        property bool axes: true
        onFirstChanged: requestPaint()
        onSecondChanged: requestPaint()
        onWidthChanged: requestPaint()
        onHeightChanged: requestPaint()
        function peak(v) { return v.length ? Math.max(1, Math.max.apply(null, v)) * 1.1 : 1 }
        function series(ctx, v, top, c, left, right) {
            if (v.length < 2) return
            var w = width - left - right, h = height - (axes ? 18 : 6)
            function px(i) { return left + w * i / (v.length - 1) }
            function py(i) { return 6 + (h - 6) * (1 - v[i] / top) }
            function trace() {
                ctx.moveTo(px(0), py(0))
                for (var i = 1; i < v.length; i++) {
                    var mid = (px(i - 1) + px(i)) / 2
                    ctx.bezierCurveTo(mid, py(i - 1), mid, py(i), px(i), py(i))
                }
            }
            var fill = ctx.createLinearGradient(0, 0, 0, h)
            fill.addColorStop(0, Qt.rgba(c.r, c.g, c.b, 0.45))
            fill.addColorStop(1, Qt.rgba(c.r, c.g, c.b, 0.03))
            ctx.beginPath(); trace(); ctx.lineTo(px(v.length - 1), h); ctx.lineTo(px(0), h); ctx.closePath()
            ctx.fillStyle = fill; ctx.fill()
            ctx.beginPath(); trace()
            ctx.strokeStyle = c; ctx.lineWidth = 2; ctx.stroke()
        }
        onPaint: {
            var ctx = getContext("2d")
            ctx.reset()
            var left = axes ? 40 : 4, right = !axes ? 4 : second.length ? 40 : 8, h = height - (axes ? 18 : 6)
            var topA = peak(sharedScale ? first.concat(second) : first)
            var topB = sharedScale ? topA : peak(second)
            ctx.font = "10px 'Segoe UI'"
            for (var i = 0; axes && i <= 4; i++) {
                var y = 6 + (h - 6) * i / 4
                ctx.strokeStyle = "rgba(138,151,189,0.15)"; ctx.lineWidth = 1
                ctx.beginPath(); ctx.moveTo(left, y); ctx.lineTo(width - right, y); ctx.stroke()
                ctx.fillStyle = firstColor; ctx.textAlign = "right"
                ctx.fillText(Math.round(topA * (1 - i / 4)), left - 6, y + 3)
                if (second.length) {
                    ctx.fillStyle = secondColor; ctx.textAlign = "left"
                    ctx.fillText(Math.round(topB * (1 - i / 4)), width - right + 6, y + 3)
                }
            }
            series(ctx, first, topA, firstColor, left, right)
            series(ctx, second, topB, secondColor, left, right)
        }
    }

    component Ring: Item {
        property real share: -1          // 0..1, negative: unknown
        property string title; property string note
        property color accent: root.cyan
        height: 140
        onShareChanged: arc.requestPaint()
        Canvas {
            id: arc
            width: 92; height: 92; anchors.horizontalCenter: parent.horizontalCenter
            onPaint: {
                var ctx = getContext("2d")
                ctx.reset(); ctx.lineWidth = 9; ctx.lineCap = "round"
                ctx.strokeStyle = "#1D2D52"
                ctx.beginPath(); ctx.arc(46, 46, 39, 0, 2 * Math.PI); ctx.stroke()
                if (parent.share > 0) {
                    ctx.strokeStyle = parent.accent
                    ctx.beginPath()
                    ctx.arc(46, 46, 39, -Math.PI / 2, -Math.PI / 2 + 2 * Math.PI * Math.min(1, parent.share))
                    ctx.stroke()
                }
            }
        }
        Label { anchors.centerIn: arc; font.pixelSize: 18; font.bold: true
                text: parent.share < 0 ? "–" : Math.round(parent.share * 100) + " %" }
        Label { y: 98; width: parent.width; horizontalAlignment: Text.AlignHCenter; text: parent.title }
        Label { y: 117; width: parent.width; horizontalAlignment: Text.AlignHCenter; text: parent.note
                color: root.muted; font.pixelSize: 11 }
    }

    function pick(key, fallback) { return d[key] === undefined || d[key] === null ? fallback : d[key] }

    // plain list: name on the left, optional bar, value on the right
    component Rows: Column {
        property var model: []
        property bool bars: false
        spacing: 7
        Repeater {
            model: parent.model
            Item {
                width: parent.width; height: 16
                Label { width: parent.width * (bars ? 0.34 : 0.6); elide: Text.ElideRight; text: modelData.name
                        font.pixelSize: 12 }
                Rectangle {
                    visible: bars; x: parent.width * 0.36; y: 6; width: parent.width * 0.36; height: 6; radius: 3
                    color: "#1D2D52"
                    Rectangle { width: parent.width * (modelData.share || 0); height: 6; radius: 3
                                color: modelData.color || root.cyan }
                }
                Label { anchors.right: parent.right; text: modelData.value; color: root.muted; font.pixelSize: 12 }
            }
        }
    }

    Row {
        id: tabs
        spacing: 8
        Repeater {
            model: ["Modell", "Experten", "Slots", "Hardware", "Security"]
            Rectangle {
                width: Math.max(68, Math.min(100, (root.width - 270) / 5)); height: 32; radius: 8
                color: root.tab === index ? "#1F3159" : "transparent"
                border.color: root.tab === index ? root.cyan : root.edge
                Label { anchors.centerIn: parent; text: modelData; font.bold: root.tab === index }
                MouseArea { anchors.fill: parent; onClicked: root.tab = index }
            }
        }
        Label { y: 8; leftPadding: 8; text: "●  " + (root.d.engineTitle || "–"); color: root.cyan; font.bold: true }
        Label { visible: !!root.d.error; y: 8; text: "Fehler: " + root.d.error; color: "#FBBF24" }
    }

    Rectangle {                        // switch for the desktop window, top right of the tab row
        anchors.right: parent.right
        width: deskText.implicitWidth + 40; height: 32; radius: 8
        color: root.deskOpen ? "#1F3159" : deskArea.containsMouse ? "#17264A" : "transparent"
        border.color: root.deskOpen ? root.cyan : root.edge
        Rectangle { x: 12; anchors.verticalCenter: parent.verticalCenter; width: 9; height: 9; radius: 5
                    color: root.deskOpen ? "#34D399" : "transparent"; border.color: root.deskOpen ? "#34D399" : root.muted }
        Label { id: deskText; x: 28; anchors.verticalCenter: parent.verticalCenter; font.bold: root.deskOpen
                text: root.deskOpen ? "Desktop: an" : "Desktop: aus"; color: root.deskOpen ? root.textColor : root.muted }
        MouseArea { id: deskArea; anchors.fill: parent; hoverEnabled: true; onClicked: root.toggleDesk() }
    }

    // ---------------------------------------------------------------- experts and slots
    ViewBar {
        id: expertsBar
        visible: root.tab === 1
        y: 40; width: parent.width
        labels: ["Waben", "Matrix", "Zeitverlauf", "Netz", "Radar", "Galaxie", "Cockpit", "Datenfluss"]
        target: experts
        prefs: root.prefs.experts
        onChanged: function(values) { root.store("experts", values) }
    }
    ExpertsPage {
        id: experts
        visible: root.tab === 1
        anchors.fill: parent; anchors.topMargin: 76
        engineTitle: root.d.engineTitle || "Basalt"
        feed: root.d
    }
    ViewBar {
        id: slotsBar
        visible: root.tab === 2
        y: 40; width: parent.width
        labels: ["Karten", "Cockpit", "Datenfluss", "Puls"]
        target: slotViews
        prefs: root.prefs.slots
        onChanged: function(values) { root.store("slots", values) }
    }
    SlotsPage {
        id: slotViews
        visible: root.tab === 2
        anchors.fill: parent; anchors.topMargin: 76
        feed: root.d
    }

    // ---------------------------------------------------------------- hardware
    Flickable {
        visible: root.tab === 3
        anchors.fill: parent; anchors.topMargin: 42
        contentHeight: hardwarePage.height; clip: true
        Column {
            id: hardwarePage
            width: parent.width; spacing: 10
            Grid {
                id: powerRow
                width: parent.width; columns: width < 820 ? 2 : 4; spacing: 10
                readonly property real w: (width - (columns - 1) * 10) / columns
                Tile { width: powerRow.w; title: "Strom Grafikkarte"; value: root.pw.gpu || "–"; note: root.pw.gpuNote || ""
                       accent: root.green }
                Tile { width: powerRow.w; title: "Strom Mini-PC"; value: root.pw.mini || "–"; note: root.pw.miniNote || ""
                       accent: root.blue }
                Tile { width: powerRow.w; title: "PC (hochgerechnet)"; value: root.pw.pc || "–"; note: root.pw.pcNote || ""
                       accent: "#F59E0B" }
                Tile { width: powerRow.w; title: "Monitore"; value: root.pw.monitors || "–"; note: root.pw.monitorNote || ""
                       accent: "#14B8A6" }
                Tile { width: powerRow.w; title: "Gesamt jetzt"; value: root.pw.total || "–"; note: root.pw.totalNote || "" }
                Tile { width: powerRow.w; title: "Heute"; value: root.pw.today || "–"; note: root.pw.todayNote || ""
                       accent: root.violet }
                Tile { width: powerRow.w; title: "Dieser Monat"; value: root.pw.month || "–"; note: root.pw.monthNote || ""
                       accent: root.violet }
                Tile { width: powerRow.w; title: "Dieses Jahr"; value: root.pw.year || "–"; note: root.pw.yearNote || ""
                       accent: root.violet }
            }
            Flow {
                width: parent.width; spacing: 6
                Label { height: 24; verticalAlignment: Text.AlignVCenter; color: root.muted; font.pixelSize: 12; text: "Monitore" }
                Chip { text: "Auto"; on: !!root.pw.monitorAuto; onPicked: root.toggleMonitor("auto") }
                Repeater {
                    model: root.pw.monitorList || []
                    Chip { text: modelData.key; on: modelData.on; onPicked: root.toggleMonitor(modelData.key) }
                }
                Label { height: 24; verticalAlignment: Text.AlignVCenter; leftPadding: 12
                        color: root.muted; font.pixelSize: 12; text: "je ASUS " + (root.pw.asusWatts || "–") }
                Chip { text: "−"; onPicked: root.monitorStep("asus", -1) }
                Chip { text: "+"; onPicked: root.monitorStep("asus", 1) }
                Label { height: 24; verticalAlignment: Text.AlignVCenter; leftPadding: 12
                        color: root.muted; font.pixelSize: 12; text: "LG " + (root.pw.lgWatts || "–") }
                Chip { text: "−"; onPicked: root.monitorStep("lg", -1) }
                Chip { text: "+"; onPicked: root.monitorStep("lg", 1) }
                Label { height: 24; verticalAlignment: Text.AlignVCenter; leftPadding: 12
                        color: root.muted; font.pixelSize: 12; text: "Strompreis " + (root.pw.price || "–") }
                Chip { text: "−"; onPicked: root.priceStep(-1) }
                Chip { text: "+"; onPicked: root.priceStep(1) }
            }
            Card {
                id: history
                width: parent.width; height: 92 + rows.length * 20
                readonly property var rows: (root.period === 0 ? root.pw.days
                                             : root.period === 1 ? root.pw.months : root.pw.years) || []
                readonly property var heads: [["Tag", "Monat", "Jahr"][root.period], "PC kWh", "Monitore kWh",
                                              "Gesamt kWh", "Kosten", "Laufzeit"]
                Label { x: 14; y: 12; text: "Verbrauch"; font.bold: true }
                Row {
                    anchors.right: parent.right; anchors.rightMargin: 12; y: 8; spacing: 6
                    Repeater {
                        model: ["Tage", "Monate", "Jahre"]
                        Chip { text: modelData; on: root.period === index; onPicked: root.period = index }
                    }
                    Chip { text: "CSV exportieren"; onPicked: root.exportPower() }
                }
                Column {
                    x: 14; y: 40; width: parent.width - 28
                    Repeater {
                        model: [history.heads].concat(history.rows)
                        Row {
                            id: line
                            readonly property var cells: modelData
                            readonly property bool head: index === 0
                            Repeater {
                                model: line.cells
                                Label { width: (history.width - 28) / 6; height: 20; text: modelData
                                        horizontalAlignment: index === 0 ? Text.AlignLeft : Text.AlignRight
                                        color: line.head ? root.muted : root.textColor; font.pixelSize: 12 }
                            }
                        }
                    }
                }
                Label { x: 14; anchors.bottom: parent.bottom; anchors.bottomMargin: 6; font.pixelSize: 11
                        color: root.pw.dbError ? "#FBBF24" : root.muted
                        text: root.pw.dbError ? "Datenbank: " + root.pw.dbError
                              : "PC und Monitore sind Schätzwerte; gezählt wird nur, solange Local AI Start läuft. * alter Wert, nur CPU+GPU." }
            }
            Grid {
                width: parent.width; columns: 4; spacing: 10
                Repeater {
                    model: root.hw.tiles || []
                    Card {
                        width: (hardwarePage.width - 30) / 4; height: 112
                        Label { x: 10; y: 8; text: modelData.title; color: root.muted; font.pixelSize: 12 }
                        Label { x: 10; y: 26; text: modelData.value; font.pixelSize: 20; font.bold: true }
                        AreaChart { x: 4; y: 50; width: parent.width - 8; height: 50; axes: false
                                    first: modelData.history; firstColor: modelData.color }
                        Label { x: 10; y: 92; width: parent.width - 16; elide: Text.ElideRight
                                text: modelData.note; color: root.muted; font.pixelSize: 11 }
                    }
                }
            }
            Card {
                width: parent.width; height: 160
                Label { x: 14; y: 10; text: "CPU-Kerne (logisch)"; font.bold: true }
                Row {
                    x: 14; y: 34; spacing: 4
                    Repeater {
                        model: root.hw.cores || []
                        Column {
                            spacing: 3
                            readonly property real w: (hardwarePage.width - 28) / Math.max(1, root.hw.cores.length) - 4
                            Rectangle {
                                width: parent.w; height: 98; radius: 4; color: "#1D2D52"
                                Rectangle { anchors.bottom: parent.bottom; width: parent.width
                                            height: parent.height * modelData; radius: 4; color: "#22C55E" }
                            }
                            Label { width: parent.w; horizontalAlignment: Text.AlignHCenter; text: index
                                    color: root.muted; font.pixelSize: 10 }
                        }
                    }
                }
            }
            Row {
                width: parent.width; spacing: 10
                Card {
                    width: (parent.width - 10) / 2; height: 160
                    Label { x: 14; y: 10; text: "Speicher"; font.bold: true }
                    Rows { x: 14; y: 40; width: parent.width - 28; spacing: 14; bars: true; model: root.hw.bars || [] }
                    Label { x: 14; y: 134; text: root.hw.gpuName || ""; color: root.muted; font.pixelSize: 11 }
                }
                Card {
                    width: (parent.width - 10) / 2; height: 160
                    Label { x: 14; y: 10; text: "Top-Prozesse (CPU)"; font.bold: true }
                    Rows { x: 14; y: 40; width: parent.width - 28; bars: true; model: root.hw.processes || [] }
                }
            }
            Card {
                width: parent.width; height: 150
                Label { x: 14; y: 10; text: "Netzwerk in KB/s (letzte 60 Messungen)"; font.bold: true }
                Row {
                    anchors.right: parent.right; anchors.rightMargin: 14; y: 11; spacing: 14
                    Label { text: "● Download"; color: root.blue; font.pixelSize: 11 }
                    Label { text: "● Upload"; color: root.green; font.pixelSize: 11 }
                }
                AreaChart { x: 8; y: 34; width: parent.width - 16; height: parent.height - 40; sharedScale: true
                            first: root.hw.down || []; second: root.hw.up || [] }
            }
        }
    }

    // ---------------------------------------------------------------- security
    Flickable {
        visible: root.tab === 4
        anchors.fill: parent; anchors.topMargin: 42
        contentHeight: securityPage.height; clip: true
        Column {
            id: securityPage
            width: parent.width; spacing: 10
            Grid {
                width: parent.width; columns: 2; spacing: 10
                Repeater {
                    model: root.sec.checks || []
                    Card {
                        width: (securityPage.width - 10) / 2; height: 62
                        readonly property color tone: ({ ok: "#34D399", warn: "#FBBF24", bad: "#F87171" })[modelData.state] || root.muted
                        Rectangle { x: 12; anchors.verticalCenter: parent.verticalCenter; width: 14; height: 14
                                    radius: 7; color: parent.tone }
                        Label { x: 36; y: 12; width: parent.width - 44; elide: Text.ElideRight; text: modelData.title
                                font.bold: true }
                        Label { x: 36; y: 34; width: parent.width - 44; elide: Text.ElideRight; text: modelData.text
                                color: root.muted; font.pixelSize: 12 }
                    }
                }
            }
            Card {
                width: parent.width; height: Math.max(70, listeners.height + 52)
                Label { x: 14; y: 10; text: "Lauscht auf allen Netzwerkschnittstellen"; font.bold: true }
                Rows { id: listeners; x: 14; y: 40; width: parent.width - 28; model: root.sec.listeners || [] }
            }
            Card {
                width: parent.width; height: Math.max(70, external.height + 52)
                Label { x: 14; y: 10; text: "Internet-Verbindungen (basalt, strata, claude, python)"; font.bold: true }
                Rows { id: external; x: 14; y: 40; width: parent.width - 28; model: root.sec.external || [] }
            }
            Label { width: parent.width; wrapMode: Text.WordWrap; color: root.muted; font.pixelSize: 11
                    text: "Nur Anzeige. Beenden, Sperren und Scans bleiben im Security-Bereich des AI Hub." }
        }
    }

    // ---------------------------------------------------------------- model
    Column {
        visible: root.tab === 0
        anchors.fill: parent; anchors.topMargin: 42
        spacing: 10

        Row {
            id: tiles
            width: parent.width; spacing: 10
            readonly property real w: (width - 30) / 4
            Tile { width: tiles.w; title: "Server"; value: root.pick("state", "–"); note: root.pick("stateNote", "")
                   accent: root.green }
            Tile { width: tiles.w; title: "Token-Tempo"; value: root.pick("speed", "–"); note: root.pick("ttft", "") }
            Tile { width: tiles.w; title: "Prompt-Cache"; value: root.pick("cache", "–"); note: "letzte Anfrage"
                   accent: root.blue }
            Tile { width: tiles.w; title: "Requests"; value: root.pick("count", "–"); note: root.pick("countNote", "")
                   accent: root.violet }
        }

        Card {
            width: parent.width
            height: Math.max(170, parent.height - tiles.height - lower.height - 20)
            Label { x: 14; y: 10; text: "Token-Leistung (letzte Anfragen)"; font.bold: true }
            Row {
                anchors.right: parent.right; anchors.rightMargin: 14; y: 11; spacing: 14
                Label { text: "● Generierung tok/s"; color: root.green; font.pixelSize: 11 }
                Label { text: "● Prompt tok/s"; color: root.blue; font.pixelSize: 11 }
            }
            AreaChart {
                x: 8; y: 34; width: parent.width - 16; height: parent.height - 40
                first: root.pick("prompt", []); second: root.pick("decode", [])
            }
        }

        Row {
            id: lower
            width: parent.width; height: 160; spacing: 10
            Card {
                width: (parent.width - 10) / 2; height: parent.height
                Label { x: 14; y: 10; text: "Experten"; font.bold: true }
                Ring { anchors.horizontalCenter: parent.horizontalCenter; y: 36; width: 180
                       title: "im VRAM"; share: root.pick("experts", -1); note: ""; accent: root.violet }
            }
            Card {
                width: (parent.width - 10) / 2; height: parent.height
                Label { x: 14; y: 10; text: "Kontext-Belegung"; font.bold: true }
                Column {
                    x: 14; y: 40; width: parent.width - 28; spacing: 14
                    Repeater {
                        model: root.pick("slots", [])
                        Column {
                            width: parent.width; spacing: 5
                            Label { text: modelData.name + "  ·  " + modelData.text; font.pixelSize: 12 }
                            Rectangle {
                                width: parent.width; height: 8; radius: 4; color: "#1D2D52"
                                Rectangle { width: parent.width * modelData.share; height: 8; radius: 4; color: root.cyan }
                            }
                        }
                    }
                }
                Rectangle {
                    anchors.right: parent.right; anchors.bottom: parent.bottom; anchors.margins: 10
                    width: 130; height: 30; radius: 8; color: "transparent"
                    border.color: area.containsMouse ? root.cyan : root.edge
                    Label { anchors.centerIn: parent; text: "Konsole öffnen"; font.pixelSize: 12 }
                    MouseArea { id: area; anchors.fill: parent; hoverEnabled: true; onClicked: root.openConsole() }
                }
            }
        }
    }
}
