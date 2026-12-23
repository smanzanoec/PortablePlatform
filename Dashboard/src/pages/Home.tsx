import React, { useState, useEffect } from 'react';
import { Container, Title, Card, Text, Group, Badge, Button, Grid, Paper, Stack, ThemeIcon, Image } from '@mantine/core';
import { IconFlask, IconList, IconEye, IconSettings, IconFilePlus } from '@tabler/icons-react';
import { useNavigate } from 'react-router-dom';
import useSWR from 'swr';
import { fetcher } from '../api/client';
import dayjs from 'dayjs';
import digitalChemistryLogo from '../assets/digital_chemistry.png';
import trinityCartridgesLogo from '../assets/trinity_cartridges.png';

const Home = () => {
  const navigate = useNavigate();
  const { data: status } = useSWR('/status', fetcher, { refreshInterval: 2000 });
  const [lastUpdate, setLastUpdate] = useState(dayjs());

  useEffect(() => {
    setLastUpdate(dayjs());
  }, [status]);

  const isRunning = status?.running;
  const currentOp = isRunning ? `Running: ${status?.current_experiment}` : 'Ready';

  return (
    <Container size="xl" py="xl">
      <div style={{ position: 'relative', marginBottom: 40 }}>
        <Group justify="center" align="center" style={{ minHeight: 60 }}>
            {/* Left Aligned Digital Chemistry Logo */}
            <Image 
                src={digitalChemistryLogo} 
                h={50} 
                w="auto" 
                fit="contain" 
                style={{ position: 'absolute', left: 0 }}
            />
            
            {/* Centered Title Lockup */}
            <Group gap="sm">
                <Image src={trinityCartridgesLogo} h={60} w="auto" fit="contain" />
                <Title order={1}>Baristabot</Title>
            </Group>
        </Group>
      </div>

      {/* Platform Status Section */}
      <Paper withBorder p="md" radius="md" mb="xl">
        <Stack gap="xs">
            <Group justify="space-between">
                <Text fw={700}>Platform Status</Text>
                <Badge color={isRunning ? 'blue' : 'green'} size="lg" variant="filled">
                    {isRunning ? 'RUNNING' : 'OK'}
                </Badge>
            </Group>
            
            <Group justify="space-between" align="center">
                <Text c="dimmed" size="sm">Current Operation: <Text span c="black" fw={500}>{currentOp}</Text></Text>
                <Text c="dimmed" size="sm">Last Update: {lastUpdate.format('hh:mm:ss A')}</Text>
            </Group>

            {isRunning && (
                <Button 
                    fullWidth 
                    mt="sm" 
                    size="md" 
                    color="green" 
                    leftSection={<IconEye size={20} />}
                    onClick={() => navigate('/run')}
                >
                    View Live Logs
                </Button>
            )}
        </Stack>
      </Paper>

      <Grid gutter="xl">
        {/* Create Experiment Card */}
        <Grid.Col span={{ base: 12, md: 6 }}>
            <MenuCard 
                title="Create Experiment" 
                description="Design new XDL protocols and graphs"
                icon={<IconFilePlus size={40} />}
                onClick={() => navigate('/create')}
            />
        </Grid.Col>

        {/* Run Experiment Card */}
        <Grid.Col span={{ base: 12, md: 6 }}>
            <MenuCard 
                title="Run Experiment" 
                description="Configure and execute new experiments"
                icon={<IconFlask size={40} />}
                onClick={() => navigate('/run')}
            />
        </Grid.Col>

        {/* Dashboard/History Card (Consolidated) */}
        <Grid.Col span={{ base: 12, md: 6 }}>
            <MenuCard 
                title="Dashboard" 
                description="Experiment history and visualization"
                icon={<IconList size={40} />}
                onClick={() => navigate('/history')}
            />
        </Grid.Col>

        {/* Operations Card */}
        <Grid.Col span={{ base: 12, md: 6 }}>
            <MenuCard 
                title="Operations" 
                description="Low-level platform controls"
                icon={<IconSettings size={40} />}
                onClick={() => navigate('/operations')}
            />
        </Grid.Col>
      </Grid>
    </Container>
  );
};

const MenuCard = ({ title, description, icon, onClick }: { title: string, description: string, icon: React.ReactNode, onClick: () => void }) => {
    return (
        <Card 
            shadow="sm" 
            padding="xl" 
            radius="md" 
            withBorder 
            style={{ cursor: 'pointer', height: '100%' }}
            onClick={onClick}
            className="menu-card"
        >
            <Stack align="center" gap="md">
                <ThemeIcon size={80} radius="xl" variant="light" color="blue">
                    {icon}
                </ThemeIcon>
                <Stack gap={0} align="center">
                    <Text fw={700} size="lg">{title}</Text>
                    <Text c="dimmed" ta="center">{description}</Text>
                </Stack>
            </Stack>
        </Card>
    );
};

export default Home;
