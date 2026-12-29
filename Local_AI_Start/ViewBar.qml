// One row of view buttons. Drag a button to reorder it; the first three rotate in a loop.
// The loop only runs while one of those three is shown, so any other view stays until you leave it.
// 0 s = no rotation: the chosen view stays and keeps showing the incoming values.
import QtQuick

Item {
    id: bar
    property var labels: []            // names in view-id order
    property var target                // item with an int property "view"
    property var prefs                 // saved {order, loop, seconds}
    property var order: []             // view ids from left to right
    property bool loop: true
    property int seconds: 10
    signal changed(var values)

    readonly property var steps: [0, 3, 5, 8, 10, 15, 20, 30, 60]
    readonly property bool still: seconds === 0
    readonly property int gap: 4
    readonly property real slotW: Math.min(96, (width - 112 - gap * labels.length) / Math.max(1, labels.length))
    readonly property int current: target ? target.view : 0
    height: 30

    function validOrder(o) {
        return !!o && o.length === labels.length && labels.every(function(_, i) { return o.indexOf(i) >= 0 })
    }
    function load() {
        var p = prefs || {}
        order = validOrder(p.order) ? p.order.slice() : labels.map(function(_, i) { return i })
        loop = p.loop === undefined ? true : p.loop
        seconds = steps.indexOf(p.seconds) >= 0 ? p.seconds : 10
        if (target && order.length) target.view = order[0]
        arm()
    }
    function save() { changed({ order: order, loop: loop, seconds: seconds }) }
    function arm() {
        clock.stop()
        clock.progress = 0
        var pos = order.indexOf(current)
        if (visible && loop && !still && pos >= 0 && pos < 3) clock.start()
    }
    function move(id, to) {
        var o = order.filter(function(v) { return v !== id })
        o.splice(Math.max(0, Math.min(o.length, to)), 0, id)
        order = o
        save(); arm()
    }
    function step(dir) {
        var i = Math.max(0, Math.min(steps.length - 1, steps.indexOf(seconds) + dir))
        seconds = steps[i]
        save(); arm()
    }

    onPrefsChanged: load()
    onCurrentChanged: arm()
    onVisibleChanged: arm()
    Component.onCompleted: load()

    NumberAnimation {
        id: clock
        property real progress: 0
        target: clock; property: "progress"; from: 0; to: 1; duration: bar.seconds * 1000
        onFinished: {
            var pos = bar.order.indexOf(bar.current)
            bar.target.view = bar.order[(pos + 1) % 3]
        }
    }

    Repeater {
        model: bar.labels
        Rectangle {
            id: chip
            readonly property int pos: bar.order.indexOf(index)
            readonly property bool active: bar.current === index
            readonly property real home: Math.max(0, pos) * (bar.slotW + bar.gap)
            width: bar.slotW; height: 28; radius: 8
            x: home; z: mouse.drag.active ? 2 : 0
            color: mouse.drag.active ? "#2A4580" : active ? "#1F3159" : "#0F1A36"
            border.color: active || mouse.drag.active ? "#22D3EE" : "#22305A"
            Behavior on x { enabled: !mouse.drag.active; NumberAnimation { duration: 150 } }
            Text {
                anchors.centerIn: parent; width: parent.width - 4; horizontalAlignment: Text.AlignHCenter
                text: modelData; color: "#E8EFFB"; elide: Text.ElideRight
                font.pixelSize: bar.slotW < 72 ? 11 : 12; font.bold: chip.active
            }
            Rectangle {      // marks the looping three; fills while this view is waiting to be replaced
                visible: bar.loop && !bar.still && chip.pos < 3
                x: 6; y: parent.height - 4; height: 2; radius: 1; color: "#22405F"; width: parent.width - 12
                Rectangle { height: 2; radius: 1; color: "#22D3EE"
                            width: parent.width * (chip.active ? clock.progress : 0) }
            }
            MouseArea {
                id: mouse
                anchors.fill: parent; cursorShape: Qt.PointingHandCursor
                property bool dragged: false
                drag.target: chip; drag.axis: Drag.XAxis; drag.threshold: 8; drag.smoothed: false
                drag.minimumX: 0; drag.maximumX: (bar.labels.length - 1) * (bar.slotW + bar.gap)
                drag.onActiveChanged: if (drag.active) dragged = true
                onPressed: dragged = false
                onReleased: {
                    if (!dragged) return
                    var to = Math.round(chip.x / (bar.slotW + bar.gap))
                    chip.x = Qt.binding(function() { return chip.home })
                    bar.move(index, to)
                }
                onClicked: if (!dragged) { bar.target.view = index; bar.arm() }
            }
        }
    }

    Row {
        anchors.right: parent.right; spacing: 2
        Rectangle {
            width: 28; height: 28; radius: 8
            color: bar.loop && !bar.still ? "#1F3159" : "#0F1A36"; border.color: bar.loop && !bar.still ? "#22D3EE" : "#22305A"
            Text { anchors.centerIn: parent; text: "⟳"; color: bar.loop && !bar.still ? "#22D3EE" : "#8A97BD"; font.pixelSize: 15 }
            MouseArea { anchors.fill: parent; onClicked: { bar.loop = !bar.loop; bar.save(); bar.arm() } }
        }
        Repeater {
            model: ["−", bar.seconds + " s", "+"]
            Rectangle {
                width: index === 1 ? 36 : 20; height: 28; radius: 6
                opacity: bar.loop || bar.still ? 1 : 0.45
                color: index === 1 ? "transparent" : "#0F1A36"; border.color: index === 1 ? "transparent" : "#22305A"
                Text { anchors.centerIn: parent; text: modelData; color: "#E8EFFB"; font.pixelSize: 12 }
                MouseArea { anchors.fill: parent; enabled: index !== 1; onClicked: bar.step(index - 1) }
            }
        }
    }
}
