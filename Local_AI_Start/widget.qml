// Desktop window: small buttons pick the visualisations, up to four in a grid when the window is large enough.
import QtQuick

Rectangle {
    id: win
    color: "#0A1024"; radius: 14; border.color: "#2A3D6B"
    property var d: ({})
    property var picked: [7, 9]        // view ids, oldest first: 0..7 experts, 8..11 slots
    property int zmode: 0              // 0 normal, 1 on top, 2 behind other windows
    property bool saving: false        // slower animation
    property string hardware: ""       // detected graphics cards and processor
    property string graphics: "–"
    signal closeRequested()
    signal moveRequested()
    signal resizeRequested()
    signal layerRequested(int value)
    signal graphicsRequested()
    signal prefsChanged()

    readonly property var names: ["Waben", "Matrix", "Verlauf", "Netz", "Radar", "Galaxie", "Cockpit", "Fluss",
                                  "Karten", "Cockpit", "Fluss", "Puls"]
    readonly property int cols: Math.max(1, Math.min(2, Math.floor((width - 16) / 440)))
    readonly property int rows: Math.max(1, Math.min(2, Math.floor((height - bar.height - 16) / 390)))
    readonly property int capacity: cols * rows
    readonly property var shown: picked.slice(-capacity)

    function toggle(id) {
        var p = shown.slice(), at = p.indexOf(id)
        if (at >= 0) { if (p.length > 1) p.splice(at, 1) }
        else { p.push(id); p = p.slice(-capacity) }
        picked = p
        prefsChanged()
    }

    component Key: Rectangle {
        id: key
        property string label
        property bool on: false
        property color accent: "#22D3EE"
        signal hit()
        width: caption.implicitWidth + 16; height: 22; radius: 6
        color: on ? "#1F3159" : area.containsMouse ? "#17264A" : "#0F1A36"
        border.color: on ? accent : "#22305A"
        Text { id: caption; anchors.centerIn: parent; text: key.label; color: "#E8EFFB"; font.pixelSize: 11
               font.bold: key.on }
        MouseArea { id: area; anchors.fill: parent; hoverEnabled: true; onClicked: key.hit() }
    }

    MouseArea {                        // drag the window by any free spot of the bar
        width: parent.width; height: bar.height + 8
        onPressed: win.moveRequested()
    }
    Column {
        id: bar
        x: 8; y: 8; width: parent.width - 16; spacing: 4
        Item {
            width: parent.width; height: 22
            Text { y: 3; text: "AI  Local AI  ·  " + (win.d.engineTitle || "–"); color: "#35D0FF"; font.bold: true
                   font.pixelSize: 12 }
            Row {
                anchors.right: parent.right; spacing: 4
                Key { label: "Grafik: " + win.graphics; onHit: win.graphicsRequested() }
                Key { label: "Sparmodus"; on: win.saving; onHit: { win.saving = !win.saving; win.prefsChanged() } }
                Key { label: ["Normal", "Vorne", "Hinten"][win.zmode]; on: win.zmode > 0
                      onHit: win.layerRequested((win.zmode + 1) % 3) }
                Key { label: "✕"; onHit: win.closeRequested() }
            }
        }
        Text { width: parent.width; text: win.hardware; visible: text !== ""; color: "#8FD8F5"; font.pixelSize: 11
               elide: Text.ElideRight }
        Flow {
            width: parent.width; spacing: 4
            Text { text: "Experten"; color: "#8A97BD"; font.pixelSize: 11; height: 22; verticalAlignment: Text.AlignVCenter }
            Repeater {
                model: 8
                Key { label: win.names[index]; on: win.shown.indexOf(index) >= 0; onHit: win.toggle(index) }
            }
            Text { text: "  Slots"; color: "#8A97BD"; font.pixelSize: 11; height: 22; verticalAlignment: Text.AlignVCenter }
            Repeater {
                model: 4
                Key { label: win.names[8 + index]; accent: "#8B5CF6"; on: win.shown.indexOf(8 + index) >= 0
                      onHit: win.toggle(8 + index) }
            }
        }
    }

    Item {
        id: area_
        x: 8; y: bar.y + bar.height + 6; width: parent.width - 16; height: parent.height - y - 8
        Repeater {
            model: 4                   // the tiles live on, so their history keeps filling
            Item {
                id: tile
                readonly property int n: win.shown.length
                readonly property int view: index < n ? win.shown[index] : -1
                readonly property int across: n < 2 ? 1 : win.cols
                readonly property int down: Math.max(1, Math.ceil(n / across))
                readonly property bool wide: index === n - 1 && n % across === 1 && across > 1
                visible: view >= 0
                x: (index % across) * (width + 8)
                y: Math.floor(index / across) * (height + 8)
                width: wide ? area_.width : (area_.width - 8 * (across - 1)) / across
                height: (area_.height - 8 * (down - 1)) / down
                clip: true
                ExpertsPage {
                    anchors.fill: parent; compact: true; tick: win.saving ? 200 : 50
                    visible: tile.view >= 0 && tile.view < 8
                    view: Math.max(0, Math.min(7, tile.view))
                    feed: win.d
                    engineTitle: win.d.engineTitle || "Basalt"
                }
                SlotsPage {
                    anchors.fill: parent; compact: true; tick: win.saving ? 200 : 40
                    visible: tile.view >= 8
                    view: Math.max(0, tile.view - 8)
                    feed: win.d
                }
            }
        }
    }

    Text {                             // resize grip
        anchors.right: parent.right; anchors.bottom: parent.bottom; anchors.margins: 2
        text: "◢"; color: "#4A63A0"; font.pixelSize: 14
        MouseArea { anchors.fill: parent; anchors.margins: -6; cursorShape: Qt.SizeFDiagCursor
                    onPressed: win.resizeRequested() }
    }
}
