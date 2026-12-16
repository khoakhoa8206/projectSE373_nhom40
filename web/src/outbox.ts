/** Người dùng hay nhắn 2–3 câu rời nhau: đợi họ ngừng gõ rồi gửi chung 1 tin để agent đọc như một yêu cầu. */
export const MERGE_WAIT_MS = 1500;
const MAX_CHARS = 2000; // trùng MessageIn.text ở server

/** Gộp các tin đang chờ theo thứ tự, mỗi tin 1 dòng; phần vượt giới hạn của server để lại cho lượt sau. */
export function mergeQueue(queue: string[]): { text: string; count: number } {
  let text = queue[0] ?? "", count = Math.min(queue.length, 1);
  while (count < queue.length && text.length + 1 + queue[count].length <= MAX_CHARS) text += `\n${queue[count++]}`;
  return { text, count };
}
