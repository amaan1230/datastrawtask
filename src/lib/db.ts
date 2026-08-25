import fs from 'fs/promises';
import path from 'path';

export interface LogEntry {
  id: string;
  timestamp: string;
  brand: string;
  customerName: string;
  customerMessage: string;
  retrievedContext: string;
  aiResponse: string;
  agentEditedResponse?: string;
  finalResponse?: string;
  status: 'pending' | 'edited' | 'approved';
}

const DB_PATH = path.join(process.cwd(), 'src', 'data', 'logs.json');

async function ensureDirectoryExistence(filePath: string) {
  const dirname = path.dirname(filePath);
  try {
    await fs.mkdir(dirname, { recursive: true });
  } catch (err: any) {
    if (err.code !== 'EEXIST') throw err;
  }
}

export async function readLogs(): Promise<LogEntry[]> {
  try {
    await ensureDirectoryExistence(DB_PATH);
    const fileContent = await fs.readFile(DB_PATH, 'utf-8');
    return JSON.parse(fileContent);
  } catch (error: any) {
    if (error.code === 'ENOENT') {
      // Create empty db file if it doesn't exist
      await fs.writeFile(DB_PATH, JSON.stringify([], null, 2));
      return [];
    }
    console.error('Error reading logs database:', error);
    return [];
  }
}

export async function writeLogs(logs: LogEntry[]): Promise<boolean> {
  try {
    await ensureDirectoryExistence(DB_PATH);
    await fs.writeFile(DB_PATH, JSON.stringify(logs, null, 2), 'utf-8');
    return true;
  } catch (error) {
    console.error('Error writing to logs database:', error);
    return false;
  }
}

export async function addLog(entry: Omit<LogEntry, 'id' | 'timestamp' | 'status'>): Promise<LogEntry> {
  const logs = await readLogs();
  const newEntry: LogEntry = {
    ...entry,
    id: `log_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`,
    timestamp: new Date().toISOString(),
    status: 'pending',
  };
  logs.unshift(newEntry); // Prepend so new items appear first
  await writeLogs(logs);
  return newEntry;
}

export async function updateLog(
  id: string,
  updates: Partial<Pick<LogEntry, 'agentEditedResponse' | 'finalResponse' | 'status'>>
): Promise<LogEntry | null> {
  const logs = await readLogs();
  const index = logs.findIndex((log) => log.id === id);
  if (index === -1) return null;

  logs[index] = {
    ...logs[index],
    ...updates,
  };
  await writeLogs(logs);
  return logs[index];
}
