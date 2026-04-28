"""
数据库查询工具
提供参数化的SQL查询接口，用于企业问答系统的数据库访问
"""

import sqlite3
import re
import os
from typing import List, Dict, Any, Optional, Tuple

# 危险SQL关键词列表
DANGEROUS_KEYWORDS = [
    'DROP', 'DELETE', 'INSERT', 'UPDATE', 'CREATE', 'ALTER',
    'TRUNCATE', 'EXEC', 'EXECUTE', 'GRANT', 'REVOKE'
]

# 允许的SQL关键词前缀
ALLOWED_PREFIXES = ['SELECT', 'WITH', 'PRAGMA']

# SQL注入模式
SQL_INJECTION_PATTERNS = [
    r"'1'\s*=\s*'1'",  # '1'='1'
    r"' OR '1'\s*=\s*'1'",  # ' OR '1'='1
    r"' OR 'a'='a",  # ' OR 'a'='a
    r"'\s+OR\s+'",  # ' OR '
    r"1\s*=\s*1",  # 1=1
    r"'\s*--",  # ' --
    r";\s*DROP\s+",  # ; DROP
    r";\s*DELETE\s+",  # ; DELETE
]


class DatabaseTool:
    """数据库查询工具类"""

    def __init__(self, db_path: Optional[str] = None):
        """
        初始化数据库工具

        Args:
            db_path: 数据库文件路径，如果为None则从环境变量或默认路径获取
        """
        if db_path is None:
            db_path = os.environ.get(
                'ENTERPRISE_QA_DB_PATH',
                './enterprise-qa-data/enterprise.db'
            )

        # 将相对路径转换为绝对路径
        if not os.path.isabs(db_path):
            skill_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            db_path = os.path.join(skill_dir, db_path)

        self.db_path = db_path
        self._conn: Optional[sqlite3.Connection] = None

    def _get_connection(self) -> sqlite3.Connection:
        """获取数据库连接"""
        if self._conn is None:
            self._conn = sqlite3.connect(self.db_path)
            self._conn.row_factory = sqlite3.Row
        return self._conn

    def close(self):
        """关闭数据库连接"""
        if self._conn:
            self._conn.close()
            self._conn = None

    def validate_query(self, sql: str) -> Tuple[bool, str]:
        """
        验证SQL查询是否安全

        Args:
            sql: SQL查询字符串

        Returns:
            (is_valid, error_message)
        """
        sql_upper = sql.upper().strip()

        # 检查是否以允许的前缀开头
        is_allowed = any(sql_upper.startswith(prefix) for prefix in ALLOWED_PREFIXES)
        if not is_allowed:
            return False, f"Only SELECT queries are allowed. Query must start with: {', '.join(ALLOWED_PREFIXES)}"

        # 检查是否包含危险关键词
        for keyword in DANGEROUS_KEYWORDS:
            if keyword in sql_upper:
                return False, f"Query contains forbidden keyword: {keyword}"

        # 检查SQL注入模式
        for pattern in SQL_INJECTION_PATTERNS:
            if re.search(pattern, sql, re.IGNORECASE):
                return False, f"Query contains forbidden SQL injection pattern"

        return True, ""

    def query(self, sql: str, params: Optional[List[Any]] = None) -> Dict[str, Any]:
        """
        执行参数化SQL查询

        Args:
            sql: SQL查询字符串，必须使用 ? 作为参数占位符
            params: 参数值列表

        Returns:
            包含 'success', 'data', 'error', 'row_count', 'source' 字段的字典
        """
        # 验证查询
        is_valid, error_msg = self.validate_query(sql)
        if not is_valid:
            return {
                'success': False,
                'error': error_msg,
                'data': [],
                'row_count': 0,
                'source': 'employees 表'
            }

        try:
            conn = self._get_connection()
            cursor = conn.cursor()

            if params:
                cursor.execute(sql, params)
            else:
                cursor.execute(sql)

            rows = cursor.fetchall()

            # 转换为字典列表
            data = []
            for row in rows:
                data.append(dict(row))

            return {
                'success': True,
                'data': data,
                'error': None,
                'row_count': len(data),
                'source': self._extract_table_name(sql)
            }

        except sqlite3.Error as e:
            return {
                'success': False,
                'error': f"数据库错误: {str(e)}",
                'data': [],
                'row_count': 0,
                'source': self._extract_table_name(sql)
            }
        finally:
            pass

    def _extract_table_name(self, sql: str) -> str:
        """从SQL中提取表名"""
        sql_upper = sql.upper()
        tables = ['employees', 'projects', 'project_members', 'attendance', 'performance_reviews']
        for table in tables:
            if table.upper() in sql_upper:
                return f"{table} 表"
        return "数据库"

    def format_results(self, results: Dict[str, Any]) -> str:
        """
        格式化查询结果为可读字符串

        Args:
            results: query() 返回的结果字典

        Returns:
            格式化的字符串
        """
        if not results['success']:
            return f"查询失败: {results['error']}"

        if results['row_count'] == 0:
            return "未找到匹配的数据。"

        data = results['data']

        # 如果只有一行一列，直接返回值
        if len(data) == 1 and len(data[0]) == 1:
            return str(list(data[0].values())[0])

        # 如果只有一行，返回键值对
        if len(data) == 1:
            return ", ".join([f"{k}: {v}" for k, v in data[0].items()])

        # 多行数据，返回表格形式
        headers = list(data[0].keys())
        rows = [[row.get(h, "") for h in headers] for row in data]

        # 构建表格字符串
        col_widths = [max(len(str(headers[i])), max(len(str(row[i])) for row in rows)) for i in range(len(headers))]

        header_line = " | ".join(str(h).ljust(col_widths[i]) for i, h in enumerate(headers))
        separator = "-+-".join("-" * w for w in col_widths)
        data_lines = []
        for row in rows:
            data_lines.append(" | ".join(str(row[i]).ljust(col_widths[i]) for i in range(len(row))))

        return "\n".join([header_line, separator] + data_lines)


