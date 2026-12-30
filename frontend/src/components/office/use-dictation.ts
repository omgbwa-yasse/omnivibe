import { useCallback, useEffect, useRef, useState } from "react";

type Result = { isFinal: boolean; 0: { transcript: string } };
type Recognition = {
  lang: string;
  continuous: boolean;
  interimResults: boolean;
  onresult: ((e: { resultIndex: number; results: ArrayLike<Result> }) => void) | null;
  onend: (() => void) | null;
  onerror: ((e: { error: string }) => void) | null;
  start(): void;
  stop(): void;
};

/** Voice typing by the browser. `toggle` gives false when the browser has none. */
export function useDictation(locale: string, onText: (t: string) => void) {
  const [on, setOn] = useState(false);
  const rec = useRef<Recognition | null>(null);
  const say = useRef(onText);
  useEffect(() => {
    say.current = onText;
  });
  useEffect(
    () => () => {
      const r = rec.current;
      rec.current = null;
      r?.stop();
    },
    [],
  );
  const toggle = useCallback((): boolean => {
    if (rec.current) {
      const r = rec.current;
      rec.current = null;
      r.stop();
      setOn(false);
      return true;
    }
    const w = window as unknown as Record<string, (new () => Recognition) | undefined>;
    const Maker = w.SpeechRecognition ?? w.webkitSpeechRecognition;
    if (!Maker) return false;
    const r = new Maker();
    r.lang = locale === "en" ? "en-GB" : "fr-FR";
    r.continuous = true;
    r.interimResults = false;
    r.onresult = (e) => {
      for (let i = e.resultIndex; i < e.results.length; i++)
        if (e.results[i].isFinal) say.current(e.results[i][0].transcript.trim());
    };
    r.onerror = (e) => {
      if (e.error === "no-speech") return;
      rec.current = null;
      setOn(false);
    };
    // The browser stops after a silence: go on until the person stops it.
    r.onend = () => rec.current === r && r.start();
    rec.current = r;
    r.start();
    setOn(true);
    return true;
  }, [locale]);
  return { on, toggle };
}
