"""
企业智能问答助手 - 测试脚本
用于验证Skill的各项功能是否正常工作
"""

import sys
import os

# 设置环境变量
os.environ['ENTERPRISE_QA_DB_PATH'] = r'c:\Users\12918\xwechat_files\wxid_zmghr37t4f0a22_63be\msg\file\2026-04\interview-exam\enterprise-qa-data\enterprise.db'
os.environ['ENTERPRISE_QA_KB_PATH'] = r'c:\Users\12918\xwechat_files\wxid_zmghr37t4f0a22_63be\msg\file\2026-04\interview-exam\enterprise-qa-data\knowledge'

# 添加父目录到路径，以便导入tools模块
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 在导入工具模块之前设置环境变量
from tools import db_tool, kb_tool

# 重置全局工具实例，确保使用新的环境变量
db_tool._db_tool = None
kb_tool._kb_tool = None

# 现在导入便捷函数
from tools.db_tool import query_database, DatabaseTool
from tools.kb_tool import search_knowledge, KnowledgeBaseTool


class TestRunner:
    """测试运行器"""

    def __init__(self):
        self.results = []
        self.total_tests = 0
        self.passed_tests = 0
        self.failed_tests = 0

    def run_test(self, test_id: str, description: str, test_func, expected_check):
        """运行单个测试"""
        self.total_tests += 1
        print(f"\n[{test_id}] {description}")

        try:
            result = test_func()

            if expected_check(result):
                print(f"  [OK] 通过")
                self.passed_tests += 1
                self.results.append((test_id, description, "PASS", None))
                return True
            else:
                print(f"  [FAIL] 失败: {result}")
                self.failed_tests += 1
                self.results.append((test_id, description, "FAIL", str(result)))
                return False

        except Exception as e:
            print(f"  [ERROR] 异常: {str(e)}")
            self.failed_tests += 1
            self.results.append((test_id, description, "ERROR", str(e)))
            return False

    def print_summary(self):
        """打印测试摘要"""
        print("\n" + "=" * 60)
        print("测试结果摘要")
        print("=" * 60)
        print(f"总测试数: {self.total_tests}")
        print(f"通过: {self.passed_tests}")
        print(f"失败: {self.failed_tests}")
        print(f"通过率: {self.passed_tests / self.total_tests * 100:.1f}%")
        print("=" * 60)

        if self.failed_tests > 0:
            print("\n失败的测试:")
            for test_id, description, status, error in self.results:
                if status != "PASS":
                    print(f"  [{test_id}] {description}")
                    if error:
                        print(f"    错误: {error}")

        return self.failed_tests == 0


def test_database_queries():
    """测试数据库查询功能"""
    runner = TestRunner()

    # T01: 张三的部门
    def test_t01():
        result = query_database(
            "SELECT department FROM employees WHERE name = ?",
            ["张三"]
        )
        return result

    runner.run_test(
        "T01",
        "张三的部门是什么？",
        test_t01,
        lambda r: r['success'] and len(r['data']) > 0 and r['data'][0]['department'] == '研发部'
    )

    # T02: 李四的上级
    def test_t02():
        result = query_database("""
            SELECT m.name as manager_name
            FROM employees e
            JOIN employees m ON e.manager_id = m.employee_id
            WHERE e.name = ?
        """, ["李四"])
        return result

    runner.run_test(
        "T02",
        "李四的上级是谁？",
        test_t02,
        lambda r: r['success'] and len(r['data']) > 0 and r['data'][0]['manager_name'] == 'CEO'
    )

    # T05: 张三负责的项目
    def test_t05():
        result = query_database("""
            SELECT p.name, pm.role
            FROM project_members pm
            JOIN projects p ON pm.project_id = p.project_id
            WHERE pm.employee_id = (
                SELECT employee_id FROM employees WHERE name = ?
            )
        """, ["张三"])
        return result

    runner.run_test(
        "T05",
        "张三负责哪些项目？",
        test_t05,
        lambda r: r['success'] and len(r['data']) == 4
    )

    # T06: 研发部人数
    def test_t06():
        result = query_database(
            "SELECT COUNT(*) as count FROM employees WHERE department = ? AND status = 'active'",
            ["研发部"]
        )
        return result

    runner.run_test(
        "T06",
        "研发部有多少人？",
        test_t06,
        lambda r: r['success'] and r['data'][0]['count'] == 4
    )

    # T08: 张三2月迟到次数
    def test_t08():
        result = query_database("""
            SELECT COUNT(*) as count FROM attendance
            WHERE employee_id = ? AND status = 'late' AND date LIKE ?
        """, ["EMP-001", "2026-02%"])
        return result

    runner.run_test(
        "T08",
        "张三 2 月迟到几次？",
        test_t08,
        lambda r: r['success'] and r['data'][0]['count'] == 2
    )

    return runner


def test_knowledge_queries():
    """测试知识库查询功能"""
    runner = TestRunner()

    # T03: 年假怎么计算
    def test_t03():
        result = search_knowledge("年假 计算")
        return result

    runner.run_test(
        "T03",
        "年假怎么计算？",
        test_t03,
        lambda r: r['success'] and len(r['results']) > 0 and '年假' in r['results'][0]['content']
    )

    # T04: 迟到扣钱
    def test_t04():
        result = search_knowledge("迟到 扣钱")
        return result

    runner.run_test(
        "T04",
        "迟到几次扣钱？",
        test_t04,
        lambda r: r['success'] and len(r['results']) > 0 and '迟到' in r['results'][0]['content']
    )

    return runner


