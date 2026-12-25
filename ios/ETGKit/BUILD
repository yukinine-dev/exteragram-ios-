load("@build_bazel_rules_swift//swift:swift.bzl", "swift_library")
load("@build_bazel_rules_apple//apple:resources.bzl", "apple_bundle_import")

swift_library(
    name = "ETGKit",
    module_name = "ETGKit",
    srcs = ["Sources/ETGKit/MessageTimePreference.swift","Sources/ETGKit/ComposerPreferences.swift","Sources/ETGKit/MediaPresentationPreference.swift","Sources/ETGKit/FolderBadgePreference.swift"],
    visibility = ["//visibility:public"],
)

apple_bundle_import(
    name = "SystemSettings",
    bundle_imports = glob(["Settings.bundle/**"]),
    visibility = ["//visibility:public"],
)
