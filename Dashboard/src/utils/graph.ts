import type { GraphDevice } from '../api/client';

interface RawNode {
  name?: string;
  id?: string;
  class?: string;
  connection_mode?: string;
  address?: string;
  port?: number;
  switch_address?: number;
  syringe_size?: number;
  channel?: number;
}

/** Hardware nodes (those with a connection_mode) of the given classes. */
export const devicesFromGraph = (graph: unknown, types: string[]): GraphDevice[] => {
  const nodes = (graph as { nodes?: RawNode[] })?.nodes;
  if (!Array.isArray(nodes)) return [];
  return nodes
    .filter((n) => n && 'connection_mode' in n && types.includes(n.class ?? ''))
    .map((n) => ({
      name: n.name || n.id || 'Unknown',
      type: n.class ?? '',
      connection_mode: n.connection_mode,
      address: n.address,
      port: n.port,
      switch_address: n.switch_address,
      syringe_size: n.syringe_size,
      channel: n.channel,
    }));
};

/** Read a user-selected JSON file. */
export const readJsonFile = (file: File): Promise<unknown> =>
  new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => {
      try {
        resolve(JSON.parse(String(reader.result)));
      } catch (e) {
        reject(e);
      }
    };
    reader.onerror = () => reject(reader.error);
    reader.readAsText(file);
  });
