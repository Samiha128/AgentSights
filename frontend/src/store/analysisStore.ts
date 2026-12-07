import { create } from "zustand";

export type SummarizationModel = "gpt4" | "local";

export interface AnalysisFile {
  file: File;
  name: string;
  size: number;
}

interface AnalysisState {
  files: AnalysisFile[];
  summarizationModel: SummarizationModel;
  setFiles: (files: AnalysisFile[]) => void;
  setSummarizationModel: (model: SummarizationModel) => void;
  clearFiles: () => void;
}

export const useAnalysisStore = create<AnalysisState>()((set) => ({
  files: [],
  summarizationModel: "gpt4",
  setFiles: (files) => set({ files }),
  setSummarizationModel: (summarizationModel) => set({ summarizationModel }),
  clearFiles: () => set({ files: [] }),
}));
