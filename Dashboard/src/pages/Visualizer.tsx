import { useState } from 'react';
import { Container, Title, Select, Card, Stack, Text, Group, Button } from '@mantine/core';
import { useNavigate } from 'react-router-dom';
import useSWR from 'swr';
import { fetcher, Experiment } from '../api/client';
import ExperimentView from '../components/ExperimentView';

const Visualizer = () => {
  const navigate = useNavigate();
  const { data: experiments } = useSWR<Experiment[]>('/experiments', fetcher);
  const [selectedExpId, setSelectedExpId] = useState<string | null>(null);

  // Format options for select
  const options = experiments?.map(exp => ({
    value: exp.id.toString(),
    label: `${exp.name} (${new Date(exp.start_time * 1000).toLocaleString()})`
  })) || [];

  return (
    <Container size="xl" py="xl">
        <Stack gap="lg">
            <Group justify="space-between">
                <Title order={2}>Experiment Visualizer</Title>
                <Button variant="outline" onClick={() => navigate('/')}>Cancel / Back</Button>
            </Group>
            
            <Card withBorder>
                <Select
                    label="Select Experiment"
                    placeholder="Choose an experiment to visualize"
                    data={options}
                    value={selectedExpId}
                    onChange={setSelectedExpId}
                    searchable
                    nothingFoundMessage="No experiments found"
                />
            </Card>

            {selectedExpId ? (
                <ExperimentView experimentId={selectedExpId} />
            ) : (
                <Text c="dimmed" ta="center" py="xl">Select an experiment to view details</Text>
            )}
        </Stack>
    </Container>
  );
};

export default Visualizer;
