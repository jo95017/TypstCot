//
//  TypstOutlineFormatter.swift
//  Syntax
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
import SyntaxFormat

enum TypstOutlineFormatter: TreeSitterOutlineFormatting {

    static func formatTitle(_ title: String, kind: Syntax.Outline.Kind) -> String? {

        let normalized = title
            .replacing(/^=+[ \t]*/, with: "")  // strip the heading markers
            .replacing(/\s+/, with: " ")
            .trimmingCharacters(in: .whitespacesAndNewlines)

        return normalized.isEmpty ? nil : normalized
    }
}
