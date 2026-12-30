//
//  TreeSitterTypstOutlineTests.swift
//  SyntaxParsersTests
//
//  TypstCot (unofficial fork of CotEditor)
//  https://github.com/jo95017/TypstCot
//
//  Created by jo95017 on 2026-07-18.
//
//  ---------------------------------------------------------------------------
//
//  © 2026 jo95017
//
//  Licensed under the Apache License, Version 2.0 (the "License");
//  you may not use this file except in compliance with the License.
//  You may obtain a copy of the License at
//
//  https://www.apache.org/licenses/LICENSE-2.0
//
//  Unless required by applicable law or agreed to in writing, software
//  distributed under the License is distributed on an "AS IS" BASIS,
//  WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
//  See the License for the specific language governing permissions and
//  limitations under the License.
//

import Foundation
import Testing
import SyntaxFormat
@testable import SyntaxParsers

struct TreeSitterTypstOutlineTests {

    private let registry: LanguageRegistry = .shared


    @Test func outlineListsHeadingsByLevel() async throws {

        let source = #"""
            = Introduction
            Some body text that is not a heading.
            == Details
            === Deep
            = Conclusion
            """#
        let nsSource = source as NSString

        let outline = try await self.parseOutline(in: source)

        #expect(outline.map(\.title) == ["Introduction", "Details", "Deep", "Conclusion"])
        #expect(outline.allSatisfy { $0.kind == .heading(nil) })
        #expect(outline.map(\.indent.level) == [0, 1, 2, 0])
        #expect(nsSource.substring(with: outline[0].range) == "= Introduction")
    }


    @Test func outlineStripsMarkersAndKeepsInlineMarkup() async throws {

        let source = "== A *bold* word"

        let outline = try await self.parseOutline(in: source)

        #expect(outline.map(\.title) == ["A *bold* word"])
        #expect(outline.map(\.kind) == [.heading(nil)])
    }


    // MARK: Private Methods

    private func parseOutline(in source: String) async throws -> [OutlineItem] {

        let config = try self.registry.configuration(for: .typst)
        let client = try TreeSitterClient(languageConfig: config, languageProvider: self.registry.languageProvider, syntax: .typst)

        return try await client.parseOutline(in: source)
    }
}
