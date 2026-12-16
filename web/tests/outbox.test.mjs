import assert from "node:assert/strict";
import { test } from "node:test";
import { mergeQueue } from "../src/outbox.ts";

test("gộp các tin nhắn rời thành 1 tin, giữ thứ tự", () => {
  assert.deepEqual(mergeQueue(["đi Huế nha", "2 người", "3 triệu"]), { text: "đi Huế nha\n2 người\n3 triệu", count: 3 });
  assert.deepEqual(mergeQueue([]), { text: "", count: 0 });
});

test("không vượt 2000 ký tự của server, phần dư để lượt sau", () => {
  assert.equal(mergeQueue(["a".repeat(1500), "b".repeat(499), "c"]).count, 2);
  assert.equal(mergeQueue(["a".repeat(2000), "b"]).count, 1);
});
