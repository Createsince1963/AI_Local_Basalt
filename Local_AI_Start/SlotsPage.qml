// Slot views, switchable: cards, cockpit, data flow and pulse.
// The history is kept here (one sample per change), so it also fills while another tab is open.
import QtQuick

Item {
    id: page
    property var cards: []
    property int view: 0              // 0 cards, 1 cockpit, 2 data flow, 3 pulse
    property real phase: 0             // animation clock in seconds
    property var history: []          // per slot: list of {speed, context, vram, drafting}
    property var seen: []             // per slot: signature of the last recorded sample
    readonly property int keep: 60
    property bool compact: false      // tile in the desktop window: a narrow tile shows one slot only
    property int tick: 40             // animation interval in ms
    property var feed: null            // live data from outside
    function take() {
        if (!feed) return
        cards = feed.slotCards || []
    }
    onFeedChanged: take()
    readonly property var shown: {    // indices of the slots that are drawn
        var all = cards.map(function(_, i) { return i })
        if (!compact || width >= 760 || all.length < 2) return all
        var busy = all.filter(function(i) { return cards[i].raw && cards[i].raw.busy })
        return [busy.length ? busy[0] : 0]
    }
    readonly property color textColor: "#E8EFFB"
    readonly property color muted: "#8A97BD"
    readonly property color cyan: "#22D3EE"
    readonly property color blue: "#3B82F6"
    readonly property color violet: "#8B5CF6"

    // figures arrive formatted in German style: "1.234,5 ..."
    function num(s) {
        var v = parseFloat(String(s || "").replace(/\./g, "").replace(",", "."))
        return isNaN(v) ? 0 : v
    }
    function values(c) {
        var d = String(c.drafting || "")
        return { speed: num(c.speed), context: c.contextShare || 0, vram: c.vram || 0,
                 drafting: d.indexOf("%") > 0 ? num(d) / 100 : 0 }
    }
    function record() {
        var h = history.slice(), s = seen.slice(), changed = false
        for (var i = 0; i < cards.length; i++) {
            var v = values(cards[i])
            if (!v.speed) continue
            var key = JSON.stringify([v, cards[i].last])
            if (s[i] === key) continue
            s[i] = key; h[i] = (h[i] || []).concat([v]).slice(-keep); changed = true
        }
        if (changed) { history = h; seen = s }
    }
    function peakSpeed() {
        var top = 200
        history.forEach(function(list) { (list || []).forEach(function(v) { top = Math.max(top, v.speed) }) })
        return top
    }
    onCardsChanged: record()

    component Label: Text { color: page.textColor; font.family: "Segoe UI"; font.pixelSize: 13 }

    Label {
        visible: !page.cards.length
        anchors.centerIn: parent; text: "Noch keine Slot-Daten vom Server"; color: page.muted
    }

    Item {
        id: body
        anchors.fill: parent
        readonly property real colW: (width - 10 * (page.shown.length - 1)) / Math.max(1, page.shown.length)

        // ------------------------------------------------------------ cards
        Row {
            visible: page.view === 0
            height: parent.height; spacing: 10
            Repeater {
                model: page.shown
                SlotCard { slot_: page.cards[modelData] || ({}); width: body.colW; height: body.height }
            }
        }

        // ------------------------------------------------------------ cockpit, data flow, pulse
        Row {
            visible: page.view > 0
            height: parent.height; spacing: 10
            Repeater {
                model: page.shown
                SlotScene {
                    width: body.colW; height: body.height
                    view: page.view; phase: page.phase
                    card: page.cards[modelData] || ({})
                    past: page.history[modelData] || []
                }
            }
        }
    }

    // runs only while an animated view is on screen; faster while a slot is working
    Timer {
        interval: page.tick; repeat: true
        running: page.visible && page.view > 0 && page.cards.length > 0
        onTriggered: page.phase += page.cards.some(function(c) { return c.raw && c.raw.busy }) ? 0.04 : 0.012
    }
}
