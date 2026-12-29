// One slot drawn as a scene: 1 cockpit (gauge), 2 data flow (prompt to output), 3 pulse (curve and timeline).
// Every figure comes from card.raw (live_view.py) and the history kept by SlotsPage.qml.
import QtQuick

Rectangle {
    id: scene
    property var card: ({})
    property var past: []
    property int view: 1
    property real phase: 0
    radius: 14; border.color: (card.raw && card.raw.busy) ? "#22D3EE" : "#22305A"; clip: true
    gradient: Gradient {
        GradientStop { position: 0; color: "#0B1428" }
        GradientStop { position: 1; color: "#132247" }
    }
    onCardChanged: canvas.requestPaint()
    onPastChanged: canvas.requestPaint()
    onViewChanged: canvas.requestPaint()
    onPhaseChanged: canvas.requestPaint()

    Canvas {
        id: canvas
        anchors.fill: parent
        onWidthChanged: requestPaint()
        onHeightChanged: requestPaint()
        onVisibleChanged: requestPaint()

        readonly property string cyan: "34,211,238"
        readonly property string blue: "59,130,246"
        readonly property string violet: "139,92,246"
        readonly property string green: "34,197,94"
        readonly property string slate: "100,116,160"

        function rgba(c, a) { return "rgba(" + c + "," + a + ")" }
        // gradient colour cyan -> blue -> violet at t = 0..1
        function mix(t, a) {
            var p = [[34, 211, 238], [59, 130, 246], [139, 92, 246]]
            var k = t < 0.5 ? 0 : 1, u = (t - k * 0.5) * 2
            var v = p[k].map(function(x, i) { return Math.round(x + (p[k + 1][i] - x) * u) })
            return rgba(v.join(","), a)
        }
        function fmt(v, d) {
            var t = Number(v || 0).toFixed(d || 0).split(".")
            t[0] = t[0].replace(/\B(?=(\d{3})+(?!\d))/g, ".")
            return t.join(",")
        }
        function text(ctx, s, x, y, size, color, align, bold) {
            ctx.font = (bold ? "bold " : "") + Math.round(size) + "px 'Segoe UI'"
            ctx.fillStyle = color; ctx.textAlign = align || "left"; ctx.fillText(s, x, y)
        }
        function disc(ctx, x, y, r, fill) {
            ctx.beginPath(); ctx.arc(x, y, Math.max(0, r), 0, 2 * Math.PI); ctx.fillStyle = fill; ctx.fill()
        }
        function box(ctx, x, y, w, h, r, fill, stroke) {
            ctx.beginPath()
            ctx.moveTo(x + r, y)
            ctx.arcTo(x + w, y, x + w, y + h, r); ctx.arcTo(x + w, y + h, x, y + h, r)
            ctx.arcTo(x, y + h, x, y, r); ctx.arcTo(x, y, x + w, y, r)
            ctx.closePath()
            if (fill) { ctx.fillStyle = fill; ctx.fill() }
            if (stroke) { ctx.strokeStyle = stroke; ctx.lineWidth = 1; ctx.stroke() }
        }
        function halo(ctx, x, y, r, c, a) {
            var g = ctx.createRadialGradient(x, y, 0, x, y, Math.max(1, r))
            g.addColorStop(0, rgba(c, a)); g.addColorStop(1, rgba(c, 0))
            disc(ctx, x, y, r, g)
        }
        function header(ctx, raw) {
            text(ctx, scene.card.title || "", 18, 27, 15, "#E8EFFB", "left", true)
            var c = raw.busy ? cyan : slate, pulse = raw.busy ? 0.5 + 0.5 * Math.sin(scene.phase * 6) : 0
            halo(ctx, width - 22, 22, 9 + 6 * pulse, c, 0.6)
            disc(ctx, width - 22, 22, 4.5, rgba(c, 1))
        }

        // ------------------------------------------------------------ cockpit
        function cockpit(ctx, raw) {
            var top = 40, tiles = 62
            var r = Math.max(60, Math.min(width / 2 - 46, (height - 262) / 1.75))
            var cx = width / 2, cy = top + r + 18
            var scale = 200
            scene.past.forEach(function(v) { scale = Math.max(scale, v.speed) })
            var share = Math.min(1, raw.speed / scale), a0 = 0.75 * Math.PI, sweep = 1.5 * Math.PI
            halo(ctx, cx, cy, r * 1.15, blue, 0.16)
            var n = 54
            for (var i = 0; i < n; i++) {
                var t = i / (n - 1), a = a0 + sweep * t, on = t <= share && share > 0
                var x1 = Math.cos(a), y1 = Math.sin(a)
                if (on) {
                    ctx.strokeStyle = mix(t, 0.20); ctx.lineWidth = r * 0.085
                    ctx.beginPath(); ctx.moveTo(cx + x1 * r * 0.80, cy + y1 * r * 0.80)
                    ctx.lineTo(cx + x1 * r * 1.04, cy + y1 * r * 1.04); ctx.stroke()
                }
                ctx.strokeStyle = on ? mix(t, 1) : "#24345F"; ctx.lineWidth = r * 0.038
                ctx.beginPath(); ctx.moveTo(cx + x1 * r * 0.82, cy + y1 * r * 0.82)
                ctx.lineTo(cx + x1 * r, cy + y1 * r); ctx.stroke()
            }
            for (var k = 0; k <= 4; k++) {
                var ak = a0 + sweep * k / 4
                text(ctx, fmt(scale * k / 4), cx + Math.cos(ak) * r * 0.66, cy + Math.sin(ak) * r * 0.66 + 4,
                     Math.max(9, r * 0.075), "#8A97BD", "center")
            }
            // orbiting spark at the tip of the arc
            var tip = a0 + sweep * share
            halo(ctx, cx + Math.cos(tip) * r * 0.91, cy + Math.sin(tip) * r * 0.91,
                 r * (0.13 + 0.025 * Math.sin(scene.phase * 7)), "215,250,255", 0.85)
            ctx.strokeStyle = rgba(violet, 0.45); ctx.lineWidth = 1.5
            for (var o = 0; o < 3; o++) {
                var s = scene.phase * (0.9 + o * 0.35) + o * 2.1
                ctx.beginPath(); ctx.arc(cx, cy, r * (0.44 + o * 0.045), s, s + 1.3); ctx.stroke()
            }
            text(ctx, raw.speed ? fmt(raw.speed, 1) : "–", cx, cy + r * 0.07, r * 0.27, "#FFFFFF", "center", true)
            text(ctx, "tok/s", cx, cy + r * 0.22, r * 0.10, "#8FD8F5", "center")

            var y = cy + r * 0.74 + 14
            var rows = [["Kontext", raw.size ? raw.used / raw.size : 0, cyan, fmt(raw.used) + " / " + fmt(raw.size)],
                        ["Drafting", raw.offered ? raw.accepted / raw.offered : 0, violet,
                         fmt(raw.accepted) + " / " + fmt(raw.offered)],
                        ["VRAM", raw.vram, green, "Experten-Treffer"]]
            rows.forEach(function(row, j) {
                var yy = y + j * 34, x0 = 18, w = width - 36, cells = 40, cw = w / cells
                text(ctx, row[0], x0, yy + 9, 12, "#E8EFFB", "left", true)
                text(ctx, row[3], x0 + 70, yy + 9, 11, "#8A97BD")
                text(ctx, Math.round(row[1] * 100) + " %", x0 + w, yy + 9, 13, rgba(row[2], 1), "right", true)
                for (var c = 0; c < cells; c++) {
                    var lit = (c + 0.5) / cells <= row[1]
                    if (lit) { ctx.fillStyle = rgba(row[2], 0.22); ctx.fillRect(x0 + c * cw - 1, yy + 13, cw, 14) }
                    ctx.fillStyle = lit ? rgba(row[2], 0.55 + 0.45 * c / cells) : "#1B2A52"
                    ctx.fillRect(x0 + c * cw, yy + 15, cw - 3, 10)
                }
            })

            var items = [["Ausgabe", fmt(raw.output), cyan], ["Prompt", fmt(raw.prompt), blue],
                         ["Erstes Token", fmt(raw.ttft, 1) + " s", violet], ["Dauer", fmt(raw.duration, 1) + " s", green]]
            var tw = (width - 36 - 24) / 4, ty = height - tiles - 12
            items.forEach(function(it, j) {
                var x = 18 + j * (tw + 8)
                box(ctx, x, ty, tw, tiles, 10, "rgba(30,48,92,0.55)", rgba(it[2], 0.45))
                ctx.fillStyle = rgba(it[2], 1); ctx.fillRect(x + 12, ty, tw - 24, 2.5)
                text(ctx, it[0], x + tw / 2, ty + 22, 11, "#8A97BD", "center")
                text(ctx, it[1], x + tw / 2, ty + 47, Math.min(19, tw / 6), "#FFFFFF", "center", true)
            })
        }

        // ------------------------------------------------------------ data flow
        function ribbon(ctx, x0, y0, x1, y1, w, c, offset) {
            if (w <= 0) return
            var mx = (x0 + x1) / 2
            ctx.beginPath(); ctx.moveTo(x0, y0); ctx.bezierCurveTo(mx, y0, mx, y1, x1, y1)
            ctx.strokeStyle = rgba(c, 0.16); ctx.lineWidth = w + 12; ctx.stroke()
            ctx.strokeStyle = rgba(c, 0.55); ctx.lineWidth = Math.max(2, w); ctx.stroke()
            var count = 3 + Math.round(w / 5)
            for (var i = 0; i < count; i++) {
                var t = (scene.phase * 0.45 + i / count + offset) % 1, u = 1 - t
                var x = u*u*u*x0 + 3*u*u*t*mx + 3*u*t*t*mx + t*t*t*x1
                var y = u*u*u*y0 + 3*u*u*t*y0 + 3*u*t*t*y1 + t*t*t*y1
                y += ((i * 37 % 11) / 10 - 0.5) * w * 0.75
                disc(ctx, x, y, 4.5, rgba(c, 0.30)); disc(ctx, x, y, 1.8, "#F0FAFF")
            }
        }
        function node(ctx, x, y, label, value, c, align) {
            var w = Math.min(128, width * 0.24), h = 46, left = align === "right" ? x - w : x
            halo(ctx, left + w / 2, y, w * 0.75, c, 0.20)
            box(ctx, left, y - h / 2, w, h, 11, "rgba(16,28,60,0.94)", rgba(c, 0.9))
            text(ctx, label, left + w / 2, y - 5, 11, "#8A97BD", "center")
            text(ctx, value, left + w / 2, y + 15, 15, "#FFFFFF", "center", true)
        }
        function flow(ctx, raw) {
            var h = height - 40, cy = 40 + h * 0.43
            var nw = Math.min(128, width * 0.24), lx = 16 + nw, rx = width - 16 - nw, mx = width / 2
            var core = Math.max(44, Math.min(width * 0.11, h * 0.13))
            var thick = Math.max(18, Math.min(46, h * 0.075))
            var cached = raw.prompt ? Math.min(1, raw.reused / raw.prompt) : 0
            var drafted = raw.output ? Math.min(1, raw.accepted / raw.output) : 0
            var up = cy - h * 0.23, down = cy + h * 0.23
            ribbon(ctx, lx, up, mx - core * 0.7, cy - thick * 0.45, cached * thick, cyan, 0)
            ribbon(ctx, lx, down, mx - core * 0.7, cy + thick * 0.45, (1 - cached) * thick, blue, 0.37)
            ribbon(ctx, mx + core * 0.7, cy - thick * 0.45, rx, up, drafted * thick, violet, 0.18)
            ribbon(ctx, mx + core * 0.7, cy + thick * 0.45, rx, down, (1 - drafted) * thick, green, 0.55)

            node(ctx, 16, up, "Prompt aus Cache", fmt(raw.reused), cyan, "left")
            node(ctx, 16, down, "neu gelesen", fmt(Math.max(0, raw.prompt - raw.reused)), blue, "left")
            node(ctx, width - 16, up, "per Draft", fmt(Math.min(raw.accepted, raw.output)), violet, "right")
            node(ctx, width - 16, down, "einzeln erzeugt", fmt(Math.max(0, raw.output - raw.accepted)), green, "right")

            halo(ctx, mx, cy, core * (1.75 + 0.08 * Math.sin(scene.phase * 4)), violet, 0.42)
            disc(ctx, mx, cy, core, "#101C42")
            ctx.lineWidth = 7; ctx.strokeStyle = "#263A70"
            ctx.beginPath(); ctx.arc(mx, cy, core - 6, 0, 2 * Math.PI); ctx.stroke()
            ctx.strokeStyle = rgba(cyan, 1); ctx.lineCap = "round"
            ctx.beginPath(); ctx.arc(mx, cy, core - 6, -Math.PI / 2, -Math.PI / 2 + 2 * Math.PI * raw.vram); ctx.stroke()
            for (var i = 0; i < 2; i++) {
                var s = scene.phase * (i ? -1.6 : 1.2)
                ctx.strokeStyle = rgba(violet, 0.6); ctx.lineWidth = 2
                ctx.beginPath(); ctx.arc(mx, cy, core + 7 + i * 6, s, s + 1.8); ctx.stroke()
            }
            text(ctx, raw.speed ? fmt(raw.speed, 1) : "–", mx, cy + 2, core * 0.42, "#FFFFFF", "center", true)
            text(ctx, "tok/s", mx, cy + core * 0.38, core * 0.21, "#8FD8F5", "center")
            text(ctx, Math.round(raw.vram * 100) + " % Experten aus VRAM", mx, cy + core + 34, 12, "#8FD8F5", "center")

            var by = height - 66, bw = (width - 32 - 16) / 3
            var items = [["PROMPT", fmt(raw.prompt) + " Token", blue], ["AUSGABE", fmt(raw.output) + " Token", green],
                         ["KONTEXT", Math.round(raw.size ? 100 * raw.used / raw.size : 0) + " % belegt", cyan]]
            items.forEach(function(it, j) {
                var x = 16 + j * (bw + 8)
                box(ctx, x, by, bw, 50, 10, "rgba(30,48,92,0.55)", rgba(it[2], 0.4))
                text(ctx, it[0], x + bw / 2, by + 19, 10, rgba(it[2], 1), "center", true)
                text(ctx, it[1], x + bw / 2, by + 39, 14, "#FFFFFF", "center", true)
            })
        }

        // ------------------------------------------------------------ pulse
        function curve(ctx, pts) {
            ctx.beginPath(); ctx.moveTo(pts[0].x, pts[0].y)
            for (var i = 1; i < pts.length; i++) {
                var m = (pts[i - 1].x + pts[i].x) / 2
                ctx.bezierCurveTo(m, pts[i - 1].y, m, pts[i].y, pts[i].x, pts[i].y)
            }
        }
        function pulse(ctx, raw) {
            var speeds = scene.past.map(function(v) { return v.speed })
            if (!speeds.length && raw.speed) speeds = [raw.speed]
            var max = Math.max.apply(null, speeds.concat([1])), min = speeds.length ? Math.min.apply(null, speeds) : 0
            var avg = speeds.reduce(function(a, b) { return a + b }, 0) / Math.max(1, speeds.length)
            text(ctx, raw.speed ? fmt(raw.speed, 1) : "–", 18, 92, 48, "#FFFFFF", "left", true)
            ctx.font = "bold 48px 'Segoe UI'"
            var wx = 24 + ctx.measureText(raw.speed ? fmt(raw.speed, 1) : "–").width
            text(ctx, "tok/s", wx, 92, 15, "#8FD8F5")
            var chips = [["MIN", min, blue], ["Ø", avg, cyan], ["MAX", max, violet]]
            var cw = Math.min(82, width * 0.13)
            chips.forEach(function(c, j) {
                var x = width - 18 - (3 - j) * (cw + 8) + 8
                box(ctx, x, 54, cw, 44, 10, "rgba(30,48,92,0.55)", rgba(c[2], 0.5))
                text(ctx, c[0], x + cw / 2, 70, 10, rgba(c[2], 1), "center", true)
                text(ctx, speeds.length ? fmt(c[1], 1) : "–", x + cw / 2, 90, 15, "#FFFFFF", "center", true)
            })

            var gx = 18, gw = width - 36, gy = 118, gh = Math.max(80, height - gy - 172)
            ctx.strokeStyle = "rgba(90,120,190,0.18)"; ctx.lineWidth = 1
            for (var i = 0; i <= 4; i++) {
                ctx.beginPath(); ctx.moveTo(gx, gy + gh * i / 4); ctx.lineTo(gx + gw, gy + gh * i / 4); ctx.stroke()
            }
            for (var k = 0; k <= 10; k++) {
                ctx.beginPath(); ctx.moveTo(gx + gw * k / 10, gy); ctx.lineTo(gx + gw * k / 10, gy + gh); ctx.stroke()
            }
            var lo = Math.max(0, min - (max - min) * 0.6 - max * 0.12), hi = max * 1.08
            var pts = speeds.map(function(v, i) {
                return { x: speeds.length < 2 ? gx + gw - 8 : gx + (gw - 8) * i / (speeds.length - 1),
                         y: gy + gh * (1 - (v - lo) / Math.max(1, hi - lo)) }
            })
            if (pts.length > 1) {
                var fill = ctx.createLinearGradient(0, gy, 0, gy + gh)
                fill.addColorStop(0, rgba(cyan, 0.38)); fill.addColorStop(1, rgba(violet, 0.02))
                curve(ctx, pts)
                ctx.lineTo(pts[pts.length - 1].x, gy + gh); ctx.lineTo(pts[0].x, gy + gh); ctx.closePath()
                ctx.fillStyle = fill; ctx.fill()
                var line = ctx.createLinearGradient(gx, 0, gx + gw, 0)
                line.addColorStop(0, "#8B5CF6"); line.addColorStop(0.5, "#3B82F6"); line.addColorStop(1, "#22D3EE")
                ctx.lineCap = "round"; ctx.strokeStyle = line
                var glow = [[14, 0.10], [8, 0.20], [3, 1]]
                glow.forEach(function(g) { ctx.globalAlpha = g[1]; ctx.lineWidth = g[0]; curve(ctx, pts); ctx.stroke() })
                ctx.globalAlpha = 1
                // light running along the curve
                var f = (scene.phase * 0.22) % 1 * (pts.length - 1), j = Math.floor(f), t = f - j
                var a = pts[j], b = pts[j + 1], u = 1 - t, m = (a.x + b.x) / 2
                var sx = u*u*u*a.x + 3*u*u*t*m + 3*u*t*t*m + t*t*t*b.x
                var sy = u*u*u*a.y + 3*u*u*t*a.y + 3*u*t*t*b.y + t*t*t*b.y
                halo(ctx, sx, sy, 16, "215,250,255", 0.9)
            }
            if (pts.length) {
                var last = pts[pts.length - 1]
                halo(ctx, last.x, last.y, 14 + 5 * Math.sin(scene.phase * 5), cyan, 0.8)
                disc(ctx, last.x, last.y, 4, "#FFFFFF")
            }
            text(ctx, speeds.length < 2 ? "Die Kurve wächst mit jeder neuen Anfrage"
                                        : "Tokens/s · " + speeds.length + " Messpunkte seit Start der GUI",
                 gx, gy + gh + 17, 11, "#8A97BD")

            // where the time of the last request went
            var ty = height - 112, read = Math.min(raw.read, raw.duration)
            var wait = Math.max(0, raw.ttft - read), gen = Math.max(0, raw.duration - Math.max(raw.ttft, read))
            var total = read + wait + gen
            text(ctx, "ZEITSTRAHL LETZTE ANFRAGE", gx, ty, 11, "#8A97BD", "left", true)
            text(ctx, fmt(raw.duration, 1) + " s", gx + gw, ty, 14, "#FFFFFF", "right", true)
            box(ctx, gx, ty + 12, gw, 22, 11, "#1B2A52")
            var parts = [["Prompt lesen", read, blue], ["bis erstes Token", wait, violet], ["Erzeugen", gen, cyan]]
            var x = gx
            parts.forEach(function(p) {
                var w = total ? gw * p[1] / total : 0
                if (w < 1) return
                box(ctx, x, ty + 8, w, 30, Math.min(11, w / 2), rgba(p[2], 0.22))
                box(ctx, x + 1, ty + 12, Math.max(1, w - 2), 22, Math.min(11, w / 2), rgba(p[2], 0.95))
                var s = x + ((scene.phase * 0.5) % 1) * w
                halo(ctx, s, ty + 23, Math.min(16, w / 2), "255,255,255", 0.55)
                x += w
            })
            parts.forEach(function(p, j) {
                var lx = gx + j * gw / 3
                disc(ctx, lx + 5, ty + 57, 4.5, rgba(p[2], 1))
                text(ctx, p[0], lx + 16, ty + 61, 11, "#8A97BD")
                text(ctx, fmt(p[1], p[1] < 10 ? 2 : 1) + " s", lx + 16, ty + 80, 15, "#FFFFFF", "left", true)
            })
        }

        onPaint: {
            var ctx = getContext("2d"); ctx.reset()
            var raw = scene.card.raw
            if (!raw) return
            header(ctx, raw)
            if (scene.view === 1) cockpit(ctx, raw)
            else if (scene.view === 2) flow(ctx, raw)
            else if (scene.view === 3) pulse(ctx, raw)
        }
    }
}
