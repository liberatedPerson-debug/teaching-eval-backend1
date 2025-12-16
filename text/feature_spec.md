# 教学评估系统 - 功能说明书 📘

## 一、目的与范围 🎯
本说明书概述了 `teaching-eval-backend` 项目的核心功能、已实现的新特性（细粒度 RBAC 与审计、问卷模板编辑与版本管理、报表与可视化），以及接口、前端页、测试与验收标准。旨在为开发、测试与部署提供单一参考文档。

## 二、涉众与角色 👥
- 教师（teacher）: 创建课程、发布作业/考试、管理评价任务、查看报表
- 学生（student）: 参加课程、提交作业、填写评价问卷
- 管理员（admin）: 管理用户、管理角色/权限、查看审计日志、管理模板与报表
- 开发/测试人员：实现/验证功能并维护系统

## 三、系统概览（现有功能） 🔧
- 用户认证与会话管理 (`/login`, `/logout`, `/current_user`)。
- 课程、作业、考试及选课管理（/courses, /assignments, /exams 等）。
- 评价（/evaluations）收集与验证（统一性检测、时间/时长校验）。
- 管理端蓝图 `blueprints/evaluation_admin.py` 提供评价指标、模板、任务管理接口。

## 四、已新增/实现的功能（高层） ✅
1. 细粒度权限系统（RBAC）与审计日志
   - 接口：`/roles`, `/roles/<id>`, `/users/<id>/roles`, `/audit_logs`
   - 功能：创建/编辑/删除角色，分配角色给用户，权限检查装饰器 `require_permission(permission)`，关键操作自动写入审计日志。
   - UI：`/admin_rbac` 页面用于角色管理、分配与审计查看（支持分页与时间筛选）。

2. 问卷模板编辑器（可视化）与版本管理
   - 接口：`/templates` (支持版本化创建)，`/templates/<id>`（支持新增版本）、`/templates/<id>/versions`（列出版本）
   - 功能：可视化新增题目（评分、单选、文本）、保存模板并维护版本历史、查阅与回溯版本。
   - UI：`/admin_templates` 页面（视图编辑器、版本查看、模板 CRUD）。

3. 报表与可视化（交互式）
   - 接口：`/reports/evaluations`（按时间/课程或按天分组）、`/reports/indicators`（按指标统计平均分）
   - 前端：`/reports` 页面使用 Chart.js 展示折线 / 柱状图（并扩展至雷达图），支持前端下钻交互（点击柱/点下钻到课程或日期详情）。

4. 自动化测试
   - 已添加单元/集成测试：`test_rbac.py`、对现有流程的测试增强（并运行全项目测试）。

## 五、功能细节（接口 & 数据模型） 📡
### 数据存储（data.json）简述
- users: { id, username, password, role, roles[], name, ... }
- roles: { id, name, description, permissions[] }
- audit_logs: list of { user_id, username, permission, path, method, time }
- templates: { id, name, description, versions:[{version, questions, created_at, notes}], current_version }
- evaluations: list of submitted evaluations（包含 scores 字段）

### 关键 REST API（概要）
- GET /roles → 列表
- POST /roles → 创建角色（记录 audit: roles.create）
- PUT /roles/<id> → 编辑角色（记录 audit: roles.update）
- DELETE /roles/<id> → 删除角色（记录 audit: roles.delete）
- PUT /users/<id>/roles → 分配角色（记录 audit: roles.assign）
- GET /audit_logs → 支持分页与时间筛选参数（page, per_page, start_time, end_time）

- GET /templates → 列表
- POST /templates → 创建模板（包含版本）
- GET /templates/<id> → 获取模板（含版本信息）
- PUT /templates/<id> → 更新模板元数据或新增版本（提供 questions 即新增版本）
- GET /templates/<id>/versions → 列出历史版本

- GET /reports/evaluations → 报表（group_by=date|course，start_time, end_time 可选）
  - 返回结构：{ items: [...] }，按 group_by 返回不同聚合字段（day, avg_score, count 或 course_id, course_name）
- GET /reports/indicators → 每个指标的平均值集合

## 六、前端页面清单与行为 🖥️
- `/admin_rbac`：角色管理 + 用户角色分配 + 审计日志（分页、时间筛选、删除需输入名称确认）
- `/admin_templates`：模板可视化编辑器（支持题型：rating, single, text）、模板保存、版本查看（列表）
- `/reports`：报表页面（Chart.js，可切换分组并支持点击下钻）

## 七、权限与安全 🛡️
- 使用 session 管理登录状态，RBAC 操作受 `require_permission` 或 `require_role` 装饰器保护。
- 审计：关键操作（roles 创建/更新/删除、分配；模板版本变更等）写入 `audit_logs`，便于追溯。
- 输入校验：后端对请求 JSON 做必要字段校验；敏感操作要求教师/管理员权限。
- 注意：当前实现用于演示/开发环境，生产需要替换更安全的存储、CSRF 防护、HTTPS 与更健全的身份验证（OAuth/SSO）

## 八、报表与下钻交互设计说明 📊
- 报表支持：按天（折线）与按课程（柱状），后续支持雷达图（指标对比）
- 下钻交互：点击图表元素会触发前端请求以加载更详细数据（例如：按课程柱状点击 → 请求 /reports/evaluations?group_by=date&course_id=... 展示该课程的按日走势）
- 可扩展：添加筛选器（课程、班级、匿名/非匿名）、数据导出（CSV/PNG）

## 九、测试计划 ✅
- 单元与集成测试：
  - RBAC：角色 CRUD、分配、权限检查、审计条目写入（见 `test_rbac.py`）
  - 模板：模板创建、版本新增与版本查询
  - 报表：/reports/evaluations 与 /reports/indicators 的数据正确性与筛选行为
- E2E（可选/推荐）：使用 Playwright 或 Selenium 模拟管理员在 `admin_templates` 与 `reports` 页面上的交互（创建模板、保存版本、运行报表并下钻）
- 自动化：在 CI pipeline 中运行 pytest 并在合并前通过

## 十、验收标准（可检验） ✅
- 角色管理：能创建/编辑/删除角色并在审计日志中看到对应条目
- 分配：能把角色分配给用户并影响其权限范围
- 模板编辑：能通过 UI 新建模板、添加题目并保存；后端存在版本记录
- 报表：能根据时间或分组得到聚合数据，并能通过点击图表项触发下钻展示更详细信息
- 测试：所有相关单元/集成测试在本地 `.conda` 环境下通过

## 十一、实现细节与注意事项 🔧
- 数据持久化：当前使用 `data.json`；需要考虑并发写入冲突及备份策略
- 国际化：前端文本目前为中文，若需要多语言支持可引入 i18n
- 性能：对于大规模日志与评价数据，后端应做分页、索引或迁移到更高效的 DB（Postgres / Mongo）
- 安全：生产环境必须使用安全的会话存储、加密与更强的认证与授权策略

## 十二、后续计划（里程碑） 🗺️
1. 界面增强：拖拽排序题目、回滚模板版本、模态确认代替 prompt
2. 报表增强：加入雷达图、图表导出（PNG/CSV）、更多下钻视图（例如答卷明细）
3. 测试覆盖：增加 E2E 脚本，并在 CI 中执行
4. 迁移计划：将 `data.json` 持久化改为关系型 DB 或文档 DB，并编写迁移脚本

