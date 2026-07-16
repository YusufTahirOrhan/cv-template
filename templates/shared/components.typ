#import "theme.typ": ink, muted, rule, serif, sans, page-margins, default-body-size

#let section-title(title, before: 7pt, after: 5pt) = {
  v(before)
  grid(
    columns: (2pt, 1fr),
    column-gutter: 7pt,
    align: (center + horizon, left + horizon),
    line(length: 13pt, angle: 90deg, stroke: 0.8pt + rule),
    text(font: serif, size: 13.2pt, weight: "bold", tracking: 0.02em, title),
  )
  v(after)
}

#let bullet-list(items, spacing: 2.7pt) = {
  if items.len() > 0 {
    list(
      tight: true,
      marker: [•],
      indent: 9pt,
      body-indent: 5pt,
      spacing: spacing,
      ..items.map(item => [#item]),
    )
  }
}

#let entry-header(left_content, right_content, location: "") = {
  grid(
    columns: (1fr, auto),
    column-gutter: 12pt,
    align: (left, right),
    text(size: 10.6pt, weight: "bold", left_content),
    text(size: 10pt, weight: "bold", right_content),
  )
  if location != "" {
    v(1pt)
    text(size: 10pt, style: "italic", fill: muted, location)
  }
}

#let contact-line(contacts) = {
  let total = contacts.len()
  for (index, contact) in contacts.enumerate() {
    let uri = contact.at("uri", default: "")
    if uri == "" {
      contact.label
    } else {
      link(uri)[#contact.label]
    }
    if index + 1 < total {
      h(2.2pt)
      [|]
      h(2.2pt)
    }
  }
}

#let project-title(item) = {
  let links = item.at("links", default: ())
  if links.len() > 0 and links.first().at("uri", default: "") != "" {
    link(links.first().uri)[#text(size: 10.5pt, weight: "bold", item.name)]
  } else {
    text(size: 10.5pt, weight: "bold", item.name)
  }
}

#let render-cv(data, labels) = {
  let layout = data.layout
  let mode = layout.mode
  let preferred = layout.preferred_pages
  let force-two = mode == "two_page" or (mode == "auto" and preferred == 2)
  let show-second-header = layout.show_second_page_header
  let minimum = calc.max(layout.min_body_font_pt, 10)
  let body-size = calc.max(default-body-size.pt(), minimum) * 1pt
  let person = data.person

  set document(
    title: person.full_name + " - " + person.headline + " CV",
    author: person.full_name,
    keywords: ("CV", "resume", data.language),
  )
  set page(
    paper: "a4",
    margin: page-margins,
    header: context {
      if show-second-header and counter(page).get().first() > 1 {
        align(center)[
          #text(size: 9pt, fill: muted, person.full_name + " | " + person.headline)
        ]
      }
    },
    footer: context {
      align(center)[#text(font: sans, size: 9pt, fill: muted, counter(page).display())]
    },
  )
  set text(font: sans, size: body-size, fill: ink)
  set par(justify: false, leading: 0.48em)
  set smartquote(enabled: false)
  show link: set text(fill: ink)

  align(center)[
    #text(font: serif, size: 29pt, weight: "regular", person.full_name)
    #v(2.5pt)
    #if person.headline != "" {
      text(size: 12pt, weight: "bold", person.headline)
      v(4pt)
    }
    #text(size: 10pt)[#contact-line(person.contacts)]
  ]

  if layout.show_summary and data.at("summary", default: "") != "" {
    section-title(labels.summary)
    data.summary
  }

  if data.experience.len() > 0 {
    section-title(labels.experience)
    for item in data.experience {
      entry-header(item.role + " | " + item.organization, item.date, location: item.at("location", default: ""))
      v(2pt)
      bullet-list(item.at("bullets", default: ()))
      v(4pt)
    }
  }

  let has-second-page-content = (
    (layout.show_academic_projects and data.projects.len() > 0)
    or data.education.len() > 0
    or data.skills.len() > 0
    or (layout.show_languages and data.languages.len() > 0)
  )
  if force-two and has-second-page-content {
    pagebreak()
  }

  if layout.show_academic_projects and data.projects.len() > 0 {
    section-title(labels.projects, before: 0pt)
    for item in data.projects {
      grid(
        columns: (1fr, auto),
        column-gutter: 12pt,
        align: (left, right),
        project-title(item),
        text(size: 10pt, style: "italic", fill: muted, item.at("context", default: "")),
      )
      if item.at("technologies", default: ()).len() > 0 {
        v(1pt)
        text(size: 9.8pt, style: "italic", fill: muted, item.technologies.join(", "))
      }
      v(2pt)
      bullet-list(item.at("bullets", default: ()))
      v(4pt)
    }
  }

  if data.education.len() > 0 {
    section-title(labels.education)
    for item in data.education {
      entry-header(item.degree + " | " + item.institution, item.date, location: item.at("location", default: ""))
      if item.at("details", default: ()).len() > 0 {
        v(2pt)
        bullet-list(item.details)
      }
      v(3pt)
    }
  }

  if layout.show_coursework and data.at("coursework", default: ()).len() > 0 {
    section-title(labels.coursework)
    data.coursework.join(", ")
  }

  if data.skills.len() > 0 {
    section-title(labels.skills)
    for group in data.skills {
      text(weight: "bold", group.category + ": ")
      group.items.join(", ")
      linebreak()
      v(1pt)
    }
  }

  if layout.show_languages and data.languages.len() > 0 {
    section-title(labels.languages)
    for item in data.languages {
      text(weight: "bold", item.name + ": ")
      item.proficiency
      linebreak()
    }
  }
}
