"use client";

import { useState } from "react";

import { useT } from "@/i18n/client";

import { Dialog } from "./dialog";
import { richWords } from "./rich/words";

const GROUPS: [string, string, string][] = [
  ["Ponctuation", "Punctuation", "« » “ ” ‘ ’ „ … – — • · ¶ § † ‡ © ® ™ ° ª º ¿ ¡ № ‰"],
  ["Flèches", "Arrows", "← ↑ → ↓ ↔ ↕ ↖ ↗ ↘ ↙ ⇐ ⇒ ⇔ ⇑ ⇓ ↩ ↪ ↺ ↻ ➜ ➤ ▶ ◀ ▲ ▼"],
  ["Mathématiques", "Mathematics", "± × ÷ = ≠ ≈ ≡ < > ≤ ≥ ∞ √ ∑ ∏ ∫ ∂ ∆ ∈ ∉ ∩ ∪ ⊂ ∀ ∃ ½ ⅓ ¼ ¾ ⅔ ¹ ² ³ ⁴ ₁ ₂ ₃ π µ Ω"],
  ["Monnaies", "Currencies", "€ $ £ ¥ ₣ ₦ ₵ ₹ ¢ ¤ ₿"],
  [
    "Lettres",
    "Letters",
    "À Â Æ Ç É È Ê Ë Î Ï Ô Œ Ù Û Ü Ÿ à â æ ç é è ê ë î ï ô œ ù û ü ÿ ñ ß Ɓ ɓ Ɗ ɗ Ɛ ɛ Ɔ ɔ Ŋ ŋ Ǝ ǝ Ʉ ʉ α β γ δ θ λ σ φ ω",
  ],
  ["Signes", "Signs", "☐ ☑ ☒ ✓ ✔ ✗ ✘ ★ ☆ ● ○ ■ □ ◆ ◇ ☎ ✉ ✂ ✎ ⚑ ⚠ ⓘ ♥ ♦ ♣ ♠ ♪ ☀ ☁ ☂"],
  [
    "Visages",
    "Faces",
    "😀 😃 😄 😁 😅 😂 🙂 😉 😊 😍 😘 😎 🤔 😐 😴 😮 😢 😭 😡 🤒 🥳 🤝 👍 👎 👏 🙏 💪 👋 ✋ ☝ 👀 🧠",
  ],
  [
    "Objets",
    "Objects",
    "📌 📎 📅 📆 ⏰ ⏳ 📞 📱 💻 🖨 📧 📁 📂 📄 📊 📈 📉 📝 ✏ 🔍 🔒 🔑 💡 🔔 🎯 🏆 🎁 🎉 💰 💳 🧾 🛒 🏠 🏢 🏥 🏫 🚗 🚚 ✈ 🌍 🌱 🔥 ✅ ❌ ❗ ❓ ⭐ ❤",
  ],
];

export function SymbolsDialog({ onPick, onClose }: { onPick: (s: string) => void; onClose: () => void }) {
  const { locale } = useT();
  const w = richWords(locale);
  const [group, setGroup] = useState(0);
  return (
    <Dialog title={w.symbols} closeLabel={w.close} onClose={onClose}>
      <div className="mb-3 flex flex-wrap gap-1">
        {GROUPS.map((g, i) => (
          <button
            key={g[0]}
            type="button"
            aria-pressed={i === group}
            className={`rounded-md px-2 py-1 text-sm ${i === group ? "bg-brand-subtle font-medium text-brand" : "hover:bg-gray-100 dark:hover:bg-gray-800"}`}
            onClick={() => setGroup(i)}
          >
            {locale === "en" ? g[1] : g[0]}
          </button>
        ))}
      </div>
      <div className="grid grid-cols-[repeat(auto-fill,minmax(2.5rem,1fr))] gap-1">
        {GROUPS[group][2].split(" ").map((s) => (
          <button
            key={s}
            type="button"
            className="aspect-square rounded-md border border-line text-xl hover:border-brand hover:bg-brand-subtle"
            onClick={() => onPick(s)}
          >
            {s}
          </button>
        ))}
      </div>
    </Dialog>
  );
}
