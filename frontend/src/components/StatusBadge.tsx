import { useTranslation } from "react-i18next";
import type { Paper } from "../types/paper";

const COLORS: Record<Paper["status"], string> = {
  pending: "bg-gray-200 text-gray-700",
  processing: "bg-yellow-100 text-yellow-800",
  ready: "bg-green-100 text-green-800",
  partial: "bg-orange-100 text-orange-800",
  failed: "bg-red-100 text-red-800",
};

export default function StatusBadge({ status }: { status: Paper["status"] }) {
  const { t } = useTranslation();
  return (
    <span className={`px-2 py-0.5 rounded text-xs font-medium ${COLORS[status]}`}>
      {t(`status.${status}`)}
    </span>
  );
}
