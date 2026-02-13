// 类型定义文件

export type SearchMode = "text" | "image" | "hybrid";

export type ModelType = "openclip" | "clip" | "siglip";

export type SearchResultMetadata = {
  source?: string;
  category?: string;
  split?: string;
  type?: string;
  filename?: string;
};

export type SearchResultItem = {
  page_content: string;
  metadata: SearchResultMetadata;
  similarity_score?: number;
};

export type Dataset = {
  id: string;
  name: string;
  description?: string;
  category_count?: number;
};

export type ModelConfig = {
  id: ModelType;
  name: string;
  description: string;
  available: boolean;
};

export type SearchRequest = {
  query?: string;
  file?: File;
  k: number;
  threshold?: number;
  dataset_id?: string;
  model: ModelType;
  mode: SearchMode;
};

export type SearchResponse = {
  results: SearchResultItem[];
  model_used: string;
  search_time_ms: number;
  total_results: number;
};

export type FeedbackRequest = {
  query: string;
  chosen: SearchResultItem;
  model: ModelType;
  dataset_id?: string;
};

export type ModelStats = {
  model: ModelType;
  avg_similarity: number;
  search_count: number;
  avg_time_ms: number;
};

export type FilterOptions = {
  category?: string;
  type?: string;
  min_similarity?: number;
};

