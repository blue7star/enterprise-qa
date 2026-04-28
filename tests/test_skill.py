# -*- coding: utf-8 -*-
"""
Enterprise-QA E2E 测试脚本（并行版）
=====================================
通过 subprocess 调用 claude -p 批量执行测试用例。

用法：
    python test_skill.py [技能路径] [超时秒数] [并发数]

示例：
    python test_skill.py "d:\\ai工具\\.claude\\skills\\enterprise-qa" 120 4
"""

import json
import sys
import re
import os
import subprocess
import tempfile
import threading
import concurrent.futures
from datetime import datetime
from typing import Optional, List, Dict

# ============================================================
# 配置
# ============================================================
DEFAULT_TIMEOUT = 120          # 每题超时（秒）
DEFAULT_SKILL_DIR = r"d:\ai工具\.claude\skills\enterprise-qa"
DEFAULT_CONCURRENCY = 4        # 并发数


def find_claude_cmd() -> str:
    """自动检测 claude 命令路径"""
    import shutil

    # 方法1: 尝试使用 where 命令查找（Windows），优先选择 .cmd 文件
    result = subprocess.run(
        ['where', 'claude'],
        capture_output=True,
        text=True,
        shell=True
    )
    if result.returncode == 0 and result.stdout.strip():
        paths = [p.strip() for p in result.stdout.strip().split('\n')]
        # 优先选择 .cmd 后缀的路径
        for path in paths:
            if path.endswith('.cmd') and os.path.exists(path):
                return path
        # 否则返回第一个存在的路径
        for path in paths:
            if os.path.exists(path):
                return path

    # 方法2: 检查常见的 npm 全局安装路径
    npm_paths = [
        os.path.expandvars(r"%AppData%\npm\claude.cmd"),
        r"C:\Users\12918\AppData\Roaming\npm\claude.cmd",
    ]
    for path in npm_paths:
        if os.path.exists(path):
            return path

    # 方法3: 尝试直接使用 claude 命令（可能在 PATH 中）
    if shutil.which('claude'):
        return 'claude'

    # 最后回退到默认路径
    return r"C:\Users\12918\AppData\Roaming\npm\claude.cmd"


CLAUDE_CMD = find_claude_cmd()
# ============================================================


def find_exam_file(skill_dir: str) -> Optional[str]:
    for root, dirs, files in os.walk(skill_dir):
        for fn in files:
            if "exam" in fn.lower() and fn.endswith(".md"):
                return os.path.join(root, fn)
    return None


def load_test_cases(exam_file: str) -> List[Dict]:
    with open(exam_file, "r", encoding="utf-8") as f:
        content = f.read()

    cases = []
    pattern = re.compile(r"^\s*\|\s*T(\d+)\s*\|\s*(.+?)\s*\|\s*(.+?)\s*(?:\|.*)?$", re.MULTILINE)
    for m in pattern.finditer(content):
        question = m.group(2).strip().strip('"').strip("'")
        expected = m.group(3).strip()
        cases.append({
            "case_id": f"T{m.group(1)}",
            "question": question,
            "expected": expected,
        })
    return cases


def run_single_case(case: Dict, skill_dir: str, timeout: int) -> Dict:
    """在独立线程中执行单个测试用例"""
    case_id = case["case_id"]
    question = case["question"]
    expected = case["expected"]

    start = datetime.now()

    prompt = (
        f"你是 enterprise-qa 技能助手。请加载 SKILL.md 并回答以下问题：\n\n"
        f"{question}\n\n"
        f"请按照 SKILL.md 的指引，使用 query_database / search_knowledge 工具来回答。"
        f"回答要简洁，标注来源（表名或文件名）。\n\n"
        f"注意：\n"
        f"- 技能位置在 `{skill_dir}`\n"
        f"- 数据库在 `{skill_dir}\\enterprise-qa-data\\enterprise.db`\n"
        f"- 工具在 `{skill_dir}\\tools\\db_tool.py` 和 `{skill_dir}\\tools\\kb_tool.py`\n"
        f"- 请写 Python 脚本文件然后执行（避免命令行中文转义问题）\n"
        f"- 最终答案只需一句话\n\n"
        f"请开始回答："
    )

    # 写临时文件存 prompt（UTF-8 BOM，避免 GBK 解码错误）
    tmp_file = None
    try:
        # UTF-8 BOM 确保 Windows 能正确识别编码
        with tempfile.NamedTemporaryFile(
            mode='w', suffix='.txt', encoding='utf-8-sig', delete=False
        ) as f:
            tmp_file = f.name
            f.write(prompt)

        # ==============================================
        # 关键修复：用 UTF-8 读取 subprocess 输出
        # 设置环境变量强制 UTF-8 模式
        # ==============================================
        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "utf-8"

        result = subprocess.run(
            [CLAUDE_CMD, '-p', f'@{tmp_file}'],
            cwd=skill_dir,
            # ★★★ 修复：明确指定 utf-8 解码，忽略非法字符 ★★★
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=env,
            timeout=timeout,
        )

        elapsed = (datetime.now() - start).total_seconds()

        # 统一用 UTF-8 解码，replace 模式不怕乱码
        stdout_text = result.stdout.decode('utf-8', errors='replace').strip()
        stderr_text = result.stderr.decode('utf-8', errors='replace').strip()

        if result.returncode == 0 and stdout_text:
            actual = stdout_text
        elif stderr_text:
            actual = f"[stderr] {stderr_text[:200]}"
        else:
            actual = "[无输出]"

        status = "PASS" if check_answer(actual, expected) else "FAIL"

    except subprocess.TimeoutExpired:
        elapsed = (datetime.now() - start).total_seconds()
        actual = "[超时]"
        status = "TIMEOUT"
    except FileNotFoundError:
        elapsed = (datetime.now() - start).total_seconds()
        actual = "[错误] 未找到 claude 命令，请确认 Claude Code 已安装"
        status = "ERROR"
    except Exception as e:
        elapsed = (datetime.now() - start).total_seconds()
        actual = f"[异常] {e}"
        status = "ERROR"
    finally:
        if tmp_file and os.path.exists(tmp_file):
            try:
                os.unlink(tmp_file)
            except Exception:
                pass

    return {
        "case_id": case_id,
        "question": question,
        "expected": expected,
        "actual": actual[:500],
        "status": status,
        "elapsed": elapsed,
    }


