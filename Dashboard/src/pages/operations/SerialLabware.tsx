import { useEffect, useState } from 'react';
import { Container, Title, Button, Group, Card, Select, TextInput, Stack, Grid, Modal, NumberInput, Text, Divider, Table, Checkbox, ScrollArea, FileInput, SimpleGrid, Badge, Switch } from '@mantine/core';
import { useDisclosure } from '@mantine/hooks';
import { useNavigate } from 'react-router-dom';
import { IconUpload } from '@tabler/icons-react';
import useSWR from 'swr';
import { fetcher, api, errorMessage, CommandArgs, Device, GraphDevice } from '../../api/client';
import LogOutput from '../../components/LogOutput';
import { useLogSocket } from '../../hooks/useLogSocket';
import { devicesFromGraph, readJsonFile } from '../../utils/graph';
import { notifyError } from '../../utils/notify';

// Device commands must also be listed in backend/device_commands.py.
const IMPORTABLE_TYPES = ['PolarBearPlus', 'C3000SyringePump'];

const DEVICE_TYPES = [
  { value: 'PolarBearPlus', label: 'Polar Bear Plus' },
  { value: 'C3000SyringePump', label: 'C3000 Syringe Pump' },
];

const POLAR_BEAR_METHODS = [
    { value: 'connect', label: 'Connect', args: [] },
    { value: 'disconnect', label: 'Disconnect', args: [] },
    { value: 'initialize_device', label: 'Initialize', args: [] },
    { value: 'set_temperature', label: 'Set Temperature', args: ['temp'] },
    { value: 'get_temperature', label: 'Get Temperature', args: [] },
    { value: 'set_speed', label: 'Set Speed', args: ['speed'] },
    { value: 'start_stirring', label: 'Start Stirring', args: [] },
    { value: 'stop_stirring', label: 'Stop Stirring', args: [] },
    { value: 'start_temperature_regulation', label: 'Start Temp Regulation', args: [] },
    { value: 'stop_temperature_regulation', label: 'Stop Temp Regulation', args: [] },
];

const PUMP_METHODS = [
    { value: 'connect', label: 'Connect', args: [] },
    { value: 'disconnect', label: 'Disconnect', args: [] },
    { value: 'initialize_device', label: 'Initialize', args: [] },
    { value: 'get_plunger_position', label: 'Get Plunger Pos', args: [] },
    { value: 'move_plunger_absolute', label: 'Move Plunger (Abs)', args: ['position'] },
    { value: 'set_valve_position', label: 'Set Valve', args: ['position'] },
    { value: 'withdraw', label: 'Withdraw', args: ['increments', 'speed'] },
    { value: 'dispense', label: 'Dispense', args: ['increments', 'speed'] },
];

