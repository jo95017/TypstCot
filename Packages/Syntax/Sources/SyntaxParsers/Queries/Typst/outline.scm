;
;  outline.scm
;  for Typst
;
;  TypstCot (unofficial fork of CotEditor)
;  https://github.com/jo95017/TypstCot
;
;  © 2026 jo95017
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
