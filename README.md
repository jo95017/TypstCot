# TypstCot

TypstCot is an unofficial fork of [CotEditor](https://github.com/coteditor/CotEditor) that adds support for [Typst](https://typst.app). It is not affiliated with or endorsed by the CotEditor project. Apart from the Typst support, it follows CotEditor's releases.

CotEditor is the work of 1024jp and its contributors, and all credit for the editor belongs to them. If you don't need Typst, please use [the original](https://coteditor.com).

Install it with [Homebrew](https://brew.sh) as below, or [download it](https://github.com/jo95017/TypstCot/releases/latest) and drag it to Applications:

```
brew install --cask jo95017/tap/typstcot
```

The fork exists because CotEditor [does not accept new tree-sitter-based syntaxes](https://github.com/coteditor/CotEditor/blob/main/CONTRIBUTING.md#adding-a-new-built-in-syntax), owing to their maintenance cost, and its maintainer considers it [too early to build in Typst](https://github.com/coteditor/CotEditor/issues/2146). That is their decision to make, so please don't ask them to support this fork.

- __Wrong highlighting, outline or completion in `.typ` files__: [report it here](https://github.com/jo95017/TypstCot/issues), not to CotEditor.
- __Problems with Typst itself__, such as compile errors: report them to [Typst](https://github.com/typst/typst/issues).
- __Problems with anything else__: check that they also occur in the official CotEditor, then follow its [contributing guidelines](CONTRIBUTING.md).

The rest of this README, apart from the Typst section, is CotEditor's own.


## About CotEditor

CotEditor is a lightweight plain text editor designed for macOS. The project aims to provide a general plain text editor for everyone with an intuitive macOS-native user interface.

- __Requirement__: macOS Tahoe 26 or later
- __Website__: <https://coteditor.com>
- __Mac App Store__: <https://apps.apple.com/app/coteditor/id1024640650>
- __Languages__: 
    English,
    Simplified Chinese,
    Traditional Chinese,
    Chinese (Hong Kong),
    Czech,
    Dutch,
    English (UK),
    French,
    German,
    Hindi,
    Hungarian,
    Italian,
    Japanese,
    Korean,
    Polish,
    Portuguese,
    Russian,
    Spanish,
    Turkish,
    and Ukrainian

![screenshot](screenshot@2x.png)


## Typst Support

This fork adds first-class support for [Typst](https://typst.app) (`.typ`), the
markup-based typesetting language, matching the quality of CotEditor's other
Tree-sitter languages:

- __Parser-based syntax highlighting__ via a Tree-sitter grammar, so markup and
  code are told apart correctly — bare keywords (`else`, `in`, `for`), variables,
  function calls, math, references and labels are all highlighted, which a
  regex-only syntax cannot do for a markup/code hybrid like Typst.
- __Heading outline__ in the navigation bar (levels 1–6).
- __Automatic detection__ of `.typ` files, plus comment/string/raw-block
  awareness, autocompletion, and brace/bracket indentation.

### How it works

- Highlighting and the outline come from the Tree-sitter grammar
  [`jo95017/tree-sitter-typst`](https://github.com/jo95017/tree-sitter-typst)
  (branch `swiftpm`) — a fork of [uben0/tree-sitter-typst](https://github.com/uben0/tree-sitter-typst)
  with a SwiftPM manifest that compiles the grammar's external scanner. It is
  wired in through `Packages/Syntax` (the `TreeSitterSyntax` enum, the queries in
  `Packages/Syntax/Sources/SyntaxParsers/Queries/Typst/`, and `TypstOutlineFormatter`).
- File mapping, comments, completion, and indentation come from the bundled
  `CotEditor/Resources/Syntaxes/Typst.cotsyntax`.

### Building this fork

This branch follows CotEditor's latest stable release, not its betas. It needs
the Xcode version listed under [Development Environment](#development-environment).
Use the __ad-hoc build mode__ described under
[How to Build](#how-to-build) below so signing/entitlements don't get in the way
of a local run. The Tree-sitter grammar is fetched automatically as a Swift
package dependency.

### Updates and releases

- A daily [workflow](.github/workflows/sync-upstream.yml) merges each new stable
  CotEditor release, once the tests pass, and prepares a draft release here. If
  the merge or a test fails, `main` stays as it is and an issue is opened.
- Releases are signed and notarised, so macOS opens them without a warning.
- Publishing a release also updates the [Homebrew tap](https://github.com/jo95017/homebrew-tap).
  If that fails, run its [workflow](.github/workflows/update-tap.yml) by hand.
- `TypstCot/build-release.sh <folder>` makes the same build locally, unsigned. It is named
  TypstCot, with its own app ID and settings, so it can sit alongside CotEditor.
- `TypstCot/release-from-mac.sh` does the whole update and draft release on a Mac,
  for when GitHub has no machine with the right Xcode free. It asks before it
  pushes or creates anything.
- To rehearse the whole update with a CotEditor beta, run the workflow by hand and
  give it the beta's version. It pushes to a `rehearsal` branch, never to `main`.
- Don't push to `main` while an update is running, or the update fails at its push
  step and has to be run again.
- `python3 TypstCot/test_scripts.py` tests these scripts. With `--breakages`, it checks
  that those tests notice when a safeguard is removed.

### Known limits

- "Keep a copy in iCloud" in the settings reports that iCloud Drive is not
  available. It needs an iCloud entitlement, which TypstCot doesn't have.

### Credits and licensing

- The Tree-sitter grammar is derived from
  [uben0/tree-sitter-typst](https://github.com/uben0/tree-sitter-typst), licensed
  __MIT__.
- The Typst additions are © 2026 jo95017, under the same __Apache License,
  Version 2.0__ as CotEditor's source code (see [License](#license) below).
- Changes to CotEditor's own files: `README.md`, `CONTRIBUTING.md`, `SECURITY.md`,
  `.github`, `Package.resolved`, `CotEditor/Resources/SyntaxMap.json`,
  `CotEditor/Sources/Models/LicenseItem.swift` and, in
  `Packages/Syntax`, `Package.swift`, `TreeSitterSyntax.swift`,
  `TreeSitterSyntax+Outline.swift` and `TreeSitterSampleHighlightTests.swift`.
- CotEditor's image resources are unchanged and remain under their own
  non-commercial, no-derivatives licence.
- A build made in Xcode still carries CotEditor's name and icon. The Apache
  License does not grant rights to the name, so please don't distribute those;
  use `TypstCot/build-release.sh`, which replaces both.
- TypstCot's icon (`TypstCot/AppIcon.svg`) is original artwork, © 2026 jo95017,
  under the Apache License. It uses none of CotEditor's images.


## Design Philosophy

CotEditor is built with a clear focus on being a truly __macOS-native__ text editor.
Its design emphasizes the following principles:

- __Behave as a first-class macOS application.__
  CotEditor adopts system-native UI components, conventions, and behaviors so that it feels instantly familiar to macOS users. Rather than asserting its own personality, CotEditor aims to blend naturally into the macOS experience as one of its native apps. Features that deviate from standard macOS behavior may be rejected, even if they’re common in other editors.

- __Be accessible and comfortable for both beginners and advanced users.__
  CotEditor aims to stay simple enough for casual use while providing the precision and control expected by experienced editors and developers.

- __Less is more.__
  CotEditor avoids unnecessary complexity, as minor options accumulate and ultimately place unnecessary decision-making burdens on users.

- __Handle a wide range of plain text formats accurately.__
  From everyday notes to niche or legacy formats, CotEditor prioritizes correct text handling, encoding support, and predictable editing behavior.

- __Respect a diverse user base through localization and accessibility.__
  Whenever possible, CotEditor integrates macOS features for localization, accessibility, and user customization to serve a global audience.

These principles guide the project’s long-term direction and day-to-day development decisions,
and they also help determine which feature requests align with CotEditor’s macOS-native identity.



## Supported macOS Versions

CotEditor supports the latest two major macOS releases.

This policy has been in place for many years and is not evaluated on a per-release basis. It allows the project to adopt new macOS technologies in a timely manner while maintaining the quality and stability of supported releases. Supporting more macOS versions would significantly increase the testing and maintenance burden, making it harder to deliver both new features and reliable updates.

If you're using an older macOS release that is no longer supported by the current version of CotEditor, please use the latest compatible version available from the [Archives](https://coteditor.com/archives). It is also the most stable version for your system, as it includes the final updates and fixes for that macOS release.



## Source Code

CotEditor is a purely macOS native application written in Swift. It adheres to Cocoa's document-based application architecture and respects the power of `NSTextView` and related text system APIs.


### Development Environment

- macOS 27
- Xcode 27.2
- Sandbox and hardened runtime enabled



## Contribution

CotEditor has its own contributing guidelines. Please read [CONTRIBUTING.md](CONTRIBUTING.md) before creating an issue or submitting a pull request.



## How to Build

### Build for ad‑hoc usage

For those people who just want to build and play with CotEditor locally.

1. Open `CotEditor.xcodeproj` in Xcode.
1. Switch to ad-hoc build mode:
    1. Open `Configurations/CodeSigning.xcconfig`.
    1. Uncomment `#include "CodeSigning-AdHoc.xcconfig"`.
1. Build the “CotEditor” scheme.


### Build for distribution

1. Open `CotEditor.xcodeproj` in Xcode.
1. Build the “CotEditor” scheme.



## License

© 2005-2009 nakamuxu,
© 2011, 2014 usami-k,
© 2013-2026 1024jp.

The source code is licensed under the terms of the __Apache License, Version 2.0__. Image resources are licensed under the [__Creative Commons Attribution-NonCommercial-NoDerivatives 4.0 International License__](https://creativecommons.org/licenses/by-nc-nd/4.0/). See [LICENSE](LICENSE) for details.
