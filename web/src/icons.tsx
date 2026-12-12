/** Bộ icon nét đồng nhất (lưới 24, nét 1.8, màu theo currentColor). Viết tay bằng SVG nội tuyến để không thêm thư viện:
 * ~15 icon, mỗi icon vài trăm byte. Icon chỉ để trang trí nên luôn aria-hidden; nhãn nằm ở chữ hoặc aria-label của nút. */
import type { ReactNode } from "react";

const PATHS: Record<string, ReactNode> = {
  compass: <><circle cx="12" cy="12" r="9" /><path d="m15.5 8.5-2 5-5 2 2-5z" /></>,
  chat: <path d="M20 12a8 8 0 0 1-11.6 7.1L4 20l1-4.2A8 8 0 1 1 20 12Z" />,
  calendar: <><rect x="3.5" y="5" width="17" height="15.5" rx="3" /><path d="M8 3v4M16 3v4M3.5 10h17M8 14h3" /></>,
  suitcase: <><rect x="3.5" y="7" width="17" height="13" rx="3" /><path d="M9 7V5.5A1.5 1.5 0 0 1 10.5 4h3A1.5 1.5 0 0 1 15 5.5V7M3.5 12.5h17" /></>,
  headphones: <><path d="M4 15v-3a8 8 0 0 1 16 0v3" /><rect x="3.5" y="14" width="4.5" height="6" rx="1.8" /><rect x="16" y="14" width="4.5" height="6" rx="1.8" /></>,
  bookmark: <path d="M7 3.5h10a1 1 0 0 1 1 1V21l-6-4-6 4V4.5a1 1 0 0 1 1-1Z" />,
  shield: <><path d="M12 3 4.5 6v5.5c0 4.6 3.2 8.2 7.5 9.5 4.3-1.3 7.5-4.9 7.5-9.5V6Z" /><path d="m8.8 12.2 2.3 2.3 4.2-4.4" /></>,
  chart: <><path d="M4 20h16" /><rect x="5.5" y="11" width="3" height="6.5" rx="1" /><rect x="10.5" y="6.5" width="3" height="11" rx="1" /><rect x="15.5" y="13.5" width="3" height="4" rx="1" /></>,
  search: <><circle cx="11" cy="11" r="6.5" /><path d="m16 16 4 4" /></>,
  send: <><path d="M21 3 10.2 13.8" /><path d="M21 3 14.4 21l-4.2-7.2L3 9.6Z" /></>,
  left: <path d="m14.5 6-6 6 6 6" />,
  right: <path d="m9.5 6 6 6-6 6" />,
  globe: <><circle cx="12" cy="12" r="9" /><path d="M3 12h18M12 3c2.6 2.6 3.8 5.6 3.8 9s-1.2 6.4-3.8 9c-2.6-2.6-3.8-5.6-3.8-9S9.4 5.6 12 3Z" /></>,
  pin: <><path d="M12 21s-6.5-5.6-6.5-11a6.5 6.5 0 0 1 13 0c0 5.4-6.5 11-6.5 11Z" /><circle cx="12" cy="10" r="2.3" /></>,
  check: <path d="m5 12.5 4.5 4.5L19 7.5" />,
  x: <path d="M6 6l12 12M18 6 6 18" />,
  pause: <path d="M9 5.5v13M15 5.5v13" />,
};

export type IconName = keyof typeof PATHS;

export function Icon({ name, size = 18, className }: { name: IconName; size?: number; className?: string }) {
  return (
    <svg className={className ? `ico ${className}` : "ico"} width={size} height={size} viewBox="0 0 24 24" fill="none"
      stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" focusable="false">
      {PATHS[name]}
    </svg>
  );
}

/** Máy bay nhìn từ trên xuống, mũi hướng sang phải (0°) để xoay theo hướng bay. Tâm hình ở (0,0) trong khung 64×64. */
export function Plane({ size = 64, className }: { size?: number; className?: string }) {
  return (
    <svg className={className} width={size} height={size} viewBox="-32 -32 64 64" aria-hidden="true" focusable="false">
      <path fill="currentColor" d="M27 0c0-1.9-1.6-3-3.6-3H6.2L-8.8-24.5c-.4-.6-1-.9-1.7-.9h-3.2c-.9 0-1.5.9-1.2 1.7L-8.6-3H-19l-5.1-6.8c-.3-.4-.8-.7-1.3-.7h-2.1c-.8 0-1.3.8-1.1 1.5L-26.3 0l-2.3 9c-.2.7.3 1.5 1.1 1.5h2.1c.5 0 1-.3 1.3-.7L-19 3h10.4l-6.3 20.7c-.3.8.3 1.7 1.2 1.7h3.2c.7 0 1.3-.3 1.7-.9L6.2 3h17.2C25.4 3 27 1.9 27 0Z" />
    </svg>
  );
}
