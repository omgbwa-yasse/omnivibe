---
name: word
description: Produire un document Word (.docx) téléchargeable — lettre, note de service, compte rendu, rapport, TDR, procès-verbal, convention — mis en forme proprement. À utiliser dès que l'utilisateur veut un fichier Word, un document à imprimer, à signer ou à envoyer, ou demande de « convertir en Word » un texte de la conversation.
---

# Document Word

1. Rédige d'abord le contenu en suivant la skill de rédaction qui convient (mail-writer pour lettres, notes et
   comptes rendus ; redaction-tdr pour TDR, cahiers des charges, plans ; guide-pratique-pro pour un guide long).
2. Écris le document en Markdown simple, que l'outil `document_word` convertit :
   - `# Titre`, `## Section`, `### Sous-section` ;
   - paragraphes séparés par une ligne vide ; `**gras**` et `*italique*` ;
   - listes `- élément` ou `1. élément` ;
   - tableaux Markdown `| Colonne | Colonne |` avec la ligne `|---|---|` ;
   - `---` seul sur une ligne = saut de page.
3. Appelle `document_word` avec `title` (nom du fichier, sans extension) et `markdown`.
4. Donne à l'utilisateur le lien renvoyé, en une phrase, sans recopier tout le document.

Règles de forme pour l'administration :
- lettre : lieu et date à droite, références (N/Réf., V/Réf.), objet en gras, formule d'appel, corps, formule de
  politesse complète, nom et qualité du signataire ;
- note de service : en-tête (émetteur, destinataires, date, objet), une idée par paragraphe, décision claire ;
- compte rendu : date, lieu, présents, ordre du jour, relevé des décisions avec responsable et échéance ;
- jamais d'invention de numéro, de référence ou de nom : laisse `[à compléter]`.
