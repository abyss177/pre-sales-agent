import { useEffect, useState } from "react";
import { Outlet, useLocation, useNavigate } from "react-router-dom";
import { Layout as AntLayout, Menu, Dropdown, Avatar, Badge } from "antd";
import {
  DashboardOutlined, MessageOutlined, DatabaseOutlined, MoneyCollectOutlined,
  SafetyOutlined, UserOutlined, LogoutOutlined, BellOutlined,
} from "@ant-design/icons";
import { authApi, dashboardApi, TOKEN_KEY } from "../api";
import type { Role, UserInfo } from "../types";

const { Sider, Header, Content } = AntLayout;

// 角色 → 可见菜单（与后端 require_roles 保持一致）
const MENU_BY_ROLE: Record<Role, string[]> = {
  admin: ["dashboard", "conversations", "knowledge", "pricing", "compliance", "users"],
  ops: ["dashboard", "conversations", "knowledge", "pricing"],
  manager: ["dashboard", "conversations", "knowledge", "pricing"],
  sales: ["dashboard", "conversations"],
  qa: ["dashboard", "compliance"],
};

const MENU_ITEMS: { key: string; label: string; icon: React.ReactNode; group: string }[] = [
  { key: "dashboard", label: "数据看板", icon: <DashboardOutlined />, group: "数据" },
  { key: "conversations", label: "对话管理", icon: <MessageOutlined />, group: "运营" },
  { key: "knowledge", label: "知识库", icon: <DatabaseOutlined />, group: "运营" },
  { key: "pricing", label: "报价管理", icon: <MoneyCollectOutlined />, group: "运营" },
  { key: "compliance", label: "质检管理", icon: <SafetyOutlined />, group: "运营" },
  { key: "users", label: "用户管理", icon: <UserOutlined />, group: "管理" },
];

export default function Layout() {
  const navigate = useNavigate();
  const location = useLocation();
  const [user, setUser] = useState<UserInfo | null>(null);
  const [alerts, setAlerts] = useState<Array<{ level: string; title: string; detail: string }>>([]);

  useEffect(() => {
    authApi.me().then(setUser).catch(() => {});
  }, []);

  // 预警：进页面拉一次，之后每 30s 刷新
  useEffect(() => {
    let alive = true;
    const load = () =>
      dashboardApi
        .alerts()
        .then((d: unknown) => {
          if (alive) setAlerts((d as { alerts: typeof alerts }).alerts ?? []);
        })
        .catch(() => {});
    load();
    const t = setInterval(load, 30000);
    return () => {
      alive = false;
      clearInterval(t);
    };
  }, []);

  const role = user?.role ?? "admin";
  const visible = MENU_BY_ROLE[role] ?? [];
  const selected = location.pathname.split("/")[1] || "dashboard";

  const logout = () => {
    localStorage.removeItem(TOKEN_KEY);
    navigate("/login");
  };

  // 分组渲染菜单
  const groups = ["数据", "运营", "管理"];
  const menuItems = groups.flatMap((g) => {
    const items = MENU_ITEMS.filter((m) => m.group === g && visible.includes(m.key)).map((m) => ({
      key: m.key,
      icon: m.icon,
      label: m.label,
    }));
    return items.length ? [{ type: "group" as const, label: g, children: items }] : [];
  });

  return (
    <AntLayout style={{ minHeight: "100vh" }}>
      <Sider width={220} style={{ background: "#0F172A" }} theme="dark">
        <div
          style={{
            height: 60, display: "flex", alignItems: "center", justifyContent: "center",
            color: "#fff", fontWeight: 700, fontSize: 17, gap: 8,
          }}
        >
          <span style={{
            width: 30, height: 30, borderRadius: 8, background: "linear-gradient(135deg,#4F46E5,#7C3AED)",
            display: "inline-flex", alignItems: "center", justifyContent: "center",
          }}>✨</span>
          云销 CRM 后台
        </div>
        <Menu
          theme="dark"
          mode="inline"
          selectedKeys={[selected]}
          items={menuItems}
          style={{ background: "transparent" }}
          onClick={({ key }) => navigate(`/${key}`)}
        />
      </Sider>
      <AntLayout>
        <Header
          style={{
            background: "#fff", padding: "0 24px", display: "flex", alignItems: "center",
            justifyContent: "space-between", borderBottom: "1px solid #E2E8F0",
          }}
        >
          <div style={{ fontWeight: 600, fontSize: 16 }}>
            {MENU_ITEMS.find((m) => m.key === selected)?.label ?? "数据看板"}
          </div>
          <div style={{ display: "flex", alignItems: "center", gap: 16 }}>
            <Dropdown
              trigger={["click"]}
              menu={{
                items: alerts.length
                  ? alerts.slice(0, 10).map((a, i) => ({
                      key: `alert-${i}`,
                      label: (
                        <div style={{ maxWidth: 260 }}>
                          <div style={{ color: a.level === "warning" ? "#D97706" : "#2563EB" }}>{a.title}</div>
                          <div style={{ fontSize: 12, color: "#94A3B8" }}>{a.detail}</div>
                        </div>
                      ),
                    }))
                  : [{ key: "empty", label: "暂无预警" }],
              }}
            >
              <Badge count={alerts.length} size="small" offset={[-4, 4]}>
                <BellOutlined style={{ fontSize: 16, color: "#64748B", cursor: "pointer" }} />
              </Badge>
            </Dropdown>
            <Dropdown
              menu={{ items: [{ key: "logout", icon: <LogoutOutlined />, label: "退出登录", onClick: logout }] }}
            >
              <div style={{ display: "flex", alignItems: "center", gap: 8, cursor: "pointer" }}>
                <Avatar size={30} style={{ background: "linear-gradient(135deg,#4F46E5,#7C3AED)" }}>
                  {user?.name?.[0] ?? "管"}
                </Avatar>
                <div style={{ lineHeight: 1.2 }}>
                  <div style={{ fontSize: 13, fontWeight: 500 }}>{user?.name ?? "…"}</div>
                  <div style={{ fontSize: 11, color: "#94A3B8" }}>{role}</div>
                </div>
              </div>
            </Dropdown>
          </div>
        </Header>
        <Content style={{ padding: 24, background: "#F8FAFC" }}>
          <Outlet />
        </Content>
      </AntLayout>
    </AntLayout>
  );
}
