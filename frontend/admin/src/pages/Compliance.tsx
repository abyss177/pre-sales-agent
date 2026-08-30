import { useCallback, useEffect, useState } from "react";
import { Button, Card, Form, Input, Modal, Select, Table, Tabs, Tag, message } from "antd";
import { complianceApi } from "../api";
import type { BlockWordItem, ComplianceRecordItem } from "../types";

const verdictTag: Record<string, { color: string; text: string }> = {
  PASS: { color: "green", text: "通过" },
  WARN: { color: "orange", text: "预警" },
  BLOCK: { color: "red", text: "拦截" },
};

export default function Compliance() {
  const [records, setRecords] = useState<ComplianceRecordItem[]>([]);
  const [words, setWords] = useState<BlockWordItem[]>([]);
  const [verdict, setVerdict] = useState("");
  const [wordOpen, setWordOpen] = useState(false);
  const [editing, setEditing] = useState<BlockWordItem | null>(null);
  const [form] = Form.useForm();

  const load = useCallback(async () => {
    const r = (await complianceApi.records(verdict)) as { records: ComplianceRecordItem[] };
    setRecords(r.records);
    const w = (await complianceApi.words()) as { words: BlockWordItem[] };
    setWords(w.words);
  }, [verdict]);

  useEffect(() => { load(); }, [load]);

  const openAdd = () => {
    setEditing(null);
    form.resetFields();
    setWordOpen(true);
  };

  const openEdit = (w: BlockWordItem) => {
    setEditing(w);
    form.setFieldsValue({ word: w.word, category: w.category, severity: w.severity });
    setWordOpen(true);
  };

  const submitWord = async (values: Record<string, unknown>) => {
    if (editing) {
      await complianceApi.updateWord(editing.id, values);
      message.success("违禁词已更新");
    } else {
      await complianceApi.createWord(values);
      message.success("已添加违禁词");
    }
    setWordOpen(false);
    load();
  };

  const delWord = async (id: number) => {
    await complianceApi.deleteWord(id);
    message.success("已删除");
    load();
  };

  const review = async (id: number, status: string) => {
    await complianceApi.review(id, status);
    message.success("已审核");
    load();
  };

  return (
    <Card>
      <Tabs items={[{ key: "records", label: "质检记录" }, { key: "words", label: "违禁词" }]}>
        {/* 质检记录 */}
        <div>
          <Select
            value={verdict || "全部"}
            style={{ width: 140, marginBottom: 12 }}
            onChange={(v) => setVerdict(v === "全部" ? "" : v)}
            options={["全部", "PASS", "WARN", "BLOCK"].map((v) => ({ value: v, label: v }))}
          />
          <Table
            rowKey="id"
            dataSource={records}
            pagination={{ pageSize: 10 }}
            columns={[
              { title: "会话", dataIndex: "session_id", width: 80 },
              {
                title: "结果", dataIndex: "verdict", width: 80,
                render: (v) => <Tag color={verdictTag[v]?.color}>{verdictTag[v]?.text}</Tag>,
              },
              { title: "命中词", dataIndex: "matched_word", width: 120 },
              { title: "详情", dataIndex: "check_detail", ellipsis: true },
              {
                title: "操作", width: 160, render: (_, r) => (
                  r.verdict !== "PASS" && !r.review_status ? (
                    <>
                      <Button size="small" type="primary" onClick={() => review(r.id, "violation")}>标记违规</Button>
                      <Button size="small" style={{ marginLeft: 6 }} onClick={() => review(r.id, "false_positive")}>误报</Button>
                    </>
                  ) : (
                    <span style={{ color: "#94A3B8" }}>{r.review_status === "violation" ? "已标记违规" : r.review_status === "false_positive" ? "已标记误报" : "—"}</span>
                  )
                ),
              },
            ]}
          />
        </div>
        {/* 违禁词 */}
        <div>
          <Button type="primary" style={{ marginBottom: 12 }} onClick={openAdd}>
            添加违禁词
          </Button>
          <Table
            rowKey="id"
            dataSource={words}
            pagination={false}
            columns={[
              { title: "词", dataIndex: "word" },
              {
                title: "分类", dataIndex: "category", width: 120,
                render: (v) => <Tag color={v === "absolute" ? "red" : v === "promise" ? "orange" : "blue"}>
                  {v === "absolute" ? "绝对化" : v === "promise" ? "效果承诺" : "竞品贬损"}
                </Tag>,
              },
              {
                title: "严重级别", dataIndex: "severity", width: 100,
                render: (v) => <Tag color={v === "high" ? "volcano" : "default"}>{v}</Tag>,
              },
              { title: "状态", dataIndex: "is_active", width: 80, render: (v) => (v ? "启用" : "停用") },
              { title: "操作", width: 140, render: (_, r) => (
                <>
                  <Button size="small" onClick={() => openEdit(r)}>编辑</Button>
                  <Button size="small" danger style={{ marginLeft: 6 }} onClick={() => delWord(r.id)}>删除</Button>
                </>
              )},
            ]}
          />
        </div>
      </Tabs>

      <Modal title={editing ? "编辑违禁词" : "添加违禁词"} open={wordOpen} onCancel={() => setWordOpen(false)} onOk={() => form.submit()}>
        <Form form={form} layout="vertical" onFinish={submitWord}>
          <Form.Item name="word" label="违禁词" rules={[{ required: true }]}>
            <Input />
          </Form.Item>
          <Form.Item name="category" label="分类" rules={[{ required: true }]}>
            <Select options={[
              { value: "absolute", label: "绝对化用语" },
              { value: "promise", label: "效果承诺" },
              { value: "competitive", label: "竞品贬损" },
            ]} />
          </Form.Item>
          <Form.Item name="severity" label="严重级别" initialValue="high">
            <Select options={[
              { value: "high", label: "高（命中即拦截）" },
              { value: "medium", label: "中" },
              { value: "low", label: "低" },
            ]} />
          </Form.Item>
        </Form>
      </Modal>
    </Card>
  );
}