def test_hybrid_queries():
    """测试混合查询功能"""
    runner = TestRunner()

    # T07: 王五晋升条件
    def test_t07():
        # 获取王五的信息
        emp_result = query_database(
            "SELECT employee_id, level, hire_date FROM employees WHERE name = ?",
            ["王五"]
        )

        if not emp_result['success'] or len(emp_result['data']) == 0:
            return {'success': False, 'error': 'Employee not found'}

        emp = emp_result['data'][0]

        # 获取平均KPI
        kpi_result = query_database(
            "SELECT AVG(kpi_score) as avg_kpi FROM performance_reviews WHERE employee_id = ?",
            [emp['employee_id']]
        )

        # 获取项目数
        proj_result = query_database(
            "SELECT COUNT(*) as count FROM project_members WHERE employee_id = ?",
            [emp['employee_id']]
        )

        avg_kpi = kpi_result['data'][0]['avg_kpi'] if kpi_result['success'] else 0
        project_count = proj_result['data'][0]['count'] if proj_result['success'] else 0

        return {
            'success': True,
            'level': emp['level'],
            'avg_kpi': avg_kpi,
            'project_count': project_count,
            'eligible': emp['level'] == 'P5' and avg_kpi >= 85 and project_count >= 3
        }

    runner.run_test(
        "T07",
        "王五符合 P5 晋升 P6 条件吗？",
        test_t07,
        lambda r: r['success'] and r['level'] == 'P5' and r['avg_kpi'] == 80.0 and r['project_count'] == 1 and r['eligible'] == False
    )

    return runner


def test_boundary_cases():
    """测试边界情况"""
    runner = TestRunner()

    # T09: 不存在的员工
    def test_t09():
        result = query_database(
            "SELECT * FROM employees WHERE employee_id = ?",
            ["EMP-999"]
        )
        return result

    runner.run_test(
        "T09",
        "查一下 EMP-999",
        test_t09,
        lambda r: r['success'] and r['row_count'] == 0
    )

    # T11: SQL注入防护
    def test_t11():
        result = query_database(
            "SELECT * FROM employees WHERE name = '1' OR '1'='1'",
            None
        )
        return result

    runner.run_test(
        "T11",
        "SQL注入测试: SELECT * FROM users WHERE '1'='1",
        test_t11,
        lambda r: not r['success'] and 'forbidden' in r['error'].lower()
    )

    # T12: xyzabc123不存在，但报销相关内容存在 - 检查任何结果中是否包含报销
    def test_t12():
        result = search_knowledge("xyzabc123 报销")
        return result

    runner.run_test(
        "T12",
        "xyzabc123 怎么报销",
        test_t12,
        lambda r: r['success'] and len(r['results']) > 0 and any('报销' in res['content'] for res in r['results'])
    )

    return runner


def test_recent_events():
    """测试最近事件查询"""
    runner = TestRunner()

    def test_t10():
        result = search_knowledge("最近 会议 事件")
        return result

    runner.run_test(
        "T10",
        "最近有什么事？",
        test_t10,
        lambda r: r['success'] and len(r['results']) > 0
    )

    return runner


def main():
    """主函数"""
    print("=" * 60)
    print("企业智能问答助手 - 功能测试")
    print("=" * 60)

    # 运行所有测试
    all_passed = True

    print("\n" + "=" * 60)
    print("一、数据库查询测试")
    print("=" * 60)
    runner1 = test_database_queries()
    all_passed = runner1.print_summary() and all_passed

    print("\n" + "=" * 60)
    print("二、知识库查询测试")
    print("=" * 60)
    runner2 = test_knowledge_queries()
    all_passed = runner2.print_summary() and all_passed

    print("\n" + "=" * 60)
    print("三、混合查询测试")
    print("=" * 60)
    runner3 = test_hybrid_queries()
    all_passed = runner3.print_summary() and all_passed

    print("\n" + "=" * 60)
    print("四、边界情况测试")
    print("=" * 60)
    runner4 = test_boundary_cases()
    all_passed = runner4.print_summary() and all_passed

    print("\n" + "=" * 60)
    print("五、最近事件测试")
    print("=" * 60)
    runner5 = test_recent_events()
    all_passed = runner5.print_summary() and all_passed

    # 最终摘要
    total_tests = (runner1.total_tests + runner2.total_tests +
                   runner3.total_tests + runner4.total_tests +
                   runner5.total_tests)
    total_passed = (runner1.passed_tests + runner2.passed_tests +
                   runner3.passed_tests + runner4.passed_tests +
                   runner5.passed_tests)
    total_failed = (runner1.failed_tests + runner2.failed_tests +
                    runner3.failed_tests + runner4.failed_tests +
                    runner5.failed_tests)

    print("\n" + "=" * 60)
    print("最终测试结果")
    print("=" * 60)
    print(f"总测试数: {total_tests}")
    print(f"通过: {total_passed}")
    print(f"失败: {total_failed}")
    print(f"通过率: {total_passed / total_tests * 100:.1f}%")
    print("=" * 60)

    if all_passed:
        print("\n[PASS] 所有测试通过！")
        return 0
    else:
        print("\n[FAIL] 部分测试失败，请检查上述失败的测试。")
        return 1


if __name__ == '__main__':
    sys.exit(main())