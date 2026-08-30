// 跨组件聊天触发总线：官网按钮 → 打开聊天窗并发送预设消息
type ChatHandler = (text?: string) => void;

let handler: ChatHandler | null = null;

export function registerChat(h: ChatHandler): void {
  handler = h;
}

export function askChat(text?: string): void {
  if (handler) handler(text);
}
