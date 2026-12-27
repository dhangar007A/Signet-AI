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
export type State = { agents: Agent[]; events: Entry[]; running: boolean };
export async function api<T>(path: string, post = false): Promise<T> {
  const response = await fetch("/api/" + path, {
    method: post ? "POST" : "GET",
  });
  if (!response.ok)
    throw Error((await response.json()).detail || response.statusText);
  return response.json();
}
