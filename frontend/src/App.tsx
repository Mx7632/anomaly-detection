import { useEffect, useState, useMemo } from "react";
import "./App.css";
import DatasetSelector from "./components/DatasetSelector";
import ModelSelector from "./components/ModelSelector";
import SearchPanel from "./components/SearchPanel";
import ResultCard from "./components/ResultCard";
import StatsPanel from "./components/StatsPanel";
import {
  SearchResultItem,
  SearchMode,
  ModelType,
  Dataset,
  ModelConfig,
  ModelStats,
  FilterOptions,
} from "./types";

function App() {
  // 系统状态
  const [health, setHealth] = useState<string>("unknown");
  const [loading, setLoading] = useState<boolean>(false);

  // 配置状态
  const [datasets] = useState<Dataset[]>([
    { id: "mvtec", name: "MVTec Anomaly Detection", category_count: 15 },
  ]);
  const [models] = useState<ModelConfig[]>([
    {
      id: "openclip",
      name: "OpenCLIP",
      description: "ViT-B-32 模型，适用于通用场景",
      available: true,
    },
    {
      id: "clip",
      name: "CLIP",
      description: "OpenAI CLIP 模型（计划支持）",
      available: false,
    },
    {
      id: "siglip",
      name: "SigLIP",
      description: "Google SigLIP 模型（计划支持）",
      available: false,
    },
  ]);

  // 用户选择
  const [selectedDataset, setSelectedDataset] = useState<string>("");
  const [selectedModel, setSelectedModel] = useState<ModelType>("openclip");
  const [mode, setMode] = useState<SearchMode>("text");
  const [query, setQuery] = useState<string>("");
  const [file, setFile] = useState<File | null>(null);
  const [k, setK] = useState<number>(5);
  const [threshold, setThreshold] = useState<number>(80);
  const [errorMsg, setErrorMsg] = useState<string>("");

  // 结果和统计
  const [results, setResults] = useState<SearchResultItem[]>([]);
  const [filterOptions, setFilterOptions] = useState<FilterOptions>({});
  const [lastFeedbackMsg, setLastFeedbackMsg] = useState<string>("");
  const [searchHistory, setSearchHistory] = useState<number>(() => {
    const saved = localStorage.getItem("rag_search_history");
    return saved ? parseInt(saved, 10) : 0;
  });
  const [modelStats, setModelStats] = useState<ModelStats[]>(() => {
    const saved = localStorage.getItem("rag_model_stats");
    return saved ? JSON.parse(saved) : [];
  });

  // 健康检查
  useEffect(() => {
    (async () => {
      try {
        const resp = await fetch("/health");
        if (!resp.ok) throw new Error();
        const data = await resp.json();
        setHealth(data.status || "unknown");
      } catch {
        setHealth("error");
      }
    })();
  }, []);

  // 持久化统计数据
  useEffect(() => {
    localStorage.setItem("rag_search_history", searchHistory.toString());
  }, [searchHistory]);

  useEffect(() => {
    localStorage.setItem("rag_model_stats", JSON.stringify(modelStats));
  }, [modelStats]);

  // 应用筛选 - 使用 useMemo 优化性能
  const filteredResults = useMemo(() => {
    let filtered = [...results];

    if (filterOptions.category) {
      filtered = filtered.filter(
        (r) => r.metadata?.category === filterOptions.category
      );
    }

    if (filterOptions.type) {
      filtered = filtered.filter((r) => r.metadata?.type === filterOptions.type);
    }

    if (filterOptions.min_similarity !== undefined) {
      filtered = filtered.filter(
        (r) =>
          (r.similarity_score || 0) >= filterOptions.min_similarity! / 100
      );
    }

    return filtered;
  }, [results, filterOptions]);

  // 获取唯一的类别和类型 - 使用 useMemo 优化性能
  const categories = useMemo(
    () =>
      Array.from(
        new Set(results.map((r) => r.metadata?.category).filter(Boolean))
      ),
    [results]
  );

  const types = useMemo(
    () =>
      Array.from(
        new Set(results.map((r) => r.metadata?.type).filter(Boolean))
      ),
    [results]
  );

  // 文本检索
  const handleSearchText = async () => {
    if (!query.trim()) {
      setErrorMsg("⚠️ 请输入查询文本");
      setTimeout(() => setErrorMsg(""), 3000);
      return;
    }
    setLoading(true);
    setLastFeedbackMsg("");
    setErrorMsg("");
    const startTime = Date.now();

    try {
      // TODO: 后端 API 需要支持以下参数：
      // - model: 模型选择 (openclip/clip/siglip)
      // - dataset_id: 数据集过滤
      // - threshold: 相似度阈值（用于 Self-RAG）
      // 当前这些参数会被后端忽略
      const resp = await fetch("/search/text", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query, k }),
      });
      if (!resp.ok) {
        const errorText = await resp.text();
        throw new Error(`HTTP ${resp.status}: ${errorText || "文本检索失败"}`);
      }
      const data = await resp.json();
      const searchTime = Date.now() - startTime;

      setResults(data.results || []);
      setSearchHistory((prev) => prev + 1);
      updateModelStats(selectedModel, data.results || [], searchTime);
    } catch (e) {
      console.error(e);
      const errorMessage = e instanceof Error ? e.message : "未知错误";
      setErrorMsg(`❌ 文本检索失败: ${errorMessage}`);
    } finally {
      setLoading(false);
    }
  };

  // 图像检索
  const handleSearchImage = async () => {
    if (!file) {
      setErrorMsg("⚠️ 请上传图片");
      setTimeout(() => setErrorMsg(""), 3000);
      return;
    }
    setLoading(true);
    setLastFeedbackMsg("");
    setErrorMsg("");
    const startTime = Date.now();

    try {
      // TODO: 后端 API 需要支持以下参数：
      // - model: 模型选择 (openclip/clip/siglip)
      // - dataset_id: 数据集过滤
      // - threshold: 相似度阈值（用于 Self-RAG）
      const form = new FormData();
      form.append("file", file);
      const resp = await fetch(`/search/image?k=${k}`, {
        method: "POST",
        body: form,
      });
      if (!resp.ok) {
        const errorText = await resp.text();
        throw new Error(`HTTP ${resp.status}: ${errorText || "图像检索失败"}`);
      }
      const data = await resp.json();
      const searchTime = Date.now() - startTime;

      setResults(data.results || []);
      setSearchHistory((prev) => prev + 1);
      updateModelStats(selectedModel, data.results || [], searchTime);
    } catch (e) {
      console.error(e);
      const errorMessage = e instanceof Error ? e.message : "未知错误";
      setErrorMsg(`❌ 图像检索失败: ${errorMessage}`);
    } finally {
      setLoading(false);
    }
  };

  // 混合检索
  const handleSearchHybrid = async () => {
    if (!query.trim() && !file) {
      setErrorMsg("⚠️ 请输入查询文本或上传图片");
      setTimeout(() => setErrorMsg(""), 3000);
      return;
    }

    // TODO: 混合检索需要优化：
    // 1. 使用 Promise.all 并行执行文本和图像检索
    // 2. 改进去重逻辑（考虑内容相似度而非仅路径）
    // 3. 实现更智能的结果融合策略（权重、归一化）
    setLoading(true);
    setLastFeedbackMsg("");
    setErrorMsg("");
    const startTime = Date.now();

    try {
      const allResults: SearchResultItem[] = [];

      // 文本检索
      if (query.trim()) {
        const textResp = await fetch("/search/text", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ query, k: Math.ceil(k / 2) }),
        });
        if (textResp.ok) {
          const textData = await textResp.json();
          allResults.push(...(textData.results || []));
        }
      }

      // 图像检索
      if (file) {
        const form = new FormData();
        form.append("file", file);
        const imageResp = await fetch(`/search/image?k=${Math.ceil(k / 2)}`, {
          method: "POST",
          body: form,
        });
        if (imageResp.ok) {
          const imageData = await imageResp.json();
          allResults.push(...(imageData.results || []));
        }
      }

      const searchTime = Date.now() - startTime;

      // 去重并按相似度排序
      const uniqueResults = Array.from(
        new Map(
          allResults.map((r) => [r.metadata?.source || r.page_content, r])
        ).values()
      )
        .sort(
          (a, b) => (b.similarity_score || 0) - (a.similarity_score || 0)
        )
        .slice(0, k);

      setResults(uniqueResults);
      setSearchHistory((prev) => prev + 1);
      updateModelStats(selectedModel, uniqueResults, searchTime);
    } catch (e) {
      console.error(e);
      const errorMessage = e instanceof Error ? e.message : "未知错误";
      setErrorMsg(`❌ 混合检索失败: ${errorMessage}`);
    } finally {
      setLoading(false);
    }
  };

  // 执行检索
  const handleSearch = () => {
    if (mode === "text") {
      handleSearchText();
    } else if (mode === "image") {
      handleSearchImage();
    } else {
      handleSearchHybrid();
    }
  };

  // 反馈机制
  const handleFeedback = async (item: SearchResultItem) => {
    if (!query.trim() && mode !== "image") {
      setErrorMsg("⚠️ 请先填写查询文本（用于写回知识库）");
      setTimeout(() => setErrorMsg(""), 3000);
      return;
    }

    try {
      const resp = await fetch("/feedback", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          query: query || "图像检索反馈",
          chosen: {
            page_content: item.page_content,
            metadata: item.metadata,
          },
        }),
      });
      if (!resp.ok) {
        const errorText = await resp.text();
        throw new Error(`HTTP ${resp.status}: ${errorText || "反馈失败"}`);
      }
      const data = await resp.json();
      setLastFeedbackMsg(
        `✅ 反馈已写回知识库：${data.status || "ok"} - 该样本将用于优化后续检索`
      );
      setTimeout(() => setLastFeedbackMsg(""), 5000);
    } catch (e) {
      console.error(e);
      const errorMessage = e instanceof Error ? e.message : "未知错误";
      setErrorMsg(`❌ 提交反馈失败: ${errorMessage}`);
    }
  };

  // 更新模型统计
  const updateModelStats = (
    model: ModelType,
    results: SearchResultItem[],
    timeMs: number
  ) => {
    setModelStats((prev) => {
      const existing = prev.find((s) => s.model === model);
      if (existing) {
        const newCount = existing.search_count + 1;
        const avgSim =
          results.reduce((sum, r) => sum + (r.similarity_score || 0), 0) /
          results.length;
        return prev.map((s) =>
          s.model === model
            ? {
                ...s,
                avg_similarity:
                  (s.avg_similarity * s.search_count + avgSim) / newCount,
                search_count: newCount,
                avg_time_ms:
                  (s.avg_time_ms * s.search_count + timeMs) / newCount,
              }
            : s
        );
      } else {
        return [
          ...prev,
          {
            model,
            avg_similarity:
              results.reduce((sum, r) => sum + (r.similarity_score || 0), 0) /
              results.length,
            search_count: 1,
            avg_time_ms: timeMs,
          },
        ];
      }
    });
  };

  return (
    <div className="app-container">
      {/* 顶部状态栏 */}
      <header className="app-header">
        <div className="header-content">
          <h1 className="app-title">🔬 工业异常检测 RAG 研究员工作台</h1>
          <div className="health-status">
            <span className="health-label">后端状态:</span>
            <span className={`health-indicator health-${health}`}>
              {health === "ok" ? "✓ 正常" : health === "error" ? "✗ 异常" : "⟳ 检测中"}
            </span>
          </div>
        </div>
      </header>

      {/* 主内容区 */}
      <div className="main-content">
        {/* 左侧配置面板 */}
        <aside className="left-panel">
          <div className="panel-section">
            <h2 className="panel-title">配置选项</h2>
            <DatasetSelector
              datasets={datasets}
              selectedDataset={selectedDataset}
              onDatasetChange={setSelectedDataset}
            />
            <ModelSelector
              models={models}
              selectedModel={selectedModel}
              onModelChange={setSelectedModel}
            />
          </div>

          <SearchPanel
            mode={mode}
            onModeChange={setMode}
            query={query}
            onQueryChange={setQuery}
            file={file}
            onFileChange={setFile}
            k={k}
            onKChange={setK}
            threshold={threshold}
            onThresholdChange={setThreshold}
            loading={loading}
            onSearch={handleSearch}
          />
        </aside>

        {/* 中央结果区 */}
        <main className="center-panel">
          {lastFeedbackMsg && (
            <div className="feedback-message">{lastFeedbackMsg}</div>
          )}

          {errorMsg && <div className="error-message">{errorMsg}</div>}

          {loading && (
            <div className="loading-overlay">
              <div className="loading-spinner"></div>
              <div className="loading-text">检索中，请稍候...</div>
            </div>
          )}

          {/* 结果筛选器 */}
          {results.length > 0 && (
            <div className="filter-bar">
              <select
                value={filterOptions.category || ""}
                onChange={(e) =>
                  setFilterOptions((prev) => ({
                    ...prev,
                    category: e.target.value || undefined,
                  }))
                }
                className="filter-select"
              >
                <option value="">全部类别</option>
                {categories.map((cat) => (
                  <option key={cat} value={cat}>
                    {cat}
                  </option>
                ))}
              </select>

              <select
                value={filterOptions.type || ""}
                onChange={(e) =>
                  setFilterOptions((prev) => ({
                    ...prev,
                    type: e.target.value || undefined,
                  }))
                }
                className="filter-select"
              >
                <option value="">全部类型</option>
                {types.map((type) => (
                  <option key={type} value={type}>
                    {type}
                  </option>
                ))}
              </select>

              {(filterOptions.category || filterOptions.type) && (
                <button
                  onClick={() => setFilterOptions({})}
                  className="filter-clear"
                >
                  清除筛选
                </button>
              )}
            </div>
          )}

          {/* 检索结果 */}
          <div className="results-section">
            <h2 className="section-title">
              检索结果
              {filteredResults.length > 0 && (
                <span className="result-count">
                  ({filteredResults.length} 条)
                </span>
              )}
            </h2>

            {filteredResults.length === 0 ? (
              <div className="empty-state">
                {results.length === 0
                  ? "暂无结果，请配置检索参数并开始检索"
                  : "筛选后无结果，请调整筛选条件"}
              </div>
            ) : (
              <div className="results-grid">
                {filteredResults.map((result, idx) => (
                  <ResultCard
                    key={idx}
                    result={result}
                    index={idx}
                    onFeedback={handleFeedback}
                  />
                ))}
              </div>
            )}
          </div>
        </main>

        {/* 右侧统计面板 */}
        <aside className="right-panel">
          <StatsPanel
            modelStats={modelStats}
            currentResults={filteredResults}
            searchHistory={searchHistory}
          />
        </aside>
      </div>
    </div>
  );
}

export default App;
