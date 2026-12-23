const STATUS_COLORS: Record<string, string> = {
  Running: 'blue',
  Completed: 'green',
  Failed: 'red',
  Stopped: 'orange',
  Interrupted: 'gray',
};

export const statusColor = (status: string): string => STATUS_COLORS[status] ?? 'blue';
