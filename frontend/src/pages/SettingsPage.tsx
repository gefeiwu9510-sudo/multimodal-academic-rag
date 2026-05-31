import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { getLlmSettings, setLlmProvider } from "../api/client";

export default function SettingsPage() {
  const { t, i18n } = useTranslation();
  const [provider, setProvider] = useState<"deepseek" | "dashscope">("deepseek");

  useEffect(() => {
    getLlmSettings().then((s) => setProvider(s.provider as "deepseek" | "dashscope"));
  }, []);

  const changeProvider = async (p: "deepseek" | "dashscope") => {
    await setLlmProvider(p);
    setProvider(p);
  };

  return (
    <div className="max-w-lg mx-auto p-6">
      <Link to="/" className="text-sm text-gray-600">
        ← Library
      </Link>
      <h1 className="text-2xl font-bold mt-4 mb-6">{t("settings.title")}</h1>

      <section className="mb-8">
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

      <section>
        <h2 className="font-medium mb-2">Language</h2>
        <div className="flex gap-3">
          <button
            type="button"
            onClick={() => {
              i18n.changeLanguage("zh");
              localStorage.setItem("lang", "zh");
            }}
            className="px-4 py-2 border rounded"
          >
            中文
          </button>
          <button
            type="button"
            onClick={() => {
              i18n.changeLanguage("en");
              localStorage.setItem("lang", "en");
            }}
            className="px-4 py-2 border rounded"
          >
            English
          </button>
        </div>
      </section>
    </div>
  );
}
