// Raster similarity scan for matched SVG and PNG sign artwork.

import AppKit
import Foundation

struct Match: Decodable {
    let sourceImages: [String]
    let status: String
}

struct Scores: Encodable {
    let file: String
    let source: String
    let blackIoU: Double
    let redIoU: Double
    let meanIoU: Double
}

let root = URL(fileURLWithPath: FileManager.default.currentDirectoryPath)
let matchURL = root.appendingPathComponent("sources/match_name_sign.json")
let matchData = try Data(contentsOf: matchURL)
let matches = try JSONDecoder().decode([String: [String: Match]].self, from: matchData)
let side = 160
let height = 144

func render(_ path: String) throws -> NSBitmapImageRep {
    let url = root.appendingPathComponent(path)
    guard let image = NSImage(contentsOf: url) else {
        throw NSError(domain: "sign-render", code: 1, userInfo: [NSLocalizedDescriptionKey: "Cannot read \(path)"])
    }
    let bitmap = NSBitmapImageRep(
        bitmapDataPlanes: nil,
        pixelsWide: side,
        pixelsHigh: height,
        bitsPerSample: 8,
        samplesPerPixel: 4,
        hasAlpha: true,
        isPlanar: false,
        colorSpaceName: .deviceRGB,
        bytesPerRow: 0,
        bitsPerPixel: 0
    )!
    NSGraphicsContext.saveGraphicsState()
    let context = NSGraphicsContext(bitmapImageRep: bitmap)!
    NSGraphicsContext.current = context
    NSColor.white.setFill()
    NSBezierPath(rect: NSRect(x: 0, y: 0, width: side, height: height)).fill()
    image.draw(in: NSRect(x: 0, y: 0, width: side, height: height))
    context.flushGraphics()
    NSGraphicsContext.restoreGraphicsState()
    return bitmap
}

func colorClass(_ color: NSColor?) -> Int {
    guard let rgb = color?.usingColorSpace(.deviceRGB) else { return 0 }
    let r = rgb.redComponent
    let g = rgb.greenComponent
    let b = rgb.blueComponent
    if max(r, max(g, b)) < 0.28 { return 1 }
    if r > 0.5 && r > g * 1.5 && r > b * 1.15 { return 2 }
    return 0
}

func iou(_ a: [Bool], _ b: [Bool]) -> Double {
    var intersection = 0
    var union = 0
    for index in a.indices {
        if a[index] || b[index] { union += 1 }
        if a[index] && b[index] { intersection += 1 }
    }
    return union == 0 ? 1 : Double(intersection) / Double(union)
}

var output: [Scores] = []
for (group, entries) in matches {
    for (filename, match) in entries where match.status == "source_match_pending_visual_review" {
        guard let source = match.sourceImages.first else { continue }
        let svgPath = "content/signs/code-2024/\(group)/\(filename)"
        let sourceBitmap = try render(source)
        let svgBitmap = try render(svgPath)
        var sourceBlack: [Bool] = []
        var svgBlack: [Bool] = []
        var sourceRed: [Bool] = []
        var svgRed: [Bool] = []
        for y in 0..<height {
            for x in 0..<side {
                sourceBlack.append(colorClass(sourceBitmap.colorAt(x: x, y: y)) == 1)
                svgBlack.append(colorClass(svgBitmap.colorAt(x: x, y: y)) == 1)
                sourceRed.append(colorClass(sourceBitmap.colorAt(x: x, y: y)) == 2)
                svgRed.append(colorClass(svgBitmap.colorAt(x: x, y: y)) == 2)
            }
        }
        let black = iou(sourceBlack, svgBlack)
        let red = iou(sourceRed, svgRed)
        output.append(Scores(file: svgPath, source: source, blackIoU: black, redIoU: red, meanIoU: (black + red) / 2))
    }
}
output.sort { $0.meanIoU < $1.meanIoU }
let outputURL = root.appendingPathComponent("sources/sign_similarity.json")
let encoder = JSONEncoder()
encoder.outputFormatting = [.prettyPrinted, .sortedKeys]
try encoder.encode(output).write(to: outputURL)
for score in output.prefix(30) {
    print(String(format: "%.3f black=%.3f red=%.3f %@", score.meanIoU, score.blackIoU, score.redIoU, score.file))
}
print("Scored \(output.count) exact source matches; full scan: \(outputURL.path)")
