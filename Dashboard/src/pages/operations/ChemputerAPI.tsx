import { useEffect, useState } from 'react';
import { Container, Title, Button, Group, Card, Select, TextInput, Stack, Grid, Modal, NumberInput, Text, Switch, Divider, Table, Checkbox, ScrollArea, FileInput, SimpleGrid, Badge } from '@mantine/core';
import { useDisclosure } from '@mantine/hooks';
import { useNavigate } from 'react-router-dom';
import { IconUpload } from '@tabler/icons-react';
import useSWR from 'swr';
import { fetcher, api, errorMessage, CommandArgs, Device, GraphDevice } from '../../api/client';
import LogOutput from '../../components/LogOutput';
import { useLogSocket } from '../../hooks/useLogSocket';
import { devicesFromGraph, readJsonFile } from '../../utils/graph';
import { notifyError } from '../../utils/notify';

const IMPORTABLE_TYPES = ['BaristaBotPneumaticController', 'BME280Sensor', 'MCP9600Thermocouple', 'SA89BSDSensor'];

const DEVICE_TYPES = [
  { value: 'BaristaBotPneumaticController', label: 'Pneumatic Controller' },
  { value: 'BME280Sensor', label: 'BME280 Pressure Sensor' },
  { value: 'MCP9600Thermocouple', label: 'MCP9600 Thermocouple' },
  { value: 'SA89BSDSensor', label: 'SA89BSD Pressure Sensor' },
];

// Device commands must also be listed in backend/device_commands.py.
const DEVICE_METHODS: Record<string, Array<{ value: string; label: string; args: Array<{ name: string; type: 'number' | 'boolean' }> }>> = {
  BaristaBotPneumaticController: [
    { value: 'switch_stirrer', label: 'Switch Stirrer', args: [{ name: 'on', type: 'boolean' }, { name: 'pwm', type: 'number' }] },
    { value: 'switch_empty', label: 'Switch Empty', args: [{ name: 'channel', type: 'number' }, { name: 'on', type: 'boolean' }] },
    { value: 'switch_nitrogen', label: 'Switch Nitrogen', args: [{ name: 'channel', type: 'number' }] },
    { value: 'switch_vacuum', label: 'Switch Vacuum', args: [{ name: 'channel', type: 'number' }, { name: 'pump_pwm', type: 'number' }] },
  ],
  BME280Sensor: [
    { value: 'get_pressure', label: 'Get Pressure', args: [] },
  ],
  SA89BSDSensor: [
    { value: 'get_pressure', label: 'Get Pressure', args: [] },
  ],
  MCP9600Thermocouple: [
    { value: 'get_thermocouple', label: 'Get Thermocouple', args: [] },
  ],
};

