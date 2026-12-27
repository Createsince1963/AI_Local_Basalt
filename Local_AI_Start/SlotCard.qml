// One slot of the server: last request, context, drafting and expert lookups.
import QtQuick

Rectangle {
    id: card
    property var slot_: ({})
    readonly property color muted: "#8696B3"
    radius: 10; color: "#111B36"; border.color: "#1F2A44"

    component Head: Text { color: "#8696B3"; font.pixelSize: 11; font.letterSpacing: 1.5; font.bold: true }
    component Figure: Text { color: "#E8EFFB"; font.pixelSize: 14 }
    component Lines: Column {
        id: lines
        property var model: []
        spacing: 4
        Repeater {
            model: lines.model
            Item {
                width: lines.width; height: 16
                Text { text: modelData[0]; color: "#8696B3"; font.pixelSize: 12 }
                Text { anchors.right: parent.right; text: modelData[1]; color: "#E8EFFB"; font.pixelSize: 12 }
            }
        }
    }

    Column {
        x: 14; y: 12; width: parent.width - 28; spacing: 8
        Text { text: card.slot_.title || ""; color: "#E8EFFB"; font.pixelSize: 14; font.bold: true }

        Head { text: "LETZTE ANFRAGE" }
        Text { text: (card.slot_.speed || "–") + " <font size='2' color='#8696B3'>tok/s</font>"; color: "#E8EFFB"
               textFormat: Text.StyledText; font.pixelSize: 26 }
        Lines { width: parent.width; model: card.slot_.last || [] }

        Head { text: "KONTEXT"; topPadding: 6 }
        Figure { text: card.slot_.context || "" }
        Rectangle {
            width: parent.width; height: 7; radius: 3; color: "#1D2D52"
            Rectangle { width: parent.width * (card.slot_.contextShare || 0); height: 7; radius: 3; color: "#C3CBDA" }
        }
        Lines { width: parent.width; model: card.slot_.cache || [] }

        Head { text: "DRAFTING"; topPadding: 6 }
        Figure { text: card.slot_.drafting || "" }
        Row {
            height: 36; spacing: 3
            Repeater {
                model: card.slot_.accept || []
                Rectangle {
                    anchors.bottom: parent.bottom; color: "#7F8999"; radius: 1
                    width: (card.width - 28) / Math.max(1, card.slot_.accept.length) - 3
                    height: Math.max(2, 36 * modelData)
                }
            }
        }

        Head { text: "EXPERTEN-ZUGRIFFE"; topPadding: 6 }
        Figure { text: card.slot_.experts || "" }
        Column {
            spacing: -2
            Repeater {
                model: 3
                Row {
                    readonly property int line: index
                    x: line % 2 ? 7 : 0; spacing: 1
                    Repeater {
                        model: 18
                        Text { text: "⬢"; font.pixelSize: 14
                               color: (parent.line * 18 + index) < Math.round((card.slot_.vram || 0) * 54) ? "#C3CBDA" : "#4A5468" }
                    }
                }
            }
        }
        Lines { width: parent.width; model: card.slot_.lookups || [] }
    }
}
