# stargate-cli

StarGate 脚手架 CLI。给定应用名 + 关键参数,从模板生成可立即接入 StarGate CI/CD 的新服务。

**当前范围**:1 repo = 1 api 模块 + 1 service 模块。多 service 暂不支持。

## 安装(开发模式)

```bash
cd stargate-cli
pip install -e .
```

## 前置依赖

- Python 3.10+
- [`gh`](https://cli.github.com/) CLI 已认证(`gh auth login`)
- `git`

## 用法

### 交互式

```bash
sg init
# 依次提示:app name → package → GitHub org
```

### 非交互式(全部用 flag)

```bash
sg init my-service \
    --package-name com.example.my \
    --description "我的服务" \
    --github-org my-org \
    --visibility private \
    --repo-type aliyun
```

### 在已有目录初始化

```bash
cd existing-project
sg init --here
```

## 工作流

`sg init` 执行四步:

1. **渲染模板** — 从 `stargate-java-template/` 复制并替换 `{{APP_NAME}}` / `{{PACKAGE_NAME}}` 等占位符
2. **git init + 初始 commit** — 在 main 分支
3. **`gh repo create --source ... --push`** — 创建 GitHub repo 并推送 main
4. **打印 next steps**(cd / 提 PR / 等 CI 触发)

## 占位符列表

模板中可用的 `{{KEY}}`:

| 占位符 | 说明 | 示例 |
|---|---|---|
| `{{APP_NAME}}` | 应用短名(Maven artifactId / repo 名) | `order-service` |
| `{{APP_DESCRIPTION}}` | 应用描述 | `订单服务` |
| `{{PACKAGE_NAME}}` | Java 包名 | `com.example.orderservice` |
| `{{PACKAGE_PATH}}` | Java 包路径(`/` 分隔) | `com/example/orderservice` |
| `{{GROUP_ID}}` | Maven groupId | `com.example` |
| `{{JAVA_VERSION}}` | Java 版本 | `21` |
| `{{SPRING_BOOT_VERSION}}` | Spring Boot 版本 | `3.2.4` |
| `{{REPO_TYPE}}` | 制品库类型 | `aliyun` |

## 模板产物结构

```
<app-name>/
├── pom.xml                          # parent (packaging=pom)
├── api/                             # 共享 API 层 (jar library)
│   └── pom.xml
├── service-default/                 # Spring Boot 服务模块
│   ├── pom.xml
│   ├── Dockerfile
│   └── src/
└── .app.yml                         # 脚手架生成
```

## 支持的语言

- `java` — Spring Boot 多模块(parent + `api` + `service-default`)

未来:`python` / `node` / `go`

## 已知限制

- **多 service 不支持**:当前 1 repo = 1 api + 1 service。如需多 service,需拆仓库。
- 直接调用 `gh` CLI,需要用户已 `gh auth login`;未来升级为专用 GitHub App
- 单模板目录:`stargate-java-template/` 必须与 `stargate-cli/` 同级
