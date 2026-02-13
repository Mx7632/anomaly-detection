import { useState } from "react";
import type { SearchMode } from "../types";

interface SearchPanelProps {
  mode: SearchMode;
  onModeChange: (mode: SearchMode) => void;
  query: string;
  onQueryChange: (query: string) => void;
  file: File | null;
  onFileChange: (file: File | null) => void;
  k: number;
  onKChange: (k: number) => void;
  threshold: number;
  onThresholdChange: (threshold: number) => void;
  loading: boolean;
  onSearch: () => void;
}

export default function SearchPanel({
  mode,
  onModeChange,
  query,
  onQueryChange,
  file,
  onFileChange,
  k,
  onKChange,
  threshold,
  onThresholdChange,
  loading,
  onSearch,
}: SearchPanelProps) {
  const [fileName, setFileName] = useState<string>("");

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const selectedFile = e.target.files?.[0] ?? null;
    onFileChange(selectedFile);
    setFileName(selectedFile?.name || "");
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    onSearch();
  };

  return (
    <div className="search-panel">
      <h2 className="panel-title">检索配置</h2>

      {/* 检索模式 */}
      <div className="mode-selector" role="radiogroup" aria-label="检索模式选择">
        <label className="mode-option">
          <input
            type="radio"
            name="search-mode"
            checked={mode === "text"}
            onChange={() => onModeChange("text")}
            aria-label="文本检索模式"
          />
          <span>文本检索</span>
        </label>
        <label className="mode-option">
          <input
            type="radio"
            name="search-mode"
            checked={mode === "image"}
            onChange={() => onModeChange("image")}
            aria-label="图像检索模式"
          />
          <span>图像检索</span>
        </label>
        <label className="mode-option">
          <input
            type="radio"
            name="search-mode"
            checked={mode === "hybrid"}
            onChange={() => onModeChange("hybrid")}
            aria-label="混合检索模式"
          />
          <span>混合检索</span>
        </label>
      </div>

      {/* 检索表单 */}
      <form onSubmit={handleSubmit} className="search-form">
        {/* 文本输入 */}
        {(mode === "text" || mode === "hybrid") && (
          <div className="form-group">
            <label className="form-label">查询文本</label>
            <textarea
              rows={3}
              value={query}
              onChange={(e) => onQueryChange(e.target.value)}
              placeholder="例如：风机轴承温度骤升导致停机"
              className="form-textarea"
            />
          </div>
        )}

        {/* 图像上传 */}
        {(mode === "image" || mode === "hybrid") && (
          <div className="form-group">
            <label className="form-label">上传图片</label>
            <div className="file-input-wrapper">
              <input
                type="file"
                accept="image/*"
                onChange={handleFileChange}
                className="file-input"
                id="file-upload"
              />
              <label htmlFor="file-upload" className="file-label">
                {fileName || "选择图片文件"}
              </label>
            </div>
          </div>
        )}

        {/* Top-k 配置 */}
        <div className="form-group">
          <label className="form-label" id="topk-label">
            返回结果数 (Top-k): <strong>{k}</strong>
          </label>
          <input
            type="range"
            min={1}
            max={20}
            value={k}
            onChange={(e) => onKChange(parseInt(e.target.value, 10))}
            className="form-range"
            aria-labelledby="topk-label"
            aria-valuemin={1}
            aria-valuemax={20}
            aria-valuenow={k}
            aria-valuetext={`返回 ${k} 条结果`}
          />
        </div>

        {/* 相似度阈值 */}
        <div className="form-group">
          <label className="form-label" id="threshold-label">
            相似度阈值: <strong>{threshold}%</strong>
          </label>
          <input
            type="range"
            min={0}
            max={100}
            value={threshold}
            onChange={(e) => onThresholdChange(parseInt(e.target.value, 10))}
            className="form-range"
            aria-labelledby="threshold-label"
            aria-valuemin={0}
            aria-valuemax={100}
            aria-valuenow={threshold}
            aria-valuetext={`相似度阈值 ${threshold}%`}
          />
          <div className="threshold-hint">
            低于此阈值将触发 Self-RAG 深度检索
          </div>
        </div>

        {/* 提交按钮 */}
        <button type="submit" disabled={loading} className="search-button">
          {loading ? "检索中..." : "开始检索"}
        </button>
      </form>
    </div>
  );
}