const ChemputerAPI = () => {
  const navigate = useNavigate();
  const [opened, { open, close }] = useDisclosure(false);
  const [importOpened, { open: openImport, close: closeImport }] = useDisclosure(false);
  const { data: devices, mutate } = useSWR<Device[]>('/chemputer/devices', fetcher);
  
  // New Device Form
  const [newDeviceType, setNewDeviceType] = useState<string | null>('BaristaBotPneumaticController');
  const [connAddress, setConnAddress] = useState('192.168.1.80');
  const [connPort, setConnPort] = useState(5000);
  const [connChannel, setConnChannel] = useState(1);
  const [connSimulation, setConnSimulation] = useState(true);

  // Import Graph Form
  const [foundDevices, setFoundDevices] = useState<GraphDevice[]>([]);
  const [selectedImportIndices, setSelectedImportIndices] = useState<number[]>([]);

  // Execution
  const [selectedDeviceName, setSelectedDeviceName] = useState<string | null>(null);
  
  // Persistent args: { method_name: { arg_name: value } }
  const [persistentArgs, setPersistentArgs] = useState<Record<string, CommandArgs>>({});
  const [autoScroll, setAutoScroll] = useState(true);
  const hasRequiredArgs = (method: { value: string; args: Array<{ name: string; type: 'number' | 'boolean' }> }) => {
      const args = persistentArgs[method.value] || {};
      for (const arg of method.args) {
          if (arg.type === 'number') {
              const v = args[arg.name];
              if (typeof v !== 'number' || !Number.isFinite(v)) return false;
          }
      }
      return true;
  };

  // Polling State
  const [pollingMethod, setPollingMethod] = useState<string | null>(null);
  const [pollingInterval, setPollingInterval] = useState<number | null>(null);
  const [pollValue, setPollValue] = useState<string | null>(null);
  
  const log = useLogSocket('/ws/chemputer/logs');
  

  // Reset defaults
  useEffect(() => {
      if (newDeviceType === 'BME280Sensor') setConnChannel(4);
      else if (newDeviceType === 'MCP9600Thermocouple') setConnChannel(3);
      else setConnChannel(1);
  }, [newDeviceType]);

  const handleCreate = async () => {
    if (!newDeviceType) return;
    try {
        const args: CommandArgs = { address: connAddress, port: connPort, simulation: connSimulation };
        if (newDeviceType !== 'BaristaBotPneumaticController') {
            args.channel = connChannel;
        }
        
        const shortType = newDeviceType === 'BaristaBotPneumaticController' ? 'pneumatic' : 
                          newDeviceType === 'BME280Sensor' ? 'sensor_bme' : 'sensor_mcp';
        const generatedName = `${shortType}_${Math.floor(Date.now() / 1000).toString().slice(-4)}`;

        await api.chemCreateDevice(newDeviceType, generatedName, args);
        mutate();
        close();
        log.append(`> Created device: ${generatedName} (Disconnected)\n`);
    } catch (e) {
        notifyError('Failed to create device', e);
    }
  };

  const handleFileSelect = async (file: File | null) => {
    if (!file) return;
    try {
      const relevant = devicesFromGraph(await readJsonFile(file), IMPORTABLE_TYPES);
      setFoundDevices(relevant);
      setSelectedImportIndices(relevant.map((_, i) => i));
    } catch (e) {
      notifyError('Invalid JSON file', e);
    }
  };

  const handleImportDevices = async () => {
      let count = 0;
      for (const idx of selectedImportIndices) {
          const dev = foundDevices[idx];
          try {
              // Ensure we use the correct type name for the backend service
              const type = dev.type;
              
              const args: CommandArgs = {
                  address: dev.address,
                  port: dev.port
              };
              if (dev.channel) args.channel = dev.channel;

              await api.chemCreateDevice(type, dev.name, args);
              count++;
          } catch (e) {
              console.error(`Failed to import ${dev.name}`, e);
          }
      }
      mutate();
      closeImport();
      log.append(`> Imported ${count} devices from graph.\n`);
  };

  const executeCommand = async (name: string, method: string, args: CommandArgs) => {
      const res = await api.chemExecute(name, method, args);
      return res.data.result;
  };

  const handleExecute = async (method: string) => {
    if (!selectedDeviceName) return;
    const methodDef = (DEVICE_METHODS[selectedDevice?.type || ''] || []).find(m => m.value === method);
    if (methodDef && !hasRequiredArgs(methodDef)) {
        notifyError('Please provide all required numeric arguments');
        return;
    }
    const args = persistentArgs[method] || {};
    try {
        const result = await executeCommand(selectedDeviceName, method, args);
        log.append(`> ${selectedDeviceName}.${method}: ${result}\n`);
    } catch (e) {
        notifyError('Execution failed', e);
        log.append(`> Error: ${errorMessage(e)}\n`);
    }
  };
  
  const updateArgs = (method: string, key: string, value: unknown) => {
      setPersistentArgs(prev => ({
          ...prev,
          [method]: {
              ...(prev[method] || {}),
              [key]: value
          }
      }));
  };

  const handleDisconnect = async (name: string) => {
      try {
          await api.chemDisconnect(name);
          mutate();
          if (selectedDeviceName === name) {
              setSelectedDeviceName(null);
              stopPolling();
          }
          log.append(`> Disconnected ${name}\n`);
      } catch (e) {
          notifyError('Failed to disconnect', e);
      }
  };
  
  const handleDisconnectAll = async () => {
      try {
          const list = devices || [];
          await Promise.all(list.map((d: Device) => api.chemDisconnect(d.name)));
          mutate();
          setSelectedDeviceName(null);
          stopPolling();
          log.append(`> Disconnected all devices\n`);
      } catch (e) {
          notifyError('Failed to disconnect all devices', e);
      }
  };
  
  const clearLog = () => {
      log.clear();
      setPollValue(null);
  };

  // Polling Logic
  const startPolling = (method: string) => {
      if (!selectedDeviceName) return;
      stopPolling(); // Ensure only one polling at a time
      setPollingMethod(method);
      
      const args = persistentArgs[method] || {};
      
      const interval = setInterval(async () => {
          try {
              const res = await executeCommand(selectedDeviceName, method, args);
              setPollValue(String(res));
          } catch {
              setPollValue('Error');
          }
      }, 1000); // 1Hz poll
      
      setPollingInterval(interval);
  };

  const stopPolling = () => {
      if (pollingInterval) clearInterval(pollingInterval);
      setPollingInterval(null);
      setPollingMethod(null);
      setPollValue(null);
  };

  useEffect(() => {
      return () => {
          if (pollingInterval) clearInterval(pollingInterval);
      };
  }, [pollingInterval]);

  // Get methods based on selected device type
  const selectedDevice = devices?.find((d: Device) => d.name === selectedDeviceName);
  const methods = selectedDevice ? DEVICE_METHODS[selectedDevice.type] || [] : [];

  return (
    <Container size="xl" py="xl">
      <Group justify="space-between" mb="lg">
        <Title order={2}>Chemputer API Controller</Title>
        <Group>
            <Button variant="light" onClick={openImport}>Import from Graph</Button>
            <Button variant="outline" onClick={() => navigate('/operations')}>Back to Operations</Button>
            <Badge color={log.connected ? 'green' : 'red'}>
              Logs WS {log.connected ? 'Connected' : 'Disconnected'}
            </Badge>
        </Group>
      </Group>

      <Grid>
        {/* Device List */}
        <Grid.Col span={4}>
            <Card withBorder shadow="sm" h="100%">
                <Group justify="space-between" mb="md">
                    <Title order={4}>Devices</Title>
                    <Group>
                        <Button size="xs" variant="default" onClick={handleDisconnectAll}>Disconnect All</Button>
                        <Button size="xs" onClick={open}>Add Device</Button>
                    </Group>
                </Group>
                <Stack gap="xs">
                    {devices?.map((dev: Device) => (
                        <Card 
                            key={dev.name} 
                            withBorder 
                            padding="sm" 
                            style={{ 
                                cursor: 'pointer', 
                                backgroundColor: selectedDeviceName === dev.name ? '#e7f5ff' : undefined,
                                borderColor: selectedDeviceName === dev.name ? '#339af0' : undefined 
                            }}
                            onClick={() => {
                                if (selectedDeviceName !== dev.name) {
                                    setSelectedDeviceName(dev.name);
                                    stopPolling();
                                }
                            }}
                        >
                            <Group justify="space-between">
                                <div>
                                    <Text fw={500}>{dev.name}</Text>
                                    <Text size="xs" c="dimmed">{dev.type}</Text>
                                </div>
                                <Button color="red" variant="subtle" size="xs" onClick={(e) => {
                                    e.stopPropagation();
                                    handleDisconnect(dev.name);
                                }}>X</Button>
                            </Group>
                        </Card>
                    ))}
                    {(!devices || devices.length === 0) && <Text c="dimmed" size="sm">No devices added.</Text>}
                </Stack>
            </Card>
        </Grid.Col>

        {/* Control Panel */}
        <Grid.Col span={8}>
            <Stack>
                <Card withBorder shadow="sm">
                    <Title order={4} mb="md">Control Panel</Title>
                    {selectedDeviceName ? (
                        <Stack gap="sm">
                            <Text>Controlling: <strong>{selectedDeviceName}</strong> ({selectedDevice?.type})</Text>
                            
                            <SimpleGrid cols={3} spacing="md" verticalSpacing="md">
                                {methods.map((method) => (
                                    <Card 
                                        key={method.value} 
                                        withBorder 
                                        padding="md" 
                                        radius="md" 
                                        shadow="xs"
                                        style={{ height: '100%', display: 'flex', flexDirection: 'column', justifyContent: 'space-between' }}
                                    >
                                        <Stack gap="xs" style={{ flex: 1 }}>
                                            <Text fw={600} ta="center" size="sm">{method.label}</Text>
                                            
                                            {/* Inline Parameters */}
                                            {method.args.length > 0 && (
                                                <Stack gap={4} mt="xs">
                                                    {method.args.map(arg => (
                                                        arg.type === 'number' ? (
                                                            <NumberInput 
                                                                key={arg.name}
                                                                placeholder={arg.name}
                                                                size="xs"
                                                                value={persistentArgs[method.value]?.[arg.name] as number | undefined}
                                                                onChange={(val) => updateArgs(method.value, arg.name, typeof val === 'number' ? val : undefined)}
                                                            />
                                                        ) : (
                                                            <Switch
                                                                key={arg.name}
                                                                label={arg.name}
                                                                checked={Boolean(persistentArgs[method.value]?.[arg.name])}
                                                                onChange={(e) => updateArgs(method.value, arg.name, e.currentTarget.checked)}
                                                            />
                                                        )
                                                    ))}
                                                </Stack>
                                            )}

                                            {/* Polling Value */}
                                            {pollingMethod === method.value && (
                                                <Badge color="red" variant="light" fullWidth size="lg" mt="xs">
                                                    {pollValue || "..."}
                                                </Badge>
                                            )}
                                        </Stack>
                                        
                                        <Group mt="md" grow>
                                            <Button 
                                                size="xs" 
                                                variant="light"
                                                onClick={() => handleExecute(method.value)}
                                                disabled={!hasRequiredArgs(method)}
                                            >
                                                Execute
                                            </Button>
                                            
                                            {/* Poll Button for sensors (except set commands) */}
                                            {selectedDevice?.type !== 'BaristaBotPneumaticController' && 
                                             !method.value.startsWith('set_') && (
                                                <Button 
                                                    size="xs"
                                                    variant={pollingMethod === method.value ? "filled" : "outline"}
                                                    color={pollingMethod === method.value ? "red" : "blue"}
                                                    onClick={() => {
                                                        if (pollingMethod === method.value) stopPolling();
                                                        else startPolling(method.value);
                                                    }}
                                                >
                                                    {pollingMethod === method.value ? "Stop" : "Poll"}
                                                </Button>
                                            )}
                                        </Group>
                                    </Card>
                                ))}
                            </SimpleGrid>
                        </Stack>
                    ) : (
                        <Text c="dimmed">Select a device to control.</Text>
                    )}
                </Card>

                <Card withBorder shadow="sm" h={300}>
                    <Group justify="space-between" mb="xs">
                        <Title order={4}>Output Log</Title>
                        <Group>
                            <Switch size="xs" label="Auto-scroll" checked={autoScroll} onChange={(e) => setAutoScroll(e.currentTarget.checked)} />
                            <Button size="xs" variant="default" onClick={clearLog}>Clear Log</Button>
                        </Group>
                    </Group>
                    <LogOutput text={log.logs} autoScroll={autoScroll} />
                </Card>
            </Stack>
        </Grid.Col>
      </Grid>

      {/* Add Device Modal */}
      <Modal opened={opened} onClose={close} title="Add New Chemputer Device">
        <Stack>
            <Select 
                label="Device Type" 
                data={DEVICE_TYPES} 
                value={newDeviceType} 
                onChange={setNewDeviceType}
            />
            
            <Divider label="Connection Details" labelPosition="center" />
            
            <Grid>
                <Grid.Col span={8}>
                    <TextInput 
                        label="IP Address" 
                        value={connAddress}
                        onChange={(e) => setConnAddress(e.target.value)}
                    />
                </Grid.Col>
                <Grid.Col span={4}>
                    <NumberInput 
                        label="Port" 
                        value={connPort}
                        onChange={(val) => setConnPort(Number(val))}
                    />
                </Grid.Col>
            </Grid>

            {newDeviceType !== 'BaristaBotPneumaticController' && (
                <NumberInput 
                    label="Channel" 
                    value={connChannel}
                    onChange={(val) => setConnChannel(Number(val))}
                />
            )}
            
            <Switch
                label="Simulation Mode"
                checked={connSimulation}
                onChange={(e) => setConnSimulation(e.currentTarget.checked)}
            />

            <Button onClick={handleCreate} mt="md">Create Device</Button>
        </Stack>
      </Modal>

      {/* Import Graph Modal */}
      <Modal opened={importOpened} onClose={closeImport} title="Import Devices from Graph" size="lg">
          <Stack>
              <FileInput 
                  label="Select Graph JSON File"
                  placeholder="Click to select file"
                  leftSection={<IconUpload size={14} />}
                  accept=".json"
                  onChange={handleFileSelect}
              />

              {foundDevices.length > 0 && (
                  <ScrollArea h={300}>
                      <Table>
                          <Table.Thead>
                              <Table.Tr>
                                  <Table.Th>Import</Table.Th>
                                  <Table.Th>Name</Table.Th>
                                  <Table.Th>Type</Table.Th>
                                  <Table.Th>Address</Table.Th>
                              </Table.Tr>
                          </Table.Thead>
                          <Table.Tbody>
                              {foundDevices.map((dev, idx) => (
                                  <Table.Tr key={idx}>
                                      <Table.Td>
                                          <Checkbox 
                                              checked={selectedImportIndices.includes(idx)}
                                              onChange={(e) => {
                                                  if(e.currentTarget.checked) setSelectedImportIndices([...selectedImportIndices, idx]);
                                                  else setSelectedImportIndices(selectedImportIndices.filter(i => i !== idx));
                                              }}
                                          />
                                      </Table.Td>
                                      <Table.Td>{dev.name}</Table.Td>
                                      <Table.Td>{dev.type}</Table.Td>
                                      <Table.Td>{dev.address}:{dev.port}</Table.Td>
                                  </Table.Tr>
                              ))}
                          </Table.Tbody>
                      </Table>
                  </ScrollArea>
              )}
              
              <Group justify="flex-end">
                  <Button variant="default" onClick={closeImport}>Cancel</Button>
                  <Button onClick={handleImportDevices} disabled={foundDevices.length === 0}>Import Selected</Button>
              </Group>
          </Stack>
      </Modal>
    </Container>
  );
};

export default ChemputerAPI;
