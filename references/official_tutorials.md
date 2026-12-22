# JMeter 官方教程实践指南

按任务跳转到 [分布式执行](#distributed)、[浏览器录制](#record)、[JUnit](#junit)、[日志回放](#logs)、[扩展开发](#plugin) 或 [协议选择](#protocols)。对应 [Apache JMeter 教程目录](https://jmeter.apache.org/) 的第 25–29 章。下文的 GUI 菜单和 Java 扩展需要在 JMeter 环境中操作，仓库的 Python 生成器不提供这些专用命令。

<a id="distributed"></a>
## 25. 分布式执行

[官方分步教程](https://jmeter.apache.org/usermanual/jmeter_distributed_testing_step_by_step.html) · [远程执行手册](https://jmeter.apache.org/usermanual/remote-test.html) · [本地配置详解](distributed_testing.md)

1. 从目标总量倒推每台机器的线程数。3 台执行机各运行 20 个线程，合计 60。若每台都读取同一份 CSV，可能重复使用同一账号，要求唯一时先拆分数据。
2. 对齐 Java、JMeter、插件和驱动版本。检查每台执行机的文件路径、目标可达性和 RMI 证书。只放行所需端口。
3. 在执行机启动 `jmeter-server`，查看 `jmeter-server.log` 中的发布地址。控制机先用 `-R worker-a` 跑已获授权的单线程、单循环计划，再扩展到 `-R worker-a,worker-b`。使用 `-r` 时先核对 `remote_hosts`。
4. 连接失败查注册端口、引擎端口和证书。执行端有采样而控制端没有结果，优先检查回连地址、端口和控制机日志。默认精简传输可能省略响应正文，正文为空时先核对样本数和成功标志。

验收时分别记录启动成功的节点、总线程数、请求数和错误数。两个节点各一线程、一轮、每轮两个独立请求且无重定向、嵌入资源或事务父样本时，预期有四条请求样本。

<a id="record"></a>
## 26. 从浏览器录制到可重放计划

[官方录制教程](https://jmeter.apache.org/usermanual/jmeter_proxy_step_by_step.html) · [高级 Web 会话](https://jmeter.apache.org/usermanual/build-adv-web-test-plan.html) · [导入 cURL](https://jmeter.apache.org/usermanual/curl.html)

1. 使用隔离的测试浏览器配置和测试账号。在 JMeter 的 Templates 选择 Recording。把公共协议、主机、端口填入 HTTP Request Defaults，确认录制目标为 Recording Controller，按测试域名过滤。
2. 启动 HTTP(S) Test Script Recorder，把浏览器 HTTP 和 HTTPS 代理指向录制器监听地址和端口（教程示例为本机 8888）。HTTPS 仅在测试配置中临时信任本次生成的 `ApacheJMeterTemporaryRootCA.crt`。结束后停止录制、恢复代理、移除临时信任。不要分享私钥、真实 Cookie 或录制中的凭据。
3. 只录一次最短业务路径。若没有请求，检查代理绕过列表、过滤规则和录制目标。若只缺 HTTPS，检查证书与当前录制器是否匹配。若已有脱敏 cURL，可改用导入功能，逐个查看 HTTP Request 注释中的忽略项并核对请求体。
4. 删除无关第三方请求。Cookie 会话使用 HTTP Cookie Manager，URL 携带会话标识时检查 HTTP URL Re-writing Modifier。JMeter 不执行页面脚本，按实际网络请求补上脚本触发的接口。
5. 右键 Thread Group → Validate。用 View Results Tree 查找动态值首次出现的响应，替换下游硬编码。Validate 会发送真实请求，先核对目标与写操作。验证后关闭重型监听器，再用 CLI 加压。

### 示例：登录成功但订单接口返回 401

| 放置位置 | 设置 | 检查 |
| --- | --- | --- |
| 登录 HTTP Request 下 | JSON Extractor，变量 token，路径 `$.data.token`，匹配序号 1，缺省值 `__MISSING__` | 对照实际响应字段，提取失败时停止这条业务路径 |
| 线程组内，登录之后 | If Controller，条件 `${__groovy(vars.get('token') != null && vars.get('token') != '__MISSING__' && !vars.get('token').isEmpty())}` | 仅在提取成功时执行子请求 |
| If 下的订单请求 | 子节点 HTTP Header Manager，Authorization 值为 `Bearer ${token}` | 确认每个虚拟用户使用自己的值，避免把该头发送给登录接口 |
| 登录请求下 | 对 token 增加存在且非空的业务断言 | 缺字段时登录样本应失败，订单请求应被跳过 |

用两次新会话验证，第二次不能沿用第一次的令牌。调试输出只保留是否存在、状态码与脱敏后的错误信息。

<a id="junit"></a>
## 27. JUnit 方法采样

[官方 JUnit 教程](https://jmeter.apache.org/usermanual/junitsampler_tutorial.html)

- 需要测 Java 方法时，将测试 JAR 放入每台执行机的 `JMETER_HOME/lib/junit`，依赖放到可加载的类路径，重启。线程组下添加 JUnit Request，按测试框架选择搜索模式，再选择类和方法。
- 类列表为空先查 JAR 路径、依赖和搜索模式。传统 TestCase 有类无方法时检查字符串构造器、无参构造器及实例化异常。传统模式下让 `setUp` 与 `tearDown` 为 public。
- 采样耗时只覆盖测试方法。建连若写在 setUp，不能把结果解释为包含建连的端到端延迟。各方法独立准备数据，避免依赖执行顺序或跨线程共享可变对象。
- 用一个成功和一个预期断言失败的用例核对响应码、失败标志和计时边界。调试时按需附加断言信息或异常，正式执行前检查敏感内容。

<a id="logs"></a>
## 28. 访问日志回放

[官方 Access Log Sampler 教程](https://jmeter.apache.org/usermanual/jmeter_accesslog_sampler_step_by_step.html)

1. 先统计来源应用、方法、路径比例和时间窗口。用脱敏副本，仅保留允许回放的只读路径，剔除凭据、签名、个人数据和有副作用的地址。缺少 POST 正文、一次性签名或依赖前序响应的流程转为显式业务脚本。
2. 在线程组中添加 Access Log Sampler。配置测试环境的 Server、Port、协议、日志路径与对应解析器。先关闭 Parse Images，避免把额外资源请求混入基线。
3. 取两条可辨认的记录，用单线程核对实际目标、路径、查询串和返回内容。遇到空样本先检查执行机文件权限和日志格式。再按原始时间窗口设计节奏，日志顺序本身不能还原原始到达率。
4. 用 Aggregate Report 或离线 JTL 按路径核对请求比例和错误。需要多线程时先确认解析器是否共享读取位置，排除各线程从头重复回放。

<a id="plugin"></a>
## 29. 扩展 JMeter

[官方插件教程](https://jmeter.apache.org/usermanual/jmeter_tutorial.html) · [实时结果](https://jmeter.apache.org/usermanual/realtime-results.html)

- 先确定扩展点。动态值用函数，新协议用采样器，输出实时指标优先考虑 BackendListenerClient。正式压测避免依赖 GUI 绘图。
- 用对应版本源码和 Gradle 构建。运行逻辑放在 TestElement，界面负责读写配置。GUI 会被复用，切换配置时重置旧值，调用父类 configure 和 modifyTestElement，清空输入时移除无需保留的属性。
- 使用 TestBean 时将属性、默认值与本地化资源分开维护。检查线程克隆后实例状态是否独立。用服务接口全限定名登记 `META-INF/services` 或通过 AutoService 生成注册文件。只有全部扩展都正确注册后才考虑跳过类扫描。
- 将插件 JAR 放入 `lib/ext`，普通依赖放入 `lib`，重启后核对发现结果。创建两个不同配置的实例，来回切换、清空、保存并重新加载 JMX，再在无 GUI 环境验证双线程运行。若仅远端失败，逐机比对插件和依赖版本。

<a id="protocols"></a>
## 手册中的测试计划示例

| 场景 | 建模和验收重点 |
| --- | --- |
| [基础计划](https://jmeter.apache.org/usermanual/build-test-plan.html) / [作用域](https://jmeter.apache.org/usermanual/test_plan.html) | 线程组级断言影响组内所有适用请求。登录期望 200、创建期望 201 时分别挂到请求下。 |
| [Web](https://jmeter.apache.org/usermanual/build-web-test-plan.html) / [WebService](https://jmeter.apache.org/usermanual/build-ws-test-plan.html) | 公共参数放 Defaults。SOAP 按服务契约核对请求体、Content-Type 和 SOAPAction，检查响应中的 Fault。 |
| [JDBC](https://jmeter.apache.org/usermanual/build-db-test-plan.html) | 安装驱动，JDBC Request 引用连接配置的池变量名。先验证只读查询及结果行，再区分连接池等待与 SQL 耗时。 |
| [FTP](https://jmeter.apache.org/usermanual/build-ftp-test-plan.html) | FTP Request Defaults 统一服务器，先下载已知小文件核对内容。上传使用隔离目录与唯一文件名。 |
| [LDAP](https://jmeter.apache.org/usermanual/build-ldap-test-plan.html) / [扩展 LDAP](https://jmeter.apache.org/usermanual/build-ldapext-test-plan.html) | 先验证基准 DN 与搜索范围。需要保持连接时按 Thread bind、搜索、Thread unbind 编排，核对命中条目。 |
| [JMS 队列](https://jmeter.apache.org/usermanual/build-jms-point-to-point-test-plan.html) / [主题](https://jmeter.apache.org/usermanual/build-jms-topic-test-plan.html) | 队列检查连接工厂、请求与响应队列、关联 ID 及超时。主题先确认订阅就绪，再发布，按订阅数核对收到的消息。 |
| [Java 构建计划](https://jmeter.apache.org/usermanual/build-programmatic-test-plan.html) | 用 ListedHashTree 保留顺序，在父节点返回的子树上添加下级元素。保存后重新加载核对作用域。 |

### 结果解释

按[术语表](https://jmeter.apache.org/usermanual/glossary.html)区分连接时间、首次响应延迟和完整耗时。吞吐量用样本数除以首个样本开始至最后一个样本结束的时间，注明单位与过滤范围。对照[监听器](https://jmeter.apache.org/usermanual/listeners.html)和[仪表板](https://jmeter.apache.org/usermanual/generating-dashboard.html)核对 CSV 表头、时间戳格式和事务父样本，避免将业务事务与子请求重复计数。
