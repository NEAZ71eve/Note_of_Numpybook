"""种子数据 —— 首次启动可调用 seed_knowledge_base() 填充 Chroma 向量库。
包含：
  1. 数据开发 / 数仓 / 大数据 方向的优秀简历样本（供 Resume Generation Agent 参考）
  2. 结构化面试题库（SQL / Hive / Spark / Flink / 故障排查 / 行为面试）
"""

RESUME_SAMPLES = [
    {
        "position": "数据开发实习生",
        "content": (
            "基于 Hive & Spark 完成智慧交通数仓分层建模，处理日均 500 万条出行原始数据；"
            "通过分区分桶 + SQL 执行计划优化，整体查询效率提升 40%，支撑城市交通流量指标统计。"
            "\n\n项目一：交通流量实时看板\n- 职责：Flink 实时消费 Kafka 流量数据，完成实时维度关联与聚合；"
            "写入 ClickHouse 支撑 BI 秒级查询；\n- 成果：P99 查询延迟从 3.2s 降低到 0.8s，支撑日均 2 万次看板查询。"
            "\n\n项目二：用户画像离线数仓\n- 职责：设计 ODS→DWD→DWS→ADS 分层链路，构建 50+ 画像标签；"
            "Sqoop 同步 MySQL 业务库至 Hive，调度使用 DolphinScheduler。\n- 成果：标签产出稳定率 99.6%，支撑运营 30+ 精细化投放。"
        ),
        "tags": ["数仓", "Spark", "Flink", "Hive", "ClickHouse", "实时计算"],
    },
    {
        "position": "大数据开发实习生",
        "content": (
            "负责电商订单数仓建设，基于 Hive + Spark SQL 完成 ODS/DWD/DWS 三层建模；"
            "主导订单宽表重构，日处理数据量 1.2 亿条，作业整体执行时长下降 35%。"
            "\n\n核心技能：SQL 优化、Hive 分区分桶、Spark Shuffle 调优、数据治理。"
            "\n\n项目亮点：\n- 对 3 亿条用户行为日志进行抽样 + 维度表二次索引，优化 JOIN 倾斜，作业运行时间 80min→22min；"
            "\n- 基于 Flink CDC 实现 MySQL 订单表秒级同步至 Kafka，下游 DWD 层延迟由小时级降至秒级。"
        ),
        "tags": ["Hive", "Spark", "Flink CDC", "数仓建模", "SQL 优化"],
    },
    {
        "position": "数仓开发工程师",
        "content": (
            "主导企业级数据仓库分层设计，完成 20+ 业务主题指标建设；"
            "推动数据治理专项，识别并修复 300+ 脏数据，关键指标口径统一准确率提升至 99%。"
            "\n技术栈：Hive、Spark SQL、DolphinScheduler、Airflow、MySQL、Redis、Superset。"
            "\n量化成果：\n- 核心指标报表产出时间 T+1 06:00 → T+1 03:30；\n- 数据血缘覆盖率 80%+；\n- SQL 规范评审覆盖 100% 新建任务。"
        ),
        "tags": ["数仓", "数据治理", "指标体系", "调度", "Hive"],
    },
    {
        "position": "AI 应用开发工程师",
        "content": (
            "基于 LangChain + LangGraph 构建多 Agent 问答助手，支持工具调用、检索增强、流程编排；"
            "使用 Chroma + BGE-M3 搭建私有知识库，支撑企业内部文档智能检索。"
            "\n项目亮点：\n- 基于 LangGraph 状态机实现任务分支与循环迭代，复杂问题首答准确率 72%→91%；"
            "\n- RAG 检索使用 Hybrid Search（BM25 + 向量），Top-3 命中率 88%。"
        ),
        "tags": ["LangChain", "LangGraph", "RAG", "LLM", "Agent"],
    },
]


