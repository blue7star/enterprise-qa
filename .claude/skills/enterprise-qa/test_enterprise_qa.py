# 单元测试文件
# .claude/skills/enterprise-qa/test_enterprise_qa.py

import unittest
from __init__ import EnterpriseQASkill

class TestEnterpriseQASkill(unittest.TestCase):
    """测试企业智能问答助手 Skill"""
    
    def setUp(self):
        """设置测试环境"""
        self.skill = EnterpriseQASkill()
    
    def test_recognize_intent(self):
        """测试意图识别"""
        # 测试数据库查询意图
        self.assertEqual(self.skill.recognize_intent("张三的部门是什么？"), "database")
        self.assertEqual(self.skill.recognize_intent("李四的上级是谁？"), "database")
        self.assertEqual(self.skill.recognize_intent("研发部有多少人？"), "database")
        self.assertEqual(self.skill.recognize_intent("张三 2 月迟到几次？"), "database")
        
        # 测试知识库查询意图
        self.assertEqual(self.skill.recognize_intent("年假怎么计算？"), "knowledge_base")
        self.assertEqual(self.skill.recognize_intent("迟到几次扣钱？"), "knowledge_base")
        
        # 测试混合查询意图
        self.assertEqual(self.skill.recognize_intent("王五符合 P5 晋升 P6 条件吗？"), "hybrid")
        
        # 测试未知意图
        self.assertEqual(self.skill.recognize_intent("你好"), "unknown")
    
    def test_handle_database_query(self):
        """测试数据库查询处理"""
        # 测试部门查询
        result = self.skill.handle_database_query("张三的部门是什么？")
        self.assertIn("研发部", result)
        self.assertIn("employees 表", result)
        
        # 测试上级查询
        result = self.skill.handle_database_query("李四的上级是谁？")
        self.assertIn("CEO", result)
        self.assertIn("employees 表", result)
        
        # 测试项目查询
        result = self.skill.handle_database_query("张三负责哪些项目？")
        self.assertIn("ReMe 记忆框架", result)
        self.assertIn("智能问答系统", result)
        self.assertIn("projects 表 + project_members 表", result)
        
        # 测试部门人数查询
        result = self.skill.handle_database_query("研发部有多少人？")
        self.assertIn("4 人", result)
        self.assertIn("employees 表", result)
        
        # 测试迟到查询
        result = self.skill.handle_database_query("张三 2 月迟到几次？")
        self.assertIn("2 次", result)
        self.assertIn("attendance 表", result)
    
    def test_handle_knowledge_query(self):
        """测试知识库查询处理"""
        # 测试年假计算
        result = self.skill.handle_knowledge_query("年假怎么计算？")
        self.assertIn("入职满 1 年享 5 天", result)
        self.assertIn("hr_policies.md §请假类型", result)
        
        # 测试迟到扣款
        result = self.skill.handle_knowledge_query("迟到几次扣钱？")
        self.assertIn("月累计迟到 4-6 次：每次扣款 50 元", result)
        self.assertIn("hr_policies.md §迟到规则", result)
    
    def test_handle_hybrid_query(self):
        """测试混合查询处理"""
        # 测试晋升条件
        result = self.skill.handle_hybrid_query("王五符合 P5 晋升 P6 条件吗？")
        self.assertIn("不符合", result)
        self.assertIn("promotion_rules.md §P5→P6", result)
        self.assertIn("performance_reviews 表", result)
        self.assertIn("project_members 表", result)
    
    def test_boundary_cases(self):
        """测试边界情况"""
        # 测试SQL注入防护
        result = self.skill.process_query("SELECT * FROM users WHERE '1'='1")
        self.assertIn("不安全的内容", result)
        
        # 测试不存在的员工
        result = self.skill.process_query("查一下 EMP-999")
        self.assertIn("未找到员工", result)
        
        # 测试模糊问题
        result = self.skill.process_query("最近有什么事？")
        self.assertIn("最近的公司事件", result)
        
        # 测试无匹配内容
        result = self.skill.process_query("xyzabc123 怎么报销")
        self.assertIn("未找到与您的报销问题相关的信息", result)
    
    def test_process_query(self):
        """测试完整查询处理"""
        # 测试数据库查询
        result = self.skill.process_query("张三的部门是什么？")
        self.assertIn("研发部", result)
        
        # 测试知识库查询
        result = self.skill.process_query("年假怎么计算？")
        self.assertIn("入职满 1 年享 5 天", result)
        
        # 测试混合查询
        result = self.skill.process_query("王五符合 P5 晋升 P6 条件吗？")
        self.assertIn("不符合", result)

if __name__ == '__main__':
    unittest.main()