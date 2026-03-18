import type { Language } from "../types/review";

interface LanguageSelectProps {
  value: Language;
  onChange: (lang: Language) => void;
  disabled: boolean;
}

const LANGUAGES: { value: Language; label: string }[] = [
  { value: "python", label: "Python" },
  { value: "typescript", label: "TypeScript" },
  { value: "java", label: "Java" },
];

export function LanguageSelect({ value, onChange, disabled }: LanguageSelectProps) {
  return (
    <select
      value={value}
      onChange={(e) => onChange(e.target.value as Language)}
      disabled={disabled}
      className="px-3 py-2 border border-gray-300 rounded-lg bg-white text-sm disabled:opacity-50"
    >
      {LANGUAGES.map((lang) => (
        <option key={lang.value} value={lang.value}>
          {lang.label}
        </option>
      ))}
    </select>
  );
}
