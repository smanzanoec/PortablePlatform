import { Button, Card, Center, Checkbox, Group, SimpleGrid, Stack, Switch, Text } from '@mantine/core';
import Plot from 'react-plotly.js';
import type { SensorSeries } from '../hooks/useSensorSeries';

const axis = { showgrid: false, zeroline: false, showline: true, linewidth: 1, linecolor: 'black', mirror: true };

interface Props {
  sensors: SensorSeries;
  disabled?: boolean;
  emptyText?: string;
}

const LiveSensorPanel = ({ sensors, disabled = false, emptyText = 'No sensors selected.' }: Props) => {
  const { latest, selected, setSelected, liveUpdate, setLiveUpdate, plotData } = sensors;
  const keys = Object.keys(latest);

  return (
    <Stack>
      <Group justify="space-between">
        <Group>
          <Text fw={600}>Select sensors to plot</Text>
          <Switch
            size="sm"
            label="Live update"
            checked={liveUpdate}
            onChange={(e) => setLiveUpdate(e.currentTarget.checked)}
          />
        </Group>
        <Group>
          <Button size="xs" variant="default" onClick={() => setSelected(keys)} disabled={disabled}>
            Select All
          </Button>
          <Button size="xs" variant="default" onClick={() => setSelected([])} disabled={disabled}>
            Clear
          </Button>
        </Group>
      </Group>
      <Group>
        {keys.map((k) => (
          <Checkbox
            key={k}
            label={k}
            checked={selected.includes(k)}
            disabled={disabled}
            onChange={() => setSelected((prev) => (prev.includes(k) ? prev.filter((x) => x !== k) : [...prev, k]))}
          />
        ))}
      </Group>
      {selected.length > 0 ? (
        <Plot
          data={plotData}
          layout={{
            height: 300,
            autosize: true,
            margin: { l: 60, r: 10, t: 10, b: 50 },
            showlegend: true,
            xaxis: { title: { text: 'Time (seconds)' }, ...axis },
            yaxis: { title: { text: 'Value' }, ...axis },
            plot_bgcolor: 'rgba(0,0,0,0)',
            paper_bgcolor: 'rgba(0,0,0,0)',
          }}
          style={{ width: '100%', height: '300px' }}
          useResizeHandler
        />
      ) : (
        <Center p="md">
          <Text c="dimmed" fs="italic">
            {emptyText}
          </Text>
        </Center>
      )}
      {keys.length > 0 ? (
        <SimpleGrid cols={3}>
          {Object.entries(latest).map(([key, val]) => (
            <Card key={key} withBorder padding="sm" radius="md">
              <Text size="xs" c="dimmed" tt="uppercase" fw={700}>
                {key}
              </Text>
              <Text fw={700} size="xl">
                {val}
              </Text>
            </Card>
          ))}
        </SimpleGrid>
      ) : (
        <Center p="xl">
          <Text c="dimmed" fs="italic">
            No sensor data received yet.
          </Text>
        </Center>
      )}
    </Stack>
  );
};

export default LiveSensorPanel;
