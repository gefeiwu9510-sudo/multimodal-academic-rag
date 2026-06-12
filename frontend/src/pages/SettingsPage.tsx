import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useTranslation } from "react-i18next";
import {
  getLlmSettings,
  getParserSettings,
  setLlmProvider,
  setParserMode,
} from "../api/client";

export default function SettingsPage() {
  const { t, i18n } = useTranslation();
  const [provider, setProvider] = useState<"deepseek" | "dashscope">("deepseek");
  const [parser, setParser] = useState<"docling" | "mineru">("mineru");

  useEffect(() => {
    getLlmSettings().then((s) => setProvider(s.provider as "deepseek" | "dashscope"));
    getParserSettings().then((s) => setParser(s.parser as "docling" | "mineru"));
  }, []);

  const changeProvider = async (p: "deepseek" | "dashscope") => {
    await setLlmProvider(p);
    setProvider(p);
  };

  const changeParser = async (p: "docling" | "mineru") => {
    await setParserMode(p);
    setParser(p);
  };

  const changeLanguage = (lang: "zh" | "en") => {
    i18n.changeLanguage(lang);
    localStorage.setItem("lang", lang);
  };

  return (
    <div className="max-w-lg mx-auto p-6 space-y-8">
      <Link to="/" className="text-sm text-gray-600">
        ← {t("settings.back")}
      </Link>
      <h1 className="text-2xl font-bold">{t("settings.title")}</h1>

      <section>
        <h2 className="font-medium mb-2">{t("settings.language")}</h2>
        <div className="flex gap-3">
          <button
            type="button"
            onClick={() => changeLanguage("zh")}
            className={`px-4 py-2 rounded border ${i18n.language === "zh" ? "border-blue-600 bg-blue-50" : ""}`}
          >
            {t("settings.langZh")}
          </button>
          <button
            type="button"
            onClick={() => changeLanguage("en")}
            className={`px-4 py-2 rounded border ${i18n.language === "en" ? "border-blue-600 bg-blue-50" : ""}`}
          >
            {t("settings.langEn")}
          </button>
        </div>
      </section>

      <section>
        <h2 className="font-medium mb-2">{t("settings.parser")}</h2>
        <div className="flex flex-col gap-2 sm:flex-row sm:gap-3">
          <button
            type="button"
            onClick={() => changeParser("docling")}
            className={`px-4 py-2 rounded border text-left ${parser === "docling" ? "border-blue-600 bg-blue-50" : ""}`}
          >
            {t("settings.parserFast")}
          </button>
          <button
            type="button"
            onClick={() => changeParser("mineru")}
            className={`px-4 py-2 rounded border text-left ${parser === "mineru" ? "border-blue-600 bg-blue-50" : ""}`}
          >
            {t("settings.parserAccurate")}
          </button>
        </div>
        <p className="text-xs text-gray-500 mt-2">{t("settings.parserHint")}</p>
      </section>

      <section>
        <h2 className="font-medium mb-2">{t("settings.llm")}</h2>
        <div className="flex gap-3">
          <button
            type="button"
            onClick={() => changeProvider("deepseek")}
            className={`px-4 py-2 rounded border ${provider === "deepseek" ? "border-blue-600 bg-blue-50" : ""}`}
          >
            {t("settings.deepseek")}
          </button>
          <button
            type="button"
            onClick={() => changeProvider("dashscope")}
            className={`px-4 py-2 rounded border ${provider === "dashscope" ? "border-blue-600 bg-blue-50" : ""}`}
          >
            {t("settings.qwen")}
          </button>
        </div>
      </section>
    </div>
  );
}
