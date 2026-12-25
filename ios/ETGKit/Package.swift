// swift-tools-version: 5.9
import PackageDescription

let package = Package(
    name: "ETGKit",
    platforms: [.iOS(.v15), .macOS(.v12)],
    products: [.library(name: "ETGKit", targets: ["ETGKit"])],
    targets: [
        .target(name: "ETGKit"),
        .testTarget(name: "ETGKitTests", dependencies: ["ETGKit"])
    ]
)
