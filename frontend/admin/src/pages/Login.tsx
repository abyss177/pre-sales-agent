import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Button, Card, Form, Input, message } from "antd";
import { UserOutlined, LockOutlined } from "@ant-design/icons";
import { authApi, TOKEN_KEY } from "../api";

export default function Login() {
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  const onFinish = async (values: { username: string; password: string }) => {
    setLoading(true);
    try {
      const data = await authApi.login(values.username, values.password);
      localStorage.setItem(TOKEN_KEY, data.token);
      message.success(`欢迎，${data.user.name}`);
      navigate("/dashboard");
    } catch (e) {
      message.error(e instanceof Error ? e.message : "登录失败");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div
      style={{
        minHeight: "100vh", display: "flex", alignItems: "center", justifyContent: "center",
        background: "linear-gradient(135deg,#EEF2FF,#E0E2FE)",
      }}
    >
      <Card style={{ width: 380, borderRadius: 16, boxShadow: "0 12px 40px rgba(15,23,42,.12)" }}>
        <div style={{ textAlign: "center", marginBottom: 28 }}>
          <div style={{
            width: 48, height: 48, borderRadius: 12, margin: "0 auto 12px",
            background: "linear-gradient(135deg,#4F46E5,#7C3AED)", color: "#fff",
            display: "flex", alignItems: "center", justifyContent: "center", fontSize: 24,
          }}>✨</div>
          <h2 style={{ margin: 0, fontWeight: 700 }}>云销 CRM · 管理后台</h2>
          <p style={{ color: "#94A3B8", marginTop: 4 }}>多 Agent 售前转化系统</p>
        </div>
        <Form onFinish={onFinish} size="large">
          <Form.Item name="username" rules={[{ required: true, message: "请输入用户名" }]}>
            <Input prefix={<UserOutlined />} placeholder="用户名" />
          </Form.Item>
          <Form.Item name="password" rules={[{ required: true, message: "请输入密码" }]}>
            <Input.Password prefix={<LockOutlined />} placeholder="密码" />
          </Form.Item>
          <Button type="primary" htmlType="submit" block loading={loading} style={{ height: 44 }}>
            登录
          </Button>
          <div style={{ textAlign: "left", color: "#94A3B8", marginTop: 16, fontSize: 12, lineHeight: 1.8 }}>
            测试账号：
            <div>· admin / admin123（管理员）</div>
            <div>· manager / manager123（销售主管）</div>
            <div>· sales1 / sales123（销售小李）</div>
            <div>· qa1 / qa123（质检专员）</div>
          </div>
        </Form>
      </Card>
    </div>
  );
}