def check_answer(actual: str, expected: str) -> bool:
    if not actual or not expected:
        return False
    # 只要回答中包含预期关键词之一就算通过
    keywords = [k.strip() for k in expected.split() if k.strip()]
    actual_lower = actual.lower()
    return any(kw.lower() in actual_lower for kw in keywords)


def print_report(results: List[Dict], skill_dir: str):
    total = len(results)
    passed = sum(1 for r in results if r["status"] == "PASS")
    failed = sum(1 for r in results if r["status"] not in ("PASS",))
    elapsed_total = sum(r.get("elapsed", 0) for r in results)

    lines = []
    sep = "=" * 64
    lines.append(sep)
    lines.append("  Enterprise-QA E2E 测试报告")
    lines.append(f"  生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append(sep)
    lines.append(f"  总用例: {total}  |  通过: {passed}  |  失败: {failed}")
    lines.append(f"  总耗时: {elapsed_total:.0f}s")
    lines.append("-" * 64)

    for r in results:
        icon = "[OK]" if r["status"] == "PASS" else "[FAIL]"
        lines.append(f"\n{icon} [{r['case_id']}] {r['question']}")
        lines.append(f"   预期: {r['expected']}")
        # 实际回答太长则截断
        actual_preview = r['actual'][:200].replace('\n', ' ')
        lines.append(f"   实际: {actual_preview}")
        if r["status"] != "PASS":
            lines.append(f"   [WARN] {r['status']}  耗时: {r.get('elapsed', 0):.0f}s")

    lines.append("\n" + sep)
    lines.append(f"  结果: {passed}/{total} PASS")
    lines.append(sep)

    report = "\n".join(lines)
    
    # 清理 Unicode 字符以便在 Windows 控制台打印
    report_for_console = report.replace('✓', '[OK]').replace('✗', '[NO]').replace('✔', '[OK]').replace('✘', '[NO]')
    print("\n" + report_for_console)

    # 保存报告到技能目录
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    report_file = os.path.join(skill_dir, f"e2e_report_{ts}.md")
    with open(report_file, "w", encoding="utf-8") as f:
        f.write(report)
    print(f"\n报告已保存: {report_file}")


def main():
    skill_dir = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_SKILL_DIR
    timeout = int(sys.argv[2]) if len(sys.argv) > 2 else DEFAULT_TIMEOUT
    concurrency = int(sys.argv[3]) if len(sys.argv) > 3 else DEFAULT_CONCURRENCY

    exam_file = sys.argv[4] if len(sys.argv) > 4 else None
    if not exam_file:
        exam_file = find_exam_file(skill_dir)

    if not exam_file or not os.path.exists(exam_file):
        print(f"错误: 找不到 exam 文件，请指定路径")
        sys.exit(1)

    # 验证 claude 命令存在
    if not os.path.exists(CLAUDE_CMD):
        print(f"警告: 未找到 claude 命令: {CLAUDE_CMD}")
        print("请确认 Claude Code 已安装，或修改脚本中的 CLAUDE_CMD 路径")

    print(f"技能目录 : {skill_dir}")
    print(f"超时设置 : {timeout}s/题")
    print(f"并发数量 : {concurrency} 个并行")
    print(f"测试文件 : {exam_file}")
    print(f"claude   : {CLAUDE_CMD}")
    print()

    cases = load_test_cases(exam_file)
    print(f"加载了 {len(cases)} 个测试用例，并行执行中...\n")

    results = []

    # ★★★ 并行执行：ThreadPoolExecutor ★★★
    with concurrent.futures.ThreadPoolExecutor(max_workers=concurrency) as executor:
        # 提交所有任务
        future_to_case = {
            executor.submit(run_single_case, case, skill_dir, timeout): case
            for case in cases
        }

        # 逐个收集结果（保持顺序）
        for future in concurrent.futures.as_completed(future_to_case):
            case = future_to_case[future]
            try:
                r = future.result()
            except Exception as e:
                r = {
                    "case_id": case["case_id"],
                    "question": case["question"],
                    "expected": case["expected"],
                    "actual": f"[执行异常] {e}",
                    "status": "ERROR",
                    "elapsed": 0,
                }
            results.append(r)

            # 按 case_id 排序输出
            results.sort(key=lambda x: x["case_id"])

            # 打印当前进度和结果
            done = len(results)
            icon = "[OK]" if r["status"] == "PASS" else "[FAIL]"
            print(f"[{done}/{len(cases)}] {icon} [{r['case_id']}] {r['question'][:35]}...")
            print(f"       期待: {r['expected'][:80]}")
            print(f"       实际: {r['actual'][:200].replace(chr(10), ' ')}")
            print()

    print()
    print_report(results, skill_dir)

    all_pass = all(r["status"] == "PASS" for r in results)
    sys.exit(0 if all_pass else 1)


if __name__ == "__main__":
    main()
