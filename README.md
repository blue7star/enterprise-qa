# 企业智能问答助手 Skill

一个基于 Claude Code 的企业智能问答助手 Skill，支持查询员工信息、项目记录、考勤数据、公司制度等。

## 功能特性

- **数据库查询**: 查询员工信息、项目、考勤、绩效等结构化数据
- **知识库检索**: 搜索公司制度、技术文档、会议纪要等非结构化知识
- **混合查询**: 综合数据库和知识库回答复杂问题
- **来源标注**: 所有答案均标注来源，确保可追溯

## 快速开始

### 1. 安装 Skill 到 Claude Code

#### 方式一：安装脚本（推荐）

```bash
# 克隆仓库
git clone https://github.com/your-username/enterprise-qa.git
cd enterprise-qa

# 运行安装脚本
python install.py
```

安装脚本会自动完成：
- ✅ Python 版本检查（需 3.10+）
- ✅ 依赖验证
- ✅ 数据库初始化（从 schema.sql 和 seed_data.sql）
- ✅ 数据完整性验证
- ✅ 自动将 Skill 安装到 Claude Code
- ✅ 工具功能测试

#### 方式二：手动安装

```bash
# 1. 将 SKILL.md 复制到 Claude Code skills 目录
# Windows:
copy SKILL.md %USERPROFILE%\.claude\skills\enterprise-qa.md

# Mac/Linux:
cp SKILL.md ~/.claude/skills/enterprise-qa.md

# 2. 安装依赖
pip install -r requirements.txt

# 3. 初始化数据库
cd enterprise-qa-data
python init_db.py
```

### 2. 在 Claude Code 中使用

安装成功后，在 Claude Code 中直接提问：

```
张三的部门是什么？
年假怎么计算？
王五符合晋升条件吗？
```

### 3. 运行测试

#### 工具测试（验证数据库和知识库工具）

```bash
python tests/test_tools.py
```

#### 端到端测试（验证 Claude Code + Skill 整体效果）

在 Claude Code 中输入：

```
跑一下测试脚本
```

或直接运行脚本（从项目根目录）：

```bash
python tests/test_skill.py
```

> 注意：如果不在项目根目录，需指定技能路径：
> ```bash
> python tests/test_skill.py "C:\path\to\enterprise-qa" 120
> ```

参数说明：
- 第1个参数：技能目录路径（默认自动检测）
- 第2个参数：每题超时秒数（默认120秒）
- 第3个参数：并发执行数量（默认4）

## 项目结构

```
enterprise-qa/
├── README.md                          # 使用说明
├── SKILL.md                           # Skill定义文件（Claude Code核心指令）
├── install.py                         # 安装脚本（自动初始化+验证）
├── requirements.txt                   # 依赖清单
├── config.yaml.example                # 配置示例
├── enterprise-qa-exam.md              # 考核要求
├── tools/
│   ├── __init__.py
│   ├── db_tool.py                     # 数据库查询工具
│   └── kb_tool.py                     # 知识库检索工具
├── tests/
│   ├── test_skill.py                  # Claude code端到端测试（12个用例）
│   ├── test_tools.py                  # 工具单元测试
└── enterprise-qa-data/
    ├── enterprise.db                  # SQLite数据库
    ├── init_db.py / init_db.sh        # 初始化脚本
    ├── schema.sql                     # 数据库schema
    ├── seed_data.sql                  # 种子数据
    └── knowledge/                     # 知识库文档
        ├── hr_policies.md
        ├── promotion_rules.md
        ├── tech_docs.md
        ├── finance_rules.md
        ├── faq.md
        └── meeting_notes/
```

## 使用示例

### 数据库查询

```
用户: 张三的部门是什么？
Claude: 张三的部门是研发部。
> 来源：employees 表 (department)
```

### 知识库查询

```
用户: 年假怎么计算？
Claude: 根据公司规定，年假计算方式如下：
- 入职满1年不满10年：5天/年
- 入职满10年不满20年：10天/年
- 入职满20年：15天/年
> 来源：hr_policies.md §年假制度
```

### 混合查询

```
用户: 王五符合 P5 晋升 P6 条件吗？
Claude: 王五目前不符合 P5→P6 晋升条件。

分析如下：
| 条件 | P6 要求 | 王五情况 | 结果 |
|------|---------|---------|------|
| 职级 | 需达 P5 | 已是 P5 | ✓ |
| 平均 KPI | ≥85 分 | 低于要求 | ✗ |
| 项目数 | ≥3 个 | 少于要求 | ✗ |

建议：提升绩效表现，争取参与更多项目。
> 来源：employees 表 (level), performance_reviews 表 (kpi_score), promotion_rules.md §P5→P6
```

## API 接口

### query_database(sql, params)

执行参数化SQL查询

| 参数 | 类型 | 说明 |
|------|------|------|
| sql | str | SQL查询语句，使用?占位符 |
| params | list | 参数列表 |

**返回格式：**
```python
{
    'success': True,
    'data': [{'column1': value, ...}],
    'row_count': 1,
    'error': None
}
```

### search_knowledge(query, top_k=3)

搜索知识库

| 参数 | 类型 | 说明 |
|------|------|------|
| query | str | 搜索关键词 |
| top_k | int | 返回结果数（默认3） |

**返回格式：**
```python
{
    'success': True,
    'results': [
        {
            'title': '文档标题',
            'content': '内容摘要...',
            'source': 'filename.md §章节',
            'score': 1.0
        }
    ],
    'error': None
}
```

## 测试

运行测试用例：

```bash
python tests/test_skill.py "d:\ai工具\.claude\skills\enterprise-qa" 60
第一个参数为技能目录 第二个为参数为超时时间s
```

测试覆盖：
- T01-T02: 纯DB查询（员工信息、部门统计）
- T03-T04: 纯KB查询（年假计算、迟到扣款）
- T05-T08: 混合查询（晋升条件、项目参与）
- T09-T12: 边界处理（空结果、SQL注入、敏感词）

## 安全特性

- ✅ 参数化查询防止SQL注入
- ✅ 危险关键词拦截（DROP, DELETE等）
- ✅ SQL注入模式检测
- ✅ 数据源路径可配置

## 故障排除

### 安装失败

```bash
# 检查Python版本
python --version  # 需 3.10+


### 数据库连接失败

```bash
# 检查环境变量
echo $ENTERPRISE_QA_DB_PATH
echo $ENTERPRISE_QA_KB_PATH

# 重新初始化数据库
python .trae/skills/enterprise-qa/install.py
```

## 许可证

MIT License
