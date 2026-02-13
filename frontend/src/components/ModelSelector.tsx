import { ModelConfig, ModelType } from "../types";

interface ModelSelectorProps {
  models: ModelConfig[];
  selectedModel: ModelType;
  onModelChange: (model: ModelType) => void;
}

export default function ModelSelector({
  models,
  selectedModel,
  onModelChange,
}: ModelSelectorProps) {
  return (
    <div className="selector-group">
      <label className="selector-label">
        <span className="label-text">嵌入模型</span>
        <select
          value={selectedModel}
          onChange={(e) => onModelChange(e.target.value as ModelType)}
          className="selector-input"
        >
          {models.map((model) => (
            <option key={model.id} value={model.id} disabled={!model.available}>
              {model.name} {!model.available && "(不可用)"}
            </option>
          ))}
        </select>
      </label>
      <div className="selector-info">
        {models.find((m) => m.id === selectedModel)?.description}
      </div>
    </div>
  );
}
