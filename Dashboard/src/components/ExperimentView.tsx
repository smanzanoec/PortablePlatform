import React, { useEffect, useState } from 'react';
import { Title, Tabs, Card, Text, Group, Badge, Loader, Code, Stack, Checkbox, Button, Modal } from '@mantine/core';
import { useNavigate } from 'react-router-dom';
import useSWR from 'swr';
import { fetcher, Experiment, ExperimentFile, api } from '../api/client';
import { notifyError } from '../utils/notify';
import { statusColor } from '../utils/status';
import dayjs from 'dayjs';
import Plot from 'react-plotly.js';

interface ExperimentViewProps {
    experimentId: string | number;
}

const ExperimentView = ({ experimentId }: ExperimentViewProps) => {
  const { data: experiment } = useSWR<Experiment>(experimentId ? `/experiments/${experimentId}` : null, fetcher);
  const { data: files, mutate: mutateFiles } = useSWR<ExperimentFile[]>(experimentId ? `/experiments/${experimentId}/files` : null, fetcher);
  const navigate = useNavigate();
  const [delOpen, setDelOpen] = useState(false);
  const [delPending, setDelPending] = useState(false);
  const handleDelete = async () => {
    if (!experiment) return;
    setDelPending(true);
    try {
      await api.deleteExperiment(experimentId);
      navigate('/history');
    } catch (e) {
      notifyError('Failed to delete experiment', e);
    } finally {
      setDelPending(false);
      setDelOpen(false);
    }
  };

  if (!experiment) return <Loader />;
  // Mirrors the backend: dashboard runs live in .../Runs/<run>/ and are removed whole.
  const isRunBundle = /[\\/]Runs[\\/][^\\/]+[\\/]?$/.test(experiment.project_path);

  return (
    <div>
      <Stack align="center" mb="lg" gap="xs">
          <Title order={2} ta="center">{experiment.name}</Title>
          <Text c="dimmed" ta="center">{experiment.project_path}</Text>
          <Badge size="lg" color={statusColor(experiment.status)}>{experiment.status}</Badge>
          
          <Group>
            <Text>Start: {dayjs.unix(experiment.start_time).format('YYYY-MM-DD HH:mm:ss')}</Text>
            <Text>Finish: {experiment.end_time ? dayjs.unix(experiment.end_time).format('YYYY-MM-DD HH:mm:ss') : '-'}</Text>
          </Group>
        
        <Button color="red" variant="outline" onClick={() => setDelOpen(true)}>
          Delete Experiment
        </Button>
      </Stack>
      
      <Modal opened={delOpen} onClose={() => setDelOpen(false)} title="Confirm Deletion" centered>
        <Stack>
          {isRunBundle ? (
            <>
              <Text>This permanently removes the run folder and everything in it:</Text>
              <Card withBorder padding="sm">
                <Text fw={700}>{experiment.project_path}</Text>
              </Card>
            </>
          ) : (
            <Text>
              This permanently removes the {files?.length ?? 0} log and sensor files recorded for this
              experiment. The rest of the project folder is left untouched.
            </Text>
          )}
          <Text c="red">Are you sure you want to continue?</Text>
          <Group justify="flex-end" mt="md">
            <Button variant="default" onClick={() => setDelOpen(false)}>Cancel</Button>
            <Button color="red" loading={delPending} onClick={handleDelete}>Delete Experiment</Button>
          </Group>
        </Stack>
      </Modal>

      <Tabs defaultValue="sensors">
        <Tabs.List justify="center">
          <Tabs.Tab value="sensors">Sensors</Tabs.Tab>
          <Tabs.Tab value="logs">Logs</Tabs.Tab>
        </Tabs.List>

        <Tabs.Panel value="sensors" pt="xs">
            <SensorView files={files?.filter(f => f.file_type.startsWith('sensor')) || []} />
        </Tabs.Panel>

        <Tabs.Panel value="logs" pt="xs">
            <LogView files={files?.filter(f => f.file_type === 'log') || []} experimentId={experimentId} mutateFiles={mutateFiles} />
        </Tabs.Panel>
      </Tabs>
    </div>
  );
};