const SerialLabware = () => {
  const navigate = useNavigate();
  const [opened, { open, close }] = useDisclosure(false);
  const [importOpened, { open: openImport, close: closeImport }] = useDisclosure(false);
  const { data: devices, mutate } = useSWR<Device[]>('/serial/devices', fetcher);
  
  // New Device Form
  const [newDeviceType, setNewDeviceType] = useState<string | null>('PolarBearPlus');
  const [connAddress, setConnAddress] = useState('127.0.0.1');
  const [connPort, setConnPort] = useState(502);
  const [pumpSwitchAddr, setPumpSwitchAddr] = useState(1);
  const [pumpSyringeSize, setPumpSyringeSize] = useState(12.5);

  // Import Graph Form
  const [foundDevices, setFoundDevices] = useState<GraphDevice[]>([]);
  const [selectedImportIndices, setSelectedImportIndices] = useState<number[]>([]);

  // Execution
  const [selectedDeviceName, setSelectedDeviceName] = useState<string | null>(null);
  
  // Persistent args for all methods: { method_name: { arg_name: value } }
  const [persistentArgs, setPersistentArgs] = useState<Record<string, Record<string, string | null>>>({});
  const [autoScroll, setAutoScroll] = useState(true);
  
  const log = useLogSocket('/ws/serial/logs');

  // Reset defaults when device type changes
  useEffect(() => {
      if (newDeviceType === 'C3000SyringePump') {
          setConnAddress('192.168.1.81');
          setConnPort(5000);
      } else {
          setConnAddress('192.168.1.90');
          setConnPort(502);
      }
  }, [newDeviceType]);

  const handleCreate = async () => {
    if (!newDeviceType) return;
    try {
        const args: CommandArgs = { address: connAddress, port: connPort };
        if (newDeviceType === 'C3000SyringePump') {
            args.switch_address = pumpSwitchAddr;
            args.syringe_size = pumpSyringeSize;
        }
        
        const shortType = newDeviceType === 'PolarBearPlus' ? 'polar' : 'pump';
        const generatedName = `${shortType}_${Math.floor(Date.now() / 1000).toString().slice(-4)}`;

        await api.serialCreateDevice(newDeviceType, generatedName, args);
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
              const type = dev.type;
              
              const args: CommandArgs = {
                  address: dev.address,
                  port: dev.port
              };
              if (dev.switch_address) args.switch_address = dev.switch_address;
              if (dev.syringe_size) args.syringe_size = dev.syringe_size;

              await api.serialCreateDevice(type, dev.name, args);
              count++;
          } catch (e) {
              console.error(`Failed to import ${dev.name}`, e);
          }
      }
      mutate();
      closeImport();
      log.append(`> Imported ${count} devices from graph.\n`);
  };

  const handleExecute = async (method: string) => {
    if (!selectedDeviceName) return;
    const args = persistentArgs[method] || {};
    try {
        const res = await api.serialExecute(selectedDeviceName, method, args);
        log.append(`> ${selectedDeviceName}.${method}: ${JSON.stringify(res.data.result)}\n`);
        mutate(); // Refresh status (e.g. connected)
    } catch (e) {
        notifyError('Execution failed', e);
        log.append(`> Error: ${errorMessage(e)}\n`);
    }
  };

  const updateArgs = (method: string, key: string, value: string | null) => {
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
          await api.serialDisconnect(name); // This removes the device entirely
          mutate();
          if (selectedDeviceName === name) setSelectedDeviceName(null);
          log.append(`> Removed device ${name}\n`);
      } catch (e) {
          notifyError('Failed to remove device', e);
      }
  };
  
  const handleDisconnectAll = async () => {
      try {
          const list = devices || [];
          await Promise.all(list.map((d: Device) => api.serialDisconnect(d.name)));
          mutate();
          setSelectedDeviceName(null);
          log.append(`> Removed all devices\n`);
      } catch (e) {
          notifyError('Failed to remove all devices', e);
      }
  };
  
  const clearLog = () => {
      log.clear();
  };

  // Get methods based on selected device type
  const selectedDevice = devices?.find((d: Device) => d.name === selectedDeviceName);
  const methods = selectedDevice?.type === 'PolarBearPlus' ? POLAR_BEAR_METHODS : 
                  selectedDevice?.type === 'C3000SyringePump' ? PUMP_METHODS : [];

  return (
    <Container size="xl" py="xl">
      <Group justify="space-between" mb="lg">
        <Title order={2}>Serial Labware Controller</Title>
        <Group>
            <Button variant="light" onClick={openImport}>Import from Graph</Button>
            <Button variant="outline" onClick={() => navigate('/operations')}>Back to Operations</Button>
            <Badge color={log.connected ? 'green' : 'red'}>Logs WS {log.connected ? 'Connected' : 'Disconnected'}</Badge>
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
                        <Button size="xs" onClick={open}>Add Manually</Button>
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
                                }
                            }}
                        >
                            <Group justify="space-between">
                                <div>
                                    <Group gap="xs">
                                        <Text fw={500}>{dev.name}</Text>
                                        {dev.connected ? (
                                            <Badge color="green" size="xs">Connected</Badge>
                                        ) : (
                                            <Badge color="gray" size="xs">Disconnected</Badge>
                                        )}
                                    </Group>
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
                                                        <div key={arg}>
                                                            {arg === 'position' && method.value === 'set_valve_position' ? (
                                                                <Select 
                                                                    placeholder="Pos"
                                                                    size="xs"
                                                                    data={['I1', 'I2', 'O1', 'O2']}
                                                                    value={persistentArgs[method.value]?.[arg] || ''}
                                                                    onChange={(val) => updateArgs(method.value, arg, val)}
                                                                />
                                                            ) : (
                                                                <TextInput 
                                                                    placeholder={arg}
                                                                    size="xs"
                                                                    value={persistentArgs[method.value]?.[arg] || ''}
                                                                    onChange={(e) => updateArgs(method.value, arg, e.target.value)}
                                                                />
                                                            )}
                                                        </div>
                                                    ))}
                                                </Stack>
                                            )}
                                        </Stack>
                                        
                                        <Button 
                                            fullWidth 
                                            size="xs" 
                                            mt="md" 
                                            variant="light"
                                            onClick={() => handleExecute(method.value)}
                                        >
                                            Execute
                                        </Button>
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
      <Modal opened={opened} onClose={close} title="Add New Device">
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

            {newDeviceType === 'C3000SyringePump' && (
                <Grid>
                    <Grid.Col span={6}>
                         <NumberInput 
                            label="Switch Address" 
                            value={pumpSwitchAddr}
                            onChange={(val) => setPumpSwitchAddr(Number(val))}
                        />
                    </Grid.Col>
                    <Grid.Col span={6}>
                        <NumberInput 
                            label="Syringe Size (mL)" 
                            value={pumpSyringeSize}
                            onChange={(val) => setPumpSyringeSize(Number(val))}
                        />
                    </Grid.Col>
                </Grid>
            )}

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

export default SerialLabware;
