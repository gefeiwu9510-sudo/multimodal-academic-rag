import { useRef } from "react";
import { useTranslation } from "react-i18next";

export default function PaperUpload({ onUpload }: { onUpload: (file: File) => void }) {
  const { t } = useTranslation();
  const ref = useRef<HTMLInputElement>(null);
  return (
    <div>
      <input
        ref={ref}
        type="file"
        accept="application/pdf"
        aria-label={t("library.upload")}
        className="hidden"
        onChange={(e) => e.target.files?.[0] && onUpload(e.target.files[0])}
      />
      <button
        onClick={() => ref.current?.click()}
        className="px-4 py-2 bg-blue-600 text-white rounded hover:bg-blue-700"
      >
        {t("library.upload")}
      </button>
    </div>
  );
}
