import { useEffect, useRef, useState } from 'react';
import {
  Alert, Badge, Button, Card, Container, Grid, Group, Modal, Select, Stack, Switch, Text, Textarea, TextInput, Timeline, Title,
} from '@mantine/core';
import { useDisclosure } from '@mantine/hooks';
import { IconActivity, IconDeviceFloppy, IconEye, IconFlask, IconList } from '@tabler/icons-react';
import { useNavigate } from 'react-router-dom';
import useSWR from 'swr';
import { api, fetcher, Graph, GraphNode, Recipe, XdlStep } from '../api/client';
import GraphEditor from '../components/GraphEditor';
import LiveSensorPanel from '../components/LiveSensorPanel';
import LogOutput from '../components/LogOutput';
import { useLogSocket } from '../hooks/useLogSocket';
import { useSensorSeries } from '../hooks/useSensorSeries';
import { notifyError, notifySuccess } from '../utils/notify';

interface RunnerStatus {
  running: boolean;
  current_experiment: string | null;
  xdl_active: boolean;
}

const recipePath = (r: Recipe, file: string) => `${r.directory}/${file}`;

const RunExperiment = () => {
  const navigate = useNavigate();
  const { data: recipes, mutate: mutateRecipes } = useSWR<Recipe[]>('/recipes', fetcher);

  const [selectedXdl, setSelectedXdl] = useState<string | null>(null);
  const [selectedJson, setSelectedJson] = useState<string | null>(null);
  const [expName, setExpName] = useState('');
  const [simulation, setSimulation] = useState(true);

  // XDL preview
  const [openedXdl, { open: openXdl, close: closeXdl }] = useDisclosure(false);
  const [xdlSteps, setXdlSteps] = useState<XdlStep[]>([]);
  const [loadingXdl, setLoadingXdl] = useState(false);
  const [xdlRaw, setXdlRaw] = useState('');
  const [xdlEditing, setXdlEditing] = useState(false);
  const [xdlPath, setXdlPath] = useState<string | null>(null);
  const [xdlSavePending, setXdlSavePending] = useState(false);

  // Graph preview
  const [openedGraph, { open: openGraph, close: closeGraph }] = useDisclosure(false);
  const [graphData, setGraphData] = useState<Graph | null>(null);
  const [loadingGraph, setLoadingGraph] = useState(false);
  const [selectedNode, setSelectedNode] = useState<GraphNode | null>(null);
  const [graphFilePath, setGraphFilePath] = useState<string | null>(null);

  // Execution
  const [inputCmd, setInputCmd] = useState('');
  const [autoScroll, setAutoScroll] = useState(true);
  const { data: status } = useSWR<RunnerStatus>('/status', fetcher, { refreshInterval: 1000 });
  const isRunning = !!status?.running;
  const runningRef = useRef(false);
  runningRef.current = isRunning;

  const sensors = useSensorSeries();
  const log = useLogSocket('/ws/logs', {
    onMessage: sensors.ingest,
    // The backend closes the socket when a run ends; only reconnect while one is active.
    shouldReconnect: () => runningRef.current,
  });

  // React to runs starting/finishing (including runs started from another tab).
  const prevRunning = useRef(false);
  useEffect(() => {
    if (!status) return;
    if (status.running && status.current_experiment && !expName) setExpName(status.current_experiment);
    if (status.running && !prevRunning.current && !log.connected) log.reconnect();
    if (!status.running && prevRunning.current) {
      log.clear();
      sensors.reset();
    }
    prevRunning.current = status.running;
    // eslint-disable-next-line react-hooks/exhaustive-deps -- only react to status changes
  }, [status]);

  const allXdls = Array.from(new Set(recipes?.map((r) => r.xdl_file) || [])).sort();
  const relevantRecipes = selectedXdl ? recipes?.filter((r) => r.xdl_file === selectedXdl) : recipes;
  const availableJsons = Array.from(new Set(relevantRecipes?.map((r) => r.json_file) || [])).sort();

  const handleStart = async () => {
    if (!selectedXdl || !selectedJson || !expName) return;
    const recipe = recipes?.find((r) => r.xdl_file === selectedXdl && r.json_file === selectedJson);
    if (!recipe) {
      notifyError('Could not find a recipe for this XDL/JSON pair.');
      return;
    }
    try {
      log.clear();
      sensors.reset();
      await api.runExperiment(recipePath(recipe, recipe.xdl_file), recipePath(recipe, recipe.json_file), expName, simulation);
      runningRef.current = true;
      log.reconnect();
    } catch (e) {
      notifyError('Failed to start', e);
    }
  };

  const handleStop = async () => {
    try {
      await api.stopExperiment();
    } catch (e) {
      notifyError('Failed to stop', e);
    }
  };

  const handleClearLogs = async () => {
    log.clear();
    try {
      await api.clearRunnerLogs();
    } catch {
      // Clearing the local view is enough if the server call fails.
    }
  };

  const handleSendInput = async () => {
    if (!inputCmd) return;
    try {
      await api.sendInput(inputCmd);
      setInputCmd('');
    } catch (e) {
      notifyError('Failed to send input', e);
    }
  };

  const handlePreviewXdl = async () => {
    const recipe = recipes?.find((r) => r.xdl_file === selectedXdl);
    if (!recipe) return;
    setLoadingXdl(true);
    try {
      const fullPath = recipePath(recipe, recipe.xdl_file);
      setXdlPath(fullPath);
      const res = await api.xdlParse(fullPath);
      setXdlSteps(res.data.steps);
      const raw = await api.getFileContent(fullPath);
      setXdlRaw(raw.data.content || '');
      openXdl();
    } catch (e) {
      notifyError('Failed to parse XDL', e);
    } finally {
      setLoadingXdl(false);
    }
  };

  const handleSaveXdl = async () => {
    if (!xdlPath) return;
    setXdlSavePending(true);
    try {
      await api.saveFile(xdlPath, xdlRaw);
      await api.scan();
      await mutateRecipes();
      const res = await api.xdlParse(xdlPath);
      setXdlSteps(res.data.steps);
      notifySuccess('XDL saved.');
    } catch (e) {
      notifyError('Failed to save XDL', e);
    } finally {
      setXdlSavePending(false);
    }
  };

  const handlePreviewGraph = async () => {
    const recipe = recipes?.find((r) => r.json_file === selectedJson);
    if (!recipe) return;
    setLoadingGraph(true);
    try {
      const fullPath = recipePath(recipe, recipe.json_file);
      setGraphFilePath(fullPath);
      const res = await api.getFileContent(fullPath);
      if (res.data && Array.isArray(res.data.nodes)) {
        setGraphData({ links: [], ...res.data });
        setSelectedNode(null);
        openGraph();
      } else {
        notifyError('Invalid graph JSON format.');
      }
    } catch (e) {
      notifyError('Failed to load graph', e);
    } finally {
      setLoadingGraph(false);
    }
  };

  const handleSaveGraph = async (updated: Graph) => {
    if (!graphFilePath) return;
    try {
      await api.saveGraph(graphFilePath, updated);
      notifySuccess('Graph saved.');
    } catch (e) {
      notifyError('Failed to save graph', e);
    }
  };

  return (
    <Container size="xl" py="xl">
      <Group justify="space-between" mb="lg">
        <Title order={2}>Run Experiment</Title>
        <Group>
          <Button variant="light" onClick={() => mutateRecipes()}>Refresh Recipes</Button>
          <Button variant="outline" onClick={() => navigate('/recipes/manage')}>Manage Recipes</Button>
          <Button variant="outline" onClick={() => navigate('/')}>Cancel / Back</Button>
        </Group>
      </Group>

      <Grid>
        {/* Left Column: Configuration */}
        <Grid.Col span={4}>
          <Card withBorder shadow="sm" h="100%">
            <Stack>
              <Title order={3}>Configuration</Title>
              {isRunning && (
                <Alert color="blue" mb="sm">
                  <Text fw={700}>Joined Active Session</Text>
                  <Text size="sm">Currently monitoring: {status?.current_experiment ?? expName}</Text>
                </Alert>
              )}

              <Group align="flex-end">
                <Select
                  label="XDL File"
                  placeholder="Select XDL protocol"
                  data={allXdls}
                  value={selectedXdl}
                  onChange={(val) => {
                    setSelectedXdl(val);
                    setSelectedJson(null);
                  }}
                  searchable
                  disabled={isRunning}
                  style={{ flex: 1 }}
                />
                <Button
                  variant="light"
                  onClick={handlePreviewXdl}
                  disabled={!selectedXdl || isRunning}
                  loading={loadingXdl}
                  leftSection={<IconEye size={16} />}
                >
                  Preview
                </Button>
              </Group>

              <Group align="flex-end">
                <Select
                  label="Graph JSON"
                  placeholder="Select Device Graph"
                  data={availableJsons}
                  value={selectedJson}
                  onChange={setSelectedJson}
                  searchable
                  disabled={!selectedXdl || isRunning}
                  style={{ flex: 1 }}
                />
                <Button
                  variant="light"
                  onClick={handlePreviewGraph}
                  disabled={!selectedJson || isRunning}
                  loading={loadingGraph}
                  leftSection={<IconEye size={16} />}
                >
                  Preview
                </Button>
              </Group>

              <TextInput
                label="Experiment Name"
                value={expName}
                onChange={(e) => setExpName(e.target.value)}
                placeholder={`EXP-${Math.floor(Date.now() / 1000)}`}
                disabled={isRunning}
              />

              <Switch
                label="Simulation Mode"
                checked={simulation}
                onChange={(e) => setSimulation(e.currentTarget.checked)}
                disabled={isRunning}
              />

              {!isRunning ? (
                <Button onClick={handleStart} disabled={!selectedXdl || !selectedJson || !expName}>
                  Run Experiment
                </Button>
              ) : (
                <Alert color="green">Experiment in progress...</Alert>
              )}
            </Stack>
          </Card>
        </Grid.Col>

        {/* Right Column: Monitor & Logs */}
        <Grid.Col span={8}>
          <Stack>
            <Card withBorder shadow="sm">
              <Group justify="space-between" mb="md">
                <Group>
                  <IconActivity size={24} />
                  <Title order={4}>Live Sensor Data</Title>
                </Group>
                {isRunning && <Badge color="green" variant="dot">Live</Badge>}
              </Group>
              <LiveSensorPanel sensors={sensors} />
            </Card>

            <Card withBorder shadow="sm" h={500}>
              <Stack h="100%">
                <Group justify="space-between">
                  <Title order={4}>Execution Log</Title>
                  <Group>
                    <Switch size="xs" label="Auto-scroll" checked={autoScroll} onChange={(e) => setAutoScroll(e.currentTarget.checked)} />
                    <Button variant="default" size="xs" onClick={handleClearLogs}>Clear Log</Button>
                    {isRunning && <Button color="red" size="xs" onClick={handleStop}>Stop Execution</Button>}
                  </Group>
                </Group>

                <LogOutput text={log.logs} autoScroll={autoScroll} />

                {!isRunning && (
                  <Alert color="gray" variant="light">
                    <Text size="sm">No experiment running.</Text>
                  </Alert>
                )}

                <Group>
                  <TextInput
                    style={{ flex: 1 }}
                    placeholder="Send input to script..."
                    value={inputCmd}
                    onChange={(e) => setInputCmd(e.target.value)}
                    onKeyDown={(e) => e.key === 'Enter' && handleSendInput()}
                    disabled={!isRunning}
                  />
                  <Button onClick={handleSendInput} disabled={!isRunning}>Send</Button>
                </Group>
              </Stack>
            </Card>
          </Stack>
        </Grid.Col>
      </Grid>

      {/* XDL Preview Modal */}
      <Modal
        opened={openedXdl}
        onClose={closeXdl}
        title={<Group><IconList size={20} /><Text fw={700}>XDL Preview: {selectedXdl}</Text></Group>}
        size="xl"
        centered
      >
        <Stack gap="md" style={{ maxHeight: '70vh', overflowY: 'auto' }}>
          <Group justify="space-between">
            <Title order={4}>Parsed Steps</Title>
            <Group>
              <Switch label="Edit XDL" checked={xdlEditing} onChange={(e) => setXdlEditing(e.currentTarget.checked)} />
              <Button
                leftSection={<IconDeviceFloppy size={16} />}
                onClick={handleSaveXdl}
                disabled={!xdlEditing || xdlSavePending}
                loading={xdlSavePending}
              >
                Save XDL
              </Button>
            </Group>
          </Group>
          <Timeline active={-1} bulletSize={24} lineWidth={2}>
            {xdlSteps.map((step, index) => (
              <Timeline.Item key={index} bullet={<IconFlask size={12} />} title={step.type}>
                <Text c="dimmed" size="sm">
                  {Object.entries(step.details).map(([key, val]) => (
                    <span key={key} style={{ marginRight: 10 }}>
                      <Text span fw={500}>{key}:</Text> {String(val)}
                    </span>
                  ))}
                </Text>
                {step.text && <Text size="xs" mt={4} c="gray">{step.text}</Text>}
              </Timeline.Item>
            ))}
          </Timeline>
          {xdlSteps.length === 0 && <Text ta="center" c="dimmed">No steps found in XDL.</Text>}
          {xdlEditing && (
            <Textarea label="XDL Source" autosize minRows={10} value={xdlRaw} onChange={(e) => setXdlRaw(e.currentTarget.value)} />
          )}
        </Stack>
      </Modal>

      {/* Graph Preview Modal */}
      <Modal
        opened={openedGraph}
        onClose={closeGraph}
        title={<Group><IconActivity size={20} /><Text fw={700}>Graph Preview: {selectedJson}</Text></Group>}
        size="xl"
        centered
        fullScreen
      >
        {graphData && (
          <GraphEditor data={graphData} selectedNode={selectedNode} onSelectNode={setSelectedNode} onSave={handleSaveGraph} />
        )}
      </Modal>
    </Container>
  );
};

export default RunExperiment;
