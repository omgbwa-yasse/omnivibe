"use client";

import { AiWriter, type WriterAction } from "@/components/ai-writer";
import { useT } from "@/i18n/client";

import type { EditorHandle, Kind, Selection } from "./types";

const RICH: Record<"fr" | "en", WriterAction[]> = {
  fr: [
    { label: "Corriger", ask: "Corrige l'orthographe et la grammaire sans changer le sens.", needs: "selection" },
    { label: "Reformuler", ask: "Reformule ce passage plus clairement, sans rien ajouter.", needs: "selection" },
    { label: "Raccourcir", ask: "Raccourcis ce passage de moitié en gardant l'essentiel.", needs: "selection" },
    { label: "Développer", ask: "Développe ce passage sans inventer de fait ni de chiffre.", needs: "selection" },
    { label: "Traduire en anglais", ask: "Traduis ce texte en anglais." },
    { label: "Traduire en français", ask: "Traduis ce texte en français." },
    { label: "Résumer", ask: "Résume ce texte en quelques points.", profile: "summarize" },
    { label: "Proposer la suite", ask: "Propose la suite de ce texte, dans le même ton, en un ou deux paragraphes." },
    { label: "Liste des tâches", ask: "Relève les actions à faire et présente-les en liste à cocher (- [ ] …)." },
  ],
  en: [
    { label: "Correct", ask: "Correct spelling and grammar without changing the meaning.", needs: "selection" },
    { label: "Rephrase", ask: "Rephrase this passage more clearly, adding nothing.", needs: "selection" },
    { label: "Shorten", ask: "Shorten this passage by half, keeping the essentials.", needs: "selection" },
    { label: "Expand", ask: "Expand this passage without inventing facts or figures.", needs: "selection" },
    { label: "Translate to French", ask: "Translate this text into French." },
    { label: "Translate to English", ask: "Translate this text into English." },
    { label: "Summarise", ask: "Summarise this text in a few points.", profile: "summarize" },
    { label: "Suggest what follows", ask: "Suggest what comes next, in the same tone, in one or two paragraphs." },
    { label: "List the tasks", ask: "List the actions to do as a checklist (- [ ] …)." },
  ],
};
const SHEET: Record<"fr" | "en", WriterAction[]> = {
  fr: [
    { label: "Créer un tableau", ask: "Propose un tableau utile sur ce sujet, avec une ligne de titres." },
    { label: "Expliquer les formules", ask: "Explique simplement les formules de la feuille.", profile: "summarize" },
    {
      label: "Analyser les données",
      ask: "Relève les tendances, les écarts et les valeurs à vérifier.",
      profile: "summarize",
    },
    {
      label: "Corriger les textes",
      ask: "Corrige l'orthographe des textes et rends le même tableau.",
      needs: "selection",
    },
    {
      label: "Traduire en anglais",
      ask: "Traduis les textes en anglais et rends le même tableau.",
      needs: "selection",
    },
  ],
  en: [
    { label: "Create a table", ask: "Suggest a useful table on this subject, with a row of titles." },
    { label: "Explain the formulas", ask: "Explain simply the formulas of the sheet.", profile: "summarize" },
    { label: "Analyse the data", ask: "Point out trends, gaps and values to check.", profile: "summarize" },
    {
      label: "Correct the texts",
      ask: "Correct the spelling of the texts and return the same table.",
      needs: "selection",
    },
    {
      label: "Translate to French",
      ask: "Translate the texts into French and return the same table.",
      needs: "selection",
    },
  ],
};
const SHEET_RULES = {
  fr: "Le contenu donne les lettres des colonnes et les numéros des lignes ; la cellule active est entre crochets à la fin. Pour une formule, réponds seulement par la formule, qui commence par =. Pour un tableau, réponds seulement par un tableau Markdown, formules comprises. N'invente aucun chiffre.",
  en: "The content gives the letters of the columns and the numbers of the rows; the active cell is in brackets at the end. For a formula, answer only with the formula, starting with =. For a table, answer only with a Markdown table, formulas included. Do not invent figures.",
};
const SHEET_LABELS = {
  fr: { after: "Écrire dans la cellule active", end: "Ajouter sous le tableau" },
  en: { after: "Write in the active cell", end: "Add below the table" },
};
const SLIDES: Record<"fr" | "en", WriterAction[]> = {
  fr: [
    { label: "Proposer un plan", ask: "Propose la suite de cette présentation, en 5 à 8 diapositives." },
    {
      label: "Améliorer la diapositive",
      ask: "Rends cette diapositive plus claire et plus courte.",
      needs: "selection",
    },
    {
      label: "Notes de l'orateur",
      ask: "Rédige les notes de l'orateur de cette diapositive. Commence par « Notes : ».",
    },
    { label: "Traduire en anglais", ask: "Traduis cette diapositive en anglais." },
    { label: "Traduire en français", ask: "Traduis cette diapositive en français." },
  ],
  en: [
    { label: "Suggest an outline", ask: "Suggest what follows in this presentation, in 5 to 8 slides." },
    { label: "Improve the slide", ask: "Make this slide clearer and shorter.", needs: "selection" },
    { label: "Speaker notes", ask: "Write the speaker notes of this slide. Start with “Notes: ”." },
    { label: "Translate to French", ask: "Translate this slide into French." },
    { label: "Translate to English", ask: "Translate this slide into English." },
  ],
};
const SLIDES_RULES = {
  fr: "Réponds seulement en Markdown : un titre « ## » par diapositive, puis au plus 6 points courts en liste. N'invente ni fait ni chiffre.",
  en: "Answer only in Markdown: one “##” title per slide, then at most 6 short points as a list. Do not invent facts or figures.",
};
const SLIDES_LABELS = {
  fr: { after: "Insérer après cette diapositive", end: "Ajouter à la fin", replace: "Remplacer la diapositive" },
  en: { after: "Insert after this slide", end: "Add at the end", replace: "Replace the slide" },
};
const RICH_RULES = {
  fr: "Réponds seulement par le texte demandé, en Markdown simple, sans introduction ni commentaire.",
  en: "Answer only with the requested text, in simple Markdown, without introduction or comment.",
};

/** The writing help of each type of document. The AI itself belongs to the AI base of Omni. */
export function Assistant({ kind, entity, handle }: { kind: Kind; entity: number; handle: () => EditorHandle | null }) {
  const { locale } = useT();
  const lang = locale === "en" ? "en" : "fr";
  const sheet = kind === "sheet";
  const slides = kind === "slides";
  return (
    <AiWriter
      entity={entity}
      actions={(sheet ? SHEET : slides ? SLIDES : RICH)[lang]}
      rules={(sheet ? SHEET_RULES : slides ? SLIDES_RULES : RICH_RULES)[lang]}
      {...(sheet ? { modes: ["after", "end"], labels: SHEET_LABELS[lang] } : {})}
      {...(slides ? { modes: ["after", "end", "replace"], labels: SLIDES_LABELS[lang] } : {})}
      context={() => {
        const h = handle();
        const sel = h?.selection() ?? null;
        // On a sheet something is always selected: a single cell is only the place where to write.
        const selected = sheet && !/\n[\s\S]*[\n\t]/.test(sel?.text ?? "") ? "" : (sel?.text ?? "");
        return { selection: selected, text: h?.text() ?? "", source: sel };
      }}
      onApply={(text, mode, source) => handle()?.insert(text, mode, source as Selection) ?? false}
    />
  );
}
