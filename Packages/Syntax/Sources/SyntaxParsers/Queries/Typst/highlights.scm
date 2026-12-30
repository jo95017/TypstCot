;
;  highlights.scm
;  for Typst
;
;  TypstCot (unofficial fork of CotEditor)
;  https://github.com/jo95017/TypstCot
;
;  © 2026 jo95017
;
;  Capture names are CotEditor SyntaxType values; only the part before the first
;  `.` is used and later patterns override earlier ones on the same node, so the
;  broad `(ident) @variables` default comes first and specific rules follow.


; MARK: Variables
; ----------------------------

(ident) @variables


; MARK: Numbers
; ----------------------------

(number) @numbers


; MARK: Values
; ----------------------------

[
  (bool)
  (none)
  (auto)
] @values

(shorthand) @values

(linebreak) @values


; MARK: Strings
; ----------------------------

(string) @strings

(raw_span) @strings

(raw_blck) @strings


; MARK: Comments
; ----------------------------

(comment) @comments


; MARK: Keywords
; ----------------------------

(let "let" @keywords)

(branch
  [
    "if"
    "else"
  ] @keywords)

(while "while" @keywords)

(for
  [
    "for"
    "in"
  ] @keywords)

(import "import" @keywords)

(include "include" @keywords)

(as "as" @keywords)

(show "show" @keywords)

(set "set" @keywords)

(return "return" @keywords)

(context "context" @keywords)

(flow
  [
    "break"
    "continue"
  ] @keywords)

(in
  [
    "in"
    "not"
  ] @keywords)

(and "and" @keywords)

(or "or" @keywords)

(not "not" @keywords)


; MARK: Attributes
; ----------------------------

; -> Keep before Commands: method calls `(call item: (field field: (ident)))`
;    must resolve as @commands, so the field rule comes first to be overridden.

(field
  field: (ident) @attributes)

(tagged
  field: (ident) @attributes)

(label) @attributes

(ref) @attributes

(url) @attributes

(raw_blck
  lang: (ident) @attributes)


; MARK: Commands
; ----------------------------

(call
  item: (ident) @commands)

(call
  item: (field
    field: (ident) @commands))


; MARK: Types
; ----------------------------

; Headings, mirroring CotEditor's LaTeX syntax where section text is @types.
(heading) @types


; MARK: Characters
; ----------------------------

(math) @numbers

(escape) @characters
