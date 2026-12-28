export type Agent = {
  agent_id: string;
  name: string;
  status: string;
  owner_id: string;
  description: string;
  trust: number;
  history: number[];
  capabilities: { tag: string }[];
  allowed_permissions: string[];
  is_seed_anchor: boolean;
};
export type Entry = {
  id: number;
  timestamp: number;
  kind: string;
  data: Record<string, any>;
  event_hash: string;
};
export type State = {
  agents: Agent[];
  events: Entry[];
  running: boolean;
  registry?: string;
  temporary?: boolean;
};
export type Brief = { topic: string; passages: Record<string, string> };
export type Packet = {
  task_id: string;
  brief: Brief;
  coordinator: string;
  quiz: {
    questions: {
      prompt: string;
      options: string[];
      answer: number;
      explanation: string;
      bloom: string;
      source_quote_id: string;
    }[];
  };
};
let operatorToken = "";
export function authenticate(token: string) {
  operatorToken = token;
}
export class AuthRequired extends Error {}
export async function api<T>(
  path: string,
  post = false,
  body?: unknown,
): Promise<T> {
  const response = await fetch("/api/" + path, {
    method: post ? "POST" : "GET",
    headers: {
      ...(body ? { "Content-Type": "application/json" } : {}),
      ...(operatorToken ? { Authorization: "Bearer " + operatorToken } : {}),
    },
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!response.ok) {
    if (response.status === 401)
      throw new AuthRequired("Operator sign-in required");
    const detail = (await response.json()).detail;
    throw Error(
      Array.isArray(detail) ? detail[0].msg : detail || response.statusText,
    );
  }
  return response.json();
}
