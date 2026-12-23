import React, { useState, useEffect } from 'react';
import { Container, Title, Button, Group, Stack, Card, TextInput, Select, NumberInput, Text, Grid, ActionIcon, Table, Badge, ScrollArea } from '@mantine/core';
import { IconTrash, IconFlask, IconDeviceFloppy, IconDownload } from '@tabler/icons-react';
import { useNavigate } from 'react-router-dom';
import useSWR from 'swr';
import { api, fetcher, Recipe } from '../api/client';
import { notifyError, notifySuccess, notifyWarning } from '../utils/notify';

interface Step {
    id: string;
    type: string;
    params: Record<string, any>;
}

interface Reagent {
    name: string;
    max_volume: number;
}

const STEP_TYPES = ['Add', 'Stir', 'Heat', 'Evaporate', 'Separate', 'Filter', 'Wait'];

const CreateExperiment = () => {
    const navigate = useNavigate();
    const [experimentName, setExperimentName] = useState('');
    const [steps, setSteps] = useState<Step[]>([]);
    const [reagents, setReagents] = useState<Reagent[]>([]);
    const [generating, setGenerating] = useState(false);

    // Import State
    const { data: recipes } = useSWR<Recipe[]>('/recipes', fetcher);
    const [importXdl, setImportXdl] = useState<string | null>(null);
    const [importing, setImporting] = useState(false);

    // Auto-extract reagents from Add steps
    useEffect(() => {
        const extracted: Reagent[] = [];
        const seen = new Set<string>();

        steps.forEach(step => {
            if (step.type === 'Add' && step.params.reagent) {
                const name = step.params.reagent;
                if (!seen.has(name)) {
                    seen.add(name);
                    extracted.push({ name, max_volume: 100 }); // Default 100ml
                }
            }
        });
        setReagents(extracted);
    }, [steps]);

    const addStep = (type: string) => {
        const newStep: Step = {
            id: Math.random().toString(36).substr(2, 9),
            type,
            params: {}
        };
        // Default params
        if (type === 'Add') newStep.params = { reagent: '', volume: 10, time: 10 };
        if (type === 'Stir') newStep.params = { time: 60, speed: 200 };
        if (type === 'Heat') newStep.params = { temp: 50, time: 60 };
        
        setSteps([...steps, newStep]);
    };

    const updateStep = (id: string, param: string, value: any) => {
        setSteps(steps.map(s => s.id === id ? { ...s, params: { ...s.params, [param]: value } } : s));
    };

    const removeStep = (id: string) => {
        setSteps(steps.filter(s => s.id !== id));
    };

    const handleImport = async () => {
        if (!importXdl) return;
        setImporting(true);
        try {
            const recipe = recipes?.find(r => r.xdl_file === importXdl);
            if (!recipe) throw new Error("Recipe not found");

            const fullPath = `${recipe.directory}/${recipe.xdl_file}`;
            const res = await api.xdlParse(fullPath);
            
            const importedSteps: Step[] = res.data.steps.map((s: any) => ({
                id: Math.random().toString(36).substr(2, 9),
                type: s.type,
                params: s.details
            }));

            setSteps(importedSteps);
            setExperimentName(recipe.name || importXdl.replace('.xdl', ''));
            notifySuccess(`Imported ${importedSteps.length} steps from ${importXdl}`);
        } catch (e) {
            notifyError('Import failed', e);
        } finally {
            setImporting(false);
        }
    };

    const handleGenerate = async () => {
        if (!experimentName) return notifyWarning('Please enter an experiment name');
        if (steps.length === 0) return notifyWarning('Please add at least one step');

        setGenerating(true);
        try {
            await api.generateExperiment(experimentName, steps, reagents);
            notifySuccess('Experiment generated successfully!');
            navigate('/run');
        } catch (e) {
            notifyError('Generation failed', e);
        } finally {
            setGenerating(false);
        }
    };

    return (
        <Container size="xl" py="xl">
            <Group justify="space-between" mb="lg">
                <Title order={2}>Create Experiment</Title>
                <Button variant="outline" onClick={() => navigate('/')}>Cancel</Button>
            </Group>

            <Grid>
                {/* Left: Step Builder */}
                <Grid.Col span={7}>
                    <Card withBorder mb="md">
                        <Title order={5} mb="xs">Import Existing XDL</Title>
                        <Group>
                            <Select 
                                placeholder="Select XDL to import..." 
                                data={Array.from(new Set(recipes?.map(r => r.xdl_file) || [])).sort()} 
                                value={importXdl}
                                onChange={setImportXdl}
                                searchable
                                style={{ flex: 1 }}
                            />
                            <Button 
                                variant="light" 
                                onClick={handleImport} 
                                loading={importing}
                                disabled={!importXdl}
                                leftSection={<IconDownload size={16}/>}
                            >
                                Import
                            </Button>
                        </Group>
                    </Card>

                    <Card withBorder h="100%">
                        <Title order={4} mb="md">Procedure Steps</Title>
                        
                        <Group mb="md">
                            {/* Add-step buttons */}
                            <Group gap="xs">
                                {STEP_TYPES.slice(0, 4).map(t => (
                                    <Button key={t} size="xs" variant="light" onClick={() => addStep(t)}>{t}</Button>
                                ))}
                                <Select 
                                    placeholder="More..." 
                                    data={STEP_TYPES.slice(4)} 
                                    w={100}
                                    size="xs"
                                    onChange={(val) => val && addStep(val)}
                                />
                            </Group>
                        </Group>

                        <ScrollArea h={500} offsetScrollbars>
                            <Stack gap="sm">
                                {steps.map((step, idx) => (
                                    <Card key={step.id} withBorder padding="sm" radius="md">
                                        <Group justify="space-between" mb="xs">
                                            <Group>
                                                <Badge circle>{idx + 1}</Badge>
                                                <Text fw={700}>{step.type}</Text>
                                            </Group>
                                            <ActionIcon color="red" variant="subtle" onClick={() => removeStep(step.id)}>
                                                <IconTrash size={16} />
                                            </ActionIcon>
                                        </Group>
                                        
                                        {/* Dynamic Form based on Type */}
                                        <Group grow>
                                            {step.type === 'Add' && (
                                                <>
                                                    <TextInput 
                                                        placeholder="Reagent Name" 
                                                        value={step.params.reagent} 
                                                        onChange={(e) => updateStep(step.id, 'reagent', e.target.value)}
                                                    />
                                                    <NumberInput 
                                                        placeholder="Volume (ml)" 
                                                        value={step.params.volume} 
                                                        onChange={(v) => updateStep(step.id, 'volume', v)}
                                                        rightSection={<Text size="xs" c="dimmed">ml</Text>}
                                                    />
                                                </>
                                            )}
                                            {(step.type === 'Stir' || step.type === 'Heat' || step.type === 'Add') && (
                                                <NumberInput 
                                                    placeholder="Time (s)" 
                                                    value={step.params.time} 
                                                    onChange={(v) => updateStep(step.id, 'time', v)}
                                                    rightSection={<Text size="xs" c="dimmed">s</Text>}
                                                />
                                            )}
                                            {step.type === 'Heat' && (
                                                <NumberInput 
                                                    placeholder="Temp (C)" 
                                                    value={step.params.temp} 
                                                    onChange={(v) => updateStep(step.id, 'temp', v)}
                                                    rightSection={<Text size="xs" c="dimmed">°C</Text>}
                                                />
                                            )}
                                        </Group>
                                    </Card>
                                ))}
                                {steps.length === 0 && <Text c="dimmed" ta="center" py="xl">No steps added yet.</Text>}
                            </Stack>
                        </ScrollArea>
                    </Card>
                </Grid.Col>

                {/* Right: Reagents & Config */}
                <Grid.Col span={5}>
                    <Stack>
                        <Card withBorder>
                            <Title order={4} mb="md">Reagents (Auto-detected)</Title>
                            <Table>
                                <Table.Thead>
                                    <Table.Tr>
                                        <Table.Th>Name</Table.Th>
                                        <Table.Th>Max Vol (ml)</Table.Th>
                                    </Table.Tr>
                                </Table.Thead>
                                <Table.Tbody>
                                    {reagents.map((r, i) => (
                                        <Table.Tr key={i}>
                                            <Table.Td><Group gap="xs"><IconFlask size={14}/> {r.name}</Group></Table.Td>
                                            <Table.Td>{r.max_volume}</Table.Td>
                                        </Table.Tr>
                                    ))}
                                </Table.Tbody>
                            </Table>
                            {reagents.length === 0 && <Text c="dimmed" size="sm">Add 'Add' steps to populate reagents.</Text>}
                        </Card>

                        <Card withBorder>
                            <Title order={4} mb="md">Generation Settings</Title>
                            <TextInput 
                                label="Experiment Name" 
                                placeholder="e.g. MySynthesis_v1" 
                                value={experimentName}
                                onChange={(e) => setExperimentName(e.target.value)}
                                mb="md"
                            />
                            
                            <Button 
                                fullWidth 
                                size="lg" 
                                color="blue" 
                                leftSection={<IconDeviceFloppy />}
                                onClick={handleGenerate}
                                loading={generating}
                                disabled={!experimentName || steps.length === 0}
                            >
                                Generate XDL & Graph
                            </Button>
                        </Card>
                    </Stack>
                </Grid.Col>
            </Grid>
        </Container>
    );
};

export default CreateExperiment;
