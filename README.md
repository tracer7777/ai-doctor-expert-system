# 可解释健康信息助手 v0.1

从医生专家系统课程雏形迭代出的 Python 后端项目：选择教学症状 → 正向链式推理 → 展示规则路径 → 可选保存记录。

**这是规则推理教学演示，规则未经临床验证。没有接入大模型、RAG 或临床知识库，不提供诊断、概率、处方或用药建议。无匹配不表示健康。**

## Windows / PyCharm 启动（Python 3.10+）

1. 克隆或下载本仓库，用 PyCharm 打开项目根目录（包含 `run.py` 的目录）。
2. 在 PyCharm Terminal 中依次运行：

```powershell
python --version
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe run.py
```

3. 浏览器打开 http://127.0.0.1:8000 。接口文档：http://127.0.0.1:8000/docs 。
4. 停止服务：终端按 Ctrl+C。

如果已经在 PyCharm 配好了虚拟环境，也可以直接 `python -m pip install -r requirements.txt`，然后右键运行 `run.py`。`start.bat` 仅适用于当前默认 Python 已安装依赖的情况。

Linux/macOS：`python -m venv .venv`，使用 `.venv/bin/python -m pip install -r requirements.txt`，随后 `.venv/bin/python run.py`。

## 已完成功能

- 15 条原课程规则，含中间结论和 2 条原型补充规则。
- 独立规则引擎、结构化推理路径，无概率排名，保留全部候选。
- 同义词归一化、去重、剔除可选症状中的中间结论。
- FastAPI 参数校验、自动生成的 OpenAPI 文档。
- 同源响应式网页、3 个一键演示场景、加载与错误状态。
- SQLite 历史查询及删除；默认不保存，显式勾选才保存。
- 自动化测试与演示文档。

## 目录

```text
app/engine.py      规则加载、症状归一化、正向推理
app/main.py        HTTP 接口、请求校验、SQLite 记录
app/index.html    网页交互
app/__init__.py   Python 包标记
data/rules.json   规则与来源状态
run.py            本地启动入口
tests/            引擎及接口测试
docs/             运行验证、演示脚本和面试说明
```

## 接口

| 方法 | 路径 | 作用 |
|---|---|---|
| GET | `/api/health` | 存活状态与版本 |
| GET | `/api/symptoms` | 可选症状、同义词、规则数量 |
| POST | `/api/infer` | 推理，返回候选、规则路径、时间与耗时 |
| GET | `/api/history?limit=20` | 查询最近记录，limit 1–100 |
| DELETE | `/api/history/{id}` | 删除一条记录，不存在返回404 |

请求示例：

```json
{"symptoms":["发烧","咳嗽","流鼻涕","喉咙痛"],"save_history":false}
```

预期：规则 R01 → R02，教学候选为“感冒”；这不是医学诊断。空列表、未知症状、直接输入中间结论返回422。

## 测试

```powershell
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.venv\Scripts\python.exe -m pytest -q
```

## 数据与部署边界

默认只监听 `127.0.0.1`，无账号和鉴权。仅用于单人本地虚构案例演示，不应直接公开部署。数据库默认为 `data/history.db`，自动创建，不包含在交付包内；测试用临时数据库。可用环境变量 `HEALTH_DB_PATH` 指定位置。耗时字段仅测量推理阶段，不包含数据库和网络耗时。

逐条删除记录不代表文件系统层面的安全擦除。不要录入真实患者数据。`.gitignore` 已排除数据库、密钥文件及 IDE 文件。

## 从原型保留与改变的部分

原型来源是上传的课程实验，不能把全部底层算法声称为原创。保留 CSV 中13条规则及已完成脚本的2条补充规则，改为统一 JSON；沿用正向链式推理思路。工程化部分包括模块拆分、HTTP API、网页、记录管理、输入校验、自动化测试与文档。

当前代码托管在本 GitHub 仓库，尚无公开部署或真实用户使用数据。原课程压缩包保持不变，本仓库是独立工程化升级版本，移除了学号及 IDE 配置。

## 项目来源和求职展示说明

- 本项目是**教学规则推理演示**，并非基于大语言模型的医疗诊断产品；面试中应准确介绍为 Python/FastAPI/规则引擎练习。
- 通过模块化 API、输入校验、数据库记录、交互页面和 pytest 测试展示 Python 后端工程能力。
- GitHub Actions 在 Pull Request 中运行测试；通过情况以 Actions 日志为准，不能把配置工作流等同于已经通过测试。

## 下一阶段

先审读并运行本版本，再补有可核验出处的资料检索与来源展示，之后才接入模型 API。医学资料及风险提示需要独立核验；当前规则来源标签仅说明来自课程，不是医学证据。
