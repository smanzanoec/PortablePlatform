import { useEffect, useState } from 'react';
import {
  Alert, Badge, Button, Card, Container, Grid, Group, Select, SimpleGrid, Stack, Switch, Text, TextInput, Title,
} from '@mantine/core';
import { useNavigate } from 'react-router-dom';
import useSWR from 'swr';
import { api, fetcher, Recipe } from '../../api/client';
import LiveSensorPanel from '../../components/LiveSensorPanel';
import LogOutput from '../../components/LogOutput';
import { useLogSocket } from '../../hooks/useLogSocket';
import { useSensorSeries } from '../../hooks/useSensorSeries';
import { notifyError } from '../../utils/notify';

// Command definitions with their arguments. Keep in sync with
// XDL_COMMANDS in backend/device_commands.py.
const COMMAND_DEFS: Record<string, string[]> = {
  add: ['vessel', 'reagent', 'volume', 'speed'],
  transfer: ['from_vessel', 'to_vessel', 'volume', 'speed'],
  separate: ['from_vessel', 'to_vessel', 'separation_vessel', 'product_phase', 'solvent', 'solvent_volume'],
  stir: ['vessel', 'time', 'speed'],
  heat: ['vessel', 'temp', 'time', 'stir_speed'],
  clean: ['vessel', 'solvent', 'volume', 'repeats'],
};

