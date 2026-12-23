import axios from 'axios';

// Relative by default: the Vite dev server (vite.config.ts) and nginx
// (nginx/default.conf.template) both forward /api to the backend, so the
// dashboard works from any machine that can reach it. Set VITE_API_URL at
// build time to talk to a backend somewhere else.
export const API_URL: string = import.meta.env.VITE_API_URL ?? '/api';

/** WebSocket URL for a backend path, e.g. wsUrl('/ws/logs'). */
export const wsUrl = (path: string): string => {
  const base = new URL(API_URL, window.location.href);
  base.protocol = base.protocol === 'https:' ? 'wss:' : 'ws:';
  return `${base.toString().replace(/\/$/, '')}${path}`;
};

export const client = axios.create({
  baseURL: API_URL,
  timeout: 30000,
});

export const fetcher = (url: string) => client.get(url).then((res) => res.data);

/** Human-readable message from an API or network error. */
export const errorMessage = (e: unknown): string => {
  if (axios.isAxiosError(e)) {
    const detail = e.response?.data?.detail;
    if (typeof detail === 'string') return detail;
    if (detail) return JSON.stringify(detail);
    return e.message;
  }
  return e instanceof Error ? e.message : String(e);
};

export type ExperimentStatus = 'Running' | 'Completed' | 'Failed' | 'Stopped' | 'Interrupted';

export interface Experiment {
  id: number;
  name: string;
  start_time: number;
  end_time?: number | null;
  project_path: string;
  status: ExperimentStatus | string;
  log_path: string;
}

export interface ExperimentFile {
  id: number;
  experiment_id: number;
  file_type: string;
  file_path: string;
}

export interface Recipe {
  id: number;
  directory: string;
  xdl_file: string;
  json_file: string;
  name: string;
}

export interface SuppressedRecipe {
  id: number;
  directory: string;
  xdl_file: string;
  json_file: string;
}

export interface XdlStep {
  type: string;
  details: Record<string, string>;
  text: string;
}

export interface GraphNode {
  id: string;
  name?: string;
  label?: string;
  type?: string;
  class?: string;
  x: number;
  y: number;
  internalId?: number;
  [key: string]: unknown;
}

export interface GraphLink {
  source: string;
  target: string;
  port?: string;
  sourceInternal?: number;
  targetInternal?: number;
  [key: string]: unknown;
}

export interface Graph {
  nodes: GraphNode[];
  links: GraphLink[];
  [key: string]: unknown;
}

export interface Device {
  name: string;
  type: string;
  connected: boolean;
  simulation?: boolean | null;
}

export interface GraphDevice {
  name: string;
  type: string;
  connection_mode?: string;
  address?: string;
  port?: number;
  switch_address?: number;
  syringe_size?: number;
  channel?: number;
}

export type CommandArgs = Record<string, unknown>;

export interface GenerateStep {
  type: string;
  params: Record<string, unknown>;
}

export interface GenerateReagent {
  name: string;
  max_volume?: number;
}

export const api = {
  getExperiments: () => client.get<Experiment[]>('/experiments'),
  getExperiment: (id: string) => client.get<Experiment>(`/experiments/${id}`),
  getExperimentFiles: (id: string) => client.get<ExperimentFile[]>(`/experiments/${id}/files`),
  rescanExperimentFiles: (id: string | number) => client.post(`/experiments/${id}/rescan`),
  deleteExperiment: (id: string | number) => client.delete(`/experiments/${id}`),

  // Recipe Management
  deleteRecipe: (id: number, delete_files?: boolean) =>
    client.delete(`/recipes/${id}`, { params: { delete_files: !!delete_files } }),
  suppressRecipe: (directory: string, xdl_file: string, json_file: string) =>
    client.post('/recipes/suppress', null, { params: { directory, xdl_file, json_file } }),
  unsuppressRecipe: (directory: string, xdl_file: string, json_file: string) =>
    client.post('/recipes/unsuppress', null, { params: { directory, xdl_file, json_file } }),
  getSuppressedRecipes: () => client.get<SuppressedRecipe[]>('/recipes/suppressed'),

  clearRunnerLogs: () => client.post('/logs/clear'),
  // eslint-disable-next-line @typescript-eslint/no-explicit-any -- shape depends on the file type
  getFileContent: (path: string) => client.get<any>('/file_content', { params: { path } }),
  getRecipes: () => client.get<Recipe[]>('/recipes'),
  scan: () => client.post('/scan'),
  runExperiment: (xdl_path: string, json_path: string, experiment_name: string, simulation?: boolean) =>
    client.post<{ status: string; name: string; experiment_id: number }>('/run', {
      xdl_path,
      json_path,
      experiment_name,
      simulation,
    }),
  stopExperiment: () => client.post('/stop'),
  sendInput: (text: string) => client.post('/input', null, { params: { text } }),
  getStatus: () =>
    client.get<{ running: boolean; current_experiment: string | null; xdl_active: boolean }>('/status'),

  // XDL Controller
  xdlInit: (graph_file: string, experiment_name: string, simulation?: boolean) =>
    client.post('/xdl/init', { graph_file, experiment_name, simulation }),
  xdlExecute: (command: string, args: CommandArgs) => client.post('/xdl/execute', { command, args }),
  xdlShutdown: () => client.post('/xdl/shutdown'),
  xdlStatus: () => client.get<{ active: boolean; experiment_name: string | null }>('/xdl/status'),
  xdlParse: (file_path: string) => client.post<{ steps: XdlStep[] }>('/xdl/parse', { file_path }),

  // Experiment Generation
  generateExperiment: (name: string, steps: GenerateStep[], reagents: GenerateReagent[]) =>
    client.post<{ status: string; xdl_path: string; json_path: string; message: string }>('/generate', {
      name,
      steps,
      reagents,
    }),

  // Graph Editing
  saveGraph: (file_path: string, content: Graph) => client.post('/graph/save', { file_path, content }),
  saveFile: (file_path: string, content: string) => client.post('/file/save', { file_path, content }),

  // Serial Labware
  serialCreateDevice: (device_type: string, name: string, args: CommandArgs) =>
    client.post('/serial/device/create', { device_type, name, args }),
  serialExecute: (device_name: string, command: string, args: CommandArgs) =>
    client.post<{ status: string; result: unknown }>('/serial/device/execute', { device_name, command, args }),
  serialDisconnect: (device_name: string) => client.post('/serial/device/disconnect', { device_name }),
  serialGetDevices: () => client.get<Device[]>('/serial/devices'),

  // Chemputer API
  chemCreateDevice: (device_type: string, name: string, args: CommandArgs) =>
    client.post('/chemputer/device/create', { device_type, name, args }),
  chemExecute: (device_name: string, command: string, args: CommandArgs) =>
    client.post<{ status: string; result: unknown }>('/chemputer/device/execute', { device_name, command, args }),
  chemDisconnect: (device_name: string) => client.post('/chemputer/device/disconnect', { device_name }),
  chemGetDevices: () => client.get<Device[]>('/chemputer/devices'),

  // Graph Import
  extractDevicesFromGraph: (file_path: string) =>
    client.post<{ devices: GraphDevice[] }>('/graph/extract_devices', { file_path }),
};
