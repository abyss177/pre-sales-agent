import { useCallback, useEffect, useState } from "react";
import { Button, Card, DatePicker, Form, Input, Modal, Select, Table, Tabs, Tag, message } from "antd";
import type { Dayjs } from "dayjs";
import { pricingApi } from "../api";
import type { QuotationItem } from "../types";

export default function Pricing() {
  const [config, setConfig] = useState<Array<{ id: number; product_name: string; product_code: string; base_price: number }>>([]);
  const [promos, setPromos] = useState<Array<{ id: number; name: string; product_code: string; discount_extra: number; gift_description: string; valid_from?: string; valid_to?: string }>>([]);
  const [quotes, setQuotes] = useState<QuotationItem[]>([]);
  const [promoOpen, setPromoOpen] = useState(false);
  const [form] = Form.useForm();

  const load = useCallback(async () => {
    const c = (await pricingApi.config()) as { config: typeof config };
    setConfig(c.config);
    const p = (await pricingApi.promotions()) as { promotions: typeof promos };
    setPromos(p.promotions);
    const q = (await pricingApi.quotations()) as { quotations: typeof quotes };
    setQuotes(q.quotations);
  }, []);

  useEffect(() => { load(); }, [load]);

  const updatePrice = async (id: number, base_price: number) => {
    await pricingApi.updateConfig(id, base_price);
    message.success("价格已更新");
    load();
  };

  const createPromo = async (values: Record<string, unknown>) => {
    const fmt = (v: unknown) => (v instanceof Object && "format" in (v as Dayjs) ? (v as Dayjs).format("YYYY-MM-DD HH:mm:ss") : v ?? undefined);
    const payload = {
      ...values,
      valid_from: fmt(values.valid_from),
      valid_to: fmt(values.valid_to),
    };
    await pricingApi.createPromotion(payload);
    message.success("活动已创建");
    setPromoOpen(false);
    load();
  };

  const delPromo = async (id: number) => {
    await pricingApi.deletePromotion(id);
    message.success("已删除");
    load();
  };

  const updateStatus = async (id: number, status: string) => {
    try {
      await pricingApi.updateQuotationStatus(id, status);
      message.success("报价状态已更新");
      load();
    } catch (e) {
      message.error(e instanceof Error ? e.message : "更新失败");
    }
  };

  const quoteStatus: Record<string, { color: string; text: string }> = {
    sent: { color: "blue", text: "已发送" },
    accepted: { color: "green", text: "已接受" },
    rejected: { color: "red", text: "已拒绝" },
    expired: { color: "default", text: "已过期" },
  };

  return (
    <Card>
      <Tabs items={[{ key: "config", label: "价格表" }, { key: "promo", label: "活动" }, { key: "quotes", label: "报价记录" }]}>
        {/* Tab1 价格表 */}
        <div>
          <Table
            rowKey="id"
            dataSource={config}
            pagination={false}
            columns={[
              { title: "产品", dataIndex: "product_name" },
              { title: "编码", dataIndex: "product_code", width: 130 },
              {
                title: "单价（元/人/年）", dataIndex: "base_price", width: 180,
                render: (v, r) => (
                  <Input
                    type="number"
                    defaultValue={v}
                    style={{ width: 130 }}
                    onBlur={(e) => {
                      const nv = Number(e.target.value);
                      if (nv !== v) updatePrice(r.id, nv);
                    }}
                  />
                ),
              },
            ]}
          />
        </div>
        {/* Tab2 活动 */}
        <div>
          <Button type="primary" style={{ marginBottom: 12 }} onClick={() => { form.resetFields(); setPromoOpen(true); }}>
            新增活动
          </Button>
          <Table
            rowKey="id"
            dataSource={promos}
            pagination={false}
            columns={[
              { title: "活动名", dataIndex: "name" },
              { title: "适用版本", dataIndex: "product_code", width: 120 },
              {
                title: "折扣", dataIndex: "discount_extra", width: 100,
                render: (v) => `${(v * 10).toFixed(1)}折`,
              },
              { title: "赠品", dataIndex: "gift_description" },
              {
                title: "有效期", width: 200,
                render: (_, r) => {
                  if (!r.valid_from && !r.valid_to) return <Tag>长期有效</Tag>;
                  return `${r.valid_from ? r.valid_from.slice(0, 10) : "?"} ~ ${r.valid_to ? r.valid_to.slice(0, 10) : "长期"}`;
                },
              },
              { title: "操作", width: 90, render: (_, r) => (
                <Button size="small" danger onClick={() => delPromo(r.id)}>删除</Button>
              )},
            ]}
          />
        </div>
        {/* Tab3 报价记录 */}
        <div>
          <Table
            rowKey="id"
            dataSource={quotes}
            pagination={false}
            columns={[
              { title: "ID", dataIndex: "id", width: 60 },
              { title: "会话", dataIndex: "session_id", width: 80 },
              { title: "产品", dataIndex: "product" },
              {
                title: "原价", dataIndex: "original_price", width: 120,
                render: (v) => `¥${v.toLocaleString()}`,
              },
              {
                title: "折扣", dataIndex: "discount_rate", width: 90,
                render: (v) => `${(v * 10).toFixed(1)}折`,
              },
              {
                title: "最终价", dataIndex: "final_price", width: 130,
                render: (v) => <b style={{ color: "#4F46E5" }}>¥{v.toLocaleString()}</b>,
              },
              {
                title: "状态", dataIndex: "status", width: 90,
                render: (v) => <Tag color={quoteStatus[v]?.color}>{quoteStatus[v]?.text ?? v}</Tag>,
              },
              {
                title: "改状态", width: 120,
                render: (_, r) => (
                  <Select
                    size="small"
                    value={r.status}
                    style={{ width: 100 }}
                    onChange={(nv) => updateStatus(r.id, nv as string)}
                    options={["sent", "accepted", "rejected", "expired"].map((s) => ({
                      value: s, label: quoteStatus[s]?.text ?? s,
                    }))}
                  />
                ),
              },
            ]}
          />
        </div>
      </Tabs>

      <Modal title="新增活动" open={promoOpen} onCancel={() => setPromoOpen(false)} onOk={() => form.submit()}>
        <Form form={form} layout="vertical" onFinish={createPromo}>
          <Form.Item name="name" label="活动名" rules={[{ required: true }]}>
            <Input />
          </Form.Item>
          <Form.Item name="product_code" label="适用产品编码" rules={[{ required: true }]}>
            <Input placeholder="ecommerce / basic / enterprise" />
          </Form.Item>
          <Form.Item name="discount_extra" label="额外折扣率（0.9=9折）" rules={[{ required: true }]}>
            <Input type="number" step="0.05" />
          </Form.Item>
          <Form.Item name="gift_description" label="赠品描述">
            <Input />
          </Form.Item>
          <Form.Item name="valid_from" label="生效时间" extra="不填则立即生效">
            <DatePicker showTime placeholder="开始时间" style={{ width: "100%" }} />
          </Form.Item>
          <Form.Item name="valid_to" label="失效时间" extra="不填则长期有效">
            <DatePicker showTime placeholder="结束时间" style={{ width: "100%" }} />
          </Form.Item>
        </Form>
      </Modal>
    </Card>
  );
}