const XDLController = () => {
  const navigate = useNavigate();
  const { data: recipes } = useSWR<Recipe[]>('/recipes', fetcher);

  const [selectedJson, setSelectedJson] = useState<string | null>(null);
  const [expName, setExpName] = useState(`XDL-Interactive-${Math.floor(Date.now() / 1000)}`);
  const [simulation, setSimulation] = useState(true);
  const [isInitLoading, setIsInitLoading] = useState(false);
  const [autoScroll, setAutoScroll] = useState(true);
  // Persistent args for all commands: { command_name: { arg_name: value } }
  const [persistentArgs, setPersistentArgs] = useState<Record<string, Record<string, string>>>({});

  const { data: status, error: statusError } = useSWR<{ active: boolean; experiment_name: string | null }>(
    '/xdl/status',
    fetcher,
    { refreshInterval: 1000 }
  );
  const isActive = !!status?.active;
  const apiConnected = status ? !statusError : statusError ? false : null;

  const sensors = useSensorSeries();
  const log = useLogSocket('/ws/xdl/logs', { onMessage: sensors.ingest });

  useEffect(() => {
    if (status?.active && status.experiment_name && !expName) setExpName(status.experiment_name);
  }, [status, expName]);

  useEffect(() => {
    if (!isActive) sensors.reset();
    // eslint-disable-next-line react-hooks/exhaustive-deps -- reset when the session ends
  }, [isActive]);

  const possibleJsons = Array.from(new Set(recipes?.map((r) => r.json_file) || [])).sort();

  const handleInit = async () => {
    if (!selectedJson || !expName) return;
    // If several recipes share this JSON file name, the first one is used.
    const recipe = recipes?.find((r) => r.json_file === selectedJson);
    if (!recipe) {
      notifyError('Could not find a recipe for this JSON file.');
      return;
    }
    const fullJsonPath = `${recipe.directory}/${recipe.json_file}`;
    setIsInitLoading(true);
    log.append(`> Init request: ${fullJsonPath} | simulation=${simulation} | experiment=${expName}\n`);
    try {
      await api.xdlInit(fullJsonPath, expName, simulation);
      log.append(`> Initialization completed for ${expName}.\n`);
    } catch (e) {
      notifyError('Failed to initialize', e);
      log.append(`> Init error\n`);
    } finally {
      setIsInitLoading(false);
    }
  };

  const handleExecute = async (command: string) => {
    log.append(`> Executing ${command}...\n`);
    try {
      await api.xdlExecute(command, persistentArgs[command] || {});
    } catch (e) {
      notifyError(`${command} failed`, e);
    }
  };

  const handleShutdown = async () => {
    try {
      await api.xdlShutdown();
      log.append('> Shutdown requested.\n');
      setExpName('');
    } catch (e) {
      notifyError('Shutdown failed', e);
    }
  };

  const updateArgs = (command: string, arg: string, value: string) =>
    setPersistentArgs((prev) => ({ ...prev, [command]: { ...(prev[command] || {}), [arg]: value } }));

  return (
    <Container size="xl" py="xl">
      <Group justify="space-between" mb="lg">
        <Title order={2}>XDL Controller</Title>
        <Button variant="outline" onClick={() => navigate('/operations')}>Back to Operations</Button>
      </Group>

      <Grid>
        {/* Left Column: Config, Sensors, Logs */}
        <Grid.Col span={4}>
          <Stack>
            <Card withBorder shadow="sm">
              <Title order={4} mb="md">Session Configuration</Title>
              <Group gap="xs" mb="sm">
                <Badge color={apiConnected ? 'green' : 'red'}>API {apiConnected ? 'Connected' : 'Disconnected'}</Badge>
                <Badge color={log.connected ? 'green' : 'red'}>Logs WS {log.connected ? 'Connected' : 'Disconnected'}</Badge>
              </Group>
              {isActive ? (
                <Alert color="green" title="Active Session">
                  Controller is active for experiment: <strong>{expName}</strong>
                  <Button color="red" size="xs" mt="sm" onClick={handleShutdown}>Shutdown Session</Button>
                </Alert>
              ) : (
                <Stack gap="sm">
                  <Select
                    label="Graph JSON"
                    data={possibleJsons}
                    value={selectedJson}
                    onChange={setSelectedJson}
                    searchable
                    placeholder="Search available graph files"
                  />
                  <TextInput
                    label="Experiment Name"
                    value={expName}
                    onChange={(e) => setExpName(e.target.value)}
                    placeholder={`XDL-Interactive-${Math.floor(Date.now() / 1000)}`}
                  />
                  <Switch label="Simulation Mode" checked={simulation} onChange={(e) => setSimulation(e.currentTarget.checked)} />
                  <Button onClick={handleInit} disabled={!selectedJson || !expName || isInitLoading} loading={isInitLoading}>
                    Initialize Platform
                  </Button>
                </Stack>
              )}
            </Card>

            <Card withBorder shadow="sm">
              <Title order={4} mb="xs">Live Sensor Data</Title>
              <LiveSensorPanel
                sensors={sensors}
                disabled={!isActive}
                emptyText={isActive ? 'No sensors selected.' : 'Sensors inactive.'}
              />
            </Card>

            <Card withBorder shadow="sm" h={400}>
              <Group justify="space-between" mb="xs">
                <Title order={4}>Execution Log</Title>
                <Group>
                  <Switch size="xs" label="Auto-scroll" checked={autoScroll} onChange={(e) => setAutoScroll(e.currentTarget.checked)} />
                  <Button size="xs" variant="default" onClick={log.clear}>Clear</Button>
                </Group>
              </Group>
              <LogOutput text={log.logs} autoScroll={autoScroll} />
            </Card>
          </Stack>
        </Grid.Col>

        {/* Right Column: Commands */}
        <Grid.Col span={8}>
          <Card withBorder shadow="sm" h="100%">
            <Title order={4} mb="md">Commands</Title>
            <SimpleGrid
              cols={2}
              spacing="md"
              verticalSpacing="md"
              style={{ opacity: isActive ? 1 : 0.5, pointerEvents: isActive ? 'auto' : 'none' }}
            >
              {Object.keys(COMMAND_DEFS).map((cmd) => (
                <Card
                  key={cmd}
                  withBorder
                  padding="md"
                  radius="md"
                  shadow="xs"
                  style={{ display: 'flex', flexDirection: 'column', justifyContent: 'space-between' }}
                >
                  <Stack gap="xs" style={{ flex: 1 }}>
                    <Text fw={600} ta="center" size="sm" tt="capitalize">{cmd}</Text>
                    <Stack gap={4} mt="xs">
                      {COMMAND_DEFS[cmd].map((arg) => (
                        <TextInput
                          key={arg}
                          placeholder={arg}
                          size="xs"
                          value={persistentArgs[cmd]?.[arg] || ''}
                          onChange={(e) => updateArgs(cmd, arg, e.target.value)}
                          disabled={!isActive}
                        />
                      ))}
                    </Stack>
                  </Stack>
                  <Button fullWidth size="xs" mt="md" variant="light" onClick={() => handleExecute(cmd)} disabled={!isActive}>
                    Execute
                  </Button>
                </Card>
              ))}
            </SimpleGrid>
            {!isActive && (
              <Text c="dimmed" ta="center" mt="md" size="sm">Initialize a session to enable these commands.</Text>
            )}
          </Card>
        </Grid.Col>
      </Grid>
    </Container>
  );
};

export default XDLController;
