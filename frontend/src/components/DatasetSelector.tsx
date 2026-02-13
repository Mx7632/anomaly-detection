import { Dataset } from "../types";

interface DatasetSelectorProps {
  datasets: Dataset[];
  selectedDataset: string;
  onDatasetChange: (datasetId: string) => void;
}

export default function DatasetSelector({
  datasets,
  selectedDataset,
  onDatasetChange,
}: DatasetSelectorProps) {
  return (
    <div className="selector-group">
      <label className="selector-label">
        <span className="label-text">数据集</span>
        <select
          value={selectedDataset}
          onChange={(e) => onDatasetChange(e.target.value)}
          className="selector-input"
        >
          <option value="">全部数据集</option>
          {datasets.map((ds) => (
            <option key={ds.id} value={ds.id}>
              {ds.name}
              {ds.category_count && ` (${ds.category_count} 类别)`}
            </option>
          ))}
        </select>
      </label>
      {selectedDataset && (
        <div className="selector-info">
          {datasets.find((d) => d.id === selectedDataset)?.description}
        </div>
      )}
    </div>
  );
}
