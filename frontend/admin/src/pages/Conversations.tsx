import { useCallback, useEffect, useState } from "react";
import {
  Button, Card, Drawer, Input, List, Popconfirm, Table, Tabs, Tag, message,
} from "antd";
import { convApi } from "../api";
import type { Conversation, MessageItem } from "../types";

const statusTag: Record<string, { color: string; text: string }> = {
  active: { color: "green", text: "进行中" },
  closed: { color: "default", text: "已关闭" },
  transferred: { color: "orange", text: "待接手" },
};

const intentColor = (s: number | null) =>
  s == null ? "default" : s >= 70 ? "green" : s >= 40 ? "orange" : "red";

export default function Conversations() {
  const [tab, setTab] = useState("all");
  const [list, setList] = useState<Conversation[]>([]);
  const [loading, setLoading] = useState(false);
  const [detail, setDetail] = useState<MessageItem[] | null>(null);
  const [detailId, setDetailId] = useState<number | null>(null);
  const [detailSession, setDetailSession] = useState<{ status: string; owner_sales_id: number | null } | null>(null);
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const d = (await convApi.list(tab === "queue" ? "transferred" : "")) as {
        conversations: Conversation[];
      };
      setList(d.conversations);
    } finally {
      setLoading(false);
    }
  }, [tab]);

  useEffect(() => { load(); }, [load]);

  type DetailResp = {
    session: { status: string; owner_sales_id: number | null };
    messages: MessageItem[];
  };
  // 拉详情（消息 + 会话状态），供判断是否人工接管中
  const fetchDetail = useCallback(async (id: number) => {
    const d = (await convApi.detail(id)) as DetailResp;
    setDetail(d.messages);
    setDetailSession(d.session ?? null);
  }, []);

  // 抽屉打开时每 3s 轮询详情：实时看到客户在访客端发的新消息
  useEffect(() => {
    if (!drawerOpen || detailId == null) return;
    const t = setInterval(async () => {
      try {
        await fetchDetail(detailId);
      } catch {
        /* 轮询失败忽略，下轮再试 */
      }
    }, 3000);
    return () => clearInterval(t);
  }, [drawerOpen, detailId, fetchDetail]);

  const showDetail = async (id: number) => {
    setDetailId(id);
    await fetchDetail(id);
    setDrawerOpen(true);
  };

  const takeover = async (id: number) => {
    await convApi.takeover(id);
    message.success("已接手，可继续与客户对话");
    load();
    // 接手后直接打开对话抽屉，销售立即能看到聊天框
    await showDetail(id);
  };

  const sendHuman = async () => {
    const text = input.trim();
    if (!text || detailId == null || sending) return;
    setSending(true);
    try {
      await convApi.sendMessage(detailId, text);
      setInput("");
      message.success("已发送给访客");
      // 刷新对话记录，展示最新消息
      await fetchDetail(detailId);
    } catch (e) {
      message.error(e instanceof Error ? e.message : "发送失败");
    } finally {
      setSending(false);
    }
  };

  const endHuman = async () => {
    if (detailId == null) return;
    await convApi.close(detailId);
    message.success("已结束人工服务，客户将回到 AI 顾问模式");
    setDrawerOpen(false);
    setDetail(null);
    setDetailId(null);
    setInput("");
    load();
  };

  return (
    <Card>
      <Tabs
        activeKey={tab}
        onChange={setTab}
        items={[
          { key: "all", label: "全部会话" },
          { key: "queue", label: `转人工队列（${list.filter((c) => c.transferred).length}）` },
        ]}
      />
      <Table<Conversation>
        rowKey="id"
        loading={loading}
        dataSource={list}
        pagination={{ pageSize: 10 }}
        columns={[
          { title: "ID", dataIndex: "id", width: 60 },
          {
            title: "状态", dataIndex: "status", width: 90,
            render: (v) => <Tag color={statusTag[v]?.color}>{statusTag[v]?.text}</Tag>,
          },
          {
            title: "意向分", dataIndex: "intent_score", width: 90,
            render: (v) => (v == null ? "—" : <Tag color={intentColor(v)}>{v}</Tag>),
          },
          { title: "最近消息", dataIndex: "last_message", ellipsis: true },
          { title: "来源页", dataIndex: "source_page", width: 140, ellipsis: true },
          {
            title: "操作", width: 180, render: (_, r) => (
              <>
                <Button size="small" onClick={() => showDetail(r.id)}>详情</Button>
                {r.transferred && (
                  <Button size="small" type="primary" style={{ marginLeft: 8 }} onClick={() => takeover(r.id)}>
                    接手
                  </Button>
                )}
              </>
            ),
          },
        ]}
      />

      <Drawer title="对话记录" width={440} open={drawerOpen} onClose={() => setDrawerOpen(false)}>
        <List
          style={{ height: 420, overflow: "auto", marginBottom: 12 }}
          dataSource={detail ?? []}
          renderItem={(m) => {
            const isUser = m.role === "user";
            const isHuman = m.role === "human" || m.agent_type === "human";
            return (
              <List.Item style={{ justifyContent: isUser ? "flex-end" : "flex-start", borderBottom: "none" }}>
                <div
                  style={{
                    maxWidth: "80%", padding: "8px 12px", borderRadius: 10, fontSize: 13,
                    background: isUser ? "#4F46E5" : isHuman ? "#FEF3C7" : "#fff",
                    color: isUser ? "#fff" : "#0F172A",
                    border: isUser ? "none" : isHuman ? "1px solid #F59E0B" : "1px solid #E2E8F0",
                  }}
                >
                  {m.content}
                  <div style={{ fontSize: 11, opacity: .6, marginTop: 4 }}>
                    {isUser ? "客户" : isHuman ? "👤 人工顾问" : m.agent_type || "顾问"}
                    {m.intent_score != null ? ` · 意向 ${m.intent_score}` : ""}
                  </div>
                </div>
              </List.Item>
            );
          }}
        />
        {detailSession && (detailSession.owner_sales_id != null || detailSession.status === "transferred") ? (
          <>
            <div style={{ display: "flex", gap: 8 }}>
              <Input
                placeholder="以人工顾问身份回复访客…"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onPressEnter={sendHuman}
                disabled={sending}
              />
              <Button type="primary" loading={sending} onClick={sendHuman}>发送</Button>
            </div>
            <Popconfirm
              title="结束本次人工服务？"
              description="客户将回到 AI 顾问模式；如需再服务，客户发「转人工」即可重新接入。"
              okText="结束" cancelText="取消"
              onConfirm={endHuman}
            >
              <Button danger block style={{ marginTop: 10 }}>结束对话，交回 AI 顾问</Button>
            </Popconfirm>
          </>
        ) : (
          <div style={{ textAlign: "center", color: "#94A3B8", fontSize: 12, padding: "8px 0" }}>
            该会话由 AI 顾问接待，无人工操作项
          </div>
        )}
      </Drawer>
    </Card>
  );
}
