#!/usr/bin/env python3
"""
企业智能问答助手 Skill 安装脚本
功能：
1. 验证环境依赖
2. 初始化数据库
3. 验证数据完整性
4. 配置环境变量
"""

import os
import sys
import sqlite3
import subprocess
from pathlib import Path
from typing import Tuple, List


class SkillInstaller:
    """Skill安装器"""
    
    def __init__(self):
        self.skill_dir = Path(__file__).parent.resolve()
        # 数据目录在Skill根目录的enterprise-qa-data下
        self.data_dir = self.skill_dir / "enterprise-qa-data"
        self.db_path = self.data_dir / "enterprise.db"
        self.kb_path = self.data_dir / "knowledge"
        
    def print_header(self, text: str):
        """打印标题"""
        print(f"\n{'='*60}")
        print(f"  {text}")
        print(f"{'='*60}")
        
    def print_success(self, text: str):
        """打印成功信息"""
        print(f"  ✓ {text}")
        
    def print_error(self, text: str):
        """打印错误信息"""
        print(f"  ✗ {text}")
        
    def print_info(self, text: str):
        """打印信息"""
        print(f"  ℹ {text}")
        
    def check_python_version(self) -> bool:
        """检查Python版本"""
        self.print_header("检查 Python 版本")
        version = sys.version_info
        if version.major >= 3 and version.minor >= 10:
            self.print_success(f"Python {version.major}.{version.minor}.{version.micro}")
            return True
        else:
            self.print_error(f"Python {version.major}.{version.minor} - 需要 3.10+")
            return False
            
    def check_dependencies(self) -> bool:
        """检查依赖"""
        self.print_header("检查依赖")
        try:
            import sqlite3
            self.print_success("sqlite3 (内置)")
            return True
        except ImportError as e:
            self.print_error(f"缺少依赖: {e}")
            return False
            
    def check_data_files(self) -> bool:
        """检查数据文件是否存在"""
        self.print_header("检查数据文件")
        
        required_files = [
            (self.data_dir / "schema.sql", "数据库Schema"),
            (self.data_dir / "seed_data.sql", "种子数据"),
            (self.kb_path / "hr_policies.md", "HR政策文档"),
            (self.kb_path / "promotion_rules.md", "晋升规则文档"),
        ]
        
        all_exist = True
        for file_path, desc in required_files:
            if file_path.exists():
                self.print_success(f"{desc}: {file_path.name}")
            else:
                self.print_error(f"{desc}: {file_path.name} 不存在")
                all_exist = False
                
        return all_exist
        
    def init_database(self) -> bool:
        """初始化数据库"""
        self.print_header("初始化数据库")
        
        try:
            # 如果数据库已存在，先备份
            if self.db_path.exists():
                import time
                timestamp = time.strftime("%Y%m%d_%H%M%S")
                backup_path = self.db_path.with_suffix(f'.db.{timestamp}.backup')
                self.print_info(f"备份现有数据库到: {backup_path}")
                os.rename(self.db_path, backup_path)
            
            # 创建新数据库
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 执行schema
            schema_file = self.data_dir / "schema.sql"
            with open(schema_file, 'r', encoding='utf-8') as f:
                schema_sql = f.read()
            cursor.executescript(schema_sql)
            self.print_success("创建表结构")
            
            # 执行种子数据
            seed_file = self.data_dir / "seed_data.sql"
            with open(seed_file, 'r', encoding='utf-8') as f:
                seed_sql = f.read()
            cursor.executescript(seed_sql)
            self.print_success("导入种子数据")
            
            conn.commit()
            conn.close()
            
            self.print_success(f"数据库初始化完成: {self.db_path}")
            return True
            
        except Exception as e:
            self.print_error(f"数据库初始化失败: {e}")
            return False
            
    def verify_database(self) -> bool:
        """验证数据库数据完整性"""
        self.print_header("验证数据库数据")
        
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 验证表存在
            tables = ['employees', 'projects', 'project_members', 'attendance', 'performance_reviews']
            for table in tables:
                cursor.execute(f"SELECT COUNT(*) FROM {table}")
                count = cursor.fetchone()[0]
                self.print_success(f"{table}: {count} 条记录")
                
            # 验证关键数据
            cursor.execute("SELECT COUNT(*) FROM employees WHERE status = 'active'")
            active_count = cursor.fetchone()[0]
            self.print_info(f"活跃员工: {active_count} 人")
            
            cursor.execute("SELECT COUNT(*) FROM projects WHERE status = '进行中'")
            active_projects = cursor.fetchone()[0]
            self.print_info(f"进行中项目: {active_projects} 个")
            
            conn.close()
            return True
            
        except Exception as e:
            self.print_error(f"数据库验证失败: {e}")
            return False
            
    def verify_knowledge_base(self) -> bool:
        """验证知识库"""
        self.print_header("验证知识库")
        
        try:
            kb_files = list(self.kb_path.glob("*.md"))
            meeting_files = list((self.kb_path / "meeting_notes").glob("*.md"))
            
            total_files = len(kb_files) + len(meeting_files)
            self.print_success(f"知识库文档: {total_files} 个")
            
            for f in kb_files:
                self.print_info(f"  - {f.name}")
                
            for f in meeting_files:
                self.print_info(f"  - meeting_notes/{f.name}")
                
            return True
            
        except Exception as e:
            self.print_error(f"知识库验证失败: {e}")
            return False
            
    def setup_environment(self) -> bool:
        """设置环境变量"""
        self.print_header("配置环境")
        
        # 设置环境变量
        os.environ['ENTERPRISE_QA_DB_PATH'] = str(self.db_path)
        os.environ['ENTERPRISE_QA_KB_PATH'] = str(self.kb_path)
        
        self.print_success(f"DB_PATH: {self.db_path}")
        self.print_success(f"KB_PATH: {self.kb_path}")
        
        # 创建配置文件
        config_content = f"""# 企业智能问答助手配置
database:
  path: "{self.db_path}"
  
knowledge_base:
  path: "{self.kb_path}"
"""
        
        config_path = self.skill_dir / "config.yaml"
        with open(config_path, 'w', encoding='utf-8') as f:
            f.write(config_content)
        self.print_success(f"创建配置文件: {config_path}")
        
        return True
        
    def run_tests(self) -> bool:
        """运行工具测试（不执行Skill端到端测试）"""
        self.print_header("运行工具测试")
        
        test_file = self.skill_dir / "tests" / "test_tools.py"
        if not test_file.exists():
            self.print_error(f"测试文件不存在: {test_file}")
            return False
            
        try:
            result = subprocess.run(
                [sys.executable, str(test_file)],
                cwd=str(self.skill_dir),
                capture_output=True,
                text=True,
                timeout=60
            )
            
            if result.returncode == 0:
                # 统计测试结果
                output = result.stdout
                if "全部通过" in output or "测试通过" in output:
                    self.print_success("所有工具测试通过")
                    self.print_info("Skill端到端测试请运行: python tests/test_skill.py")
                    return True
                else:
                    self.print_info(output[-500:] if len(output) > 500 else output)
                    return True
            else:
                self.print_error("工具测试失败")
                print(result.stdout)
                print(result.stderr)
                return False
                
        except Exception as e:
            self.print_error(f"运行测试失败: {e}")
            return False
            
    def install(self) -> bool:
        """执行完整安装"""
        self.print_header("企业智能问答助手 Skill 安装")
        self.print_info(f"Skill目录: {self.skill_dir}")
        self.print_info(f"数据目录: {self.data_dir}")
        
        steps = [
            ("Python版本检查", self.check_python_version),
            ("依赖检查", self.check_dependencies),
            ("数据文件检查", self.check_data_files),
            ("数据库初始化", self.init_database),
            ("数据库验证", self.verify_database),
            ("知识库验证", self.verify_knowledge_base),
            ("环境配置", self.setup_environment),
            ("功能测试", self.run_tests),
        ]
        
        all_passed = True
        for name, step_func in steps:
            try:
                if not step_func():
                    all_passed = False
                    self.print_error(f"{name} 失败")
                    break
            except Exception as e:
                all_passed = False
                self.print_error(f"{name} 异常: {e}")
                break
                
        self.print_header("安装结果")
        if all_passed:
            self.print_success("Skill 安装成功！")
            self.print_info("可以在 Claude Code 中使用此 Skill")
            self.print_info("示例: /enterprise-qa 张三的部门是什么？")
            return True
        else:
            self.print_error("Skill 安装失败，请检查上述错误")
            return False


def main():
    """主函数"""
    installer = SkillInstaller()
    success = installer.install()
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
