;
;  outline.scm
;  for Typst
;
;  CotEditor
;  https://coteditor.com
;
;  © 2026 1024jp
;
;  Heading markers are stripped by TypstOutlineFormatter; the capture is the whole
;  heading node so inline markup in the title is preserved. Headings are the
;  document outline, mirroring CotEditor's Markdown handling.


; Headings
(heading "=") @outline.heading.1
(heading "==") @outline.heading.2
(heading "===") @outline.heading.3
(heading "====") @outline.heading.4
(heading "=====") @outline.heading.5
(heading "======") @outline.heading.6
