"""
知识库检索工具
提供基于关键词和语义的知识库搜索功能
"""

import os
import re
import math
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from pathlib import Path

# 知识库文档类型
DOCUMENT_TYPES = {
    'hr_policies.md': '人事制度',
    'promotion_rules.md': '晋升标准',
    'finance_rules.md': '财务制度',
    'tech_docs.md': '技术规范',
    'faq.md': '常见问题'
}


@dataclass
class Document:
    """文档类"""
    path: str
    title: str
    content: str
    sections: List[Dict[str, str]]
    doc_type: str


@dataclass
class SearchResult:
    """搜索结果类"""
    title: str
    content: str
    source: str
    score: float
    section: Optional[str] = None


class KnowledgeBaseTool:
    """知识库检索工具类"""

    def __init__(self, kb_path: Optional[str] = None):
        """
        初始化知识库工具

        Args:
            kb_path: 知识库根目录路径，如果为None则从环境变量或默认路径获取
        """
        if kb_path is None:
            kb_path = os.environ.get(
                'ENTERPRISE_QA_KB_PATH',
                './enterprise-qa-data/knowledge'
            )

        # 将相对路径转换为绝对路径
        if not os.path.isabs(kb_path):
            skill_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            kb_path = os.path.join(skill_dir, kb_path)

        self.kb_path = kb_path
        self._documents: List[Document] = []
        self._index_built = False
        self._df: Dict[str, int] = {}  # 文档频率
        self._total_docs = 0

    def build_index(self):
        """构建搜索索引"""
        if self._index_built:
            return

        self._documents = []
        self._df = {}
        self._total_docs = 0

        # 加载所有Markdown文档
        for root, dirs, files in os.walk(self.kb_path):
            for filename in files:
                if filename.endswith('.md'):
                    filepath = os.path.join(root, filename)
                    doc = self._load_document(filepath)
                    if doc:
                        self._documents.append(doc)
                        self._update_df(doc.content)

        self._total_docs = len(self._documents)
        self._index_built = True

    def _load_document(self, filepath: str) -> Optional[Document]:
        """加载单个文档"""
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()

            # 提取标题
            title_match = re.search(r'^#\s+(.+)$', content, re.MULTILINE)
            title = title_match.group(1) if title_match else os.path.basename(filepath)

            # 提取章节
            sections = []
            section_pattern = r'^(#{1,6})\s+(.+)$'
            lines = content.split('\n')
            current_section = {'level': 0, 'title': '', 'content': []}

            for line in lines:
                match = re.match(section_pattern, line)
                if match:
                    # 保存上一个章节
                    if current_section['title']:
                        sections.append({
                            'title': current_section['title'],
                            'level': current_section['level'],
                            'content': '\n'.join(current_section['content']).strip()
                        })

                    # 开始新章节
                    current_section = {
                        'level': len(match.group(1)),
                        'title': match.group(2),
                        'content': []
                    }
                else:
                    current_section['content'].append(line)

            # 保存最后一个章节
            if current_section['title']:
                sections.append({
                    'title': current_section['title'],
                    'level': current_section['level'],
                    'content': '\n'.join(current_section['content']).strip()
                })

            # 确定文档类型
            filename = os.path.basename(filepath)
            rel_path = os.path.relpath(filepath, self.kb_path)
            doc_type = DOCUMENT_TYPES.get(filename, '会议纪要' if 'meeting_notes' in rel_path else '其他')

            return Document(
                path=rel_path,
                title=title,
                content=content,
                sections=sections,
                doc_type=doc_type
            )

        except Exception as e:
            print(f"Error loading document {filepath}: {e}")
            return None

    def _update_df(self, content: str):
        """更新文档频率 - 简单的单字符频率"""
        # 对于中文，我们计算字符级别的频率
        chars = self._tokenize(content)
        unique_chars = set(chars)
        for char in unique_chars:
            self._df[char] = self._df.get(char, 0) + 1

    def _tokenize(self, text: str) -> List[str]:
        """分词 - 返回字符列表，支持中英文混合"""
        text = text.lower()
        # 匹配中文字符、英文字母、数字和下划线
        words = re.findall(r'[\w\u4e00-\u9fff]', text)
        return words

    def _calculate_tf(self, term: str, document: str) -> float:
        """计算词频"""
        tokens = self._tokenize(document)
        if not tokens:
            return 0
        term_lower = term.lower()
        # 简单匹配：term是否在tokens中
        count = sum(1 for t in tokens if term_lower in t or t in term_lower)
        return count / len(tokens)

    def _calculate_idf(self, term: str) -> float:
        """计算逆文档频率"""
        df = 0
        term_lower = term.lower()
        for doc in self._documents:
            if term_lower in self._tokenize(doc.content):
                df += 1
        if df == 0:
            return 0.5  # 平滑值
        return math.log((self._total_docs + 1) / (df + 1))

    def _calculate_bm25_score(self, query_terms: List[str], document: Document) -> float:
        """计算BM25评分"""
        k1 = 1.5
        b = 0.75
        avg_doc_len = sum(len(self._tokenize(doc.content)) for doc in self._documents) / max(1, self._total_docs)
        doc_len = len(self._tokenize(document.content))

        score = 0
        for term in query_terms:
            tf = self._calculate_tf(term, document.content)
            idf = self._calculate_idf(term)
            score += idf * (tf * (k1 + 1)) / (tf + k1 * (1 - b + b * doc_len / avg_doc_len))

        return score

    def _keyword_match_score(self, query_terms: List[str], document: Document) -> float:
        """计算关键词匹配分数 - 简单的子串匹配"""
        content_lower = document.content.lower()
        score = 0
        for term in query_terms:
            term_lower = term.lower()
            # 检查term是否作为子串出现在内容中
            if term_lower in content_lower:
                # 根据匹配的位置给予不同的分数
                # 开头的匹配权重更高
                pos = content_lower.find(term_lower)
                if pos < 100:  # 在前100个字符内
                    score += 2.0
                else:
                    score += 1.0
        return score

    def search(self, query: str, top_k: int = 3) -> List[SearchResult]:
        """
        搜索知识库

        Args:
            query: 查询字符串
            top_k: 返回的最大结果数

        Returns:
            搜索结果列表
        """
        self.build_index()

        query_terms = self._tokenize(query)
        if not query_terms:
            return []

        results: List[Tuple[Document, float, Optional[str]]] = []

        # 在文档内容中搜索
        for doc in self._documents:
            # 计算BM25分数
            bm25_score = self._calculate_bm25_score(query_terms, doc)

            # 计算关键词匹配分数
            keyword_score = self._keyword_match_score(query_terms, doc)

            # 在章节中搜索
            best_section = None
            best_section_score = 0

            for section in doc.sections:
                section_keyword_score = self._keyword_match_score(query_terms, Document(
                    path=doc.path,
                    title=doc.title,
                    content=section['content'],
                    sections=[],
                    doc_type=doc.doc_type
                ))

                if section_keyword_score > best_section_score:
                    best_section_score = section_keyword_score
                    best_section = section

            # 综合评分
            final_score = max(bm25_score, keyword_score, best_section_score * 1.2)

            if final_score > 0:
                results.append((doc, final_score, best_section['title'] if best_section else None))

        # 按分数排序
        results.sort(key=lambda x: x[1], reverse=True)

        # 转换为SearchResult列表
        search_results = []
        for doc, score, section_title in results[:top_k]:
            # 提取相关内容的摘要
            content = self._extract_snippet(doc.content, query_terms)

            search_results.append(SearchResult(
                title=doc.title,
                content=content,
                source=f"{doc.path} §{section_title}" if section_title else doc.path,
                score=score,
                section=section_title
            ))

        return search_results

    def _extract_snippet(self, content: str, query_terms: List[str], window: int = 200) -> str:
        """提取包含查询词的文本片段"""
        content_lower = content.lower()

        # 找到第一个匹配的位置
        for term in query_terms:
            pos = content_lower.find(term.lower())
            if pos != -1:
                # 提取周围窗口的内容
                start = max(0, pos - window // 2)
                end = min(len(content), pos + window // 2)

                snippet = content[start:end]
                if start > 0:
                    snippet = "..." + snippet
                if end < len(content):
                    snippet = snippet + "..."

                return snippet.strip()

        # 如果没有精确匹配，返回开头
        return content[:window] + "..." if len(content) > window else content

    def format_results(self, results: List[SearchResult]) -> str:
        """
        格式化搜索结果

        Args:
            results: 搜索结果列表

        Returns:
            格式化的字符串
        """
        if not results:
            return "未找到匹配的知识库内容。"

        output = []
        for i, result in enumerate(results, 1):
            output.append(f"【结果 {i}】")
            output.append(f"标题: {result.title}")
            output.append(f"来源: {result.source}")
            output.append(f"内容: {result.content}")
            output.append("")

        return "\n".join(output)


# 全局工具实例
_kb_tool: Optional[KnowledgeBaseTool] = None


def get_kb_tool() -> KnowledgeBaseTool:
    """获取全局知识库工具实例"""
    global _kb_tool
    if _kb_tool is None:
        _kb_tool = KnowledgeBaseTool()
    return _kb_tool


def search_knowledge(query: str, top_k: int = 3) -> Dict[str, Any]:
    """
    搜索知识库的便捷函数

    Args:
        query: 查询字符串
        top_k: 返回的最大结果数

    Returns:
        包含 'success', 'results', 'error' 字段的字典
    """
    try:
        tool = get_kb_tool()
        results = tool.search(query, top_k)

        formatted_results = []
        for result in results:
            formatted_results.append({
                'title': result.title,
                'content': result.content,
                'source': result.source,
                'score': result.score,
                'section': result.section
            })

        return {
            'success': True,
            'results': formatted_results,
            'error': None
        }
    except Exception as e:
        return {
            'success': False,
            'results': [],
            'error': str(e)
        }


if __name__ == '__main__':
    # 测试代码
    tool = KnowledgeBaseTool()

    # 测试年假搜索
    print("=" * 50)
    print("测试: 年假 计算")
    print("=" * 50)
    results = tool.search("年假 计算")
    print(tool.format_results(results))

    # 测试迟到扣款
    print("=" * 50)
    print("测试: 迟到 扣钱")
    print("=" * 50)
    results = tool.search("迟到 扣钱")
    print(tool.format_results(results))

    # 测试晋升条件
    print("=" * 50)
    print("测试: 晋升 P5 P6 条件")
    print("=" * 50)
    results = tool.search("晋升 P5 P6 条件")
    print(tool.format_results(results))

    # 测试会议搜索
    print("=" * 50)
    print("测试: 会议")
    print("=" * 50)
    results = tool.search("会议")
    print(tool.format_results(results))