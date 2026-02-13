import { SearchResultItem } from "../types";

interface ResultCardProps {
  result: SearchResultItem;
  index: number;
  onFeedback: (result: SearchResultItem) => void;
}

export default function ResultCard({
  result,
  index,
  onFeedback,
}: ResultCardProps) {
  const { page_content, metadata, similarity_score } = result;

  // 处理相似度分数可能未定义的情况
  const hasSimilarityScore = similarity_score !== undefined && similarity_score !== null;

  return (
    <div className="result-card">
      <div className="result-header">
        <span className="result-index">#{index + 1}</span>
        {hasSimilarityScore ? (
          <span className="similarity-badge">
            相似度: {(similarity_score * 100).toFixed(1)}%
          </span>
        ) : (
          <span className="similarity-badge similarity-unknown">
            相似度: 未知
          </span>
        )}
      </div>

      <div className="result-meta">
        <span className="meta-item">
          <strong>类别:</strong> {metadata?.category || "未知"}
        </span>
        <span className="meta-item">
          <strong>类型:</strong> {metadata?.type || "未知"}
        </span>
        {metadata?.split && (
          <span className="meta-item">
            <strong>数据集:</strong> {metadata.split}
          </span>
        )}
      </div>

      <div className="result-content">
        <div className="content-label">内容:</div>
        <div className="content-text">{page_content}</div>
      </div>

      {metadata?.source && (
        <div className="result-source">
          <strong>来源:</strong> {metadata.source}
        </div>
      )}

      <div className="result-actions">
        <button
          onClick={() => onFeedback(result)}
          className="feedback-button"
          title="标记为优秀结果并写回知识库"
        >
          ⭐ 标记为优秀结果
        </button>
      </div>
    </div>
  );
}
