import type { CSSProperties } from "react";

interface Props {
  bbox: number[];
  pageWidth: number;
  pageHeight: number;
}

export default function BboxOverlay({ bbox, pageWidth, pageHeight }: Props) {
  const [x0, y0, x1, y1] = bbox;
  const style: CSSProperties = {
    position: "absolute",
    left: x0 * pageWidth,
    top: y0 * pageHeight,
    width: (x1 - x0) * pageWidth,
    height: (y1 - y0) * pageHeight,
    border: "2px solid #f59e0b",
    backgroundColor: "rgba(245,158,11,0.15)",
    pointerEvents: "none",
  };
  return <div style={style} data-testid="bbox-overlay" />;
}
