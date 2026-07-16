#import "../../shared/components.typ": render-cv

#let data-path = sys.inputs.at("data", default: "")
#if data-path == "" {
  panic("CV verisi eksik. --input data=path/to/cv-data.json kullanın.")
}
#let data = json(data-path)
#if data.language != "tr" {
  panic("Türkçe kanonik şablon language=tr verisi gerektirir.")
}
#let labels = yaml("labels.yaml")
#render-cv(data, labels)
