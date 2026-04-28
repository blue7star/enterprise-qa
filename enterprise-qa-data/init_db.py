#!/usr/bin/env python3
# 企业智能问答助手 - 数据库初始化脚本（Python版）
import sqlite3
import os

# 获取脚本所在目录
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
os.chdir(SCRIPT_DIR)

print("==========================================")
print("  企业智能问答助手 - 数据库初始化")
print("==========================================")

# 删除旧数据库
if os.path.exists('enterprise.db'):
    os.remove('enterprise.db')
    print("✓ 清理旧数据库...")

# 连接数据库
conn = sqlite3.connect('enterprise.db')
cursor = conn.cursor()

# 执行schema.sql
print("✓ 创建表结构...")
with open('schema.sql', 'r', encoding='utf-8') as f:
    schema_sql = f.read()
cursor.executescript(schema_sql)

# 执行seed_data.sql
print("✓ 导入种子数据...")
with open('seed_data.sql', 'r', encoding='utf-8') as f:
    seed_sql = f.read()
cursor.executescript(seed_sql)

# 提交事务
conn.commit()

# 验证数据
print("")
print("==========================================")
print("  数据验证")
print("==========================================")

# 员工数
cursor.execute('SELECT COUNT(*) FROM employees;')
print(f"  员工数：{cursor.fetchone()[0]}")

# 项目数
cursor.execute('SELECT COUNT(*) FROM projects;')
print(f"  项目数：{cursor.fetchone()[0]}")

# 项目成员数
cursor.execute('SELECT COUNT(*) FROM project_members;')
print(f"  项目成员数：{cursor.fetchone()[0]}")

# 考勤记录
cursor.execute('SELECT COUNT(*) FROM attendance;')
print(f"  考勤记录：{cursor.fetchone()[0]}")

# 绩效记录
cursor.execute('SELECT COUNT(*) FROM performance_reviews;')
print(f"  绩效记录：{cursor.fetchone()[0]}")

print("")
print("==========================================")
print("  快速测试")
print("==========================================")

# 张三的部门
cursor.execute("SELECT department FROM employees WHERE employee_id='EMP-001';")
print(f"  张三的部门：{cursor.fetchone()[0]}")

# 研发部人数
cursor.execute("SELECT COUNT(*) FROM employees WHERE department='研发部' AND status='active';")
print(f"  研发部人数：{cursor.fetchone()[0]}")

# 张三 2 月迟到
cursor.execute("SELECT COUNT(*) FROM attendance WHERE employee_id='EMP-001' AND status='late' AND date LIKE '2026-02-%';")
print(f"  张三 2 月迟到：{cursor.fetchone()[0]}")

print("")
print("✓ 数据库初始化完成：enterprise.db")
print("==========================================")

# 关闭连接
cursor.close()
conn.close()