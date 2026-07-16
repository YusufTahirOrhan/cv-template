#import "../../shared/components.typ": render-cv

#let data-path = sys.inputs.at("data", default: "")
#if data-path == "" {
  panic("Missing CV data. Use --input data=path/to/cv-data.json.")
}
#let data = json(data-path)
#if data.language != "en" {
  panic("The English canonical template requires language=en data.")
}
#let labels = yaml("labels.yaml")
#render-cv(data, labels)
