export interface CircuitGuardResult {
  result: { findings: Array<{ code: string; refs: string[] }> };
  highlighted_refs: string[];
  payload: Record<string, unknown>;
}

export interface EdaAdapter {
  getCurrentDocument(): Promise<Record<string, unknown>>;
  highlightDesignators?(refs: string[]): Promise<void>;
  selection?: { select(refs: string[]): Promise<void> };
}

export function serializeDocument(document: Record<string, unknown>): Record<string, unknown>;
export function reviewCurrentDesign(adapter: EdaAdapter, options?: { endpoint?: string }): Promise<CircuitGuardResult>;
