import { ModelStats, SearchResultItem } from "../types";

interface StatsPanelProps {
  modelStats: ModelStats[];
  currentResults: SearchResultItem[];
  searchHistory: number;
}

export default function StatsPanel({
  modelStats,
  currentResults,
  searchHistory,
}: StatsPanelProps) {
  // 计算当前结果的平均相似度
  const avgSimilarity =
    currentResults.length > 0
      ? currentResults.reduce(
          (sum, r) => sum + (r.similarity_score || 0),
          0
        ) / currentResults.length
      : 0;

  // 按类别统计
  const categoryStats = currentResults.reduce((acc, r) => {
    const category = r.metadata?.category || "未知";
    acc[category] = (acc[category] || 0) + 1;
    return acc;
  }, {} as Record<string, number>);

  // 按类型统计
  const typeStats = currentResults.reduce((acc, r) => {
    const type = r.metadata?.type || "未知";
    acc[type] = (acc[type] || 0) + 1;
    return acc;
  }, {} as Record<string, number>);

  return (
    <div className="stats-panel">
      <h2 className="panel-title">统计信息</h2>

      {/* 当前检索统计 */}
      <div className="stats-section">
        <h3 className="stats-subtitle">当前检索</h3>
        <div className="stat-item">
          <span className="stat-label">结果数量:</span>
          <span className="stat-value">{currentResults.length}</span>
        </div>
        <div className="stat-item">
          <span className="stat-label">平均相似度:</span>
          <span className="stat-value">
            {(avgSimilarity * 100).toFixed(1)}%
          </span>
        </div>
        <div className="stat-item">
          <span className="stat-label">历史检索次数:</span>
          <span className="stat-value">{searchHistory}</span>
        </div>
      </div>

      {/* 类别分布 */}
      {Object.keys(categoryStats).length > 0 && (
        <div className="stats-section">
          <h3 className="stats-subtitle">类别分布</h3>
          <div className="stats-list">
            {Object.entries(categoryStats).map(([category, count]) => (
              <div key={category} className="stats-list-item">
                <span className="stats-list-label">{category}</span>
                <span className="stats-list-value">{count}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* 类型分布 */}
      {Object.keys(typeStats).length > 0 && (
        <div className="stats-section">
          <h3 className="stats-subtitle">类型分布</h3>
          <div className="stats-list">
            {Object.entries(typeStats).map(([type, count]) => (
              <div key={type} className="stats-list-item">
                <span className="stats-list-label">{type}</span>
                <span className="stats-list-value">{count}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* 模型性能对比 */}
      {modelStats.length > 0 && (
        <div className="stats-section">
          <h3 className="stats-subtitle">模型性能对比</h3>
          <div className="model-stats">
            {modelStats.map((stat) => (
              <div key={stat.model} className="model-stat-card">
                <div className="model-stat-name">{stat.model.toUpperCase()}</div>
                <div className="model-stat-item">
                  <span>平均相似度:</span>
                  <span>{(stat.avg_similarity * 100).toFixed(1)}%</span>
                </div>
                <div className="model-stat-item">
                  <span>检索次数:</span>
                  <span>{stat.search_count}</span>
                </div>
                <div className="model-stat-item">
                  <span>平均耗时:</span>
                  <span>{stat.avg_time_ms.toFixed(0)}ms</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