INTERVIEW_QUESTIONS = [
    # ---- SQL ----
    {"category": "SQL", "question": "请解释窗口函数 ROW_NUMBER / RANK / DENSE_RANK 的区别，并给出一个你在项目中使用它们的场景。",
     "answer": "三者都会在窗口内按排序顺序编号：ROW_NUMBER 严格递增不重复；RANK 在遇到并列时下一位会跳号（如 1,1,3）；DENSE_RANK 不跳号（1,1,2）。常用场景：分组取 Top-N、去重保留一条、排名打标签。"},
    {"category": "SQL", "question": "如何定位并优化一条慢 SQL？",
     "answer": "1) EXPLAIN 看执行计划，关注 type/rows/Extra；2) 检查是否全表扫描，必要时加覆盖索引；3) 避免函数/隐式类型转换导致索引失效；4) 大表 JOIN 小表在前；5) 深分页用游标/上次位置改写。"},
    {"category": "SQL", "question": "如何用 SQL 找出连续登录 ≥ 3 天的用户？",
     "answer": "经典题：先对每个用户按登录日期 ROW_NUMBER 编号，再用 日期 - 编号天数 得到一个分组标记，同一标记内即为连续区间，最后按用户 + 分组 COUNT。"},
    {"category": "SQL", "question": "JOIN 倾斜（数据倾斜）在 Hive/Spark 中怎么处理？",
     "answer": "1) 过滤空值/热点 key；2) 给热点 key 加随机前缀打散；3) 用广播 JOIN（小表 < 10MB）；4) 多级聚合（先随机前缀聚合再还原）。"},

    # ---- Hive / 数仓 ----
    {"category": "Hive", "question": "请谈谈数仓分层（ODS/DWD/DWS/ADS/DIM）的设计思路与各层职责。",
     "answer": "ODS：原始贴源层；DWD：明细事实层（清洗、脱敏、规范化）；DWS：公共汇总层（指标轻度汇总、主题宽表）；ADS：应用层（业务报表/接口用最终指标）；DIM：维度层（统一维度字典、缓慢变化维处理）。好处：复用、可追溯、解耦业务变化。"},
    {"category": "Hive", "question": "Hive 内部表 vs 外部表的区别？什么场景用外部表？",
     "answer": "内部表由 Hive 管理数据，DROP TABLE 会删除 HDFS 数据；外部表仅管理元数据，DROP 不删数据。外部表适合：数据被多系统共享、原始数据保留、ETL 中间结果容错等场景。"},
    {"category": "Hive", "question": "分区表和分桶表有什么区别？各自适用什么场景？",
     "answer": "分区是按列值分子目录（按日期/业务线等），适合过滤裁剪；分桶是按 hash 将数据落入固定文件，适合 JOIN 同 key、抽样、精确去重。"},
    {"category": "Hive", "question": "什么是缓慢变化维（SCD）？你会怎么处理 Type 1/2？",
     "answer": "SCD 是维度属性随时间变化的处理方式。Type 1 直接覆盖（不关心历史）；Type 2 新增一行 + 生效时间/失效时间/是否当前 三字段（保留历史快照），数仓最常用。"},

    # ---- Spark ----
    {"category": "Spark", "question": "Spark 中宽窄依赖是什么？为什么 Shuffle 对性能影响这么大？",
     "answer": "窄依赖：一个父分区只给一个子分区（map/filter/union）；宽依赖：一个父分区给多个子分区，中间需要 Shuffle Write + Shuffle Read（groupBy/join/reduceByKey）。Shuffle 涉及磁盘 I/O、网络传输、序列化，是性能瓶颈。"},
    {"category": "Spark", "question": "Spark 内存模型（Unified Memory Management）大致是怎么工作的？怎么调 executor memory / memoryOverhead？",
     "answer": "Spark 2.x+ 将堆内存分成 execution（shuffle/join/aggregation）和 storage（RDD 缓存），两者可相互借用。当 OOM 出现在 task 序列化结果或 off-heap 时，需要调 spark.executor.memoryOverhead，一般设为 executor memory 的 6-10%。"},
    {"category": "Spark", "question": "遇到 Data Skew 你会怎么做？",
     "answer": "1) 定位热点 key（采样/countByKey）；2) 过滤无效热点；3) 给热点 key 加随机前缀做两阶段聚合；4) 广播小表；5) 增大分区数缓解单个 task 压力。"},
    {"category": "Spark", "question": "Spark Structured Streaming vs Flink，你怎么选型？",
     "answer": "追求强一致性（端到端 exactly-once）、复杂事件处理/CEP/窗口语义丰富选 Flink；已有 Spark 生态、批流一体报表、开发团队熟悉 Spark 选 Structured Streaming。"},

    # ---- Flink ----
    {"category": "Flink", "question": "Flink 的 Checkpoint 机制是怎样的？如何做到 exactly-once？",
     "answer": "Flink 基于 Chandy-Lamport 算法插入 barrier 将数据流分片，每个算子对齐 barrier 后做状态快照；结合 Source 可重放 + Sink 两阶段提交（或幂等写入）实现端到端 exactly-once。"},
    {"category": "Flink", "question": "Flink 状态后端（State Backend）有哪几种？如何选型？",
     "answer": "HashMapStateBackend（内存，调试用）、EmbeddedRocksDBStateBackend（磁盘 + 增量 checkpoint，生产）。状态大/长窗口用 RocksDB；小状态 + 低延迟用堆内。"},
    {"category": "Flink", "question": "Flink CDC 相比 Canal/Debezium 直接消费，有什么优势？",
     "answer": "Flink CDC 省去中间 Kafka + Debezium Connect 组件，直接在 Flink 作业里读 binlog，支持全量 + 增量自动切换；结合 Flink SQL 可以一条龙完成 DWD 层写入。"},

    # ---- 故障排查 ----
    {"category": "故障排查", "question": "一个数仓任务突然变慢、跑不出来，你怎么排查？",
     "answer": "我会按这个顺序：1) 调度日志看报错还是慢；2) 资源/YARN 队列是否打满；3) 输入数据量是否暴涨；4) Shuffle / Skew / OOM 指标；5) 上游源表是否新增脏数据；6) 对比昨天的执行计划是否变了。"},
    {"category": "故障排查", "question": "线上 Kafka 消费延迟突增，如何定位？",
     "answer": "1) Burrow / Kafka Manager 看 lag 曲线；2) 检查 topic partition 是否均衡；3) 下游 Flink/Spark 反压链定位瓶颈算子；4) 监控 GC/CPU/网络；5) 是否上游流量突增（热点 key）。"},

    # ---- 行为面试 / 软实力 ----
    {"category": "行为面试", "question": "请讲一个你遇到的最大技术挑战，以及你是怎么解决的。",
     "answer": "示例思路：先一句话总结挑战（大表 JOIN 倾斜导致生产任务超时 3 小时）；背景→原因定位（采样发现 3% 的 key 占 70% 数据量）；动作（随机前缀 + 两阶段聚合 + 广播小表）；结果（运行时间下降到 30 分钟，线上任务稳定）。"},
    {"category": "行为面试", "question": "如果让你给一个完全不懂数仓的同事讲清楚分层设计，你怎么讲？",
     "answer": "类比做一道菜：ODS 是买回来的原始食材；DWD 是洗干净/切好的半成品；DWS 是按菜谱炒好的半成品菜；ADS 是端上桌适合直接吃的菜；DIM 是统一的调料包（酱油/盐）。这样任何一道菜出问题都可以沿着链路一步步回溯。"},
    {"category": "行为面试", "question": "你在项目里如何和业务方对齐指标口径？",
     "answer": "1) 拉业务 + 数仓 + 开发一起评审指标口径文档；2) 用数据字典/数据地图沉淀统一口径；3) 上线后抽样对比旧报表差异，差异 < 0.5% 才上线；4) 变更走审批 + 发版通知。"},
]


def seed_knowledge_base(force: bool = False) -> dict:
    """写入种子数据到 Chroma。若已存在数据则跳过，除非 force=True。"""
    from app.rag.store import RAGStore

    current = RAGStore.count()
    if not force and current["resume_samples"] > 0 and current["interview_questions"] > 0:
        return {"status": "skipped", "current": current}
    r1 = RAGStore.upsert_resume_samples(RESUME_SAMPLES)
    r2 = RAGStore.upsert_interview_questions(INTERVIEW_QUESTIONS)
    return {"status": "seeded", "resume_samples": r1, "interview_questions": r2}
