import type { CSSProperties } from "react";

interface Props {
  rect: { left: number; top: number; width: number; height: number };
}

export default function BboxOverlay({ rect }: Props) {
  const style: CSSProperties = {
    position: "absolute",
    left: rect.left,
    top: rect.top,
    width: rect.width,
    height: rect.height,
    boxSizing: "border-box",
    outline: "2px solid #f59e0b",
    backgroundColor: "rgba(245,158,11,0.15)",
    pointerEvents: "none",
    zIndex: 10,
  };
  return <div style={style} data-testid="bbox-overlay" />;
}
