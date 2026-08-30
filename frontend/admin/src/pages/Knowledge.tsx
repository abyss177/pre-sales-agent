import { useCallback, useEffect, useState } from "react";
import { Button, Card, Drawer, Input, Modal, Popconfirm, Progress, Switch, Table, Tag, Upload, message } from "antd";
import { InboxOutlined } from "@ant-design/icons";
import { knowledgeApi } from "../api";
import type { KnowledgeDoc } from "../types";

const statusColor: Record<string, string> = {
  done: "green", processing: "processing", pending: "default", failed: "red",
};

export default function Knowledge() {
  const [docs, setDocs] = useState<KnowledgeDoc[]>([]);
  const [loading, setLoading] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [chunks, setChunks] = useState<Array<{ id: number; content: string; chunk_index: number; char_count: number; is_active: boolean }>>([]);
  const [chunkOpen, setChunkOpen] = useState(false);
  const [searchQ, setSearchQ] = useState("");
  const [searchRes, setSearchRes] = useState<Array<{ content: string; similarity: number | null; source?: string }>>([]);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const d = (await knowledgeApi.list()) as { documents: KnowledgeDoc[] };
      setDocs(d.documents);
    } finally { setLoading(false); }
  }, []);

  useEffect(() => { load(); }, [load]);

  const upload = async (file: File) => {
    setUploading(true);
    try {
      await knowledgeApi.upload(file);
      message.success("上传成功，正在解析入库");
      load();
    } catch (e) {
      message.error(e instanceof Error ? e.message : "上传失败");
    } finally { setUploading(false); }
    return false;
  };

  const viewChunks = async (docId: number) => {
    const d = (await knowledgeApi.chunks(docId)) as {
      chunks: Array<{ id: number; content: string; chunk_index: number; char_count: number; is_active: boolean }>;
    };
    setChunks(d.chunks);
    setChunkOpen(true);
  };

  const delDoc = async (id: number) => {
    await knowledgeApi.deleteDoc(id);
    message.success("文档已删除");
    load();
  };

  const toggleChunk = async (chunkId: number, active: boolean) => {
    await knowledgeApi.toggleChunk(chunkId, active);
    message.success(active ? "切片已启用" : "切片已停用");
    setChunks((prev) => prev.map((c) => (c.id === chunkId ? { ...c, is_active: active } : c)));
  };

  const doSearch = async () => {
    if (!searchQ) return;
    const d = (await knowledgeApi.searchTest(searchQ)) as { results: typeof searchRes };
    setSearchRes(d.results);
  };

  return (
    <div>
      <Card title="知识库文档" extra={
        <Upload.Dragger accept=".md,.txt,.pdf,.docx" showUploadList={false} beforeUpload={upload}>
          <Button type="primary" loading={uploading} icon={<InboxOutlined />}>上传文档</Button>
        </Upload.Dragger>
      }>
        <Table<KnowledgeDoc>
          rowKey="id"
          loading={loading}
          dataSource={docs}
          pagination={false}
          columns={[
            { title: "文档名", dataIndex: "name", ellipsis: true },
            { title: "类型", dataIndex: "file_type", width: 80 },
            {
              title: "状态", dataIndex: "status", width: 110,
              render: (v) => <Tag color={statusColor[v] ?? "default"}>{v}</Tag>,
            },
            { title: "切片数", dataIndex: "chunk_count", width: 90 },
            { title: "错误", dataIndex: "error_msg", ellipsis: true },
            { title: "操作", width: 170, render: (_, r) => (
              <>
                <Button size="small" onClick={() => viewChunks(r.id)}>查看切片</Button>
                <Popconfirm
                  title="确认删除该文档及其全部切片？"
                  okText="删除" cancelText="取消"
                  onConfirm={() => delDoc(r.id)}
                >
                  <Button size="small" danger style={{ marginLeft: 8 }}>删除</Button>
                </Popconfirm>
              </>
            )},
          ]}
        />
      </Card>

      <Card title="检索测试" style={{ marginTop: 16 }}>
        <div style={{ display: "flex", gap: 8, marginBottom: 12 }}>
          <Input
            placeholder="输入测试查询，如「支持抖音吗」"
            value={searchQ}
            onChange={(e) => setSearchQ(e.target.value)}
            onPressEnter={doSearch}
          />
          <Button type="primary" onClick={doSearch}>检索</Button>
        </div>
        {searchRes.map((r, i) => (
          <div key={i} style={{ padding: "10px 12px", border: "1px solid #E2E8F0", borderRadius: 8, marginBottom: 8 }}>
            <div style={{ fontSize: 13 }}>{r.content}</div>
            <div style={{ fontSize: 11, color: "#94A3B8", marginTop: 4 }}>
              {r.similarity != null ? (
                <>
                  <Tag color="blue" style={{ marginRight: 6 }}>向量检索</Tag>
                  相似度 {r.similarity.toFixed(4)}
                </>
              ) : (
                <Tag color="orange">关键词匹配</Tag>
              )}
            </div>
          </div>
        ))}
      </Card>

      <Drawer title="文档切片" width={500} open={chunkOpen} onClose={() => setChunkOpen(false)}>
        {chunks.map((c) => (
          <div key={c.id} style={{ padding: "10px 12px", border: "1px solid #E2E8F0", borderRadius: 8, marginBottom: 8 }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 4 }}>
              <span style={{ fontSize: 12, color: "#94A3B8" }}>#{c.chunk_index} · {c.char_count} 字符</span>
              <span>
                <Tag color={c.is_active ? "green" : "default"}>{c.is_active ? "启用" : "停用"}</Tag>
                <Switch
                  size="small"
                  checked={c.is_active}
                  onChange={(v) => toggleChunk(c.id, v)}
                  checkedChildren="启用" unCheckedChildren="停用"
                />
              </span>
            </div>
            <div style={{ fontSize: 13 }}>{c.content}</div>
          </div>
        ))}
      </Drawer>
    </div>
  );
}
