import { useEffect, useState } from "react";
import { Card, Col, Row, Progress, Tag, List, Statistic } from "antd";
import {
  CustomerServiceOutlined, AimOutlined, FileDoneOutlined, TrophyOutlined,
} from "@ant-design/icons";
import { dashboardApi } from "../api";

export default function Dashboard() {
  const [stats, setStats] = useState({ today_visits: 0, leads: 0, quotes: 0, deals: 0 });
  const [funnel, setFunnel] = useState<Array<{ stage: string; count: number; rate: number }>>([]);
  const [alerts, setAlerts] = useState<Array<{ level: string; title: string; detail: string }>>([]);

  useEffect(() => {
    dashboardApi.stats().then(setStats).catch(() => {});
    dashboardApi.funnel().then((d: unknown) => setFunnel((d as { funnel: typeof funnel }).funnel)).catch(() => {});
    dashboardApi.alerts().then((d: unknown) => setAlerts((d as { alerts: typeof alerts }).alerts)).catch(() => {});
  }, []);

  const cards = [
    { title: "今日咨询", value: stats.today_visits, icon: <CustomerServiceOutlined />, color: "#4F46E5" },
    { title: "高意向线索", value: stats.leads, icon: <AimOutlined />, color: "#0EA5E9" },
    { title: "报价数", value: stats.quotes, icon: <FileDoneOutlined />, color: "#7C3AED" },
    { title: "成交数", value: stats.deals, icon: <TrophyOutlined />, color: "#10B981" },
  ];

  return (
    <div>
      <Row gutter={16}>
        {cards.map((c) => (
          <Col span={6} key={c.title}>
            <Card>
              <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
                <div style={{
                  width: 44, height: 44, borderRadius: 12, color: "#fff", fontSize: 20,
                  display: "flex", alignItems: "center", justifyContent: "center", background: c.color,
                }}>{c.icon}</div>
                <Statistic title={c.title} value={c.value} />
              </div>
            </Card>
          </Col>
        ))}
      </Row>

      <Row gutter={16} style={{ marginTop: 16 }}>
        <Col span={14}>
          <Card title="转化漏斗" style={{ height: "100%" }}>
            {funnel.map((f, i) => (
              <div key={f.stage} style={{ marginBottom: 18 }}>
                <div style={{ display: "flex", justifyContent: "space-between", fontSize: 13, marginBottom: 6 }}>
                  <span>{f.stage} <Tag color="blue">{f.count}</Tag></span>
                  <span style={{ color: "#94A3B8" }}>转化率 {(f.rate * 100).toFixed(0)}%</span>
                </div>
                <Progress percent={Math.max(1, f.rate * 100)} showInfo={false} strokeColor="#4F46E5" />
              </div>
            ))}
          </Card>
        </Col>
        <Col span={10}>
          <Card title="异常预警" style={{ height: "100%" }}>
            {alerts.length === 0 ? (
              <div style={{ color: "#94A3B8", textAlign: "center", padding: 32 }}>暂无预警</div>
            ) : (
              <List
                dataSource={alerts}
                renderItem={(a) => (
                  <List.Item>
                    <div>
                      <Tag color={a.level === "warning" ? "orange" : "blue"}>{a.level === "warning" ? "警告" : "提示"}</Tag>
                      <b>{a.title}</b>
                      <div style={{ fontSize: 12, color: "#94A3B8", marginTop: 4 }}>{a.detail}</div>
                    </div>
                  </List.Item>
                )}
              />
            )}
          </Card>
        </Col>
      </Row>
    </div>
  );
}
