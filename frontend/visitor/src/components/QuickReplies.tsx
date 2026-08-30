// 快捷回复胶囊（根据阶段动态变化）
const PRESETS = ["你们有什么产品？", "50人电商团队，想了解报价", "预约演示", "转人工"];

export default function QuickReplies({ onSend }: { onSend: (t: string) => void }) {
  return (
    <div className="quickbar">
      {PRESETS.map((t) => (
        <button key={t} className="pill" onClick={() => onSend(t)}>
          {t}
        </button>
      ))}
    </div>
  );
}
