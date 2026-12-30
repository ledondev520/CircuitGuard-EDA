export interface CircuitGuardResult {
  result: { findings: Array<{ code: string; refs: string[]; calculation?: Record<string, unknown> }> };
  highlighted_refs: string[];
  payload: Record<string, unknown>;
}

export interface EdaAdapter {
  getCurrentDocument(): Promise<Record<string, unknown>>;
  highlightDesignators?(refs: string[]): Promise<void>;
  selection?: { select(refs: string[]): Promise<void> };
}

export function assertLoopbackEndpoint(endpoint: string): string;
export function positionOf(row: Record<string, unknown>): { x: number; y: number; side: "Top" | "Bottom"; rotation: number } | null;
export function serializeDocument(document: Record<string, unknown>): Record<string, unknown>;
export function reviewCurrentDesign(adapter: EdaAdapter, options?: { endpoint?: string; transport?: "http" | "mcp"; fetch?: typeof fetch }): Promise<CircuitGuardResult>;
