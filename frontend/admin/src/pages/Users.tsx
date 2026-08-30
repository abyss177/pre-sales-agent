import { useCallback, useEffect, useState } from "react";
import { Button, Card, Form, Input, Modal, Select, Switch, Table, Tag, message } from "antd";
import { userApi } from "../api";
import type { Role, UserRow } from "../types";

const roleTag: Record<Role, { color: string; text: string }> = {
  admin: { color: "volcano", text: "管理员" },
  ops: { color: "blue", text: "运营" },
  manager: { color: "purple", text: "销售主管" },
  sales: { color: "green", text: "销售" },
  qa: { color: "orange", text: "质检" },
};

export default function Users() {
  const [list, setList] = useState<UserRow[]>([]);
  const [open, setOpen] = useState(false);
  const [form] = Form.useForm();

  const load = useCallback(async () => {
    const d = (await userApi.list()) as { users: UserRow[] };
    setList(d.users);
  }, []);

  useEffect(() => { load(); }, [load]);

  const create = async (values: Record<string, unknown>) => {
    await userApi.create(values);
    message.success("用户已创建");
    setOpen(false);
    load();
  };

  const toggle = async (id: number, is_active: boolean) => {
    await userApi.update(id, { is_active });
    message.success(is_active ? "已启用" : "已停用");
    load();
  };

  const changeRole = async (id: number, role: Role) => {
    await userApi.update(id, { role });
    message.success("角色已更新");
    load();
  };

  return (
    <Card
      title="用户管理"
      extra={<Button type="primary" onClick={() => { form.resetFields(); setOpen(true); }}>新建用户</Button>}
    >
      <Table<UserRow>
        rowKey="id"
        dataSource={list}
        pagination={false}
        columns={[
          { title: "ID", dataIndex: "id", width: 60 },
          { title: "用户名", dataIndex: "username" },
          { title: "姓名", dataIndex: "name" },
          {
            title: "角色", dataIndex: "role", width: 130,
            render: (v, r) => (
              <Select
                value={v}
                size="small"
                style={{ width: 90 }}
                onChange={(nv) => changeRole(r.id, nv as Role)}
                options={(["admin", "ops", "manager", "sales", "qa"] as Role[]).map((role) => ({
                  value: role, label: roleTag[role].text,
                }))}
              />
            ),
          },
          {
            title: "状态", dataIndex: "is_active", width: 90,
            render: (v, r) => (
              <Switch size="small" checked={v} onChange={(nv) => toggle(r.id, nv)} />
            ),
          },
          {
            title: "角色标签", width: 100,
            render: (_, r) => <Tag color={roleTag[r.role]?.color}>{roleTag[r.role]?.text}</Tag>,
          },
        ]}
      />

      <Modal title="新建用户" open={open} onCancel={() => setOpen(false)} onOk={() => form.submit()}>
        <Form form={form} layout="vertical" onFinish={create}>
          <Form.Item name="username" label="用户名" rules={[{ required: true }]}>
            <Input />
          </Form.Item>
          <Form.Item name="password" label="密码" rules={[{ required: true }]}>
            <Input.Password />
          </Form.Item>
          <Form.Item name="name" label="姓名" rules={[{ required: true }]}>
            <Input />
          </Form.Item>
          <Form.Item name="role" label="角色" rules={[{ required: true }]}>
            <Select options={(["admin", "ops", "manager", "sales", "qa"] as Role[]).map((role) => ({
              value: role, label: roleTag[role].text,
            }))} />
          </Form.Item>
        </Form>
      </Modal>
    </Card>
  );
}
