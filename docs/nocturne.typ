// Nocturne brief template for Typst — light-mode print mapping.
//
// Raw values below mirror tokens.json -> themes.light (and the two accent
// colors). If you change web/theme.css, run scripts/generate.py and update
// the mirrored literals here to match.
//
// Usage:
//   #import "/path/to/design-system/docs/nocturne.typ": nocturne-brief
//   #show: nocturne-brief.with(title: "Weekly Ops Brief", author: "bcl1713")
//   ...body...

#let nocturne-brief(title: "Untitled", subtitle: "", author: "", date: auto, body) = {
  set page(paper: "us-letter", margin: (x: 0.9in, y: 1in))
  set text(font: ("Inter", "Geist", "DejaVu Sans"), size: 10.5pt, fill: rgb("#2c2e3e"))
  set par(leading: 0.75em, justify: false)
  set heading(numbering: "1.1")

  // Headings: H1 ink with hairline rule, H2 sapphire accent (light tokens).
  show heading.where(level: 1): it => {
    v(0.4em)
    block(stroke: (bottom: 0.5pt + rgb("#ccd0da")), outset: (bottom: 4pt))[
      #text(weight: "bold", size: 15pt)[#it.body]
    ]
  }
  show heading.where(level: 2): it => text(fill: rgb("#2e7de9"), weight: "bold", it)
  show heading.where(level: 3): it => text(fill: rgb("#6c6f85"), weight: "bold", it)

  show link: set text(fill: rgb("#2e7de9"))

  // Dense tables with tabular figures.
  show table: set text(size: 9.5pt)
  show table: set table.stroke(0.5pt + rgb("#ccd0da"))

  // Title block.
  align(center)[
    #text(size: 20pt, weight: "bold")[#title]
    #if subtitle != "" [
      #v(0.2em)
      #text(size: 11pt, fill: rgb("#6c6f85"))[#subtitle]
    ]
    #v(0.3em)
    #text(size: 9.5pt, fill: rgb("#6c6f85"))[
      #author #if author != "" and date != auto [ · ] #if date != auto[#date.display("[month full] [day], [year]")]
    ]
  ]
  v(1em)

  body
}