const SensorView = ({ files }: { files: ExperimentFile[] }) => {
    const [selected, setSelected] = useState<number[]>(files.map(f => f.id!));
    if (files.length === 0) return <Text ta="center" mt="xl">No sensor data found.</Text>;

    return (
        <Stack>
            <Card withBorder padding="sm">
                <Group justify="space-between">
                    <Text fw={600}>Select sensors to plot</Text>
                    <Group>
                        <Button size="xs" variant="default" onClick={() => setSelected(files.map(f => f.id!))}>Select All</Button>
                        <Button size="xs" variant="default" onClick={() => setSelected([])}>Clear</Button>
                    </Group>
                </Group>
                <Group mt="xs">
                    {files.map(f => (
                        <Checkbox
                            key={f.id}
                            label={(f.file_path.split('/').pop() || f.file_type).toString()}
                            checked={selected.includes(f.id!)}
                            onChange={() => {
                                setSelected(prev => prev.includes(f.id!) ? prev.filter(x => x !== f.id) : [...prev, f.id!]);
                            }}
                        />
                    ))}
                </Group>
            </Card>
            <div>
                {files.filter(f => selected.includes(f.id!)).map(file => (
                    <SensorChart key={file.id} file={file} />
                ))}
            </div>
        </Stack>
    );
};

const SensorChart = ({ file }: { file: ExperimentFile }) => {
    const [data, setData] = useState<any[]>([]);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        api.getFileContent(file.file_path).then(res => {
            setData(res.data);
            setLoading(false);
        }).catch(() => setLoading(false));
    }, [file]);

    if (loading) return <Loader size="sm" />;
    if (!data || data.length === 0) return <Text size="sm">No data in {file.file_path}</Text>;

    const keys = Object.keys(data[0]);
    const xKey = keys.find(k => k.toLowerCase().includes('time')) || null;
    
    // Filtering logic based on file type
    let yKeys = keys.filter(k => k !== xKey && typeof data[0][k] === 'number');

    // 4) For thermocouple, plot only temperature
    if (file.file_type === 'sensor_thermocouple') {
        yKeys = yKeys.filter(k => k.toLowerCase().includes('temperature') || k.toLowerCase().includes('temp'));
        if (yKeys.length === 0) yKeys = keys.filter(k => k !== xKey && typeof data[0][k] === 'number');
    }

    // 5) For bme, plot only pressure
    if (file.file_type === 'sensor_bme') {
        yKeys = yKeys.filter(k => k.toLowerCase().includes('pressure'));
        if (yKeys.length === 0) yKeys = keys.filter(k => k !== xKey && typeof data[0][k] === 'number');
    }

    const xData = xKey ? data.map(d => d[xKey]) : data.map((_, i) => i);
    
    // Determine Color based on file type (Pastel colors)
    let lineColor = '#000000'; // Default black
    if (file.file_type === 'sensor_conductivity') lineColor = '#AEC6CF'; // Pastel Blue
    else if (file.file_type === 'sensor_thermocouple') lineColor = '#77DD77'; // Pastel Green
    else if (file.file_type === 'sensor_bme') lineColor = '#FFB347'; // Pastel Orange
    else if (file.file_type === 'sensor_chiller') lineColor = '#B39EB5'; // Pastel Purple

    const plotData = yKeys.map(yKey => ({
        x: xData,
        y: data.map(d => d[yKey]),
        type: 'scatter',
        mode: 'lines',
        name: yKey,
        line: { color: lineColor } 
    }));

    // Units Logic
    let yTitle = 'Value';
    if (file.file_type === 'sensor_thermocouple') yTitle = 'Temperature (°C)';
    else if (file.file_type === 'sensor_bme') yTitle = 'Pressure (hPa)';
    else if (file.file_type === 'sensor_chiller') yTitle = 'Temperature (°C)';
    else if (file.file_type === 'sensor_conductivity') yTitle = 'Conductivity (mS/cm)';

    const prettyTitle = file.file_type.replace('sensor_', '').toUpperCase();

    return (
        <Card withBorder mb="md" padding="md">
            <Title order={5} mb="sm" ta="center">{prettyTitle}</Title>
            <Plot
                data={plotData as any}
                layout={{ 
                    width: undefined, 
                    height: 300, 
                    autosize: true, 
                    margin: { l: 60, r: 10, t: 10, b: 50 }, // Increased margins for labels
                    showlegend: true,
                    xaxis: {
                        title: 'Time (seconds)', // Updated unit label
                        showgrid: false,
                        zeroline: false,
                        showline: true, // Add axis line
                        linewidth: 1,
                        linecolor: 'black',
                        mirror: true
                    },
                    yaxis: {
                        title: yTitle,
                        showgrid: false,
                        zeroline: false,
                        showline: true, // Add axis line
                        linewidth: 1,
                        linecolor: 'black',
                        mirror: true
                    },
                    plot_bgcolor: 'rgba(0,0,0,0)',
                    paper_bgcolor: 'rgba(0,0,0,0)',
                }}
                style={{ width: '100%', height: '300px' }}
                useResizeHandler
            />
        </Card>
    );
};

