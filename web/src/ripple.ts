// Gợn sóng khi nhấn nút/chip: một listener cho cả trang thay vì gắn vào từng component.
// Chỉ animate transform/opacity; tắt khi người dùng chọn giảm chuyển động.
const TARGETS = "button:not(:disabled), .button, .nav-bottom a";
const still = window.matchMedia("(prefers-reduced-motion: reduce)");

document.addEventListener("pointerdown", (event) => {
  if (still.matches || event.button !== 0) return;
  const host = (event.target as Element).closest<HTMLElement>(TARGETS);
  if (!host) return;
  const box = host.getBoundingClientRect();
  const size = Math.hypot(box.width, box.height) * 2;
  const wave = document.createElement("span");
  wave.className = "ripple";
  wave.style.cssText = `width:${size}px;height:${size}px;left:${event.clientX - box.left - size / 2}px;top:${event.clientY - box.top - size / 2}px`;
  wave.addEventListener("animationend", () => wave.remove());
  host.append(wave);
}, { passive: true });
