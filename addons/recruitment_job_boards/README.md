# Page carrières et sites d'emploi

Page carrières publique et flux des offres pour les sites d'emploi (module 132).

- Page `/carrieres/<entité>` : offres publiées, non internes, date limite non dépassée. Candidature avec CV et accord sur la mention données personnelles (gardé comme consentement du module).
- Flux XML au format Indeed par site d'emploi ; le lien de candidature porte le site, la candidature garde sa source.
- La candidature suit les règles du module : offre ouverte, date limite, pas deux candidatures ouvertes sur la même offre ; doublon par email ou téléphone repris.
- Protection : champ piège pour les robots, 10 candidatures par minute et par adresse. Adresse publique du site : `OMNI_PUBLIC_WEB_URL`.
