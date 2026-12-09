import { useTranslation } from "react-i18next";
import { LANGS } from "../i18n";
import { SegmentedControl } from "./SegmentedControl";

export function LanguageSwitch({ size = "md" }: { size?: "md" | "maker" }) {
  const { i18n } = useTranslation();
  const cur = i18n.language === "kn" ? "kn" : "en";
  return (
    <SegmentedControl
      label="Language / ಭಾಷೆ"
      size={size}
      value={cur}
      onChange={(l) => void i18n.changeLanguage(l)}
      items={LANGS.map((l) => ({ value: l.code, label: l.label, lang: l.code }))}
    />
  );
}
