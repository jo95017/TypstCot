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

For everything about the editor itself, including its features, supported macOS versions and design, see [CotEditor's README](https://github.com/coteditor/CotEditor#readme). TypstCot needs macOS 26 or later.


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
the Xcode version listed under [Development Environment](https://github.com/coteditor/CotEditor#development-environment).
Use the __ad-hoc build mode__ described under
[How to Build](https://github.com/coteditor/CotEditor#how-to-build) so signing/entitlements don't get in the way
of a local run. The Tree-sitter grammar is fetched automatically as a Swift
package dependency.

### Updates and releases

- A daily [workflow](.github/workflows/sync-upstream.yml) merges each new stable
  CotEditor release, once the tests pass, and prepares a draft release here. If
  the merge or a test fails, `main` stays as it is and an issue is opened.
- Releases are signed and notarised, so macOS opens them without a warning. The signing
  certificate and `TypstCot/TypstCot.provisionprofile`, which allows iCloud, belong
  together: renewing the certificate needs a new profile too.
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

### Credits and licensing

- The Tree-sitter grammar is derived from
  [uben0/tree-sitter-typst](https://github.com/uben0/tree-sitter-typst), licensed
  __MIT__.
- The Typst additions are © 2026 jo95017, under the same __Apache License,
  Version 2.0__ as CotEditor's source code (see [LICENSE](LICENSE)).
- Changes to CotEditor's own files: `README.md`, `CONTRIBUTING.md`, `SECURITY.md`,
  `.github`, `Package.resolved`, `CotEditor/Resources/SyntaxMap.json`,
  `CotEditor/Sources/Models/LicenseItem.swift`,
  `CotEditor/Sources/Setting Managers/CloudSettingsManager.swift` and, in
  `Packages/Syntax`, `Package.swift`, `TreeSitterSyntax.swift`,
  `TreeSitterSyntax+Outline.swift` and `TreeSitterSampleHighlightTests.swift`.
- CotEditor is © 2005-2009 nakamuxu, © 2011, 2014 usami-k and © 2013-2026 1024jp.
  Its image resources are unchanged and remain under the
  [Creative Commons Attribution-NonCommercial-NoDerivatives 4.0 International License](https://creativecommons.org/licenses/by-nc-nd/4.0/).
- A build made in Xcode still carries CotEditor's name and icon. The Apache
  License does not grant rights to the name, so please don't distribute those;
  use `TypstCot/build-release.sh`, which replaces both.
- TypstCot's icon (`TypstCot/AppIcon.svg`) is original artwork, © 2026 jo95017,
  under the Apache License. It uses none of CotEditor's images.