const LogView = ({ files, experimentId, mutateFiles }: { files: ExperimentFile[]; experimentId: string | number; mutateFiles: () => Promise<any> | any }) => {
    const [rescanPending, setRescanPending] = useState(false);
    const [rescanResult, setRescanResult] = useState<number | null>(null);
    const [selected, setSelected] = useState<number[]>([]);
    useEffect(() => {
        const defaults = files.filter(f => {
            const name = f.file_path.split('/').pop() || '';
            return name.endsWith('step_durations.tsv') || name === 'info.log' || name === 'debug.log';
        }).map(f => f.id!);
        setSelected(defaults);
    }, [files]);
    const doRescan = async () => {
        setRescanPending(true);
        try {
            const res = await api.rescanExperimentFiles(String(experimentId));
            setRescanResult(res.data.added || 0);
            await mutateFiles();
        } finally {
            setRescanPending(false);
        }
    };
    if (files.length === 0) return (
        <Stack align="center" mt="md">
            <Text ta="center">No logs found.</Text>
            <Group>
                <Card withBorder padding="sm">
                    <Text size="sm" c="dimmed">Try rescan to attach bundle log files</Text>
                    <Group mt="xs" justify="center">
                        <Badge color="gray">{rescanResult !== null ? `Added ${rescanResult}` : 'Idle'}</Badge>
                        <Badge color="gray">Experiment ID {String(experimentId)}</Badge>
                    </Group>
                </Card>
                <Card withBorder padding="sm">
                    <Group justify="center">
                        <Text>Actions</Text>
                    </Group>
                    <Group justify="center" mt="xs">
                        <Badge color="blue" variant="light">{rescanPending ? 'Rescanning...' : 'Ready'}</Badge>
                    </Group>
                    <Group justify="center" mt="xs">
                        <Text onClick={doRescan} style={{ cursor: 'pointer', textDecoration: 'underline' }}>Rescan Logs</Text>
                    </Group>
                </Card>
            </Group>
        </Stack>
    );
    
    return (
        <Stack>
            <Card withBorder padding="sm">
                <Group justify="space-between">
                    <Text fw={600}>Select log files to show</Text>
                    <Group>
                        <Button size="xs" variant="default" onClick={() => setSelected(files.map(f => f.id!))}>Select All</Button>
                        <Button size="xs" variant="default" onClick={() => setSelected([])}>Clear</Button>
                    </Group>
                </Group>
                <Group mt="xs">
                    {files.map(f => (
                        <Checkbox
                            key={f.id}
                            label={f.file_path.split('/').pop() || f.file_type}
                            checked={selected.includes(f.id!)}
                            onChange={() => {
                                setSelected(prev => prev.includes(f.id!) ? prev.filter(x => x !== f.id) : [...prev, f.id!]);
                            }}
                        />
                    ))}
                </Group>
            </Card>
            <div>
                {files.filter(f => selected.includes(f.id!)).map(f => <LogFileViewer key={f.id} file={f} />)}
            </div>
        </Stack>
    );
}

const LogFileViewer = ({ file }: { file: ExperimentFile }) => {
    const [content, setContent] = useState('');
    
    useEffect(() => {
        api.getFileContent(file.file_path).then(res => {
             if (Array.isArray(res.data)) {
                 setContent(JSON.stringify(res.data, null, 2));
             } else {
                 setContent(res.data.content);
             }
        });
    }, [file]);

    return (
        <Card withBorder mb="md">
            <Title order={5}>{file.file_path.split('/').pop()}</Title>
            <Code block style={{ maxHeight: '400px', overflowY: 'auto' }}>
                {content}
            </Code>
        </Card>
    )
}

export default ExperimentView;
