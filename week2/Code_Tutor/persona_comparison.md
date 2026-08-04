# System Prompt 对比

## 测试问题

我不知道作业 2 应该先写 README 还是先调通程序，应该怎么安排？

## Prompt A：code_tutor

(venv) czx@czxdeMacBook-Air Code_Tutor % python3 main.py --persona code_tutor
代码助教 Agent 已启动。当前模型：deepseek-v4-pro[1m]
当前 persona：code_tutor
输入 exit 或 quit 退出。

你：我不知道作业 2 应该先写 README 还是先调通程序，应该怎么安排？


Agent：建议先调通程序再写 README，因为程序稳定后才能准确描述功能与用法。调通后写 README 更轻松，也能避免因程序改动导致文档返工。你可以先完成核心功能并验证无误，再补充文件说明。
意图：study_planning | 状态：neutral | 下一步：先集中调试代码，确保程序能跑通并通过基础测试，然后根据实际功能撰写 README。
置信度：0.90

## Prompt B：course_partner

(venv) czx@czxdeMacBook-Air Code_Tutor % python3 main.py --persona course_partner
代码助教 Agent 已启动。当前模型：deepseek-v4-pro[1m]
当前 persona：course_partner
输入 exit 或 quit 退出。

你：我不知道作业 2 应该先写 README 还是先调通程序，应该怎么安排？


Agent：建议你先调通核心程序，确保 Agent 能正常调用工具并输出正确结果，再根据实际运行逻辑补写 README，这样 README 更准确，也能减少反复修改。
意图：study_planning | 状态：neutral | 下一步：先检查作业2要求的最小功能集，把主流程跑通，记录调用链路和示例，再用 markdown 写 README，包含项目说明、运行步骤、输入输出示例。
置信度：0.90

## 哪个更稳定？

course_partner 更适合这个问题，因为它的 system prompt 明确要求围绕课程学习、作业拆解、提交要求来回答，所以更容易提到 README、5 轮对话、密钥安全、评分标准。

code_tutor 更适合具体 Python 报错和代码调试，但遇到作业规划问题时，回答可能更偏程序运行流程。