# 全局工具实例
_db_tool: Optional[DatabaseTool] = None


def get_db_tool() -> DatabaseTool:
    """获取全局数据库工具实例"""
    global _db_tool
    if _db_tool is None:
        _db_tool = DatabaseTool()
    return _db_tool


def query_database(sql: str, params: Optional[List[Any]] = None) -> Dict[str, Any]:
    """
    查询数据库的便捷函数

    Args:
        sql: SQL查询字符串
        params: 参数列表

    Returns:
        查询结果字典
    """
    tool = get_db_tool()
    return tool.query(sql, params)


if __name__ == '__main__':
    # 测试代码
    tool = DatabaseTool()

    # 测试员工查询
    result = tool.query("SELECT name, department, level FROM employees WHERE name = ?", ["张三"])
    print("张三的信息:")
    print(tool.format_results(result))
    print()

    # 测试部门人数
    result = tool.query("SELECT COUNT(*) as count FROM employees WHERE department = ? AND status = 'active'", ["研发部"])
    print("研发部人数:")
    print(tool.format_results(result))
    print()

    # 测试项目查询
    result = tool.query("""
        SELECT p.name, pm.role
        FROM project_members pm
        JOIN projects p ON pm.project_id = p.project_id
        WHERE pm.employee_id = (
            SELECT employee_id FROM employees WHERE name = ?
        )
    """, ["张三"])
    print("张三负责的项目:")
    print(tool.format_results(result))
    print()

    # 测试迟到查询
    result = tool.query(
        "SELECT COUNT(*) as count FROM attendance WHERE employee_id = ? AND status = 'late' AND date LIKE ?",
        ["EMP-001", "2026-02%"]
    )
    print("张三2月迟到次数:")
    print(tool.format_results(result))

    # 测试SQL注入检测
    print()
    print("测试SQL注入检测:")
    result = tool.query("SELECT * FROM employees WHERE name = '1' OR '1'='1'", None)
    print(f"Success: {result['success']}, Error: {result.get('error', 'None')}")

    tool.close()