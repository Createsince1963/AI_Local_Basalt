// Shown while the model writes questions. Only transforms and opacity are animated, so it stays cheap.
import QtQuick

Item {
    id: page
    property string stage: "write"      // language, write, check
    property string detail: ""
    property int done: 0
    property int total: 0
    property bool english: false
    property bool active: false         // false while hidden: stops every animation
    property bool stepsShown: true      // the school has only one step and shows none
    property var ownTips: []            // tips of the school instead of the quiz tips

    readonly property color cyan: "#22D3EE"
    readonly property color violet: "#8B5CF6"
    readonly property color ink: "#E8EFFB"
    readonly property color muted: "#8A97BD"
    readonly property var steps: [{ key: "language", name: english ? "Check language" : "Sprache prüfen" },
                                  { key: "write", name: english ? "Write questions" : "Fragen schreiben" },
                                  { key: "check", name: english ? "Cross-check answers" : "Antworten gegenprüfen" }]
    readonly property var tips: ownTips.length ? ownTips : english ? [
        "An octopus has three hearts.",
        "A day on Venus lasts longer than its year.",
        "Botanically, bananas are berries.",
        "Every new question has to pass the AI's cross-check before you see it.",
        "Tip: save your jokers for the hard steps.",
        "Tip: the AI can be wrong too. Trust your head.",
        "Light needs a good eight minutes from the sun to the earth."] : [
        "Ein Oktopus hat drei Herzen.",
        "Auf der Venus dauert ein Tag länger als ein Jahr.",
        "Bananen zählen botanisch zu den Beeren.",
        "Jede Frage muss einen Gegencheck der KI bestehen, bevor du sie siehst.",
        "Tipp: Spare dir die Joker für die schweren Stufen auf.",
        "Tipp: Auch die KI kann sich irren. Vertraue deinem Kopf.",
        "Licht braucht von der Sonne zur Erde gut acht Minuten."]
    property int tip: 0
    property int seconds: 0

    onActiveChanged: if (active) { seconds = 0; tip = Math.floor(Math.random() * tips.length) }
    Timer { interval: 1000; repeat: true; running: page.active; onTriggered: page.seconds++ }
    Timer { interval: 6000; repeat: true; running: page.active; onTriggered: page.tip = (page.tip + 1) % page.tips.length }

    Rectangle {
        anchors.fill: parent; radius: 14; border.color: "#22305A"; clip: true
        gradient: Gradient {
            GradientStop { position: 0; color: "#0E182E" }
            GradientStop { position: 1; color: "#14244A" }
        }

        Repeater {                                   // question marks and letters drifting upwards
            model: 14
            Text {
                id: drifter
                required property int index
                readonly property real launchY: parent.height + 20
                x: (index * 137) % Math.max(1, parent.width - 30)
                y: launchY
                text: ["?", "A", "?", "B", "!", "C", "?", "D"][index % 8]
                color: index % 2 ? page.cyan : page.violet
                opacity: 0.22; font.pixelSize: 18 + (index * 7) % 26; font.bold: true
                YAnimator on y { from: drifter.launchY; to: -50; duration: 7000 + (index % 5) * 1500
                                 loops: Animation.Infinite; running: page.active }
            }
        }

        Column {
            anchors.centerIn: parent
            spacing: 18

            Item {                                   // AI core with orbiting dots
                width: 170; height: 170; anchors.horizontalCenter: parent.horizontalCenter
                Repeater {
                    model: 3
                    Item {
                        required property int index
                        anchors.fill: parent
                        Rectangle {
                            anchors.centerIn: parent; width: 100 + index * 34; height: width; radius: width / 2
                            color: "transparent"; border.color: "#2C3D6E"
                        }
                        Item {
                            anchors.fill: parent
                            RotationAnimator on rotation { from: index * 120; to: index * 120 + (index % 2 ? -360 : 360)
                                duration: 1800 + index * 900; loops: Animation.Infinite; running: page.active }
                            Rectangle {
                                width: 12 - index * 2; height: width; radius: width / 2
                                x: parent.width / 2 - width / 2; y: parent.height / 2 - (50 + index * 17) - height / 2
                                color: index === 1 ? page.violet : page.cyan
                            }
                        }
                    }
                }
                Rectangle {
                    anchors.centerIn: parent; width: 78; height: 78; radius: 39; color: "#1F3159"
                    border.color: page.cyan; border.width: 2
                    Text { anchors.centerIn: parent; text: "AI"; color: page.cyan; font.pixelSize: 30; font.bold: true }
                    SequentialAnimation on scale {
                        running: page.active; loops: Animation.Infinite
                        NumberAnimation { to: 1.12; duration: 700; easing.type: Easing.InOutSine }
                        NumberAnimation { to: 1.0; duration: 700; easing.type: Easing.InOutSine }
                    }
                }
            }

            Row {                                    // the three steps, the running one glows
                anchors.horizontalCenter: parent.horizontalCenter; spacing: 10
                visible: page.stepsShown
                Repeater {
                    model: page.steps
                    Rectangle {
                        required property var modelData
                        readonly property bool current: modelData.key === page.stage
                        width: label.implicitWidth + 28; height: 34; radius: 17
                        color: current ? "#1F3159" : "transparent"
                        border.color: current ? page.cyan : "#22305A"
                        Text { id: label; anchors.centerIn: parent; text: modelData.name; font.pixelSize: 14
                               color: parent.current ? page.ink : page.muted; font.bold: parent.current }
                    }
                }
            }

            Text { anchors.horizontalCenter: parent.horizontalCenter; text: page.detail; color: page.ink
                   font.pixelSize: 19; font.bold: true }

            Flow {                                   // one tile per question, lit when it is ready
                width: Math.min(page.total * 30, page.width - 60); spacing: 6
                anchors.horizontalCenter: parent.horizontalCenter
                Repeater {
                    model: page.total
                    Rectangle {
                        required property int index
                        width: 24; height: 24; radius: 6
                        color: index < page.done ? "#22C55E" : "#1D2D52"
                        Text { anchors.centerIn: parent; text: index < page.done ? "✔" : "?"
                               color: index < page.done ? "#06140B" : page.muted; font.pixelSize: 13 }
                    }
                }
            }

            Text { anchors.horizontalCenter: parent.horizontalCenter; color: page.muted; font.pixelSize: 13
                   text: (page.english ? "for " : "seit ") + Math.floor(page.seconds / 60) + ":" + ("0" + page.seconds % 60).slice(-2) + " min" }
            Text { anchors.horizontalCenter: parent.horizontalCenter; color: page.cyan; font.pixelSize: 15
                   width: Math.min(560, page.width - 40); wrapMode: Text.WordWrap
                   horizontalAlignment: Text.AlignHCenter; text: page.tips[page.tip] }
        }
    }
}
