// A sample Typst document for the Tree-sitter highlight test.

#import "@preview/example:0.1.0": theorem
#set page(width: 10cm, margin: 1cm)
#set text(font: "New York", size: 11pt)

= Introduction

This is body text. Words like for, in and while stay plain here.

#let radius = 2.5cm
#let enabled = true
#let missing = none

#let area(r) = {
  let pi = 3.14159
  return pi * r * r
}

#if enabled [
  Shown, area is #area(radius).
] else [
  Hidden.
]

#for i in range(3) [
  - Item #i
]

The identity is $a^2 + b^2 = c^2$.

See @intro and the raw block:

```rust
fn main() { println!("hi"); }
```
